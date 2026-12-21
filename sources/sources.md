# 출처 목록 (sources)

슬라이드에 쓴 모델 이름·가격·회사 사실의 출처. 기본 조사는 **2026-12-08 (KST)**, 재확인 행(7·19·28·29)은 **2026-12-10**, 원본 그림·1차 출처 보강 행(1·2·6·8·10·13·14·15·34)은 **2026-12-17**에 직접 열어 확인했다.
열람일 칸의 "17"은 2026-12-17 확인, "10"은 2026-12-10 재확인, "08"은 2026-12-08 조사값이다. 모델·가격은 회사가 바뀌면 곧 낡는다 — 재사용 전에 다시 열어볼 것.

| # | 슬라이드 | 주장(사실) | URL | 열람일 | 비고 |
| --- | --- | --- | --- | --- | --- |
| 1 | 5, 6 | AI 산업 "다섯 층"(Energy → chips → infrastructure → models → applications) 프레이밍: 젠슨 황(NVIDIA, 2026-03-10), 전기를 계산으로 바꾸는 칩, "AI 공장" 인프라, 경제적 가치가 만들어지는 애플리케이션 층, 모든 토큰은 전자 이동에서 나옴 | https://blogs.nvidia.com/blog/ai-5-layer-cake/ | 17 | NVIDIA 공식 블로그 본문 직접 열람으로 기존 3차 출처 대체 |
| 2a | 5 | NVIDIA 공식 5층 아이콘 — Applications | https://blogs.nvidia.com/wp-content/uploads/2026/02/Applications-Icon-Isolated.png | 17 | nvidia-layer-applications.png |
| 2b | 5 | NVIDIA 공식 5층 아이콘 — Models | https://blogs.nvidia.com/wp-content/uploads/2026/02/Models-Icon-Isolated.png | 17 | nvidia-layer-models.png |
| 2c | 5 | NVIDIA 공식 5층 아이콘 — Infrastructure | https://blogs.nvidia.com/wp-content/uploads/2026/02/Infrastructure-Icon-Isolated.png | 17 | nvidia-layer-infrastructure.png |
| 2d | 5 | NVIDIA 공식 5층 아이콘 — Chips | https://blogs.nvidia.com/wp-content/uploads/2026/02/Chips-Icon-Isolated.png | 17 | nvidia-layer-chips.png |
| 2e | 5 | NVIDIA 공식 5층 아이콘 — Energy | https://blogs.nvidia.com/wp-content/uploads/2026/02/Energy-Icon-Isolated.png | 17 | nvidia-layer-energy.png |
| 3 | 7 | 토큰 정의: "짧은 단어·단어 조각 크기의 텍스트 덩어리", 토크나이저가 잘라 넘버화, 제한·가격이 전부 토큰 단위 | https://ai-tldr.dev/learn/llm-fundamentals/llm-basics/how-llms-work | 08 | 교육 페이지(벤더 아님) |
| 4 | 7 | "토큰은 모델이 처리하는 텍스트 조각. 같은 텍스트의 토큰 수는 토크나이저·언어·내용에 따라 다르다" | https://platform.claude.com/docs/en/about-claude/pricing (FAQ) | 08 | Anthropic 공식 |
| 5 | 8 | 다음 토큰 예측: 후보마다 점수(logit)→선택→덧붙임→반복 = 자기회귀(autoregressive) 생성 | https://ai-tldr.dev/learn/llm-fundamentals/llm-basics/how-llms-work | 08 | |
| 6 | 9 | 컨텍스트 윈도우: 대화 턴이 쌓이며 입력이 커지고 1M(또는 200k) 토큰 한도에서 잘림(Anthropic 공식 다이어그램) | https://platform.claude.com/docs/en/build-with-claude/context-windows | 17 | Anthropic 공식 문서 SVG 다이어그램 저장(slides/img/original/anthropic-context-window.svg) |
| 7 | 9 | 1M(100만) 토큰 컨텍스트: Claude 5.x(Fable 5.2·Opus 5.5·Sonnet 5.5·Haiku 5.5) 전 모델, Gemini 4, Kimi K3 전 모델 | https://platform.claude.com/docs/en/about-claude/models/overview / https://aistudio.google.com/docs/pricing / https://platform.kimi.ai/docs/pricing | 10 | 각 벤더 공식 — 모델 페이지의 Context window 1M 확인 |
| 8 | 10 | 학습=대규모 텍스트 사전학습+지시 따르기 튜닝(SFT→보상 모델→PPO 강화학습), 추론도 한 토큰씩 생성, 지식은 가중치에 고정 | https://arxiv.org/abs/2203.02155 / https://ai-tldr.dev/learn/llm-fundamentals/llm-basics/how-llms-work | 17 | OpenAI InstructGPT 논문(Ouyang et al., 2022-03-04) Figure 2 저장(slides/img/original/openai-instructgpt-training.png) |
| 9 | 11 | 환각 원리: "가장 그럴듯한 다음 토큰"을 뽑는다, 그럴듯함≠진실이면 자신 있게 틀린다 | https://ai-tldr.dev/learn/llm-fundamentals/llm-basics/how-llms-work | 08 | |
| 10 | 12 | 도구 호출 루프 및 에이전트 루프: 모델이 tool_use(Action) 반환 → 우리 코드(Environment) 실행 → tool_result(Feedback) 전달 → 반복 또는 Stop | https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview / https://www.anthropic.com/engineering/building-effective-agents | 17 | Anthropic 공식 문서 + 엔지니어링 블로그(2024-12-19) 다이어그램 저장(slides/img/original/anthropic-agent-loop.png) |
| 11 | 14 | Messages API 요청 문법 예시(모델 claude-opus-5-5, 헤더 anthropic-version: 2026-10-21, $ANTHROPIC_API_KEY 환경변수) | https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview (curl 예시) | 08 | 슬라이드 코드는 이 예시를 단순화한 것 |
| 12 | 14 | Anthropic API 무료 티어 없음, 최소 $5 크레딧, Max/Ultra/Team 플랜에 월 API 크레딧 포함 | https://platform.claude.com/docs/en/about-claude/pricing (FAQ) | 08 | |
| 13 | 15 | Claude Code: Anthropic의 코딩 에이전트, 데스크톱·터미널·IDE(VS Code/JetBrains)·웹·모바일·Slack에서 동작, Pro/Max/Ultra/Team/Console 계정으로 사용 | https://claude.com/product/claude-code | 17 | 제품 페이지 웹 라이트 화면 저장(claude-code-web-light.webp) |
| 14 | 15 | Codex: OpenAI의 코딩 에이전트, ChatGPT 데스크톱·모바일·웹 + Codex CLI(터미널) + IDE 확장 + Codex Cloud | https://openai.com/codex/ / https://learn.chatgpt.com/docs | 17 | 제품 페이지 CLI 화면 저장(openai-codex-cli.webp) |
| 15 | 15 | OpenCode: "어떤 모델이든 쓰는 오픈소스 코딩 에이전트", MIT 라이선스, 200+ 공급자·로컬 모델 지원, 기존 구독 연결(ChatGPT Plus/Pro, GitHub Copilot), OpenCode Go $10/월~ | https://opencode.ai / https://github.com/anomalyco/opencode | 17 | 공식 저장소 데스크톱 라이트 화면 저장(opencode-desktop-light.webp) |
| 16 | 16 | Anthropic API 가격: Claude Fable 5.2 $8/$40, Opus 5.5 $4/$20, Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50(프롬프트 ≤100k) — 단위 $/백만 토큰 | https://platform.claude.com/docs/en/about-claude/pricing | 08 | |
| 17 | 16 | Anthropic 모델 선택 지침: "Haiku=단순 작업, Sonnet=대부분의 운영, Opus=가장 복잡한 추론" | https://platform.claude.com/docs/en/about-claude/pricing (비용 최적화) | 08 | |
| 18 | 16 | OpenAI API 가격: gpt-6.2-astra $8/$40, gpt-6.2-sol $2/$10, gpt-6-luna $0.10/$0.50, gpt-5-nano $0.05/$0.40, 배치=50% 할인 | https://developers.openai.com/api/docs/pricing | 08 | |
| 19 | 16, 18 | Google Gemini API 가격(표준, 백만 토큰당): gemini-4-carbon $4/$20, gemini-4-neon $3/$15, gemini-4-hydrogen $1.50/$7.50, gemini-3.8-flash $0.75/$3.75(2026-12-31까지; 2027-01-01부터 $1.50/$7.50), gemini-3.5-flash-lite $0.30/$2.50(텍스트/이미지/비디오 입력) | https://aistudio.google.com/docs/pricing | 10 | 공식 문서. 3.5 Flash-Lite는 "Choosing a model" 페이지가 "가장 빠르고 가장 싼 범용 모델"로 꼽는 현행 모델 |
| 20 | 19 | Gemini 무료 티어 존재(일부 모델 무료 입출력). 단, "무료 등급 콘텐츠는 제품 개선에 사용됨", 유료는 아님 | https://aistudio.google.com/docs/pricing | 08 | |
| 21 | 16 | xAI API 가격: grok-4.7 $2/$6(500k 컨텍스트, "지금까지 만든 가장 강한 모델"), grok-4.3 $1.25/$2.50(1M 컨텍스트) | https://docs.grok.com/docs/models | 08 | docs.x.ai 에서 리다이렉트 |
| 22 | 16 | OpenAI 소비자 플랜: Free/Go/Plus/Pro/Business. Plus에 GPT-6.2 포함, Business 좌석 $20(연)/$25(월) | https://chatgpt.com/pricing | 08 | 페이지에서 금액이 렌더 안 된 플랜은 아래 23번 |
| 23 | 18 | ChatGPT 플랜 금액: Free $0, Go $8, Plus $20, Pro $100/$200/$500 | 2차 집계 페이지들: https://endless.app/blog/chatgpt-pricing , https://www.cloudzero.com/blog/how-much-does-chatgpt-cost 등(검색 요약) | 08 | 벤더 페이지 금액 미렌더 → 집계 교차 확인 |
| 24 | 18 | Grok 구독: Free $0, Plus $8, Premium $30, Super $100, Ultra $200(월), X(트위터) 기능과 묶임 | https://grok.com/pricing | 08 | 구 플랜명 SuperGrok → 현재 X 구독형 플랜명 |
| 25 | 18 | Claude 구독: Free $0, Pro $17(연 결제)/$20(월), Max $100(+월 $100 API 크레딧), Ultra $200(+월 $200 API 크레딧) | https://claude.com/pricing | 08 | |
| 26 | 16, 17 | Meta: Llama 대신 Muse 시리즈가 현재 라인업. Muse Spark Open=오픈웨이트(816B 파라미터/42B 활성, 1M 컨텍스트, "지금까지 미국 최강 오픈웨이트" 자칭), Muse Glimmer=로컬 에이전트용(Hugging Face 공개), 나머지는 클로즈드 | https://dev.meta.ai | 08 | llama.com → developer.meta.com → dev.meta.ai 리다이렉트 |
| 27 | 17 | DeepSeek API: deepseek-flash(V4.1-Flash) 캐시 미스 $0.15/$0.60(off-peak), deepseek-v4-pro $0.66/$1.98(off-peak), peak=2배($0.30/$1.20, $1.32/$3.96), 1M 컨텍스트, Anthropic 포맷 엔드포인트 제공 | https://api-docs.deepseek.com/quick_start/pricing | 08 | |
| 28 | 17 | Alibaba Qwen 라인업·가격(International(싱가포르) 정가, 백만 토큰당): qwen4-max $1.5/$4.5, qwen3.7-plus $0.4/$1.6(≤256K)·$1.2/$4.8(256K↑), qwen3.8-flash $0.15/$0.47 | https://www.alibabacloud.com/help/en/model-studio/model-pricing | 10 | 국제(싱가포르) 스코프. 중국·Global 스코프는 더 낮음 |
| 29 | 17 | Moonshot Kimi 가격(백만 토큰당): kimi-k3 $3/$15, kimi-k3.1-pro $2/$10, 배치=표준가 60%. K3 전 모델 1,048,576 토큰 컨텍스트. K2는 2026-10-31부터 신규 가입자에게 제공 중단 | https://platform.kimi.ai/docs/pricing | 10 | 가격 표는 스크립트로 렌더 — 헤드리스 브라우저로 확인 |
| 30 | 17 | Z.ai GLM: GLM-5.4 $1.4/$4.4, GLM-5.3-Flash $0.15/$0.50, GLM-4.7-Flash 무료, GLM-4.5-Air $0.2/$1.1 | https://docs.z.ai/guides/overview/pricing | 08 | |
| 31 | 19 | GLM 코딩 플랜: z.ai가 Claude Code·OpenCode 등 에이전트용 코딩 플랜 판매(GLM-5.4·GLM-5.3-Flash 기반) | https://z.ai/subscribe (페이지 제목), 검색 결과(z.ai 공식 제목·3차 집계 교차) | 08 | 정확한 금액은 벤더 페이지 본문 미렌더 → **미확인** |
| 32 | 18 | 배치 API 50% 할인(OpenAI·Anthropic 공통), Anthropic 프롬프트 캐시 읽기=입력가의 5~10% | 8번·16번 URL | 08 | |
| 33 | 20 | 네오클라우드 정의: "AI용 GPU 임대 전문 클라우드". 하이퍼스케일러는 수천 개 서비스·전 지역, 네오클라우드는 GPU에만 특화 | https://www.chg-meridian.com/us-en/insights/blog/neoclouds | 08 | |
| 34 | 20 | 네오클라우드 가격 차: 2025-02-26 Uptime Institute 분석(Owen Rogers) — NVIDIA DGX H100 서버(인스턴스) 시간당 온디맨드 평균 하이퍼스케일러 $98 vs 네오클라우드 $34 (66% 저렴) | https://journal.uptimeinstitute.com/neoclouds-a-cost-effective-ai-infrastructure-alternative/ | 17 | 1차 분석 원문 및 Figure 1 차트 직접 확인(slides/img/original/uptime-institute-neocloud-cost.png) |
| 35 | 20 | 네오클라우드 회사: CoreWeave(2025-03 Nasdaq 상장, 채굴 출신), Lambda, Nebius, Crusoe, Fluidstack, IREN. Microsoft가 CoreWeave 2024 매출의 62%, 상위 2개 고객이 77% | https://www.chg-meridian.com/us-en/insights/blog/neoclouds | 08 | |
| 36 | 7, 14 | 키는 코드에 적지 않고 환경변수로 읽는다(예시 코드가 $ANTHROPIC_API_KEY 사용) | https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview | 08 | 보안 관행 — 저장소에는 .env.example(이름만) |
| 37 | 27 (news-shorts) | YouTube 이용약관: 사전 서면 허가·법적 허용·검색엔진(robots.txt 준수) 외 로봇·스크래퍼 등 자동화 수단 접근 금지. YouTube API Services 약관은 할당량 준수·무단 데이터 수집 제한 | https://www.youtube.com/t/terms / https://developers.google.com/youtube/terms | 08 | 검색 요약으로 조항 확인 |
| 38 | 35 (scheduled-posting) | X 자동화 규칙·개발자 약관: 공식 API를 통한 일정 예약·게시는 허용되나 웹사이트 스크립팅(브라우저 자동화)·중복 도배·무단 자동 답글·대량 좋아요/팔로우는 금지 | https://help.x.com/en/rules-and-policies/x-automation / https://developer.x.com/en/developer-terms | 08 | 검색 요약으로 조항 확인 |
| 39 | 35 (scheduled-posting) | 네이버 서비스 이용약관: 사전 허락 없는 매크로·봇·스크래퍼 등 자동화 수단을 통한 로그인, 게시물 게재, 게시물·아이디 무단 수집, 반복 검색·클릭 금지 | https://policy.naver.com/policy/service.html | 08 | 검색 요약으로 조항 확인 |
| 40 | 35 (scheduled-posting) | Instagram 이용약관: 사전 허가 없는 자동화 수단(스크래퍼, 비밀번호 공유 봇, 대량 활동) 금지. 공식 Meta/Instagram Graph API(비즈니스·크리에이터 OAuth) 예약 게시는 허용 | https://help.instagram.com/581066165581870 | 08 | 검색 요약으로 조항 확인 |
| 41 | 39 (trading-journal) | Gate.io 사용자 약관(User Agreement): 웹사이트·API 이용 시 약관 및 리스크 고지 적용, 암호화폐 거래 및 API 이용 위험은 사용자 책임 | https://www.gate.com/user-agreement | 08 | 검색 요약으로 조항 확인 |

## 미확인 (슬라이드에 금액·수치로 쓰지 않은 것)

- GLM 코딩 플랜 금액 — 3차 집계( Lite ~$18/Pro ~$72–80/Max ~$160–168 )까지는 보이나 벤더 본문 미확인(31번). 슬라이드에는 "저가 플랜(금액 미확인)"으로만.
- ChatGPT Go/Plus/Pro 금액 — 벤더 페이지 금액 미렌더, 2차 집계로만 확인(23번).

## 슬라이드 안 계산(내 가정, 출처 아님)

- 슬라이드 18 예 B: "Gemini 3.5 Flash-Lite($0.30/$2.50 per MTok)로 하루 1,000건, 건당 입력 500토큰·출력
  100토큰 가정" → 하루 1,000×(500×0.30+100×2.50)/1,000,000 = **$0.40/일 ≈ $12/월**(30일). 가격은 출처 19,
  건수·토큰 가정은 예시입니다.
- 슬라이드 18 예 A: Claude Pro 월 $17(연 결제) vs API Haiku 5.5 — "사람이 매일 대화하면 구독이 유리한 구간이
  생긴다"는 비교 문장의 근거로 가격만 인용(16·25번).
