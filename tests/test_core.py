"""step-00 코어 유닛테스트 (브라우저 불필요).

harness I8: 이 테스트는 pre-commit 게이트로 강제된다.
"""

import json

import pytest

from saramin.config import Config, ConfigError, load_config, validate_config_dict
from saramin.jobfilter import passes_job_filter
from saramin.model import PostingRecord
from saramin.normalize import dedup_key, norm

JOB_KEYWORDS = [
    "청소미화",
    "트레이너",
    "강사",
    "인포메이션",
    "코치",
    "재활",
    "센터장",
    "실장",
    "매니저",
]


# ---------- normalize ----------
def test_norm_none_and_empty():
    assert norm(None) == ""
    assert norm("   ") == ""


def test_norm_strips_special_and_space():
    assert norm(" 강남  PT-샵! ") == "강남pt샵"


def test_norm_sido_standardization():
    assert norm("서울특별시 강남구") == norm("서울 강남구")
    assert norm("경기도 성남시") == "경기성남시"


def test_dedup_key_ignores_formatting():
    a = PostingRecord(business_name="바디핏 짐", work_address="서울특별시 강남구 테헤란로 1")
    b = PostingRecord(business_name="바디핏짐", work_address="서울 강남구 테헤란로1")
    assert dedup_key(a) == dedup_key(b)


def test_dedup_key_distinguishes_address():
    a = PostingRecord(business_name="바디핏", work_address="서울 강남구")
    b = PostingRecord(business_name="바디핏", work_address="서울 서초구")
    assert dedup_key(a) != dedup_key(b)


# ---------- jobfilter ----------
@pytest.mark.parametrize(
    "title",
    [
        "[강남] 헬스 트레이너 모집",
        "필라테스 강사 채용",
        "센터장 급구",
        "요가원 인포메이션 데스크",
        "재활 코치 채용",
        "프론트 매니저(정규직)",
        "센터 장 채용",  # 공백 변형도 매칭
    ],
)
def test_job_filter_pass(title):
    assert passes_job_filter(title, JOB_KEYWORDS) is True


@pytest.mark.parametrize(
    "title",
    [
        "회계 경리 사원 모집",
        "배달 라이더 구함",
        "",
    ],
)
def test_job_filter_reject(title):
    assert passes_job_filter(title, JOB_KEYWORDS) is False


# ---------- model 계약 ----------
def test_record_missing_required_is_invalid():
    r = PostingRecord(
        business_name="",
        work_address="서울",
        industry="요가",
        url="https://x",
        posting_title="강사",
    )
    assert not r.is_valid()
    assert any("business_name" in e for e in r.errors())


def test_record_valid_without_optional_contact():
    r = PostingRecord(
        business_name="A짐",
        work_address="서울 강남",
        industry="헬스장",
        url="https://x",
        posting_title="트레이너",
    )
    assert r.is_valid()  # 담당자/연락처 빈칸 허용


# ---------- config ----------
def _valid_cfg():
    return {
        "industries": ["헬스장"],
        "job_keywords": ["트레이너"],
        "sheet_id": "abc",
        "service_account_path": "./service_account.json",
    }


def test_validate_ok():
    assert validate_config_dict(_valid_cfg()) == []


def test_validate_missing_key():
    cfg = _valid_cfg()
    del cfg["sheet_id"]
    errs = validate_config_dict(cfg)
    assert any("sheet_id" in e for e in errs)


def test_validate_empty_list():
    cfg = _valid_cfg()
    cfg["industries"] = []
    assert any("industries" in e for e in validate_config_dict(cfg))


def test_validate_delay_range():
    cfg = _valid_cfg()
    cfg["delay_min_sec"] = 5
    cfg["delay_max_sec"] = 2
    assert any("delay" in e for e in validate_config_dict(cfg))


def test_load_config_ok(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps(_valid_cfg()), encoding="utf-8")
    cfg = load_config(str(p))
    assert isinstance(cfg, Config)
    assert cfg.sheet_gid == 0  # 기본값
    assert cfg.save_screenshots is False


def test_load_config_missing_file():
    with pytest.raises(ConfigError):
        load_config("/no/such/config.json")


def test_load_config_invalid(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"industries": []}), encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(str(p))
