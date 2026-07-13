"""saramin-crawler 코어 패키지.

순수 로직(브라우저/네트워크 비의존) 모듈 모음.
- model:     PostingRecord 데이터 계약
- normalize: norm / dedup_key (중복 판정 유일 소스)
- jobfilter: 공고명 직무 필터
- config:    설정 로드 + 스키마 검증
"""
