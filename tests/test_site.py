"""Tests for the generated static site (tools/build_site.py)."""

import hashlib
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_site  # noqa: E402


def tree_hashes(root):
    root = Path(root)
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            result[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.resources = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a" and data.get("href"):
            self.links.append(data["href"])
        if tag in ("img", "script", "iframe", "video", "source", "audio", "embed") and data.get("src"):
            self.resources.append((tag, data["src"]))
        if tag == "link" and data.get("href"):
            self.resources.append((tag, data["href"]))


def is_external(url):
    lowered = url.strip().lower()
    return lowered.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:"))


class SiteBuildTests(unittest.TestCase):
    def test_markdown_sources_are_supported(self):
        for path in build_site.markdown_sources():
            rel = path.relative_to(ROOT).as_posix()
            text = path.read_text(encoding="utf-8")
            resolver = build_site.Resolver("concept", str(path.parent.relative_to(ROOT)), "")
            # Raises UnsupportedMarkdown when a construct is not handled.
            build_site.convert_markdown(text, resolver, rel)

    def test_build_is_reproducible_and_docs_are_current(self):
        with tempfile.TemporaryDirectory() as td:
            first = build_site.build(Path(td) / "one")
            second = build_site.build(Path(td) / "two")
            committed = ROOT / "docs"
            self.assertTrue(committed.is_dir(), "docs/ is missing; run tools/build_site.py")
            first_hashes = tree_hashes(first)
            self.assertEqual(first_hashes, tree_hashes(second),
                             "build is not reproducible")
            self.assertEqual(first_hashes, tree_hashes(committed),
                             "docs/ is stale; run python3 tools/build_site.py")

    def test_internal_links_and_images_resolve(self):
        docs = ROOT / "docs"
        checked = 0
        for page in sorted(docs.rglob("*.html")):
            parser = LinkParser()
            parser.feed(page.read_text(encoding="utf-8"))
            targets = [("a", href) for href in parser.links] + parser.resources
            for kind, url in targets:
                if is_external(url):
                    continue
                path_part = url.split("#", 1)[0].split("?", 1)[0]
                if not path_part:
                    continue
                target = (page.parent / path_part).resolve()
                if path_part.endswith("/") or target.is_dir():
                    target = target / "index.html"
                self.assertTrue(
                    target.is_file(),
                    "%s: %s %r does not resolve to a file (%s)"
                    % (page.relative_to(docs), kind, url, target),
                )
                checked += 1
        self.assertGreater(checked, 100)

    def test_no_external_resource_loads(self):
        docs = ROOT / "docs"
        for page in sorted(docs.rglob("*.html")):
            parser = LinkParser()
            parser.feed(page.read_text(encoding="utf-8"))
            for tag, url in parser.resources:
                self.assertFalse(
                    url.strip().lower().startswith(("http://", "https://", "//")),
                    "%s loads an external resource: <%s src=%r>"
                    % (page.relative_to(docs), tag, url),
                )

    def test_third_party_record(self):
        record = (ROOT / "docs" / "assets" / "THIRD_PARTY.md").read_text(encoding="utf-8")
        self.assertIn(build_site.MERMAID_VERSION, record)
        self.assertIn(build_site.MERMAID_LICENSE, record)
        vendored = ROOT / "docs" / "assets" / "mermaid.min.js"
        self.assertTrue(vendored.is_file())
        self.assertIn(hashlib.sha256(vendored.read_bytes()).hexdigest(), record)


if __name__ == "__main__":
    unittest.main()
