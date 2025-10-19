"""
TestCase Model - 테스트 케이스
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import String, Integer, ForeignKey, Text, Float, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database import Base


class TestCase(Base):
    """테스트 케이스 모델"""

    __tablename__ = "test_cases"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Basic Information
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Foreign Key to TestSuite
    suite_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("test_suites.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Protocol Configuration
    protocol: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Protocol type: SOAP, REST, gRPC"
    )

    # Test Configuration
    priority: Mapped[int] = mapped_column(
        Integer,
        default=5,
        nullable=False,
        comment="우선순위 (1=높음, 10=낮음)"
    )

    timeout: Mapped[int] = mapped_column(
        Integer,
        default=30,
        nullable=False,
        comment="타임아웃 (초)"
    )

    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="재시도 횟수"
    )

    # Protocol-Specific Configuration (JSON)
    protocol_config: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        comment="Protocol-specific configuration: endpoint_url, method, headers, body, soap_action, wsdl_url, etc."
    )

    # Test Assertions (JSON Array)
    assertions: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(
        JSON,
        nullable=True,
        default=list,
        comment="Test assertions: field, rule_type, expected_value, description"
    )

    # Tags
    tags: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Comma-separated tags"
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="활성화 여부"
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
    test_suite: Mapped["TestSuite"] = relationship(
        "TestSuite",
        back_populates="test_cases",
        lazy="selectin"
    )

    results: Mapped[List["TestResult"]] = relationship(
        "TestResult",
        back_populates="test_case",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<TestCase(id={self.id}, name='{self.name}', protocol='{self.protocol}')>"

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
