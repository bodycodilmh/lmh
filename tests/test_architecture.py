"""harness 구조 테스트 — 불변식(Invariant)을 기계로 강제.

에러 메시지는 AI가 읽고 스스로 고치는 인라인 프롬프트(❌✅📖🔧).
pre-commit 게이트에서 항상 실행된다. 규칙 근거: ../AGENTS.md, ../HARNESS-PLAN.md
"""

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
SARAMIN = SCRIPTS / "saramin"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

# 순수 모듈: 브라우저/네트워크 비의존이어야 한다.
PURE_MODULES = ["model.py", "normalize.py", "jobfilter.py", "config.py"]
# 순수 모듈에서 금지하는 무거운 의존성.
FORBIDDEN_IMPORTS = {
    "playwright",
    "gspread",
    "google",
    "bs4",
    "lxml",
    "requests",
    "selenium",
}


def _imported_roots(path: Path):
    """파일이 import하는 최상위 모듈명 집합."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    return roots


def test_pure_modules_have_no_heavy_imports():
    """I4: 순수 모듈은 playwright/gspread/bs4/lxml 등을 import하면 안 된다."""
    for mod in PURE_MODULES:
        path = SARAMIN / mod
        if not path.exists():
            continue
        bad = _imported_roots(path) & FORBIDDEN_IMPORTS
        assert not bad, (
            f"❌ scripts/saramin/{mod} 가 순수 모듈인데 {sorted(bad)} 를 import합니다.\n"
            f"✅ 브라우저/시트 코드는 순수 모듈 밖으로 분리하세요.\n"
            f"📖 AGENTS.md 불변식 I4 참고\n"
            f"🔧 해당 import를 제거하고 로직을 비순수 모듈로 이동"
        )


def test_norm_defined_only_in_normalize():
    """I1: norm/dedup_key 는 normalize.py 에만 정의한다(중복 정의 금지)."""
    targets = {"norm", "dedup_key"}
    for path in SARAMIN.rglob("*.py"):
        if path.name == "normalize.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in targets:
                rel = path.relative_to(ROOT)
                raise AssertionError(
                    f"❌ {rel}:{node.lineno} 에 {node.name}() 를 재정의했습니다.\n"
                    f"✅ norm/dedup_key 는 saramin/normalize.py 단일 정의만 사용하세요.\n"
                    f"📖 AGENTS.md 불변식 I1 참고\n"
                    f"🔧 이 정의 삭제 후 `from saramin.normalize import {node.name}` 로 교체"
                )


SELECTOR_METHODS = {"locator", "query_selector", "query_selector_all", "wait_for_selector"}


def test_no_selector_literals_outside_registry():
    """I2: 셀렉터 메서드에 문자열 리터럴 금지 → page_selectors.SEL[...] 로만 참조."""
    for path in SARAMIN.rglob("*.py"):
        if path.name == "page_selectors.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in SELECTOR_METHODS
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                rel = path.relative_to(ROOT)
                raise AssertionError(
                    f"❌ {rel}:{node.lineno} {node.func.attr}(...) 에 셀렉터 리터럴 사용.\n"
                    f"✅ 셀렉터는 page_selectors.SEL['키'] 로만 참조하세요(하드코딩 금지).\n"
                    f"📖 AGENTS.md 불변식 I2 참고\n"
                    f"🔧 값을 page_selectors.py SEL 에 등록 후 키로 참조"
                )


def test_session_logic_only_in_session():
    """I6: 세션 판정(is_logged_in/wait_for_login)은 session.py 에만 정의한다."""
    targets = {"is_logged_in", "wait_for_login"}
    for path in SARAMIN.rglob("*.py"):
        if path.name == "session.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in targets:
                rel = path.relative_to(ROOT)
                raise AssertionError(
                    f"❌ {rel}:{node.lineno} 에 {node.name}() 를 재정의했습니다.\n"
                    f"✅ 세션 판정은 saramin/session.py 단일 정의만 import해 쓰세요.\n"
                    f"📖 AGENTS.md 불변식 I6 참고\n"
                    f"🔧 이 정의 삭제 후 `from saramin.session import {node.name}` 로 교체"
                )


def test_parse_posting_delegates_not_parses():
    """I5: parse_posting 은 파싱하지 않고 parse_html 에 위임한다."""
    posting = SARAMIN / "posting.py"
    if not posting.exists():
        return
    tree = ast.parse(posting.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "parse_posting":
            calls = list(ast.walk(node))
            parses = any(
                isinstance(n, ast.Call)
                and (
                    (isinstance(n.func, ast.Name) and n.func.id == "BeautifulSoup")
                    or (
                        isinstance(n.func, ast.Attribute)
                        and n.func.attr in {"select", "select_one", "find", "find_all"}
                    )
                )
                for n in calls
            )
            delegates = any(
                isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "parse_html"
                for n in calls
            )
            assert not parses, (
                "❌ parse_posting 이 직접 파싱(BeautifulSoup/select)합니다.\n"
                "✅ 파싱은 parse_html 에만. parse_posting 은 page→html 확보 후 위임하세요.\n"
                "📖 AGENTS.md 불변식 I5\n🔧 파싱 로직을 parse_html 로 이동"
            )
            assert delegates, (
                "❌ parse_posting 이 parse_html 에 위임하지 않습니다.\n"
                "✅ return parse_html(page.content(), item) 형태로 위임하세요.\n📖 I5"
            )
            return


def test_dedup_gate_in_pipeline():
    """I7: 순회 로직(pipeline.py)이 dedup 게이트(admit)를 사용한다."""
    pl = SARAMIN / "pipeline.py"
    if not pl.exists():
        return
    tree = ast.parse(pl.read_text(encoding="utf-8"))
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name):
                names.add(n.func.id)
            elif isinstance(n.func, ast.Attribute):
                names.add(n.func.attr)
    assert "admit" in names, (
        "❌ pipeline.py 가 dedup 게이트(admit)를 사용하지 않습니다.\n"
        "✅ on_admit(기록) 호출 전에 admit(record, seen) 통과를 확인하세요.\n"
        "📖 AGENTS.md 불변식 I7\n🔧 기록 앞에 admit 게이트 추가"
    )


def test_pipeline_pure_no_io_imports():
    """pipeline.py 는 browser/sheet I/O를 직접 import하지 않는다(결정 로직만)."""
    pl = SARAMIN / "pipeline.py"
    if not pl.exists():
        return
    bad = _imported_roots(pl) & {"playwright", "gspread", "google"}
    assert not bad, (
        f"❌ pipeline.py 가 I/O 모듈 {sorted(bad)} 를 import합니다.\n"
        f"✅ 브라우저/시트는 콜백(parse/on_admit)으로 주입하세요.\n📖 I7"
    )


def test_model_field_contract():
    """PostingRecord 필드 순서 == FIELD_ORDER(계약 고정)."""
    from dataclasses import fields

    from saramin.model import FIELD_ORDER, PostingRecord

    dc = tuple(f.name for f in fields(PostingRecord))
    assert dc == FIELD_ORDER, (
        f"❌ PostingRecord 필드 순서({dc})가 FIELD_ORDER({FIELD_ORDER})와 다릅니다.\n"
        f"✅ dataclass 필드와 FIELD_ORDER 를 동일하게.\n📖 AGENTS.md I3\n🔧 model.py 수정"
    )


def test_sheet_row_matches_header():
    """I3: 시트 행 매핑(record_to_sheet_row) 길이 == SHEET_HEADER 길이."""
    from saramin.model import PostingRecord
    from saramin.sheets import SHEET_HEADER, record_to_sheet_row

    row = record_to_sheet_row(PostingRecord(business_name="A", work_address="서울"), 1)
    assert len(row) == len(SHEET_HEADER), (
        f"❌ record_to_sheet_row 길이({len(row)}) != SHEET_HEADER({len(SHEET_HEADER)}).\n"
        f"✅ 시트 컬럼 수와 매핑 행 길이를 1:1로 맞추세요.\n"
        f"📖 AGENTS.md 불변식 I3\n🔧 sheets.py record_to_sheet_row / SHEET_HEADER 정합"
    )


def test_secrets_not_tracked_by_git():
    """I10: 시크릿은 로컬 존재는 허용, 단 git에 추적(커밋)되면 안 된다."""
    import subprocess

    for name in ["service_account.json"]:
        out = subprocess.run(
            ["git", "ls-files", name],
            cwd=ROOT,
            capture_output=True,
            text=True,
        ).stdout.strip()
        assert not out, (
            f"❌ 시크릿 파일 {name} 이 git에 추적되고 있습니다(커밋 위험).\n"
            f"✅ `git rm --cached {name}` 후 .gitignore로 제외하세요.\n"
            f"📖 AGENTS.md 불변식 I10\n🔧 .gitignore 확인"
        )


def test_gitignore_blocks_secrets():
    """I10: .gitignore 가 핵심 시크릿 경로를 차단하는지."""
    gi = ROOT / ".gitignore"
    assert gi.exists(), "❌ .gitignore 가 없습니다.\n✅ 시크릿 차단용 .gitignore 를 두세요.\n📖 I10"
    text = gi.read_text(encoding="utf-8")
    for needle in ["service_account.json", ".pw-profile"]:
        assert needle in text, (
            f"❌ .gitignore 에 '{needle}' 규칙이 없습니다.\n"
            f"✅ 시크릿/세션 경로를 .gitignore 에 추가하세요.\n📖 AGENTS.md I10"
        )


# --- I11: 법적 승인 게이트 우회 금지 (2026-09-04) ---

SARAMIN_FACING = ("crawl.py", "capture_posting.py", "verify_selectors.py")


def test_i11_saramin_scripts_pass_legal_gate():
    """I11: 사람인에 접속하는 스크립트는 전부 법적 승인 게이트를 통과해야 한다."""
    for name in SARAMIN_FACING:
        src = (ROOT / "scripts" / name).read_text(encoding="utf-8")
        assert "require_acknowledgement" in src, (
            f"❌ {name} 이 법적 승인 게이트를 호출하지 않습니다.\n"
            f"✅ session.launch() 앞에 legal.require_acknowledgement 를 두세요.\n"
            f"📖 AGENTS.md 불변식 I11\n🔧 scripts/saramin/legal.py"
        )


def test_i11_no_bypass_flags():
    """I11: 게이트를 건너뛰는 우회 플래그를 만들지 말 것."""
    banned = ("--force", "--no-legal", "--skip-legal", "SKIP_LEGAL", "FORCE_RUN")
    for name in SARAMIN_FACING:
        src = (ROOT / "scripts" / name).read_text(encoding="utf-8")
        for token in banned:
            assert token not in src, (
                f"❌ {name} 에 게이트 우회로 보이는 '{token}' 이 있습니다.\n"
                f"✅ 승인은 config.json legal_ack 로만, 확인은 대화형으로만 받습니다.\n"
                f"📖 AGENTS.md 불변식 I11"
            )


def test_i11_default_is_blocked():
    """I11: legal_ack 가 없거나 불완전하면 기본값은 '차단'이어야 한다."""
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    from saramin import legal

    assert legal.is_approved(None) is False, (
        "❌ legal_ack 없음이 통과됩니다(기본값은 차단이어야 함)."
    )
    assert legal.is_approved({}) is False
    assert legal.is_approved({"status": "approved"}) is False, (
        "❌ 승인자·승인일·근거 없이 통과됩니다.\n"
        "✅ approved_by/approved_at/basis 를 모두 요구하세요."
    )
