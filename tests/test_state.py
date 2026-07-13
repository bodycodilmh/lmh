"""step-06 체크포인트 저장/로드 테스트 (네트워크 불필요)."""

from saramin import state


def test_processed_roundtrip(tmp_path):
    p = str(tmp_path / "state.json")
    assert state.load_processed(p) == set()
    state.save_processed(p, {"https://x/1", "https://x/2"})
    assert state.load_processed(p) == {"https://x/1", "https://x/2"}


def test_failed_roundtrip(tmp_path):
    p = str(tmp_path / "failed.json")
    assert state.load_failed(p) == []
    state.save_failed(p, [{"url": "x", "reason": "TimeoutError"}])
    assert state.load_failed(p) == [{"url": "x", "reason": "TimeoutError"}]


def test_load_missing_returns_empty(tmp_path):
    assert state.load_processed(str(tmp_path / "none.json")) == set()
    assert state.load_failed(str(tmp_path / "none.json")) == []
