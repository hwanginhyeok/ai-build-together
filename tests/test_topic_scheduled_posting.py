"""scheduled-posting 토픽 테스트: 승인 게이트, 예약 시각 필터, 중복 발행 방지, 데모 실행."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "scheduled-posting"
sys.path.insert(0, str(TOPIC_DIR))


def load_module(module_name, file_name):
    """topics 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run = load_module("scheduled_posting_run", "run.py")
SEED_FILE = TOPIC_DIR / "data" / "queue.json"


class ScheduledPostingTopicTest(unittest.TestCase):
    def test_draft_is_blocked_without_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ledger = tmp_path / "ledger.jsonl"
            items = run.load_queue(seed_file=SEED_FILE, state_file=tmp_path / "state.json")
            res = run.run_due_posts(items, "2026-12-08T12:00", ledger_file=ledger)
            published_ids = [r["id"] for r in res["published"]]
            self.assertEqual(published_ids, ["post-1"])
            skipped_map = dict(res["skipped"])
            self.assertIn("미승인", skipped_map["post-2"])
            self.assertIn("예약 시각 미도래", skipped_map["post-4"])

    def test_approve_then_publish_and_prevent_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            state = tmp_path / "state.json"
            cal = tmp_path / "calendar.md"
            ledger = tmp_path / "ledger.jsonl"

            code_app = run.main(
                ["approve", "post-2", "--now", "2026-12-08T09:00"],
                seed_file=SEED_FILE, state_file=state, calendar_file=cal, ledger_file=ledger,
            )
            self.assertEqual(code_app, 0)

            code_pub = run.main(
                ["publish", "--now", "2026-12-08T12:00"],
                seed_file=SEED_FILE, state_file=state, calendar_file=cal, ledger_file=ledger,
            )
            self.assertEqual(code_pub, 0)

            lines = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual([r["id"] for r in lines], ["post-1", "post-2"])

            # 두 번째 실행 시 중복 발행이 일어나지 않아야 함
            run.main(
                ["publish", "--now", "2026-12-08T12:05"],
                seed_file=SEED_FILE, state_file=state, calendar_file=cal, ledger_file=ledger,
            )
            lines_after = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(lines_after), 2)

    def test_empty_body_cannot_be_approved(self):
        items = [{"id": "bad", "channel": "X", "title": "빈 글", "body": "   ", "status": "draft",
                  "publish_at": "2026-12-08T10:00", "approved_at": None}]
        with self.assertRaises(ValueError):
            run.approve_post(items, "bad", "2026-12-08T09:00")

    def test_demo_writes_ledger_and_calendar(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            state = tmp_path / "state.json"
            cal = tmp_path / "calendar.md"
            ledger = tmp_path / "ledger.jsonl"
            items = run.load_queue(seed_file=SEED_FILE, state_file=state)
            code = run.run_demo(items, state_file=state, calendar_file=cal, ledger_file=ledger)
            self.assertEqual(code, 0)
            self.assertTrue(cal.exists())
            ledger_lines = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual([r["id"] for r in ledger_lines], ["post-1", "post-2"])


if __name__ == "__main__":
    unittest.main()
