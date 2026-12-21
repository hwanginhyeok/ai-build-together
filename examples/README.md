# 유형별 기본 예제 — 구조도 → 개념 → 실행

수업은 이렇게 진행됩니다.

1. 수업 전에 강사가 `_template/`의 구조도·개념 템플릿을 오늘 주제에 맞게 채웁니다.
2. 수업에서 예제 하나를 골라, README의 "AI에게 이렇게 시키면 됩니다"대로 코딩 에이전트에 한 단계씩 시킵니다.
3. "실행 방법"의 명령을 그대로 따라 결과를 확인합니다.

각 예제 폴더의 README가 그날의 수업 대본입니다. 상자(부품) 이름이 실제 파일 이름과 같으니,
구조도를 읽는 것만으로 코드 전체가 어떻게 생겼는지 알 수 있습니다.

실제로 운영하는 시스템을 주제별로 정리한 열 가지는 [topics/README.md](../topics/README.md)에 있습니다.

## 기본 4가지 유형

```mermaid
flowchart TB
    me["내가 만들고 싶은 것은?"] --> svc["service<br>남들도 쓰는 웹서비스"]
    me --> myapp["personal-app<br>나만 쓰는 앱"]
    me --> auto["automation<br>반복 업무 자동화"]
    me --> shorts["shorts<br>짧은 영상 만들기"]
```

| 폴더 | 만드는 것 | 딱 한 줄 실행 |
| --- | --- | --- |
| `service/` | 예약 신청 웹서비스 (폼 + 목록 한 장) | `python3 app.py` |
| `personal-app/` | 나만의 지출 기록 앱 (터미널) | `python3 app.py list` |
| `automation/` | CSV 여러 장 → 보고서 한 장 | `python3 run.py` |
| `shorts/` | 대본 → 세로 쇼츠 영상 한 개 | `python3 make_video.py` |

(Windows에서는 `python3` 대신 `python`으로 씁니다. 정확한 명령은 각 예제 README의 "실행 방법"에 있습니다.)

## 수업 전 준비 (강사용)

- `_template/structure-diagram-template.md` — 구조도 틀. 상자와 화살표를 오늘 주제로 바꿔 채웁니다.
- `_template/concept-list-template.md` — 개념 목록 틀. 오늘 다룰 개념 5~8개를 미리 적어둡니다.

## 테스트와 검증 기록

- 예제·주제마다 작은 자동 테스트가 있습니다. 저장소 맨 위 폴더에서:
  `python3 -m unittest discover -s tests -t . -v`
- 예제 하나만: `python3 -m unittest tests.test_service -v` 처럼 파일 이름을 바꿔 실행합니다.
- 각 예제를 실제로 돌려 본 기록은 [VERIFY.md](VERIFY.md)에 있습니다.
