# 검증 기록 — topics/blog-draft

- 검증일: 2026-12-08 14:42 KST (macOS, Apple Silicon)
- 실행 환경: 파이썬 3.9.6, Pillow 11.3.0. LLM 호출 없음(틀 기반 초안 + 코드 검증)
- 명령은 저장소 맨 위에서 실행했습니다. `out/` 폴더를 지운 직후의 깨끗한 상태에서 돌렸습니다.

명령: `python3 topics/blog-draft/run.py`

```
원문 재료: 숫자 사실 6개 -> topics/blog-draft/out/source-facts.json
  - 10시, 2층, 350명, 40대, 620권, 8시
통과: 지난 토요일 한솔서점이 문을 열었고, 첫날 손님은 350명이었습니다.
통과: 첫날 620권의 책이 팔렸습니다.
통과: 영업 시간은 오전 10시부터 저녁 8시까지입니다.
기각: 주차장은 50대까지 주차할 수 있습니다. -> 원문에 없는 숫자: 50 (원문의 숫자: 10시, 2층, 350명, 40대, 620권, 8시)
통과: 2층에는 아이들이 책을 읽을 수 있는 공간이 있습니다.
검증 결과: 통과 4문장, 기각 1문장 -> topics/blog-draft/out/fact-check.json
블로그 초안: 동네 서점이 문을 열었습니다 -> topics/blog-draft/out/blog-draft.md
미리보기 이미지: topics/blog-draft/out/preview.png (1200x630)
```

(경로는 저장소 기준 상대경로로 표기했습니다. 실제 출력에는 절대경로가 찍힙니다.)

- exit code: 0
- 핵심 확인: 원문에 없는 숫자 "50"이 들어간 문장이 기각되어 초안에 들어가지 않았습니다(터미널 기각 출력 + `out/fact-check.json`의 rejected 목록).
- 테스트: `python3 -m unittest tests.test_topic_blog_draft -v` → Ran 6 tests ... OK
- 커밋된 결과물 사본: `sample/preview.png` (28KB), `sample/blog-draft.md`, `sample/fact-check.json`
