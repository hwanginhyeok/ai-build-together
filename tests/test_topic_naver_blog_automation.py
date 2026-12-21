"""naver-blog-automation 주제 테스트: 페르소나·댓글 게이트·노출·성장·샘플 일치."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "naver-blog-automation"


def load_module(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


nba = load_module("topic_naver_blog_automation", TOPIC_DIR / "run.py")

SAMPLE_FILES = [
    "persona.json",
    "comment-gate.json",
    "exposure.json",
    "growth.md",
    "naver-blog-automation.md",
    "preview.png",
]


class NaverBlogAutomationTopicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.persona = nba.extract_persona(
            [path.read_text(encoding="utf-8") for path in nba.PERSONA_FILES])
        cls.comments = nba.load_json(nba.COMMENTS_FILE)
        cls.candidates = nba.load_json(nba.CANDIDATES_FILE)
        cls.state = nba.load_json(nba.STATE_FILE)

    def test_persona_stats_from_two_samples_are_deterministic(self):
        self.assertEqual(self.persona["documents"], 2)
        self.assertEqual(self.persona["sentences"], 10)
        self.assertEqual(self.persona["endings"], {"해요체": 6, "합니다체": 4, "기타": 0})
        self.assertEqual(self.persona["avg_sentence_length"], 19.0)
        self.assertEqual(self.persona["emoji_count"], 1)
        self.assertEqual(self.persona["identity_terms"], ["demo-blog"])
        again = nba.extract_persona(
            [path.read_text(encoding="utf-8") for path in nba.PERSONA_FILES])
        self.assertEqual(self.persona, again)

    def test_comment_triage_classifies_question_praise_spam(self):
        classes = [nba.classify_comment(comment["text"]) for comment in self.comments]
        self.assertEqual(classes, ["question", "praise", "spam"])

    def test_reply_strips_markup_and_polite_guard_rejects_banmal(self):
        accepted, rejected = nba.prepare_reply("question", self.persona, self.candidates)
        self.assertEqual(rejected[0]["reason"], "comment_polite_guard")
        self.assertEqual(accepted["text"],
                         "그 부분은 미리보기 단계에서 preview.png로 만들고 승인 뒤에 공식 경로로 발행해요.")
        self.assertTrue(accepted["markup_stripped"])
        self.assertNotIn("**", accepted["text"])
        self.assertNotIn("`", accepted["text"])
        self.assertTrue(nba.is_polite(accepted["text"]))
        self.assertFalse(nba.is_polite("질문 고마워, 그건 나중에 알려줄게"))
        self.assertTrue(nba.persona_identity_leak("demo-blog 글입니다", self.persona))

    def test_approval_digest_is_bound_to_comment_id_post_url_and_text(self):
        comment = self.comments[0]
        text = "그 부분은 미리보기 단계에서 preview.png로 만들고 승인 뒤에 공식 경로로 발행해요."
        digest = nba.reply_digest(comment["comment_id"], comment["post_url"], text)
        self.assertEqual(len(digest), 64)
        approval = {"comment_id": comment["comment_id"],
                    "post_url": comment["post_url"], "digest": digest}
        self.assertIsNone(nba.check_approval(comment, text, approval))
        self.assertEqual(nba.check_approval(comment, text + " (수정)", approval), "digest_mismatch")
        self.assertEqual(nba.check_approval(comment, text, None), "not_approved")
        wrong_comment = dict(comment, comment_id="c-9999")
        self.assertEqual(nba.check_approval(wrong_comment, text, approval), "digest_mismatch")
        wrong_url = dict(comment, post_url=comment["post_url"] + "?x=1")
        self.assertEqual(nba.check_approval(wrong_url, text, approval), "digest_mismatch")

    def test_daily_cap_counts_posted_and_unknown_and_enforces_interval(self):
        base = "2026-12-21T09:%02d:00+09:00"
        attempts = [
            {"post_url": "u", "comment_id": "c1", "status": "posted",
             "finished_at": base % 0},
            {"post_url": "u", "comment_id": "c2", "status": "unknown",
             "started_at": base % 10},
        ]
        reason, counted = nba.check_limits(attempts, "2026-12-21T09:11:00+09:00")
        self.assertEqual(reason, "comment_interval_not_elapsed")
        self.assertEqual(counted, 2)
        reason, counted = nba.check_limits(attempts, "2026-12-21T09:15:00+09:00")
        self.assertIsNone(reason)
        self.assertEqual(counted, 2)
        attempts.append({"post_url": "u", "comment_id": "c3", "status": "posted",
                         "finished_at": "2026-12-21T09:20:00+09:00"})
        reason, counted = nba.check_limits(attempts, "2026-12-21T12:00:00+09:00")
        self.assertEqual(reason, "comment_daily_cap_reached")
        self.assertEqual(counted, 3)
        only_unknown = [{"post_url": "u", "comment_id": "c9", "status": "unknown",
                         "started_at": "2026-12-21T09:10:00+09:00"}]
        reason, counted = nba.check_limits(only_unknown, "2026-12-21T12:00:00+09:00",
                                           max_per_day=1)
        self.assertEqual(reason, "comment_daily_cap_reached")
        self.assertEqual(counted, 1)

    def test_once_only_blocks_any_prior_attempt_on_same_comment(self):
        post_url = self.comments[0]["post_url"]
        attempts = [
            {"post_url": post_url, "comment_id": "c-1", "status": "unknown"},
            {"post_url": post_url, "comment_id": "c-2", "status": "started"},
            {"post_url": post_url, "comment_id": "c-3", "status": "posted"},
        ]
        self.assertEqual(nba.check_once_only(attempts, post_url, "c-1"), "comment_outcome_unknown")
        self.assertEqual(nba.check_once_only(attempts, post_url, "c-2"), "comment_in_progress")
        self.assertEqual(nba.check_once_only(attempts, post_url, "c-3"), "comment_already_posted")
        self.assertIsNone(nba.check_once_only(attempts, post_url, "c-4"))
        self.assertIsNone(nba.check_once_only(attempts, "https://blog.naver.com/demo-blog/999", "c-1"))

    def test_new_comment_success_requires_new_entry_with_exact_text(self):
        expected = "승인된 답글 본문이에요."
        before = ["c-0900", "c-0910"]
        after = [
            {"comment_id": "c-0900", "text": expected},
            {"comment_id": "c-1200", "text": "**" + expected + "**"},
        ]
        result = nba.check_new_comment(before, after, expected)
        self.assertEqual(result, {"status": "posted", "posted_comment_id": "c-1200",
                                  "matched_new_entry": True})
        existing_only = [{"comment_id": "c-0900", "text": expected}]
        result = nba.check_new_comment(before, existing_only, expected)
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["matched_new_entry"])
        substring_only = after[:1] + [{"comment_id": "c-1300", "text": expected + " 추가"}]
        result = nba.check_new_comment(before, substring_only, expected)
        self.assertEqual(result["status"], "unknown")

    def test_exposure_ranking_from_fixture(self):
        html_text = nba.SEARCH_FILE.read_text(encoding="utf-8")
        results = nba.parse_search_results(html_text)
        self.assertEqual([item["url"] for item in results], [
            "https://blog.naver.com/demo-blog/88",
            "https://blog.naver.com/demo-blog/92",
            "https://blog.naver.com/demo-blog/101",
            "https://blog.naver.com/other-demo/55",
            "https://blog.naver.com/other-demo/77",
        ])
        self.assertEqual([item["rank"] for item in results], [1, 2, 3, 4, 5])
        report = nba.exposure_report(html_text, nba.TARGET_URL)
        self.assertEqual(report["rank"], 3)
        self.assertIsNone(report["warning"])
        top2 = nba.exposure_report(html_text, nba.TARGET_URL, top_n=2)
        self.assertEqual(top2["warning"], "exposure_missing")
        missing = nba.exposure_report(html_text, "https://blog.naver.com/demo-blog/999")
        self.assertIsNone(missing["rank"])
        self.assertEqual(missing["warning"], "exposure_missing")

    def test_run_demo_outputs_are_deterministic_and_match_samples(self):
        sample_dir = TOPIC_DIR / "sample"
        with tempfile.TemporaryDirectory() as td:
            first_dir = Path(td) / "one"
            second_dir = Path(td) / "two"
            first = nba.run_demo(out_dir=first_dir)
            nba.run_demo(out_dir=second_dir)
            self.assertEqual(first["persona"], self.persona)
            for name in SAMPLE_FILES:
                path = first_dir / name
                self.assertTrue(path.is_file(), "missing generated %s" % name)
                self.assertEqual(path.read_bytes(), (second_dir / name).read_bytes(),
                                 "%s is not deterministic" % name)
                sample = sample_dir / name
                self.assertTrue(sample.is_file(), "missing sample/%s" % name)
                self.assertEqual(sample.read_bytes(), path.read_bytes(),
                                 "sample/%s differs from run.py output" % name)
        gate = first["gate"]
        self.assertEqual(gate["summary"]["total_comments"], 3)
        self.assertEqual(gate["summary"]["question"], 1)
        self.assertEqual(gate["summary"]["praise"], 1)
        self.assertEqual(gate["summary"]["spam"], 1)
        self.assertEqual(gate["summary"]["skipped_spam"], 1)
        self.assertEqual(gate["summary"]["posted"], 1)
        self.assertEqual(gate["summary"]["blocked"], 1)
        self.assertEqual(gate["summary"]["counted_today_final"], 3)
        self.assertEqual(gate["once_only_check"]["result"], "comment_outcome_unknown")
        by_class = {entry["classification"]: entry for entry in gate["results"]}
        self.assertEqual(by_class["question"]["approval"]["wrong_digest_check"], "digest_mismatch")
        self.assertEqual(by_class["question"]["candidates_rejected"][0]["reason"],
                         "comment_polite_guard")
        self.assertEqual(by_class["question"]["status"], "posted")
        self.assertEqual(by_class["praise"]["status"], "blocked")
        reasons = [check["result"] for check in by_class["praise"]["gate_checks"]]
        self.assertIn("comment_interval_not_elapsed", reasons)
        self.assertIn("comment_daily_cap_reached", reasons)
        self.assertEqual(by_class["spam"]["status"], "skipped")

    def test_growth_report_content(self):
        with tempfile.TemporaryDirectory() as td:
            result = nba.run_demo(out_dir=Path(td))
        snapshot = result["growth"]
        self.assertEqual(snapshot["period"], {"from": "2026-12-18", "to": "2026-12-20"})
        self.assertEqual(snapshot["totals"], {"views": 580, "likes": 44, "comments": 11})
        self.assertEqual(snapshot["top_posts"][0]["url"], "https://blog.naver.com/demo-blog/101")
        self.assertEqual(snapshot["top_posts"][0]["views"], 170)
        markdown = result["growth_md"]
        self.assertIn("# 성장 리포트 (데모)", markdown)
        self.assertIn("| 조회 | 580 |", markdown)
        self.assertIn("| 1 | 2026-12-20 | https://blog.naver.com/demo-blog/101 | 170 | 14 | 4 |", markdown)
        self.assertIn("대상 글 순위: 3위", markdown)
        self.assertIn("| 1 | 1 | 1 |", markdown)

    def test_sample_step_images_exist(self):
        steps = TOPIC_DIR / "sample" / "steps"
        for name in ("01-persona.png", "02-comment-gate.png", "03-exposure.png",
                     "04-growth.png", "05-boundary.png"):
            path = steps / name
            self.assertTrue(path.is_file(), "missing sample/steps/%s" % name)
            self.assertGreater(path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
