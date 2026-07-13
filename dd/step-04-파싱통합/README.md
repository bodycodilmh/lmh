# Step 04: 파싱 실물 통합

## 목표
step-03의 순수 파서를 **실물 Playwright 페이지**에 연결해, 동적 로딩/iframe까지 포함한
실제 공고에서 파싱이 되는지 검증한다.

## Input
- `../step-03-파싱로직/output/` (`parse_html`)
- `../step-02-검색/output/` (공고 URL 목록)
- `../step-01-셋업로그인/output/` (context)

## Output (→ `output/`)
- `scripts/saramin/posting.py` 에 `parse_posting(page, item)` 추가
- 검증: 서로 다른 공고 **샘플 5건** 실시간 파싱 → 5필드 콘솔 출력

## 작업 지시사항
1. `parse_posting(page, item)`: URL 이동 → 필요한 영역 `wait_for_selector` →
   `page.content()` 확보 → **step-03 `parse_html`에 위임**(파싱 규칙 중복 금지).
2. iframe/지연로딩 대응은 이 step에서만(순수 파서는 건드리지 않음).
3. 실물에서만 발견되는 케이스가 있으면 그 HTML을 **step-03 픽스처로 추가**하고 test 보강.

## 기술적 제약
- 파싱 규칙은 step-03에만. 이 step은 **페이지 → HTML 확보 + 위임**만.
- 스크린샷은 `config.save_screenshots=true`일 때만(기본 끔).
