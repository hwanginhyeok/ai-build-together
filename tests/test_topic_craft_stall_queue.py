"""craft-stall-queue 주제 테스트: 좌석 정원, 대기열 줄서기, 다음 입장 승급."""

import importlib.util
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "craft-stall-queue"


def load_module(module_name, file_name):
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


queue_sim = load_module("topic_craft_stall_queue", "run.py")


class CraftStallQueueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.visitors = queue_sim.load_visitors()
        cls.timeline, cls.seated, cls.summary = queue_sim.simulate(cls.visitors)
        cls.text = "\n".join(cls.timeline)

    def test_capacity_never_exceeded(self):
        self.assertEqual(queue_sim.CAPACITY, 5)
        for line in self.timeline:
            if "좌석" in line:
                seated = int(line.split("좌석 ")[1].split("/")[0])
                self.assertLessEqual(seated, queue_sim.CAPACITY)

    def test_full_stall_sends_visitors_to_queue(self):
        self.assertIn("손님-6 대기열 참가", self.text)
        self.assertIn("1번째", self.text.split("손님-6 대기열 참가")[1][:40])

    def test_fifo_promotion_order(self):
        promoted = [name for name in ("손님-6", "손님-7", "손님-8", "손님-9")
                    if "{} 입장 (대기".format(name) in self.text]
        self.assertEqual(promoted, ["손님-6", "손님-7", "손님-8", "손님-9"])  # 줄 선 순서대로

    def test_summary_numbers(self):
        self.assertEqual(self.summary["visitors"], 9)
        self.assertEqual(self.summary["seated"], 9)
        self.assertEqual(self.summary["promoted"], 4)
        self.assertEqual(self.summary["longest_wait"], 19)

    def test_render_has_wait_reports(self):
        rendered = queue_sim.render(self.timeline, self.summary)
        self.assertIn("최장 대기: 19분", rendered)
        self.assertIn("대기열에서 승급 4회", rendered)


if __name__ == "__main__":
    unittest.main()
