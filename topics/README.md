# 수업 주제 13선 + 9부 도구 상자 — 수업에서 같이 만들어 보는 시스템

수강생이 고를 수 있는 수업 주제 13선과 9부 도구 상자(카드 14장)입니다. 각 주제 폴더는 같은 틀로 돼 있습니다:
한 줄 설명 → 실제 시스템 구성도 → 만들어진 결과물(sample/) → 코드 → 홈페이지 → 개념·주의할 점.
작은 버전은 모두 저장소 맨 위 폴더에서 명령 한 줄로 돌아가고, 유료 키·로그인 없이 표준 라이브러리만 씁니다.

전체 요약표: [SUMMARY.md](SUMMARY.md) — 수업 주제 13선과 9부 도구 상자의 제목·한 줄 개요·결과물·필요한 것·난이도·예상 비용을 한 표에 모았습니다.

| 그룹 | 주제 | 폴더 | 작은 버전 실행 |
| --- | --- | --- | --- |
| 취업 | AI 취업 준비 시스템 (공고→자소서→면접→합격→달력) | [job-hunt/](job-hunt/README.md) | `python3 topics/job-hunt/run.py` |
| 콘텐츠 | 매일 뉴스 쇼츠 파이프라인 (수집→검증→대본→영상) | [news-shorts/](news-shorts/README.md) | `python3 topics/news-shorts/run.py` |
| 콘텐츠 | 여러 AI 이미지 생성 + 심판이 1장 선택 | [multi-image-judge/](multi-image-judge/README.md) | `python3 topics/multi-image-judge/run.py` |
| 콘텐츠 | 자료 → 사실 검증 → 블로그 초안 | [blog-draft/](blog-draft/README.md) | `python3 topics/blog-draft/run.py` |
| 콘텐츠 | 긴 영상 → 문장별 컷 편집 + 자막 안전 영역 | [interview-clip/](interview-clip/README.md) | `python3 topics/interview-clip/run.py` |
| 콘텐츠 | 네이버 블로그 자동화 — 페르소나·댓글 게이트·노출·성장 (공개 키트 작은 버전) | [naver-blog-automation/](naver-blog-automation/README.md) | `python3 topics/naver-blog-automation/run.py` |
| 발행 | 승인 기반 예약 발행 + 발행 달력 | [scheduled-posting/](scheduled-posting/README.md) | `python3 topics/scheduled-posting/run.py` |
| AI 팀 | 매니저 AI + 워커 AI 팀 (증거 게이트) | [agent-team/](agent-team/README.md) | `python3 topics/agent-team/run.py` |
| 거래 | 매매 일지 + 아침 보고서 (교육용) | [trading-journal/](trading-journal/README.md) | `python3 topics/trading-journal/run.py` |
| 거래 | 모의 매매 봇 (가상 데이터 연습) | [paper-trading-bot/](paper-trading-bot/README.md) | `python3 topics/paper-trading-bot/run.py` |
| 서비스 | 좌판 사이트 — 좌석 5석 + 대기열 | [craft-stall-queue/](craft-stall-queue/README.md) | `python3 topics/craft-stall-queue/run.py` |
| 서비스 | 영수증 리뷰 초안 (1:1 매칭 + 저장 전 검사) | [receipt-review/](receipt-review/README.md) | `python3 topics/receipt-review/run.py` |
| AI 팀 · 종합 | 나만의 AI 업무판 — 자산·모델·업무 카드·워커 한 화면 | [my-ai-workboard/](my-ai-workboard/README.md) | `python3 topics/my-ai-workboard/run.py` |
| 도구 상자 (9부) | 내 도구 상자 — git 격리·업무 카드·비밀 검사·종 알림 업무판 | [my-toolbox/](my-toolbox/README.md) | `python3 topics/my-toolbox/run.py` |

- 거래 그룹 두 주제는 **소프트웨어 만들기 연습이며 투자 조언이 아닙니다.** 데이터는 전부 가상입니다.
- 테스트: 저장소 맨 위에서 `python3 -m unittest discover -s tests -t . -v`
- 유형별 뼈대 예제(서비스·나만의 앱·자동화·쇼츠)는 [../examples/README.md](../examples/README.md)에 있습니다.
