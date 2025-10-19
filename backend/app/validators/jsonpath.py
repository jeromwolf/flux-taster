"""
JsonPath Validation Rule - JSON Path 검증
"""
import json
from typing import Any, Optional, Union, Dict, List
from jsonpath_ng import parse
from jsonpath_ng.exceptions import JsonPathParserError
from app.validators.base import ValidationRule, ValidationResult


class JsonPathRule(ValidationRule):
    """
    JsonPath 검증 규칙

    JSON 문서에서 JsonPath 표현식을 사용하여 값을 추출하고 검증
    """

    def __init__(self, rule_config: Optional[dict] = None):
        """
        JsonPathRule 초기화

        Args:
            rule_config: 규칙 설정
                - jsonpath: JsonPath 표현식 (필수)
                - compare_type: 비교 타입 ("exact", "contains", "regex") (기본: "exact")
                - multiple_values: 여러 값 처리 방법 ("first", "all", "any") (기본: "first")
        """
        super().__init__(rule_config)
        self.jsonpath = self.rule_config.get("jsonpath", "")
        self.compare_type = self.rule_config.get("compare_type", "exact")
        self.multiple_values = self.rule_config.get("multiple_values", "first")

        if not self.jsonpath:
            raise ValueError("JsonPath expression is required in rule_config")

        # JsonPath 표현식 파싱
        try:
            self.jsonpath_expr = parse(self.jsonpath)
        except JsonPathParserError as e:
            raise ValueError(f"Invalid JsonPath expression: {str(e)}")

    def get_rule_name(self) -> str:
        """규칙 이름 반환"""
        return "JsonPath"

    def validate(self, actual: Any, expected: Any) -> ValidationResult:
        """
        JsonPath 검증

        Args:
            actual: 실제 JSON 문자열, 딕셔너리, 또는 리스트
            expected: 예상 값

        Returns:
            ValidationResult: 검증 결과
        """
        try:
            # JSON 파싱
            if isinstance(actual, str):
                try:
                    json_data = json.loads(actual)
                except json.JSONDecodeError as e:
                    return ValidationResult(
                        success=False,
                        message=f"JSON 파싱 실패: {str(e)}",
                        actual=actual,
                        expected=expected,
                        details={"error": f"json_parse_error: {str(e)}"}
                    )
            elif isinstance(actual, (dict, list)):
                json_data = actual
            else:
                return ValidationResult(
                    success=False,
                    message=f"JSON 문자열, 딕셔너리, 또는 리스트가 필요합니다. 실제 타입: {type(actual).__name__}",
                    actual=actual,
                    expected=expected,
                    details={"error": "invalid_type"}
                )

            # JsonPath 평가
            matches = self.jsonpath_expr.find(json_data)

            # 결과가 없는 경우
            if not matches:
                return ValidationResult(
                    success=False,
                    message=f"JsonPath 표현식에 매칭되는 값이 없습니다: {self.jsonpath}",
                    actual=None,
                    expected=expected,
                    details={
                        "jsonpath": self.jsonpath,
                    }
                )

            # 결과 값 추출
            extracted_values = [match.value for match in matches]

            # 여러 값 처리
            if self.multiple_values == "first":
                # 첫 번째 값만 사용
                extracted_value = extracted_values[0]
                success = self._compare_values(extracted_value, expected)
            elif self.multiple_values == "all":
                # 모든 값이 예상 값과 일치해야 함
                extracted_value = extracted_values
                success = all(self._compare_values(val, expected) for val in extracted_values)
            elif self.multiple_values == "any":
                # 하나 이상의 값이 예상 값과 일치하면 됨
                extracted_value = extracted_values
                success = any(self._compare_values(val, expected) for val in extracted_values)
            else:
                # 기본값: first
                extracted_value = extracted_values[0]
                success = self._compare_values(extracted_value, expected)

            if success:
                message = f"JsonPath 검증 성공. 추출된 값: {extracted_value}"
            else:
                message = (
                    f"JsonPath 검증 실패. "
                    f"추출된 값: {extracted_value}, "
                    f"예상 값: {expected}"
                )

            return ValidationResult(
                success=success,
                message=message,
                actual=extracted_value,
                expected=expected,
                details={
                    "jsonpath": self.jsonpath,
                    "extracted_value": extracted_value,
                    "all_values": extracted_values if len(extracted_values) > 1 else None,
                    "match_count": len(extracted_values),
                    "compare_type": self.compare_type,
                    "multiple_values_mode": self.multiple_values,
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

    def _compare_values(self, actual: Any, expected: Any) -> bool:
        """
        값 비교

        Args:
            actual: 실제 값
            expected: 예상 값

        Returns:
            bool: 일치 여부
        """
        if self.compare_type == "exact":
            # 정확히 일치 (타입 및 값)
            return actual == expected
        elif self.compare_type == "contains":
            # 포함 여부 (문자열 변환 후 비교)
            return str(expected) in str(actual)
        elif self.compare_type == "regex":
            # 정규 표현식
            import re
            return re.search(str(expected), str(actual)) is not None
        else:
            # 기본값: 정확히 일치
            return actual == expected

    def get_description(self) -> str:
        """규칙 설명 반환"""
        return (
            f"JsonPath 표현식을 사용한 JSON 값 검증 "
            f"(path: {self.jsonpath}, 비교: {self.compare_type}, "
            f"다중값: {self.multiple_values})"
        )
