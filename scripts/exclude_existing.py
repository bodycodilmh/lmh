"""기존고객·중복 제외 — 수집된 시트에서 영업 대상이 아닌 행을 걸러낸다.

세 가지를 제외한다:
  ① BSW 기존 가맹점 중 '운영중'(customers.status = active)
  ② BSW 리드 중 계약완료(leads.stage = won 또는 customer_status ∈ 계약확정/입금완료)
  ③ 시트 안에서 사업자명이 중복되는 행 (가장 먼저 수집된 1건만 남김)

매칭은 **정규화 후 완전일치**만 인정한다. 부분일치는 쓰지 않는다 —
'옴'으로 부분일치를 걸면 '다옴필라테스'·'필라테스옴' 같은 무관한 업체가 줄줄이 걸린다(실측).
정규화 후 2글자 이하인 이름은 과매칭 위험이 커서 자동 제외하지 않고 목록으로만 보고한다.

BSW는 **읽기 전용**으로만 접근한다(GET). 키는 BSW 저장소의 .env.local에서 읽고 출력하지 않는다.

실행:
  ./.venv/bin/python scripts/exclude_existing.py --dry-run   # 제외 대상만 출력
  ./.venv/bin/python scripts/exclude_existing.py             # 실제 삭제(백업 자동)
옵션:
  --bsw-env 경로   BSW .env.local 위치(기본: config.json 의 bsw_env_path)
  --skip-bsw       BSW 대조 없이 사업자명 중복만 처리
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from saramin.config import load_config  # noqa: E402
from saramin.sheets import SHEET_HEADER, open_sheet  # noqa: E402

DEFAULT_BSW_ENV = (
    "/Users/iminhyeong/Desktop/Claude_workstation/바디코디/01.bodycodi-sales-workstation/.env.local"
)

ACTIVE_STATUS = "active"
WON_STAGES = {"won"}
WON_CUSTOMER_STATUS = {"계약확정", "입금완료"}
MIN_KEY_LEN = 3  # 정규화 후 이 길이 미만이면 자동 매칭하지 않는다

_CORP = re.compile(r"주식회사|유한회사|㈜|\(주\)|\(유\)|\(재\)|\(사\)|법인")
_NONWORD = re.compile(r"[^0-9a-z가-힣]")


def company_key(name: str) -> str:
    """회사명 정규화 — 법인격 표기·공백·기호 제거 후 소문자."""
    if not name:
        return ""
    return _NONWORD.sub("", _CORP.sub("", name).lower())


def _env(path: Path, key: str) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise KeyError(f"{key} 를 {path} 에서 찾지 못했습니다")


def _fetch_all(url: str, key: str, table: str, select: str, page: int = 1000) -> list:
    """PostgREST 전수 조회(페이지네이션). 응답이 1000행에서 잘리는 것을 막는다."""
    out: list = []
    offset = 0
    while True:
        qs = urllib.parse.urlencode(
            {"select": select, "limit": str(page), "offset": str(offset)},
            quote_via=urllib.parse.quote,
        )
        req = urllib.request.Request(
            f"{url}/rest/v1/{table}?{qs}",
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            batch = json.loads(resp.read().decode())
        out.extend(batch)
        if len(batch) < page:
            return out
        offset += page


def load_bsw_keys(env_path: Path) -> tuple[dict, dict]:
    """(운영중 가맹점, 계약완료 리드) 각각 {정규화키: 원본이름}."""
    url = _env(env_path, "NEXT_PUBLIC_SUPABASE_URL")
    key = _env(env_path, "SUPABASE_SECRET_KEY")

    customers = _fetch_all(url, key, "customers", "name,status")
    leads = _fetch_all(
        url, key, "leads", "company_name,business_registration_name,stage,customer_status"
    )
    print(f"BSW 조회: 가맹점 {len(customers)}건 · 리드 {len(leads)}건")

    active: dict = {}
    for c in customers:
        if c.get("status") == ACTIVE_STATUS:
            k = company_key(c.get("name") or "")
            if len(k) >= MIN_KEY_LEN:
                active.setdefault(k, c.get("name"))

    won: dict = {}
    for ld in leads:
        if ld.get("stage") in WON_STAGES or ld.get("customer_status") in WON_CUSTOMER_STATUS:
            for field in ("company_name", "business_registration_name"):
                k = company_key(ld.get(field) or "")
                if len(k) >= MIN_KEY_LEN:
                    won.setdefault(k, ld.get(field))
    print(f"  → 운영중 가맹점 {len(active)}개 · 계약완료 리드 {len(won)}개 (정규화 키 기준)")
    return active, won


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="변경 없이 제외 대상만 출력")
    ap.add_argument("--bsw-env", default=None, help="BSW .env.local 경로")
    ap.add_argument("--skip-bsw", action="store_true", help="BSW 대조 생략(중복만)")
    args = ap.parse_args()

    cfg = load_config(str(ROOT / "config.json"))
    ws = open_sheet(cfg)
    rows = ws.get_all_values()
    if rows[0] != SHEET_HEADER:
        print(f"❌ 헤더 불일치 — 중단: {rows[0]}")
        return 2

    i_no, i_biz = 0, 3
    active: dict = {}
    won: dict = {}
    if not args.skip_bsw:
        env_path = Path(args.bsw_env or getattr(cfg, "bsw_env_path", None) or DEFAULT_BSW_ENV)
        if not env_path.exists():
            print(
                f"❌ BSW .env.local 없음: {env_path}\n🔧 --bsw-env 로 경로를 주거나 --skip-bsw 사용"
            )
            return 2
        active, won = load_bsw_keys(env_path)

    # 1차: BSW 대조 → 제외 사유 확정
    excluded: dict = {}  # sheet_row -> (No, 사업자명, 사유)
    short: list = []
    survivors: list = []  # (sheet_row, No, 사업자명, 정규화키)
    for idx, r in enumerate(rows[1:], start=2):
        no, biz = r[i_no], r[i_biz]
        k = company_key(biz)
        if len(k) < MIN_KEY_LEN:
            short.append((no, biz))
            survivors.append((idx, no, biz, k))
            continue
        if k in active:
            excluded[idx] = (no, biz, f"BSW 운영중 가맹점 '{active[k]}'")
        elif k in won:
            excluded[idx] = (no, biz, f"BSW 계약완료 리드 '{won[k]}'")
        else:
            survivors.append((idx, no, biz, k))

    # 2차: 살아남은 행끼리 사업자명 중복 제거(먼저 수집된 1건만 유지)
    seen: dict = {}
    for idx, no, biz, k in survivors:
        if not k:
            continue
        if k in seen:
            excluded[idx] = (no, biz, f"사업자명 중복 (No {seen[k]} 유지)")
        else:
            seen[k] = no

    total = len(rows) - 1
    print(f"\n총 {total}행 중 {len(excluded)}행 제외 (남는 행: {total - len(excluded)})\n")
    for idx in sorted(excluded):
        no, biz, why = excluded[idx]
        print(f"  {no:>3}  {biz[:34]:<34} | {why}")
    if short:
        print(
            f"\n[정규화 후 {MIN_KEY_LEN}글자 미만 — 자동매칭 제외, 눈으로 확인할 것] {len(short)}건"
        )
        for no, biz in short:
            print(f"  {no:>3}  {biz}")

    if not excluded:
        print("\n제외할 행이 없습니다.")
        return 0
    if args.dry_run:
        print("\n[dry-run] 실제 변경 없음.")
        return 0

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = ROOT / "logs" / f"sheet_backup_{stamp}.tsv"
    backup.parent.mkdir(exist_ok=True)
    backup.write_text("\n".join("\t".join(r) for r in rows), encoding="utf-8")
    print(f"\n💾 백업: {backup}")

    # 아래→위로 삭제(인덱스 밀림 방지), 연속 구간은 묶어서 호출 절약
    ranges: list = []
    for r in sorted(excluded, reverse=True):
        if ranges and ranges[-1][0] == r + 1:
            ranges[-1][0] = r
        else:
            ranges.append([r, r])
    for start, end in ranges:
        ws.delete_rows(start, end)
    print(f"✅ 삭제 완료 ({len(ranges)}개 구간)")

    after = ws.get_all_values()
    n = len(after) - 1
    ws.update(range_name=f"A2:A{n + 1}", values=[[str(i)] for i in range(1, n + 1)])
    final = ws.get_all_values()
    if final[0] != SHEET_HEADER:
        print("❌ 검증 실패 — 헤더 깨짐")
        return 1
    nos = {int(r[0]) for r in final[1:] if r[0].isdigit()}
    ok = nos == set(range(1, len(final)))
    print(f"✅ 최종 {len(final) - 1}행, No 1~{max(nos)} 연속={ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
