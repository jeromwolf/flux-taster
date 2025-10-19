"""
Test Case API Router
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services import TestCaseService, TestSuiteService
from app.schemas.taster import (
    TestCaseCreate,
    TestCaseUpdate,
    TestCaseResponse,
    MessageResponse
)

router = APIRouter(prefix="/api/taster/cases", tags=["Test Cases"])


@router.get("", response_model=List[TestCaseResponse])
async def get_cases(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    suite_id: Optional[int] = Query(None),
    protocol: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    priority: Optional[int] = Query(None, ge=1, le=10),
    tag: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    케이스 목록 조회

    Args:
        skip: 건너뛸 개수
        limit: 최대 조회 개수
        suite_id: 스위트 ID 필터
        protocol: 프로토콜 타입 필터 (SOAP, REST, gRPC)
        is_active: 활성화 상태 필터
        priority: 우선순위 필터
        tag: 태그 검색
        db: 데이터베이스 세션

    Returns:
        List[TestCaseResponse]: 케이스 목록
    """
    # 태그 검색이 있는 경우
    if tag:
        cases = await TestCaseService.search_by_tag(
            db=db,
            tag=tag,
            limit=limit
        )
    else:
        cases = await TestCaseService.get_all(
            db=db,
            skip=skip,
            limit=limit,
            suite_id=suite_id,
            protocol=protocol,
            is_active=is_active,
            priority=priority
        )

    return cases


@router.get("/search", response_model=List[TestCaseResponse])
async def search_cases(
    name: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    이름으로 케이스 검색

    Args:
        name: 검색할 이름
        limit: 최대 조회 개수
        db: 데이터베이스 세션

    Returns:
        List[TestCaseResponse]: 검색된 케이스 목록
    """
    cases = await TestCaseService.search_by_name(
        db=db,
        name=name,
        limit=limit
    )
    return cases


@router.get("/{case_id}", response_model=TestCaseResponse)
async def get_case(
    case_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    케이스 상세 조회

    Args:
        case_id: 케이스 ID
        db: 데이터베이스 세션

    Returns:
        TestCaseResponse: 케이스 정보
    """
    case = await TestCaseService.get_by_id(db, case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Test case not found: {case_id}")
    return case


@router.post("", response_model=TestCaseResponse, status_code=201)
async def create_case(
    case: TestCaseCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    케이스 생성

    Args:
        case: 케이스 생성 데이터
        db: 데이터베이스 세션

    Returns:
        TestCaseResponse: 생성된 케이스
    """
    # suite_id 검증
    suite = await TestSuiteService.get_by_id(db, case.suite_id)
    if not suite:
        raise HTTPException(
            status_code=400,
            detail=f"Test suite not found: {case.suite_id}"
        )

    new_case = await TestCaseService.create(
        db=db,
        suite_id=case.suite_id,
        name=case.name,
        protocol=case.protocol,
        protocol_config=case.protocol_config,
        description=case.description,
        priority=case.priority,
        timeout=case.timeout,
        retry_count=case.retry_count,
        assertions=case.assertions,
        tags=case.tags,
        is_active=case.is_active
    )
    return new_case


@router.put("/{case_id}", response_model=TestCaseResponse)
async def update_case(
    case_id: int,
    case: TestCaseUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    케이스 수정

    Args:
        case_id: 케이스 ID
        case: 수정 데이터
        db: 데이터베이스 세션

    Returns:
        TestCaseResponse: 수정된 케이스
    """
    updated_case = await TestCaseService.update(
        db=db,
        case_id=case_id,
        name=case.name,
        description=case.description,
        protocol=case.protocol,
        protocol_config=case.protocol_config,
        priority=case.priority,
        timeout=case.timeout,
        retry_count=case.retry_count,
        assertions=case.assertions,
        tags=case.tags,
        is_active=case.is_active
    )

    if not updated_case:
        raise HTTPException(status_code=404, detail=f"Test case not found: {case_id}")

    return updated_case


@router.delete("/{case_id}", response_model=MessageResponse)
async def delete_case(
    case_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    케이스 삭제

    Args:
        case_id: 케이스 ID
        db: 데이터베이스 세션

    Returns:
        MessageResponse: 삭제 결과 메시지
    """
    success = await TestCaseService.delete(db, case_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Test case not found: {case_id}")

    return MessageResponse(
        message="Test case deleted successfully",
        detail=f"Case ID: {case_id}"
    )


@router.post("/{case_id}/copy", response_model=TestCaseResponse, status_code=201)
async def copy_case(
    case_id: int,
    new_name: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    케이스 복사

    Args:
        case_id: 복사할 케이스 ID
        new_name: 새 케이스 이름 (선택)
        db: 데이터베이스 세션

    Returns:
        TestCaseResponse: 복사된 케이스
    """
    copied_case = await TestCaseService.copy(
        db=db,
        case_id=case_id,
        new_name=new_name
    )

    if not copied_case:
        raise HTTPException(status_code=404, detail=f"Test case not found: {case_id}")

    return copied_case


@router.get("/suite/{suite_id}", response_model=List[TestCaseResponse])
async def get_cases_by_suite(
    suite_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    특정 스위트의 케이스 목록 조회

    Args:
        suite_id: 스위트 ID
        skip: 건너뛸 개수
        limit: 최대 조회 개수
        db: 데이터베이스 세션

    Returns:
        List[TestCaseResponse]: 케이스 목록
    """
    # 스위트 존재 확인
    suite = await TestSuiteService.get_by_id(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail=f"Test suite not found: {suite_id}")

    cases = await TestCaseService.get_by_suite(
        db=db,
        suite_id=suite_id,
        skip=skip,
        limit=limit
    )
    return cases
