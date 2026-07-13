# Step 06: 순회 오케스트레이션 + 중복/재개 + 멱등성 + dry-run

## 목표
검색→파싱→저장을 하나의 순회로 통합하고, 전체 DB 중복 제거·체크포인트 재개·중복 append 방지·
dry-run을 구현한다. (중량 규모의 심장)

## Input
- step-02(search) · step-04(parse_posting) · step-05(sheets) · step-00(dedup) 산출물

## Output (→ `output/`)
- `scripts/crawl.py` 완성 (전체 순회)
- 런타임: `state.json`(처리 URL), `failed.json`(실패 URL)
- 검증: 재실행 시 기존 건 스킵(중복 미저장), `--dry-run` 시 시트 미기록 확인

## 작업 지시사항
1. 시작 시 `sheets.load_existing_keys()` → `seen`(전체 DB). `state.json` 처리완료 URL 로드 → 재개.
2. 업종별 `collect_posting_urls` → 각 URL: `parse_posting` →
   `dedup_key ∈ seen`이면 스킵, 아니면 **append 성공 후** `seen.add` + `state.json` 기록.
3. **멱등성:** 순서 = (파싱 → dedup 검사 → append → state기록). 크래시로 append 후 state 누락돼도
   다음 실행 때 `seen`(시트 기반)이 중복 append를 막음 → **이중 안전망**.
4. **dry-run:** `--dry-run`이면 append 대신 로그만(개발 중 DB 오염 방지).
5. 공고 단위 try/except → 실패는 `failed.json` 적재, 순회는 계속.
6. 매주 실행 시 `seen`=전체 DB → **신규 업체만 append**(증분).

## 기술적 제약
- dedup/키는 step-00 함수만. state/failed는 **원자적 쓰기**(임시파일→rename).
- 공고 간 랜덤 딜레이(config), 업종 사이 더 긴 휴지.
