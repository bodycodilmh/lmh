"""정규화 및 중복 판정 — ★ 중복 로직의 유일 정의처.

harness I1: norm / dedup_key 는 이 파일에만 정의한다. 다른 모듈은 import만 할 것.
sheets.py(step-05), crawl.py(step-06)는 반드시 여기서 가져다 쓴다.
"""

from __future__ import annotations

import re

# 시/도 표기 표준화(정식 명칭 → 축약). 긴 문자열부터 치환되도록 정렬해서 사용.
_SIDO = {
    "서울특별시": "서울",
    "서울시": "서울",
    "부산광역시": "부산",
    "대구광역시": "대구",
    "인천광역시": "인천",
    "광주광역시": "광주",
    "대전광역시": "대전",
    "울산광역시": "울산",
    "세종특별자치시": "세종",
    "경기도": "경기",
    "강원특별자치도": "강원",
    "강원도": "강원",
    "충청북도": "충북",
    "충청남도": "충남",
    "전북특별자치도": "전북",
    "전라북도": "전북",
    "전라남도": "전남",
    "경상북도": "경북",
    "경상남도": "경남",
    "제주특별자치도": "제주",
    "제주도": "제주",
}
_SIDO_ITEMS = sorted(_SIDO.items(), key=lambda kv: len(kv[0]), reverse=True)

# 영숫자/한글 이외 문자 제거용.
_KEEP = re.compile(r"[^0-9A-Za-z가-힣]")


def norm(s: object) -> str:
    """정규화: None안전 → strip → 시도표준화 → 영숫자/한글만 → 소문자."""
    if s is None:
        return ""
    text = str(s).strip()
    for full, short in _SIDO_ITEMS:
        if full in text:
            text = text.replace(full, short)
    text = _KEEP.sub("", text)
    return text.lower()


def dedup_key(record: object) -> str:
    """중복 판정 키: norm(사업자명)|norm(주소).

    record 는 PostingRecord(또는 business_name/work_address 속성을 가진 객체).
    """
    return (
        norm(getattr(record, "business_name", "")) + "|" + norm(getattr(record, "work_address", ""))
    )
