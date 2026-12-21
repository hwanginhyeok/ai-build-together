# 검증 기록 (VERIFY)

커밋된 트리를 기준으로, 각 예제 README의 "실행 방법"에 적힌 명령을 그대로 실행한 기록입니다.

- 검증일: 2026-12-08 (macOS, Apple Silicon)
- 실행 환경: 파이썬 3.9.6 (표준 라이브러리만 사용하는 예제는 3.9~3.13에서 같게 돕니다), ffmpeg, Pillow
- 출력 안의 파일 경로는 저장소 기준 상대경로로 표기했습니다.
- 테스트: `python3 -m unittest discover -s tests -t .` → `Ran 44 tests ... OK` (주제 폴더가 모두 합쳐지기 전 기준. 주제별 테스트는 `tests/test_topic_*.py`)

## 1. service — 예약 웹서비스

명령(README 그대로): `cd examples/service && python3 app.py` → 브라우저/`curl`로 확인, 종료는 `Ctrl+C`.

```
GET /                         -> HTTP 200
  <title>우리 동네 대관 예약</title>
  예약 목록 (2건)
POST /reserve (정상 입력)     -> HTTP 303 (Location: /)
  새로고침한 목록: 예약 목록 (3건), 새 예약 "김테스트 2026-12-30 18:00" 보임
POST /reserve (빈 이름,
  날짜 "잘못된날짜", 시간 "9시") -> HTTP 400 (한국어 안내와 함께 폼 다시 표시)
GET /없는페이지               -> HTTP 404
```

확인 뒤 `data/reservations.json`을 원래 샘플(2건)로 되돌려 커밋 내용을 유지했습니다.

## 2. personal-app — 지출 기록 앱

명령(README 그대로): `python3 app.py list` → `python3 app.py add 9800 간식` → `python3 app.py total`

```
2026-12-01       4,500원  아침 커피
2026-12-02      12,000원  점심
2026-12-05      30,000원  문구류
합계: 46,500원 (3건)
추가됨: 2026-12-08  9,800원  간식
56,300원 (4건)
```

(마지막 줄이 `total`의 출력. 샘플 `data/expenses.json` 3건에 1건을 더해 4건. 확인 뒤 원래 샘플로 되돌림.)

## 3. automation — CSV → 보고서

명령(README 그대로): `python3 run.py`

```
보고서를 만들었습니다: examples/automation/output/report.md
CSV 3개, 거래 8건, 합계 36,000원
```

보고서 내용 확인: 파일별 소계, 항목별 합계, 총합 **36,000원 (8건)**.

## 4. shorts — 대본 → 세로 영상

명령(README 그대로): `python3 make_video.py`

```
글꼴: /System/Library/Fonts/AppleSDGothicNeo.ttc
자막 이미지 4장 완성
영상 완성: examples/shorts/output/shorts.mp4 (4장면, 총 12.0초, 1080x1920)
```

ffprobe 확인 (요구: 세로 9:16, 실행 가능한 mp4):

```
ffprobe -v error -select_streams v:0 -show_entries stream=width,height \
  -show_entries format=duration -of csv=p=0 examples/shorts/output/shorts.mp4
1080,1920
12.000000
```

## 이동한 예제

- trading-bot → [topics/paper-trading-bot/](../topics/paper-trading-bot/VERIFY.md) (모의 주문 22건, 최종 979,184원 = −2.08%, 가상 데이터)
- scheduled-posting → [topics/scheduled-posting/](../topics/scheduled-posting/VERIFY.md)

## 미확인 (labelled 미확인)

- Windows 실기 검증: README의 Windows 명령(`python`, `cd examples\service`)은 Windows 머신에서 직접
  돌려보지 않았습니다. 코드는 Windows를 고려해 작성했습니다(맑은 고딕 글꼴 탐색, 콘솔 utf-8 출력 강제).
- shorts의 음성 단계(선택 환경변수 + edge-tts): 외부 음성 서비스 상태에 좌우되어 이번 검증에서 실행하지
  않았습니다. 음성 없이 자막만으로 최종 영상을 만들었습니다(위 결과).
- GitHub에서 Mermaid 구조도 렌더링: 2026-12-21 공개 저장소·Pages 게시 뒤 공개 페이지 HTTP 200과 저장된
  `docs/assets/mermaid.min.js` 로드를 확인했습니다. Mermaid 그림의 브라우저 시각 렌더는 재확인 전입니다.
