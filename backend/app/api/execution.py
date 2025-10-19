"""
Execution API Router - 테스트 실행 및 결과 조회
"""
from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services import (
    TestExecutionService,
    BatchExecutionService,
    TestResultService,
    TestCaseService,
    TestSuiteService
)
from app.models.test_result import ResultStatus
from app.schemas.taster import (
    ExecutionRequest,
    BatchExecutionRequest,
    TestResultResponse,
    SuccessRateResponse,
    StatisticsSummaryResponse,
    MessageResponse
)

router = APIRouter(prefix="/api/taster/execute", tags=["Execution"])


@router.post("/{case_id}", response_model=TestResultResponse)
async def execute_single_case(
    case_id: int,
    request: ExecutionRequest = ExecutionRequest(),
    db: AsyncSession = Depends(get_db)
):
    """
    단일 테스트 케이스 실행 (동기)

    Args:
        case_id: 테스트 케이스 ID
        request: 실행 요청 (타임아웃 재정의 가능)
        db: 데이터베이스 세션

    Returns:
        TestResultResponse: 실행 결과
    """
    # 테스트 케이스 존재 확인
    test_case = await TestCaseService.get_by_id(db, case_id)
    if not test_case:
        raise HTTPException(status_code=404, detail=f"Test case not found: {case_id}")

    # 테스트 실행
    result = await TestExecutionService.execute_test_case(
        db=db,
        test_case_id=case_id,
        timeout_override=request.timeout_override
    )

    return result


async def _run_batch_execution(
    db: AsyncSession,
    suite_id: int,
    parallel: bool,
    max_concurrency: int
):
    """백그라운드 일괄 실행 (WebSocket 없이)"""
    await BatchExecutionService.execute_suite(
        db=db,
        suite_id=suite_id,
        parallel=parallel,
        max_concurrency=max_concurrency
    )


@router.post("/suite/{suite_id}", response_model=MessageResponse)
async def execute_suite(
    suite_id: int,
    request: BatchExecutionRequest = BatchExecutionRequest(),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db)
):
    """
    스위트 일괄 실행 (백그라운드 태스크)

    Args:
        suite_id: 테스트 스위트 ID
        request: 일괄 실행 요청
        background_tasks: FastAPI 백그라운드 태스크
        db: 데이터베이스 세션

    Returns:
        MessageResponse: 실행 시작 메시지
    """
    # 스위트 존재 확인
    suite = await TestSuiteService.get_by_id(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail=f"Test suite not found: {suite_id}")

    # 백그라운드 태스크로 실행
    background_tasks.add_task(
        _run_batch_execution,
        db,
        suite_id,
        request.parallel,
        request.max_concurrency
    )

    return MessageResponse(
        message="Suite execution started in background",
        detail=f"Suite ID: {suite_id}, Parallel: {request.parallel}"
    )


# ============================================
# 결과 조회 엔드포인트
# ============================================

results_router = APIRouter(prefix="/api/taster/results", tags=["Results"])


@results_router.get("", response_model=List[TestResultResponse])
async def get_results(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    test_case_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None, pattern="^(SUCCESS|FAIL|ERROR|TIMEOUT)$"),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 결과 목록 조회

    Args:
        skip: 건너뛸 개수
        limit: 최대 조회 개수
        test_case_id: 테스트 케이스 ID 필터
        status: 상태 필터 (SUCCESS, FAIL, ERROR, TIMEOUT)
        start_date: 시작 날짜 필터
        end_date: 종료 날짜 필터
        db: 데이터베이스 세션

    Returns:
        List[TestResultResponse]: 결과 목록
    """
    # status 문자열을 Enum으로 변환
    status_enum = None
    if status:
        try:
            status_enum = ResultStatus(status)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status: {status}"
            )

    results = await TestResultService.get_all(
        db=db,
        skip=skip,
        limit=limit,
        test_case_id=test_case_id,
        status=status_enum,
        start_date=start_date,
        end_date=end_date
    )

    return results


@results_router.get("/{result_id}", response_model=TestResultResponse)
async def get_result(
    result_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 결과 상세 조회

    Args:
        result_id: 결과 ID
        db: 데이터베이스 세션

    Returns:
        TestResultResponse: 결과 정보
    """
    result = await TestResultService.get_by_id(db, result_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Test result not found: {result_id}")
    return result


@results_router.get("/case/{case_id}", response_model=List[TestResultResponse])
async def get_results_by_case(
    case_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db)
):
    """
    특정 테스트 케이스의 실행 이력 조회

    Args:
        case_id: 테스트 케이스 ID
        skip: 건너뛸 개수
        limit: 최대 조회 개수
        db: 데이터베이스 세션

    Returns:
        List[TestResultResponse]: 실행 이력
    """
    # 테스트 케이스 존재 확인
    test_case = await TestCaseService.get_by_id(db, case_id)
    if not test_case:
        raise HTTPException(status_code=404, detail=f"Test case not found: {case_id}")

    results = await TestResultService.get_by_test_case(
        db=db,
        test_case_id=case_id,
        skip=skip,
        limit=limit
    )

    return results


@results_router.get("/case/{case_id}/latest", response_model=TestResultResponse)
async def get_latest_result(
    case_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    특정 테스트 케이스의 최신 결과 조회

    Args:
        case_id: 테스트 케이스 ID
        db: 데이터베이스 세션

    Returns:
        TestResultResponse: 최신 결과
    """
    result = await TestResultService.get_latest_by_case(db, case_id)
    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No results found for test case: {case_id}"
        )
    return result


# ============================================
# 통계 엔드포인트
# ============================================

stats_router = APIRouter(prefix="/api/taster/stats", tags=["Statistics"])


@stats_router.get("/success-rate", response_model=SuccessRateResponse)
async def get_success_rate(
    test_case_id: Optional[int] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    성공률 조회

    Args:
        test_case_id: 테스트 케이스 ID (전체 또는 특정 케이스)
        start_date: 시작 날짜
        end_date: 종료 날짜
        db: 데이터베이스 세션

    Returns:
        SuccessRateResponse: 성공률 정보
    """
    success_rate = await TestResultService.get_success_rate(
        db=db,
        test_case_id=test_case_id,
        start_date=start_date,
        end_date=end_date
    )

    return SuccessRateResponse(**success_rate)


@stats_router.get("/summary", response_model=StatisticsSummaryResponse)
async def get_statistics_summary(
    days: int = Query(7, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    통계 요약 조회 (최근 N일)

    Args:
        days: 조회할 일수 (기본: 7일)
        db: 데이터베이스 세션

    Returns:
        StatisticsSummaryResponse: 통계 요약
    """
    summary = await TestResultService.get_statistics_summary(
        db=db,
        days=days
    )

    return StatisticsSummaryResponse(**summary)


@stats_router.delete("/{result_id}", response_model=MessageResponse)
async def delete_result(
    result_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 결과 삭제

    Args:
        result_id: 결과 ID
        db: 데이터베이스 세션

    Returns:
        MessageResponse: 삭제 결과 메시지
    """
    success = await TestResultService.delete(db, result_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Test result not found: {result_id}")

    return MessageResponse(
        message="Test result deleted successfully",
        detail=f"Result ID: {result_id}"
    )
