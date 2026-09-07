"""saramin-crawler 엔트리 — 전체 순회 오케스트레이션.

흐름: config → 로그인 → (시트 중복키 + 체크포인트 로드) → 업종 검색·필터
      → 공고 상세 파싱 → dedup 게이트 → 시트 append → 체크포인트 저장.
견고성(step-07): 세션 만료 감지→알림·안전종료, 연속 실패 백오프, 로그 파일.

실행:
  python scripts/crawl.py                      # 실제 수집
  python scripts/crawl.py --dry-run            # 시트/상태 미기록(시범)
  python scripts/crawl.py --limit 5            # 앞 5건만(테스트)
"""

from __future__ import annotations

import argparse
import datetime
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from playwright.sync_api import Error as PlaywrightError  # noqa: E402

from saramin import legal, notify, pipeline, search, session, sheets, state  # noqa: E402
from saramin.config import ConfigError, load_config  # noqa: E402
from saramin.errors import AbortCrawlError, SessionExpiredError  # noqa: E402
from saramin.logutil import get_logger  # noqa: E402
from saramin.posting import parse_posting  # noqa: E402

STATE_PATH = "state.json"
FAILED_PATH = "failed.json"
MAX_CONSECUTIVE_FAILURES = 10  # 이 이상 연속 실패면 중단
BACKOFF_CAP_SEC = 60


def run(config, page, ws, *, dry_run: bool, limit: int | None, logger, pause: bool = True) -> dict:
    today = datetime.date.today().isoformat()
    seen = sheets.load_existing_keys(ws)
    processed = state.load_processed(STATE_PATH)
    failed = state.load_failed(FAILED_PATH)
    no = [sheets.next_no(ws)]  # 리스트로 감싸 콜백 클로저에서 증가

    known_urls = set(processed) | sheets.load_existing_urls(ws)  # 이전 수집분(검색에서 스킵)
    logger.info(f"시작: 기존 중복키 {len(seen)}개, 이전 URL {len(known_urls)}개")

    handled = [0]  # 전체 누적 처리 건수(휴식 타이밍용)

    def parse(item):
        record = parse_posting(page, item)
        if session.looks_logged_out(page):  # 세션 만료 감지
            raise SessionExpiredError()
        return record

    def on_admit(record):
        if dry_run:
            print(
                f"  [dry] {record.business_name} | 담당자:{record.manager or '-'} "
                f"| {record.contact or '-'} | {record.work_address}"
            )
        else:
            sheets.append_records(ws, [record], no[0])
            no[0] += 1

    def on_checkpoint(processed_set, failed_list):
        if not dry_run:
            state.save_processed(STATE_PATH, processed_set)
            state.save_failed(FAILED_PATH, failed_list)

    def on_failure(consecutive):
        logger.warning(f"연속 실패 {consecutive}회")
        if consecutive >= MAX_CONSECUTIVE_FAILURES:
            raise AbortCrawlError(f"연속 실패 {consecutive}회 — 중단")
        time.sleep(min(2**consecutive, BACKOFF_CAP_SEC))  # 지수 백오프

    def on_progress(_n):
        handled[0] += 1  # 조합에 걸쳐 전역 카운트
        if pause and config.pause_every > 0 and handled[0] % config.pause_every == 0:
            secs = random.uniform(config.pause_min_sec, config.pause_max_sec)
            logger.info(f"{handled[0]}건 처리 — {secs:.0f}초 휴식")
            time.sleep(secs)

    total = {"수집": 0, "중복스킵": 0, "재개스킵": 0, "실패": 0}
    page_obj = page.context.pages[0] if page.context.pages else page

    # 조합별로 검색 → 즉시 파싱·저장 → 다음 조합 (검색만 계속하지 않도록 교차 실행)
    for industry in config.industries:
        for keyword in config.job_keywords:
            found = search.search_combo(page_obj, industry, keyword, config, known_urls)
            logger.info(f"{industry} × {keyword}: {len(found)}건 → 파싱")
            part = pipeline.process_items(
                found,
                parse=parse,
                seen=seen,
                processed=processed,
                failed=failed,
                today=today,
                on_admit=on_admit,
                on_checkpoint=on_checkpoint,
                fatal_exceptions=(SessionExpiredError,),
                on_failure=on_failure,
                on_progress=on_progress,
            )
            for k in total:
                total[k] += part[k]
            if limit is not None and total["수집"] >= limit:
                logger.info(f"수집 상한({limit}) 도달 — 종료")
                return total
    return total


def main() -> int:
    parser = argparse.ArgumentParser(description="saramin-crawler")
    parser.add_argument("--config", default="config.json", help="설정 파일 경로")
    parser.add_argument("--dry-run", action="store_true", help="시트/상태 미기록(시범)")
    parser.add_argument("--limit", type=int, default=None, help="처리할 공고 수 상한(테스트)")
    parser.add_argument(
        "--no-pause", action="store_true", help="10건마다 긴 휴식 생략(빠른 테스트)"
    )
    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except ConfigError as e:
        print(f"❌ 설정 오류:\n{e}", file=sys.stderr)
        print("🔧 scripts/config.example.json 을 복사해 config.json 을 만드세요.", file=sys.stderr)
        return 2

    # ★ 법적 승인 관문 — 브라우저를 띄우기 전에 통과해야 한다(saramin/legal.py 단일 소스).
    try:
        legal.require_acknowledgement(config.legal_ack, ROOT)
    except (legal.SkillSuspendedError, legal.AcknowledgementDeclinedError) as e:
        print(f"\n중단: {e}", file=sys.stderr)
        return 6

    logger = get_logger()
    pw, context = session.launch(config)
    try:
        page = context.pages[0] if context.pages else context.new_page()
        session.wait_for_login(page)
        ws = sheets.open_sheet(config)
        if not args.dry_run:
            sheets.ensure_header(ws)
        stats = run(
            config,
            page,
            ws,
            dry_run=args.dry_run,
            limit=args.limit,
            logger=logger,
            pause=not args.no_pause,
        )
        logger.info(f"완료: {stats}")
        print(f"✅ 완료: {stats}")
    except SessionExpiredError:
        logger.error("세션 만료로 중단")
        notify.notify("사람인 크롤러", "세션 만료 — 재로그인 후 다시 실행하세요")
        print("⚠️ 세션 만료로 중단. 재실행 후 브라우저에서 로그인하세요.")
        return 3
    except AbortCrawlError as e:
        logger.error(f"중단: {e}")
        notify.notify("사람인 크롤러", f"연속 실패로 중단: {e}")
        print(f"⚠️ {e}")
        return 4
    except PlaywrightError as e:
        # 브라우저 창을 닫았거나 페이지가 사라짐 → 트레이스백 없이 안전 종료
        logger.error(f"브라우저 종료/오류: {type(e).__name__}")
        print("⚠️ 브라우저가 닫혔습니다. 창을 열어둔 채 다시 실행하세요.")
        return 5
    finally:
        session.close(pw, context)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
