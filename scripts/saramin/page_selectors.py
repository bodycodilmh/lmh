"""셀렉터 단일 소스(레지스트리).

harness I2: 모든 CSS/XPath 셀렉터 문자열은 이 파일의 SEL 딕셔너리에만 둔다.
다른 모듈은 SEL["키"]로만 참조(하드코딩 금지). 사이트 개편 시 이 파일만 고친다.

⚠️ 아래 로그인 관련 셀렉터는 오프라인 추정값이다. 최초 실행 시 실물 사람인에서
   반드시 검증하고 필요하면 값만 교체할 것(구조/코드는 그대로).
문서: ../references/saramin-selectors.md
"""

from __future__ import annotations

HOME_URL = "https://www.saramin.co.kr/"

# 검색 결과(채용) URL 템플릿. {kw}=검색어, {page}=페이지번호(1-base).
# ⚠️ 오프라인 추정값 — 최초 실물 검색에서 검증 후 필요시 교체.
SEARCH_URL_TEMPLATE = (
    "https://www.saramin.co.kr/zf_user/search/recruit"
    "?searchType=search&searchword={kw}&recruitPage={page}"
)

SEL: dict[str, str] = {
    # --- 로그인 상태 판정 (step-01) — ✅ 실물 검증됨 ---
    # 로그인 상태에서 존재하는 요소(로그아웃 링크).
    "logged_in_marker": "a[href*='logout']",
    # 비로그인 상태에서 존재하는 요소(로그인 링크).
    "login_marker": "a[href*='/login'], a.login",
    # --- 검색 결과 목록 (step-02) — ✅ 실물 검증됨(40건 매칭) ---
    # 결과 페이지의 각 공고 카드 내 '공고 제목 링크'(제목 텍스트 + href 보유).
    "recruit_title_link": ".item_recruit .area_job .job_tit a",
    # --- 공고 상세 (step-03) — ✅ 실물 검증됨 ---
    # (아래 셀렉터는 '메인 공고 섹션' 내부에서만 사용 — POST_SECTION_* 로 스코프)
    "post_company_name": ".company_name",  # 사업자명
    "post_location": ".jv_location",  # 근무지위치 블록(주소 포함)
    "post_howto": ".jv_howto",  # 접수기간 및 방법(담당자/연락처 포함)
    "post_guide_dl": "dl.guide",  # 지원방법/담당자/연락처 dt·dd 목록
}

# 메인 공고 섹션 스코프. 추천공고(jview-1/2/3-*)를 배제하려면 반드시 이 스코프 사용.
POST_SECTION_TEMPLATE = "section[class*='jview-0-{rec_idx}']"
POST_SECTION_FALLBACK = "section[class*='jview-0-']"
