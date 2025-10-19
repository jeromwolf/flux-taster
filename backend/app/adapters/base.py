"""
Protocol Adapter Base Interface - 프로토콜 어댑터 추상 클래스
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class AdapterRequest:
    """어댑터 요청 DTO"""
    endpoint: str
    operation: str
    parameters: Dict[str, Any]
    headers: Optional[Dict[str, str]] = None
    timeout: int = 30
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class AdapterResponse:
    """어댑터 응답 DTO"""
    success: bool
    status_code: Optional[int] = None
    data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    raw_request: Optional[str] = None
    raw_response: Optional[str] = None
    execution_time: float = 0.0
    metadata: Optional[Dict[str, Any]] = None


class ProtocolAdapter(ABC):
    """
    프로토콜 어댑터 추상 클래스

    모든 프로토콜 어댑터(SOAP, REST 등)는 이 인터페이스를 구현해야 함
    """

    def __init__(self, service_type: str, config: Dict[str, Any]):
        """
        어댑터 초기화

        Args:
            service_type: 서비스 타입 식별자 (예: "FLUX", "EXIMBAY")
            config: 어댑터 설정 (endpoint, credentials 등)
        """
        self.service_type = service_type
        self.config = config
        self._client = None

    @abstractmethod
    async def initialize(self) -> None:
        """
        어댑터 초기화 (비동기)

        클라이언트 설정, 연결 풀 생성 등을 수행
        """
        pass

    @abstractmethod
    async def execute(self, request: AdapterRequest) -> AdapterResponse:
        """
        프로토콜 요청 실행

        Args:
            request: 어댑터 요청 객체

        Returns:
            AdapterResponse: 실행 결과
        """
        pass

    @abstractmethod
    async def validate_connection(self) -> bool:
        """
        연결 유효성 검증

        Returns:
            bool: 연결 성공 여부
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """
        어댑터 종료 및 리소스 정리
        """
        pass

    async def __aenter__(self):
        """비동기 컨텍스트 매니저 진입"""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """비동기 컨텍스트 매니저 종료"""
        await self.close()
