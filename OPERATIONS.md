# 사람인 크롤러 운영 가이드 (OPERATIONS)

헬스/필라테스/요가/종합스포츠센터/PT샵 채용공고에서 사업자명·담당자·연락처·이메일·업종·근무지주소를
수집해 Google Sheets에 **증분** 저장한다. 매주 금요일 자동 실행.

## 1. 무엇을 수집하나 (검색 범위·키워드·개수)

**검색 = 업종 × 직무키워드 조합.** 5개 업종 × 9개 키워드 = **45개 조합**을 각각 `"업종 키워드"`로
검색한다(예: `헬스장 트레이너`, `헬스장 강사`, … `PT샵 매니저`).
- 업종 5개: `헬스장 · 필라테스 · 요가 · 종합스포츠센터 · PT샵`
- 직무 키워드 9개: `청소미화 · 트레이너 · 강사 · 인포메이션 · 코치 · 재활 · 센터장 · 실장 · 매니저`
  (공고 제목에 그 키워드가 포함된 것만 채택)

**수집 개수:** **조합당 20건** (`config.max_items_per_keyword`) → 최대 45×20 = 회당 900건.
- **이전 수집분 만나면 다음 키워드로**: 검색 중 이미 시트/기록에 있는 공고 URL을 만나면 그 키워드
  검색을 즉시 끝내고 다음 키워드로 넘어간다(최신순 정렬이라 그 뒤는 예전 것). → 매주 **신규만** 빠르게.
- **전체 DB 중복 제거**: 사업자명+근무지주소가 이미 있으면 건너뜀(2차 안전망).
- 전역 테스트 상한: `--limit N` (앞 N건만).

**요청 차단 예방 (rate limit):** 공고 **10건 처리마다**(`pause_every`) **1~3분 무작위 휴식**
(`pause_min_sec`/`pause_max_sec`). 공고·페이지 사이에도 2~5초 지연.
→ 첫 실행은 조합이 많아 시간이 오래 걸릴 수 있다(휴식 포함). 처음엔 `--limit 20` 정도로 시험 권장.
   2회차부터는 '이전 수집분 조기 종료' 덕분에 훨씬 빨라진다.

## 1-A. 🛑 실행 중단 상태 (2026-09-04)

법적 위험이 확인되어 **수집 실행이 차단**돼 있다. 근거와 상세는 프로젝트 폴더 `법적_위험_검토.md`.

요지: 사람인 회원약관 **제23조 3항**이 크롤링을 명시적으로 금지하고(위반 시 제28조 — 계정 해지),
동일 행위로 **잡코리아 v 사람인HR** 손해배상 2.5억 판결이 있으며, 이메일은 **정보통신망법 §50조의2**가
수집 행위 자체를 금지한다. 수집물은 담당자 실명·010 개인 휴대폰·개인 이메일이 결합된 **개인정보**다.

**해제 절차 (법무 검토 후에만):**
```jsonc
// config.json
"legal_ack": {
  "status": "approved",
  "approved_by": "승인한 사람 이름",     // 비워두면 차단 유지
  "approved_at": "YYYY-MM-DD",
  "basis": "법무 검토 결과 요약 또는 검토자"
}
```
- 네 항목이 모두 채워져야 승인으로 본다. 하나라도 비면 차단이다.
- 승인 상태여도 **매 실행마다** 경고를 띄우고 `동의` 타이핑을 받는다. 확인 기록은 `logs/legal_ack.log`.
- **비대화형(무인 자동실행)은 승인 여부와 무관하게 항상 거부**한다 → launchd 주간 자동실행은 쓸 수 없다.
- 차단 시 종료 코드는 **6**이다.

## 2. 시트 구조 (10열, gid 424358704)
`No | 수집일자 | 업종 | 사업자명 | 담당자 | 연락처 | 이메일 | 공고 URL | 비고(공고명) | 근무지주소`
- `진행상태` 열은 제거됨. `비고(공고명)`에는 수집 공고명이 들어간다.
- 헤더는 `sheets.SHEET_HEADER`가 단일 소스이며 실행 시 자동 정합(ensure_header).
- **`이메일`(G열)은 2026-09-03 추가.** '이메일 접수' 공고에만 값이 있고 대부분 빈칸인 것이
  정상이다(사람인은 이메일을 표준 노출하지 않음 — references/saramin-selectors.md 참조).

### 수집 후 정리 — 기존고객·중복 제외 (2026-09-04 추가)

수집은 '피트니스 업종이 아닌 공고'와 '이미 우리 고객인 업체'를 걸러주지 못한다. 수집 뒤 돌린다:

```bash
./.venv/bin/python scripts/exclude_existing.py --dry-run   # 제외 대상 확인
./.venv/bin/python scripts/exclude_existing.py             # 실제 삭제(백업 자동)
```

제외 대상 3종: ①BSW 운영중 가맹점(`customers.status=active`) ②BSW 계약완료 리드
(`leads.stage=won` 또는 `customer_status ∈ 계약확정/입금완료`) ③시트 내 사업자명 중복(먼저 수집된 1건만 유지).

