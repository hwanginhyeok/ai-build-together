# 주제 13. 네이버 블로그 자동화 (naver-blog-automation)

공개 키트 **네이버 블로그 자동화(naver-blog-automation v0.2)**의 구조를 수업에서 직접 돌려 볼 수 있게 줄인
**작은 오프라인 버전**입니다. 실제 네이버에 접속하지 않고(네트워크·키·실제 브라우저 없음) 공개 키트의 핵심
게이트 — 페르소나 추출, 댓글 분류·답글 승인·상한, 검색 노출 순위, 성장 리포트 — 를 같은 규칙으로 연습합니다.
공개 키트 원본: [hwanginhyeok/naver-blog-automation](https://github.com/hwanginhyeok/naver-blog-automation).

## 프로젝트 요약표

| 칸 | 내용 |
| --- | --- |
| 제목 | 네이버 블로그 자동화 |
| 한 줄 개요 | 블로그 글감·댓글·검색 결과·성장 지표를 작은 오프라인 데모로 넣으면 공개 키트의 승인 게이트와 상한 규칙대로 판정 결과를 만듭니다. |
| 설명 | 공개 키트 v0.2는 19개 블록으로 소스 수집 → 토픽 선별 → 페르소나 → 초안(LLM) → 검증·계산기 → 표지 이미지 → 사람 승인(digest) → SmartEditor 블록 조판 → 발행(기본 비공개, 글당 한 번) → 결과 되읽기까지 잇습니다. 이 작은 버전은 실제 네이버·LLM 호출 없이 같은 규칙의 핵심 게이트만 표준 라이브러리와 Pillow로 재현해, 결정론적 페르소나 추출, 댓글 분류·답글 승인·상한, 검색 노출 순위, 성장 리포트를 만듭니다. 발행과 댓글 게시는 승인 digest가 정확히 맞고 상한 안일 때만 한 번 허용하며, 결과를 모르는 unknown 시도도 상한에 셉니다. |
| 이런 분께 | ① 블로그 운영을 반복 작업에서 구조로 바꾸고 싶은 1인 운영자 ② 승인·상한·1회 발행 같은 안전 장치를 직접 만들어 보고 싶은 분 ③ 공개 키트의 구조를 수업에서 먼저 연습해 보고 싶은 분 |
| 결과물 | 페르소나 프로필(persona.json), 댓글 게이트 결과(comment-gate.json), 검색 노출 결과(exposure.json), 성장 리포트(growth.md), 실행 요약(naver-blog-automation.md), 미리보기 이미지(preview.png), 단계별 그림(steps/) |
| 필요한 것 | 필수 — 노트북(Windows 또는 macOS)과 충전기 · 쓸 블로그 글감과 댓글·검색어 예시(연습은 가상 데모 데이터) · 수업 중 AI 도구는 강의용 계정으로 진행합니다(별도 구독 없이 시작) · 필요한 도구 설치는 수업에서 같이 합니다 · 선택 — 수업 뒤 혼자 이어가려면 본인 AI 구독 하나 · 실제 공개 키트를 운영할 본인 블로그와 전용 Chrome 프로필 · GitHub 계정(없으면 수업에서 같이 만듭니다) |
| 예상 비용 | 수업 당일 추가 비용 0원(AI 도구는 강의용 계정으로 진행). 수업 뒤 혼자 이어가려면 AI 구독 월 $20 안팎. |
| 난이도 | 초급 — 파이썬과 JSON 파일을 읽을 줄 알면 되고, 모든 게이트가 표준 라이브러리 함수로 읽히게 짜여 있습니다. |
| 3시간 범위 | 연습 예제로 페르소나·댓글 게이트·노출·성장 리포트를 한 번 돌려 본 뒤, 구매자의 글감·댓글·검색어 예시로 같은 산출물 한 세트를 만듭니다. 완성 기준: 승인 digest와 상한을 통과한 답글만 게시로 남고 검색 노출 순위·성장 리포트가 내 컴퓨터에 남는다. 수업이 끝나기 전에 결과물을 구매자 본인의 git 저장소에 올리고, 강의용 계정은 로그아웃합니다. |
| 그다음 단계 | 본인 AI 구독을 하나 만들고, 수업에서 올려 둔 git 저장소를 받아 그대로 이어서 만듭니다. 그 뒤 공개 키트(naver-blog-automation)를 본인 블로그 전용 Chrome 프로필에서 `--rehearse`로 먼저 확인하고, 실제 LLM 초안과 발행 결과 되읽기를 연결합니다. |
| 배우는 개념 | 결정론적 페르소나 추출, 댓글 분류와 승인 digest, 일일 상한과 최소 간격(once-only·unknown), 검색 노출 순위 파싱, 성장 스냅샷·리포트, Fail-Closed 발행 |
| 주의할 점 | 이 저장소의 작은 버전은 네트워크·계정 없이 도는 연습용입니다. 공개 키트는 2026-12-22 Oracle A1에서 비공개 비텍스트 블록(소제목·인용·구분선·표·이미지+캡션) 발행·되읽기와 실제 댓글 수집·게시·검증을 확인했지만 공개 발행과 성장/페르소나 라이브 LLM은 미검증입니다. 자동 팔로우·대량 댓글은 없고, 댓글 답글은 사람 승인과 상한(하루 10건·최소 5분·대기 50건)을 거쳐야 합니다. 발행 기본값은 비공개이고 글당 한 번만 시도하며 자동 재시도하지 않습니다. 실제 발행은 전용 Chrome 프로필(CDP)을 쓰며 플랫폼 약관과 위험은 사용자 책임입니다. 비밀값·쿠키·브라우저 프로필·실제 블로그 아이디는 저장소에 넣지 않습니다. |
| 구성도·예시 | 실제 시스템 구성도(19블록 공개 키트 기준), `sample/preview.png`, `sample/persona.json`, `sample/comment-gate.json`, `sample/exposure.json`, `sample/growth.md`, `sample/steps/` 5장 |

## 실제 시스템 구성도

아래 구성도는 공개 키트 v0.2의 19개 블록을 요약한 것입니다. 이 저장소의 작은 버전은 그중 페르소나·댓글 게이트·노출·성장 리포트의 규칙을 오프라인으로 재현하며, 실제 네이버를 호출하지 않습니다.

```mermaid
flowchart LR
    SRC[/"공식·언론·일정 소스"/] --> COL["collectors<br>소스 수집"]
    COL --> TOP["topics<br>토픽 선별·일정"]
    TOP --> CON["content<br>한국어 초안 (LLM)"]
    PERSONA["persona<br>추출·적용·신원 가드"] -.->|"어투 적용"| CON
    PERSONA -.-> COMM
    CON --> VER["verify<br>검증·계산기 훅"]
    VER --> MED["media<br>표지·미리보기 이미지"]
    MED --> GATE{{"gate<br>사람 승인 (digest)"}}
    GATE --> CMP["compose<br>SmartEditor 블록 조판"]
    CMP --> PUB["publish<br>전용 Chrome CDP 발행"]
    PUB --> OUT["outcome<br>발행 결과 되읽기"]
    PUB -.->|"비공개 기본 · 글당 1회 · 자동 재시도 없음"| OUT

    COMM["comments<br>가져오기·분류·답글 초안"] --> CGATE{{"승인 digest + 상한<br>하루 10건 · 5분 · 대기 50건"}}
    CGATE --> CPUB["comments post<br>대상 댓글 1회 게시"]
    CPUB --> CVER["comments verify<br>새 댓글 본문 대조"]

    EXP["exposure<br>검색 결과 순위"] -.-> OUT
    GRO["growth<br>지표 가져오기·스냅샷·리포트"] -.-> STATE
    ENG["engagement<br>이웃·교류 후보 심사·계획만"] -.-> COMM

    subgraph C["공통 계층"]
      CLI["cli<br>명령 오케스트레이션"]
      STATE["state<br>SQLite 상태·기록"]
      SCHED["schedule<br>KST 예약 템플릿"]
      NOTIFY["notify<br>알림"]
      OPS["ops<br>doctor·stats"]
    end
    CLI -.-> STATE
    SCHED -.-> CLI
    NOTIFY -.-> CLI
    OPS -.-> CLI
```

| 블록 | 하는 일 |
| --- | --- |
| cli | `naver-blog` 명령을 해석하고 `run` 단계를 오케스트레이션합니다. 승인·발행은 절대 대신하지 않습니다. |
| collectors | 공식·언론·일정 소스에서 자료를 수집하고 공식 도메인 허용목록과 URL 정규화로 중복을 거릅니다. |
| topics | 관련도·최신성·출처 가중치로 토픽 점수를 매기고 초안 요일의 적격 토픽을 고릅니다. |
| content | 프롬프트와 OpenAI 호환 LLM으로 한국어 초안을 만들고 스키마를 검사합니다. |
| verify | 스키마·금지 표현·공식 URL·수치와 결정론적 계산기 훅을 검증합니다. |
| media | Jinja2 HTML 템플릿으로 표지·미리보기 PNG를 렌더합니다. |
| compose | Canonical Post를 SmartEditor 블록 조판 계획과 승인용 미리보기로 바꿉니다. |
| gate | 초안 canonical JSON의 SHA-256 digest에 묶어 승인·반려·보류 상태를 기록합니다. |
| publish | 대상 블로그와 로그인을 확인하고 전용 Chrome 프로필(CDP)로 조판·되읽기 후 발행합니다(기본 비공개). |
| outcome | 발행 결과를 되읽어 URL·화면을 영수증으로 남깁니다. |
| persona | 표본 글에서 어투·문장 길이·이모지·신원 용어를 뽑고 초안 적용과 신원 누출 가드를 맡습니다. |
| comments | 댓글을 가져와 분류(질문·칭찬·스팸·기타)하고 답글 초안을 만들며 승인 digest·상한·once-only·새 댓글 대조를 강제합니다. |
| exposure | 네이버 블로그 검색 결과를 읽기 전용으로 가져와 대상 글의 순위를 정규화해 기록합니다. |
| growth | 운영자가 가져온 지표로 스냅샷과 Markdown·HTML·JSON 리포트를 만듭니다. |
| engagement | 이웃·교류 후보를 규칙으로 심사하고 하루 계획만 제안합니다(자동 방문·팔로우 없음). |
| state | SQLite(WAL) 상태·실행 로그·잠금을 관리합니다. |
| schedule | launchd/cron 예약 템플릿을 KST 기준으로 출력합니다. |
| notify | 단계 결과를 stdout 또는 선택한 웹훅으로 알립니다(비밀값·본문 미전송). |
| ops | `doctor`와 `stats`로 설정·환경·상태를 점검합니다. |

## 만들어진 결과물

작은 버전은 가상 데모 값(`demo-blog`)으로 페르소나 2편, 댓글 3건, 검색 결과 fixture 5건, 지표 5행을 넣어
공개 키트의 규칙을 오프라인으로 재현했습니다.

![네이버 블로그 자동화 미리보기](sample/preview.png)

- 페르소나: 샘플 2편 → 문장 10개, 평균 19.0자, 해요체 6 · 합니다체 4 · 기타 0, 이모지 1개
- 댓글 게이트: 질문 1 · 칭찬 1 · 스팸 1 → 스팸 1건 건너뜀. 질문에는 반말 후보가 `comment_polite_guard`로
  거부되고 마크다운을 띄운 해요체 후보가 채택됐으며, 잘못된 승인 digest는 `digest_mismatch`, 정상 승인은
  상한 2/3과 최소 간격을 통과해 새 댓글(`c-1200`) 본문이 정확히 같을 때만 게시됐습니다. 칭찬 답글은
  최소 간격 미달(`comment_interval_not_elapsed`)과 일일 상한(`comment_daily_cap_reached`)로 차단됐고,
  먼저 남은 `unknown` 시도는 상한에 계산되며 once-only(`comment_outcome_unknown`)로 다시 막힙니다.
- 검색 노출: fixture 검색 결과 5건 중 대상 URL이 3위, 누락 데모는 `exposure_missing` 경고입니다.
- 성장 리포트: 2026-12-18 ~ 2026-12-20 기간 합계 조회 580 · 공감 44 · 댓글 11, 조회 1위는 `demo-blog/101`의 170회입니다.

- 실행 요약: [sample/naver-blog-automation.md](sample/naver-blog-automation.md)
- 페르소나 통계: [sample/persona.json](sample/persona.json)
- 댓글 게이트 판정: [sample/comment-gate.json](sample/comment-gate.json)
- 검색 노출 순위: [sample/exposure.json](sample/exposure.json)
- 성장 리포트: [sample/growth.md](sample/growth.md)
- 단계별 그림: `sample/steps/` 5장 (`01-persona.png` ~ `05-boundary.png`)

## 코드 (git)

- 실행 코드: [run.py](run.py) — 표준 라이브러리 + Pillow만 사용(네트워크·키·실제 브라우저 없음). 입력은 `data/`의 가상 데모 값입니다.
- 테스트: [tests/test_topic_naver_blog_automation.py](../../tests/test_topic_naver_blog_automation.py)
- 실행 명령 (저장소 맨 위에서):

```bash
python3 topics/naver-blog-automation/run.py
python3 -m unittest tests.test_topic_naver_blog_automation -v
```

- 공개 키트 원본: [hwanginhyeok/naver-blog-automation](https://github.com/hwanginhyeok/naver-blog-automation) (v0.4.0, MIT)

## 실제 서버 라이브 시연 — v0.4 비텍스트 블록·댓글 (2026-12-22, Oracle A1)

같은 서버에서 실제 SmartEditor 비텍스트 블록과 실제 PostView 댓글 DOM을 검증했습니다. 식별 정보는 가리고 테스트 글·댓글은 삭제했습니다.

- 비공개 테스트 글: 소제목, 인용 line+출처와 corner, 구분선, 3×2 표, 이미지+캡션을 실제 SmartEditor에서 조판 → `publish`(비공개) → `verify`(verified). 되읽기 비교에 이미지 캡션도 포함하고, 테스트 글은 삭제했습니다.
- 실제 댓글: 자기 공개 테스트 글에 남긴 자기 댓글을 `comments collect` → LLM 초안 → digest 승인 → `--rehearse` → 게시 → `verify`(verified)로 확인했습니다. 되읽기는 새 답글의 부모 댓글이 의도한 대상인지도 확인하며, 공개 테스트 글과 댓글은 삭제했습니다.
- 공개 발행과 성장/페르소나 라이브 LLM 호출은 아직 미검증입니다.

![비공개 리허설 영수증 — 이미지 캡션과 인용 corner](sample/live-demo/v04-editor-rehearsed.png)

![되읽기 영수증 — 전체 블록(광고 영역 제외)](sample/live-demo/v04-postview-content.png)

![댓글 되읽기 영수증 — 테스트 댓글과 키트가 게시한 답글(식별 정보 가림)](sample/live-demo/v04-comments-verify.png)

자세한 기록: [공개 키트 docs/live-demo.md](https://github.com/hwanginhyeok/naver-blog-automation/blob/main/docs/live-demo.md).

## 실제 서버 라이브 시연 — v0.3 (2026-12-22, Oracle A1) (2026-12-22, Oracle A1)

공개 키트 v0.3을 실제 always-on 서버(Oracle Cloud A1, Ubuntu 24.04)의 전용 Chrome 프로필에 loopback CDP로 연결해 실행한 기록입니다. 개인 계정·블로그 식별 정보·비밀값은 싣지 않으며, 테스트 글은 비공개로 발행해 확인한 뒤 삭제했습니다.

- `selfcheck` 오프라인: `ok=19 fail=0 skip=4 info=1`, `login-check`: `logged_in`, `selfcheck --live`: `ok=26 fail=0 skip=1 info=1`(편집기 준비 확인 `publish.editor_ready` 포함)
- 데모 RSS 피드 3건 수집·선별 → 한국어 초안(LLM) → `check` 통과
- 다중 블록(소제목·인용·표·구분선) 리허설은 `editor_control_missing`으로 fail-closed 중단 — 실제 SmartEditor 도구 선택자는 아직 mock 전용입니다.
- 텍스트 2문단 비공개 테스트 글: `rehearse` → `publish`(비공개) → `verify`(verified). 이 과정에서 실제 SmartEditor의 연속 텍스트 묶임과 PostView 외부 페이지 태그 위치를 발견해 수정했습니다.
- 검색 노출 읽기 전용 확인: 공개 글 순위 `4 / top 30`
- 댓글 라이브 수집은 실제 댓글 DOM 선택자가 없어 0건으로 남았고 미검증입니다.

![비공개 리허설 영수증 — 실제 SmartEditor](sample/live-demo/editor-rehearsed.png)

![되읽기 영수증 — 실제 PostView 비공개 글(식별 정보 가림)](sample/live-demo/postview-verified.png)

자세한 명령·결과·미검증 목록: [공개 키트 라이브 기록](https://github.com/hwanginhyeok/naver-blog-automation/blob/main/docs/live-demo.md).

## 홈페이지

공개 키트: [https://github.com/hwanginhyeok/naver-blog-automation](https://github.com/hwanginhyeok/naver-blog-automation)

## 꼭 알아야 할 개념

1. **페르소나 추출과 신원 가드** — 표본 글의 어투·문장 길이·이모지·금지어·신원 용어를 코드로 뽑아 프로필로 남기고, 생성 글에 신원 용어가 들어가면 거부합니다.
2. **승인 digest** — 초안이나 답글 본문을 canonical JSON으로 해시한 값에 승인을 묶습니다. 본문이 바뀌면 기존 승인은 무효가 됩니다.
3. **일일 상한과 최소 간격** — 댓글 답글은 하루 상한과 최소 간격을 지키고, 결과를 모르는 `unknown` 시도도 예산을 씁니다. 기본값은 하루 10건·최소 5분·대기 50건입니다.
4. **once-only와 Fail-Closed** — 같은 댓글·글에는 한 번만 게시하고, 실패를 모르면 자동 재시도 없이 멈춘 사람이 확인합니다. 발행 기본값은 비공개입니다.
5. **노출 순위 파싱과 성장 스냅샷** — 검색 결과 링크를 정규 URL로 바꿔 순위를 기록하고, 로컬 지표로 기간 합계·상위 글·게이트 결과를 한 장의 리포트로 만듭니다.
6. **전용 Chrome 프로필(CDP)** — 공개 키트는 비밀번호를 저장하지 않고 운영자가 로그인한 전용 Chrome 프로필에 CDP로 연결해 조판·되읽기·발행을 합니다.

## 주의할 점

- 공개 키트의 비공개 발행·되읽기(텍스트와 소제목·인용·구분선·표·이미지+캡션), 실제 댓글 수집·게시·검증,
  검색 노출 읽기 전용 확인은 2026-12-22(Oracle A1 서버)에 실제 네이버에서 확인했습니다. **공개 발행과 성장/페르소나
  라이브 LLM 호출은 아직 미검증**이며, 실제 사용 전 자기 블로그에서 `--rehearse`로 먼저 확인하세요.
- 자동 팔로우·언팔로우·대량 댓글·자동 방문은 없습니다. 댓글 답글은 사람 승인과 상한을 거치며, 교류(`engagement`)는 계획 제안만 합니다.
- 실제 발행은 기본 비공개이고 글당 한 번만 시도하며 자동 재시도하지 않습니다. 전용 Chrome 프로필(CDP)을 사용하므로 네이버 약관과 계정 위험은 사용자 책임입니다. 공식 API가 아닌 화면 조작 방식이라는 점을 알고 본인 책임으로만 쓰세요.
- 이 저장소의 작은 버전은 `demo-blog` 같은 가상 값만 쓰고 네트워크·계정·비밀값을 전혀 다루지 않습니다. 실제 운영에서도 API 키·쿠키·브라우저 프로필·실제 블로그 아이디는 저장소에 커밋하지 마세요.
