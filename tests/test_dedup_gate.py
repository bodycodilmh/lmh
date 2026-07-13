"""step-06 중복 게이트 테스트 (I7, 네트워크 불필요)."""

from saramin.dedup_gate import admit
from saramin.model import PostingRecord
from saramin.normalize import dedup_key


def test_admit_new_then_normalized_duplicate():
    seen: set = set()
    assert (
        admit(PostingRecord(business_name="A짐", work_address="서울특별시 강남구 1"), seen) is True
    )
    # 표기만 다른 같은 곳 → 중복으로 차단
    assert admit(PostingRecord(business_name="A짐", work_address="서울 강남구 1"), seen) is False


def test_admit_distinguishes_different_address():
    seen: set = set()
    assert admit(PostingRecord(business_name="A", work_address="서울 강남"), seen) is True
    assert admit(PostingRecord(business_name="A", work_address="서울 서초"), seen) is True


def test_admit_respects_prefilled_seen():
    r = PostingRecord(business_name="B짐", work_address="부산 해운대")
    seen = {dedup_key(r)}
    assert admit(r, seen) is False  # 이미 DB에 있는 것으로 간주


def test_admit_adds_key_to_seen():
    seen: set = set()
    r = PostingRecord(business_name="C짐", work_address="대구 중구")
    admit(r, seen)
    assert dedup_key(r) in seen
