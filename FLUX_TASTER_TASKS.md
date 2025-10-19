# Flux-Taster 개발 태스크

**문서 버전**: 1.0
**작성일**: 2025-10-15
**참조 문서**: FLUX_TASTER_PRD.md

---

## 📋 전체 진행 상황

| Phase | 설명 | 상태 | 진행률 |
|-------|------|------|--------|
| Phase 0 | 기반 구조 (완료) | ✅ | 100% |
| Phase 1 | 공통 인프라 (완료) | ✅ | 100% |
| Phase 2 | Flux-Taster 플랫폼 | 🔄 | 0% |
| Phase 3 | 성능 Flux-Taster 플랫폼 (보류) | ⏸️ | 0% |
| Phase 4 | 운영 모니터링 웹 (보류) | ⏸️ | 0% |

---

## Phase 2: Flux-Taster 플랫폼 (Flux-Taster)

**목표**: 프로토콜 독립적이고 재사용 가능한 기능 Flux-Taster 플랫폼 구축

### Phase 2.1: 도메인 모델 및 리포지토리 (P0 - Must Have)

**목표**: Flux-Taster 플랫폼의 핵심 엔티티 및 데이터 접근 계층 구현

#### 2.1.1 핵심 엔티티 (Core Models)
- [x] **TestSuite Model** (`app/models/test_suite.py`)
  - SQLAlchemy 모델 정의
  - 계층형 구조 (parent_id 셀프 조인)
  - 필드: id, name, description, parent_id, service_type, is_active, tags, created_at, updated_at
  - 관계: children (self-referential), test_cases (one-to-many)

- [x] **TestCase Model** (`app/models/test_case.py`)
  - SQLAlchemy 모델 정의
  - 필드: id, name, description, suite_id, service_type, operation_name, priority, timeout, retry_count
  - JSON 필드: input_parameters, expected_result, validation_rules (SQLAlchemy JSON 타입)
  - 관계: test_suite (many-to-one), results (one-to-many)

- [x] **TestData Model** (`app/models/test_data.py`)
  - SQLAlchemy 모델 정의
  - 재사용 가능한 테스트 데이터 라이브러리
  - 필드: id, name, description, data_type (NORMAL/BOUNDARY/ERROR), service_type
  - JSON 필드: data (SQLAlchemy JSON 타입)

- [x] **TestResult Model** (`app/models/test_result.py`)
  - SQLAlchemy 모델 정의
  - 필드: id, test_case_id, status (SUCCESS/FAIL/ERROR/TIMEOUT), execution_time, error_message
  - JSON 필드: request_data, response_data (SQLAlchemy JSON 타입)
  - 관계: test_case (many-to-one)

**기술 스택**: SQLAlchemy 2.0 (Async), Pydantic

**검증 방법**:
- SQLAlchemy 모델 생성 및 마이그레이션 (Alembic)
- CRUD 작업 테스트 (pytest-asyncio)
- JSON 필드 직렬화/역직렬화 확인

---

#### 2.1.2 CRUD 계층 (Service/Repository)
- [x] **TestSuite CRUD** (`app/services/test_suite_service.py`)
  - 비동기 CRUD 작업 (async/await)
  - 계층형 조회 함수 (자식 스위트 포함)
  - 서비스 타입별 필터링
  - SQLAlchemy select/join을 활용한 효율적 쿼리

- [x] **TestCase CRUD** (`app/services/test_case_service.py`)
  - 비동기 CRUD 작업
  - 스위트별 조회
  - 태그 기반 검색 (JSON 필드 쿼리)
  - 우선순위별 정렬

- [x] **TestData CRUD** (`app/services/test_data_service.py`)
  - 비동기 CRUD 작업
  - 데이터 타입별 필터링
  - 서비스 타입별 조회

- [x] **TestResult CRUD** (`app/services/test_result_service.py`)
  - 비동기 CRUD 작업
  - TestCase별 실행 이력 조회
  - 날짜 범위 검색
  - 통계 쿼리 (성공률, 평균 실행 시간)
  - SQLAlchemy func를 활용한 집계 쿼리

**기술 스택**: SQLAlchemy 2.0 (Async), AsyncSession

**검증 방법**:
- pytest-asyncio를 사용한 단위 테스트
- 쿼리 성능 확인 (EXPLAIN ANALYZE)

