"""
TestSuite Model - 계층형 테스트 스위트
"""
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import ARRAY

from app.database import Base


class TestSuite(Base):
    """테스트 스위트 모델 - 계층형 구조 지원"""

    __tablename__ = "test_suites"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Basic Information
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Hierarchical Structure (Self-referential)
    parent_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("test_suites.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    # Service Configuration
    service_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="SOAP, REST, gRPC 등"
    )

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Tags (JSON array stored as string for SQLite compatibility)
    tags: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Comma-separated tags"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    # Relationships
    # Self-referential relationship for hierarchical structure
    children: Mapped[List["TestSuite"]] = relationship(
        "TestSuite",
        back_populates="parent",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    parent: Mapped[Optional["TestSuite"]] = relationship(
        "TestSuite",
        back_populates="children",
        remote_side=[id],
        lazy="selectin"
    )

    # One-to-Many with TestCase
    test_cases: Mapped[List["TestCase"]] = relationship(
        "TestCase",
        back_populates="test_suite",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<TestSuite(id={self.id}, name='{self.name}', service_type='{self.service_type}')>"

    @property
    def tag_list(self) -> List[str]:
        """태그 문자열을 리스트로 변환"""
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(",") if tag.strip()]

    @tag_list.setter
    def tag_list(self, tags: List[str]) -> None:
        """리스트를 태그 문자열로 변환"""
        self.tags = ",".join(tags) if tags else None
