# Flux Taster - Claude 작업 기록

## 프로젝트 개요

SOAP 웹서비스 자동 테스트 플랫폼
- FastAPI 백엔드로 SOAP 테스트 실행 및 관리
- WSDL 기반 테스트 케이스 자동 생성
- 웹 대시보드를 통한 테스트 실행 및 결과 확인

## 최신 업데이트 (2025-10-17)

### 1. WSDL 기반 테스트 케이스 생성기 개발

**문제점:**
- 초기에는 Java DTO 파일에서 파싱한 메타데이터 사용
- Java DTO는 비즈니스 로직 레이어, WSDL은 SOAP 인터페이스 레이어
- 두 레이어의 필드가 일치하지 않아 SOAP 요청 실패 발생

**해결 방법:**
- WSDL을 직접 파싱하여 실제 SOAP 인터페이스 정의 사용
- `scripts/generate_tests_from_wsdl.py` 스크립트 작성
- XML Schema에서 필드 추출, 순서도 WSDL 정의대로 유지

### 2. 전체 시스템 테스트 케이스 업데이트

총 102개 테스트 케이스 WSDL 기반으로 업데이트 완료
- NSTEPW: 42개, GENESIS: 18개, ICIS: 23개
- KPOP: 4개 (PAY0001~0004)
- KTCARD: 8개, GCAMS: 1개 등

### 3. 웹 대시보드 개발

접속: http://127.0.0.1:8000/dashboard.html
- 테스트 선택 및 실행
- 실시간 상태 업데이트
- 요청/응답 패킷 상세 표시

## 핵심 스크립트

### generate_tests_from_wsdl.py

WSDL에서 직접 파싱하여 올바른 SOAP 테스트 케이스 생성

```bash
python3 scripts/generate_tests_from_wsdl.py kpop ktcard nstepc
```

## 실행 방법

```bash
cd backend
source venv/bin/activate
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

대시보드: http://127.0.0.1:8000/dashboard.html
API 문서: http://127.0.0.1:8000/api/docs
