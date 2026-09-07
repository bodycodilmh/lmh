# AGENTS.md — saramin-crawler 에이전트 규칙 (harness 강제)

> ## 🛑 실행 중단 상태 (2026-09-04) — 코드를 고치기 전에 읽을 것
>
> 법적 위험이 확인되어 이 스킬은 **중단**됐다. `scripts/saramin/legal.py` 가 단일 차단 소스이고,
> 사람인에 접속하는 스크립트 3개(`crawl.py`·`capture_posting.py`·`verify_selectors.py`)는
> 전부 `legal.require_acknowledgement()` 를 통과해야 브라우저를 띄운다.
>
> **불변식 I11 — 게이트 우회 금지.** 다음을 하지 말 것:
> - 게이트 호출을 지우거나 조건부로 만드는 것
> - `--force` 같은 우회 플래그를 만드는 것
> - 비대화형 통과를 허용하는 것(무인 자동실행 금지)
> - `legal_ack` 를 코드에서 자동으로 채우는 것(승인은 사람이 한다)
>
> `tests/test_legal.py` 가 위를 검사한다. 기본값은 **차단**이며, `legal_ack` 키가 없으면 차단이다.
> 근거: 프로젝트 폴더 `법적_위험_검토.md`


> 이 파일의 규칙은 **문서 부탁이 아니라 법**이다. 대부분 ruff/mypy/pre-commit/구조테스트로 강제된다.
> 강제 수단이 붙은 규칙은 위반 시 **커밋이 막힌다**. 설계 근거: `SPEC.md`, 강제 계획: `HARNESS-PLAN.md`.

## 프로젝트 한 줄
사람인 채용공고(헬스/필라테스/요가/스포츠센터/PT샵)에서 사업자명·주소·담당자·연락처·이메일·업종을
수집해 Google Sheets에 **증분** 저장. 매주 금요일 자동. 코드: `scripts/saramin/`, 테스트: `tests/`.

## 불변식(Invariant) — 위반 = 커밋 차단

| ID | 규칙 | 강제 수단 |
|----|------|-----------|
| I1 | `norm`/`dedup_key`는 `saramin/normalize.py`에만 정의. 나머지는 import | 구조테스트 `test_architecture.py` |
| I2 | CSS/XPath 셀렉터 리터럴은 `references/saramin-selectors.md`(→ 로더)에만 | 구조테스트(셀렉터 도입 step부터) |
| I3 | 시트 행 매핑(`sheets.record_to_sheet_row`) 길이 == `sheets.SHEET_HEADER` | 구조테스트 |
| I4 | 순수 모듈(model/normalize/jobfilter/config)은 playwright/gspread/bs4/lxml import 금지 | 구조테스트 |
| I5 | 파싱 규칙은 `parse_html`에만, `parse_posting`은 위임만 | 구조테스트(파싱 step부터) |
| I6 | 세션 판정은 `session.py`에만(복붙 금지) | 구조테스트(로그인 step부터) |
| I7 | 기록 전 dedup 게이트(`admit`) 선행 | `pipeline` 구조테스트 + `test_pipeline` 통합테스트 |
| I8 | 코어/파싱 유닛테스트는 항상 통과 | pre-commit `pytest` 게이트 |
| I9 | config는 스키마 검증 통과해야 로드 | `config.load_config` + 테스트 |
| I10 | 시크릿(`service_account.json`, `.pw-profile`) 커밋 금지 | `.gitignore` + pre-commit 차단 |

## 반드시 지키는 코딩 규칙
- 순수 모듈에 브라우저/네트워크 코드 넣지 말 것(I4).
- 중복 판정·정규화·직무필터·세션판정·파싱은 **단일 소스**에서 import(재구현 금지).
- 셀렉터 하드코딩 금지(I2). 필드 순서 임의 변경 금지(I3). **법적 승인 게이트 우회 금지(I11).**
- headless=False 고정, 자격증명 저장 금지.

## 에이전트 실수 방지 규칙 (피드백 루프로 관리)
> 에이전트가 실수할 때마다 여기에 1줄 추가한다. "같은 실수 2번은 harness의 실패."
> 형식: `[YYYY-MM-DD]: [실수] → [방지 규칙/강제 수단]`

<!-- 규칙 추가 예시:
[2026-07-13]: 특정 센터 공고에서 담당자 파싱 실패 → 해당 HTML을 tests/fixtures에 추가 + test_parse 케이스 보강
-->

## 검증 명령
- 유닛/구조 테스트: `./.venv/bin/python -m pytest tests/ -q`
- 린트/포맷: `./.venv/bin/ruff check scripts tests` / `./.venv/bin/ruff format scripts tests`
- 타입(순수 모듈): `./.venv/bin/mypy scripts/saramin/model.py scripts/saramin/normalize.py scripts/saramin/jobfilter.py scripts/saramin/config.py`
- 전체 게이트: `./.venv/bin/pre-commit run --all-files`
