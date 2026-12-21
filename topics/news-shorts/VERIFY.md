# 검증 기록 — topics/news-shorts

- 검증일: 2026-12-08 14:42 KST (macOS, Apple Silicon)
- 실행 환경: 파이썬 3.9.6, Pillow 11.3.0, ffmpeg 9.0.2
- 명령은 저장소 맨 위에서 실행했습니다. `out/` 폴더를 지운 직후의 깨끗한 상태에서 돌렸습니다.

명령: `python3 topics/news-shorts/run.py`

```
수집: 기사 3개 (festival-a.txt, festival-b.txt, town-c.txt)
교차검증: 두 곳 이상 일치한 숫자 3개 -> topics/news-shorts/out/facts.json
  - 9일 (3곳: festival-a.txt, festival-b.txt, town-c.txt)
  - 3억 (2곳: festival-a.txt, festival-b.txt)
  - 12,000명 (2곳: festival-a.txt, festival-b.txt)
대본: 5줄 -> topics/news-shorts/out/script.txt
대본 게이트: 모든 숫자가 확인된 사실과 일치합니다.
카드: 5장 완성 (1080x1920, 안전 영역 상하 285px)
음성: 건너뜀 (NEWSHORTS_TTS=edge NEWSHORTS_TTS_VOICE=이름 으로 넣을 수 있습니다)
영상 초안 완성: topics/news-shorts/out/news-short.mp4 (5장면, 총 15.0초)
```

(경로는 저장소 기준 상대경로로 표기했습니다. 실제 출력에는 절대경로가 찍힙니다.)

- exit code: 0
- 영상 확인 (ffprobe): `out/news-short.mp4` → width=1080, height=1920, duration=15.000000
- 생긴 파일: `out/facts.json`, `out/script.txt`, `out/card-01..05.png`, `out/cards.txt`, `out/news-short.mp4`
- 테스트: `python3 -m unittest tests.test_topic_news_shorts -v` → Ran 4 tests ... OK
- 커밋된 결과물 사본: `sample/frame.png`, `sample/news-short.mp4` (92KB), `sample/facts.json`
