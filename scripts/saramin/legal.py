"""법적 경고 + 실행 승인 게이트 — ★ 이 스킬의 실행 차단 단일 소스.

2026-09-04 대표 지시로 **이 스킬은 중단 상태**다. 법무 검토와 승인 없이는 수집을 실행하지 않는다.
근거 정리: 프로젝트 폴더의 `법적_위험_검토.md`.

차단은 config.json 의 `legal_ack` 블록으로 제어한다. **키가 없으면 차단**이 기본값이다
(안전한 기본값 — 새로 받은 사람이 아무것도 모르고 돌리는 것을 막는다).

    "legal_ack": {
      "status": "blocked",        // "approved" 여야만 실행된다
      "approved_by": "",          // 승인한 사람(필수)
      "approved_at": "",          // 승인일 YYYY-MM-DD (필수)
      "basis": ""                 // 근거(법무 검토 결과·검토자 등, 필수)
    }

승인 상태여도 **매 실행마다** 경고를 띄우고 타이핑 확인을 받는다. 승인은 '한 번 켜두고 잊는 것'이
아니라 그때마다 사람이 책임지고 누르는 것이라는 뜻이다. 확인 기록은 logs/legal_ack.log 에 남는다.

harness: 이 게이트를 우회하는 경로를 만들지 말 것. 사람인에 접속하는 스크립트는
crawl.py·capture_posting.py·verify_selectors.py 세 개뿐이고 셋 다 여기를 통과해야 한다.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
import sys

APPROVED = "approved"
CONFIRM_PHRASE = "동의"

# 실행 전 반드시 보여줄 경고. 근거는 2026-09-04 직접 확인(약관 원문·robots.txt·판례).
WARNING = """
================================================================================
🛑 이 스킬은 현재 '중단' 상태입니다 — 법적 위험이 확인되었습니다
================================================================================

[1] 사람인 이용약관이 크롤링을 명시적으로 금지합니다  (원문 확인 2026-09-04)
    회원약관 제23조 3항 — "회사의 명시적인 사전 동의없이 API 통신 등을 시도하거나
    자동화된 수단(크롤링, 명령어 확장 등)을 활용하여 접근을 시도하는 행위 및
    회사 데이터베이스에 수집된 정보의 전부 또는 일부를 수집하는 행위"
    제27조 1항 1호 IX목 — 허용되지 않은 수단으로 정보 수집·저장 시 금지행위
    제28조 1항 — 위반 시 계정 이용 중지 · 직권 해지 · 재가입 제한

[2] 같은 행위로 손해배상 판결이 있습니다
    잡코리아 v 사람인HR (서울고법 2016나2019365, 대법원 상고기각 확정)
    채용정보 크롤링 → 데이터베이스제작자 권리 침해 → 손해배상 2억 5,000만 원
    ※ 그 사건은 '재게시 + 직접 경쟁'이 핵심이라 우리와 구별되는 면이 있으나,
      "반복적·체계적 복제"라는 판시는 이 크롤러에 그대로 해당합니다.

[3] 이메일 수집은 '수집 행위 자체'가 금지됩니다
    정보통신망법 제50조의2 — 자동 수집 프로그램으로 전자우편주소 수집 금지.
    한 통도 보내지 않아도 구성요건에 해당할 수 있습니다(전송을 규제하는 제50조와 다름).

[4] 수집물은 '사업자 정보'가 아니라 '개인정보'입니다
    담당자 실명 · 010 개인 휴대폰 · 개인 이메일(naver/gmail)이 결합돼 있습니다.
    개인정보보호법 제15조의 수집 근거가 없고, 채용 담당자가 번호를 공개한 의사는
    '지원자 연락'이지 '영업 연락'이 아닙니다(목적 외 이용).

[5] 발송하면 위험이 한 단계 더 올라갑니다
    정보통신망법 제50조 — 문자·알림톡·친구톡·이메일은 사전 수신동의가 없으면 위반입니다.
    (과태료 3천만원 이하) 이 리스트를 솔라피 발송에 그대로 쓰지 마십시오.

