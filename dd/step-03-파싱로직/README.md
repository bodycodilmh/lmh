# Step 03: 파싱 순수로직 + HTML 픽스처 회귀테스트

## 목표
공고 상세 HTML에서 4필드를 뽑는 **순수 함수**를 만들고, 저장된 HTML 픽스처로
**회귀테스트**를 건다. 사이트 개편 시 "조용한 빈칸 수집"을 테스트가 즉시 잡게 한다.

## Input
- `../step-00-코어/output/` (`PostingRecord`)
- 공고 상세 HTML 픽스처 5+건 (`tests/fixtures/*.html`) — step-02 `--dump` URL에서 수동 저장

## Output (→ `output/`)
- `scripts/saramin/posting.py` — `parse_html(html, item) -> PostingRecord`
- `references/saramin-selectors.md` 상세부(회사명/근무지위치/담당자/연락처/접수방법)
- `tests/fixtures/*.html`, `tests/test_parse.py`
- 검증: `pytest tests/test_parse.py` — 픽스처별 기대 필드값 일치

## 작업 지시사항
1. `parse_html(html, item)`: BeautifulSoup/lxml로 파싱(브라우저 불필요).
   - 상단 회사명=사업자명, "근무지위치" 블록=주소, "접수 기간 및 방법"/담당자영역=담당자·연락처.
   - **없으면 빈 문자열**(Spec 8장). 연락처 하이픈 통일, 주소 공백 정리.
2. 각 픽스처의 기대값을 `test_parse.py`에 표로 명시 → 회귀 방어.
3. 필드 하나가 안 잡히면 예외 대신 **빈칸 + 경고 플래그** 반환(격리는 step-06).

## 기술적 제약
- **브라우저 의존 금지** — 입력은 HTML 문자열. (실물 페이지 연결은 step-04)
- 셀렉터는 `saramin-selectors.md` 경유.
- 픽스처는 여러 센터 유형(담당자 있음/없음, 다중 근무지)을 포함할 것.
