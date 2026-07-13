"""step-02 검색 순수 헬퍼 유닛테스트 (브라우저 불필요)."""

from saramin import search
from saramin.config import Config
from saramin.search import build_search_url, clean_posting_url, filter_items


def _cfg(**kw):
    base = dict(
        industries=["헬스장"],
        job_keywords=["트레이너"],
        sheet_id="x",
        service_account_path="x",
        delay_min_sec=0.0,
        delay_max_sec=0.0,
        max_pages_per_industry=50,
        max_items_per_keyword=20,
    )
    base.update(kw)
    return Config(**base)


JOB_KEYWORDS = ["트레이너", "강사", "센터장", "매니저"]


def test_build_search_url_has_keyword_and_page():
    url = build_search_url("필라테스", 3)
    assert "recruitPage=3" in url
    # 한글은 URL 인코딩됨
    assert "searchword=" in url
    assert "필라테스" not in url  # 인코딩되어 원문 그대로는 없음


def test_clean_posting_url_keeps_rec_idx():
    dirty = "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=123&view_type=list&t=abc"
    assert clean_posting_url(dirty) == (
        "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=123"
    )


def test_clean_posting_url_without_rec_idx_returns_original():
    url = "https://www.saramin.co.kr/zf_user/jobs/view?foo=1"
    assert clean_posting_url(url) == url


def test_filter_items_applies_jobfilter_and_dedup():
    items = [
        {"title": "헬스 트레이너 모집", "url": "https://x/view?rec_idx=1&a=1"},
        {
            "title": "헬스 트레이너 모집",
            "url": "https://x/view?rec_idx=1&a=2",
        },  # 같은 공고(추적만 다름)
        {"title": "회계 사원 모집", "url": "https://x/view?rec_idx=2"},  # 직무 불일치
        {"title": "센터장 급구", "url": "https://x/view?rec_idx=3"},
    ]
    out = filter_items(items, JOB_KEYWORDS)
    urls = {it["url"] for it in out}
    assert urls == {"https://x/view?rec_idx=1", "https://x/view?rec_idx=3"}


def _fake_pages(monkeypatch, per_page=40):
    monkeypatch.setattr(
        search,
        "collect_from_page",
        lambda page, kw, n: [
            {"title": f"트레이너 {n}-{i}", "url": f"u{n}-{i}"} for i in range(per_page)
        ],
    )


def test_search_combo_caps_at_keyword_limit(monkeypatch):
    _fake_pages(monkeypatch)
    found = search.search_combo(None, "헬스장", "트레이너", _cfg(max_items_per_keyword=20), set())
    assert len(found) == 20
    assert all(it["industry"] == "헬스장" for it in found)


def test_search_combo_skips_known_and_keeps_collecting_new(monkeypatch):
    # 최상단에 이미 수집분(u2)이 섞여 있어도 스킵하고 나머지 신규를 계속 수집
    monkeypatch.setattr(
        search,
        "collect_from_page",
        lambda page, kw, n: [{"title": f"트레이너 {i}", "url": f"u{i}"} for i in range(5)],
    )
    found = search.search_combo(None, "헬스장", "트레이너", _cfg(), known_urls={"u2"})
    assert [it["url"] for it in found] == ["u0", "u1", "u3", "u4"]


def test_search_combo_skips_keyword_when_all_known(monkeypatch):
    # 페이지가 전부 이전 수집분이면(새 매칭 0) 다음 키워드로
    monkeypatch.setattr(
        search,
        "collect_from_page",
        lambda page, kw, n: [{"title": f"트레이너 {i}", "url": f"u{i}"} for i in range(5)],
    )
    found = search.search_combo(
        None, "헬스장", "트레이너", _cfg(), known_urls={f"u{i}" for i in range(5)}
    )
    assert found == []


def test_search_combo_filters_non_matching_titles(monkeypatch):
    monkeypatch.setattr(
        search,
        "collect_from_page",
        lambda page, kw, n: [{"title": "회계 사원", "url": "x1"}] if n == 1 else [],
    )
    found = search.search_combo(None, "헬스장", "트레이너", _cfg(), set())
    assert found == []


def test_search_combo_skips_keyword_when_page_has_no_new_match(monkeypatch):
    # 1페이지 무매칭 → 2페이지에 매칭이 있어도 도달하지 않고 다음 키워드로
    pages = {1: [{"title": "회계 사원", "url": "x1"}], 2: [{"title": "트레이너 모집", "url": "x2"}]}
    monkeypatch.setattr(search, "collect_from_page", lambda page, kw, n: pages.get(n, []))
    found = search.search_combo(None, "헬스장", "트레이너", _cfg(), set())
    assert found == []  # page2 미도달
