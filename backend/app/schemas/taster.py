"""
Pydantic Schemas for Taster API
"""
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# ============================================
# TestSuite Schemas
# ============================================

class TestSuiteBase(BaseModel):
    """TestSuite 기본 스키마"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    parent_id: Optional[int] = None
    service_type: str = Field(..., min_length=1, max_length=50)
    is_active: bool = True
    tags: Optional[str] = None


class TestSuiteCreate(TestSuiteBase):
    """TestSuite 생성 스키마"""
    pass


class TestSuiteUpdate(BaseModel):
    """TestSuite 수정 스키마"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    parent_id: Optional[int] = None
    service_type: Optional[str] = Field(None, min_length=1, max_length=50)
    is_active: Optional[bool] = None
    tags: Optional[str] = None


class TestSuiteResponse(TestSuiteBase):
    """TestSuite 응답 스키마"""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================
# TestCase Schemas
# ============================================

class TestCaseBase(BaseModel):
    """TestCase 기본 스키마 - Protocol Agnostic"""
    suite_id: int
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    protocol: str = Field(..., pattern="^(SOAP|REST|gRPC)$")
    priority: int = Field(5, ge=1, le=10)
    timeout: int = Field(30, ge=0)
    retry_count: int = Field(0, ge=0)
    protocol_config: Dict[str, Any] = Field(..., description="Protocol-specific configuration (endpoint, method, headers, body, etc.)")
    assertions: List[Dict[str, Any]] = Field(default_factory=list, description="Test assertions/validations")
    tags: Optional[str] = None
    is_active: bool = True


class TestCaseCreate(TestCaseBase):
    """TestCase 생성 스키마"""
    pass


class TestCaseUpdate(BaseModel):
    """TestCase 수정 스키마"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    protocol: Optional[str] = Field(None, pattern="^(SOAP|REST|gRPC)$")
    priority: Optional[int] = Field(None, ge=1, le=10)
    timeout: Optional[int] = Field(None, ge=0)
    retry_count: Optional[int] = Field(None, ge=0)
    protocol_config: Optional[Dict[str, Any]] = None
    assertions: Optional[List[Dict[str, Any]]] = None
    tags: Optional[str] = None
    is_active: Optional[bool] = None


class TestCaseResponse(TestCaseBase):
    """TestCase 응답 스키마"""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================
# TestData Schemas
# ============================================

class TestDataBase(BaseModel):
    """TestData 기본 스키마"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    data_type: str = Field(..., pattern="^(NORMAL|BOUNDARY|ERROR)$")
    service_type: str = Field(..., min_length=1, max_length=50)
    data: Dict[str, Any] = Field(..., min_length=1)
    is_active: bool = True


class TestDataCreate(TestDataBase):
    """TestData 생성 스키마"""
    pass


class TestDataUpdate(BaseModel):
    """TestData 수정 스키마"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    data_type: Optional[str] = Field(None, pattern="^(NORMAL|BOUNDARY|ERROR)$")
    service_type: Optional[str] = Field(None, min_length=1, max_length=50)
    data: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class TestDataResponse(TestDataBase):
    """TestData 응답 스키마"""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================
# TestResult Schemas
# ============================================

class TestResultResponse(BaseModel):
    """TestResult 응답 스키마"""
    id: int
    test_case_id: int
    status: str
    execution_time: float
    error_message: Optional[str] = None
    error_stacktrace: Optional[str] = None
    request_data: Optional[Dict[str, Any]] = None
    response_data: Optional[Dict[str, Any]] = None
    validation_results: Optional[Dict[str, Any]] = None
    executed_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================
# Execution Schemas
# ============================================

class ExecutionRequest(BaseModel):
    """단일 테스트 실행 요청"""
    timeout_override: Optional[int] = Field(None, ge=1)


class BatchExecutionRequest(BaseModel):
    """일괄 테스트 실행 요청"""
    parallel: bool = False
    max_concurrency: int = Field(5, ge=1, le=20)


class ExecutionProgressResponse(BaseModel):
    """실행 진행 상황 응답"""
    total: int
    completed: int
    success: int
    failed: int
    error: int
    timeout: int
    progress_percent: float
    current_case_id: Optional[int] = None
    current_case_name: Optional[str] = None


# ============================================
# Statistics Schemas
# ============================================

class SuccessRateResponse(BaseModel):
    """성공률 응답"""
    total: int
    success: int
    fail: int
    error: int
    timeout: int
    success_rate: float


class StatisticsSummaryResponse(BaseModel):
    """통계 요약 응답"""
    period_days: int
    start_date: str
    success_rate: SuccessRateResponse
    average_execution_time: float
    count_by_status: Dict[str, int]


# ============================================
# Common Schemas
# ============================================

class MessageResponse(BaseModel):
    """일반 메시지 응답"""
    message: str
    detail: Optional[str] = None


class PaginationParams(BaseModel):
    """페이지네이션 파라미터"""
    skip: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)
