#!/bin/bash
# 주간 자동 실행 래퍼 — launchd가 이 스크립트를 호출한다.
# 프로젝트 루트로 이동 → venv 파이썬으로 크롤 → 로그 파일로 리다이렉트.
set -u
cd "$(dirname "$0")" || exit 1
mkdir -p logs
STAMP="$(date +%F)"
echo "===== 실행 시작 $(date) =====" >> "logs/run-${STAMP}.log"
./.venv/bin/python scripts/crawl.py --config config.json >> "logs/run-${STAMP}.log" 2>&1
CODE=$?
echo "===== 종료 코드 ${CODE} ($(date)) =====" >> "logs/run-${STAMP}.log"
exit $CODE
