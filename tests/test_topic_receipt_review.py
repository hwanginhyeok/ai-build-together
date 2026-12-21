"""receipt-review 주제 테스트: 영수증 읽기, 1:1 매칭, 저장 전 검사 통과와 거절."""

import importlib.util
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "receipt-review"


def load_module(module_name, file_name):
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


review = load_module("topic_receipt_review", "run.py")


class ReceiptReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = review.load_receipt()
        cls.photos = review.load_photos()
        cls.matches, cls.unused = review.match_menus(cls.receipt["menus"], cls.photos)
        cls.draft = review.render_draft(cls.receipt["store"], cls.matches,
                                        cls.receipt["total"], cls.photos)
        cls.results, cls.passed = review.check(cls.receipt["store"], cls.matches, cls.unused,
                                               cls.receipt["total"], cls.photos, cls.draft)

    def test_receipt_parse_skips_date_and_table_lines(self):
        self.assertEqual(len(self.receipt["menus"]), 4)          # 날짜·테이블 줄은 메뉴가 아니다
        self.assertEqual(self.receipt["total"], 52000)
        self.assertEqual(self.receipt["menus"][0]["name"], "트러플 크림 파스타")

    def test_one_to_one_matching_complete(self):
        self.assertEqual(len(self.matches), 4)
        self.assertTrue(all(m["photo"] is not None for m in self.matches))
        photo_nos = [m["photo"]["no"] for m in self.matches]
        self.assertEqual(sorted(photo_nos), [2, 3, 4, 5])
        self.assertEqual(self.unused, [])                        # 메뉴 사진이 남지 않는다

    def test_pre_save_check_passes(self):
        self.assertTrue(self.passed)
        self.assertTrue(all(ok for _, ok, _ in self.results))

    def test_draft_links_photo_numbers(self):
        for no in (2, 3, 4, 5):
            self.assertIn("사진 {}번".format(no), self.draft)
        self.assertIn("52,000원", self.draft)

    def test_missing_photo_fails_the_gate(self):
        photos = [p for p in self.photos if p["no"] != 5]        # 아메리카노 사진을 빼고
        matches, unused = review.match_menus(self.receipt["menus"], photos)
        draft = review.render_draft(self.receipt["store"], matches,
                                    self.receipt["total"], photos)
        results, passed = review.check(self.receipt["store"], matches, unused,
                                       self.receipt["total"], photos, draft)
        self.assertFalse(passed)                                 # 검사가 저장을 막아야 한다
        failed = [name for name, ok, _ in results if not ok]
        self.assertIn("메뉴-사진 1:1 연결", failed)

    def test_total_mismatch_fails_the_gate(self):
        results, passed = review.check(self.receipt["store"], self.matches, self.unused,
                                       51000, self.photos, self.draft)
        self.assertFalse(passed)
        failed = dict((name, ok) for name, ok, _ in results)
        self.assertFalse(failed["영수증 합계 = 메뉴 합"])


if __name__ == "__main__":
    unittest.main()
