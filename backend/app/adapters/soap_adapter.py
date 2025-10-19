"""
SOAP Adapter - SOAP 프로토콜 어댑터 (Zeep 기반)
"""
import time
from typing import Dict, Any, Optional
from zeep import AsyncClient, Settings
from zeep.exceptions import Fault, TransportError, XMLParseError
from zeep.transports import AsyncTransport
import httpx

from app.adapters.base import ProtocolAdapter, AdapterRequest, AdapterResponse


class SOAPAdapter(ProtocolAdapter):
    """
    SOAP 프로토콜 어댑터

    Zeep 라이브러리를 사용한 SOAP 웹서비스 클라이언트
    """

    def __init__(self, service_type: str, config: Dict[str, Any]):
        """
        SOAP 어댑터 초기화

        Args:
            service_type: 서비스 타입 (예: "FLUX")
            config: 설정 딕셔너리
                - wsdl_url: WSDL URL (필수)
                - username: 인증 사용자명 (선택)
                - password: 인증 비밀번호 (선택)
                - timeout: 타임아웃 초 (기본: 30)
                - verify_ssl: SSL 검증 여부 (기본: True)
        """
        super().__init__(service_type, config)
        self.wsdl_url: str = config.get("wsdl_url", "")
        self.username: Optional[str] = config.get("username")
        self.password: Optional[str] = config.get("password")
        self.timeout: int = config.get("timeout", 30)
        self.verify_ssl: bool = config.get("verify_ssl", True)

    async def initialize(self) -> None:
        """SOAP 클라이언트 초기화"""
        if not self.wsdl_url:
            raise ValueError("WSDL URL is required for SOAP adapter")

        # HTTP 클라이언트 설정
        http_client = httpx.AsyncClient(
            timeout=self.timeout,
            verify=self.verify_ssl
        )

        # Zeep 전송 계층 설정
        transport = AsyncTransport(client=http_client)

        # Zeep 설정
        settings = Settings(
            strict=False,  # 스키마 검증 완화
            xml_huge_tree=True,  # 큰 XML 트리 허용
            xsd_ignore_sequence_order=True  # 순서 무시
        )

        # AsyncClient 생성
        self._client = AsyncClient(
            wsdl=self.wsdl_url,
            transport=transport,
            settings=settings
        )

        # HTTP 인증 설정
        if self.username and self.password:
            self._client.transport.session.auth = (self.username, self.password)

    async def execute(self, request: AdapterRequest) -> AdapterResponse:
        """
        SOAP 요청 실행

        Args:
            request: 어댑터 요청 객체
                - operation: SOAP 오퍼레이션 이름
                - parameters: 오퍼레이션 파라미터 딕셔너리

        Returns:
            AdapterResponse: 실행 결과
        """
        if not self._client:
            raise RuntimeError("Adapter not initialized. Call initialize() first.")

        start_time = time.time()
        response = AdapterResponse(success=False)

        try:
            # SOAP 서비스 바인딩 가져오기
            service = self._client.service

            # 오퍼레이션 메서드 가져오기
            if not hasattr(service, request.operation):
                raise ValueError(f"Operation '{request.operation}' not found in WSDL")

            operation_method = getattr(service, request.operation)

            # 요청 XML 캡처를 위한 플러그인 (디버깅용)
            with self._client.settings(raw_response=False):
                # SOAP 호출 실행
                result = await operation_method(**request.parameters)

            # 응답 변환 (Zeep 객체 -> Dict)
            response_data = self._zeep_to_dict(result)

            # 성공 응답 구성
            response.success = True
            response.data = response_data
            response.status_code = 200
            response.execution_time = time.time() - start_time

        except Fault as e:
            # SOAP Fault 처리
            response.success = False
            response.error_code = e.code
            response.error_message = str(e.message)
            response.execution_time = time.time() - start_time

        except TransportError as e:
            # 전송 오류 (네트워크, HTTP 오류)
            response.success = False
            response.error_code = "TRANSPORT_ERROR"
            response.error_message = f"Transport error: {str(e)}"
            response.status_code = getattr(e, 'status_code', None)
            response.execution_time = time.time() - start_time

        except XMLParseError as e:
            # XML 파싱 오류
            response.success = False
            response.error_code = "XML_PARSE_ERROR"
            response.error_message = f"XML parse error: {str(e)}"
            response.execution_time = time.time() - start_time

        except Exception as e:
            # 기타 예외
            response.success = False
            response.error_code = "UNKNOWN_ERROR"
            response.error_message = f"Unexpected error: {str(e)}"
            response.execution_time = time.time() - start_time

        return response

    async def validate_connection(self) -> bool:
        """
        SOAP 연결 유효성 검증

        WSDL 문서를 가져올 수 있는지 확인

        Returns:
            bool: 연결 성공 여부
        """
        try:
            if not self._client:
                await self.initialize()

            # 서비스 오퍼레이션 목록 조회로 연결 확인
            _ = list(self._client.wsdl.services.values())
            return True

        except Exception:
            return False

    async def close(self) -> None:
        """SOAP 클라이언트 종료 및 리소스 정리"""
        if self._client and self._client.transport:
            await self._client.transport.close()
            self._client = None

    def _zeep_to_dict(self, obj: Any) -> Any:
        """
        Zeep 객체를 Python 딕셔너리로 변환

        Args:
            obj: Zeep 객체 또는 일반 Python 객체

        Returns:
            Dict 또는 변환된 Python 객체
        """
        if obj is None:
            return None

        # CompoundValue (복합 타입) 처리
        if hasattr(obj, "__values__"):
            return {key: self._zeep_to_dict(value) for key, value in obj.__values__.items()}

        # 리스트 처리
        if isinstance(obj, list):
            return [self._zeep_to_dict(item) for item in obj]

        # 딕셔너리 처리
        if isinstance(obj, dict):
            return {key: self._zeep_to_dict(value) for key, value in obj.items()}

        # 기본 타입 (str, int, float, bool 등)
        return obj

    def get_operations(self) -> list[str]:
        """
        사용 가능한 SOAP 오퍼레이션 목록 조회

        Returns:
            list[str]: 오퍼레이션 이름 목록
        """
        if not self._client:
            raise RuntimeError("Adapter not initialized")

        operations = []
        for service in self._client.wsdl.services.values():
            for port in service.ports.values():
                for operation in port.binding._operations.values():
                    operations.append(operation.name)

        return operations
