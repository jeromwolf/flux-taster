"""
Validation Rule Base Interface - 검증 규칙 추상 클래스
"""
from abc import ABC, abstractmethod
from typing import Any, Optional
from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    """검증 결과 데이터 클래스"""
    success: bool
    message: str
    actual: Any = None
    expected: Any = None
    details: Optional[dict] = field(default_factory=dict)

    def __str__(self) -> str:
        """문자열 표현"""
        status = "✓ PASS" if self.success else "✗ FAIL"
        return f"{status}: {self.message}"


class ValidationRule(ABC):
    """
    검증 규칙 추상 클래스

    모든 검증 규칙은 이 인터페이스를 구현해야 함
    """

    def __init__(self, rule_config: Optional[dict] = None):
        """
        검증 규칙 초기화

        Args:
            rule_config: 규칙 설정 딕셔너리 (선택)
        """
        self.rule_config = rule_config or {}

    @abstractmethod
    def get_rule_name(self) -> str:
        """
        규칙 이름 반환

        Returns:
            str: 규칙 이름
        """
        pass

    @abstractmethod
    def validate(self, actual: Any, expected: Any) -> ValidationResult:
        """
        검증 수행

        Args:
            actual: 실제 값
            expected: 예상 값

        Returns:
            ValidationResult: 검증 결과
        """
        pass

    def get_description(self) -> str:
        """
        규칙 설명 반환

        Returns:
            str: 규칙 설명
        """
        return f"{self.get_rule_name()} validation rule"
