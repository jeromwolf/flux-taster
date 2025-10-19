"""
TestResult Model - 테스트 실행 결과
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import String, Integer, ForeignKey, Text, Float, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON
import enum

from app.database import Base


class ResultStatus(str, enum.Enum):
    """테스트 실행 결과 상태"""
    SUCCESS = "SUCCESS"  # 성공
    FAIL = "FAIL"  # 실패 (검증 실패)
    ERROR = "ERROR"  # 에러 (실행 에러)
    TIMEOUT = "TIMEOUT"  # 타임아웃


class TestResult(Base):
    """테스트 실행 결과 모델"""

    __tablename__ = "test_results"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Foreign Key to TestCase
    test_case_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("test_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Result Status
    status: Mapped[ResultStatus] = mapped_column(
        SQLEnum(ResultStatus),
        nullable=False,
        index=True
    )

    # Execution Metrics
    execution_time: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="실행 시간 (초)"
    )

    # Error Information
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="에러 메시지"
    )

    error_stacktrace: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="에러 스택 트레이스"
    )

    # Request/Response Data
    request_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="요청 데이터 (JSON)"
    )

    response_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="응답 데이터 (JSON)"
    )

    # Validation Results
    validation_results: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="검증 결과 상세 (JSON)"
    )

    # Timestamps
    executed_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True,
        comment="실행 시간"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    test_case: Mapped["TestCase"] = relationship(
        "TestCase",
        back_populates="results",
        lazy="selectin"
    )

    def __repr__(self) -> str:
        return (
            f"<TestResult(id={self.id}, test_case_id={self.test_case_id}, "
            f"status='{self.status.value}', execution_time={self.execution_time:.3f}s)>"
        )

    @property
    def is_success(self) -> bool:
        """성공 여부"""
        return self.status == ResultStatus.SUCCESS

    @property
    def is_failure(self) -> bool:
        """실패 여부"""
        return self.status in (ResultStatus.FAIL, ResultStatus.ERROR, ResultStatus.TIMEOUT)
