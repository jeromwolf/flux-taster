"""
TestCase CRUD Service - 비동기 CRUD 작업
"""
from typing import List, Optional, Dict, Any
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.test_case import TestCase


class TestCaseService:
    """TestCase CRUD 서비스"""

    @staticmethod
    async def create(
        db: AsyncSession,
        suite_id: int,
        name: str,
        protocol: str,
        protocol_config: Dict[str, Any],
        description: Optional[str] = None,
        priority: int = 5,
        timeout: int = 30,
        retry_count: int = 0,
        assertions: Optional[List[Dict[str, Any]]] = None,
        tags: Optional[str] = None,
        is_active: bool = True
    ) -> TestCase:
        """테스트 케이스 생성 - Protocol Agnostic"""
        test_case = TestCase(
            suite_id=suite_id,
            name=name,
            description=description,
            protocol=protocol,
            protocol_config=protocol_config,
            priority=priority,
            timeout=timeout,
            retry_count=retry_count,
            assertions=assertions or [],
            tags=tags,
            is_active=is_active
        )
        db.add(test_case)
        await db.commit()
        await db.refresh(test_case)
        return test_case

    @staticmethod
    async def get_by_id(db: AsyncSession, case_id: int) -> Optional[TestCase]:
        """ID로 테스트 케이스 조회"""
        stmt = (
            select(TestCase)
            .options(selectinload(TestCase.test_suite))
            .options(selectinload(TestCase.results))
            .where(TestCase.id == case_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        suite_id: Optional[int] = None,
        protocol: Optional[str] = None,
        is_active: Optional[bool] = None,
        priority: Optional[int] = None
    ) -> List[TestCase]:
        """모든 테스트 케이스 조회 (필터링 지원)"""
        stmt = select(TestCase).options(selectinload(TestCase.test_suite))

        # 필터링
        if suite_id:
            stmt = stmt.where(TestCase.suite_id == suite_id)
        if protocol:
            stmt = stmt.where(TestCase.protocol == protocol)
        if is_active is not None:
            stmt = stmt.where(TestCase.is_active == is_active)
        if priority:
            stmt = stmt.where(TestCase.priority == priority)

        # 정렬 (우선순위 오름차순)
        stmt = stmt.order_by(TestCase.priority, TestCase.name)

        # 페이지네이션
        stmt = stmt.offset(skip).limit(limit)

        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_by_suite(
        db: AsyncSession,
        suite_id: int,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None
    ) -> List[TestCase]:
        """특정 스위트의 테스트 케이스들 조회"""
        return await TestCaseService.get_all(
            db=db,
            suite_id=suite_id,
            skip=skip,
            limit=limit,
            is_active=is_active
        )

    @staticmethod
    async def search_by_tag(
        db: AsyncSession,
        tag: str,
        limit: int = 50
    ) -> List[TestCase]:
        """태그로 테스트 케이스 검색"""
        stmt = (
            select(TestCase)
            .options(selectinload(TestCase.test_suite))
            .where(TestCase.tags.ilike(f"%{tag}%"))
            .order_by(TestCase.priority, TestCase.name)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def search_by_name(
        db: AsyncSession,
        name: str,
        limit: int = 20
    ) -> List[TestCase]:
        """이름으로 테스트 케이스 검색 (LIKE)"""
        stmt = (
            select(TestCase)
            .options(selectinload(TestCase.test_suite))
            .where(TestCase.name.ilike(f"%{name}%"))
            .order_by(TestCase.name)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def update(
        db: AsyncSession,
        case_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        protocol: Optional[str] = None,
        protocol_config: Optional[Dict[str, Any]] = None,
        priority: Optional[int] = None,
        timeout: Optional[int] = None,
        retry_count: Optional[int] = None,
        assertions: Optional[List[Dict[str, Any]]] = None,
        tags: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> Optional[TestCase]:
        """테스트 케이스 수정"""
        test_case = await TestCaseService.get_by_id(db, case_id)
        if not test_case:
            return None

        if name is not None:
            test_case.name = name
        if description is not None:
            test_case.description = description
        if protocol is not None:
            test_case.protocol = protocol
        if protocol_config is not None:
            test_case.protocol_config = protocol_config
        if priority is not None:
            test_case.priority = priority
        if timeout is not None:
            test_case.timeout = timeout
        if retry_count is not None:
            test_case.retry_count = retry_count
        if assertions is not None:
            test_case.assertions = assertions
        if tags is not None:
            test_case.tags = tags
        if is_active is not None:
            test_case.is_active = is_active

        await db.commit()
        await db.refresh(test_case)
        return test_case

    @staticmethod
    async def delete(db: AsyncSession, case_id: int) -> bool:
        """테스트 케이스 삭제"""
        test_case = await TestCaseService.get_by_id(db, case_id)
        if not test_case:
            return False

        await db.delete(test_case)
        await db.commit()
        return True

    @staticmethod
    async def copy(
        db: AsyncSession,
        case_id: int,
        new_name: Optional[str] = None
    ) -> Optional[TestCase]:
        """테스트 케이스 복사"""
        original = await TestCaseService.get_by_id(db, case_id)
        if not original:
            return None

        # 새 케이스 생성 (ID는 자동 생성됨)
        copied = TestCase(
            suite_id=original.suite_id,
            name=new_name or f"{original.name} (Copy)",
            description=original.description,
            protocol=original.protocol,
            protocol_config=original.protocol_config,
            priority=original.priority,
            timeout=original.timeout,
            retry_count=original.retry_count,
            assertions=original.assertions,
            tags=original.tags,
            is_active=original.is_active
        )

        db.add(copied)
        await db.commit()
        await db.refresh(copied)
        return copied

    @staticmethod
    async def count(
        db: AsyncSession,
        suite_id: Optional[int] = None,
        protocol: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> int:
        """테스트 케이스 개수 조회"""
        stmt = select(func.count(TestCase.id))

        if suite_id:
            stmt = stmt.where(TestCase.suite_id == suite_id)
        if protocol:
            stmt = stmt.where(TestCase.protocol == protocol)
        if is_active is not None:
            stmt = stmt.where(TestCase.is_active == is_active)

        result = await db.execute(stmt)
        return result.scalar_one()
