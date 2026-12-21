# 검증 기록 (agent-team)

- 검증일: 2026-12-08, 파이썬 3.9.6 (macOS)
- 실행 위치: 저장소 맨 위 폴더. 출력 경로는 표시상 저장소 기준 상대경로로 줄임.

## 실행

명령(README 그대로): `python3 topics/agent-team/run.py`

```
작업 5건을 워커 3명에게 배정 -> topics/agent-team/out/plan.md
증거 게이트: 통과 5건, 반려 뒤 재제작 1건 -> topics/agent-team/out/review.md
워커 결과 파일: topics/agent-team/out/workers/<작업id>/result.md
```

(종료 코드 0. 실제 출력에는 절대경로가 그대로 찍힙니다.)

배정표 내용 확인:

```
| t03 예약 폼 입력 검증 코드 | high   | 5 | worker-a | 5 |
| t02 가격표 페이지 만들기   | normal | 4 | worker-b | 3 |
| t04 사용 안내 문서 초안    | normal | 3 | worker-a | 2 |
| t01 랜딩 페이지 문구 초안  | low    | 2 | worker-c | 2 |
| t05 배포 전 체크리스트     | low    | 2 | worker-b | 1 |
```

증거 게이트 내용 확인: `t03 1차: 반려 (실행 증거가 없음...) → 재제작`, `t03 2차: 통과`, 나머지 4건 1차 통과.

## 테스트

`python3 -m unittest tests.test_topic_agent_team -v` → `Ran 5 tests ... OK`

## 참고

- 커밋된 결과물 사본: `sample/plan.md`, `sample/review.md`, `sample/result.png`
- 실제 모델 명령 경로(`AGENT_TEAM_WORKER_CMD`)는 이번 검증에서 실행하지 않았습니다 — 기본값(모의 실행)으로만 확인. 미확인 항목.
