# NSTEPW SOAP Protocol Test Automation

Flux-Fly의 NSTEPW SOAP 프로토콜 (NW001-NW048) 자동 테스트 시스템

## 📋 개요

47개의 NSTEPW SOAP 프로토콜을 자동으로 파싱하고, 테스트 케이스를 생성하며, Flux-Taster API를 통해 순차적으로 테스트를 실행합니다.

## 🗂️ 생성된 파일 구조

```
flux-taster/
├── scripts/                           # 자동화 스크립트
│   ├── parse_protocols.py            # Java 프로토콜 파서
│   ├── generate_test_templates.py    # XML 테스트 템플릿 생성기
│   ├── register_testcases.py         # Flux-Taster API 등록
│   ├── run_sequential_tests.py       # 순차 테스트 실행기
│   └── README.md                     # 이 파일
├── data/
│   └── protocols_metadata.json       # 파싱된 프로토콜 메타데이터
├── test_templates/
│   ├── xml/                          # SOAP 요청/응답 XML 템플릿
│   │   ├── NW001_request.xml
│   │   ├── NW001_response_pattern.xml
│   │   └── ...
│   ├── testcases/                    # 개별 테스트 케이스 JSON
│   │   ├── NW001_testcase.json
│   │   └── ...
│   ├── complete_test_suite.json      # 전체 테스트 스위트
│   ├── test_suite_summary.txt        # 요약 정보
│   └── registration_results.json     # API 등록 결과
└── test_results/                     # 테스트 실행 결과
    ├── test_report_YYYYMMDD_HHMMSS.json
    ├── test_report_YYYYMMDD_HHMMSS.html
    └── test_summary_YYYYMMDD_HHMMSS.txt
```

## 🚀 사용 방법

### Step 1: 프로토콜 파싱 (완료됨 ✓)

```bash
cd /Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내\ 드라이브/KellyGoogleSpace/flux-taster
python3 scripts/parse_protocols.py
```

**결과:**
- 47개 프로토콜 메타데이터 추출 완료
- `data/protocols_metadata.json` 생성

### Step 2: 테스트 템플릿 생성 (완료됨 ✓)

```bash
python3 scripts/generate_test_templates.py
```

**결과:**
- 94개 XML 파일 생성 (각 프로토콜별 request/response)
- 47개 테스트 케이스 JSON 생성
- 전체 테스트 스위트 JSON 생성

### Step 3: Flux-Taster API에 테스트 케이스 등록

**전제 조건:** Flux-Taster 서버 실행 중

```bash
# 서버 상태 확인
curl http://localhost:8000/api/docs

# 테스트 케이스 등록
python3 scripts/register_testcases.py
```

**결과:**
- Flux-Taster에 테스트 스위트 생성
- 47개 테스트 케이스 등록
- `test_templates/registration_results.json` 생성

### Step 4: 순차 테스트 실행 (Flux-Fly 준비 후)

**전제 조건:**
1. Flux-Fly 모니터링 대시보드 완료
2. NSTEPW SOAP 엔드포인트 실행 중

```bash
# 테스트 실행
python3 scripts/run_sequential_tests.py
```

**결과:**
- 47개 프로토콜 순차 실행
- JSON, HTML, TXT 형식 리포트 생성
- `test_results/` 디렉토리에 저장

## 📊 테스트 프로토콜 목록

| Protocol | Service Name | Description |
|----------|--------------|-------------|
| NW001 | 부가서비스 요금 내역 | 부가서비스 요금 조회 |
| NW002 | 당월청구 항목별 요금 조회 | 당월 청구 내역 |
| NW003 | 해지고객 청구정보 조회 | 해지 고객 정보 |
| ... | ... | ... |
| NW048 | 요금제 할인가입 가능여부 | 요금제 할인 체크 |

*전체 목록: `test_templates/test_suite_summary.txt` 참조*

## 🔧 설정 변경

### 엔드포인트 URL 변경

테스트 케이스 생성 시 기본 엔드포인트는 `http://localhost:8080/soap/nstepw`입니다.

실제 엔드포인트로 변경하려면:

```python
# generate_test_templates.py 수정
testcase = {
    ...
    "endpoint_url": "http://YOUR_ACTUAL_ENDPOINT/soap/nstepw",
    ...
}
```

또는 등록 후 Flux-Taster API에서 수정:

```bash
curl -X PUT http://localhost:8000/api/taster/cases/{case_id} \
  -H "Content-Type: application/json" \
  -d '{"endpoint_url": "http://new-endpoint.com/soap/nstepw"}'
```

### 테스트 간 지연 시간 조정

```python
# run_sequential_tests.py에서
runner.run_all_tests(suite_id, delay_between_tests=0.5)  # 0.5초 → 원하는 값으로 변경
```

### Assertion 규칙 수정

각 테스트 케이스 JSON 파일에서 assertions 배열 수정:

```json
{
  "assertions": [
    {
      "field": "status_code",
      "rule_type": "EXACT_MATCH",
      "expected_value": "200"
    },
    {
      "field": "body",
      "rule_type": "CONTAINS",
      "expected_value": "<ResCode>0</ResCode>"
    }
  ]
}
```

## 📝 지원되는 Validation Rules

- `EXACT_MATCH`: 정확히 일치
- `CONTAINS`: 포함 여부
- `REGEX`: 정규표현식
- `XPATH`: XPath 표현식 (XML)
- `JSONPATH`: JSONPath 표현식
- `LESS_THAN`: 미만 (숫자/시간)
- `GREATER_THAN`: 초과 (숫자/시간)

## 🎯 다음 단계

1. **Flux-Fly 모니터링 대시보드 완료 대기**
   - 대시보드 완료 후 알림

2. **실제 SOAP 엔드포인트 확인**
   - Flux-Fly에서 NSTEPW 엔드포인트 URL 확인
   - 테스트 케이스의 endpoint_url 업데이트

3. **테스트 케이스 등록**
   ```bash
   python3 scripts/register_testcases.py
   ```

4. **순차 테스트 실행**
   ```bash
   python3 scripts/run_sequential_tests.py
   ```

5. **리포트 확인**
   - HTML 리포트: 브라우저에서 열기
   - JSON 리포트: 상세 데이터 분석
   - TXT 리포트: 간단한 요약

## 🐛 트러블슈팅

### API 연결 실패
```
✗ Flux-Taster API is not available at http://localhost:8000
```

**해결:**
```bash
cd backend
source venv/bin/activate
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 테스트 케이스 등록 실패
```
✗ Failed to create test case
```

**해결:**
1. Swagger UI에서 수동으로 생성 시도: http://localhost:8000/api/docs
2. 에러 메시지 확인
3. 테스트 케이스 JSON 구조 검증

### 인코딩 에러
```
UnicodeDecodeError: 'utf-8' codec can't decode
```

**해결:**
- 스크립트에서 자동으로 EUC-KR 폴백 처리됨
- 여전히 실패하면 파일 인코딩 확인

## 📞 문의

문제 발생 시:
1. 로그 파일 확인
2. Swagger UI에서 API 상태 확인
3. 스크립트 실행 결과 메시지 확인

---

**생성일:** 2025-10-15
**버전:** 1.0.0
**대상 프로토콜:** NW001-NW048 (47개)
