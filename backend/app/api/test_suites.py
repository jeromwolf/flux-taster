"""
Test Suite API Router
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services import TestSuiteService
from app.schemas.taster import (
    TestSuiteCreate,
    TestSuiteUpdate,
    TestSuiteResponse,
    MessageResponse
)

router = APIRouter(prefix="/api/taster/suites", tags=["Test Suites"])


@router.get("", response_model=List[TestSuiteResponse])
async def get_suites(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    스위트 목록 조회

    Args:
        skip: 건너뛸 개수
        limit: 최대 조회 개수
        service_type: 서비스 타입 필터
        is_active: 활성화 상태 필터
        db: 데이터베이스 세션

    Returns:
        List[TestSuiteResponse]: 스위트 목록
    """
    suites = await TestSuiteService.get_all(
        db=db,
        skip=skip,
        limit=limit,
        service_type=service_type,
        is_active=is_active
    )
    return suites


@router.get("/{suite_id}", response_model=TestSuiteResponse)
async def get_suite(
    suite_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    스위트 상세 조회

    Args:
        suite_id: 스위트 ID
        db: 데이터베이스 세션

    Returns:
        TestSuiteResponse: 스위트 정보
    """
    suite = await TestSuiteService.get_by_id(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail=f"Test suite not found: {suite_id}")
    return suite


@router.get("/{suite_id}/tree", response_model=TestSuiteResponse)
async def get_suite_tree(
    suite_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    계층형 트리 조회 (자식 스위트 포함)

    Args:
        suite_id: 스위트 ID
        db: 데이터베이스 세션

    Returns:
        TestSuiteResponse: 계층형 스위트 트리
    """
    suite = await TestSuiteService.get_tree(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail=f"Test suite not found: {suite_id}")
    return suite


@router.post("", response_model=TestSuiteResponse, status_code=201)
async def create_suite(
    suite: TestSuiteCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    스위트 생성

    Args:
        suite: 스위트 생성 데이터
        db: 데이터베이스 세션

    Returns:
        TestSuiteResponse: 생성된 스위트
    """
    # parent_id 검증
    if suite.parent_id:
        parent = await TestSuiteService.get_by_id(db, suite.parent_id)
        if not parent:
            raise HTTPException(
                status_code=400,
                detail=f"Parent suite not found: {suite.parent_id}"
            )

    new_suite = await TestSuiteService.create(
        db=db,
        name=suite.name,
        service_type=suite.service_type,
        description=suite.description,
        parent_id=suite.parent_id,
        is_active=suite.is_active,
        tags=suite.tags
    )
    return new_suite


@router.put("/{suite_id}", response_model=TestSuiteResponse)
async def update_suite(
    suite_id: int,
    suite: TestSuiteUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    스위트 수정

    Args:
        suite_id: 스위트 ID
        suite: 수정 데이터
        db: 데이터베이스 세션

    Returns:
        TestSuiteResponse: 수정된 스위트
    """
    # parent_id 검증
    if suite.parent_id:
        parent = await TestSuiteService.get_by_id(db, suite.parent_id)
        if not parent:
            raise HTTPException(
                status_code=400,
                detail=f"Parent suite not found: {suite.parent_id}"
            )

        # 자기 자신을 부모로 설정하는 것 방지
        if suite.parent_id == suite_id:
            raise HTTPException(
                status_code=400,
                detail="Cannot set self as parent"
            )

    updated_suite = await TestSuiteService.update(
        db=db,
        suite_id=suite_id,
        name=suite.name,
        description=suite.description,
        parent_id=suite.parent_id,
        service_type=suite.service_type,
        is_active=suite.is_active,
        tags=suite.tags
    )

    if not updated_suite:
        raise HTTPException(status_code=404, detail=f"Test suite not found: {suite_id}")

    return updated_suite


@router.delete("/{suite_id}", response_model=MessageResponse)
async def delete_suite(
    suite_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    스위트 삭제

    Args:
        suite_id: 스위트 ID
        db: 데이터베이스 세션

    Returns:
        MessageResponse: 삭제 결과 메시지
    """
    success = await TestSuiteService.delete(db, suite_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Test suite not found: {suite_id}")

    return MessageResponse(
        message="Test suite deleted successfully",
        detail=f"Suite ID: {suite_id}"
    )


@router.get("/{suite_id}/children", response_model=List[TestSuiteResponse])
async def get_suite_children(
    suite_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    스위트의 직접 자식 목록 조회

    Args:
        suite_id: 스위트 ID
        db: 데이터베이스 세션

    Returns:
        List[TestSuiteResponse]: 자식 스위트 목록
    """
    children = await TestSuiteService.get_children(db, suite_id)
    return children


@router.get("/root", response_model=List[TestSuiteResponse])
async def get_root_suites(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    최상위 스위트 목록 조회 (parent_id가 없는 스위트)

    Args:
        skip: 건너뛸 개수
        limit: 최대 조회 개수
        db: 데이터베이스 세션

    Returns:
        List[TestSuiteResponse]: 최상위 스위트 목록
    """
    root_suites = await TestSuiteService.get_root_suites(
        db=db,
        skip=skip,
        limit=limit
    )
    return root_suites
