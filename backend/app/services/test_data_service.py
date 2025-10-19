"""
TestData CRUD Service - 비동기 CRUD 작업
"""
from typing import List, Optional, Dict, Any
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.test_data import TestData, DataType


class TestDataService:
    """TestData CRUD 서비스"""

    @staticmethod
    async def create(
        db: AsyncSession,
        name: str,
        data_type: DataType,
        service_type: str,
        data: Dict[str, Any],
        description: Optional[str] = None,
        is_active: bool = True
    ) -> TestData:
        """테스트 데이터 생성"""
        test_data = TestData(
            name=name,
            description=description,
            data_type=data_type,
            service_type=service_type,
            data=data,
            is_active=is_active
        )
        db.add(test_data)
        await db.commit()
        await db.refresh(test_data)
        return test_data

    @staticmethod
    async def get_by_id(db: AsyncSession, data_id: int) -> Optional[TestData]:
        """ID로 테스트 데이터 조회"""
        stmt = select(TestData).where(TestData.id == data_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_name(db: AsyncSession, name: str) -> Optional[TestData]:
        """이름으로 테스트 데이터 조회 (unique)"""
        stmt = select(TestData).where(TestData.name == name)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        data_type: Optional[DataType] = None,
        service_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> List[TestData]:
        """모든 테스트 데이터 조회 (필터링 지원)"""
        stmt = select(TestData)

        # 필터링
        if data_type:
            stmt = stmt.where(TestData.data_type == data_type)
        if service_type:
            stmt = stmt.where(TestData.service_type == service_type)
        if is_active is not None:
            stmt = stmt.where(TestData.is_active == is_active)

        # 정렬
        stmt = stmt.order_by(TestData.name)

        # 페이지네이션
        stmt = stmt.offset(skip).limit(limit)

        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_by_type(
        db: AsyncSession,
        data_type: DataType,
        service_type: Optional[str] = None,
        limit: int = 100
    ) -> List[TestData]:
        """데이터 타입으로 테스트 데이터 조회"""
        return await TestDataService.get_all(
            db=db,
            data_type=data_type,
            service_type=service_type,
            limit=limit
        )

    @staticmethod
    async def get_by_service_type(
        db: AsyncSession,
        service_type: str,
        limit: int = 100
    ) -> List[TestData]:
        """서비스 타입으로 테스트 데이터 조회"""
        return await TestDataService.get_all(
            db=db,
            service_type=service_type,
            limit=limit
        )

    @staticmethod
    async def search_by_name(
        db: AsyncSession,
        name: str,
        limit: int = 20
    ) -> List[TestData]:
        """이름으로 테스트 데이터 검색 (LIKE)"""
        stmt = (
            select(TestData)
            .where(TestData.name.ilike(f"%{name}%"))
            .order_by(TestData.name)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def update(
        db: AsyncSession,
        data_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        data_type: Optional[DataType] = None,
        service_type: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        is_active: Optional[bool] = None
    ) -> Optional[TestData]:
        """테스트 데이터 수정"""
        test_data = await TestDataService.get_by_id(db, data_id)
        if not test_data:
            return None

        if name is not None:
            test_data.name = name
        if description is not None:
            test_data.description = description
        if data_type is not None:
            test_data.data_type = data_type
        if service_type is not None:
            test_data.service_type = service_type
        if data is not None:
            test_data.data = data
        if is_active is not None:
            test_data.is_active = is_active

        await db.commit()
        await db.refresh(test_data)
        return test_data

    @staticmethod
    async def delete(db: AsyncSession, data_id: int) -> bool:
        """테스트 데이터 삭제"""
        test_data = await TestDataService.get_by_id(db, data_id)
        if not test_data:
            return False

        await db.delete(test_data)
        await db.commit()
        return True

    @staticmethod
    async def count(
        db: AsyncSession,
        data_type: Optional[DataType] = None,
        service_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> int:
        """테스트 데이터 개수 조회"""
        stmt = select(func.count(TestData.id))

        if data_type:
            stmt = stmt.where(TestData.data_type == data_type)
        if service_type:
            stmt = stmt.where(TestData.service_type == service_type)
        if is_active is not None:
            stmt = stmt.where(TestData.is_active == is_active)

        result = await db.execute(stmt)
        return result.scalar_one()

    @staticmethod
    async def count_by_type(db: AsyncSession) -> Dict[str, int]:
        """데이터 타입별 개수 조회"""
        counts = {}
        for data_type in DataType:
            count = await TestDataService.count(db=db, data_type=data_type)
            counts[data_type.value] = count
        return counts
