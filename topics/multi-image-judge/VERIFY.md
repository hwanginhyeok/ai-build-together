# 검증 기록 — topics/multi-image-judge

- 검증일: 2026-12-08 14:42 KST (macOS, Apple Silicon)
- 실행 환경: 파이썬 3.9.6, Pillow 11.3.0. API 키 없이 실행(규칙 기반 심판)
- 명령은 저장소 맨 위에서 실행했습니다. `out/` 폴더를 지운 직후의 깨끗한 상태에서 돌렸습니다.

명령: `python3 topics/multi-image-judge/run.py`

```
후보 생성: 4장을 코드로 만들었습니다 -> topics/multi-image-judge/out/candidates
심판: 규칙 기반 점수표로 채점합니다 (실제 모델을 쓰려면 OPENAI_API_KEY와 MULTI_JUDGE_MODEL 환경변수를 넣으세요)
점수표:
  - candidate-1.png total=10.0 scores={'resolution': 10.0, 'contrast': 10.0, 'text_safety': 10.0}
  - candidate-4.png total=8.5 scores={'resolution': 5.0, 'contrast': 10.0, 'text_safety': 10.0}
  - candidate-3.png total=8.2 scores={'resolution': 10.0, 'contrast': 10.0, 'text_safety': 5.5}
  - candidate-2.png total=7.0 scores={'resolution': 10.0, 'contrast': 0.0, 'text_safety': 10.0}
1등: candidate-1.png -> topics/multi-image-judge/out/winner.png
후보 한눈에 보기: topics/multi-image-judge/out/overview.png
영수증: topics/multi-image-judge/out/receipt.json
```

(경로는 저장소 기준 상대경로로 표기했습니다. 실제 출력에는 절대경로가 찍힙니다.)

- exit code: 0
- 판정 확인: 정상 카드(candidate-1)가 10.0으로 1등, 흐린 글자(candidate-2) 대비 0점, 화면 밖으로 넘친 글자(candidate-3) 텍스트 안전 5.5, 작은 해상도(candidate-4) 해상도 5점 — 의도한 순서대로 나왔습니다.
- 실제 모델 경로는 이번 검증에서 실행하지 않았습니다(키 없음, 미확인). 환경변수를 넣으면 비전 모델에게 점수를 묻고 실패 시 규칙 심판으로 되돌아옵니다.
- 테스트: `python3 -m unittest tests.test_topic_multi_image_judge -v` → Ran 5 tests ... OK
- 커밋된 결과물 사본: `sample/overview.png` (68KB), `sample/receipt.json`