---

### Phase 2.2: 프로토콜 어댑터 시스템 (P0/P1)

**목표**: 플러그인 방식의 프로토콜 어댑터 아키텍처 구현

#### 2.2.1 어댑터 인터페이스 (P0)
- [x] **ProtocolAdapter ABC** (`app/adapters/base.py`)
  ```python
  from abc import ABC, abstractmethod
  from typing import Optional
  from app.models.test_case import TestCase
  from app.models.test_result import TestResult

  class ProtocolAdapter(ABC):
      @abstractmethod
      def get_protocol_name(self) -> str:
          """프로토콜 이름 반환"""
          pass

      @abstractmethod
      def supports(self, service_type: str) -> bool:
          """서비스 타입 지원 여부"""
          pass

      @abstractmethod
      async def execute(self, test_case: TestCase) -> TestResult:
          """테스트 케이스 실행"""
          pass

      @abstractmethod
      def validate(self, test_case: TestCase) -> bool:
          """테스트 케이스 검증"""
          pass
  ```

- [x] **ProtocolAdapterRegistry** (`app/adapters/registry.py`)
  - 싱글톤 패턴으로 어댑터 등록 관리
  - 서비스 타입별 어댑터 조회
  - 어댑터 자동 발견 (클래스 스캔)
  - 등록된 어댑터 목록 관리

**검증 방법**:
- pytest를 사용한 어댑터 등록/조회 단위 테스트
- Mock 어댑터를 사용한 레지스트리 테스트

---

#### 2.2.2 SOAP 프로토콜 어댑터 (P0 - 우선순위 최고)
- [x] **SoapProtocolAdapter** (`app/adapters/soap_adapter.py`)
  - Zeep를 사용한 SOAP 클라이언트 구현
  - WSDL 파싱 및 서비스 엔드포인트 추출
  - 동적 메서드 호출
  - SOAP Fault 처리 및 에러 매핑
  - 타임아웃 설정

- [x] **SOAP 요청/응답 처리**
  - Dict → XML 변환 (Zeep 자동 처리)
  - XML 응답 파싱 → Dict 변환
  - lxml을 사용한 추가 XML 처리
  - SOAP Header 처리 (향후 WS-Security)

**기술 스택**: Zeep 4.2+, lxml, httpx (Zeep transport)

**검증 방법**:
- 공개 SOAP 서비스 호출 테스트 (예: webservicex.net)
- WSDL 파싱 검증
- Fault 처리 확인
- pytest-mock을 사용한 단위 테스트

---

#### 2.2.3 REST 프로토콜 어댑터 (P1)
- [x] **RestProtocolAdapter** (`app/adapters/rest_adapter.py`)
  - httpx.AsyncClient를 사용한 비동기 HTTP 클라이언트
  - HTTP Method 지원 (GET, POST, PUT, DELETE, PATCH)
  - Header 설정 (Content-Type, Accept, Custom Headers)
  - Query Parameter 처리
  - Request Body (JSON/XML)

- [x] **REST 요청/응답 처리**
  - JSON 요청/응답 처리 (자동 직렬화/역직렬화)
  - XML 요청/응답 처리 (선택적, lxml 사용)
  - HTTP 상태 코드 처리 및 에러 매핑
  - Timeout 설정
  - Retry 로직 (httpx-retry 또는 tenacity)

**기술 스택**: httpx (async), tenacity (retry)

**검증 방법**:
- REST API 호출 테스트 (httpbin.org 활용)
- 다양한 HTTP Method 검증
- 에러 처리 확인 (4xx, 5xx)
- pytest-httpx를 사용한 Mock 테스트

---

### Phase 2.3: 검증 규칙 시스템 (P0/P1)

**목표**: 다양한 검증 규칙 구현

#### 2.3.1 검증 규칙 인터페이스 (P0)
- [x] **ValidationRule ABC** (`app/validators/base.py`)
  ```python
  from abc import ABC, abstractmethod
  from typing import Any
  from dataclasses import dataclass

  @dataclass
  class ValidationResult:
      """검증 결과"""
      success: bool
      message: str
      actual: Any = None
      expected: Any = None

  class ValidationRule(ABC):
      @abstractmethod
      def get_rule_name(self) -> str:
          """규칙 이름 반환"""
          pass

      @abstractmethod
      def validate(self, actual: Any, expected: Any) -> ValidationResult:
          """검증 수행"""
          pass
  ```

