# Step 05: Google Sheets 연동

## 목표
서비스계정 JSON으로 대상 시트에 접속해, 기존 중복키를 읽고 신규 레코드를 append한다.

## Input
- `../step-00-코어/output/` (`PostingRecord`, `normalize.dedup_key`)
- `service_account.json` (사용자 제공), 대상 시트를 `client_email`에 편집자 공유 필요

## Output (→ `output/`)
- `scripts/saramin/sheets.py`
- 검증: 더미 레코드 1건 append + 기존 키 로드 개수 출력

## 작업 지시사항
1. `open_sheet(config)`: gspread+google-auth 서비스계정 인증 → `sheet_id`/`sheet_gid` 워크시트.
2. 헤더 없으면 `PostingRecord` 필드 순서대로 1행 작성(모델과 **단일 소스** 유지).
3. `load_existing_keys(ws)`: 전 행 → `dedup_key` 집합 반환(코어 함수 재사용).
4. `append_record(ws, record)` + 배치 append 옵션(중량 규모 API 절약).
5. 수집일은 실행 시각을 인자로 받아 기록(스크립트 상단 1회 계산).

## 기술적 제약
- **norm/dedup_key/필드순서는 step-00 재사용**(재정의 금지).
- gspread 쿼터 배려 → batch 우선, 429 백오프.
- service_account 경로/공유 권한 오류 시 명확한 안내.
