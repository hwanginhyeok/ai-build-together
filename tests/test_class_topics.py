"""Tests for the single-source class topic cards and the builder export."""

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import export_class_topics  # noqa: E402

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def tree_hashes(root):
    root = Path(root)
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            result[path.relative_to(root).as_posix()] = hashlib.sha256(
                path.read_bytes()).hexdigest()
    return result


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.meta = export_class_topics.load_metadata(ROOT / "topics" / "class-cards.json")

    def test_metadata_covers_every_topic_directory_exactly(self):
        order = self.meta["order"]
        self.assertEqual(len(order), 14)
        self.assertEqual(len(set(order)), 14)
        dirs = sorted(p.name for p in (ROOT / "topics").iterdir() if p.is_dir())
        self.assertEqual(sorted(order), dirs)
        self.assertEqual(sorted(self.meta["cards"]), dirs)
        self.assertIn(self.meta["toolbox"], order)
        self.assertEqual(order[-1], "my-toolbox")

    def test_all_source_images_exist_are_png_and_alts_non_empty(self):
        for slug in self.meta["order"]:
            card = self.meta["cards"][slug]
            src = ROOT / card["source_image"]
            self.assertTrue(src.is_file(), "%s: missing %s" % (slug, card["source_image"]))
            self.assertEqual(src.read_bytes()[:8], PNG_SIGNATURE, "%s: not PNG" % slug)
            self.assertTrue(card["image_alt"].strip(), "%s: empty alt" % slug)


class ReadmeParserTests(unittest.TestCase):
    def test_title_and_line_parse_for_all_topics(self):
        meta = export_class_topics.load_metadata(ROOT / "topics" / "class-cards.json")
        for slug in meta["order"]:
            title, line = export_class_topics.parse_topic_readme(
                ROOT / "topics" / slug / "README.md")
            self.assertTrue(title)
            self.assertTrue(line)
            self.assertNotIn("**", title)
            self.assertNotIn("**", line)

    def test_bad_or_missing_rows_refuse(self):
        cases = {
            "no heading": "# 제목\n\n| 칸 | 내용 |\n| --- | --- |\n",
            "missing title": ("## 프로젝트 요약표\n\n| 칸 | 내용 |\n| --- | --- |\n"
                              "| 한 줄 개요 | 개요 |\n"),
            "empty line": ("## 프로젝트 요약표\n\n| 칸 | 내용 |\n| --- | --- |\n"
                           "| 제목 | 제목 |\n| 한 줄 개요 |  |\n"),
        }
        for name, text in cases.items():
            with tempfile.TemporaryDirectory() as td:
                path = Path(td) / "README.md"
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(export_class_topics.ExportError, msg=name):
                    export_class_topics.parse_topic_readme(path)

    def test_bold_markdown_is_stripped(self):
        text = ("## 프로젝트 요약표\n\n| 칸 | 내용 |\n| --- | --- |\n"
                "| **제목** | **굵은 제목** |\n| 한 줄 개요 | `코드 개요` |\n")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "README.md"
            path.write_text(text, encoding="utf-8")
            title, line = export_class_topics.parse_topic_readme(path)
        self.assertEqual(title, "굵은 제목")
        self.assertEqual(line, "코드 개요")


class ManifestExportTests(unittest.TestCase):
    def test_manifest_export_is_valid_deterministic_and_ordered(self):
        meta = export_class_topics.load_metadata(ROOT / "topics" / "class-cards.json")
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "manifest.json"
            first = export_class_topics.export(
                manifest_path=out, builder_root=None, metadata_path=None)
            first_bytes = out.read_bytes()
            second = export_class_topics.export(
                manifest_path=out, builder_root=None, metadata_path=None)
            self.assertEqual(first_bytes, out.read_bytes())
            del second
            data = json.loads(first_bytes.decode("utf-8"))
            self.assertEqual(data["version"], 1)
            self.assertEqual(data["lesson_count"], 13)
            self.assertEqual(data["toolbox"], "my-toolbox")
            self.assertEqual([c["slug"] for c in data["cards"]], meta["order"])
            self.assertEqual([c["slug"] for c in first["cards"]], meta["order"])
            self.assertEqual(sum(1 for c in data["cards"] if c["toolbox"]), 1)
            for card in data["cards"]:
                self.assertEqual(
                    sorted(card),
                    ["image_alt", "image_source", "line", "slug", "title", "toolbox"],
                )


