# Step 03 맥락 정보

## 이전 Step(02 검색) 결과 요약 — ✅ 코드 완료 (실물 셀렉터는 검증 대기)
- `scripts/saramin/search.py`:
  - 순수 헬퍼(테스트됨): `build_search_url`, `clean_posting_url`, `filter_items`
  - 구동부(실물 검증 대상): `collect_from_page`, `search_industry`, `collect_posting_urls`
  - 반환: `[{industry, title, url}]` (직무필터 통과 + URL 정규화 중복제거)
- `page_selectors.py`: `SEARCH_URL_TEMPLATE` + `recruit_title_link` 추가(⚠️ 실물 검증 필요)
- `config`: `max_pages_per_industry`(기본 50) 추가 — 무한루프 방지.

## 이 Step에서 할 일 / 재사용
- `posting.py` 의 **순수** `parse_html(html, item) -> PostingRecord` 작성 + HTML 픽스처 회귀테스트.
- `PostingRecord`(step-00) 재사용. 파싱 규칙은 여기(parse_html)에만 → step-04가 위임(I5 예정).
- 셀렉터는 `page_selectors.SEL`에 상세부 키 추가(리터럴 금지, I2 강제 중).

## 강제 현황(harness)
- 게이트 6종 통과. 활성 불변식: I1·I2·I3·I4·I6·I8·I9·I10 (전부 위반 주입 차단 검증).
- I5(파싱 위임)는 step-04에서 추가 예정.

## 주의
- 로그인/검색 셀렉터는 오프라인 추정값 → 사용자 최초 실물 로그인·검색 때 확정.
- 픽스처는 담당자 유/무, 다중 근무지 등 다양한 유형 포함.
