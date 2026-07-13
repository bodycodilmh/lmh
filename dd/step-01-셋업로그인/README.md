# Step 01: 셋업 + 로그인/세션 매니저

## 목표
Playwright(headed·persistent)를 띄우고, 사람인 **로그인/세션 상태를 판정하는 단일 모듈**을
만든다. 이 세션 로직은 step-07(세션만료 감지)에서도 그대로 재사용한다.

## Input
- `../step-00-코어/output/` (`config.py`)

## Output (→ `output/`)
- `scripts/crawl.py` 엔트리 스켈레톤 (로그인 대기까지)
- `scripts/saramin/session.py` — `launch(config)`, `is_logged_in(page)`, `wait_for_login(page)`
- `requirements.txt`, `references/saramin-selectors.md`(로그인 판정 셀렉터)
- 검증: 실행 → 크롬 표시 → 수동 로그인 후 "로그인 확인됨" 출력, 재실행 시 세션 재사용

## 작업 지시사항
1. `session.launch(config)`: `chromium.launch_persistent_context(user_data_dir, headless=False)`.
2. `is_logged_in(page)`: 마이페이지/로그아웃 요소 존재로 판정 → **step-07이 순회 중 재호출**.
3. `wait_for_login(page)`: 미로그인 시 안내 출력 후 폴링, 감지되면 반환.
4. `crawl.py`는 config 로드 → launch → wait_for_login 까지만(순회는 step-06에서 확장).

## 기술적 제약
- config는 step-00 `load_config` **재사용**(직접 파싱 금지).
- 로그인 판정 셀렉터는 `saramin-selectors.md` 경유.
- **세션 판정 로직은 session.py에만** 존재(step-07에서 복붙 금지 → import).
- 자격증명 저장 금지, headless=False 고정.
