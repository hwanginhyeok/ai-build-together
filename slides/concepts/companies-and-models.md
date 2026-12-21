# 회사와 모델 한눈에 — 강한 곳과 싼 곳

```mermaid
flowchart LR
    money["AI 회사와 모델"] --> us["미국 빅테크<br>OpenAI · Anthropic · Google · xAI"]
    money --> ow["Meta · 중국·오픈웨이트<br>DeepSeek · Qwen · Kimi · Z.ai(GLM)"]
    us --> spectrum["회사마다 최강/중간/초저가 스펙트럼"]
    ow --> price["저가·무료 등급이 강점"]
```

각 회사에는 **최강 모델 · 중간 모델 · 초저가 모델**의 스펙트럼이 있습니다. 아래 값은 전부 **2026-12-08~10**에 각 회사 공식 페이지에서 직접 확인한 것이고, 가격은 **백만 토큰당 달러(입력 / 출력)** 입니다. 가격은 자주 바뀌니 쓰기 전에 다시 확인하세요.

## 미국 빅테크

| 회사 | 주력 모델 | API 가격 (입력 / 출력) | 한 줄 특징 |
| --- | --- | --- | --- |
| OpenAI | GPT-6.2 `Astra`·`Sol`, GPT-6 `Luna` | Astra 8/40 · Sol 2/10 · Luna 0.10/0.50 | 텍스트·이미지·음성·실시간까지 라인업이 가장 넓음 |
| Anthropic | Claude `Fable 5.2`·`Opus 5.5`·`Sonnet 5.5`·`Haiku 5.5` | Fable 8/40 · Opus 4/20 · Sonnet 2/10 · Haiku 0.10/0.50 | 코딩·에이전트 생태계(Claude Code) 중심, 캐시·배치 절약 |
| Google | Gemini 4 `Carbon`·`Neon`·`Hydrogen`, 3.8 Flash | Carbon 4/20 · Neon 3/15 · Hydrogen 1.50/7.50 · Flash 0.75/3.75 | 무료 티어, 검색 연동, 1M 토큰 컨텍스트 |
| xAI | Grok 4.7 · Grok 4.3 | 4.7 2/6 (500k 창) · 4.3 1.25/2.50 (1M 창) | X(구 트위터) 구독과 묶임, 이미지·영상·음성 API |

용법 지침의 예: "Haiku=단순 작업, Sonnet=대부분의 운영, Opus=가장 복잡한 추론"(Anthropic).

## Meta와 중국·오픈웨이트 진영

| 회사 | 주력 모델 | API 가격 (입력 / 출력) | 한 줄 특징 |
| --- | --- | --- | --- |
| Meta | Muse 시리즈 — `Spark Open`(오픈웨이트) · `Glimmer`(로컬용) | — (가중치 공개, 자체 서버 운영) | "미국 최강 오픈웨이트" 자칭(Spark Open, 816B·1M 창) |
| DeepSeek | DeepSeek V4 `Flash`·`Pro` | Flash 0.15/0.60 · Pro 0.66/1.98 (한가한 시간대 기준, 붐비면 2배) | 최저가권 + 한가한 시간대 할인, 1M 컨텍스트 |
| Alibaba Qwen | `qwen4-max`·`qwen3.7-plus`·`qwen3.8-flash` | max 1.5/4.5 · plus 0.4/1.6 · flash 0.15/0.47 | 폭넓은 라인업, 타사 모델도 함께 판매 |
| Moonshot Kimi | `kimi-k3`·`kimi-k3.1-pro` | k3 3/15 · k3.1-pro 2/10 (배치=표준가 60%) | K3 전 모델 1M(1,048,576) 토큰 컨텍스트 |
| Z.ai (GLM) | `GLM-5.4`·`GLM-5.3-Flash`·`GLM-4.7-Flash` | 5.4 1.4/4.4 · Flash 0.15/0.50 · **4.7-Flash = 무료** | 무료 등급 + 초저가 Flash, 에이전트용 코딩 플랜 |

**오픈웨이트(open-weight)** 는 모델 파일(가중치)을 공개해, 내려받아 내 서버에서 직접 실행할 수 있는 방식입니다.

"—"는 API 가격을 매기지 않는 항목(Meta는 가중치 공개·자체 서버 운영)입니다. 출처: sources #16–30 · 2026-12-08~10 열람. [전체 출처 목록](../sources/)
