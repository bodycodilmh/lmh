# Step 02: 검색 + 필터 → 공고 URL 목록

## 목표
5개 업종 키워드로 검색하고, **공고명 직무필터(코어 재사용)**를 통과한 공고 URL을 모은다.

## Input
- `../step-01-셋업로그인/output/` (로그인된 context, session.py)
- `../step-00-코어/output/` (`jobfilter.passes_job_filter`)

## Output (→ `output/`)
- `scripts/saramin/search.py`
- `references/saramin-selectors.md` 검색부(검색창/결과카드/제목/다음페이지)
- 검증: 업종별 필터통과 URL 개수 + 샘플 출력, `--dump`로 URL 목록 파일 저장(step-04 픽스처 확보용)

## 작업 지시사항
1. `search(context, industry)`: `search?searchword=<업종>` 이동 → 결과카드에서 **공고명+URL** 수집,
   페이지네이션 **끝까지** 순회(마지막 페이지 감지 조건 명확히).
2. 필터는 step-00 `passes_job_filter` **재사용**(여기서 재구현 금지).
3. `collect_posting_urls(context, config)` → `[{industry, title, url}]`. URL 정규화로 중복 제거.
4. 중량 규모: 페이지 간 딜레이, 결과는 제너레이터로 흘려보낼 수 있게.

## 기술적 제약
- 셀렉터는 `saramin-selectors.md` 경유.
- 필터/정규화는 코어 함수만 사용.
- **수집만** — 상세 파싱/저장 없음.
