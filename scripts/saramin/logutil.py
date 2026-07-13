"""로깅 설정 — logs/YYYY-MM-DD.log 파일 + 콘솔.

실행별 수집/스킵/실패 카운트와 주요 이벤트(세션 만료, 백오프)를 남긴다.
"""

from __future__ import annotations

import datetime
import logging
import os


def get_logger(log_dir: str = "logs") -> logging.Logger:
    os.makedirs(log_dir, exist_ok=True)
    day = datetime.date.today().isoformat()
    logger = logging.getLogger("saramin")
    if not logger.handlers:
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        fh = logging.FileHandler(os.path.join(log_dir, f"{day}.log"), encoding="utf-8")
        fh.setFormatter(fmt)
        ch = logging.StreamHandler()
        ch.setFormatter(fmt)
        logger.addHandler(fh)
        logger.addHandler(ch)
        logger.setLevel(logging.INFO)
    return logger
