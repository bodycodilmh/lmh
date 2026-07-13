# Step 08: 스케줄(launchd) + 운영 문서

## 목표
매주 금요일 자동 실행을 로컬 launchd로 설정하고, 최초 셋업~주간 운영을 문서화한다.

## Input
- `../step-07-견고성/output/` (완성·안정화된 crawl.py)

## Output (→ `output/`)
- `com.saramin.crawler.plist` (launchd, 매주 금요일)
- `run.sh` (venv 활성화 + crawl 실행 + 로그 리다이렉트)
- `OPERATIONS.md` (운영 가이드)
- 검증: `launchctl load` 후 수동 트리거로 1회 정상 실행

## 작업 지시사항
1. **launchd plist:** `StartCalendarInterval`로 매주 금요일 지정 시각. 설치/해제 명령을 문서화.
   (클라우드 불가 — 로컬 브라우저 세션 필요, Spec 7장)
2. **run.sh:** 프로젝트 경로 고정, venv 활성화, `crawl.py` 실행, stdout/stderr → `logs/`.
3. **OPERATIONS.md:**
   - 최초 셋업: playwright install, 서비스계정 시트 공유, **최초 수동 로그인 1회**
   - 주간 흐름 / 세션 만료 시 대처(알림 오면 로그인 후 재실행)
   - 시트 컬럼 설명, dry-run 사용법, 셀렉터 깨졌을 때 수정 위치(`saramin-selectors.md`)

## 기술적 제약
- 요일/시각은 plist에 명시(변경법 문서화).
- ToS 배려: 저속·증분·단일 세션 유지, 병렬 요청 금지.
