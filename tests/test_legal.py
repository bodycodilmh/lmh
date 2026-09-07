"""법적 승인 게이트 회귀테스트 — 브라우저·네트워크 없이 순수 로직만.

이 테스트가 지키는 것: **기본값은 차단**이고, 승인은 '누가·언제·무슨 근거로'가 다 있어야 하며,
비대화형(무인 자동실행)에서는 절대 통과하지 않는다.
"""

import io

import pytest

from saramin import legal

VALID = {
    "status": "approved",
    "approved_by": "이민형",
    "approved_at": "2026-09-04",
    "basis": "법무 검토 완료",
}


# --- is_approved: 기본값은 차단 ---


def test_missing_block_is_blocked():
    """legal_ack 키가 아예 없으면 차단이 기본값이어야 한다."""
    assert legal.is_approved(None) is False
    assert legal.is_approved({}) is False


def test_status_must_be_approved():
    assert legal.is_approved({**VALID, "status": "blocked"}) is False
    assert legal.is_approved({**VALID, "status": ""}) is False
    assert legal.is_approved(VALID) is True


@pytest.mark.parametrize("missing", ["approved_by", "approved_at", "basis"])
def test_approval_requires_who_when_basis(missing):
    """승인은 세 항목이 모두 있어야 승인이다 — 하나라도 비면 차단."""
    block = {**VALID, missing: "   "}
    assert legal.is_approved(block) is False


def test_non_dict_is_blocked():
    assert legal.is_approved("approved") is False  # type: ignore[arg-type]
    assert legal.is_approved(["approved"]) is False  # type: ignore[arg-type]


# --- require_acknowledgement ---


class _Tty(io.StringIO):
    """tty 인 것처럼 행동하는 가짜 입력(대화형 시뮬레이션)."""

    def isatty(self) -> bool:
        return True


def test_blocked_raises_and_warns(tmp_path):
    out = io.StringIO()
    with pytest.raises(legal.SkillSuspendedError):
        legal.require_acknowledgement({}, tmp_path, stdin=_Tty("동의\n"), stdout=out)
    text = out.getvalue()
    # 차단이어도 경고 내용은 보여줘야 한다(왜 막혔는지 알 수 있게).
    assert "제23조" in text
    assert "제50조의2" in text
    assert "차단" in text


def test_non_interactive_is_refused_even_when_approved(tmp_path):
    """승인돼 있어도 무인 실행(비대화형)은 막는다."""
    out = io.StringIO()
    with pytest.raises(legal.AcknowledgementDeclinedError):
        legal.require_acknowledgement(VALID, tmp_path, stdin=io.StringIO("동의\n"), stdout=out)


def test_wrong_phrase_declines(tmp_path):
    out = io.StringIO()
    with pytest.raises(legal.AcknowledgementDeclinedError):
        legal.require_acknowledgement(VALID, tmp_path, stdin=_Tty("y\n"), stdout=out)


def test_correct_phrase_passes_and_audits(tmp_path):
    out = io.StringIO()
    legal.require_acknowledgement(
        VALID, tmp_path, stdin=_Tty(legal.CONFIRM_PHRASE + "\n"), stdout=out
    )
    log = (tmp_path / "logs" / "legal_ack.log").read_text(encoding="utf-8")
    assert "ACK" in log
    assert "이민형" in log


def test_declines_are_audited(tmp_path):
    out = io.StringIO()
    with pytest.raises(legal.AcknowledgementDeclinedError):
        legal.require_acknowledgement(VALID, tmp_path, stdin=_Tty("아니오\n"), stdout=out)
    log = (tmp_path / "logs" / "legal_ack.log").read_text(encoding="utf-8")
    assert "DECLINED" in log


# --- 게이트가 실제로 배선돼 있는지(우회 경로 방지) ---


def test_all_saramin_facing_scripts_call_the_gate():
    """사람인에 접속하는 스크립트 3개는 모두 게이트를 호출해야 한다."""
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent / "scripts"
    for name in ("crawl.py", "capture_posting.py", "verify_selectors.py"):
        src = (root / name).read_text(encoding="utf-8")
        assert "require_acknowledgement" in src, (
            f"❌ {name} 이 법적 승인 게이트를 호출하지 않습니다.\n"
            f"✅ session.launch 앞에 legal.require_acknowledgement 를 두세요.\n"
            f"📖 scripts/saramin/legal.py"
        )
