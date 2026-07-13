"""체크포인트/실패 기록 — 중단·재실행 대비(원자적 쓰기).

state.json : 이미 처리한 공고 URL 집합(재개 시 스킵)
failed.json: 파싱/처리 실패 URL + 사유(다음 실행에서 재시도 대상)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile


def _atomic_write(path: str, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=0)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def load_processed(path: str) -> set:
    """처리 완료 URL 집합 로드(없으면 빈 집합)."""
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return set(json.load(f).get("processed", []))


def save_processed(path: str, processed: set) -> None:
    _atomic_write(path, {"processed": sorted(processed)})


def load_failed(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_failed(path: str, failed: list) -> None:
    _atomic_write(path, failed)
