"""실물 로그인/검색으로 셀렉터를 확정하는 진단 스크립트.

셀렉터 정확도에 의존하지 않고 동작한다:
  1) 브라우저를 띄운다
  2) 당신이 직접 로그인 → 터미널에서 Enter
  3) 로그인/검색 후보 셀렉터의 매칭 수를 출력
  4) 검색결과·첫 공고 HTML을 tests/fixtures/ 에 저장(step-03 픽스처 씨앗)

실행: ./.venv/bin/python scripts/verify_selectors.py
출력 전체를 복사해 주면 page_selectors.py 값을 확정한다.
"""

from __future__ import annotations

from pathlib import Path
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from saramin import legal, session  # noqa: E402
from saramin.config import load_config  # noqa: E402
from saramin.page_selectors import HOME_URL  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"

# 진단용 후보 셀렉터(여기서만 리터럴 허용 — scripts/ 하위라 I2 검사 대상 아님).
LOGIN_CANDIDATES = [
    "a[href*='logout']",
    "a[href*='m/logout']",
    ".btn_logout",
    ".area_user .name",
    ".menu_my",
]
TITLE_CANDIDATES = [
    ".item_recruit .area_job .job_tit a",
    ".item_recruit .job_tit a",
    ".item_recruit h2.job_tit a",
    "#recruit_info_list .item_recruit .job_tit a",
    ".list_recruiting .item_recruit .job_tit a",
    "a.data_layer",
]


def _probe(page, label: str, candidates: list[str]) -> str | None:
    print(f"\n=== {label} 후보별 매칭 수 ===")
    best = None
    for css in candidates:
        try:
            n = page.locator(css).count()
        except Exception as e:  # noqa: BLE001
            print(f"  [에러] {css} → {type(e).__name__}")
            continue
        mark = "  <-- 후보" if n > 0 else ""
        print(f"  {n:>4}  {css}{mark}")
        if n > 0 and best is None:
            best = css
    return best


def main() -> int:
    config = load_config("config.json")
    # ★ 법적 승인 관문 — 브라우저 기동 전 통과 필수(saramin/legal.py 단일 소스).
    try:
        legal.require_acknowledgement(config.legal_ack, ROOT)
    except (legal.SkillSuspendedError, legal.AcknowledgementDeclinedError) as e:
        print(f"\n중단: {e}", file=sys.stderr)
        return 6

    pw, context = session.launch(config)
    try:
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(HOME_URL, wait_until="domcontentloaded")

        print("\n👉 브라우저에서 사람인에 로그인한 뒤, 이 터미널에서 Enter 를 누르세요.")
        input()

        page.goto(HOME_URL, wait_until="domcontentloaded")
        login_sel = _probe(page, "로그인 마커(logged_in_marker)", LOGIN_CANDIDATES)

        industry = config.industries[0]
        search_url = (
            "https://www.saramin.co.kr/zf_user/search/recruit"
            f"?searchType=search&searchword={quote(industry)}&recruitPage=1"
        )
        print(f"\n=== 검색 이동: {industry} ===\n  {search_url}")
        page.goto(search_url, wait_until="domcontentloaded")
        print(f"  실제 도착 URL: {page.url}")
        title_sel = _probe(page, "공고 제목 링크(recruit_title_link)", TITLE_CANDIDATES)

        FIXTURES.mkdir(parents=True, exist_ok=True)
        search_html = FIXTURES / f"search_{industry}.html"
        search_html.write_text(page.content(), encoding="utf-8")
        print(f"\n💾 검색결과 HTML 저장: {search_html}")

        if title_sel:
            first = page.locator(title_sel).first
            title = (first.get_attribute("title") or first.inner_text() or "").strip()
            href = first.get_attribute("href") or ""
            if href and not href.startswith("http"):
                href = "https://www.saramin.co.kr" + href
            print(f"\n첫 공고 예시: '{title}'\n  {href}")
            if href:
                page.goto(href, wait_until="domcontentloaded")
                post_html = FIXTURES / "posting_sample_1.html"
                post_html.write_text(page.content(), encoding="utf-8")
                print(f"💾 공고 상세 HTML 저장: {post_html}")

        print("\n===== 요약(이 부분을 복사해 주세요) =====")
        print(f"logged_in_marker 추천: {login_sel}")
        print(f"recruit_title_link 추천: {title_sel}")
        print("검색 도착 URL:", page.url)
    finally:
        session.close(pw, context)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
