# 검증 기록 — topics/scheduled-posting

- 검증일: 2026-12-08 14:42 KST (macOS, Apple Silicon)
- 실행 환경: 파이썬 3.9.6, 표준 라이브러리만 사용
- 명령은 저장소 맨 위에서 실행했습니다. `out/` 폴더를 지운 직후의 깨끗한 상태에서 돌렸습니다.

명령: `python3 topics/scheduled-posting/run.py`

```
== 데모: 초안 승인 -> 예약 발행 (로컬 모의 원장, 고정 시각 사용) ==
승인 완료: post-2 (2026-12-08T09:00)
발행됨: post-1 [X] 아침 시장 요약 카드 -> https://example.invalid/posts/post-1
발행됨: post-2 [블로그] 초보자를 위한 자동화 3단계 -> https://example.invalid/posts/post-2
건너뜀: post-3 (예약 시각 미도래 (2026-12-08T18:00))
건너뜀: post-4 (예약 시각 미도래 (2026-12-09T09:00))
발행 달력: topics/scheduled-posting/out/calendar.md
발행 원장: topics/scheduled-posting/out/publish-ledger.jsonl
```

(경로는 저장소 기준 상대경로로 표기했습니다. 실제 출력에는 절대경로가 찍힙니다.)

- exit code: 0
- 생긴 파일: `out/state.json`, `out/calendar.md`, `out/publish-ledger.jsonl`
- 테스트: `python3 -m unittest tests.test_topic_scheduled_posting -v` → Ran 4 tests ... OK
- 전체 테스트: `python3 -m unittest discover -s tests -t .` → Ran 50 tests ... OK
- 커밋된 결과물 사본: `sample/calendar.md`, `sample/publish-ledger.jsonl`
