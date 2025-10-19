"""
Regex Validation Rule - 정규 표현식 검증
"""
import re
from typing import Any, Optional, Pattern
from app.validators.base import ValidationRule, ValidationResult


class RegexRule(ValidationRule):
    """
    정규 표현식 검증 규칙

    실제 값이 정규 표현식 패턴과 일치하는지 검증
    """

    def __init__(self, rule_config: Optional[dict] = None):
        """
        RegexRule 초기화

        Args:
            rule_config: 규칙 설정
                - ignore_case: 대소문자 무시 여부 (기본: False)
                - multiline: 멀티라인 모드 (기본: False)
                - dotall: . 이 개행 문자도 매칭 (기본: False)
        """
        super().__init__(rule_config)
        self.ignore_case = self.rule_config.get("ignore_case", False)
        self.multiline = self.rule_config.get("multiline", False)
        self.dotall = self.rule_config.get("dotall", False)

    def get_rule_name(self) -> str:
        """규칙 이름 반환"""
        return "Regex"

    def validate(self, actual: Any, expected: Any) -> ValidationResult:
        """
        정규 표현식 검증

        Args:
            actual: 실제 값 (문자열)
            expected: 정규 표현식 패턴 (문자열 또는 Pattern 객체)

        Returns:
            ValidationResult: 검증 결과
        """
        # 실제 값이 문자열인지 확인
        if not isinstance(actual, str):
            return ValidationResult(
                success=False,
                message=f"정규 표현식 검증은 문자열에만 적용 가능합니다. 실제 타입: {type(actual).__name__}",
                actual=actual,
                expected=expected,
                details={"error": "invalid_type"}
            )

        try:
            # 정규 표현식 플래그 설정
            flags = 0
            if self.ignore_case:
                flags |= re.IGNORECASE
            if self.multiline:
                flags |= re.MULTILINE
            if self.dotall:
                flags |= re.DOTALL

            # Pattern 객체 또는 문자열 처리
            if isinstance(expected, Pattern):
                pattern = expected
                pattern_str = expected.pattern
            else:
                pattern_str = str(expected)
                pattern = re.compile(pattern_str, flags)

            # 정규 표현식 매칭
            match = pattern.search(actual)
            success = match is not None

            if success:
                matched_text = match.group(0)
                message = f"정규 표현식과 일치합니다. 매칭된 텍스트: '{matched_text}'"
                details = {
                    "pattern": pattern_str,
                    "matched_text": matched_text,
                    "match_start": match.start(),
                    "match_end": match.end(),
                    "groups": match.groups() if match.groups() else None,
                }
            else:
                message = f"정규 표현식과 일치하지 않습니다. 패턴: {pattern_str}"
                details = {
                    "pattern": pattern_str,
                }

            # 플래그 정보 추가
            if flags:
                flag_names = []
                if self.ignore_case:
                    flag_names.append("IGNORECASE")
                if self.multiline:
                    flag_names.append("MULTILINE")
                if self.dotall:
                    flag_names.append("DOTALL")
                details["flags"] = flag_names

            return ValidationResult(
                success=success,
                message=message,
                actual=actual,
                expected=pattern_str,
                details=details
            )

        except re.error as e:
            return ValidationResult(
                success=False,
                message=f"잘못된 정규 표현식입니다: {str(e)}",
                actual=actual,
                expected=expected,
                details={"error": f"regex_error: {str(e)}"}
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
        flags_desc = []
        if self.ignore_case:
            flags_desc.append("대소문자 무시")
        if self.multiline:
            flags_desc.append("멀티라인")
        if self.dotall:
            flags_desc.append("DOTALL")

        base_desc = "실제 값이 정규 표현식 패턴과 일치하는지 검증"
        if flags_desc:
            return f"{base_desc} (옵션: {', '.join(flags_desc)})"
        return base_desc
