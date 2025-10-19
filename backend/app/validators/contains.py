"""
Contains Validation Rule - 포함 여부 검증
"""
from typing import Any
from app.validators.base import ValidationRule, ValidationResult


class ContainsRule(ValidationRule):
    """
    포함 여부 검증 규칙

    실제 값에 예상 값이 포함되어 있는지 검증
    문자열, 리스트, 딕셔너리 등에 대해 동작
    """

    def get_rule_name(self) -> str:
        """규칙 이름 반환"""
        return "Contains"

    def validate(self, actual: Any, expected: Any) -> ValidationResult:
        """
        포함 여부 검증

        Args:
            actual: 실제 값 (컨테이너 타입: str, list, dict, set, tuple 등)
            expected: 예상 값 (포함되어야 할 값)

        Returns:
            ValidationResult: 검증 결과
        """
        try:
            # 딕셔너리의 경우 키 존재 여부 확인
            if isinstance(actual, dict):
                success = expected in actual
                context = "딕셔너리 키"
            # 문자열, 리스트, 튜플, 세트 등
            elif hasattr(actual, '__contains__'):
                success = expected in actual
                context = type(actual).__name__
            else:
                return ValidationResult(
                    success=False,
                    message=f"포함 여부를 확인할 수 없는 타입입니다: {type(actual).__name__}",
                    actual=actual,
                    expected=expected,
                    details={"error": "unsupported_type"}
                )

            if success:
                message = f"{context}에 예상 값이 포함되어 있습니다: {expected}"
            else:
                message = f"{context}에 예상 값이 포함되어 있지 않습니다: {expected}"

            return ValidationResult(
                success=success,
                message=message,
                actual=actual,
                expected=expected,
                details={
                    "actual_type": type(actual).__name__,
                    "context": context,
                }
            )

        except Exception as e:
            return ValidationResult(
                success=False,
                message=f"검증 중 오류 발생: {str(e)}",
                actual=actual,
                expected=expected,
                details={"error": str(e)}
            )

    def get_description(self) -> str:
        """규칙 설명 반환"""
        return "실제 값(컨테이너)에 예상 값이 포함되어 있는지 검증"
