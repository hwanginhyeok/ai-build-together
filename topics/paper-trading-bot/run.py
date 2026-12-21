"""모의 매매 봇: 가상 가격 CSV -> 규칙 하나 -> 가상 주문 기록과 보고서.

이것은 소프트웨어 만들기 연습입니다. 투자 조언이 아닙니다.
실제 거래소 계정, 실제 주문, API 키를 전혀 쓰지 않습니다.

실행(저장소 맨 위에서): python3 topics/paper-trading-bot/run.py
"""

import csv
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
PRICE_FILE = BASE / "data" / "sample-prices.csv"
OUT_DIR = BASE / "out"
ORDERS_FILE = OUT_DIR / "orders.csv"
REPORT_FILE = OUT_DIR / "report.md"

MA_DAYS = 3             # 규칙에 쓰는 이동평균 일수
START_CASH = 1_000_000  # 모의 시작 현금 (원)
FEE_RATE = 0.001        # 주문 한 번마다 내는 수수료 (주문 금액의 0.1%)


def load_prices(price_file=PRICE_FILE):
    """가격 CSV(date, close)를 읽어 [{date, close}] 리스트로 돌려준다."""
    prices = []
    with price_file.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            prices.append({"date": row["date"], "close": float(row["close"])})
    return prices


def moving_average(prices, index, days=MA_DAYS):
    """index 날짜까지 최근 days일 종가 평균. 데이터가 부족하면 None."""
    if index < days - 1:
        return None
    window = prices[index - days + 1:index + 1]
    return sum(p["close"] for p in window) / days


def decide(prices, index, days=MA_DAYS):
    """규칙 하나: 종가가 이동평균 위면 'buy', 아래면 'sell'. 데이터 부족이면 'hold'."""
    ma = moving_average(prices, index, days)
    if ma is None:
        return "hold"
    return "buy" if prices[index]["close"] > ma else "sell"


def simulate(prices, start_cash=START_CASH, days=MA_DAYS):
    """하루씩 규칙을 적용해 모의 주문을 기록한다. 사면 전부, 팔면 전부 — 가장 단순하게.

    주문마다 FEE_RATE만큼 수수료를 낸다: 살 때는 수수료만큼 fewer 살 수 있고,
    팔 때는 판 금액에서 수수료가 빠진다.
    """
    cash = float(start_cash)
    units = 0.0
    orders = []
    for index in range(len(prices)):
        action = decide(prices, index, days)
        price = prices[index]["close"]
        if action == "buy" and units == 0.0 and cash > 0.0:
            units = cash * (1 - FEE_RATE) / price
            orders.append({"date": prices[index]["date"], "action": "buy", "price": price,
                           "units": round(units, 4), "cash_after": 0})
            cash = 0.0
        elif action == "sell" and units > 0.0:
            cash = units * price * (1 - FEE_RATE)
            orders.append({"date": prices[index]["date"], "action": "sell", "price": price,
                           "units": round(units, 4), "cash_after": round(cash)})
            units = 0.0
    final_equity = cash + units * prices[-1]["close"]
    return orders, final_equity


def write_orders(orders, orders_file=ORDERS_FILE):
    """주문 기록을 CSV로 저장한다."""
    orders_file.parent.mkdir(parents=True, exist_ok=True)
    with orders_file.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "action", "price", "units", "cash_after"])
        for order in orders:
            writer.writerow([order["date"], order["action"], order["price"],
                             order["units"], order["cash_after"]])


def render_report(prices, orders, final_equity, start_cash=START_CASH):
    """모의 결과를 마크다운 보고서 글로 만든다."""
    return_pct = (final_equity / start_cash - 1) * 100
    lines = [
        "# 모의 매매 결과 보고서",
        "",
        "- 기간: {} ~ {} (거래일 {}일)".format(prices[0]["date"], prices[-1]["date"], len(prices)),
        "- 규칙: 종가가 {}일 이동평균 위면 사고, 아래면 판다".format(MA_DAYS),
        "- 수수료: 주문 금액의 {:.1%}를 주문마다 냅니다".format(FEE_RATE),
        "- 모의 주문: {}번".format(len(orders)),
        "- 최종 자산: {:,}원 (시작 {:,}원, {:.2f}%)".format(round(final_equity), start_cash, return_pct),
        "",
        "> 이 보고서는 지어낸 가상 데이터로 돌린 소프트웨어 연습 결과입니다. 투자 조언이 아닙니다.",
        "> 이 숫자들은 실제 시장과는 아무 상관이 없습니다.",
        "> 이렇게 단순한 규칙은 오르내림이 잦은 가격에서는 수수료에 대체로 밀립니다.",
    ]
    return "\n".join(lines) + "\n"


def main():
    if not PRICE_FILE.exists():
        print("가격 파일이 없습니다: {}".format(PRICE_FILE))
        return 1
    prices = load_prices()
    orders, final_equity = simulate(prices)
    write_orders(orders)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(render_report(prices, orders, final_equity), encoding="utf-8")
    print("모의 주문 {}건 -> {}".format(len(orders), ORDERS_FILE))
    print("보고서 -> {}".format(REPORT_FILE))
    print("최종 자산: {:,}원 (모의 연습, 투자 조언 아님)".format(round(final_equity)))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
