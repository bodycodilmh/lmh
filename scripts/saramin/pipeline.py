"""순회 결정 로직(순수) — 브라우저/시트 I/O는 콜백으로 주입해 테스트 가능하게.

harness I7: 시트 기록(on_admit)은 dedup 게이트 admit()을 통과한 레코드에만 호출된다.
이 파일은 playwright/gspread 를 import하지 않는다(결정 로직만).
"""

from __future__ import annotations

from saramin.dedup_gate import admit


def process_items(
    items,
    *,
    parse,
    seen: set,
    processed: set,
    failed: list,
    today: str,
    on_admit,
    on_checkpoint,
    fatal_exceptions: tuple = (),
    on_failure=None,
    on_progress=None,
) -> dict:
    """공고 목록을 순회하며 재개스킵/파싱/검증/중복게이트/기록을 처리하고 통계 반환.

    parse(item) -> PostingRecord (예외 가능)
    on_admit(record): 중복 아닌 유효 레코드 처리(실기록 또는 dry 출력)
    on_checkpoint(processed, failed): 각 공고 처리 후 상태 저장(또는 no-op)
    fatal_exceptions: parse 가 이 예외를 던지면 체크포인트 후 즉시 재발생(세션 만료 등).
    on_failure(consecutive): 실패마다 연속 실패 횟수로 호출(백오프/중단 결정 — 예외로 중단 가능).
    on_progress(handled): 재개스킵을 제외하고 실제 처리한 누적 건수로 매건 호출(주기적 휴식용).
    """
    stats = {"수집": 0, "중복스킵": 0, "재개스킵": 0, "실패": 0}
    consecutive = 0
    handled = 0
    for item in items:
        url = item.get("url", "")
        if url in processed:
            stats["재개스킵"] += 1
            continue

        record = None
        failure = False
        try:
            record = parse(item)
        except fatal_exceptions:
            on_checkpoint(processed, failed)
            raise
        except Exception as e:  # noqa: BLE001
            failed.append({"url": url, "reason": type(e).__name__})
            failure = True

        if record is not None:
            record.collected_at = today
            if not record.is_valid():
                failed.append({"url": url, "reason": "필수필드누락:" + ",".join(record.errors())})
                failure = True
            elif not admit(record, seen):  # ★ I7: 기록 전 dedup 게이트
                stats["중복스킵"] += 1
            else:
                on_admit(record)
                stats["수집"] += 1

        if failure:
            stats["실패"] += 1
            consecutive += 1
        else:
            consecutive = 0

        processed.add(url)
        on_checkpoint(processed, failed)
        handled += 1
        if on_progress is not None:
            on_progress(handled)  # 주기적 휴식(예: 10건마다 1~3분)
        if failure and on_failure is not None:
            on_failure(consecutive)  # 백오프/중단(예외로 순회 중단 가능)
    return stats
