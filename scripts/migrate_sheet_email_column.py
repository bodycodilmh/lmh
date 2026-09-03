"""시트 마이그레이션 — '이메일' 열을 연락처와 공고 URL 사이에 삽입(1회성).

왜 필요한가:
  ensure_header()는 1행만 SHEET_HEADER로 덮어쓴다. 열을 '중간에' 추가하면 헤더만 바뀌고
  기존 데이터 행은 옛 순서 그대로 남아, 공고 URL·근무지주소 열이 한 칸씩 어긋난다.
  그러면 load_existing_urls / load_existing_keys 가 엉뚱한 열을 읽어 중복판정이 무너진다.
  → 데이터 행까지 실제로 한 칸 밀어주는 이 스크립트를 '코드 배포 전에' 먼저 돌린다.

멱등성: 헤더에 이미 '이메일'이 있으면 아무 것도 하지 않고 종료한다(중복 삽입 방지).

실행:
  ./.venv/bin/python scripts/migrate_sheet_email_column.py --dry-run   # 계획만 출력
  ./.venv/bin/python scripts/migrate_sheet_email_column.py             # 실제 적용
백업: 적용 전 시트 전체를 logs/sheet_backup_<타임스탬프>.tsv 로 저장한다.
"""

from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from saramin.config import load_config  # noqa: E402
from saramin.sheets import SHEET_HEADER, open_sheet  # noqa: E402

NEW_COL = "이메일"
AFTER_COL = "연락처"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="변경 없이 계획만 출력")
    args = ap.parse_args()

    cfg = load_config(str(ROOT / "config.json"))
    ws = open_sheet(cfg)
    rows = ws.get_all_values()
    if not rows:
        print("❌ 시트가 비어 있음 — 중단")
        return 2

    header = rows[0]
    print(f"현재 헤더: {header}")
    print(f"데이터 행: {len(rows) - 1}")

    if NEW_COL in header:
        print(f"✅ 이미 '{NEW_COL}' 열이 있음 — 할 일 없음(멱등).")
        return 0
    if AFTER_COL not in header:
        print(f"❌ 기준 열 '{AFTER_COL}'이 헤더에 없음 — 수동 확인 필요")
        return 2

    insert_at = header.index(AFTER_COL) + 1  # 0-base 삽입 위치
    print(f"삽입 위치: {insert_at + 1}번째 열(={chr(ord('A') + insert_at)}열) — '{AFTER_COL}' 다음")
    print(f"적용 후 헤더: {SHEET_HEADER}")

    if args.dry_run:
        print("\n[dry-run] 실제 변경 없음.")
        return 0

    # --- 백업 ---
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = ROOT / "logs" / f"sheet_backup_{stamp}.tsv"
    backup.parent.mkdir(exist_ok=True)
    backup.write_text("\n".join("\t".join(r) for r in rows), encoding="utf-8")
    print(f"💾 백업 저장: {backup}")

    # --- 빈 열 삽입(기존 데이터가 오른쪽으로 밀림) ---
    ws.insert_cols([[]], col=insert_at + 1)  # gspread는 1-base
    print(f"➡️  {insert_at + 1}번째 열에 빈 열 삽입 완료(기존 값 한 칸씩 이동)")

    # --- 헤더를 SHEET_HEADER로 정렬 ---
    ws.update(range_name="A1", values=[SHEET_HEADER])
    print("🏷️  헤더 갱신 완료")

    # --- 검증 ---
    after = ws.get_all_values()
    if after[0] != SHEET_HEADER:
        print(f"❌ 검증 실패 — 헤더 불일치: {after[0]}")
        return 1
    if len(after) != len(rows):
        print(f"❌ 검증 실패 — 행 수 변동: {len(rows)} → {len(after)}")
        return 1
    url_idx = SHEET_HEADER.index("공고 URL")
    bad = [
        r[0] for r in after[1:] if len(r) > url_idx and r[url_idx] and "saramin" not in r[url_idx]
    ]
    if bad:
        print(f"❌ 검증 실패 — 공고 URL 열에 URL이 아닌 값이 있는 행: {bad[:5]}")
        return 1
    filled = sum(1 for r in after[1:] if len(r) > url_idx and r[url_idx].strip())
    print(f"✅ 검증 통과 — 공고 URL 열 정상({filled}/{len(after) - 1}행), 행 수 유지")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
