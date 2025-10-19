"""
Batch Execution Service - 일괄 테스트 실행 서비스
"""
import asyncio
from typing import List, Dict, Any, Optional, Callable
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.test_result import TestResult
from app.services.test_case_service import TestCaseService
from app.services.execution_service import TestExecutionService


class ExecutionProgress:
    """실행 진행 상황 추적"""

    def __init__(self, total: int):
        """
        Args:
            total: 전체 테스트 케이스 수
        """
        self.total = total
        self.completed = 0
        self.success = 0
        self.failed = 0
        self.error = 0
        self.timeout = 0
        self.current_case_id: Optional[int] = None
        self.current_case_name: Optional[str] = None

    def get_progress(self) -> Dict[str, Any]:
        """
        진행 상황 딕셔너리 반환

        Returns:
            Dict: 진행 상황 정보
        """
        progress_percent = (self.completed / self.total * 100) if self.total > 0 else 0

        return {
            "total": self.total,
            "completed": self.completed,
            "success": self.success,
            "failed": self.failed,
            "error": self.error,
            "timeout": self.timeout,
            "progress_percent": round(progress_percent, 2),
            "current_case_id": self.current_case_id,
            "current_case_name": self.current_case_name,
        }


class BatchExecutionService:
    """
    일괄 테스트 실행 서비스

    스위트 단위 또는 여러 케이스 일괄 실행
    """

    @staticmethod
    async def execute_suite(
        db: AsyncSession,
        suite_id: int,
        parallel: bool = False,
        max_concurrency: int = 5,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> List[TestResult]:
        """
        스위트의 모든 테스트 케이스 실행

        Args:
            db: AsyncSession
            suite_id: 테스트 스위트 ID
            parallel: 병렬 실행 여부 (기본: False - 순차 실행)
            max_concurrency: 병렬 실행 시 최대 동시 실행 수 (기본: 5)
            progress_callback: 진행 상황 콜백 함수 (선택)

        Returns:
            List[TestResult]: 실행 결과 리스트
        """
        # 스위트에 속한 모든 활성화된 테스트 케이스 조회
        test_cases = await TestCaseService.get_by_suite(
            db=db,
            suite_id=suite_id,
            is_active=True
        )

        if not test_cases:
            return []

        # 케이스 ID 리스트 생성
        case_ids = [case.id for case in test_cases]

        # 일괄 실행
        return await BatchExecutionService.execute_cases(
            db=db,
            case_ids=case_ids,
            parallel=parallel,
            max_concurrency=max_concurrency,
            progress_callback=progress_callback
        )

    @staticmethod
    async def execute_cases(
        db: AsyncSession,
        case_ids: List[int],
        parallel: bool = False,
        max_concurrency: int = 5,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> List[TestResult]:
        """
        여러 테스트 케이스 일괄 실행

        Args:
            db: AsyncSession
            case_ids: 테스트 케이스 ID 리스트
            parallel: 병렬 실행 여부 (기본: False - 순차 실행)
            max_concurrency: 병렬 실행 시 최대 동시 실행 수 (기본: 5)
            progress_callback: 진행 상황 콜백 함수 (선택)

        Returns:
            List[TestResult]: 실행 결과 리스트
        """
        if not case_ids:
            return []

        # 진행 상황 추적 초기화
        progress = ExecutionProgress(total=len(case_ids))

        # 초기 진행 상황 알림
        if progress_callback:
            progress_callback(progress.get_progress())

        if parallel:
            # 병렬 실행
            results = await BatchExecutionService._execute_parallel(
                db=db,
                case_ids=case_ids,
                max_concurrency=max_concurrency,
                progress=progress,
                progress_callback=progress_callback
            )
        else:
            # 순차 실행
            results = await BatchExecutionService._execute_sequential(
                db=db,
                case_ids=case_ids,
                progress=progress,
                progress_callback=progress_callback
            )

        # 최종 진행 상황 알림
        if progress_callback:
            progress_callback(progress.get_progress())

        return results

    @staticmethod
    async def _execute_sequential(
        db: AsyncSession,
        case_ids: List[int],
        progress: ExecutionProgress,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> List[TestResult]:
        """
        순차 실행

        Args:
            db: AsyncSession
            case_ids: 테스트 케이스 ID 리스트
            progress: 진행 상황 추적 객체
            progress_callback: 진행 상황 콜백 함수

        Returns:
            List[TestResult]: 실행 결과 리스트
        """
        results = []

        for case_id in case_ids:
            # 현재 케이스 정보 조회
            test_case = await TestCaseService.get_by_id(db, case_id)
            if not test_case:
                continue

            # 진행 상황 업데이트
            progress.current_case_id = case_id
            progress.current_case_name = test_case.name

            if progress_callback:
                progress_callback(progress.get_progress())

            # 테스트 실행
            result = await TestExecutionService.execute_test_case(db, case_id)
            results.append(result)

            # 진행 상황 업데이트
            progress.completed += 1
            BatchExecutionService._update_progress_status(progress, result)

            if progress_callback:
                progress_callback(progress.get_progress())

        return results

    @staticmethod
    async def _execute_parallel(
        db: AsyncSession,
        case_ids: List[int],
        max_concurrency: int,
        progress: ExecutionProgress,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> List[TestResult]:
        """
        병렬 실행

        Args:
            db: AsyncSession
            case_ids: 테스트 케이스 ID 리스트
            max_concurrency: 최대 동시 실행 수
            progress: 진행 상황 추적 객체
            progress_callback: 진행 상황 콜백 함수

        Returns:
            List[TestResult]: 실행 결과 리스트
        """
        results = []
        semaphore = asyncio.Semaphore(max_concurrency)

        async def execute_with_semaphore(case_id: int) -> TestResult:
            """세마포어를 사용한 동시 실행 제한"""
            async with semaphore:
                # 현재 케이스 정보 조회
                test_case = await TestCaseService.get_by_id(db, case_id)
                if not test_case:
                    return None

                # 진행 상황 업데이트
                progress.current_case_id = case_id
                progress.current_case_name = test_case.name

                if progress_callback:
                    progress_callback(progress.get_progress())

                # 테스트 실행
                result = await TestExecutionService.execute_test_case(db, case_id)

                # 진행 상황 업데이트
                progress.completed += 1
                BatchExecutionService._update_progress_status(progress, result)

                if progress_callback:
                    progress_callback(progress.get_progress())

                return result

        # 모든 케이스 병렬 실행
        tasks = [execute_with_semaphore(case_id) for case_id in case_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 예외 처리
        valid_results = [r for r in results if isinstance(r, TestResult)]

        return valid_results

    @staticmethod
    def _update_progress_status(progress: ExecutionProgress, result: TestResult):
        """
        진행 상황 상태 업데이트

        Args:
            progress: 진행 상황 추적 객체
            result: 테스트 결과
        """
        from app.models.test_result import ResultStatus

        if result.status == ResultStatus.SUCCESS:
            progress.success += 1
        elif result.status == ResultStatus.FAIL:
            progress.failed += 1
        elif result.status == ResultStatus.ERROR:
            progress.error += 1
        elif result.status == ResultStatus.TIMEOUT:
            progress.timeout += 1

    @staticmethod
    async def cancel_execution(task: asyncio.Task):
        """
        실행 취소

        Args:
            task: 실행 중인 asyncio.Task
        """
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
