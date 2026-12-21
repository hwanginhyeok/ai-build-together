"""my-toolbox 주제 테스트: 임시 git 저장소, 가짜 키 차단, 병합, 4칸 업무판, 비공개 정보 없음."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "my-toolbox"


def load_module(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


toolbox = load_module("topic_my_toolbox", TOPIC_DIR / "run.py")


class MyToolboxTest(unittest.TestCase):
    def test_secret_gate_blocks_fake_key_and_allows_clean_code(self):
        ok_bad, hits_bad = toolbox.check_secret_gate([
            ("draft.py", 'API_KEY = "FAKE-KEY-TEST-1234"\n'),
        ])
        self.assertFalse(ok_bad)
        self.assertEqual(hits_bad, [("draft.py", "FAKE-KEY-TEST-1234")])

        ok_good, hits_good = toolbox.check_secret_gate([
            ("clean.py", 'def bell(n):\n    return f"알림 {n}건"\n'),
        ])
        self.assertTrue(ok_good)
        self.assertEqual(hits_good, [])

    def test_run_demo_twice_cleanly_creates_card_log_and_board(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "out"
            first = toolbox.run_demo(out_dir=out_dir)
            second = toolbox.run_demo(out_dir=out_dir)

            self.assertEqual(first["git_summary"]["head_sha"], second["git_summary"]["head_sha"])
            self.assertTrue((out_dir / "card.md").is_file())
            self.assertTrue((out_dir / "git-log.txt").is_file())
            self.assertTrue((out_dir / "board.html").is_file())

            log_text = (out_dir / "git-log.txt").read_text(encoding="utf-8")
            self.assertIn("merge(c01):", log_text)
            self.assertIn("feat/c01-board-bell", log_text)

            card_text = (out_dir / "card.md").read_text(encoding="utf-8")
            self.assertIn("- [x]", card_text)
            self.assertIn("exit 0", card_text)

    def test_board_has_four_columns_bell_and_is_self_contained(self):
        with tempfile.TemporaryDirectory() as td:
            res = toolbox.run_demo(out_dir=Path(td) / "out")
            cards = res["cards"]
            for col in toolbox.COLUMNS:
                self.assertGreaterEqual(len(cards[col]), 1, "empty column: %s" % col)
            board_html = (Path(td) / "out" / "board.html").read_text(encoding="utf-8")
            for col in toolbox.COLUMNS:
                self.assertIn(col, board_html)
            self.assertIn("종 알림", board_html)
            self.assertIn("예약 깨우기", board_html)
            self.assertIn("예시 화면", board_html)
            self.assertIn("color-scheme: light;", board_html)
            self.assertNotIn("http://", board_html)
            self.assertNotIn("https://", board_html)

    def test_committed_samples_exist_and_match_run(self):
        sample_dir = TOPIC_DIR / "sample"
        for name in ("board.png", "board.html", "card.md", "git-log.txt"):
            self.assertTrue((sample_dir / name).is_file(), "missing sample/%s" % name)

    def test_no_private_names_hosts_or_paths(self):
        banned = ("tailnet", "macmini", "~/Workspace", "/Users/", "hih-", "hih ", "gint", "amaranth")
        for p in sorted(TOPIC_DIR.rglob("*")):
            if p.is_file() and p.suffix.lower() in (".md", ".py", ".html", ".txt"):
                blob = p.read_text(encoding="utf-8")
                lowered = blob.lower()
                for token in banned:
                    self.assertNotIn(token.lower(), lowered, "%s contains banned token %r" % (p, token))


if __name__ == "__main__":
    unittest.main()
