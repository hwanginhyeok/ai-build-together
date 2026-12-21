"""Tests for the single-file offline lecture builder (tools/build_lecture.py)."""

import hashlib
import re
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_lecture  # noqa: E402
import build_site  # noqa: E402


class ResourceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources = []
        self.hrefs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get("id"):
            self.ids.add(data["id"])
        if tag == "a" and data.get("href"):
            self.hrefs.append(data["href"])
        if tag in ("img", "script", "iframe", "video", "source", "audio", "embed") and data.get("src"):
            self.resources.append((tag, data["src"]))
        if tag == "link" and data.get("href"):
            self.resources.append((tag, data["href"]))


class LectureBuildTests(unittest.TestCase):
    def test_build_is_reproducible_and_lecture_is_current(self):
        committed = ROOT / "lecture" / "ai-build-together-lecture.html"
        self.assertTrue(committed.is_file(), "lecture/ai-build-together-lecture.html is missing; run tools/build_lecture.py")
        with tempfile.TemporaryDirectory() as td:
            first, n1 = build_lecture.build_lecture(Path(td) / "one.html")
            second, n2 = build_lecture.build_lecture(Path(td) / "two.html")
            self.assertEqual(n1, n2)
            h1 = hashlib.sha256(first.read_bytes()).hexdigest()
            h2 = hashlib.sha256(second.read_bytes()).hexdigest()
            hc = hashlib.sha256(committed.read_bytes()).hexdigest()
            self.assertEqual(h1, h2, "build_lecture is not reproducible")
            self.assertEqual(h1, hc, "lecture HTML is stale; run python3 tools/build_lecture.py")

    def test_no_external_resources_and_internal_jumps_resolve(self):
        text = (ROOT / "lecture" / "ai-build-together-lecture.html").read_text(encoding="utf-8")
        parser = ResourceParser()
        parser.feed(text)
        for tag, url in parser.resources:
            self.assertFalse(
                url.strip().lower().startswith(("http://", "https://", "//")),
                "Lecture loads an external resource: <%s src=%r>" % (tag, url),
            )
            if tag == "img":
                self.assertTrue(url.startswith("data:"), "Image not inlined: %r" % url[:60])

        # Internal #id jumps resolve
        for href in parser.hrefs:
            if href.startswith("#") and len(href) > 1:
                self.assertIn(href[1:], parser.ids, "Broken internal jump: %s" % href)

        # data-jump indices are within slide count
        slide_count = len(list(build_lecture.SLIDE_RE.finditer(text)))
        for m in re.finditer(r'data-jump="(\d+)"', text):
            idx = int(m.group(1))
            self.assertGreaterEqual(idx, 0)
            self.assertLess(idx, slide_count)

    def test_original_images_documented_and_sourced_on_slides(self):
        orig_dir = ROOT / "slides" / "img" / "original"
        sources_md = (orig_dir / "SOURCES.md").read_text(encoding="utf-8")
        deck = (ROOT / "slides" / "index.html").read_text(encoding="utf-8")
        slides = list(build_lecture.SLIDE_RE.finditer(deck))
        self.assertEqual(len(slides), 54)
        self.assertNotIn("sources #", deck, "Slides must cite name/title/date/domain, not 'sources #'")

        img_files = sorted(p for p in orig_dir.iterdir() if p.is_file() and p.name != "SOURCES.md")
        self.assertGreaterEqual(len(img_files), 1)
        for img in img_files:
            self.assertIn(img.name, sources_md, "%s missing from SOURCES.md" % img.name)
            rel = "img/original/" + img.name
            referencing = [m.group(0) for m in slides if rel in m.group(0)]
            self.assertTrue(referencing, "%s is not used on any slide in slides/index.html" % rel)
            for slide_html in referencing:
                self.assertIn('class="slide-src"', slide_html, "%s slide missing .slide-src line" % rel)

    def test_topics_summaries_and_source_appendix_present(self):
        text = (ROOT / "lecture" / "ai-build-together-lecture.html").read_text(encoding="utf-8")
        for topic in build_site.TOPICS:
            slug = topic["slug"]
            self.assertIn('id="topic-%s"' % slug, text)
            self.assertIn('id="topic-%s-steps"' % slug, text)
            self.assertIn('id="summary-%s-1"' % slug, text)
            self.assertIn('id="summary-%s-2"' % slug, text)
        self.assertIn('id="appendix-sources"', text)
        self.assertIn('id="toc-modal"', text)
        self.assertIn('id="notes-panel"', text)
        self.assertIn("openLb(", text)
        self.assertNotIn('<span class="ag-title">1 · ', text)
        self.assertIn('@media print', text)

    def test_job_hunt_topic_slides_slide3_cards_and_winners(self):
        deck = (ROOT / "slides" / "index.html").read_text(encoding="utf-8")
        cards = re.findall(r'<a class="type-card" href="#([^"]+)">', deck)
        self.assertEqual(len(cards), 7)
        self.assertEqual(cards[0], "topic-job-hunt")
        slides = list(build_lecture.SLIDE_RE.finditer(deck))
        by_id = {}
        for match in slides:
            id_m = build_lecture.ID_RE.search(match.group(1))
            if id_m:
                by_id[id_m.group(1)] = match.group(0)
        for sid in ("topic-job-hunt", "topic-job-hunt-steps", "s-job-hunt-ai"):
            self.assertIn(sid, by_id)
            self.assertIn('class="slide-src"', by_id[sid], "%s missing source line" % sid)
        self.assertIn('data-topic="job-hunt"', by_id["topic-job-hunt-steps"])
        self.assertIn("lightbox", deck)
        ai = by_id["s-job-hunt-ai"]
        for token in ("어떤 AI를 어디에 쓰나", "Gemini 4.17", "Claude 4.50",
                      "491자", "573자", "188 / 285 / 147자", "1억 3,440만",
                      "9.2h", "VTIMEZONE"):
            self.assertIn(token, ai)
        self.assertEqual(build_site.TOPICS[0]["slug"], "job-hunt")
        lecture = (ROOT / "lecture" / "ai-build-together-lecture.html").read_text(encoding="utf-8")
        self.assertLess(lecture.index('id="topic-job-hunt"'), lecture.index('id="topic-news-shorts"'))
        self.assertIn('id="summary-job-hunt-1"', lecture)
        self.assertIn('id="summary-job-hunt-2"', lecture)
        self.assertIn('id="s-job-hunt-ai"', lecture)
        self.assertNotIn("실제로 만들어 둔 시스템 11선", deck)

    def test_combined_slide_numbers_summary_labels_and_privacy_copy(self):
        text = (ROOT / "lecture" / "ai-build-together-lecture.html").read_text(encoding="utf-8")
        slides = list(build_lecture.SLIDE_RE.finditer(text))
        id_to_num = {}
        for idx, m in enumerate(slides, 1):
            id_m = build_lecture.ID_RE.search(m.group(1))
            if id_m:
                id_to_num[id_m.group(1)] = idx

        # Source appendix maps base-deck topic slide numbers (32 -> combined, 36 -> combined)
        appendix_html = "".join(
            m.group(0) for m in slides if 'id="appendix-sources' in m.group(1)
        )
        self.assertIn("%d (scheduled-posting)" % id_to_num["topic-scheduled-posting"], appendix_html)
        self.assertIn("%d (trading-journal)" % id_to_num["topic-trading-journal"], appendix_html)
        self.assertNotIn("32 (scheduled-posting)", appendix_html)
        self.assertNotIn("36 (trading-journal)", appendix_html)

        # Summary sheets do not say "아래 구성도"
        summary_html = "".join(
            m.group(0) for m in slides if 'data-summary-for=' in m.group(1)
        )
        self.assertNotIn("아래 구성도", summary_html)
        self.assertNotIn("아래 실제 시스템 구성도", summary_html)
        self.assertIn("앞 장의 구성도", summary_html)
        self.assertIn("앞 장의 시스템 구성도", summary_html)

        # No public-repo claim, no section-as-장 labels, and 1..8 numbering (no 0..7)
        self.assertNotIn("공개 저장소", text)
        self.assertNotIn("모든 자료는 공개입니다", text)
        self.assertNotIn("개념 (0–7장)", text)
        self.assertNotIn("개념 (0–7부)", text)
        self.assertIn("개념 (1–9부)", text)
        self.assertIn('id="topic-my-toolbox"', text)
        self.assertIn('id="topic-my-toolbox-steps"', text)
        self.assertIn('id="s-toolbox-git"', text)
        self.assertIn('id="s-toolbox-card-board"', text)
        self.assertIn('id="s-toolbox-practice"', text)
        self.assertNotIn("0부", text)
        self.assertNotIn("2장(LLM 작동)", text)
        self.assertNotIn("원리(2장)", text)
        self.assertNotIn("0장의 여섯 유형", text)

    def test_no_prefers_color_scheme_and_light_color_scheme(self):
        targets = [ROOT / "index.html"]
        for d in ("slides", "lecture", "docs", "tools"):
            for p in sorted((ROOT / d).rglob("*")):
                if p.is_file() and p.suffix.lower() in (".html", ".css", ".py", ".md", ".js"):
                    targets.append(p)
        for p in targets:
            content = p.read_text(encoding="utf-8")
            self.assertNotIn(
                "prefers-color-scheme",
                content,
                "%s must not contain prefers-color-scheme" % p.relative_to(ROOT),
            )
        for p in (
            ROOT / "index.html",
            ROOT / "slides" / "index.html",
            ROOT / "lecture" / "ai-build-together-lecture.html",
            ROOT / "docs" / "assets" / "site.css",
            ROOT / "docs" / "slides" / "index.html",
        ):
            self.assertIn("color-scheme: light;", p.read_text(encoding="utf-8"), "%s missing color-scheme: light" % p)


if __name__ == "__main__":
    unittest.main()
