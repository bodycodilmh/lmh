"""step-06 순회 로직 통합 테스트 — 중복/재개를 브라우저·시트 없이 자동 검증(I7).

'두 번 실행하면 안 쌓인다'를 실제 실행 대신 이 테스트가 매 커밋마다 검증한다.
"""

from saramin import pipeline
from saramin.model import PostingRecord
from saramin.normalize import dedup_key

TODAY = "2026-07-13"


def _rec(name, addr, url):
    return PostingRecord(
        business_name=name,
        work_address=addr,
        manager="담당",
        contact="010-0000-0000",
        industry="헬스장",
        posting_title="트레이너",
        url=url,
    )


DATA = {
    "u1": _rec("A짐", "대구 달서구 평리로 42", "u1"),
    "u2": _rec("B짐", "서울 강남구 1", "u2"),
    "u3": _rec("A짐", "대구 달서구 새동네로 34", "u3"),  # A짐 다른 지점 → 별개
}


def _run(items, seen, processed):
    """process_items 를 가짜 콜백으로 실행. (stats, 기록된 레코드들) 반환."""
    written = []
    failed: list = []
    stats = pipeline.process_items(
        items,
        parse=lambda it: DATA[it["url"]],
        seen=seen,
        processed=processed,
        failed=failed,
        today=TODAY,
        on_admit=written.append,
        on_checkpoint=lambda p, f: None,
    )
    return stats, written, failed


ITEMS = [{"url": u} for u in ("u1", "u2", "u3")]


def test_first_run_collects_all_distinct():
    stats, written, _ = _run(ITEMS, seen=set(), processed=set())
    assert stats["수집"] == 3
    assert {w.business_name for w in written} == {"A짐", "B짐"}
    # 같은 A짐이라도 지점(주소)이 달라 둘 다 기록
    assert len([w for w in written if w.business_name == "A짐"]) == 2


def test_second_run_dedups_against_sheet_keys():
    """시트에 이미 있는 것으로 seen 채우면(=재수집 상황) 아무것도 안 쌓인다."""
    seen = {dedup_key(r) for r in DATA.values()}
    stats, written, _ = _run(ITEMS, seen=seen, processed=set())
    assert stats == {"수집": 0, "중복스킵": 3, "재개스킵": 0, "실패": 0}
    assert written == []


def test_resume_skips_processed_urls_without_parsing():
    """state.json(처리완료)에 있으면 파싱도 건너뛴다(재개)."""
    processed = {"u1", "u2", "u3"}
    stats, written, _ = _run(ITEMS, seen=set(), processed=processed)
    assert stats["재개스킵"] == 3
    assert stats["수집"] == 0
    assert written == []


def test_within_batch_duplicate_blocked():
    """같은 실행 안에서 같은 사업자명+주소가 또 오면 두 번째는 중복스킵."""
    items = [{"url": "u1"}, {"url": "u1b"}]
    data = {"u1": DATA["u1"], "u1b": _rec("A짐", "대구 달서구 평리로 42", "u1b")}
    written = []
    failed: list = []
    stats = pipeline.process_items(
        items,
        parse=lambda it: data[it["url"]],
        seen=set(),
        processed=set(),
        failed=failed,
        today=TODAY,
        on_admit=written.append,
        on_checkpoint=lambda p, f: None,
    )
    assert stats["수집"] == 1
    assert stats["중복스킵"] == 1


def test_invalid_record_goes_to_failed():
    items = [{"url": "bad"}]
    bad = PostingRecord(
        business_name="", work_address="", industry="요가", url="bad", posting_title="t"
    )
    written = []
    failed: list = []
    stats = pipeline.process_items(
        items,
        parse=lambda it: bad,
        seen=set(),
        processed=set(),
        failed=failed,
        today=TODAY,
        on_admit=written.append,
        on_checkpoint=lambda p, f: None,
    )
    assert stats["실패"] == 1
    assert written == []
    assert failed and failed[0]["url"] == "bad"


def test_parse_exception_isolated_as_failure():
    def boom(_it):
        raise RuntimeError("iframe timeout")

    failed: list = []
    stats = pipeline.process_items(
        [{"url": "x"}],
        parse=boom,
        seen=set(),
        processed=set(),
        failed=failed,
        today=TODAY,
        on_admit=lambda r: None,
        on_checkpoint=lambda p, f: None,
    )
    assert stats["실패"] == 1
    assert failed[0]["reason"] == "RuntimeError"


# ---------- step-07 견고성 ----------
def test_fatal_exception_halts_and_reraises():
    """세션 만료 같은 치명 예외는 per-item 실패로 삼키지 않고 순회를 중단한다."""
    import pytest

    class BoomError(Exception):
        pass

    checkpointed = []
    with pytest.raises(BoomError):
        pipeline.process_items(
            [{"url": "x"}, {"url": "y"}],
            parse=lambda it: (_ for _ in ()).throw(BoomError()),
            seen=set(),
            processed=set(),
            failed=[],
            today=TODAY,
            on_admit=lambda r: None,
            on_checkpoint=lambda p, f: checkpointed.append(1),
            fatal_exceptions=(BoomError,),
        )
    assert checkpointed  # 중단 전에 체크포인트 저장됨


def test_on_failure_receives_consecutive_count():
    counts = []
    pipeline.process_items(
        [{"url": "a"}, {"url": "b"}],
        parse=lambda it: (_ for _ in ()).throw(RuntimeError()),
        seen=set(),
        processed=set(),
        failed=[],
        today=TODAY,
        on_admit=lambda r: None,
        on_checkpoint=lambda p, f: None,
        on_failure=counts.append,
    )
    assert counts == [1, 2]


def test_on_progress_counts_handled_excluding_resume_skips():
    """on_progress 는 재개스킵을 빼고 실제 처리한 누적 건수로만 호출된다(휴식 타이밍용)."""
    calls = []
    items = [{"url": "u1"}, {"url": "dup"}, {"url": "u3"}]
    pipeline.process_items(
        items,
        parse=lambda it: DATA[it["url"]],  # dup은 재개스킵이라 parse 안 됨
        seen=set(),
        processed={"dup"},
        failed=[],
        today=TODAY,
        on_admit=lambda r: None,
        on_checkpoint=lambda p, f: None,
        on_progress=calls.append,
    )
    assert calls == [1, 2]  # u1→1, dup 재개스킵(호출 안 함), u3→2


def test_consecutive_failures_reset_on_success():
    data = {"a": None, "b": _rec("X짐", "서울 강남", "b"), "c": None}

    def parse(it):
        r = data[it["url"]]
        if r is None:
            raise RuntimeError()
        return r

    counts = []
    pipeline.process_items(
        [{"url": "a"}, {"url": "b"}, {"url": "c"}],
        parse=parse,
        seen=set(),
        processed=set(),
        failed=[],
        today=TODAY,
        on_admit=lambda r: None,
        on_checkpoint=lambda p, f: None,
        on_failure=counts.append,
    )
    assert counts == [1, 1]  # a→1, b 성공 리셋, c→1
