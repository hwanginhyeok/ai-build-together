"""trading-journal 주제 테스트: 체결 묶기, 위험 신호 규칙, 보고서 문구."""

import importlib.util
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "trading-journal"


def load_module(module_name, file_name):
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


journal = load_module("topic_trading_journal", "run.py")


class TradingJournalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fills = journal.load_fills()
        cls.trades = journal.build_trades(cls.fills)
        cls.warn_list = journal.flags(cls.fills, cls.trades)

    def test_fills_and_trades_counts(self):
        self.assertEqual(len(self.fills), 10)
        self.assertEqual(len(self.trades), 7)  # 5분할 + BTC 1 + SOXL 1

    def test_trade_pnl_math(self):
        last = self.trades[-1]  # SOXL 40.0 진입 -> 40.5 청산, 1.5시간
        self.assertEqual(last["symbol"], "SOXL")
        self.assertGreater(last["pnl"], 0)
        self.assertEqual(last["hours"], 1.5)

    def test_all_three_flag_types_fire(self):
        text = "\n".join(self.warn_list)
        self.assertIn("분할 진입", text)
        self.assertIn("손실 거래 장기 보유", text)
        self.assertIn("하루 손실 한도 초과", text)
        self.assertEqual(len(self.warn_list), 4)

    def test_report_has_venue_and_disclaimer(self):
        report = journal.render_report(self.trades, self.warn_list)
        self.assertIn("Gate.io", report)
        self.assertIn("USDT 무기한 선물", report)
        self.assertIn("미국 ETF가 아님", report)
        self.assertIn("투자 조언이 아닙", report)
        self.assertIn("가상", report)
        self.assertIn("위험 신호", report)

    def test_journal_writer_writes_header_and_rows(self):
        import csv
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.csv"
            journal.write_journal(self.trades, path)
            with path.open(encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
        self.assertEqual(rows[0], ["entry_at", "exit_at", "symbol", "qty",
                                   "entry_price", "exit_price", "hours", "pnl"])
        self.assertEqual(len(rows), 8)  # header + 7 trades


if __name__ == "__main__":
    unittest.main()
