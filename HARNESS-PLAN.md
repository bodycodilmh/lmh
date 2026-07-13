# Harness 강제 계획 — saramin-crawler

> "규칙을 문서에 쓰는 건 부탁이다. 린터로 강제하는 건 법이다."
> dd(분해)가 "무엇을 만들지"를 나눴다면, 이 문서는 "AI가 어떤 모델이든 규격을 못 벗어나게" 강제한다.

이 문서는 dd 재편에서 도출한 위험 중 **문서 규칙만으로는 안 지켜지는 것**을 harness(린터·구조테스트·
pre-commit·CI)로 강제하는 계획이다. bob→dd→harness 파이프라인의 Phase 7에 해당.

---

## 0. 왜 harness인가 (이 프로젝트 한정)
이 크롤러의 오류는 "코드가 안 돌아서"가 아니라 **"조용히 틀린 데이터를 쌓아서"** 터진다.
- `norm()`이 두 곳에 있으면 → 중복 판정이 미묘하게 어긋나 **중복 행 누적**.
- 파싱 셀렉터가 코드 곳곳에 흩어지면 → 사이트 개편 시 **일부 필드만 빈칸**인데 크롤은 계속 성공.
- 필드 순서가 모델과 시트에서 어긋나면 → **엉뚱한 컬럼에 기록**.
이런 건 런타임에 예외가 안 나므로 **커밋 시점에 기계가 막아야** 한다.

---

## 1. 불변식(Invariant) → 강제 수단 매핑

| # | 불변식 (반드시 참이어야 함) | 강제 수단 | 유형 |
|---|------------------------------|-----------|------|
| I1 | `norm`/`dedup_key`는 `saramin/normalize.py`에만 정의 | 커스텀 린터: 다른 파일의 `def norm(`/`def dedup_key(` 금지 | 구조 |
| I2 | 셀렉터 문자열은 `selectors.py`(또는 md 로더)에만 존재 | 커스텀 린터: `.py`에서 CSS/XPath 리터럴 패턴 감지 시 에러 | 구조 |
| I3 | `PostingRecord` 필드 순서 == 시트 헤더 순서 | 구조 테스트: 모델 필드 튜플 == `sheets.HEADER` 비교 | 테스트 |
| I4 | 순수 모듈(model/normalize/jobfilter/config)은 playwright/gspread import 금지 | 커스텀 린터: 해당 파일 import 화이트리스트 | 구조 |
| I5 | 파싱 규칙은 `parse_html`에만, `parse_posting`은 위임만 | 커스텀 린터: posting.py 실물 함수 내 BeautifulSoup/select 호출 금지 | 구조 |
| I6 | 세션 판정은 `session.py`만 (복붙 금지) | 커스텀 린터: 타 파일에서 로그인 판정 셀렉터 사용 금지 | 구조 |
| I7 | append 전 `dedup_key ∈ seen` 검사가 반드시 선행 | 구조 테스트: crawl 경로에 dedup 게이트 존재 + 단위테스트 시나리오 | 테스트 |
| I8 | 순수 코어는 항상 유닛테스트 통과 | pre-commit: `pytest tests/test_core.py tests/test_parse.py` | 게이트 |
| I9 | config 로드는 스키마 검증을 통과해야 함 | 구조 테스트: 잘못된 config 샘플로 `load_config` 예외 확인 | 테스트 |
| I10 | 시크릿(service_account.json, .pw-profile) 커밋 금지 | pre-commit: 경로/패턴 차단 + `.gitignore` 강제 | 게이트 |

---

## 2. 에러 = 프롬프트 (❌✅📖🔧 4요소)
커스텀 린터 에러 메시지는 **AI가 스스로 고치도록** 다음 4요소를 포함한다.

예시 — I1 위반(`norm` 중복 정의):
```
❌ saramin/sheets.py:42 에 norm() 을 재정의했습니다.
✅ norm/dedup_key 는 saramin/normalize.py 의 단일 정의만 사용하세요.
📖 이유: 중복 정의 시 정규화 규칙이 어긋나 중복 판정이 깨지고 시트에 중복 행이 쌓입니다(I1).
🔧 조치: 이 정의를 삭제하고 `from saramin.normalize import norm, dedup_key` 로 교체.
```

예시 — I2 위반(셀렉터 하드코딩):
```
❌ saramin/posting.py:88 에 CSS 셀렉터 리터럴('.company_name')이 있습니다.
✅ 모든 셀렉터는 references/saramin-selectors.md(→ selectors.py 로더)에 등록 후 이름으로 참조하세요.
📖 이유: 셀렉터가 흩어지면 사이트 개편 시 일부 필드만 조용히 빈칸이 됩니다(I2).
🔧 조치: SEL['company_name'] 형태로 바꾸고 셀렉터 값은 selectors 에 추가.
```

---

## 3. Level별 점진 적용 (한 번에 다 넣지 않는다)

### Level 0 — 규칙 문서화 (dd 완료 시점에 이미 존재)
- `AGENTS.md`/`CLAUDE.md`에 I1~I10 요약 + "실수 누적" 섹션 자리.

