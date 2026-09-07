"""공고 상세를 '완전히 로드된 상태'로 캡처하고 필드 위치를 분석하는 진단 스크립트.

step-02 진단이 너무 이른 시점(domcontentloaded)에 저장해 근무지/담당자/연락처가
비어 있었다. 이 스크립트는 networkidle + 스크롤까지 기다린 뒤 저장하고,
주요 라벨이 어느 컨테이너에 있는지(부모 class 체인)를 출력한다.

실행:
  ./.venv/bin/python scripts/capture_posting.py \
    --url "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=54408668"
로그인 창이 뜨면 로그인 후 터미널에서 Enter. 출력 전체를 복사해 주면 파서를 만든다.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from bs4 import BeautifulSoup  # noqa: E402

from saramin import legal, session  # noqa: E402
from saramin.config import load_config  # noqa: E402
from saramin.page_selectors import HOME_URL  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
DEFAULT_URL = "https://www.saramin.co.kr/zf_user/jobs/relay/view?rec_idx=54408668"
LABELS = [
    "근무지",
    "근무지역",
    "접수",
    "담당자",
    "담당",
    "연락처",
    "전화",
    "이메일",
    "마감",
    "주소",
]


def _chain(node, depth: int = 4) -> str:
    parts = []
    for _ in range(depth):
        if node is None or not getattr(node, "name", None):
            break
        cls = ".".join(node.get("class", [])) if hasattr(node, "get") else ""
        parts.append(node.name + (("." + cls) if cls else ""))
        node = node.parent
    return " < ".join(parts)


def analyze(html: str) -> None:
    soup = BeautifulSoup(html, "lxml")
    print("\n=== 회사명 후보 ===")
    for sel in ["a.company", ".company_nm", ".company_name", "#company_name", ".wrap_jv_company a"]:
        els = soup.select(sel)
        if els:
            print(f"  {sel} -> '{' '.join(els[0].get_text().split())[:40]}'")

    for kw in LABELS:
        els = soup.find_all(string=lambda s, k=kw: s and k in s)
        if not els:
            continue
        print(f"\n### '{kw}' {len(els)}회")
        for s in els[:2]:
            val = " ".join((s.parent.parent.get_text(" ") if s.parent else s).split())[:70]
            print(f"  라벨위치: {_chain(s.parent)}")
            print(f"  주변텍스트: {val}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=DEFAULT_URL)
    args = ap.parse_args()

    config = load_config("config.json")
    # ★ 법적 승인 관문 — 브라우저 기동 전 통과 필수(saramin/legal.py 단일 소스).
    try:
        legal.require_acknowledgement(config.legal_ack, ROOT)
    except (legal.SkillSuspendedError, legal.AcknowledgementDeclinedError) as e:
        print(f"\n중단: {e}", file=sys.stderr)
        return 6

    pw, context = session.launch(config)
    try:
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(HOME_URL, wait_until="domcontentloaded")
        print("\n👉 로그인 후 이 터미널에서 Enter 를 누르세요.")
        input()

        print(f"이동: {args.url}")
        page.goto(args.url, wait_until="networkidle", timeout=60000)
        # 지연 로딩 유도: 천천히 끝까지 스크롤
        for _ in range(10):
            page.mouse.wheel(0, 1500)
            page.wait_for_timeout(400)
        page.wait_for_timeout(1500)

        html = page.content()
        FIXTURES.mkdir(parents=True, exist_ok=True)
        out = FIXTURES / "posting_full_1.html"
        out.write_text(html, encoding="utf-8")
        print(f"💾 완전 로드 HTML 저장: {out}  ({len(html)} bytes)")

        # iframe 본문도 저장(상세요강이 iframe인 경우 대비)
        for i, fr in enumerate(page.frames):
            try:
                if fr == page.main_frame:
                    continue
                fhtml = fr.content()
                if len(fhtml) > 500:
                    fp = FIXTURES / f"posting_frame_{i}.html"
                    fp.write_text(fhtml, encoding="utf-8")
                    print(f"   ↳ iframe[{i}] 저장: {fp} ({len(fhtml)} bytes) src={fr.url[:80]}")
            except Exception as e:  # noqa: BLE001
                print(f"   ↳ iframe[{i}] 읽기 실패: {type(e).__name__}")

        analyze(html)
        print("\n===== 위 출력 전체를 복사해 주세요 =====")
    finally:
        session.close(pw, context)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
