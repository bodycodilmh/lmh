"""브라우저 세션 + 로그인 판정 — ★ 세션 로직 단일 소스.

harness I6: is_logged_in / wait_for_login 은 이 파일에만 정의한다.
step-07(세션 만료 감지)도 여기서 import해 재사용한다(복붙 금지).

headless=False 고정(수동 로그인·안티봇 회피). 자격증명은 저장하지 않고
persistent context(user_data_dir)에 남는 세션 쿠키만 재사용한다.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from saramin.page_selectors import HOME_URL, SEL

if TYPE_CHECKING:
    from saramin.config import Config


def launch(config: Config):
    """persistent context로 headed 크롬 기동. (playwright, context) 반환."""
    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()
    context = pw.chromium.launch_persistent_context(
        user_data_dir=config.user_data_dir,
        headless=False,  # I: 수동 로그인/안티봇 회피 — 절대 True로 바꾸지 말 것
    )
    return pw, context


def is_logged_in(page) -> bool:
    """현재 사람인 로그인 상태 여부.

    홈으로 이동해 '로그아웃' 마커 존재로 판정. step-07이 순회 중 재호출한다.
    """
    page.goto(HOME_URL, wait_until="domcontentloaded")
    try:
        return page.locator(SEL["logged_in_marker"]).count() > 0
    except Exception:
        return False


def looks_logged_out(page) -> bool:
    """현재 페이지 기준으로 세션이 풀렸는지 추정(네비게이션 없이).

    로그인 페이지로 리다이렉트됐거나, 로그아웃 마커가 사라졌으면 True.
    step-07 세션 만료 감지에서 사용.
    """
    try:
        url = page.url or ""
    except Exception:
        return False
    if "/login" in url or "/auth/" in url:
        return True
    try:
        return page.locator(SEL["logged_in_marker"]).count() == 0
    except Exception:
        return False


def wait_for_login(page, poll_sec: float = 5.0, timeout_sec: float | None = None) -> None:
    """로그인될 때까지 폴링 대기. 미로그인 시 안내 출력.

    timeout_sec=None 이면 무한 대기(최초 수동 로그인). 무인 실행(step-07)에서는
    짧은 timeout을 줘서 세션 만료를 감지하는 용도로 재사용한다.
    """
    waited = 0.0
    while not is_logged_in(page):
        if timeout_sec is not None and waited >= timeout_sec:
            raise TimeoutError("로그인 세션이 없습니다(만료 또는 미로그인).")
        print("⏳ 브라우저에서 사람인에 직접 로그인하세요. 로그인되면 자동으로 진행됩니다...")
        time.sleep(poll_sec)
        waited += poll_sec
    print("✅ 로그인 확인됨.")


def close(pw, context) -> None:
    """컨텍스트/플레이라이트 정리."""
    try:
        context.close()
    finally:
        pw.stop()