class BuilderExportTests(unittest.TestCase):
    def test_builder_root_receives_ts_images_and_manifest_copy(self):
        meta = export_class_topics.load_metadata(ROOT / "topics" / "class-cards.json")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            builder = tmp / "builder"
            builder.mkdir()
            manifest_out = tmp / "manifest.json"
            export_class_topics.export(manifest_out, builder)
            first_tree = tree_hashes(builder)

            ts = (builder / "src" / "data" / "lesson-topics.ts").read_text(encoding="utf-8")
            self.assertIn("export interface LessonTopic {", ts)
            array_part = ts.split("export const lessonTopics: LessonTopic[] = [", 1)[1].split("];", 1)[0]
            self.assertEqual(array_part.count("slug:"), 13)
            toolbox_part = ts.split("export const toolboxTopic: LessonTopic = {", 1)[1]
            self.assertEqual(toolbox_part.count("slug:"), 1)
            self.assertIn("image: '/media/class/topics/my-toolbox.png'", toolbox_part)
            manifest_copy = builder / "src" / "data" / "lesson-topics.manifest.json"
            self.assertEqual(manifest_copy.read_bytes(), manifest_out.read_bytes())

            media = builder / "public" / "media" / "class" / "topics"
            self.assertEqual(len(list(media.glob("*.png"))), 14)
            for slug in meta["order"]:
                src = ROOT / meta["cards"][slug]["source_image"]
                copied = media / ("%s.png" % slug)
                self.assertEqual(copied.read_bytes(), src.read_bytes(), slug)

            export_class_topics.export(manifest_out, builder)
            self.assertEqual(first_tree, tree_hashes(builder))

    def test_export_refuses_missing_builder_root_and_invalid_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            missing = tmp / "nope"
            with self.assertRaises(export_class_topics.ExportError):
                export_class_topics.export(tmp / "manifest.json", missing)

            builder = tmp / "builder"
            builder.mkdir()
            bad = json.loads((ROOT / "topics" / "class-cards.json").read_text(encoding="utf-8"))
            bad["cards"]["news-shorts"]["image_alt"] = ""
            bad_meta = tmp / "class-cards.json"
            bad_meta.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(export_class_topics.ExportError):
                export_class_topics.export(
                    tmp / "manifest.json", builder, metadata_path=bad_meta)

            duplicate = json.loads((ROOT / "topics" / "class-cards.json").read_text(encoding="utf-8"))
            duplicate["order"].append("news-shorts")
            dup_meta = tmp / "dup-cards.json"
            dup_meta.write_text(json.dumps(duplicate, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(export_class_topics.ExportError):
                export_class_topics.export(
                    tmp / "manifest.json", builder, metadata_path=dup_meta)

            non_png = json.loads((ROOT / "topics" / "class-cards.json").read_text(encoding="utf-8"))
            non_png["cards"]["news-shorts"]["source_image"] = "topics/news-shorts/run.py"
            png_meta = tmp / "non-png-cards.json"
            png_meta.write_text(json.dumps(non_png, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(export_class_topics.ExportError):
                export_class_topics.export(
                    tmp / "manifest.json", builder, metadata_path=png_meta)

    def test_cli_refuses_unknown_arg_and_missing_builder_root(self):
        with tempfile.TemporaryDirectory() as td:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = export_class_topics.main(["--bogus"])
            self.assertEqual(code, 2)
            self.assertEqual(len(err.getvalue().strip().splitlines()), 1)

            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = export_class_topics.main([
                    "--manifest", str(Path(td) / "manifest.json"),
                    "--builder-root", str(Path(td) / "missing"),
                ])
            self.assertEqual(code, 2)
            self.assertEqual(len(err.getvalue().strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
