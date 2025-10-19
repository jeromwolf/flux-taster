"""
TestSuite CRUD Service - 비동기 CRUD 작업
"""
from typing import List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.test_suite import TestSuite


class TestSuiteService:
    """TestSuite CRUD 서비스"""

    @staticmethod
    async def create(
        db: AsyncSession,
        name: str,
        service_type: str,
        description: Optional[str] = None,
        parent_id: Optional[int] = None,
        tags: Optional[str] = None,
        is_active: bool = True
    ) -> TestSuite:
        """테스트 스위트 생성"""
        suite = TestSuite(
            name=name,
            description=description,
            parent_id=parent_id,
            service_type=service_type,
            tags=tags,
            is_active=is_active
        )
        db.add(suite)
        await db.commit()
        await db.refresh(suite)
        return suite

    @staticmethod
    async def get_by_id(db: AsyncSession, suite_id: int) -> Optional[TestSuite]:
        """ID로 테스트 스위트 조회"""
        stmt = (
            select(TestSuite)
            .options(selectinload(TestSuite.children))
            .options(selectinload(TestSuite.parent))
            .options(selectinload(TestSuite.test_cases))
            .where(TestSuite.id == suite_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        service_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> List[TestSuite]:
        """모든 테스트 스위트 조회 (필터링 지원)"""
        stmt = select(TestSuite).options(selectinload(TestSuite.children))

        # 필터링
        if service_type:
            stmt = stmt.where(TestSuite.service_type == service_type)
        if is_active is not None:
            stmt = stmt.where(TestSuite.is_active == is_active)

        # 페이지네이션
        stmt = stmt.offset(skip).limit(limit)

        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_root_suites(db: AsyncSession) -> List[TestSuite]:
        """최상위 레벨 스위트 조회 (parent_id가 None인 것들)"""
        stmt = (
            select(TestSuite)
            .options(selectinload(TestSuite.children))
            .where(TestSuite.parent_id.is_(None))
            .order_by(TestSuite.name)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_children(db: AsyncSession, parent_id: int) -> List[TestSuite]:
        """특정 스위트의 자식 스위트들 조회"""
        stmt = (
            select(TestSuite)
            .options(selectinload(TestSuite.children))
            .where(TestSuite.parent_id == parent_id)
            .order_by(TestSuite.name)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_tree(db: AsyncSession, suite_id: int) -> Optional[TestSuite]:
        """계층형 트리 조회 (재귀적으로 모든 자식 포함)"""
        # 먼저 해당 스위트 조회
        suite = await TestSuiteService.get_by_id(db, suite_id)
        if not suite:
            return None

        # 자식들을 재귀적으로 로드 (이미 selectinload로 로드됨)
        return suite

    @staticmethod
    async def update(
        db: AsyncSession,
        suite_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        service_type: Optional[str] = None,
        parent_id: Optional[int] = None,
        tags: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> Optional[TestSuite]:
        """테스트 스위트 수정"""
        suite = await TestSuiteService.get_by_id(db, suite_id)
        if not suite:
            return None

        if name is not None:
            suite.name = name
        if description is not None:
            suite.description = description
        if service_type is not None:
            suite.service_type = service_type
        if parent_id is not None:
            suite.parent_id = parent_id
        if tags is not None:
            suite.tags = tags
        if is_active is not None:
            suite.is_active = is_active

        await db.commit()
        await db.refresh(suite)
        return suite

    @staticmethod
    async def delete(db: AsyncSession, suite_id: int) -> bool:
        """테스트 스위트 삭제 (CASCADE로 자식들도 삭제됨)"""
        suite = await TestSuiteService.get_by_id(db, suite_id)
        if not suite:
            return False

        await db.delete(suite)
        await db.commit()
        return True

    @staticmethod
    async def count(
        db: AsyncSession,
        service_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> int:
        """테스트 스위트 개수 조회"""
        stmt = select(func.count(TestSuite.id))

        if service_type:
            stmt = stmt.where(TestSuite.service_type == service_type)
        if is_active is not None:
            stmt = stmt.where(TestSuite.is_active == is_active)

        result = await db.execute(stmt)
        return result.scalar_one()

    @staticmethod
    async def search_by_name(
        db: AsyncSession,
        name: str,
        limit: int = 20
    ) -> List[TestSuite]:
        """이름으로 테스트 스위트 검색 (LIKE)"""
        stmt = (
            select(TestSuite)
            .where(TestSuite.name.ilike(f"%{name}%"))
            .order_by(TestSuite.name)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())