- [x] **ValidationResult dataclass**
  - 검증 성공/실패 (success: bool)
  - 에러 메시지 (message: str)
  - 실제 값 vs 예상 값 비교 정보

---

#### 2.3.2 기본 검증 규칙 (P0)
- [x] **ExactMatchRule** (`app/validators/exact_match.py`) - 정확히 일치 검증
- [x] **ContainsRule** (`app/validators/contains.py`) - 포함 여부 검증
- [x] **RegexRule** (`app/validators/regex.py`) - 정규 표현식 검증 (re 모듈 사용)

**검증 방법**: pytest를 사용한 단위 테스트 (다양한 입력값으로 검증)

---

#### 2.3.3 고급 검증 규칙 (P1)
- [x] **XPathRule** (`app/validators/xpath.py`) - XML XPath 검증
  - lxml.etree를 사용한 XPath 표현식 평가
  - XML 노드 값 추출 및 비교
  - 네임스페이스 지원

- [x] **JsonPathRule** (`app/validators/jsonpath.py`) - JSON Path 검증
  - jsonpath-ng를 사용한 JsonPath 표현식 평가
  - JSON 필드 값 추출 및 비교
  - 배열 인덱싱 및 필터링 지원

**기술 스택**:
- XPath: lxml.etree
- JsonPath: jsonpath-ng

**검증 방법**: 복잡한 XML/JSON 문서로 테스트

---

### Phase 2.4: 테스트 실행 엔진 (P0/P1)

**목표**: 테스트 케이스 실행 및 결과 관리

#### 2.4.1 실행 엔진 코어 (P0)
- [x] **TestExecutionService** (`app/services/execution_service.py`)
  - 비동기 단일 테스트 케이스 실행 (async/await)
  - 프로토콜 어댑터 선택 및 호출 (ProtocolAdapterRegistry 사용)
  - 검증 규칙 적용
  - 결과 저장 (TestResult 모델)
  - 실행 시간 측정

- [x] **타임아웃 및 재시도 로직**
  - asyncio.wait_for를 사용한 타임아웃 처리
  - tenacity를 사용한 재시도 로직
  - 재시도 횟수 설정 및 실행
  - 에러 로깅 (loguru)

**검증 방법**:
- pytest-asyncio를 사용한 단일 테스트 실행 확인
- 타임아웃 동작 검증
- 재시도 로직 테스트

---

#### 2.4.2 일괄 실행 (P1)
- [x] **BatchExecutionService** (`app/services/batch_service.py`)
  - 스위트 단위 비동기 실행 (모든 케이스)
  - 순차 실행 (for loop with await)
  - 병렬 실행 옵션 (asyncio.gather 사용)
  - 실행 진행률 추적
  - 실행 취소 기능 (asyncio.Task cancel)

- [x] **실시간 진행 상황 알림**
  - WebSocket을 통한 실시간 통지 (콜백 메커니즘 구현)
  - 진행률 계산 (실행완료/전체)
  - 이벤트 메시지 포맷 (JSON)

**검증 방법**:
- 여러 케이스 일괄 실행
- 진행률 추적 확인
- 취소 기능 동작 검증
- WebSocket 연결 테스트

---

### Phase 2.5: 테스트 관리 API (P0)

**목표**: 테스트 케이스 관리를 위한 REST API

#### 2.5.1 Test Suite API
- [x] **TestSuite Router** (`app/api/test_suites.py`)
  - `GET /api/taster/suites` - 스위트 목록 조회
  - `GET /api/taster/suites/{id}` - 스위트 상세 조회
  - `POST /api/taster/suites` - 스위트 생성 (Pydantic 스키마 검증)
  - `PUT /api/taster/suites/{id}` - 스위트 수정
  - `DELETE /api/taster/suites/{id}` - 스위트 삭제
  - `GET /api/taster/suites/{id}/tree` - 계층형 트리 조회
  - 의존성 주입 (Depends)을 활용한 DB 세션 관리

**검증 방법**:
- FastAPI 자동 문서 (/docs)
- pytest + TestClient를 사용한 API 테스트
- httpx를 사용한 통합 테스트

