"""공고명 직무 필터 — 순수 로직.

harness I1/단일소스: 이 필터를 다른 곳에서 재구현하지 말고 import해서 쓸 것(step-02).
"""

from __future__ import annotations

from collections.abc import Iterable

from .normalize import norm


def passes_job_filter(title: str, job_keywords: Iterable[str]) -> bool:
    """공고명(title)에 직무 키워드 중 하나라도 포함되면 True.

    norm 기반 부분일치라 '센터 장' 같은 공백 변형도 '센터장'과 매칭된다.
    """
    if not title:
        return False
    ntitle = norm(title)
    if not ntitle:
        return False
    for kw in job_keywords:
        nkw = norm(kw)
        if nkw and nkw in ntitle:
            return True
    return False
