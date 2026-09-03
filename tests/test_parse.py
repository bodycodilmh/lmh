"""step-03 파싱 회귀테스트 — 살균 픽스처 기반(브라우저 불필요).

harness I8: pre-commit 게이트로 강제. 사람인 상세 구조가 바뀌면 여기서 즉시 실패한다.
살균 픽스처는 tests/fixtures/sanitized/ (PII 없음, 커밋됨).
"""

from pathlib import Path

from saramin.posting import (
    _clean_address,
    _clean_contact,
    _pick_email,
    parse_html,
    rec_idx_from_url,
)

FIX = Path(__file__).parent / "fixtures" / "sanitized"


def _load(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def test_rec_idx_from_url():
    url = "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=99999999&x=1"
    assert rec_idx_from_url(url) == "99999999"
    assert rec_idx_from_url("https://x/view?foo=1") == ""


def test_clean_address_strips_label_postal_map():
    raw = "근무지위치 (06000) 서울 강남구 테헤란로 123 지도 보기 크게보기"
    assert _clean_address(raw) == "서울 강남구 테헤란로 123"


def test_clean_address_cuts_transit_description():
    # 실물 관찰값: 주소 뒤에 교통 설명이 붙는 경우(시/도명 재등장)
    raw = "근무지위치 대구 북구 침산동 430-1 (2층) 대구 3호선 북구청역에서 800m 이내"
    assert _clean_address(raw) == "대구 북구 침산동 430-1 (2층)"


def test_clean_address_keeps_single_sido():
    assert (
        _clean_address("근무지위치 (42628) 대구 달서구 평리로 42 지도 보기")
        == "대구 달서구 평리로 42"
    )


def test_clean_contact_dedupes_repeated_number():
    assert _clean_contact("010-3159-8288 / 010-3159-8288") == "010-3159-8288"


def test_clean_contact_keeps_distinct_numbers():
    assert _clean_contact("010-1111-2222 / 02-333-4444") == "010-1111-2222 / 02-333-4444"


def test_parse_min_fixture_extracts_all_fields():
    item = {
        "industry": "헬스장",
        "title": "테스트짐 트레이너 모집",
        "url": "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=99999999",
    }
    r = parse_html(_load("posting_min.html"), item)
    assert r.business_name == "테스트짐 강남점"
    assert r.work_address == "서울 강남구 테헤란로 123"
    assert r.manager == "홍길동"
    assert r.contact == "010-0000-0000"
    assert r.industry == "헬스장"
    assert r.is_valid()


def test_parse_min_fixture_has_no_email():
    """'사람인 입사지원' 공고엔 이메일이 없다 — 빈칸이 정상(실측)."""
    item = {"industry": "헬스장", "title": "t", "url": "https://x/view?rec_idx=99999999"}
    r = parse_html(_load("posting_min.html"), item)
    assert r.email == ""
    assert r.is_valid()  # 이메일은 필수필드가 아니다


def test_parse_email_fixture_extracts_email():
    """'이메일 접수' 공고는 dl.guide 라벨(E-mail)에서 담당자 이메일을 뽑는다."""
    item = {
        "industry": "필라테스",
        "title": "테스트필라테스 강사 모집",
        "url": "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=99999999",
    }
    r = parse_html(_load("posting_email_min.html"), item)
    assert r.email == "hr@testpilates.co.kr"
    assert r.business_name == "테스트필라테스 서초점"
    assert r.contact == "010-2222-3333"


def test_parse_email_never_takes_footer_or_recommendation_address():
    """푸터(사람인)·추천공고(타사) 이메일이 리드로 새어 들어오면 안 된다."""
    item = {"industry": "필라테스", "title": "t", "url": "https://x/view?rec_idx=99999999"}
    r = parse_html(_load("posting_email_min.html"), item)
    assert "saramin" not in r.email
    assert "other-company" not in r.email


def test_pick_email_label_variants_and_denylist():
    assert _pick_email({"이메일": "a@b.co.kr"}) == "a@b.co.kr"
    assert _pick_email({"E-mail": "a@b.co.kr"}) == "a@b.co.kr"
    assert _pick_email({"이메일 주소": "a@b.co.kr"}) == "a@b.co.kr"
    # 라벨이 없어도 dl.guide 값 안에 섞여 있으면 줍는다(범위는 여전히 메인 섹션).
    assert _pick_email({"지원방법": "이메일 접수 (hr@c.kr 로 보내주세요)"}) == "hr@c.kr"
    # 사람인 도메인은 담당자 이메일이 아니다.
    assert _pick_email({"이메일": "help@saramin.co.kr"}) == ""
    # 없으면 빈칸(대부분의 공고)
    assert _pick_email({"지원방법": "사람인 입사지원", "담당자": "홍길동"}) == ""


def test_parse_scopes_to_main_section_not_recommendations():
    """추천공고(jview-1-*)의 값이 새어 들어오면 안 된다."""
    item = {"industry": "헬스장", "title": "t", "url": "https://x/view?rec_idx=99999999"}
    r = parse_html(_load("posting_min.html"), item)
    assert "추천회사" not in r.business_name
    assert "부산" not in r.work_address


def test_parse_missing_section_returns_blank_but_no_crash():
    item = {"industry": "요가", "title": "t", "url": "https://x/view?rec_idx=00000000"}
    r = parse_html("<html><body>no posting</body></html>", item)
    assert r.business_name == ""
    assert not r.is_valid()  # 필수필드 비어 실패로 격리됨
