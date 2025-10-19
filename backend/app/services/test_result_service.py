"""
TestResult CRUD Service - 비동기 CRUD 작업 및 통계
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import select, func, and_, cast, Float
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.test_result import TestResult, ResultStatus


class TestResultService:
    """TestResult CRUD 서비스"""

    @staticmethod
    async def create(
        db: AsyncSession,
        test_case_id: int,
        status: ResultStatus,
        execution_time: float,
        error_message: Optional[str] = None,
        error_stacktrace: Optional[str] = None,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        validation_results: Optional[Dict[str, Any]] = None
    ) -> TestResult:
        """테스트 결과 생성"""
        result = TestResult(
            test_case_id=test_case_id,
            status=status,
            execution_time=execution_time,
            error_message=error_message,
            error_stacktrace=error_stacktrace,
            request_data=request_data,
            response_data=response_data,
            validation_results=validation_results,
            executed_at=datetime.utcnow()
        )
        db.add(result)
        await db.commit()
        await db.refresh(result)
        return result

    @staticmethod
    async def get_by_id(db: AsyncSession, result_id: int) -> Optional[TestResult]:
        """ID로 테스트 결과 조회"""
        stmt = (
            select(TestResult)
            .options(selectinload(TestResult.test_case))
            .where(TestResult.id == result_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        test_case_id: Optional[int] = None,
        status: Optional[ResultStatus] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[TestResult]:
        """모든 테스트 결과 조회 (필터링 지원)"""
        stmt = (
            select(TestResult)
            .options(selectinload(TestResult.test_case))
        )

        # 필터링
        if test_case_id:
            stmt = stmt.where(TestResult.test_case_id == test_case_id)
        if status:
            stmt = stmt.where(TestResult.status == status)
        if start_date:
            stmt = stmt.where(TestResult.executed_at >= start_date)
        if end_date:
            stmt = stmt.where(TestResult.executed_at <= end_date)

        # 정렬 (최신순)
        stmt = stmt.order_by(TestResult.executed_at.desc())

        # 페이지네이션
        stmt = stmt.offset(skip).limit(limit)

        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_by_test_case(
        db: AsyncSession,
        test_case_id: int,
        skip: int = 0,
        limit: int = 50
    ) -> List[TestResult]:
        """특정 테스트 케이스의 실행 이력 조회"""
        return await TestResultService.get_all(
            db=db,
            test_case_id=test_case_id,
            skip=skip,
            limit=limit
        )

    @staticmethod
    async def get_latest_by_case(
        db: AsyncSession,
        test_case_id: int
    ) -> Optional[TestResult]:
        """특정 테스트 케이스의 최신 결과 조회"""
        stmt = (
            select(TestResult)
            .options(selectinload(TestResult.test_case))
            .where(TestResult.test_case_id == test_case_id)
            .order_by(TestResult.executed_at.desc())
            .limit(1)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_date_range(
        db: AsyncSession,
        start_date: datetime,
        end_date: datetime,
        limit: int = 1000
    ) -> List[TestResult]:
        """날짜 범위로 테스트 결과 조회"""
        return await TestResultService.get_all(
            db=db,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )

    @staticmethod
    async def delete(db: AsyncSession, result_id: int) -> bool:
        """테스트 결과 삭제"""
        result = await TestResultService.get_by_id(db, result_id)
        if not result:
            return False

        await db.delete(result)
        await db.commit()
        return True

    @staticmethod
    async def count(
        db: AsyncSession,
        test_case_id: Optional[int] = None,
        status: Optional[ResultStatus] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> int:
        """테스트 결과 개수 조회"""
        stmt = select(func.count(TestResult.id))

        if test_case_id:
            stmt = stmt.where(TestResult.test_case_id == test_case_id)
        if status:
            stmt = stmt.where(TestResult.status == status)
        if start_date:
            stmt = stmt.where(TestResult.executed_at >= start_date)
        if end_date:
            stmt = stmt.where(TestResult.executed_at <= end_date)

        result = await db.execute(stmt)
        return result.scalar_one()

    # ============================================
    # 통계 관련 메서드
    # ============================================

    @staticmethod
    async def get_success_rate(
        db: AsyncSession,
        test_case_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """성공률 조회"""
        total = await TestResultService.count(
            db=db,
            test_case_id=test_case_id,
            start_date=start_date,
            end_date=end_date
        )

        if total == 0:
            return {
                "total": 0,
                "success": 0,
                "fail": 0,
                "error": 0,
                "timeout": 0,
                "success_rate": 0.0
            }

        success = await TestResultService.count(
            db=db,
            test_case_id=test_case_id,
            status=ResultStatus.SUCCESS,
            start_date=start_date,
            end_date=end_date
        )

        fail = await TestResultService.count(
            db=db,
            test_case_id=test_case_id,
            status=ResultStatus.FAIL,
            start_date=start_date,
            end_date=end_date
        )

        error = await TestResultService.count(
            db=db,
            test_case_id=test_case_id,
            status=ResultStatus.ERROR,
            start_date=start_date,
            end_date=end_date
        )

        timeout = await TestResultService.count(
            db=db,
            test_case_id=test_case_id,
            status=ResultStatus.TIMEOUT,
            start_date=start_date,
            end_date=end_date
        )

        success_rate = (success / total * 100) if total > 0 else 0.0

        return {
            "total": total,
            "success": success,
            "fail": fail,
            "error": error,
            "timeout": timeout,
            "success_rate": round(success_rate, 2)
        }

    @staticmethod
    async def get_average_execution_time(
        db: AsyncSession,
        test_case_id: Optional[int] = None,
        status: Optional[ResultStatus] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> float:
        """평균 실행 시간 조회"""
        stmt = select(func.avg(TestResult.execution_time))

        if test_case_id:
            stmt = stmt.where(TestResult.test_case_id == test_case_id)
        if status:
            stmt = stmt.where(TestResult.status == status)
        if start_date:
            stmt = stmt.where(TestResult.executed_at >= start_date)
        if end_date:
            stmt = stmt.where(TestResult.executed_at <= end_date)

        result = await db.execute(stmt)
        avg_time = result.scalar_one()
        return float(avg_time) if avg_time else 0.0

    @staticmethod
    async def get_count_by_status(
        db: AsyncSession,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, int]:
        """상태별 개수 조회"""
        counts = {}
        for status in ResultStatus:
            count = await TestResultService.count(
                db=db,
                status=status,
                start_date=start_date,
                end_date=end_date
            )
            counts[status.value] = count
        return counts

    @staticmethod
    async def get_recent_results(
        db: AsyncSession,
        limit: int = 10
    ) -> List[TestResult]:
        """최근 실행 결과 조회"""
        return await TestResultService.get_all(
            db=db,
            limit=limit
        )

    @staticmethod
    async def get_statistics_summary(
        db: AsyncSession,
        days: int = 7
    ) -> Dict[str, Any]:
        """통계 요약 조회 (최근 N일)"""
        start_date = datetime.utcnow() - timedelta(days=days)

        success_rate = await TestResultService.get_success_rate(
            db=db,
            start_date=start_date
        )

        avg_time = await TestResultService.get_average_execution_time(
            db=db,
            status=ResultStatus.SUCCESS,
            start_date=start_date
        )

        count_by_status = await TestResultService.get_count_by_status(
            db=db,
            start_date=start_date
        )

        return {
            "period_days": days,
            "start_date": start_date.isoformat(),
            "success_rate": success_rate,
            "average_execution_time": round(avg_time, 3),
            "count_by_status": count_by_status
        }
