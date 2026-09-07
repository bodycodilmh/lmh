"""설정 로드 + 스키마 검증.

harness I9: 잘못된 config는 크롤 시작 전에 명확한 메시지로 즉시 실패해야 한다.
(수백 건 돌린 뒤 sheet_id 오류로 죽는 상황 방지)
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any


class ConfigError(Exception):
    """설정 파일이 스키마를 만족하지 않을 때."""


@dataclass
class Config:
    industries: list[str]
    job_keywords: list[str]
    sheet_id: str
    service_account_path: str
    user_data_dir: str = "./.pw-profile"
    sheet_gid: int = 0
    delay_min_sec: float = 2.0
    delay_max_sec: float = 5.0
    save_screenshots: bool = False
    max_pages_per_industry: int = 50  # 업종별 검색 페이지 상한(무한루프 방지)
    max_items_per_keyword: int = 20  # (업종×직무키워드) 조합당 수집 건수 상한
    pause_every: int = 10  # 이 건수마다 긴 휴식(차단 예방)
    pause_min_sec: float = 60.0  # 휴식 최소(초)
    pause_max_sec: float = 180.0  # 휴식 최대(초)
    # 법적 승인 블록. 없으면 빈 dict → legal.is_approved() 가 False(차단)로 본다.
    legal_ack: dict = field(default_factory=dict)


# (키, 타입, 비어있으면 안 되는가)
_REQUIRED = [
    ("industries", list, True),
    ("job_keywords", list, True),
    ("sheet_id", str, True),
    ("service_account_path", str, True),
]

_OPTIONAL_DEFAULTS: dict[str, Any] = {
    "user_data_dir": "./.pw-profile",
    "sheet_gid": 0,
    "delay_min_sec": 2.0,
    "delay_max_sec": 5.0,
    "save_screenshots": False,
    "max_pages_per_industry": 50,
    "max_items_per_keyword": 20,
    "pause_every": 10,
    "pause_min_sec": 60.0,
    "pause_max_sec": 180.0,
    "legal_ack": {},
}


def validate_config_dict(data: dict) -> list[str]:
    """검증 오류 목록 반환(빈 리스트면 유효)."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["최상위가 JSON 객체가 아닙니다."]

    for key, typ, nonempty in _REQUIRED:
        if key not in data:
            errors.append(f"필수 키 누락: '{key}'")
            continue
        value = data[key]
        if not isinstance(value, typ):
            errors.append(f"'{key}' 타입 오류: {typ.__name__} 이어야 함")
            continue
        if nonempty and len(value) == 0:
            errors.append(f"'{key}' 값이 비어 있습니다.")

    dmin = data.get("delay_min_sec", _OPTIONAL_DEFAULTS["delay_min_sec"])
    dmax = data.get("delay_max_sec", _OPTIONAL_DEFAULTS["delay_max_sec"])
    if isinstance(dmin, (int, float)) and isinstance(dmax, (int, float)):
        if dmin < 0 or dmax < 0 or dmax < dmin:
            errors.append("delay_min_sec/delay_max_sec 범위가 올바르지 않습니다(0 ≤ min ≤ max).")
    return errors


def load_config(path: str) -> Config:
    """JSON 파일을 읽어 검증 후 Config 반환. 실패 시 ConfigError."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ConfigError(f"설정 파일이 없습니다: {path}")
    except json.JSONDecodeError as e:
        raise ConfigError(f"JSON 파싱 오류({path}): {e}")

    errors = validate_config_dict(data)
    if errors:
        raise ConfigError("설정 오류:\n- " + "\n- ".join(errors))

    merged: dict[str, Any] = dict(_OPTIONAL_DEFAULTS)
    merged.update(data)
    return Config(
        industries=merged["industries"],
        job_keywords=merged["job_keywords"],
        sheet_id=merged["sheet_id"],
        service_account_path=merged["service_account_path"],
        user_data_dir=merged["user_data_dir"],
        sheet_gid=int(merged["sheet_gid"]),
        delay_min_sec=float(merged["delay_min_sec"]),
        delay_max_sec=float(merged["delay_max_sec"]),
        save_screenshots=bool(merged["save_screenshots"]),
        max_pages_per_industry=int(merged["max_pages_per_industry"]),
        max_items_per_keyword=int(merged["max_items_per_keyword"]),
        pause_every=int(merged["pause_every"]),
        pause_min_sec=float(merged["pause_min_sec"]),
        pause_max_sec=float(merged["pause_max_sec"]),
        legal_ack=merged["legal_ack"] if isinstance(merged["legal_ack"], dict) else {},
    )
