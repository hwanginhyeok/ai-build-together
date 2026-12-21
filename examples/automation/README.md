# 예제 3. 반복 업무 자동화 — CSV 여러 장을 보고서 한 장으로 (automation)

## 무엇을 만드나

매번 손으로 하던 "CSV 파일을 하나씩 열어 합계 내기"를 명령 한 번으로 끝냅니다.
`data/` 폴더에 CSV를 넣고 `python3 run.py` 한 번이면, 파일별 소계·항목별 합계·총합이 정리된
`output/report.md` 보고서 한 장이 만들어집니다. 파일이 3개든 300개든 같은 명령입니다.

## 구조도

```mermaid
flowchart LR
    folder["data/ 폴더<br>(CSV 여러 개)"] -->|"파일 하나씩"| read["run.py: read_sales"]
    read -->|"행 리스트"| summarize["run.py: summarize<br>(소계·합계 누적)"]
    summarize -->|"요약"| render["run.py: render_report"]
    render -->|"보고서"| output["output/report.md"]
```

상자 이름은 실제 파일·함수 이름과 같습니다. `read_sales`가 CSV를 읽고, `summarize`가 계산을 모으고,
`render_report`가 보고서 글을 만듭니다.

## 알아야 할 개념

1. CSV
   - 무엇인가: 쉼표로 칸을 나눈 표 형식의 텍스트 파일.
   - 왜 필요한가: 엑셀·구글시트가 기본으로 주고받는 형식이라 이미 갖고 있는 파일이 많습니다.
2. csv.DictReader
   - 무엇인가: CSV 한 줄을 {열이름: 값} 딕셔너리로 읽는 파이썬 도구.
   - 왜 필요한가: 열 순서가 바뀌어도 이름(date, item, amount)으로 값을 찾습니다.
3. Path와 glob
   - 무엇인가: 폴더 안에서 조건에 맞는 파일을 찾는 기능.
   - 왜 필요한가: `*.csv`로 CSV 파일 전부를 한 번에 찾습니다.
4. 누적 합계
   - 무엇인가: 값을 하나씩 더해 합계를 만드는 계산 방식.
   - 왜 필요한가: 항목별 합계를 딕셔너리에 쌓아 소계를 만듭니다.
5. 마크다운
   - 무엇인가: `#`과 표로 꾸미는 글 형식.
   - 왜 필요한가: 보고서가 GitHub·문서 도구에서 바로 표로 보입니다.
6. 종료 코드
   - 무엇인가: 프로그램이 성공(0)과 실패(1, 2…)를 숫자로 알리는 방법.
   - 왜 필요한가: CSV가 하나도 없으면 1로 끝나, 나중에 자동 실행에 붙일 때 실패를 알 수 있습니다.

## AI에게 이렇게 시키면 됩니다

1. 뼈대 만들기:
   > data/ 폴더의 CSV 파일(date, item, amount 열)을 전부 읽어, 파일별 소계와 항목별 합계, 총합을 계산해 output/report.md 한 장으로 만들어줘. 표준 라이브러리만 쓰고, 코드는 run.py 하나로.
2. 함수 나누기:
   > read_sales(파일 하나 읽기), summarize(합계 계산), render_report(보고서 글 만들기) 함수로 나눠줘. CSV 파일이 하나도 없으면 한국어 안내를 출력하고 종료 코드 1로 끝나게.
3. 보고서 모양:
   > 보고서에 총 건수·총합, 파일별 소계 표, 항목별 합계 표를 마크다운 표로 넣어줘.
4. 테스트 만들기:
   > tests/test_automation.py로 read_sales와 summarize를 검사해줘. 샘플 CSV 3개면 총 8건, 총합 36,000원이 나와야 해.

## 실행 방법

macOS (터미널):

```bash
cd examples/automation
python3 run.py
```

Windows (PowerShell):

```
cd examples\automation
python run.py
```

- 설치할 패키지가 없습니다(표준 라이브러리만 사용).
- 결과는 `output/report.md` 파일을 열어 보세요. 샘플 CSV 3장이 `data/`에 들어 있습니다.
- 내 CSV를 쓰려면: 첫 줄이 `date,item,amount` 인 표를 `data/` 폴더에 넣고 다시 실행.
- 테스트(저장소 맨 위에서): `python3 -m unittest tests.test_automation -v`

## 다음에 붙일 수 있는 것

1. 엑셀 파일(.xlsx)도 읽기 — openpyxl 패키지 하나를 추가하면 됩니다.
2. 원하는 달만 골라 보고서 만들기 — `python3 run.py 2026-12` 처럼.
3. 매일 아침 자동 실행 예약 — macOS 예약 작업 / Windows 작업 스케줄러에 명령 하나를 걸면 됩니다.
