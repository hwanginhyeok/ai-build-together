"""paper-trading-bot 주제 테스트: 이동평균, 규칙 판단, 모의 매매 기록."""

import importlib.util
import sys
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "paper-trading-bot"
sys.path.insert(0, str(TOPIC_DIR))


def load_module(module_name, file_name):
    """topics 폴더(이름에 하이픈)의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bot = load_module("paper_trading_bot", "run.py")


def prices_of(closes):
    return [{"date": "2026-01-0{}".format(i + 1), "close": c} for i, c in enumerate(closes)]


class PaperTradingBotTest(unittest.TestCase):
    def test_moving_average(self):
        prices = prices_of([10, 20, 30, 40])
        self.assertEqual(bot.moving_average(prices, 2, 3), 20.0)
        self.assertIsNone(bot.moving_average(prices, 1, 3))  # 3일치가 안 모이면 판단 불가

    def test_decide_rule(self):
        up = prices_of([100, 100, 110])   # 110 > 평균 103.33 -> buy
        down = prices_of([100, 100, 90])  # 90 < 평균 96.67 -> sell
        self.assertEqual(bot.decide(up, 2), "buy")
        self.assertEqual(bot.decide(down, 2), "sell")
        self.assertEqual(bot.decide(prices_of([100]), 0), "hold")

    def test_simulate_on_sample_data(self):
        prices = bot.load_prices()
        self.assertGreaterEqual(len(prices), 60)         # 샘플은 60거래일 이상
        orders, final_equity = bot.simulate(prices)
        self.assertGreaterEqual(len(orders), 2)          # 최소 한 번 사고 한 번 판다
        self.assertEqual(orders[0]["action"], "buy")     # 첫 주문은 매수
        losing_trips = 0
        previous_cash = bot.START_CASH
        for i, order in enumerate(orders):
            if i % 2 == 0:
                self.assertEqual(order["action"], "buy")  # 매수와 매도가 번갈아 나온다
            else:
                self.assertEqual(order["action"], "sell")
                self.assertGreater(order["cash_after"], 0)
                if order["cash_after"] < previous_cash:   # 왕복 여럿이 손실인 데이터
                    losing_trips += 1
                previous_cash = order["cash_after"]
        self.assertGreaterEqual(losing_trips, 2)
        self.assertGreater(final_equity, 0)

    def test_fee_applied_on_orders(self):
        prices = bot.load_prices()
        orders, _ = bot.simulate(prices)
        first = orders[0]
        expected_units = round(bot.START_CASH * (1 - bot.FEE_RATE) / first["price"], 4)
        self.assertEqual(first["units"], expected_units)  # 살 때 수수료만큼 덜 산다
        for order in orders:
            if order["action"] == "sell":
                gross = round(order["units"] * order["price"])
                self.assertLess(order["cash_after"], gross)  # 팔 때 수수료가 빠진다

    def test_report_has_disclaimer(self):
        prices = bot.load_prices()
        orders, final_equity = bot.simulate(prices)
        report = bot.render_report(prices, orders, final_equity)
        self.assertIn("투자 조언이 아닙", report)
        self.assertIn("가상 데이터", report)
        self.assertIn("지어낸", report)
        self.assertIn("아무 상관이 없", report)
        self.assertIn("수수료에 대체로 밀립", report)


if __name__ == "__main__":
    unittest.main()
