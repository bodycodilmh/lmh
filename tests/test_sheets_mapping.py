"""step-05 시트 매핑 순수 테스트 (네트워크 불필요)."""

from saramin.model import PostingRecord
from saramin.sheets import SHEET_HEADER, record_to_sheet_row, row_dedup_key


def _rec():
    return PostingRecord(
        business_name="옐로우짐 용산육교점",
        work_address="대구 달서구 평리로 42",
        manager="박담당",
        contact="010-1111-2222",
        email="hr@yellowgym.co.kr",
        industry="헬스장",
        posting_title="헬스 트레이너 모집",
        url="https://x/view?rec_idx=1",
        collected_at="2026-07-13",
    )


def test_row_follows_sheet_header_order():
    row = record_to_sheet_row(_rec(), 7)
    assert row == [
        "7",  # No
        "2026-07-13",  # 수집일자
        "헬스장",  # 업종
        "옐로우짐 용산육교점",  # 사업자명
        "박담당",  # 담당자
        "010-1111-2222",  # 연락처
        "hr@yellowgym.co.kr",  # 이메일
        "https://x/view?rec_idx=1",  # 공고 URL
        "헬스 트레이너 모집",  # 비고(공고명)
        "대구 달서구 평리로 42",  # 근무지주소
    ]
    assert len(row) == len(SHEET_HEADER)
    assert "진행상태" not in SHEET_HEADER
    # 이메일 열 위치 계약: 연락처와 공고 URL 사이(대표 지시 2026-09-03).
    assert SHEET_HEADER.index("이메일") == SHEET_HEADER.index("연락처") + 1
    assert SHEET_HEADER.index("공고 URL") == SHEET_HEADER.index("이메일") + 1


def test_row_dedup_key_uses_business_and_address_columns():
    row = record_to_sheet_row(_rec(), 1)
    # 시트 행에서 뽑은 키 == 레코드에서 뽑은 키
    from saramin.normalize import dedup_key

    assert row_dedup_key(row) == dedup_key(_rec())


def test_row_dedup_key_handles_short_legacy_row():
    """근무지주소가 없던 기존 행(9열)도 크래시 없이 처리(주소는 빈값)."""
    legacy = ["1", "2026-01-01", "요가", "레거시짐", "", "", "", "https://x", ""]
    assert row_dedup_key(legacy) == "레거시짐|"