--------------------------------------------------------------------------------
지켜야 할 것
  · 속도 설정(공고당 2~5초, 10건마다 휴식)을 줄이지 마십시오 — 방어 자산입니다.
  · 수집물로 문자·메일을 보내지 마십시오. 접촉은 육성 전화로 한정하십시오.
  · 사람인 계정은 채용용 회사 계정과 분리하십시오(제28조 제재 시 채용까지 막힙니다).
자세한 근거: 프로젝트 폴더 `법적_위험_검토.md`
================================================================================
"""

BLOCKED_MESSAGE = """
❌ 실행이 차단되었습니다 — 아직 승인되지 않았습니다.

이 스킬은 2026-09-04부터 중단 상태입니다. 다시 실행하려면 config.json 에 아래를 채우십시오.
(법무 검토를 받은 뒤에 채우십시오. 이 항목을 채우는 것은 '내가 책임진다'는 뜻입니다.)

  "legal_ack": {
    "status": "approved",
    "approved_by": "승인한 사람 이름",
    "approved_at": "YYYY-MM-DD",
    "basis": "법무 검토 결과 요약 또는 검토자"
  }

approved_by · approved_at · basis 는 비워 둘 수 없습니다.
"""


class SkillSuspendedError(Exception):
    """법적 승인이 없어 실행이 차단된 상태."""


class AcknowledgementDeclinedError(Exception):
    """실행 직전 확인 단계에서 사용자가 동의하지 않음."""


def is_approved(legal_ack: dict | None) -> bool:
    """config 의 legal_ack 블록이 유효한 승인인지. 키가 없으면 False(안전한 기본값)."""
    if not isinstance(legal_ack, dict):
        return False
    if legal_ack.get("status") != APPROVED:
        return False
    # 승인은 '누가·언제·무슨 근거로'가 모두 있어야 승인이다.
    return all(str(legal_ack.get(k, "")).strip() for k in ("approved_by", "approved_at", "basis"))


def _audit(root: Path, line: str) -> None:
    log = root / "logs" / "legal_ack.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def require_acknowledgement(
    legal_ack: dict | None,
    root: Path,
    *,
    stdin=None,
    stdout=None,
) -> None:
    """실행 전 관문. 차단 상태면 SkillSuspendedError, 확인 거부면 AcknowledgementDeclinedError.

    승인되어 있어도 경고를 출력하고 CONFIRM_PHRASE 를 타이핑해야 통과한다.
    비대화형(stdin이 tty가 아님)에서는 통과시키지 않는다 — 무인 자동실행을 막기 위해서다.
    """
    out = stdout or sys.stdout
    inp = stdin or sys.stdin

    print(WARNING, file=out)

    if not is_approved(legal_ack):
        print(BLOCKED_MESSAGE, file=out)
        _audit(root, f"{dt.datetime.now().isoformat()}\tBLOCKED\t승인 없음")
        raise SkillSuspendedError("법적 승인이 없어 실행할 수 없습니다(config.json legal_ack).")

    who = str(legal_ack.get("approved_by", "")).strip()
    when = str(legal_ack.get("approved_at", "")).strip()
    basis = str(legal_ack.get("basis", "")).strip()
    print(f"승인 기록: {who} / {when} / {basis}", file=out)

    if not hasattr(inp, "isatty") or not inp.isatty():
        print("\n❌ 비대화형 실행은 허용되지 않습니다(무인 자동실행 금지).", file=out)
        _audit(root, f"{dt.datetime.now().isoformat()}\tBLOCKED\t비대화형")
        raise AcknowledgementDeclinedError("비대화형 환경에서는 실행할 수 없습니다.")

    print(f"\n위 내용을 읽고 책임을 지겠다면 '{CONFIRM_PHRASE}' 를 입력하십시오.", file=out)
    print("그 외의 입력은 모두 실행 취소로 처리합니다: ", end="", file=out, flush=True)
    typed = (inp.readline() or "").strip()
    if typed != CONFIRM_PHRASE:
        print("\n실행을 취소했습니다.", file=out)
        _audit(root, f"{dt.datetime.now().isoformat()}\tDECLINED\t입력={typed!r}")
        raise AcknowledgementDeclinedError("사용자가 동의하지 않았습니다.")

    _audit(root, f"{dt.datetime.now().isoformat()}\tACK\t승인={who}/{when}\t확인=대화형")
    print("\n확인되었습니다. 진행합니다.\n", file=out)
