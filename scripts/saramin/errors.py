"""크롤 중단 사유 예외(순수)."""

from __future__ import annotations


class SessionExpiredError(Exception):
    """순회 중 사람인 로그인 세션이 만료/차단됨 → 안전 종료 후 재로그인 필요."""


class AbortCrawlError(Exception):
    """연속 실패 임계 초과 등으로 크롤을 중단."""