---

#### 2.5.2 Test Case API
- [x] **TestCase Router** (`app/api/test_cases.py`)
  - `GET /api/taster/cases` - 케이스 목록 조회 (Query 파라미터: suite_id, tag, priority)
  - `GET /api/taster/cases/{id}` - 케이스 상세 조회
  - `POST /api/taster/cases` - 케이스 생성 (Pydantic 검증)
  - `PUT /api/taster/cases/{id}` - 케이스 수정
  - `DELETE /api/taster/cases/{id}` - 케이스 삭제
  - `POST /api/taster/cases/{id}/copy` - 케이스 복사
  - 비동기 엔드포인트 (async def)

**검증 방법**: pytest + TestClient를 사용한 API 테스트

---

#### 2.5.3 Test Data API
- [x] **TestData Router** (`app/api/test_data.py`)
  - `GET /api/taster/data` - 데이터 목록 조회 (Query: data_type, service_type)
  - `GET /api/taster/data/{id}` - 데이터 상세 조회
  - `POST /api/taster/data` - 데이터 생성
  - `PUT /api/taster/data/{id}` - 데이터 수정
  - `DELETE /api/taster/data/{id}` - 데이터 삭제

**검증 방법**: pytest + TestClient를 사용한 API 테스트

---

#### 2.5.4 Test Execution API
- [x] **Execution Router** (`app/api/execution.py`)
  - `POST /api/taster/execute/{case_id}` - 단일 케이스 실행 (비동기)
  - `POST /api/taster/execute/suite/{suite_id}` - 스위트 일괄 실행 (백그라운드 태스크)
  - `GET /api/taster/results` - 결과 목록 조회 (페이지네이션)
  - `GET /api/taster/results/{id}` - 결과 상세 조회
  - `GET /api/taster/stats/success-rate` - 성공률 통계 조회
  - `GET /api/taster/stats/summary` - 통계 요약 조회

**검증 방법**:
- pytest-asyncio를 사용한 실행 API 테스트
- 결과 저장 확인
- 통계 쿼리 검증
- WebSocket 연결 테스트

---

### Phase 2.6: 테스트 관리 UI (P0)

**목표**: 테스트 케이스 생성, 편집, 관리 화면

#### 2.6.1 대시보드 (Dashboard)
- [ ] **Dashboard View** (`src/views/Dashboard.vue`)
  - Vue 3 Composition API 사용
  - 전체 통계 카드 (총 스위트, 총 케이스, 최근 실행 결과)
  - 최근 실행 이력 (테이블 컴포넌트)
  - 성공률 차트 (Chart.js 도넛 차트)
  - 서비스 타입별 케이스 수 (바 차트)
  - Pinia store를 활용한 상태 관리

**UI 구성요소**:
- `src/services/api.js` (Axios API 호출)
- `src/components/StatsCard.vue` (통계 카드 컴포넌트)
- `src/components/ChartDoughnut.vue` (도넛 차트 컴포넌트)

**검증 방법**: Vite dev server로 브라우저 테스트, 차트 렌더링 확인

---

#### 2.6.2 Test Suite 관리
- [ ] **Suite List View** (`src/views/TestSuites.vue`)
  - 계층형 트리 구조 컴포넌트 (재귀 컴포넌트 구현 or Vue 트리 라이브러리)
  - 스위트 추가/수정/삭제 버튼
  - 검색 기능 (v-model 바인딩)
  - Pinia store로 스위트 데이터 관리

- [ ] **Suite Form Component** (`src/components/SuiteForm.vue`)
  - Bootstrap Modal 사용
  - v-model로 폼 입력 바인딩
  - 이름, 설명, 서비스 타입 입력
  - 부모 스위트 선택 (드롭다운)
  - 활성화 여부 체크박스
  - 폼 검증 (Pydantic과 동일한 규칙)

**검증 방법**:
- 스위트 CRUD 동작 확인
- 계층형 트리 렌더링 검증

---

#### 2.6.3 Test Case 관리
- [ ] **Case List View** (`src/views/TestCases.vue`)
  - Bootstrap Table 사용 (또는 커스텀 테이블)
  - 필터링 (스위트, 태그, 우선순위) - computed properties
  - 정렬, 페이징, 검색
  - 케이스 추가/수정/삭제/복사 버튼
  - Pinia store로 케이스 데이터 관리

