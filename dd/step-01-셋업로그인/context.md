# Step 01 맥락 정보

## 이전 Step(00 코어) 결과 요약 — ✅ 완료·검증됨
코드는 `scripts/saramin/` 에 직접 구축(= 최종 트리). 유닛테스트 26개 통과.
- `model.py`: `PostingRecord`(FIELD_ORDER==HEADER 계약, import 시 자기검증), `.is_valid()`, `.to_row()`
- `normalize.py`: `norm(s)`, `dedup_key(record)` — ★중복 판정 유일 소스
- `jobfilter.py`: `passes_job_filter(title, job_keywords)`
- `config.py`: `load_config(path) -> Config`, `ConfigError`

## 이 Step에서 재사용할 것 (재구현 금지)
- 설정은 `from saramin.config import load_config` 로만 로드.
- 세션 판정 로직은 `session.py`에 **단독** 정의 → step-07이 import.

## 핵심 결정사항
- Python 3.11+ 목표지만 현재 로컬은 3.9.6 → 코어는 3.9 호환으로 작성. 브라우저 step은 venv 필요.
- 테스트 실행: `./.venv/bin/python -m pytest tests/ -q` (루트 conftest.py가 scripts/ 경로 주입)

## 주의할 점
- headless=False 고정, 자격증명 저장 금지, 셀렉터는 references/saramin-selectors.md 경유.
