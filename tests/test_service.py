"""service 예제 테스트: 예약 저장, 입력 검사, 화면 이스케이프."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLE_DIR = Path(__file__).resolve().parents[1] / "examples" / "service"
sys.path.insert(0, str(EXAMPLE_DIR))


def load_module(module_name, file_name):
    """examples 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, EXAMPLE_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


store = load_module("service_store", "store.py")
app = load_module("service_app", "app.py")


class ServiceTest(unittest.TestCase):
    def test_add_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_file = Path(tmp) / "reservations.json"
            store.add("홍길동", "2026-12-24", "10:00", data_file=data_file)
            store.add("임꺽정", "2026-12-25", "14:00", data_file=data_file)
            items = store.load_all(data_file)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["id"], 1)
        self.assertEqual(items[1]["name"], "임꺽정")

    def test_validate_accepts_good_input(self):
        self.assertEqual(app.validate("홍길동", "2026-12-24", "10:00"), [])

    def test_validate_rejects_bad_input(self):
        self.assertNotEqual(app.validate("", "2026-12-24", "10:00"), [])
        self.assertNotEqual(app.validate("홍길동", "24-12-2026", "10:00"), [])
        self.assertNotEqual(app.validate("홍길동", "2026-12-24", "10시"), [])

    def test_page_escapes_html(self):
        page = app.render_page([{"id": 1, "name": "<script>", "date": "2026-12-24", "time": "10:00"}])
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>", page)


if __name__ == "__main__":
    unittest.main()
