"""중복 게이트 — append 직전 통과 판정(순수 로직).

harness I7: 시트에 쓰기 전 반드시 이 게이트를 통과해야 한다(전체 DB 대비 중복 차단).
crawl.py 는 append 전에 admit()을 호출한다. dedup_key 는 코어 단일 소스 재사용.
"""

from __future__ import annotations

from saramin.normalize import dedup_key


def admit(record, seen: set) -> bool:
    """새 레코드면 seen 에 키를 추가하고 True. 이미 있으면 False(=append 금지).

    seen 은 '전체 DB 중복키 + 이번 실행에서 이미 통과한 키'의 합집합으로 유지된다.
    """
    key = dedup_key(record)
    if key in seen:
        return False
    seen.add(key)
    return True
