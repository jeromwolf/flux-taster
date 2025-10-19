"""
Test Execution Service - 테스트 케이스 실행 서비스
"""
import asyncio
import time
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from app.models.test_case import TestCase
from app.models.test_result import TestResult, ResultStatus
from app.adapters import AdapterRegistry, AdapterRequest
from app.validators import ValidationRule, ExactMatchRule, ContainsRule, RegexRule, XPathRule, JsonPathRule
from app.services.test_case_service import TestCaseService
from app.services.test_result_service import TestResultService


class TestExecutionService:
    """
    테스트 실행 서비스

    단일 테스트 케이스 실행 및 검증을 담당
    """

    # 검증 규칙 매핑
    VALIDATION_RULES = {
        "exact_match": ExactMatchRule,
        "contains": ContainsRule,
        "regex": RegexRule,
        "xpath": XPathRule,
        "jsonpath": JsonPathRule,
    }

    @staticmethod
    async def execute_test_case(
        db: AsyncSession,
        test_case_id: int,
        timeout_override: Optional[int] = None
    ) -> TestResult:
        """
        단일 테스트 케이스 실행

        Args:
            db: AsyncSession
            test_case_id: 테스트 케이스 ID
            timeout_override: 타임아웃 재정의 (초)

        Returns:
            TestResult: 실행 결과
        """
        # 테스트 케이스 조회
        test_case = await TestCaseService.get_by_id(db, test_case_id)
        if not test_case:
            raise ValueError(f"Test case not found: {test_case_id}")

        # 비활성화된 케이스는 실행하지 않음
        if not test_case.is_active:
            raise ValueError(f"Test case is not active: {test_case_id}")

        # 타임아웃 설정
        timeout = timeout_override if timeout_override else test_case.timeout

        try:
            # 타임아웃 적용하여 실행
            if timeout > 0:
                result = await asyncio.wait_for(
                    TestExecutionService._execute_with_retry(db, test_case),
                    timeout=timeout
                )
            else:
                result = await TestExecutionService._execute_with_retry(db, test_case)

            return result

        except asyncio.TimeoutError:
            # 타임아웃 결과 저장
            return await TestResultService.create(
                db=db,
                test_case_id=test_case_id,
                status=ResultStatus.TIMEOUT,
                execution_time=float(timeout),
                error_message=f"Execution timed out after {timeout} seconds",
                request_data=test_case.protocol_config
            )

        except Exception as e:
            # 예상치 못한 오류 결과 저장
            return await TestResultService.create(
                db=db,
                test_case_id=test_case_id,
                status=ResultStatus.ERROR,
                execution_time=0.0,
                error_message=str(e),
                error_stacktrace=None,
                request_data=test_case.protocol_config
            )

    @staticmethod
    async def _execute_with_retry(
        db: AsyncSession,
        test_case: TestCase
    ) -> TestResult:
        """
        재시도 로직을 포함한 테스트 실행

        Args:
            db: AsyncSession
            test_case: 테스트 케이스

        Returns:
            TestResult: 실행 결과
        """
        retry_count = test_case.retry_count if test_case.retry_count > 0 else 1

        @retry(
            stop=stop_after_attempt(retry_count),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            retry=retry_if_exception_type(Exception),
            reraise=True
        )
        async def execute_with_tenacity():
            return await TestExecutionService._execute_single(db, test_case)

        try:
            return await execute_with_tenacity()
        except Exception as e:
            # 재시도 실패 시 ERROR 결과 반환
            return await TestResultService.create(
                db=db,
                test_case_id=test_case.id,
                status=ResultStatus.ERROR,
                execution_time=0.0,
                error_message=f"All retry attempts failed: {str(e)}",
                request_data=test_case.protocol_config
            )

    @staticmethod
    async def _execute_single(
        db: AsyncSession,
        test_case: TestCase
    ) -> TestResult:
        """
        단일 테스트 실행 (재시도 없음)

        Args:
            db: AsyncSession
            test_case: 테스트 케이스

        Returns:
            TestResult: 실행 결과
        """
        start_time = time.time()

        try:
            # 1. 프로토콜 어댑터 선택 및 실행
            adapter_response = await TestExecutionService._call_adapter(test_case)

            execution_time = time.time() - start_time

            # 2. 어댑터 호출 실패
            if not adapter_response.success:
                return await TestResultService.create(
                    db=db,
                    test_case_id=test_case.id,
                    status=ResultStatus.ERROR,
                    execution_time=execution_time,
                    error_message=adapter_response.error_message,
                    error_stacktrace=None,
                    request_data=test_case.protocol_config,
                    response_data=adapter_response.data
                )

            # 3. 검증 규칙 적용
            validation_results = await TestExecutionService._apply_validations(
                test_case,
                adapter_response.data
            )

            # 4. 검증 성공 여부 판단
            all_passed = all(vr.get("success", False) for vr in validation_results)

            # 5. 결과 저장
            return await TestResultService.create(
                db=db,
                test_case_id=test_case.id,
                status=ResultStatus.SUCCESS if all_passed else ResultStatus.FAIL,
                execution_time=execution_time,
                error_message=None if all_passed else "Validation failed",
                request_data=test_case.protocol_config,
                response_data=adapter_response.data,
                validation_results={"validations": validation_results}
            )

        except Exception as e:
            execution_time = time.time() - start_time
            return await TestResultService.create(
                db=db,
                test_case_id=test_case.id,
                status=ResultStatus.ERROR,
                execution_time=execution_time,
                error_message=str(e),
                request_data=test_case.protocol_config
            )

    @staticmethod
    async def _call_adapter(test_case: TestCase):
        """
        프로토콜 실행 - Direct HTTP 요청

        Args:
            test_case: 테스트 케이스

        Returns:
            AdapterResponse: 실행 응답
        """
        import httpx
        from app.adapters.base import AdapterResponse

        # protocol_config에서 필요한 정보 추출
        config = test_case.protocol_config or {}
        endpoint_url = config.get('endpoint_url', '')
        method = config.get('method', 'POST').upper()
        headers = config.get('headers', {})
        body = config.get('body', '')

        if not endpoint_url:
            response = AdapterResponse(success=False)
            response.error_message = "No endpoint_url in protocol_config"
            return response

        try:
            # HTTP 클라이언트로 직접 요청
            async with httpx.AsyncClient(timeout=test_case.timeout) as client:
                start_time = time.time()

                http_response = await client.request(
                    method=method,
                    url=endpoint_url,
                    headers=headers,
                    content=body
                )

                execution_time = time.time() - start_time

                # 응답 구성
                response = AdapterResponse(success=True)
                response.status_code = http_response.status_code
                response.execution_time = execution_time
                response.data = {
                    'status_code': http_response.status_code,
                    'headers': dict(http_response.headers),
                    'body': http_response.text,
                    'content': http_response.content.decode('utf-8', errors='ignore')
                }

                return response

        except Exception as e:
            response = AdapterResponse(success=False)
            response.error_message = str(e)
            response.error_code = "HTTP_ERROR"
            return response

    @staticmethod
    async def _apply_validations(
        test_case: TestCase,
        response_data: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        검증 규칙 적용

        Args:
            test_case: 테스트 케이스
            response_data: 응답 데이터

        Returns:
            List[Dict]: 검증 결과 리스트
        """
        validation_results = []

        # assertions가 없으면 빈 리스트 반환
        if not test_case.assertions:
            return validation_results

        rules = test_case.assertions if isinstance(test_case.assertions, list) else []

        for rule_config in rules:
            rule_type = rule_config.get("rule_type")
            field = rule_config.get("field")
            expected = rule_config.get("expected_value")
            config = rule_config.get("config", {})

            # 검증 규칙 클래스 가져오기
            rule_class = TestExecutionService.VALIDATION_RULES.get(rule_type.lower() if rule_type else None)
            if not rule_class:
                validation_results.append({
                    "success": False,
                    "message": f"Unknown validation rule: {rule_type}",
                    "rule_type": rule_type,
                })
                continue

            # 검증 규칙 인스턴스 생성
            validator: ValidationRule = rule_class(rule_config=config)

            # 응답 데이터에서 필드 값 추출
            actual = TestExecutionService._extract_field(response_data, field)

            # 검증 수행
            result = validator.validate(actual, expected)

            # 결과 저장
            validation_results.append({
                "success": result.success,
                "message": result.message,
                "rule_type": rule_type,
                "field": field,
                "expected": result.expected,
                "actual": result.actual,
                "details": result.details,
            })

        return validation_results

    @staticmethod
    def _extract_field(data: Optional[Dict[str, Any]], field_path: str) -> Any:
        """
        딕셔너리에서 필드 추출 (점 표기법 지원)

        Args:
            data: 데이터 딕셔너리
            field_path: 필드 경로 (예: "user.name")

        Returns:
            추출된 값
        """
        if data is None:
            return None

        keys = field_path.split(".")
        current = data

        for key in keys:
            if isinstance(current, dict):
                current = current.get(key)
            else:
                return None

        return current
