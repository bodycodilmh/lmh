# Step 07: 견고성 (세션만료 감지·백오프·로깅)

## 목표
무인 실행 중 발생하는 실패를 안전하게 처리한다: 세션 만료 감지·알림, 백오프, 구조화 로깅.

## Input
- `../step-06-순회재개/output/` (crawl.py 순회)
- `../step-01-셋업로그인/output/` (`session.is_logged_in` 재사용)

## Output (→ `output/`)
- crawl.py 보강(감지/백오프/로깅 훅)
- `logs/` 규약
- 검증: 세션 강제 만료 시 즉시 일시정지+알림+state 저장, 429 모의 시 백오프 동작

## 작업 지시사항
1. **세션 만료 감지:** 순회 중 로그인 페이지 리다이렉트/차단 감지 시(→ `session.is_logged_in` **재사용**)
   즉시 `state.json` 저장 → macOS 알림(`osascript display notification`) + 로그 → 안전 종료.
   (다음 재실행 때 수동 로그인 후 이어서)
2. **백오프:** 429/비정상 응답 시 지수 백오프, 연속 실패 임계 초과 시 중단.
3. **로깅:** `logs/YYYY-MM-DD.log`에 수집/스킵/실패 카운트 + 주요 이벤트. 샘플 레코드 주기적 로깅(품질 감시).

## 기술적 제약
- 세션 판정은 **step-01 session.py 재사용**(복붙 금지).
- 알림은 macOS 기본(osascript), 외부 의존 없음.
