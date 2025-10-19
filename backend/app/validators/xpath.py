"""
XPath Validation Rule - XML XPath 검증
"""
from typing import Any, Optional, Dict
from lxml import etree
from app.validators.base import ValidationRule, ValidationResult


class XPathRule(ValidationRule):
    """
    XPath 검증 규칙

    XML 문서에서 XPath 표현식을 사용하여 값을 추출하고 검증
    """

    def __init__(self, rule_config: Optional[dict] = None):
        """
        XPathRule 초기화

        Args:
            rule_config: 규칙 설정
                - xpath: XPath 표현식 (필수)
                - namespaces: XML 네임스페이스 매핑 (선택)
                - compare_type: 비교 타입 ("exact", "contains", "regex") (기본: "exact")
        """
        super().__init__(rule_config)
        self.xpath = self.rule_config.get("xpath", "")
        self.namespaces = self.rule_config.get("namespaces", {})
        self.compare_type = self.rule_config.get("compare_type", "exact")

        if not self.xpath:
            raise ValueError("XPath expression is required in rule_config")

    def get_rule_name(self) -> str:
        """규칙 이름 반환"""
        return "XPath"

    def validate(self, actual: Any, expected: Any) -> ValidationResult:
        """
        XPath 검증

        Args:
            actual: 실제 XML 문자열 또는 Element 객체
            expected: 예상 값

        Returns:
            ValidationResult: 검증 결과
        """
        try:
            # XML 파싱
            if isinstance(actual, str):
                try:
                    xml_tree = etree.fromstring(actual.encode('utf-8'))
                except etree.XMLSyntaxError as e:
                    return ValidationResult(
                        success=False,
                        message=f"XML 파싱 실패: {str(e)}",
                        actual=actual,
                        expected=expected,
                        details={"error": f"xml_parse_error: {str(e)}"}
                    )
            elif isinstance(actual, etree._Element):
                xml_tree = actual
            else:
                return ValidationResult(
                    success=False,
                    message=f"XML 문자열 또는 Element 객체가 필요합니다. 실제 타입: {type(actual).__name__}",
                    actual=actual,
                    expected=expected,
                    details={"error": "invalid_type"}
                )

            # XPath 평가
            result = xml_tree.xpath(self.xpath, namespaces=self.namespaces)

            # 결과가 없는 경우
            if not result:
                return ValidationResult(
                    success=False,
                    message=f"XPath 표현식에 매칭되는 노드가 없습니다: {self.xpath}",
                    actual=None,
                    expected=expected,
                    details={
                        "xpath": self.xpath,
                        "namespaces": self.namespaces,
                    }
                )

            # 결과 값 추출
            if isinstance(result, list):
                # 여러 노드가 매칭된 경우 첫 번째 값 사용
                extracted_value = self._extract_value(result[0])
                all_values = [self._extract_value(item) for item in result]
            else:
                extracted_value = self._extract_value(result)
                all_values = [extracted_value]

            # 비교 수행
            success = self._compare_values(extracted_value, expected)

            if success:
                message = f"XPath 검증 성공. 추출된 값: {extracted_value}"
            else:
                message = (
                    f"XPath 검증 실패. "
                    f"추출된 값: {extracted_value}, "
                    f"예상 값: {expected}"
                )

            return ValidationResult(
                success=success,
                message=message,
                actual=extracted_value,
                expected=expected,
                details={
                    "xpath": self.xpath,
                    "extracted_value": extracted_value,
                    "all_values": all_values if len(all_values) > 1 else None,
                    "match_count": len(all_values),
                    "compare_type": self.compare_type,
                }
            )

        except etree.XPathEvalError as e:
            return ValidationResult(
                success=False,
                message=f"XPath 평가 오류: {str(e)}",
                actual=actual,
                expected=expected,
                details={"error": f"xpath_eval_error: {str(e)}"}
            )
        except Exception as e:
            return ValidationResult(
                success=False,
                message=f"검증 중 오류 발생: {str(e)}",
                actual=actual,
                expected=expected,
                details={"error": str(e)}
            )

    def _extract_value(self, item: Any) -> Any:
        """
        XPath 결과에서 값 추출

        Args:
            item: XPath 결과 항목

        Returns:
            추출된 값
        """
        if isinstance(item, etree._Element):
            # Element인 경우 텍스트 반환
            return item.text
        elif isinstance(item, etree._ElementUnicodeResult):
            # 속성 값 또는 텍스트
            return str(item)
        else:
            # 기본 타입 (bool, float, str 등)
            return item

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
            # 정확히 일치
            return str(actual) == str(expected)
        elif self.compare_type == "contains":
            # 포함 여부
            return str(expected) in str(actual)
        elif self.compare_type == "regex":
            # 정규 표현식
            import re
            return re.search(str(expected), str(actual)) is not None
        else:
            # 기본값: 정확히 일치
            return str(actual) == str(expected)

    def get_description(self) -> str:
        """규칙 설명 반환"""
        return f"XPath 표현식을 사용한 XML 값 검증 (xpath: {self.xpath}, 비교: {self.compare_type})"
