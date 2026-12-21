# 검증 기록 (my-toolbox)

- 검증일: 2026-12-18, 파이썬 3.9 (macOS), git 2.55.0
- 실행 위치: 저장소 맨 위 폴더.
- 데이터와 키(`FAKE-KEY-DEMO-0001`)는 전부 수업 연습용 가상 값입니다.

## 실행

명령(README 그대로): `python3 topics/my-toolbox/run.py` (2회 연속 실행 확인)

```
임시 git 저장소에서 카드 작성 -> 브랜치 -> 병합 완료 (93a00bd)
비밀 검사 차단: FAKE-KEY-DEMO-0001 (커밋 전 차단)
업무판을 만들었습니다: topics/my-toolbox/out/board.html
칸별 카드 수: 대기 1 · 진행 1 · 검토 필요 1 · 완료 2
```

(종료 코드 0. 임시 폴더 git 저장소는 실행 뒤 자동 삭제되며 `out/` 결과물만 덮어씀.)

## 테스트

`python3 -m unittest tests.test_topic_my_toolbox -v` → `Ran 6 tests ... OK`

## 참고

- 커밋된 결과물 사본: `sample/card.md`, `sample/git-log.txt`, `sample/board.html`, `sample/board.png`, `sample/steps/`
- 실제 gitleaks CLI 대신 표준 정규식 검사(`FAKE-KEY-...`)로 동작 원리를 재현합니다.
