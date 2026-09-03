"""PostingRecord 데이터 계약(스크랩 데이터).

시트 컬럼 레이아웃은 사용자 시트가 정한다 → 매핑은 sheets.py(SHEET_HEADER, record_to_sheet_row).
여기서는 '수집하는 데이터' 자체만 정의한다. harness I3는 sheets 매핑↔헤더 정합을 강제한다.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

# 스크랩 데이터 필드(코드) 순서 — 계약 고정용.
FIELD_ORDER = (
    "business_name",
    "work_address",
    "manager",
    "contact",
    "email",
    "industry",
    "posting_title",
    "url",
    "collected_at",
)

# 반드시 값이 있어야 하는 필드(빈칸 불가). 담당자/연락처/이메일/수집일은 빈칸 허용.
REQUIRED_FIELDS = ("business_name", "work_address", "industry", "url", "posting_title")


@dataclass
class PostingRecord:
    business_name: str = ""  # 사업자명
    work_address: str = ""  # 근무지 주소
    manager: str = ""  # 담당자 (없으면 "")
    contact: str = ""  # 연락처 (없으면 "")
    email: str = ""  # 담당자 이메일 (이메일 접수 공고에만 노출 — 없으면 "")
    industry: str = ""  # 업종 = 검색 카테고리
    posting_title: str = ""  # 공고명
    url: str = ""  # 공고 URL
    collected_at: str = ""  # 수집일 (기록 시점에 채움)

    def errors(self) -> list[str]:
        """유효성 위반 목록. 빈 리스트면 유효."""
        msgs: list[str] = []
        for name in REQUIRED_FIELDS:
            value = getattr(self, name)
            if not isinstance(value, str):
                msgs.append(f"{name}: 문자열이어야 함 (got {type(value).__name__})")
            elif not value.strip():
                msgs.append(f"{name}: 필수값이 비어 있음")
        return msgs

    def is_valid(self) -> bool:
        return not self.errors()


def _assert_contract() -> None:
    """dataclass 필드 순서가 FIELD_ORDER와 어긋나면 import 시점에 즉시 실패."""
    dc_fields = tuple(f.name for f in fields(PostingRecord))
    assert dc_fields == FIELD_ORDER, (
        f"dataclass 필드 순서({dc_fields})가 FIELD_ORDER({FIELD_ORDER})와 다릅니다."
    )


_assert_contract()
