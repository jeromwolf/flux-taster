# Flux-Fly Test Platform

**범용 기능 테스트 플랫폼** - SOAP, REST, gRPC 프로토콜을 지원하는 프로젝트 독립적인 테스트 솔루션

## 📋 개요

Flux-Fly Test Platform은 다양한 프로토콜을 지원하는 범용 테스트 플랫폼입니다. 어떤 프로젝트에도 적용 가능하며, 플러그인 방식으로 확장 가능한 엔터프라이즈급 테스트 솔루션을 제공합니다.

### 핵심 가치

- ✅ **재사용성**: 어떤 프로젝트에도 적용 가능
- ✅ **확장성**: 플러그인 아키텍처로 새로운 프로토콜 쉽게 추가
- ✅ **범용성**: 프로토콜/기술 스택에 독립적
- ✅ **생산성**: 코드 없이 테스트 케이스 작성 및 실행

## 🛠 기술 스택

### Backend
- **Framework**: FastAPI 0.109+
- **Language**: Python 3.11+
- **ORM**: SQLAlchemy 2.0 (Async)
- **Database**: SQLite (dev)
- **HTTP Client**: httpx (async)
- **WSDL Parser**: xml.etree.ElementTree

### Frontend
- **Framework**: Vanilla JavaScript
- **UI**: Tailwind-like utility classes
- **HTTP**: Fetch API

### Infrastructure
- **Container**: Docker + Docker Compose
- **Migration**: Alembic

## 🚀 시작하기

### 사전 요구사항

- Docker Desktop
- Git

### 설치 및 실행

```bash
# 1. 프로젝트 클론
git clone <repository-url>
cd flux-fly-test

# 2. 환경 변수 설정
cp backend/.env.example backend/.env

# 3. Docker Compose로 실행
docker-compose up -d

# 4. 서비스 확인
# Backend API: http://localhost:8000
# Dashboard: http://localhost:8000/dashboard.html
# API Docs: http://localhost:8000/api/docs
```

### 로컬 개발 (Docker 없이)

#### Backend

```bash
cd backend

# 가상 환경 생성
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt

# 환경 변수 설정
cp .env.example .env

# 서버 실행
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend

# 의존성 설치
npm install

# 개발 서버 실행
npm run dev
```

## 📂 프로젝트 구조

```
flux-taster/
├── backend/                   # FastAPI 백엔드
│   ├── app/
│   │   ├── models/            # SQLAlchemy 모델
│   │   │   ├── test_suite.py
│   │   │   ├── test_case.py
│   │   │   └── test_result.py
│   │   ├── routers/
│   │   │   └── taster.py      # API 라우터
│   │   ├── main.py            # FastAPI 앱
│   │   └── database.py        # DB 연결
│   ├── static/
│   │   └── dashboard.html     # 웹 대시보드
│   ├── test_platform.db       # SQLite DB
│   └── requirements.txt       # Python 의존성
│
├── scripts/                   # 유틸리티 스크립트
│   ├── generate_tests_from_wsdl.py  # WSDL 기반 테스트 생성 ⭐
│   └── fix_soap_with_real_fields.py
│
├── test_data/
│   └── protocols_metadata.json
│
├── README.md                  # 이 파일
└── claude.md                  # 작업 기록
```

## 🎯 주요 기능

### Phase 1: 기본 기능 ✅ 완료

- [x] 테스트 케이스 관리 (CRUD)
- [x] 계층형 테스트 스위트
- [x] SOAP 프로토콜 어댑터
- [x] WSDL 기반 자동 테스트 생성
- [x] 테스트 실행 엔진
- [x] 결과 조회 및 통계
- [x] 웹 대시보드 (실시간 상태 업데이트)
- [ ] REST 프로토콜 어댑터
- [ ] XPath/JSONPath 검증

### Phase 2: 고급 기능 (향후)

- [ ] 일괄 테스트 실행
- [ ] 실시간 진행 상황 (WebSocket)
- [ ] 테스트 데이터 라이브러리
- [ ] CSV/JSON 데이터 임포트

### Phase 3: 성능 테스트 (별도 계획)

- [ ] 부하 테스트 (Locust 통합)
- [ ] 동시 사용자 시뮬레이션
- [ ] 성능 리포팅

## 📖 API 문서

API 서버 실행 후 다음 URL에서 문서 확인:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

## 🧪 테스트

```bash
# Backend 테스트
cd backend
pytest

# Frontend 테스트 (향후 추가)
cd frontend
npm run test
```

## 📝 개발 상태

**Phase 1 완료** - SOAP 테스트 플랫폼 기본 기능 구현 완료

### 최근 업데이트 (2025-10-17)

- ✅ WSDL 기반 테스트 케이스 자동 생성기 (`generate_tests_from_wsdl.py`)
- ✅ 102개 테스트 케이스 WSDL 기반으로 업데이트
- ✅ 웹 대시보드 개발 (테스트 실행 및 결과 확인)
- ✅ 10개 시스템 지원 (NSTEPW, GENESIS, ICIS, KPOP, KTCARD 등)

상세한 개발 진행 상황은 `claude.md`를 참조하세요.

## 🤝 기여

이 프로젝트는 범용 테스트 플랫폼으로, 다양한 프로젝트에서 재사용 가능하도록 설계되었습니다.

## 📄 라이선스

Private Project

## 📞 문의

프로젝트 관련 문의사항은 이슈를 등록해주세요.
