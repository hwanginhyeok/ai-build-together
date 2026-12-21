"""personal-app 예제 테스트: 기록 추가, 합계, 명령 안내."""

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLE_DIR = Path(__file__).resolve().parents[1] / "examples" / "personal-app"
sys.path.insert(0, str(EXAMPLE_DIR))


def load_module(module_name, file_name):
    """examples 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, EXAMPLE_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


app = load_module("personal_app", "app.py")


class PersonalAppTest(unittest.TestCase):
    def test_add_and_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_file = Path(tmp) / "expenses.json"
            app.add_item(4500, "커피", data_file=data_file)
            app.add_item(12000, "점심", data_file=data_file)
            items = app.load_items(data_file)
            self.assertEqual(len(items), 2)
            self.assertEqual(items[0]["memo"], "커피")
            self.assertEqual(app.total_amount(items), 16500)

    def test_list_output(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            app.print_list([{"date": "2026-12-01", "amount": 4500, "memo": "커피"}])
        self.assertIn("4,500원", buf.getvalue())
        self.assertIn("커피", buf.getvalue())

    def test_wrong_command_prints_usage_and_returns_2(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = app.main(["bogus"])
        self.assertEqual(code, 2)
        self.assertIn("사용법", buf.getvalue())

    def test_non_numeric_amount_returns_2(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = app.main(["add", "만이천", "점심"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
