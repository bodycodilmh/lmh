"""Google Sheets 연동 — 사용자 시트 레이아웃에 맞춰 append + 중복키 로드.

시트 레이아웃(사용자 기존 시트 + '근무지주소' 열 추가): SHEET_HEADER 참조.
  No·수집일자·업종·사업자명·담당자·연락처·이메일·공고URL·비고(공고명)·근무지주소

⚠️ '이메일'은 2026-09-03에 연락처와 공고 URL 사이로 삽입됐다. ensure_header()가 1행을
   덮어쓰므로, 열 순서를 바꿀 때는 시트의 기존 데이터 행도 함께 밀어야 한다
   (scripts/migrate_sheet_email_column.py 참조). 순서만 바꾸면 기존 행의
   공고 URL·근무지주소 열이 어긋나 중복판정이 무너진다.

harness:
- 중복키는 코어 normalize.dedup_key 재사용(I1).
- SHEET_HEADER ↔ record_to_sheet_row 길이 정합을 I3(구조 테스트)가 강제.
"""

from __future__ import annotations

from google.oauth2.service_account import Credentials
import gspread

from saramin.model import PostingRecord
from saramin.normalize import dedup_key

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# 사용자 시트의 확정 헤더(진행상태 제거, 비고=공고명). 순서를 임의 변경 금지.
SHEET_HEADER = [
    "No",
    "수집일자",
    "업종",
    "사업자명",
    "담당자",
    "연락처",
    "이메일",
    "공고 URL",
    "비고(공고명)",
    "근무지주소",
]
# 중복키/URL 계산에 쓰는 열 인덱스(0-base).
_COL_BUSINESS = SHEET_HEADER.index("사업자명")
_COL_ADDRESS = SHEET_HEADER.index("근무지주소")
_COL_URL = SHEET_HEADER.index("공고 URL")


def record_to_sheet_row(record: PostingRecord, no: int) -> list[str]:
    """PostingRecord → 시트 1행(SHEET_HEADER 순서)."""
    return [
        str(no),  # No
        record.collected_at,  # 수집일자
        record.industry,  # 업종
        record.business_name,  # 사업자명
        record.manager,  # 담당자
        record.contact,  # 연락처
        record.email,  # 이메일
        record.url,  # 공고 URL
        record.posting_title,  # 비고(공고명)
        record.work_address,  # 근무지주소
    ]


def row_dedup_key(row: list[str]) -> str:
    """시트 한 행에서 (사업자명|주소) 중복키. 코어 dedup_key 재사용."""
    business = row[_COL_BUSINESS] if len(row) > _COL_BUSINESS else ""
    address = row[_COL_ADDRESS] if len(row) > _COL_ADDRESS else ""
    return dedup_key(PostingRecord(business_name=business, work_address=address))


def open_sheet(config):
    """서비스계정 인증 → 대상 워크시트 반환."""
    creds = Credentials.from_service_account_file(config.service_account_path, scopes=SCOPES)
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(config.sheet_id)
    try:
        ws = sh.get_worksheet_by_id(config.sheet_gid)
    except Exception:
        ws = sh.sheet1
    return ws


def ensure_header(ws) -> bool:
    """1행 헤더가 SHEET_HEADER와 다르면 전체를 SHEET_HEADER로 맞춘다(자기수정). 변경 시 True."""
    if ws.row_values(1) == SHEET_HEADER:
        return False
    ws.update(range_name="A1", values=[SHEET_HEADER])
    return True


def load_existing_keys(ws) -> set:
    """시트 전체에서 (사업자명|주소) dedup_key 집합 로드(중복 판정 캐시)."""
    rows = ws.get_all_values()
    keys = set()
    for row in rows[1:]:  # 헤더 제외
        if len(row) > _COL_BUSINESS and (row[_COL_BUSINESS].strip() or ""):
            keys.add(row_dedup_key(row))
    return keys


def load_existing_urls(ws) -> set:
    """시트의 '공고 URL' 열에서 이미 수집한 URL 집합(검색 조기종료용)."""
    rows = ws.get_all_values()
    urls = set()
    for row in rows[1:]:
        if len(row) > _COL_URL and row[_COL_URL].strip():
            urls.add(row[_COL_URL].strip())
    return urls


def next_no(ws) -> int:
    """다음 No 값(헤더 1행 가정 → 전체행수가 곧 다음 순번)."""
    return len(ws.get_all_values())


def append_records(ws, records: list[PostingRecord], start_no: int) -> int:
    """여러 공고를 배치 append(API 쿼터 절약). 추가한 행 수 반환."""
    rows = [record_to_sheet_row(r, start_no + i) for i, r in enumerate(records)]
    if rows:
        ws.append_rows(rows, value_input_option="USER_ENTERED")
    return len(rows)
