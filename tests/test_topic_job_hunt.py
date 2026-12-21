"""job-hunt 주제 테스트: 6단계 실행, 글자 수, .ics 검증, 가상 데이터만."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "job-hunt"


def load_module(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hunt = load_module("topic_job_hunt", TOPIC_DIR / "run.py")


class JobHuntTopicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.posting, cls.applicant, cls.offers, cls.schedule = hunt.load_inputs()
        cls.parsed = hunt.parse_posting(cls.posting)
        cls.matches = hunt.match_requirements(cls.parsed, cls.applicant)

    def test_collect_structures_must_and_preferred(self):
        self.assertEqual(len(self.parsed["must"]), 7)
        self.assertEqual(len(self.parsed["preferred"]), 10)
        self.assertEqual(self.parsed["meta"]["company"], "폴라리스쓰리디 (Polaris3D)")
        self.assertEqual(self.parsed["meta"]["position"], "임베디드 펌웨어 엔지니어")

    def test_match_links_facts_and_marks_gaps(self):
        self.assertEqual(len(self.matches), 17)
        counts = {k: sum(1 for r in self.matches if r["status"] == k) for k in ("충족", "부분", "공백")}
        self.assertEqual(counts, {"충족": 14, "부분": 1, "공백": 2})
        safety = [r for r in self.matches if "기능안전" in r["requirement"]][0]
        self.assertEqual(safety["status"], "공백")
        self.assertIn("G-01", [g["id"] for g in safety["gaps"]])

    def test_jasoseol_exact_length_and_fact_numbers(self):
        text, length = hunt.build_jasoseol(self.applicant)
        self.assertEqual(length, len(text))
        self.assertEqual(length, 491)
        self.assertGreaterEqual(length, 450)
        self.assertLessEqual(length, 500)
        for token in ("6주", "1.5주", "75%", "42%", "11%", "180ms", "22ms", "3.2%", "0.2%", "68건"):
            self.assertIn(token, text)

    def test_short_answers_in_range_and_five_item_checklist(self):
        answers = hunt.build_short_answers()
        self.assertEqual([a["length"] for a in answers], [188, 285, 147])
        for item in answers:
            low, high = item["range"]
            self.assertTrue(low <= len(item["text"]) <= high)
        self.assertEqual(len(hunt.CHECKLIST_ITEMS), 5)
        checklist = hunt.render_checklist()
        for idx in range(1, 6):
            self.assertIn("| %d |" % idx, checklist)

    def test_interview_has_five_questions_fact_links_and_gap_warning(self):
        text = hunt.build_interview(self.applicant)
        self.assertEqual(len(hunt.INTERVIEW_QUESTIONS), 5)
        self.assertIn("공백 경고", text)
        self.assertIn("ISO 13849", text)
        self.assertIn("PIO", text)
        fact_ids = {fact["id"] for fact in self.applicant["facts"]}
        for item in hunt.INTERVIEW_QUESTIONS:
            self.assertTrue(item["facts"])
            for fact_id in item["facts"]:
                self.assertIn(fact_id, fact_ids)
                self.assertIn("[%s]" % fact_id, text)

    def test_offer_compare_totals_commute_and_weighted_score(self):
        results, winner = hunt.compare_offers(self.offers)
        self.assertEqual(winner, "A")
        self.assertEqual(results["A"]["two_year_total"], 13440)
        self.assertEqual(results["B"]["two_year_total"], 12600)
        self.assertEqual(results["A"]["commute_weekly_hours"], 9.2)
        self.assertEqual(results["B"]["commute_weekly_hours"], 3.5)
        self.assertAlmostEqual(results["A"]["weighted"], 3.75, places=2)
        self.assertAlmostEqual(results["B"]["weighted"], 2.75, places=2)

    def test_ics_shape_folding_and_validator(self):
        data = hunt.build_ics(self.schedule)
        self.assertTrue(data.endswith(b"\r\n"))
        self.assertEqual(data.replace(b"\r\n", b"").find(b"\n"), -1)
        for raw in data.split(b"\r\n")[:-1]:
            self.assertLessEqual(len(raw), 75)
            raw.decode("utf-8")
        info = hunt.validate_ics(data)
        self.assertEqual(info["events"], 3)
        self.assertEqual(info["alarms"], 5)
        self.assertIn("BEGIN:VTIMEZONE".encode("utf-8"), data)
        self.assertIn(b"TZID:Asia/Seoul", data)
        self.assertLessEqual(info["max_line_bytes"], 75)
        bad = data.replace(b"BEGIN:VCALENDAR\r\n", b"BEGIN:VCALENDAR\r\nX-LONG:" + b"A" * 80 + b"\r\n")
        with self.assertRaises(ValueError):
            hunt.validate_ics(bad)

    def test_run_pipeline_twice_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            first_dir = Path(td) / "one"
            second_dir = Path(td) / "two"
            first = hunt.run_pipeline(out_dir=first_dir)
            second = hunt.run_pipeline(out_dir=first_dir)
            hunt.run_pipeline(out_dir=second_dir)
            self.assertEqual(first["jasoseol_len"], second["jasoseol_len"])
            names = ("requirements.md", "match.md", "jasoseol_ko.md", "form_answers.md",
                     "submission_checklist.md", "interview_prep.md", "offer_compare.md",
                     "calendar.md", "schedule.ics")
            for name in names:
                self.assertTrue((first_dir / name).is_file(), "missing %s" % name)
                self.assertEqual((first_dir / name).read_bytes(), (second_dir / name).read_bytes())

    def test_committed_samples_exist_and_match_run(self):
        sample_dir = TOPIC_DIR / "sample"
        with tempfile.TemporaryDirectory() as td:
            hunt.run_pipeline(out_dir=Path(td))
            for name in ("requirements.md", "match.md", "jasoseol_ko.md", "form_answers.md",
                         "submission_checklist.md", "interview_prep.md", "offer_compare.md",
                         "calendar.md", "schedule.ics"):
                sample = sample_dir / name
                self.assertTrue(sample.is_file(), "missing sample/%s" % name)
                self.assertEqual(sample.read_bytes(), (Path(td) / name).read_bytes(),
                                 "sample/%s differs from run.py output" % name)
        for name in ("01-collect.png", "02-write.png", "03-apply.png",
                     "04-interview.png", "05-offer.png", "06-calendar.png"):
            self.assertTrue((sample_dir / "steps" / name).is_file(), "missing sample/steps/%s" % name)

    def test_no_private_names_hosts_or_paths(self):
        banned = ("tailnet", "macmini", "~/Workspace", "/Users/", "hih-", "hih ", "gint",
                  "amaranth", "inhyeok", "황인혁", "건국대", "konkuk", "hwanginhyeok")
        for path in sorted(TOPIC_DIR.rglob("*")):
            if path.is_file() and path.suffix.lower() in (".md", ".py", ".json", ".ics", ".txt"):
                blob = path.read_text(encoding="utf-8")
                lowered = blob.lower()
                for token in banned:
                    self.assertNotIn(token.lower(), lowered,
                                     "%s contains banned token %r" % (path, token))


if __name__ == "__main__":
    unittest.main()
