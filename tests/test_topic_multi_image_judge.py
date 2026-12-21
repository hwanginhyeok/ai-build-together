"""multi-image-judge 토픽 테스트: 후보 생성, 규칙 심판 점수와 1등, 점수 함수 경계."""

import importlib.util
import sys
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "multi-image-judge"
sys.path.insert(0, str(TOPIC_DIR))


def load_module(module_name, file_name):
    """topics 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mj = load_module("multi_image_judge_run", "run.py")


class MultiImageJudgeTopicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        font_path = mj.find_font()
        if font_path is None:
            raise unittest.SkipTest("한글 글꼴이 없는 환경입니다")
        cls.font_path = font_path
        cls.paths = mj.generate_candidates(font_path=font_path)

    def test_generates_four_candidates(self):
        self.assertEqual(len(self.paths), 4)
        for path in self.paths:
            self.assertTrue(path.exists())

    def test_rule_judge_picks_clean_full_size_card(self):
        result = mj.rule_judge(self.paths)
        self.assertEqual(result["winner"], "candidate-1.png")
        self.assertGreaterEqual(result["scores"][0]["total"], result["scores"][-1]["total"])

    def test_low_contrast_scores_lower_than_clean(self):
        result = mj.rule_judge(self.paths)
        by_file = {row["file"]: row for row in result["scores"]}
        self.assertGreater(by_file["candidate-1.png"]["scores"]["contrast"],
                           by_file["candidate-2.png"]["scores"]["contrast"])

    def test_overflowing_text_loses_text_safety(self):
        result = mj.rule_judge(self.paths)
        by_file = {row["file"]: row for row in result["scores"]}
        self.assertLess(by_file["candidate-3.png"]["scores"]["text_safety"],
                        by_file["candidate-1.png"]["scores"]["text_safety"])

    def test_small_candidate_loses_resolution(self):
        result = mj.rule_judge(self.paths)
        by_file = {row["file"]: row for row in result["scores"]}
        self.assertLess(by_file["candidate-4.png"]["scores"]["resolution"],
                        by_file["candidate-1.png"]["scores"]["resolution"])


if __name__ == "__main__":
    unittest.main()
