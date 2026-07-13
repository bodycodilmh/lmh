"""macOS 알림(osascript) — 세션 만료 등 사람 개입이 필요할 때 알린다.

외부 서비스 의존 없음. build_command 는 테스트 가능하도록 분리.
"""

from __future__ import annotations

import subprocess


def build_command(title: str, message: str) -> list[str]:
    # 따옴표 깨짐 방지로 큰따옴표 이스케이프
    t = title.replace('"', "'")
    m = message.replace('"', "'")
    return ["osascript", "-e", f'display notification "{m}" with title "{t}"']


def notify(title: str, message: str) -> None:
    """알림 표시. 실패해도 크롤을 막지 않는다(best-effort)."""
    try:
        subprocess.run(build_command(title, message), check=False, capture_output=True)
    except Exception:  # noqa: BLE001
        pass
