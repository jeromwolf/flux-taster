# Flux-Taster - PRD (Product Requirements Document)

**문서 버전**: 1.1
**작성일**: 2025-10-15
**최종 수정**: 2025-10-15
**작성자**: Claude
**프로젝트**: Flux-Taster - 범용 기능 테스트 플랫폼

---

## 📋 목차
1. [제품 비전](#제품-비전)
2. [목표 및 범위](#목표-및-범위)
3. [핵심 기능](#핵심-기능)
4. [비기능 요구사항](#비기능-요구사항)
5. [아키텍처](#아키텍처)
6. [기술 스택](#기술-스택)
7. [사용자 시나리오](#사용자-시나리오)
8. [성공 지표](#성공-지표)
9. [개발 우선순위](#개발-우선순위)

---

## 제품 비전

### 개요
**Flux-Taster**는 다양한 프로토콜(SOAP, REST, gRPC 등)을 지원하는 범용 기능 테스트 플랫폼입니다. 프로젝트에 종속되지 않고 재사용 가능하며, 플러그인 방식으로 확장 가능한 엔터프라이즈급 테스트 솔루션을 제공합니다.

### 네이밍 유래
"Taster"는 음식을 맛보는 사람, 즉 품질을 검증하는 사람을 의미합니다. Flux-Taster는 서비스의 품질을 "맛보고" 검증하는 플랫폼입니다.

### 핵심 가치
- **재사용성**: 어떤 프로젝트에도 적용 가능
- **확장성**: 플러그인 아키텍처로 새로운 프로토콜 쉽게 추가
- **범용성**: 프로토콜/기술 스택에 독립적
- **생산성**: 코드 없이 테스트 케이스 작성 및 실행

---

## 목표 및 범위

### 주요 목표
1. **범용 테스트 플랫폼 구축**: 다양한 프로젝트에서 재사용 가능
2. **멀티 프로토콜 지원**: SOAP, REST, gRPC 등
3. **완전한 테스트 라이프사이클**: 작성 → 실행 → 결과 분석
4. **사용자 친화적 UI**: 기술 지식 없이 테스트 가능

### 범위 (Scope)

#### In Scope (현재 버전)
- ✅ 기능 테스트 (Functional Testing)
- ✅ SOAP 프로토콜 지원 (우선)
- ✅ REST 프로토콜 지원
- ✅ 테스트 케이스 관리 (CRUD)
- ✅ 테스트 스위트 (계층 구조)
- ✅ 테스트 실행 엔진
- ✅ 결과 조회 및 리포팅
- ✅ 테스트 데이터 라이브러리
- ✅ 검증 규칙 (Validation Rules)

#### Out of Scope (향후 버전)
- ❌ 성능 테스트 (별도 Phase)
- ❌ 운영 모니터링 (별도 Phase)
- ❌ 분산 실행
- ❌ CI/CD 자동 통합 (향후)
- ❌ gRPC 지원 (플러그인 확장)

---

## 핵심 기능

### 1. 테스트 케이스 관리

#### 1.1 테스트 스위트
```
기능:
- 계층형 스위트 구조 (폴더 개념)
- 스위트별 환경 설정
- 스위트 복사/이동
- 태그 기반 필터링
```

#### 1.2 테스트 케이스
```
기능:
- 프로토콜 독립적 케이스 정의
- JSON 기반 파라미터 저장
- 예상 결과 정의
- 검증 규칙 설정
- 케이스 복사/템플릿화
```

#### 1.3 테스트 데이터
```
기능:
- 재사용 가능한 테스트 데이터 라이브러리
- 데이터 타입별 분류 (정상/경계값/에러)
- 데이터 마스킹 (민감 정보)
- CSV/JSON 임포트/익스포트
```

### 2. 프로토콜 어댑터

#### 2.1 플러그인 아키텍처
```python
# app/adapters/base.py
from abc import ABC, abstractmethod
from app.models.test_case import TestCase
from app.models.test_result import TestResult

class ProtocolAdapter(ABC):
    @abstractmethod
    def get_protocol_name(self) -> str:
        """프로토콜 이름 반환"""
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

#### 2.2 SOAP 어댑터 (우선)
```
기능:
- WSDL 파싱
- 동적 SOAP 호출
- XML 응답 처리
- Fault 처리
- WS-Security 지원 (향후)
```

#### 2.3 REST 어댑터
```
기능:
- HTTP Method (GET, POST, PUT, DELETE)
- JSON/XML 요청/응답
- Header 설정
- Query Parameter
- OAuth/Bearer Token (향후)
```

### 3. 테스트 실행 엔진

#### 3.1 단일 실행
```
기능:
- 개별 테스트 케이스 실행
- 동기 실행 (결과 즉시 반환)
- 타임아웃 처리
- 재시도 로직
```

#### 3.2 일괄 실행
```
기능:
- 스위트 단위 실행
- 순차 실행 (Sequential)
- 병렬 실행 (Parallel) - 선택 옵션
- 실행 취소 기능
```

#### 3.3 스케줄링 (향후)
```
기능:
- Cron 표현식 지원
- 정기 실행
- 실행 이력 관리
```

### 4. 검증 시스템

#### 4.1 검증 규칙
```python
# app/validators/base.py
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

# 타입:
# - Exact Match (정확히 일치)
# - Contains (포함)
# - Regex (정규 표현식)
# - XPath (XML)
# - JSONPath (JSON)
# - Custom Script (Python)
```

#### 4.2 다중 검증
```
기능:
- 여러 검증 규칙 조합 (AND/OR)
- 우선순위 검증
- 부분 검증 (일부 필드만)
```

### 5. 결과 관리

#### 5.1 실행 결과
```
정보:
- 성공/실패/에러/타임아웃
- 실행 시간
- 요청/응답 데이터
- 에러 메시지
- 스택 트레이스
```

#### 5.2 통계 및 리포트
```
기능:
- 성공률 (Success Rate)
- 평균 응답 시간
- 에러 패턴 분석
- 트렌드 분석 (시간별)
- HTML/PDF 리포트 생성 (향후)
```

### 6. 사용자 인터페이스

#### 6.1 테스트 관리 UI
```
화면:
- 대시보드 (요약 정보)
- 스위트/케이스 트리뷰
- 케이스 편집기
- 데이터 라이브러리
```

#### 6.2 실행 및 결과 UI
```
화면:
- 테스트 실행 페이지
- 실시간 진행 상황 (WebSocket)
- 결과 목록 (필터링/정렬)
- 결과 상세 보기
```

---

## 비기능 요구사항

### 성능
- 단일 테스트 실행: < 2초 (네트워크 제외)
- 100개 테스트 일괄 실행: < 5분 (병렬)
- UI 응답 시간: < 500ms

### 확장성
- 최대 테스트 케이스: 10,000개
- 최대 동시 실행: 100개 (병렬)
- 플러그인 추가: 재컴파일 없이 JAR 추가

### 안정성
- 테스트 실행 성공률: > 99%
- 에러 복구: 자동 재시도
- 데이터 무결성: 트랜잭션 보장

### 보안
- 민감 정보 암호화 (비밀번호, API Key)
- 접근 제어 (향후 - 권한 기반)
- 감사 로그 (누가, 언제, 무엇을)

### 호환성
- Python 3.11+
- 브라우저: Chrome, Firefox, Safari (최신 2버전)
- 데이터베이스: SQLite, PostgreSQL 15+
- OS: Linux, macOS, Windows (Docker 지원 환경)

---

## 아키텍처

### 계층 구조
```
┌─────────────────────────────────────────┐
│  Presentation Layer (UI)                │
│  - Vue.js 3 (SPA)                       │
│  - Chart.js for visualization           │
└─────────────────────────────────────────┘
                    ↕ REST API
┌─────────────────────────────────────────┐
│  API Layer (FastAPI)                    │
│  - Router endpoints                     │
│  - Pydantic schemas (validation)        │
│  - WebSocket endpoints                  │
└─────────────────────────────────────────┘
                    ↕
┌─────────────────────────────────────────┐
│  Service Layer (Business Logic)         │
│  - TasterService                        │
│  - TestExecutionService                 │
│  - ProtocolAdapterRegistry              │
└─────────────────────────────────────────┘
                    ↕
┌─────────────────────────────────────────┐
│  Domain Layer (Core Models)             │
│  - SQLAlchemy Models                    │
│  - ProtocolAdapter (ABC)                │
│  - ValidationRule (ABC)                 │
└─────────────────────────────────────────┘
                    ↕
┌─────────────────────────────────────────┐
│  Infrastructure Layer                   │
│  - Database (SQLAlchemy Async)          │
│  - HTTP Clients (httpx)                 │
│  - SOAP Clients (zeep)                  │
└─────────────────────────────────────────┘
```

### 플러그인 아키텍처
```
┌────────────────────────────────────────┐
│  Flux-Taster Core                      │
│  - Plugin Registry                     │
│  - Plugin Loader                       │
└────────────────────────────────────────┘
              ↕ Plugin API
┌──────────┐  ┌──────────┐  ┌──────────┐
│  SOAP    │  │  REST    │  │  gRPC    │
│  Plugin  │  │  Plugin  │  │  Plugin  │
└──────────┘  └──────────┘  └──────────┘
```

### 모듈 구조
```
app/
├── models/                   - SQLAlchemy 모델 (도메인 엔티티)
│   ├── __init__.py
│   ├── test_suite.py
│   ├── test_case.py
│   ├── test_data.py
│   └── test_result.py
├── schemas/                  - Pydantic 스키마 (요청/응답 검증)
│   ├── __init__.py
│   ├── test_suite.py
│   ├── test_case.py
│   ├── test_data.py
│   └── test_result.py
├── adapters/                 - 프로토콜 어댑터
│   ├── __init__.py
│   ├── base.py              - ProtocolAdapter ABC
│   ├── soap_adapter.py
│   ├── rest_adapter.py
│   └── registry.py          - ProtocolAdapterRegistry
├── validators/               - 검증 규칙
│   ├── __init__.py
│   ├── base.py              - ValidationRule ABC
│   ├── exact_match.py
│   ├── contains.py
│   ├── regex.py
│   ├── xpath.py
│   └── jsonpath.py
├── services/                 - 비즈니스 로직
│   ├── __init__.py
│   ├── taster_service.py
│   ├── execution_service.py
│   └── batch_service.py
├── api/                      - FastAPI 라우터
│   ├── __init__.py
│   ├── test_suites.py
│   ├── test_cases.py
│   ├── test_data.py
│   ├── execution.py
│   └── statistics.py
├── main.py                   - FastAPI 앱 진입점
├── config.py                 - 설정
└── database.py               - DB 연결 및 세션
```

---

## 기술 스택

### 백엔드
- **프레임워크**: FastAPI 0.109+
- **언어**: Python 3.11+
- **ASGI 서버**: Uvicorn (with uvloop, httptools)
- **ORM**: SQLAlchemy 2.0 (Async)
- **데이터베이스**: SQLite (개발), PostgreSQL 15+ (운영)
- **마이그레이션**: Alembic
- **SOAP 클라이언트**: Zeep 4.2+
- **REST 클라이언트**: httpx (async)
- **XML 처리**: lxml
- **JSON 검증**: jsonpath-ng
- **WebSocket**: FastAPI WebSocket
- **검증**: Pydantic 2.5+

### 프론트엔드
- **프레임워크**: Vue.js 3 (Composition API)
- **빌드 도구**: Vite 5
- **라우터**: Vue Router 4
- **상태 관리**: Pinia 2
- **UI 프레임워크**: Bootstrap 5
- **차트**: Chart.js 4
- **아이콘**: Bootstrap Icons
- **HTTP**: Axios
- **WebSocket**: 네이티브 WebSocket API

### 개발 도구
- **패키지 관리**: pip, npm
- **컨테이너**: Docker, Docker Compose
- **코드 품질**: pytest (백엔드), ESLint (프론트엔드)
- **버전 관리**: Git

---

## 사용자 시나리오

### 시나리오 1: 새 프로젝트에 테스트 추가
```
1. 사용자가 프로젝트 설정 등록 (Base URL, 환경 정보)
2. 테스트 스위트 생성 ("ICIS 기능 테스트")
3. SOAP 프로토콜 선택
4. 테스트 케이스 작성:
   - 서비스 URL 입력
   - 요청 파라미터 정의 (JSON)
   - 예상 결과 설정
5. 검증 규칙 추가 (XPath 또는 정확히 일치)
6. 테스트 실행
7. 결과 확인 (성공/실패)
```

### 시나리오 2: 테스트 데이터 재사용
```
1. 테스트 데이터 라이브러리에서 "정상 전화번호" 선택
2. 여러 테스트 케이스에서 참조
3. 데이터 수정 시 모든 케이스에 자동 반영
```

### 시나리오 3: 일괄 회귀 테스트
```
1. "전체 회귀 테스트" 스위트 선택
2. "모두 실행" 버튼 클릭
3. 실시간 진행률 모니터링 (WebSocket)
4. 완료 후 통계 확인:
   - 100개 중 98개 성공 (성공률 98%)
   - 2개 실패 (상세 보기)
5. 실패한 케이스 재실행
```

### 시나리오 4: 다른 프로젝트에 적용
```
1. 새 프로젝트 설정 등록
2. 기존 템플릿에서 테스트 케이스 복사
3. URL과 파라미터만 수정
4. 즉시 테스트 실행 가능
```

---

## 성공 지표

### 정량적 지표
- 테스트 케이스 작성 시간: 평균 5분 이하
- 100개 테스트 실행 시간: 5분 이하
- 재사용률: 50% 이상 (템플릿/데이터)
- 테스트 커버리지: 주요 API 80% 이상

### 정성적 지표
- 사용자 만족도: 4.0/5.0 이상
- 학습 곡선: 30분 이내 기본 사용 가능
- 재사용성: 3개 이상 프로젝트 적용

---

## 개발 우선순위

### P0 (Must Have) - 현재 버전
- [x] 데이터베이스 스키마 (완료)
- [ ] 테스트 케이스 관리 API
- [ ] SOAP 프로토콜 어댑터
- [ ] 테스트 실행 엔진 (단일)
- [ ] 기본 검증 규칙 (Exact, Contains)
- [ ] 테스트 관리 UI
- [ ] 실행 결과 UI

### P1 (Should Have) - 현재 버전
- [ ] REST 프로토콜 어댑터
- [ ] XPath/JSONPath 검증
- [ ] 일괄 실행 (순차)
- [ ] 테스트 데이터 라이브러리
- [ ] 데이터 임포트/익스포트 (JSON)

### P2 (Nice to Have) - 향후 버전
- [ ] 병렬 실행
- [ ] 스케줄링
- [ ] HTML/PDF 리포트
- [ ] Custom 검증 스크립트 (JavaScript)
- [ ] gRPC 플러그인

### P3 (Future) - 향후 버전
- [ ] CI/CD 통합
- [ ] 분산 실행
- [ ] OAuth/JWT 인증
- [ ] WebSocket 프로토콜
- [ ] Kafka/MQ 프로토콜

---

## 제약사항 및 가정

### 제약사항
- 단일 서버 환경 (분산 실행 없음)
- 동시 실행 제한: 100개
- 파일 업로드 제한: 10MB
- 응답 데이터 크기: 5MB

### 가정
- 사용자는 기본적인 웹 사용 능력 보유
- 테스트 대상 서비스는 HTTP/HTTPS 접근 가능
- 네트워크 안정성 확보

---

## 릴리스 계획

### v1.0 (현재 목표)
- 기본 Flux-Taster 플랫폼
- SOAP + REST 지원
- 테스트 관리 UI
- 실행 및 결과 조회

### v1.1 (향후)
- 성능 테스트 기능 추가
- 스케줄링
- 고급 리포트

### v2.0 (향후)
- 플러그인 마켓플레이스
- 분산 실행
- AI 기반 테스트 추천

---

## URL 및 엔드포인트

### Frontend URLs
- 메인 대시보드: `/taster/dashboard.html`
- 테스트 관리: `/taster/cases.html`
- 테스트 실행: `/taster/execute.html`
- 결과 조회: `/taster/results.html`

### REST API Endpoints
- Base URL: `/api/taster`
- Test Suite: `/api/taster/suites`
- Test Case: `/api/taster/cases`
- Execution: `/api/taster/execute`
- Results: `/api/taster/results`
- Statistics: `/api/taster/stats`

### WebSocket
- 실시간 진행 상황: `ws://localhost:8000/ws/taster/progress`

---

**문서 종료**
