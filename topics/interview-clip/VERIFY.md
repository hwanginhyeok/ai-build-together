# 검증 기록 — topics/interview-clip

- 검증일: 2026-12-08 14:42 KST (macOS, Apple Silicon)
- 실행 환경: 파이썬 3.9.6, Pillow 11.3.0, ffmpeg 9.0.2 (이 빌드에는 drawtext 필터가 없어 자막은 Pillow 레이어 + overlay 필터로 굽습니다)
- 명령은 저장소 맨 위에서 실행했습니다. `out/` 폴더를 지운 직후의 깨끗한 상태에서 돌렸습니다.

명령: `python3 topics/interview-clip/run.py`

```
SRT: 문장 4개, 안전 영역 상하 285px, 자막 y=1290 (50px 글꼴)
샘플 긴 영상: topics/interview-clip/out/source.mp4 (1920x1080, 8초, 테스트 패턴 + 소리)
클립 01: 0.5~2.0초, 1.5초, "안녕하세요, 오늘은 동네 책방을 찾아갔습니다." -> topics/interview-clip/out/clips/clip-01.mp4
클립 02: 2.0~4.0초, 2.0초, "책방 주인은 삼십 년 동안 이 자리를 지켰습니다." -> topics/interview-clip/out/clips/clip-02.mp4
클립 03: 4.0~6.0초, 2.0초, "손님이 가장 좋아하는 건 책 사이 골목이라고 합니다." -> topics/interview-clip/out/clips/clip-03.mp4
클립 04: 6.0~7.5초, 1.5초, "마지막으로 문 앞 벤치에 앉아 이야기를 마쳤습니다." -> topics/interview-clip/out/clips/clip-04.mp4
완성: 클립 4개, 합계 7.0초 -> topics/interview-clip/out/clips
```

(경로는 저장소 기준 상대경로로 표기했습니다. 실제 출력에는 절대경로가 찍힙니다.)

- exit code: 0
- 영상 확인 (ffprobe): `out/clips/clip-01.mp4` → width=1080, height=1920, duration=1.500000 / clip-04 → duration=1.500000 (파일 크기 각 412KB~564KB, 모두 1MB 미만)
- 테스트: `python3 -m unittest tests.test_topic_interview_clip -v` → Ran 4 tests ... OK
- 커밋된 결과물 사본: `sample/clip-01.mp4` (412KB), `sample/clip-01-frame.png` (212KB)
