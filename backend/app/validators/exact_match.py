"""
ExactMatch Validation Rule - 정확히 일치 검증
"""
from typing import Any
from app.validators.base import ValidationRule, ValidationResult


class ExactMatchRule(ValidationRule):
    """
    정확히 일치 검증 규칙

    실제 값과 예상 값이 정확히 일치하는지 검증
    """

    def get_rule_name(self) -> str:
        """규칙 이름 반환"""
        return "ExactMatch"

    def validate(self, actual: Any, expected: Any) -> ValidationResult:
        """
        정확히 일치 검증

        Args:
            actual: 실제 값
            expected: 예상 값

        Returns:
            ValidationResult: 검증 결과
        """
        # 타입 및 값이 모두 일치하는지 확인
        success = actual == expected and type(actual) == type(expected)

        if success:
            message = f"값이 정확히 일치합니다: {expected}"
        else:
            message = (
                f"값이 일치하지 않습니다. "
                f"예상: {expected} ({type(expected).__name__}), "
                f"실제: {actual} ({type(actual).__name__})"
            )

        return ValidationResult(
            success=success,
            message=message,
            actual=actual,
            expected=expected,
            details={
                "actual_type": type(actual).__name__,
                "expected_type": type(expected).__name__,
            }
        )

    def get_description(self) -> str:
        """규칙 설명 반환"""
        return "실제 값과 예상 값이 정확히 일치하는지 검증 (타입 및 값)"
