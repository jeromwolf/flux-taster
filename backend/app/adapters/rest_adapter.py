"""
REST Adapter - REST API 프로토콜 어댑터 (httpx 기반)
"""
import time
import json
from typing import Dict, Any, Optional
import httpx

from app.adapters.base import ProtocolAdapter, AdapterRequest, AdapterResponse


class RESTAdapter(ProtocolAdapter):
    """
    REST API 프로토콜 어댑터

    httpx 라이브러리를 사용한 비동기 REST API 클라이언트
    """

    def __init__(self, service_type: str, config: Dict[str, Any]):
        """
        REST 어댑터 초기화

        Args:
            service_type: 서비스 타입 (예: "EXIMBAY")
            config: 설정 딕셔너리
                - base_url: API 기본 URL (필수)
                - api_key: API 키 (선택)
                - auth_type: 인증 타입 ("bearer", "basic", "api_key") (선택)
                - username: Basic 인증 사용자명 (선택)
                - password: Basic 인증 비밀번호 (선택)
                - timeout: 타임아웃 초 (기본: 30)
                - verify_ssl: SSL 검증 여부 (기본: True)
                - headers: 기본 헤더 (선택)
        """
        super().__init__(service_type, config)
        self.base_url: str = config.get("base_url", "").rstrip("/")
        self.api_key: Optional[str] = config.get("api_key")
        self.auth_type: Optional[str] = config.get("auth_type")
        self.username: Optional[str] = config.get("username")
        self.password: Optional[str] = config.get("password")
        self.timeout: int = config.get("timeout", 30)
        self.verify_ssl: bool = config.get("verify_ssl", True)
        self.default_headers: Dict[str, str] = config.get("headers", {})

    async def initialize(self) -> None:
        """REST 클라이언트 초기화"""
        if not self.base_url:
            raise ValueError("Base URL is required for REST adapter")

        # 기본 헤더 설정
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            **self.default_headers
        }

        # 인증 설정
        auth = None
        if self.auth_type == "bearer" and self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        elif self.auth_type == "api_key" and self.api_key:
            headers["X-API-Key"] = self.api_key
        elif self.auth_type == "basic" and self.username and self.password:
            auth = (self.username, self.password)

        # AsyncClient 생성
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            verify=self.verify_ssl,
            headers=headers,
            auth=auth,
            follow_redirects=True
        )

    async def execute(self, request: AdapterRequest) -> AdapterResponse:
        """
        REST API 요청 실행

        Args:
            request: 어댑터 요청 객체
                - endpoint: API 엔드포인트 (예: "/api/v1/users")
                - operation: HTTP 메서드 ("GET", "POST", "PUT", "DELETE", "PATCH")
                - parameters: 요청 파라미터
                    - body: 요청 본문 (POST/PUT/PATCH)
                    - query: 쿼리 파라미터 (GET)
                    - path_params: 경로 파라미터
                - headers: 추가 헤더 (선택)

        Returns:
            AdapterResponse: 실행 결과
        """
        if not self._client:
            raise RuntimeError("Adapter not initialized. Call initialize() first.")

        start_time = time.time()
        response = AdapterResponse(success=False)

        try:
            # HTTP 메서드 검증
            method = request.operation.upper()
            if method not in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                raise ValueError(f"Unsupported HTTP method: {method}")

            # 엔드포인트 구성
            endpoint = request.endpoint

            # 경로 파라미터 치환
            path_params = request.parameters.get("path_params", {})
            for key, value in path_params.items():
                endpoint = endpoint.replace(f"{{{key}}}", str(value))

            # 요청 파라미터 구성
            query_params = request.parameters.get("query", {})
            body_data = request.parameters.get("body")
            extra_headers = request.headers or {}

            # HTTP 요청 실행
            http_response = await self._client.request(
                method=method,
                url=endpoint,
                params=query_params,
                json=body_data if method in ["POST", "PUT", "PATCH"] else None,
                headers=extra_headers
            )

            # 응답 처리
            response.status_code = http_response.status_code
            response.execution_time = time.time() - start_time

            # 응답 본문 파싱
            try:
                response_data = http_response.json()
            except json.JSONDecodeError:
                response_data = {"text": http_response.text}

            # 성공 판정 (2xx 상태 코드)
            if 200 <= http_response.status_code < 300:
                response.success = True
                response.data = response_data
            else:
                response.success = False
                response.error_code = f"HTTP_{http_response.status_code}"
                response.error_message = response_data.get("message") or http_response.text
                response.data = response_data

            # Raw 요청/응답 저장 (디버깅용)
            response.raw_request = self._format_request(
                method, endpoint, query_params, body_data, extra_headers
            )
            response.raw_response = http_response.text

        except httpx.TimeoutException as e:
            response.success = False
            response.error_code = "TIMEOUT"
            response.error_message = f"Request timeout: {str(e)}"
            response.execution_time = time.time() - start_time

        except httpx.ConnectError as e:
            response.success = False
            response.error_code = "CONNECTION_ERROR"
            response.error_message = f"Connection error: {str(e)}"
            response.execution_time = time.time() - start_time

        except httpx.HTTPStatusError as e:
            response.success = False
            response.error_code = f"HTTP_{e.response.status_code}"
            response.error_message = str(e)
            response.status_code = e.response.status_code
            response.execution_time = time.time() - start_time

        except Exception as e:
            response.success = False
            response.error_code = "UNKNOWN_ERROR"
            response.error_message = f"Unexpected error: {str(e)}"
            response.execution_time = time.time() - start_time

        return response

    async def validate_connection(self) -> bool:
        """
        REST API 연결 유효성 검증

        기본 URL에 HEAD 요청을 보내 연결 확인

        Returns:
            bool: 연결 성공 여부
        """
        try:
            if not self._client:
                await self.initialize()

            # HEAD 요청으로 연결 확인
            response = await self._client.head("/")
            return response.status_code < 500

        except Exception:
            return False

    async def close(self) -> None:
        """REST 클라이언트 종료 및 리소스 정리"""
        if self._client:
            await self._client.aclose()
            self._client = None

    def _format_request(
        self,
        method: str,
        endpoint: str,
        query_params: Dict,
        body: Any,
        headers: Dict
    ) -> str:
        """
        디버깅을 위한 요청 포맷팅

        Args:
            method: HTTP 메서드
            endpoint: 엔드포인트
            query_params: 쿼리 파라미터
            body: 요청 본문
            headers: 헤더

        Returns:
            str: 포맷팅된 요청 문자열
        """
        lines = [f"{method} {endpoint}"]

        if query_params:
            lines.append(f"Query: {json.dumps(query_params, indent=2)}")

        if headers:
            lines.append(f"Headers: {json.dumps(headers, indent=2)}")

        if body:
            lines.append(f"Body: {json.dumps(body, indent=2)}")

        return "\n".join(lines)
