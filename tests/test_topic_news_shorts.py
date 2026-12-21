"""news-shorts 토픽 테스트: 교차검증, 대본 게이트 통과/거절, 자막 카드 크기."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "news-shorts"
sys.path.insert(0, str(TOPIC_DIR))


def load_module(module_name, file_name):
    """topics 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ns = load_module("news_shorts_run", "run.py")


class NewsShortsTopicTest(unittest.TestCase):
    def test_extract_facts_needs_two_sources(self):
        texts = {
            "a.txt": "방문객 12,000명, 예산 3억 원.",
            "b.txt": "이틀째 12,000명이 다녀갔고 예산은 3억 원이다. 목표는 15만 명이다.",
            "c.txt": "임시 주차장 4곳을 운영한다.",
        }
        facts = ns.extract_facts(texts)
        self.assertIn("12000명", facts)
        self.assertIn("3억", facts)
        self.assertNotIn("15만", facts)   # 한 곳에만 나온 숫자는 제외
        self.assertNotIn("4곳", facts)
        self.assertEqual(sorted(facts["12000명"]), ["a.txt", "b.txt"])

    def test_script_from_facts_passes_gate(self):
        facts = ns.extract_facts(ns.collect_articles())
        lines = ns.build_script(facts)
        self.assertEqual(len(lines), 5)
        self.assertTrue(ns.verify_script(lines, facts))  # 통과해야 한다

    def test_gate_rejects_unknown_number(self):
        facts = {"12000명": ["a.txt", "b.txt"]}
        with self.assertRaises(ValueError):
            ns.verify_script(["첫째, 두 곳의 기사가 999,999명으로 일치합니다."], facts)

    def test_caption_card_size(self):
        font_path = ns.find_font()
        if font_path is None:
            self.skipTest("한글 글꼴이 없는 환경입니다")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "card-01.png"
            ns.render_caption("테스트 문장입니다", out, font_path)
            from PIL import Image
            with Image.open(out) as image:
                self.assertEqual(image.size, (ns.WIDTH, ns.HEIGHT))


if __name__ == "__main__":
    unittest.main()
