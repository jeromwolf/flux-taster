"""
Adapter Registry - 어댑터 관리 레지스트리 (Singleton)
"""
from typing import Dict, Type, Optional
from app.adapters.base import ProtocolAdapter


class AdapterRegistry:
    """
    어댑터 레지스트리 (싱글톤)

    프로토콜 어댑터를 등록하고 관리하는 중앙 레지스트리
    """

    _instance: Optional["AdapterRegistry"] = None
    _adapters: Dict[str, Type[ProtocolAdapter]] = {}

    def __new__(cls):
        """싱글톤 패턴 구현"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def register(cls, protocol_type: str, adapter_class: Type[ProtocolAdapter]) -> None:
        """
        어댑터 등록

        Args:
            protocol_type: 프로토콜 타입 ("SOAP", "REST" 등)
            adapter_class: 어댑터 클래스
        """
        if not issubclass(adapter_class, ProtocolAdapter):
            raise TypeError(f"{adapter_class.__name__} must inherit from ProtocolAdapter")

        cls._adapters[protocol_type.upper()] = adapter_class

    @classmethod
    def get_adapter(cls, protocol_type: str, service_type: str, config: Dict) -> ProtocolAdapter:
        """
        어댑터 인스턴스 생성

        Args:
            protocol_type: 프로토콜 타입 ("SOAP", "REST" 등)
            service_type: 서비스 타입 (예: "FLUX", "EXIMBAY")
            config: 어댑터 설정

        Returns:
            ProtocolAdapter: 어댑터 인스턴스

        Raises:
            ValueError: 등록되지 않은 프로토콜 타입
        """
        protocol_type = protocol_type.upper()

        if protocol_type not in cls._adapters:
            raise ValueError(
                f"Protocol type '{protocol_type}' is not registered. "
                f"Available types: {list(cls._adapters.keys())}"
            )

        adapter_class = cls._adapters[protocol_type]
        return adapter_class(service_type=service_type, config=config)

    @classmethod
    def list_protocols(cls) -> list[str]:
        """
        등록된 프로토콜 타입 목록 조회

        Returns:
            list[str]: 프로토콜 타입 목록
        """
        return list(cls._adapters.keys())

    @classmethod
    def is_registered(cls, protocol_type: str) -> bool:
        """
        프로토콜 타입 등록 여부 확인

        Args:
            protocol_type: 프로토콜 타입

        Returns:
            bool: 등록 여부
        """
        return protocol_type.upper() in cls._adapters

    @classmethod
    def unregister(cls, protocol_type: str) -> bool:
        """
        어댑터 등록 해제

        Args:
            protocol_type: 프로토콜 타입

        Returns:
            bool: 해제 성공 여부
        """
        protocol_type = protocol_type.upper()
        if protocol_type in cls._adapters:
            del cls._adapters[protocol_type]
            return True
        return False

    @classmethod
    def clear(cls) -> None:
        """모든 어댑터 등록 해제 (주로 테스트용)"""
        cls._adapters.clear()
