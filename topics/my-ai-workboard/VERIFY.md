# 검증 기록 (my-ai-workboard)

- 검증일: 2026-12-08, 파이썬 3.9.6 (macOS)
- 실행 위치: 저장소 맨 위 폴더.
- 자산·모델·업무 데이터는 전부 지어낸 가상 값입니다(실제 계정·구독·크레딧·업무 기록이 아님).

## 실행

명령(README 그대로): `python3 topics/my-ai-workboard/run.py`

```
업무판을 만들었습니다: topics/my-ai-workboard/out/board.html
칸별 업무 수: 대기 1 · 진행 1 · 검토 필요 1 · 완료 2
(가상 자료 연습 · 실제 계정·구독·업무 기록이 아닙니다)
```

(종료 코드 0.)

업무판 내용 확인 (`out/board.html`을 브라우저로 렌더링, 스크린샷 `sample/result.png`):

- 가용 자산 표(장비 2대)와 모델·남은 할당량 표(워커 3명)가 먼저 보임.
- 네 칸 구성: 대기 — w05(비용 6, 어떤 워커 남은 할당량으로도 못 함) · 진행 — w04(배정된 것 중 가장 큰 일)
  · 검토 필요 — w03(첫 실행에 문제) · 완료 — w01, w02.
- 페이지가 외부 파일·네트워크 없이 스스로 열림(단일 HTML, 테스트에서 외부 URL 없음을 검사).

## 재사용 확인

배정 규칙은 agent-team 주제의 `assign()`을 파일 경로로 불러와 쓰며, 복제하지 않았습니다.
`tests/test_topic_my_ai_workboard.py`의 `test_reuses_agent_team_assign`가 같은 원본 파일임을 검사합니다.

## 테스트

`python3 -m unittest tests.test_topic_my_ai_workboard -v` → `Ran 6 tests ... OK`