🔴 **매칭은 정규화 후 완전일치만 쓴다.** 부분일치를 쓰면 `옴` 하나로 `다옴필라테스`·`필라테스옴`이
줄줄이 걸린다(실측). 정규화 후 3글자 미만인 이름은 자동 제외하지 않고 목록으로만 보고하니
**그 목록은 사람이 눈으로 확인**할 것(실제로 `(주)밋`이 BSW 계약완료 고객이었다).
BSW는 읽기 전용(GET)으로만 접근하며 키는 BSW 저장소 `.env.local`에서 읽는다.

### 🔴 열 순서를 바꿀 때 (2026-09-03 교훈)
`ensure_header()`는 **1행만** 덮어쓴다. 열을 중간에 추가/삭제하면 헤더만 바뀌고 기존 데이터 행은
옛 순서로 남아 `공고 URL`·`근무지주소` 열이 어긋나고 **중복판정이 조용히 무너진다**(에러 안 남).
반드시 **시트 마이그레이션을 먼저 돌려 데이터 행까지 민 다음** 새 코드를 배포할 것:
```bash
./.venv/bin/python scripts/migrate_sheet_email_column.py --dry-run   # 계획 확인
./.venv/bin/python scripts/migrate_sheet_email_column.py             # 적용(백업 자동)
```
멱등이라 두 번 돌려도 안전하고, 적용 전 시트 전체를 `logs/sheet_backup_*.tsv`로 백업한다.

## 3. 최초 셋업 (1회) — 현재 완료 상태
- [x] venv + 의존성: `python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt`
- [x] 브라우저: `./.venv/bin/playwright install chromium`
- [x] `service_account.json` 배치 + 대상 시트를 서비스계정 이메일에 **편집자 공유**
- [x] `config.json` 준비 (`scripts/config.example.json` 복사본)
- [ ] **최초 수동 로그인 1회**: `./.venv/bin/python scripts/crawl.py --dry-run --limit 1`
      → 크롬에서 사람인 로그인. 세션이 `.pw-profile/`에 저장돼 이후 재사용.

## 4. 실행 방법
```bash
cd ~/.claude/skills/saramin-crawler
./.venv/bin/python scripts/crawl.py            # 실제 수집(전 업종)
./.venv/bin/python scripts/crawl.py --dry-run  # 시트/상태 미기록(시범)
./.venv/bin/python scripts/crawl.py --limit 5  # 앞 5건만(테스트)
```
종료 코드: `0`=정상 · `2`=설정오류 · `3`=세션만료 · `4`=연속실패 중단.

## 5. 주간 자동 실행 (launchd)
```bash
cp com.saramin.crawler.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.saramin.crawler.plist   # 등록(매주 금 10:00)
launchctl start com.saramin.crawler                               # 즉시 1회 실행 테스트
launchctl unload ~/Library/LaunchAgents/com.saramin.crawler.plist # 해제
```
- 요일/시각 변경: plist의 `Weekday`(금=5)/`Hour`/`Minute` 수정 후 unload→load.
- **주의:** 클라우드 불가 — 당신 Mac의 로그인된 브라우저 세션이 필요하므로 로컬 launchd만 가능.
  실행 시각에 Mac이 켜져 있고 로그인 세션이 살아 있어야 한다.

## 6. 세션 만료 대처 (가장 흔한 개입 지점)
무인 실행 중 사람인 세션이 풀리면 → 즉시 안전 종료 + **macOS 알림**("세션 만료 — 재로그인").
- 대처: `./.venv/bin/python scripts/crawl.py` 를 수동 실행 → 브라우저에서 로그인 →
  `state.json` 덕분에 **처리하던 지점부터 이어서** 진행된다.

## 7. 상태 파일
- `state.json` : 처리 완료한 공고 URL(재개용). 처음부터 다시 훑고 싶으면 삭제.
- `failed.json`: 파싱/네트워크 실패 URL + 사유. 다음 실행에서 재시도됨.
- `logs/YYYY-MM-DD.log` : 실행별 수집/스킵/실패 카운트·경고.
- 이 파일들과 `service_account.json`, `.pw-profile/`, `config.json` 은 모두 **git 미추적**.

## 8. 사이트 구조가 바뀌어 수집이 안 될 때
사람인 HTML이 개편되면 파싱 회귀테스트(`tests/test_parse.py`)가 먼저 실패한다.
- 셀렉터는 **`scripts/saramin/page_selectors.py` 의 `SEL` 한 곳**에만 있음 → 값만 교체.
- 실물 확인 도구: `./.venv/bin/python scripts/verify_selectors.py` (검색·로그인 셀렉터),
  `./.venv/bin/python scripts/capture_posting.py` (상세 필드 위치).

## 9. 품질·규칙 (harness)
- 커밋 게이트: `./.venv/bin/pre-commit run --all-files` (ruff·mypy·구조테스트 I1~I10·유닛테스트).
- 규칙 요약은 `AGENTS.md`, 강제 계획은 `HARNESS-PLAN.md` 참고.
- ToS 배려: 저속(공고 간 2~5초)·증분·단일 세션. 병렬 요청 금지.