- [ ] **Case Editor View** (`src/views/TestCaseEditor.vue`)
  - Vue Router로 라우팅 (/cases/:id/edit)
  - 기본 정보 (v-model 바인딩)
  - Operation Name 입력
  - Input Parameters (JSON textarea with 검증)
  - Expected Result (JSON textarea)
  - Validation Rules (v-for로 동적 규칙 추가/삭제)
  - 타임아웃, 재시도 설정
  - 우선순위 선택 (select)

**UI 구성요소**:
- `src/components/JsonEditor.vue` (간단한 textarea with JSON 포맷팅)
- 또는 외부 라이브러리 (vue-json-pretty - 선택적)

**검증 방법**:
- 케이스 생성/수정 동작 확인
- JSON 파라미터 저장/로드 검증

---

#### 2.6.4 Test Data 관리
- [ ] **Test Data View** (`src/views/TestData.vue`)
  - Bootstrap Table 사용
  - 필터링 (데이터 타입, 서비스 타입) - computed properties
  - 데이터 추가/수정/삭제
  - Pinia store로 데이터 관리

- [ ] **Data Form Component** (`src/components/TestDataForm.vue`)
  - Bootstrap Modal 사용
  - 이름, 설명 입력 (v-model)
  - 데이터 타입 선택 (NORMAL, BOUNDARY, ERROR)
  - 서비스 타입
  - JSON 데이터 입력 (textarea with 검증)

**검증 방법**: 데이터 CRUD 동작 확인

---

### Phase 2.7: 테스트 실행 및 결과 UI (P0)

**목표**: 테스트 실행 및 결과 조회 화면

#### 2.7.1 테스트 실행 페이지
- [ ] **Execution View** (`src/views/TestExecution.vue`)
  - 케이스 선택 (v-select 또는 커스텀 드롭다운)
  - 스위트 선택 (일괄 실행)
  - 실행 버튼 (@click 이벤트)
  - 실시간 진행 상황 표시
    - WebSocket 연결 (composable: useWebSocket)
    - 진행률 바 (Bootstrap Progress or 커스텀)
    - 실행 중인 케이스 표시 (반응형 데이터)
  - 실행 결과 즉시 표시 (Pinia store 업데이트)

**검증 방법**:
- 단일/일괄 실행 확인
- WebSocket 실시간 업데이트 검증

---

#### 2.7.2 결과 목록 페이지
- [ ] **Results View** (`src/views/TestResults.vue`)
  - Bootstrap Table 또는 커스텀 테이블
  - 필터링 (날짜 범위, 상태, 케이스) - computed properties
  - 정렬 (최신순) - Array.sort
  - 결과 상세 보기 링크 (Vue Router)

**검증 방법**: 결과 목록 조회 및 필터링 확인

---

#### 2.7.3 결과 상세 페이지
- [ ] **Result Detail View** (`src/views/ResultDetail.vue`)
  - Vue Router로 라우팅 (/results/:id)
  - 실행 정보 (케이스 이름, 실행 시간, 상태)
  - 요청 데이터 (JSON 형식, <pre> 태그 or vue-json-viewer)
  - 응답 데이터 (JSON 형식)
  - 검증 결과 (성공/실패, 에러 메시지)
  - 에러 스택 트레이스 (v-if로 조건부 렌더링)

**검증 방법**: 결과 상세 정보 표시 확인

---

### Phase 2.8: 통계 및 리포팅 (P1)

**목표**: 테스트 실행 통계 및 트렌드 분석

#### 2.8.1 통계 API
- [ ] **Statistics Router** (`app/api/statistics.py`)
  - `GET /api/taster/stats/success-rate` - 성공률 (전체, 스위트별)
  - `GET /api/taster/stats/execution-time` - 평균 실행 시간
  - `GET /api/taster/stats/trend` - 시간대별 트렌드 (일별, 주별)
  - `GET /api/taster/stats/errors` - 에러 패턴 분석
  - SQLAlchemy func를 활용한 집계 쿼리

**검증 방법**: pytest를 사용한 통계 쿼리 성능 및 정확성 검증

---

