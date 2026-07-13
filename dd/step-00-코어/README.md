# Step 00: 코어 (브라우저 없는 순수 기반)

## 목표
브라우저·네트워크 없이 **유닛테스트로 검증되는 순수 기반**을 먼저 만든다.
이후 모든 step이 이 계약/함수를 재사용해 중복 정의와 계약 드리프트를 원천 차단한다.

## Input
- `~/.claude/skills/saramin-crawler/SPEC.md` (4·8·9장)

## Output (→ `output/`)
- `scripts/saramin/model.py` — `PostingRecord` dataclass + `validate()`
- `scripts/saramin/normalize.py` — `norm(s)`, `dedup_key(record)` (★유일 소스)
- `scripts/saramin/jobfilter.py` — `passes_job_filter(title, job_keywords)`
- `scripts/saramin/config.py` — config 로드 + **스키마 검증**(누락/오타 즉시 실패)
- `tests/test_core.py` — 위 4개 유닛테스트
- 검증: `pytest tests/test_core.py` 전부 통과 (브라우저 불필요)

## 작업 지시사항
1. `PostingRecord(사업자명, 근무지주소, 담당자, 연락처, 업종, 공고명, url, 수집일)` +
   `validate()`(필수필드 존재·타입). 필드 순서 = 시트 컬럼 순서와 **동일**.
2. `norm(s)`: 공백/특수문자 제거·소문자·시도명 표준화. `dedup_key(r)=norm(사업자명)+"|"+norm(주소)`.
   → **이 파일이 dedup의 유일 정의처.** step-05/06은 반드시 import.
3. `passes_job_filter`: 공고명에 직무 키워드 중 하나라도 포함(부분일치, norm 기반). 표 케이스 테스트.
4. `load_config(path)`: 필수키(industries, job_keywords, sheet_id, service_account_path 등) 검증,
   없으면 명확한 메시지로 즉시 예외.

## 기술적 제약
- 표준 라이브러리 + pytest만. **playwright/gspread import 금지**(순수성 유지).
- 이 step의 함수는 다른 step에서 **재정의 금지, import만** 허용.