### Level 1 — 기본 린터/포매터 (step-00 직후)
- ruff(+ 포맷), mypy(순수 모듈만 strict). import 정렬.
- 목적: 스타일·타입 표준화로 diff 노이즈 제거.

### Level 2 — pre-commit 게이트 (step-00~03 사이)
- `.pre-commit-config.yaml`:
  - ruff / mypy
  - `pytest tests/test_core.py tests/test_parse.py` (I8)
  - 시크릿 차단 훅 (I10)
- 커밋하려면 순수 코어 + 파싱 픽스처 테스트가 **반드시 통과**.

### Level 3 — 커스텀 린터 + 구조 테스트 (step-05~06 사이)
- `harness/checks/` 아래 프로젝트 전용 검사기:
  - `check_single_source.py` → I1, I6
  - `check_no_selector_literals.py` → I2
  - `check_pure_imports.py` → I4
  - `check_parse_delegation.py` → I5
  - `test_contract.py` → I3, I9 (모델↔시트 헤더, config 스키마)
  - `test_dedup_gate.py` → I7 (중복 게이트 시나리오)
- 이 검사기들을 pre-commit + CI 양쪽에서 실행.

### Level 유지 — 자가 개선 루프
- **실수 → 규칙 누적:** 크롤 중 새 실패 유형(예: 특정 센터 유형 파싱 실패)이 나오면
  ① 그 HTML을 픽스처로 추가 ② 실패를 재현하는 테스트 추가 ③ 필요 시 린터 규칙 1줄 추가.
  → "같은 실수 2번은 harness의 실패"라는 기준 유지.
- **가비지 컬렉션:** selectors.md에 있으나 코드에서 안 쓰는 셀렉터, 죽은 규칙 주기적 제거.

---

## 4. dd step과의 결합 지점 (언제 무엇을 강제하나)

| dd step | 완료 시 켜는 harness |
|---------|----------------------|
| 00 코어 | Level 1 린터 + I4(순수 import) + I8(코어 테스트) |
| 01 셋업로그인 | I6(세션 단일소스) |
| 02 검색 | I2(셀렉터 격리) 적용 시작 |
| 03 파싱로직 | I5(위임) + 픽스처 회귀테스트를 pre-commit에 |
| 05 시트연동 | I3(모델↔헤더) + I1(norm 단일소스) |
| 06 순회재개 | I7(dedup 게이트) + I10(시크릿) 최종 확인 |

---

## 5. CI(선택) — 결정론적 검증
- 로컬 pre-commit을 우회해도 막도록, 푸시 시 CI에서 동일 검사 재실행(브라우저 불필요한
  순수/구조 테스트만 → 빠르고 결정론적). 실물 크롤 테스트는 CI 제외(로그인·ToS 이유).

---

## 6. 적용 현황 (2026-07-13 — harness 실제 세팅 완료)

Level 0→2 + 커스텀 구조테스트 일부를 **실제 파일로 강제**함. 전체 게이트 6종 통과 확인.
위반 주입 테스트로 I1·I4가 실제로 차단하는 것까지 검증(원복 후 통과).

| 항목 | 파일 | 상태 |
|------|------|------|
| Level 0 규칙 문서 | `AGENTS.md` (I1~I10 + 실수누적 섹션) | ✅ |
| Level 1 린터 | `ruff.toml` | ✅ 통과 |
| Level 1 타입 | `mypy.ini` (순수 코어 strict) | ✅ 통과 |
| Level 2 게이트 | `.pre-commit-config.yaml` (전부 로컬/venv, 오프라인) | ✅ install됨 |
| 구조테스트 | `tests/test_architecture.py` | ✅ I1·I3·I4·I10 강제 |
| 코어 게이트 | pre-commit `core-tests` | ✅ 26 passed |
| 시크릿 차단 | `block-secrets` 훅 + `.gitignore` | ✅ |

**추가 적용(step-01~04 완료 시점):**
- ✅ I6 세션 단일소스 → `test_session_logic_only_in_session` (위반 주입 차단 검증됨)
- ✅ I2 셀렉터 리터럴 금지 → `test_no_selector_literals_outside_registry` (위반 주입 차단 검증됨)
- ✅ I5 파싱 위임 → `test_parse_posting_delegates_not_parses` (위반 주입 차단 검증됨)
- ✅ 파싱 회귀테스트 → `test_parse.py` (살균 픽스처 `tests/fixtures/sanitized/`)

**추가 적용(step-05·06 완료 시점):**
- ✅ I7 dedup 게이트 → `test_dedup_gate_before_append_in_crawl` + `test_dedup_gate.py` (위반 주입 차단 검증됨)
- ✅ I3 재정의 → 시트 매핑↔SHEET_HEADER 길이(사용자 시트 레이아웃 반영)
- ✅ I10 자가수정 → 로컬 존재 허용 + git 추적 차단

**활성 불변식: I1~I10 전체** (모두 위반 주입으로 차단 검증 완료). harness 계획 100% 적용.

**게이트 실행:** `./.venv/bin/pre-commit run --all-files`
**커밋 시 자동 실행:** `git commit` 시 6종 훅이 돌고, 하나라도 실패하면 커밋 차단.
