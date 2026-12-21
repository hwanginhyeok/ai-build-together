"""blog-draft 토픽 테스트: 원문 사실 추출, 문장 검증 통과/기각, 초안 마크다운."""

import importlib.util
import sys
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "blog-draft"
sys.path.insert(0, str(TOPIC_DIR))


def load_module(module_name, file_name):
    """topics 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bd = load_module("blog_draft_run", "run.py")


class BlogDraftTopicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = bd.extract_source_facts(bd.load_source())

    def test_extracts_source_facts(self):
        for fact in ["350명", "620권", "10시", "8시", "40대", "2층"]:
            self.assertIn(fact, self.facts)

    def test_sentence_with_source_number_passes(self):
        self.assertIsNone(bd.check_sentence("첫날 손님은 350명이었습니다.", self.facts))

    def test_sentence_with_unknown_number_is_rejected(self):
        reason = bd.check_sentence("주차장은 50대까지 주차할 수 있습니다.", self.facts)
        self.assertIsNotNone(reason)
        self.assertIn("50", reason)

    def test_numberless_sentence_passes(self):
        self.assertIsNone(bd.check_sentence("서점은 매주 월요일에 쉽니다.", self.facts))

    def test_build_markdown_contains_only_accepted(self):
        markdown = bd.build_markdown("제목", ["문장 하나.", "문장 둘."])
        self.assertIn("# 제목", markdown)
        self.assertIn("문장 하나.", markdown)
        self.assertNotIn("50대", markdown)

    def test_candidates_file_rejects_exactly_one(self):
        sentences = bd.load_candidates()
        rejected = [s for s in sentences if bd.check_sentence(s, self.facts)]
        self.assertEqual(len(rejected), 1)
        self.assertIn("50대", rejected[0])


if __name__ == "__main__":
    unittest.main()
