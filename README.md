# AI로 같이 만들기 (ai-build-together)

AI 도구로 "내가 만들고 싶은 것 하나"를 같이 만들어 보는 1:1 수업의 강의자료와 예제 모음입니다. 전부 공개입니다.
수업은 구조도(시스템 블록도)부터 시작합니다 — 무엇이 어디서 어디로 흐르는지 그림으로 보고, 그 그림을 코드로 옮겨 갑니다.

공개 사이트: **https://hwanginhyeok.github.io/ai-build-together/** — 같은 자료를 브라우저에서 편하게 봅니다(GitHub Pages, `docs/` 폴더).

| Path | What |
| --- | --- |
| `lecture/ai-build-together-lecture.html` | **강의 때 여는 단일 파일** — 오프라인 동작(이미지·스타일·스크립트 포함), 전체 슬라이드 + 주제별 13칸 요약표 + 출처 부록 (`tools/build_lecture.py`로 생성) |
| `slides/` | 위 단일 파일의 원천: 개념·주제 설명 슬라이드(`slides/index.html`) · 발표자 노트(`slides/notes.md`) · 원본 출처 이미지(`slides/img/original/`) |
| `topics/` | 위 단일 파일의 원천: 수업 주제 13선 + 9부 도구 상자 — 실제 시스템 구성도 + 13칸 요약표 + 작은 버전(명령 한 줄로 실행) + 결과물 (`topics/README.md`부터) |
| `examples/` | 위 단일 파일의 원천: 유형별 기본 예제 (서비스 · 나만의 앱 · 자동화 · 쇼츠) (`examples/README.md`부터) |
| `sources/` | 위 단일 파일의 원천: 슬라이드에 쓴 숫자·사실·플랫폼 약관의 출처 목록 (URL, 열람일) |
| `tests/` | 각 예제·주제·정적 사이트·단일 강의 파일의 자동화된 테스트 |

빠르게 시작하기:

```bash
python3 -m unittest discover -s tests -t .   # 테스트 전체
python3 tools/build_lecture.py               # 단일 강의 파일 다시 만들기
python3 topics/agent-team/run.py             # 주제 하나를 명령 한 줄로 실행
```

## 사이트 다시 만들기

사이트는 `docs/` 폴더의 정적 파일입니다(GitHub Pages가 이 폴더를 서빙). 내용을 고친 뒤 다시 만듭니다:

```bash
python3 tools/build_site.py
```

- 표준 라이브러리만 씁니다(Python 3.9+). 두 번 돌려도 같은 결과가 나옵니다.
- 그림(Mermaid)은 `docs/assets/mermaid.min.js`에 저장된 파일로 그려서, 교실에서 인터넷 없이도 보입니다.
- `docs/`가 소스와 어긋나면 `python3 -m unittest discover -s tests -t .`가 실패합니다.
- 출처: `docs/assets/THIRD_PARTY.md`(Mermaid 버전·라이선스·체크섬).

주제 폴더의 작은 버전은 유료 키·로그인 없이 표준 라이브러리만으로 돌아가고, 결과물은 각 폴더의
`sample/`에 결과 사본으로 들어 있습니다. 새 주제 **네이버 블로그 자동화**(`topics/naver-blog-automation/`)는
공개 키트 [hwanginhyeok/naver-blog-automation](https://github.com/hwanginhyeok/naver-blog-automation) v0.2의
핵심 게이트(페르소나·댓글 승인·노출·성장)를 오프라인으로 연습하는 작은 버전입니다.
거래 주제는 소프트웨어 만들기 연습이며 투자 조언이 아닙니다.

## 주제 카드 추가하기

수업 주제 카드의 원천은 `topics/class-cards.json`과 각 주제 `README.md`의 프로젝트 요약표(`제목`, `한 줄 개요`)입니다.
새 주제를 추가하거나 제목·한 줄 개요·카드 그림을 바꿀 때는 builder-hwang을 손으로 고치지 않고 내보내기 도구로 맞춥니다:

1. 주제 폴더와 `README.md`(프로젝트 요약표 포함)를 만들고, `topics/README.md`·`topics/SUMMARY.md`·`tools/build_site.py`의 주제 목록에 더합니다.
2. `topics/class-cards.json`의 `order`와 `cards`에 주제를 더합니다(`source_image`는 저장소 안 PNG, `image_alt`는 한국어 설명).
3. 저장소 맨 위에서 내보내기를 실행합니다:

```bash
python3 tools/export_class_topics.py --manifest topics/manifest.json --builder-root ../builder-hwang
```

`topics/manifest.json`을 쓰고, `--builder-root`를 주면 그 안의 `src/data/lesson-topics.ts`·`src/data/lesson-topics.manifest.json`과
`public/media/class/topics/<slug>.png`만 갱신합니다.

## 만든 사람

황인혁 — [포트폴리오](https://hwanginhyeok.github.io/portfolio/) · [YouTube](https://www.youtube.com/@BE_ANALOGUE) · [Instagram](https://www.instagram.com/hwang.inhyeok/)
