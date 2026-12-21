# 검증 기록 (receipt-review)

- 검증일: 2026-12-08, 파이썬 3.9.6 (macOS)
- 실행 위치: 저장소 맨 위 폴더. 출력 경로는 표시상 저장소 기준 상대경로로 줄임.
- 영수증·사진 목록은 전부 지어낸 값입니다(실제 블로그·업로드와 연결되지 않는 모의 실행).

## 실행

명령(README 그대로): `python3 topics/receipt-review/run.py`

```
메뉴 4건 중 사진 연결 4건 -> topics/receipt-review/out/review_draft.md
저장 전 검사: 통과 -> topics/receipt-review/out/checklist.md
```

(종료 코드 0. 실제 출력에는 절대경로가 그대로 찍힙니다.)

검사 목록 내용 확인 (`out/checklist.md`):

```
- [x] 메뉴-사진 1:1 연결 — 메뉴 4건 모두 연결
- [x] 메뉴 역할 사진 남는 것 없음 — 모두 연결됨
- [x] 영수증 합계 = 메뉴 합 — 52,000원 = 52,000원
- [x] 초안의 사진 번호가 목록에 있음 — 모두 유효

**결과: 통과 — 저장 가능**
```

실패 경로도 확인: 테스트에서 사진 5번을 빼고 실행 → "메뉴-사진 1:1 연결" 항목이 실패하고 전체 결과가
"중단"(종료 코드 1)으로 바뀜 — `tests/test_topic_receipt_review.py`의 `test_missing_photo_fails_the_gate`.

## 테스트

`python3 -m unittest tests.test_topic_receipt_review -v` → `Ran 6 tests ... OK`
