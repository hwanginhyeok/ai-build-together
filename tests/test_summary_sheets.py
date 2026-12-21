"""Tests for the 13-field project summary sheets (t724)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_site  # noqa: E402

SUMMARY_LABELS = [
    "제목",
    "한 줄 개요",
    "설명",
    "이런 분께",
    "결과물",
    "필요한 것",
    "예상 비용",
    "난이도",
    "3시간 범위",
    "그다음 단계",
    "배우는 개념",
    "주의할 점",
    "구성도·예시",
]


class SummarySheetTests(unittest.TestCase):
    def test_every_topic_has_13_labels_in_order(self):
        for topic in build_site.TOPICS:
            slug = topic["slug"]
            path = ROOT / "topics" / slug / "README.md"
            md = path.read_text(encoding="utf-8")
            before, after, section = build_site.split_summary_section(md)
            self.assertIsNotNone(section, "%s: missing '## 프로젝트 요약표'" % slug)
            # Section sits under the opening description and before the diagram.
            self.assertIn("## 실제 시스템 구성도", after,
                          "%s: summary is not before '## 실제 시스템 구성도'" % slug)
            rows = build_site.parse_summary_rows(section)
            labels = [label for label, _content in rows]
            self.assertEqual(labels, SUMMARY_LABELS, "%s: wrong labels/order" % slug)
            for label, content in rows:
                self.assertTrue(content.strip(),
                                "%s: empty content for %s" % (slug, label))

    def test_summary_overview_links_all_topics(self):
        md = (ROOT / "topics" / "SUMMARY.md").read_text(encoding="utf-8")
        for topic in build_site.TOPICS:
            self.assertIn("(%s/README.md)" % topic["slug"], md,
                          "SUMMARY.md does not link %s" % topic["slug"])

    def test_template_has_13_labels(self):
        md = (ROOT / "topics" / "_summary-template.md").read_text(encoding="utf-8")
        for label in SUMMARY_LABELS:
            self.assertIn("| %s |" % label, md)

    def test_site_renders_summary_table_and_overview(self):
        docs = ROOT / "docs"
        page = (docs / "topics" / "news-shorts" / "index.html").read_text(encoding="utf-8")
        self.assertIn('class="summary-sheet"', page)
        self.assertIn('class="summary-table"', page)
        self.assertIn("프로젝트 요약표", page)
        overview = docs / "topics" / "summary" / "index.html"
        self.assertTrue(overview.is_file(), "overview page is missing")
        overview_text = overview.read_text(encoding="utf-8")
        for topic in build_site.TOPICS:
            self.assertIn(topic["slug"], overview_text)
        index = (docs / "topics" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="summary/"', index)


if __name__ == "__main__":
    unittest.main()
