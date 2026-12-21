# 검증 기록 (job-hunt)

- 검증일: 2026-12-19, 파이썬 3.9.6 (macOS)
- 실행 위치: 저장소 맨 위 폴더.
- 데이터와 이름(강도윤, 한빛모빌리티, 세온전장, 서울산업과학대학교)은 전부 수업 연습용 가상 값입니다. 공고 원문은 이미 공개된 Wanted 공개 공고 1건입니다.

## 실행

명령(README 그대로): `python3 topics/job-hunt/run.py` (2회 연속 실행 확인)

```
1 수집: 필수 7개 · 우대 10개 요건 표 -> topics/job-hunt/out/requirements.md
2 정리: 요건 매칭 17개 (충족 14 · 부분 1 · 공백 2) · 자소서 491자 (450~500 확인) -> topics/job-hunt/out/jasoseol_ko.md
3 제출: 단문 3문항 188/285/147자 (범위 확인) · 체크리스트 5항목 -> topics/job-hunt/out/form_answers.md
4 면접: 예상 질문 5개 · 공백 경고 2건 -> topics/job-hunt/out/interview_prep.md
5 합격: 오퍼 A 3.75 vs B 2.75 · 2년 누적 13,440만 vs 12,600만 -> topics/job-hunt/out/offer_compare.md
6 달력: VEVENT 3 · VALARM 5 · 최대 74바이트 · VTIMEZONE Asia/Seoul -> topics/job-hunt/out/schedule.ics
```

(종료 코드 0. `out/` 폴더에 같은 결과를 매번 덮어씁니다.)

## 검사 항목

- 수집: 공고의 자격요건 7개·우대사항 10개를 요건 표로 정리.
- 정리: 요건 17개와 경험 사실을 키워드·사실 ID로 매칭하고, 자소서는 Python `len()` 기준 정확히 491자(450~500 범위 통과).
- 제출: 단문 3문항 188 / 285 / 147자(180~200 / 270~300 / 130~150 범위 통과)와 체크리스트 5항목.
- 면접: 예상 질문 5개에 사실 ID를 붙이고, 기능안전(ISO 13849)과 엘리베이터·PIO 현장 연동 공백 경고 표시.
- 합격: 오퍼 A/B 2년 누적 보상 13,440만 vs 12,600만, 주간 통근 9.2시간 vs 3.5시간, 가중 점수 3.75 vs 2.75.
- 달력: `.ics`를 다시 검사해 CRLF, UTF-8 75바이트 이하 줄 접기(최대 74바이트), `VTIMEZONE Asia/Seoul`, `VEVENT` 3개, `VALARM` 5개를 확인.

## 테스트

`python3 -m unittest tests.test_topic_job_hunt -v` → `Ran 10 tests ... OK`

## 참고

- 커밋된 결과물 사본: `sample/requirements.md`, `sample/match.md`, `sample/jasoseol_ko.md`, `sample/form_answers.md`, `sample/submission_checklist.md`, `sample/interview_prep.md`, `sample/offer_compare.md`, `sample/schedule.ics`, `sample/calendar.md`, `sample/steps/` 6장(실제 실행 결과에서 렌더링).
- 네트워크·계정·LLM 호출은 쓰지 않습니다(표준 라이브러리만 사용).
