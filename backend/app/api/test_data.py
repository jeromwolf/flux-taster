"""
Test Data API Router
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services import TestDataService
from app.models.test_data import DataType
from app.schemas.taster import (
    TestDataCreate,
    TestDataUpdate,
    TestDataResponse,
    MessageResponse
)

router = APIRouter(prefix="/api/taster/data", tags=["Test Data"])


@router.get("", response_model=List[TestDataResponse])
async def get_test_data_list(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    data_type: Optional[str] = Query(None, pattern="^(NORMAL|BOUNDARY|ERROR)$"),
    service_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 데이터 목록 조회

    Args:
        skip: 건너뛸 개수
        limit: 최대 조회 개수
        data_type: 데이터 타입 필터 (NORMAL, BOUNDARY, ERROR)
        service_type: 서비스 타입 필터
        is_active: 활성화 상태 필터
        db: 데이터베이스 세션

    Returns:
        List[TestDataResponse]: 테스트 데이터 목록
    """
    # data_type 문자열을 Enum으로 변환
    data_type_enum = None
    if data_type:
        try:
            data_type_enum = DataType(data_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid data_type: {data_type}"
            )

    test_data_list = await TestDataService.get_all(
        db=db,
        skip=skip,
        limit=limit,
        data_type=data_type_enum,
        service_type=service_type,
        is_active=is_active
    )
    return test_data_list


@router.get("/search", response_model=List[TestDataResponse])
async def search_test_data(
    name: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    이름으로 테스트 데이터 검색

    Args:
        name: 검색할 이름
        limit: 최대 조회 개수
        db: 데이터베이스 세션

    Returns:
        List[TestDataResponse]: 검색된 테스트 데이터 목록
    """
    test_data_list = await TestDataService.search_by_name(
        db=db,
        name=name,
        limit=limit
    )
    return test_data_list


@router.get("/{data_id}", response_model=TestDataResponse)
async def get_test_data(
    data_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 데이터 상세 조회

    Args:
        data_id: 데이터 ID
        db: 데이터베이스 세션

    Returns:
        TestDataResponse: 테스트 데이터 정보
    """
    test_data = await TestDataService.get_by_id(db, data_id)
    if not test_data:
        raise HTTPException(status_code=404, detail=f"Test data not found: {data_id}")
    return test_data


@router.post("", response_model=TestDataResponse, status_code=201)
async def create_test_data(
    test_data: TestDataCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 데이터 생성

    Args:
        test_data: 테스트 데이터 생성 정보
        db: 데이터베이스 세션

    Returns:
        TestDataResponse: 생성된 테스트 데이터
    """
    # 이름 중복 확인
    existing = await TestDataService.get_by_name(db, test_data.name)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Test data with name '{test_data.name}' already exists"
        )

    # data_type 문자열을 Enum으로 변환
    try:
        data_type_enum = DataType(test_data.data_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid data_type: {test_data.data_type}"
        )

    new_data = await TestDataService.create(
        db=db,
        name=test_data.name,
        data_type=data_type_enum,
        service_type=test_data.service_type,
        data=test_data.data,
        description=test_data.description,
        is_active=test_data.is_active
    )
    return new_data


@router.put("/{data_id}", response_model=TestDataResponse)
async def update_test_data(
    data_id: int,
    test_data: TestDataUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 데이터 수정

    Args:
        data_id: 데이터 ID
        test_data: 수정 데이터
        db: 데이터베이스 세션

    Returns:
        TestDataResponse: 수정된 테스트 데이터
    """
    # 이름 중복 확인 (다른 ID에서 같은 이름 사용)
    if test_data.name:
        existing = await TestDataService.get_by_name(db, test_data.name)
        if existing and existing.id != data_id:
            raise HTTPException(
                status_code=400,
                detail=f"Test data with name '{test_data.name}' already exists"
            )

    # data_type 문자열을 Enum으로 변환
    data_type_enum = None
    if test_data.data_type:
        try:
            data_type_enum = DataType(test_data.data_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid data_type: {test_data.data_type}"
            )

    updated_data = await TestDataService.update(
        db=db,
        data_id=data_id,
        name=test_data.name,
        description=test_data.description,
        data_type=data_type_enum,
        service_type=test_data.service_type,
        data=test_data.data,
        is_active=test_data.is_active
    )

    if not updated_data:
        raise HTTPException(status_code=404, detail=f"Test data not found: {data_id}")

    return updated_data


@router.delete("/{data_id}", response_model=MessageResponse)
async def delete_test_data(
    data_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    테스트 데이터 삭제

    Args:
        data_id: 데이터 ID
        db: 데이터베이스 세션

    Returns:
        MessageResponse: 삭제 결과 메시지
    """
    success = await TestDataService.delete(db, data_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Test data not found: {data_id}")

    return MessageResponse(
        message="Test data deleted successfully",
        detail=f"Data ID: {data_id}"
    )
