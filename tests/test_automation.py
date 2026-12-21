"""automation 예제 테스트: CSV 읽기, 합계 계산, 보고서 만들기."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLE_DIR = Path(__file__).resolve().parents[1] / "examples" / "automation"
sys.path.insert(0, str(EXAMPLE_DIR))


def load_module(module_name, file_name):
    """examples 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, EXAMPLE_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run = load_module("automation_run", "run.py")

SAMPLE_DIR = EXAMPLE_DIR / "data"
TOTAL = 36000   # 샘플 CSV 3개의 총합 (4500+5000+3000 + 4500+5000 + 6500+4500+3000)
COUNT = 8


class AutomationTest(unittest.TestCase):
    def test_read_sales_one_file(self):
        rows = run.read_sales(SAMPLE_DIR / "sales-2026-11-30.csv")
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["item"], "아이스아메리카노")
        self.assertEqual(rows[0]["amount"], 4500)

    def test_summarize_sample_files(self):
        rows = []
        for path in sorted(SAMPLE_DIR.glob("*.csv")):
            rows.extend(run.read_sales(path))
        summary = run.summarize(rows)
        self.assertEqual(summary["count"], COUNT)
        self.assertEqual(summary["total"], TOTAL)
        self.assertIn("sales-2026-11-30.csv", summary["per_file"])

    def test_report_contains_totals(self):
        rows = []
        for path in sorted(SAMPLE_DIR.glob("*.csv")):
            rows.extend(run.read_sales(path))
        report = run.render_report(run.summarize(rows))
        self.assertIn("36,000원", report)

    def test_main_writes_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            report_file = Path(tmp) / "report.md"
            code = run.main(data_dir=SAMPLE_DIR, report_file=report_file)
            self.assertEqual(code, 0)
            self.assertIn("36,000원", report_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
