"""업종 키워드 검색 + 직무 필터 → 공고 URL 목록.

harness:
- 직무 필터는 jobfilter.passes_job_filter 재사용(재구현 금지).
- 셀렉터는 page_selectors.SEL 경유(리터럴 금지, I2).

순수 헬퍼(build_search_url / clean_posting_url / filter_items)는 브라우저 없이 테스트된다.
브라우저 구동부(collect_from_page / search_industry / collect_posting_urls)는 실물 검증 대상.
"""

from __future__ import annotations

import random
import time
from urllib.parse import parse_qs, urlparse

from saramin.jobfilter import passes_job_filter
from saramin.page_selectors import SEARCH_URL_TEMPLATE, SEL

# ---------------- 순수 헬퍼 (오프라인 테스트 대상) ----------------


def build_search_url(keyword: str, page: int) -> str:
    """업종 키워드 + 페이지번호로 검색 URL 생성."""
    from urllib.parse import quote

    return SEARCH_URL_TEMPLATE.format(kw=quote(keyword), page=page)


def clean_posting_url(url: str) -> str:
    """공고 URL 정규화: rec_idx만 남긴 표준형. rec_idx 없으면 원본 반환.

    검색 결과의 추적 파라미터 차이로 같은 공고가 다르게 보이는 것을 막는다.
    """
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    rec = qs.get("rec_idx", [None])[0]
    if not rec:
        return url
    base = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    return f"{base}?rec_idx={rec}"


def filter_items(items: list[dict], job_keywords: list[str]) -> list[dict]:
    """공고명 직무 필터 통과 + URL 기준 중복 제거."""
    seen: set[str] = set()
    out: list[dict] = []
    for it in items:
        title = it.get("title", "")
        url = clean_posting_url(it.get("url", ""))
        if not url or url in seen:
            continue
        if not passes_job_filter(title, job_keywords):
            continue
        seen.add(url)
        out.append({"title": title, "url": url})
    return out


# ---------------- 브라우저 구동부 (실물 검증 대상) ----------------


def collect_from_page(page, keyword: str, page_no: int) -> list[dict]:
    """검색 결과 한 페이지에서 (title, url) 카드 목록 수집."""
    page.goto(build_search_url(keyword, page_no), wait_until="domcontentloaded")
    items: list[dict] = []
    links = page.locator(SEL["recruit_title_link"])
    for i in range(links.count()):
        el = links.nth(i)
        title = (el.get_attribute("title") or el.inner_text() or "").strip()
        href = el.get_attribute("href") or ""
        if href and not href.startswith("http"):
            href = "https://www.saramin.co.kr" + href
        if href:
            items.append({"title": title, "url": href})
    return items


def _sleep(config) -> None:
    time.sleep(random.uniform(config.delay_min_sec, config.delay_max_sec))


def search_combo(page, industry: str, keyword: str, config, known_urls: set) -> list[dict]:
    """(업종 × 직무키워드) 조합 하나를 검색해 신규 공고 최대 max_items_per_keyword건 수집.

    검색어 = '업종 키워드'(예: '헬스장 트레이너'). 공고명에 keyword 포함만 채택.
    이미 수집된(known_urls) 공고를 만나면 = 예전 것으로 넘어간 것 → 이 키워드 종료(다음 키워드로).
    """
    cap = config.max_items_per_keyword
    query = f"{industry} {keyword}"
    collected: list[dict] = []
    local: set[str] = set()
    for page_no in range(1, config.max_pages_per_industry + 1):
        raw = collect_from_page(page, query, page_no)
        if not raw:  # 검색 결과 없음(빈 페이지) → 다음 키워드로
            break
        added = 0
        for it in raw:
            url = clean_posting_url(it.get("url", ""))
            if url and url in known_urls:
                return collected  # 이전 수집분 도달 → 다음 키워드로
            if not url or url in local:
                continue
            if not passes_job_filter(it.get("title", ""), [keyword]):
                continue
            local.add(url)
            collected.append({"title": it.get("title", ""), "url": url, "industry": industry})
            added += 1
            if len(collected) >= cap:
                return collected
        if added == 0:  # 이 페이지에 새 매칭 없음 → 다음 키워드로(깊은 페이지 낭비 방지)
            break
        _sleep(config)
    return collected


def collect_posting_urls(
    context, config, known_urls: set | None = None, max_items: int | None = None
) -> list[dict]:
    """모든 (업종 × 직무키워드) 조합을 순회 → [{industry, title, url}] 반환.

    known_urls: 이전에 수집한 공고 URL(만나면 해당 키워드 조기 종료).
    max_items: 전역 상한(시범/테스트용).
    """
    known = known_urls or set()
    page = context.pages[0] if context.pages else context.new_page()
    results: list[dict] = []
    for industry in config.industries:
        for keyword in config.job_keywords:
            found = search_combo(page, industry, keyword, config, known)
            print(f"  · {industry} × {keyword}: {len(found)}건")
            results.extend(found)
            if max_items is not None and len(results) >= max_items:
                return results[:max_items]
            _sleep(config)
    return results