#### 2.8.2 통계 UI
- [ ] **Statistics View** (`src/views/Statistics.vue`)
  - 성공률 차트 (Chart.js 라인 차트 - 시간대별)
  - 평균 실행 시간 차트 (Chart.js)
  - 에러 발생 패턴 (테이블)
  - 서비스 타입별 성공률 비교 (바 차트)
  - Pinia store로 통계 데이터 관리

**검증 방법**: 차트 렌더링 및 데이터 정확성 확인

---

## Phase 3: 성능 Flux-Taster 플랫폼 (보류)

**우선순위**: P2 (Lower Priority)

**보류 사유**: Flux-Taster 플랫폼 완성 후 착수

### 주요 기능 (향후 구현)
- Load Pattern 설정 (Ramp-up, Steady, Peak)
- 가상 사용자 (VU) 시뮬레이션
- TPS, 응답 시간, 처리량 측정
- 병렬 실행 엔진
- 성능 리포트 (Percentile: p50, p90, p95, p99)

---

## Phase 4: 운영 모니터링 웹 (보류)

**우선순위**: P3 (Lower Priority)

**보류 사유**: Flux-Taster 플랫폼 완성 후 착수

### 주요 기능 (향후 구현)
- 실시간 서비스 로그 모니터링
- 서비스 통계 (TPS, 에러율, 응답 시간)
- 알림 규칙 (임계값 초과 시 알림)
- 인시던트 관리
- 시스템 설정

---

## 검증 및 완료 기준

### Phase 2.1-2.3 완료 기준:
- [x] 모든 엔티티 SQLAlchemy 매핑 검증
- [x] Service CRUD 동작 확인
- [x] 프로토콜 어댑터 정상 동작 (SOAP/REST 호출 성공)
- [x] 검증 규칙 단위 테스트 통과

### Phase 2.4-2.5 완료 기준:
- [x] 단일 테스트 실행 성공
- [x] 일괄 실행 성공 (5개 이상 케이스)
- [x] 모든 REST API 엔드포인트 정상 응답
- [x] API 문서화 (FastAPI 자동 문서)

### Phase 2.6-2.7 완료 기준:
- [ ] 모든 UI 페이지 렌더링 정상
- [ ] CRUD 작업 브라우저에서 동작
- [ ] WebSocket 실시간 업데이트 확인
- [ ] 차트 및 테이블 정상 표시

### Phase 2.8 완료 기준:
- [ ] 통계 API 정확한 데이터 반환
- [ ] 차트 정상 렌더링
- [ ] 트렌드 분석 가능

---

## 우선순위 정리 (PRD 기반)

### P0 (Must Have) - 현재 버전에 반드시 포함
- ✅ Phase 1.1-1.4: 공통 인프라 (완료)
- ✅ Phase 2.1: 도메인 모델 및 리포지토리 (완료)
- ✅ Phase 2.2.1-2.2.2: 프로토콜 어댑터 (인터페이스 + SOAP) (완료)
- ✅ Phase 2.3.1-2.3.2: 검증 규칙 (인터페이스 + 기본 규칙) (완료)
- ✅ Phase 2.4.1: 실행 엔진 코어 (완료)
- ✅ Phase 2.5.1-2.5.4: 테스트 관리 API (완료)
- 🔄 Phase 2.6: 테스트 관리 UI
- 🔄 Phase 2.7: 실행 및 결과 UI

### P1 (Should Have) - 현재 버전에 포함 권장
- ✅ Phase 2.2.3: REST 프로토콜 어댑터 (완료)
- ✅ Phase 2.3.3: 고급 검증 규칙 (XPath, JsonPath) (완료)
- ✅ Phase 2.4.2: 일괄 실행 (완료)
- 🔄 Phase 2.8: 통계 및 리포팅

### P2 (Nice to Have) - 향후 버전
- ⏸️ Phase 3: 성능 Flux-Taster 플랫폼
- ⏸️ Phase 4: 운영 모니터링 웹

---

**작업 진행 방침**:
1. Phase 2.1부터 순차적으로 진행
2. 각 하위 태스크 완료 시 체크박스 체크
3. Phase 단위로 사용자 컨펌 받기
4. 테스트 및 검증 완료 후 다음 Phase 진행

---

**다음 작업**: Phase 2.1.1 (핵심 엔티티) 시작 대기 중...
