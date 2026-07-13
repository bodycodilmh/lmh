# Step 02 맥락 정보

## 이전 Step(01 셋업로그인) 결과 요약 — ✅ 코드 완료 (실물 로그인은 사용자 실행)
- `scripts/saramin/session.py`: `launch(config)`, `is_logged_in(page)`, `wait_for_login(page, poll_sec, timeout_sec)`, `close(pw, ctx)` — ★세션 단일 소스(I6)
- `scripts/saramin/page_selectors.py`: `SEL` 딕셔너리 + `HOME_URL` — ★셀렉터 단일 소스(I2)
- `scripts/crawl.py`: config 로드 → launch → wait_for_login 까지. `--config` 인자.
- 전체 게이트 6종 통과. I6 위반 주입 차단 검증됨.

## 이 Step에서 할 일 / 재사용
- `search.py` 작성. 필터는 `from saramin.jobfilter import passes_job_filter` **재사용**.
- 셀렉터는 `page_selectors.SEL`에 **검색부 키 추가**(하드코딩 금지) → 그다음 `test_architecture`에
  **I2 리터럴 금지 테스트**를 추가해 강제(HARNESS-PLAN 미적용 목록).

## 핵심 결정사항 / 주의
- 로그인 셀렉터(`logged_in_marker` 등)는 **오프라인 추정값** → 최초 실물 로그인 때 검증 후 값 교체.
- 실행 전제: 사용자가 `python scripts/crawl.py`로 최초 1회 수동 로그인(세션은 `.pw-profile`에 저장).
- headless=False 고정, `config.json`은 gitignore됨.
