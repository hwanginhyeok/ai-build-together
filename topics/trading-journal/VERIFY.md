# 검증 기록 (trading-journal)

- 검증일: 2026-12-08, 파이썬 3.9.6 (macOS)
- 실행 위치: 저장소 맨 위 폴더. 출력 경로는 표시상 저장소 기준 상대경로로 줄임.
- 데이터는 전부 지어낸 가상 체결입니다. 실제 계좌·잔고·수익과 무관합니다(교육용, 투자 조언 아님).

## 실행

명령(README 그대로): `python3 topics/trading-journal/run.py`

```
체결 10건 -> 매매 기록 7건 -> topics/trading-journal/out/journal.csv
위험 신호 4건 -> topics/trading-journal/out/morning_report.html
(가상 데이터 연습 · 교육용, 투자 조언 아님)
```

(종료 코드 0.)

일지 원장 내용 확인 (`out/journal.csv`, 앞 3줄):

```
entry_at,exit_at,symbol,qty,entry_price,exit_price,hours,pnl
2026-12-07 09:00,2026-12-07 13:00,SOXL,1.0,40.0,39.3,4.0,-0.74
2026-12-07 09:20,2026-12-07 13:00,SOXL,1.0,39.9,39.3,3.67,-0.64
```

위험 신호 4건 확인 (보고서 본문에서):

```
- 분할 진입 5회 — SOXL 종목에서 한 포지션을 5번에 나눠 잡았습니다
- 손실 거래 장기 보유 — 12-07 SOXL 5건 (보유 2.67~4.0시간, 한도 2시간)
- 손실 거래 장기 보유 — 12-08 BTC 1건 (보유 6.0~6.0시간, 한도 2시간)
- 하루 손실 한도 초과 — 2026-12-08 실현 손익 -279.42 (한도 -20.0)
```

보고서 문구 확인: "Gate.io", "USDT 무기한 선물", "미국 ETF가 아님", "교육용이며 투자 조언이 아닙니다" 포함.
HTML을 브라우저로 렌더링해 화면 확인(스크린샷: `sample/result.png`).

## 테스트

`python3 -m unittest tests.test_topic_trading_journal -v` → `Ran 5 tests ... OK`
