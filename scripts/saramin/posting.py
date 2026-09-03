"""공고 상세 파싱 — 순수 로직(브라우저 불필요).

harness:
- ★ 파싱 규칙은 parse_html 에만 둔다. step-04 parse_posting 은 page→html 확보 후 위임(I5 예정).
- 셀렉터는 page_selectors 경유.

입력 HTML은 '완전히 로드된' 공고 상세(step-04에서 networkidle+스크롤 후 page.content()).
페이지에는 추천공고가 섞여 있으므로 rec_idx로 메인 섹션에 스코프한 뒤 필드를 뽑는다.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from saramin.model import PostingRecord
from saramin.page_selectors import (
    POST_SECTION_FALLBACK,
    POST_SECTION_TEMPLATE,
    SEL,
)

_POSTAL = re.compile(r"\(\d{5}\)")
# 시/도 축약형이 '공백'을 달고 다시 등장 = 교통설명 시작점(2번째부터 잘라냄).
_SIDO_RE = re.compile(
    r"(?:서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주)\s"
)


def rec_idx_from_url(url: str) -> str:
    """공고 URL에서 rec_idx 추출(없으면 '')."""
    qs = parse_qs(urlparse(url).query)
    return qs.get("rec_idx", [""])[0]


def _clean_address(text: str) -> str:
    """근무지위치 블록 → 순수 주소.

    '근무지위치 (42628) 대구 달서구 평리로 42 지도 보기...' → '대구 달서구 평리로 42'
    '... 침산동 430-1 (2층) 대구 3호선 ...역에서 800m 이내' → '... 침산동 430-1 (2층)'
    """
    t = " ".join(text.split())
    t = t.replace("근무지위치", "", 1)
    t = _POSTAL.sub("", t)
    t = t.strip()
    # 지도/길찾기 잡텍스트 이후 제거
    for marker in ("지도 보기", "지도보기", "지도", "길찾기", "크게보기"):
        idx = t.find(marker)
        if idx != -1:
            t = t[:idx]
            break
    # 시/도명이 두 번째로 등장하면(=교통 설명 시작) 그 앞까지만
    matches = list(_SIDO_RE.finditer(t))
    if len(matches) >= 2:
        t = t[: matches[1].start()]
    return " ".join(t.split()).strip()


def _clean_contact(text: str) -> str:
    """중복 전화번호 제거: '010-1 / 010-1' → '010-1'. 서로 다른 번호는 ' / '로 유지."""
    parts = [p.strip() for p in re.split(r"[/,]", text) if p.strip()]
    uniq: list[str] = []
    for p in parts:
        if p not in uniq:
            uniq.append(p)
    return " / ".join(uniq)


_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# 사람인 자체 도메인 — 담당자 이메일이 아니라 고객센터/시스템 주소다.
_EMAIL_DENY_DOMAINS = ("saramin.co.kr", "saramin.com")


def _norm_label(text: str) -> str:
    """dl.guide 라벨 비교용 정규화(공백·하이픈·점 제거 + 소문자). 'E-mail' → 'email'."""
    return re.sub(r"[\s\-_.]", "", text).lower()


def _first_email(text: str) -> str:
    """문자열에서 담당자 이메일 1개. 사람인 도메인은 건너뛴다. 없으면 ''."""
    for cand in _EMAIL_RE.findall(text or ""):
        if any(cand.lower().endswith(d) for d in _EMAIL_DENY_DOMAINS):
            continue
        return cand
    return ""


def _pick_email(guide: dict) -> str:
    """접수방법 dl.guide 에서 담당자 이메일 추출(없으면 '').

    사람인은 이메일을 표준 필드로 노출하지 않는다. 실측한 라벨은
    지원방법·접수양식·담당자·연락처 4종뿐이고, 이메일은 '이메일 접수' 공고에 한해
    라벨 또는 값으로 나타난다. ① 이메일 계열 라벨의 값 → ② 그 외 라벨 값에 섞인 주소 순.

    ★ 탐색 범위를 dl.guide 로 한정하는 것이 이 함수의 핵심이다. 페이지 전체를 정규식으로
      긁으면 푸터(help@saramin.co.kr)와 광고 스크립트 안의 '타사' 이메일이 리드로
      섞여 들어온다(실물 픽스처에서 확인됨).
    """
    for label, value in guide.items():
        n = _norm_label(label)
        if "이메일" in n or "email" in n or "전자우편" in n:
            found = _first_email(value)
            if found:
                return found
    for value in guide.values():
        found = _first_email(value)
        if found:
            return found
    return ""


def _guide_map(section) -> dict:
    """메인 섹션의 접수방법 dl.guide 를 {라벨: 값} 으로."""
    info: dict[str, str] = {}
    howto = section.select_one(SEL["post_howto"])
    if not howto:
        return info
    for dl in howto.select(SEL["post_guide_dl"]):
        for dt in dl.select("dt"):
            dd = dt.find_next_sibling("dd")
            if dd:
                info[dt.get_text(strip=True)] = dd.get_text(" ", strip=True)
    return info


def _main_section(soup, url: str):
    """rec_idx로 메인 공고 섹션 선택. 실패 시 jview-0-* 폴백."""
    rec = rec_idx_from_url(url)
    if rec:
        sec = soup.select_one(POST_SECTION_TEMPLATE.format(rec_idx=rec))
        if sec:
            return sec
    return soup.select_one(POST_SECTION_FALLBACK)


def parse_html(html: str, item: dict) -> PostingRecord:
    """공고 상세 HTML → PostingRecord. item = {industry, title, url}.

    필드 누락 시 예외 대신 빈 문자열(격리는 step-06). 담당자/연락처는 비공개면 빈칸.
    이메일은 '이메일 접수' 공고에만 있으므로 대부분 빈칸인 것이 정상이다.
    """
    soup = BeautifulSoup(html, "lxml")
    url = item.get("url", "")
    section = _main_section(soup, url)

    business_name = work_address = manager = contact = email = ""
    if section is not None:
        cn = section.select_one(SEL["post_company_name"])
        if cn:
            business_name = cn.get_text(" ", strip=True)
        loc = section.select_one(SEL["post_location"])
        if loc:
            work_address = _clean_address(loc.get_text(" ", strip=True))
        guide = _guide_map(section)
        manager = guide.get("담당자", "")
        contact = _clean_contact(guide.get("연락처", ""))
        email = _pick_email(guide)

    return PostingRecord(
        business_name=business_name,
        work_address=work_address,
        manager=manager,
        contact=contact,
        email=email,
        industry=item.get("industry", ""),
        posting_title=item.get("title", ""),
        url=url,
    )


def parse_posting(page, item: dict, *, scroll_steps: int = 10, settle_ms: int = 1500):
    """실물 Playwright page → 공고 상세를 완전 로드 후 parse_html 에 위임(I5).

    상세 요약/담당자 영역은 JS로 늦게 렌더링되므로 networkidle + 스크롤 후 캡처한다.
    파싱 규칙은 여기 두지 않는다(전부 parse_html).
    """
    url = item.get("url", "")
    page.goto(url, wait_until="networkidle", timeout=60000)
    for _ in range(scroll_steps):
        page.mouse.wheel(0, 1500)
        page.wait_for_timeout(400)
    page.wait_for_timeout(settle_ms)
    return parse_html(page.content(), item)
