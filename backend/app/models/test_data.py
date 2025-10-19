"""
TestData Model - 재사용 가능한 테스트 데이터 라이브러리
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import String, Integer, Text, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON
import enum

from app.database import Base


class DataType(str, enum.Enum):
    """테스트 데이터 타입"""
    NORMAL = "NORMAL"  # 정상 데이터
    BOUNDARY = "BOUNDARY"  # 경계값 데이터
    ERROR = "ERROR"  # 에러 유발 데이터


class TestData(Base):
    """테스트 데이터 모델 - 재사용 가능한 테스트 데이터 라이브러리"""

    __tablename__ = "test_data"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Basic Information
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        unique=True
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Data Classification
    data_type: Mapped[DataType] = mapped_column(
        SQLEnum(DataType),
        nullable=False,
        index=True,
        comment="NORMAL, BOUNDARY, ERROR"
    )

    service_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="SOAP, REST, gRPC 등"
    )

    # JSON Data
    data: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        comment="실제 테스트 데이터 (JSON)"
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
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

    def __repr__(self) -> str:
        return f"<TestData(id={self.id}, name='{self.name}', type='{self.data_type.value}')>"
