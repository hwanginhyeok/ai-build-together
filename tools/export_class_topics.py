#!/usr/bin/env python3
"""Build the class topic card manifest and export it to the builder site.

Standard library only (Python 3.9+). Run from anywhere:

    python3 tools/export_class_topics.py --manifest topics/manifest.json [--builder-root DIR]

The single source is topics/class-cards.json (card order, images, alt text)
plus each topic README's summary table (title, one-line description).
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_METADATA = ROOT / "topics" / "class-cards.json"
DEFAULT_MANIFEST = ROOT / "topics" / "manifest.json"
SUMMARY_HEADING = "## 프로젝트 요약표"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ExportError(Exception):
    """User-facing validation error (one Korean line, exit 2)."""


def _fail(message):
    raise ExportError(message)


def _strip_md(text):
    s = text.strip()
    changed = True
    while changed and s:
        changed = False
        for mark in ("**", "__", "`", "*"):
            if len(s) > len(mark) * 2 and s.startswith(mark) and s.endswith(mark):
                s = s[len(mark):-len(mark)].strip()
                changed = True
    return s.replace("**", "").replace("__", "").strip()


def _split_row(line):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [cell.strip() for cell in body.split("|")]


def parse_topic_readme(path):
    """Return (title, line) from the first `## 프로젝트 요약표` table rows."""
    path = Path(path)
    if not path.is_file():
        _fail("토픽 README가 없습니다: %s" % path)
    lines = path.read_text(encoding="utf-8").splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == SUMMARY_HEADING:
            start = i
            break
    if start is None:
        _fail("%s: '%s' 표가 없습니다" % (path, SUMMARY_HEADING))
    values = {}
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if not line.strip().startswith("|"):
            continue
        cells = _split_row(line)
        if len(cells) < 2:
            continue
        label = _strip_md(cells[0])
        if label in ("제목", "한 줄 개요") and label not in values:
            values[label] = _strip_md(cells[1])
    title = values.get("제목", "")
    line_text = values.get("한 줄 개요", "")
    if not title:
        _fail("%s: 제목 행이 비어 있거나 없습니다" % path)
    if not line_text:
        _fail("%s: 한 줄 개요 행이 비어 있거나 없습니다" % path)
    return title, line_text


def load_metadata(meta_path=DEFAULT_METADATA):
    meta_path = Path(meta_path)
    if not meta_path.is_file():
        _fail("카드 메타데이터 파일이 없습니다: %s" % meta_path)
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
    except ValueError:
        _fail("카드 메타데이터 JSON을 읽을 수 없습니다: %s" % meta_path)
    if not isinstance(data, dict):
        _fail("카드 메타데이터는 JSON 객체여야 합니다")
    if data.get("version") != 1:
        _fail("카드 메타데이터 version은 1이어야 합니다")
    return data


def _check_source_image(source_rel, repo_root, slug):
    if not isinstance(source_rel, str) or not source_rel.strip():
        _fail("%s: source_image가 비어 있으면 안 됩니다" % slug)
    rel = Path(source_rel)
    if rel.is_absolute() or ".." in rel.parts:
        _fail("%s: source_image는 저장소 안 상대 경로여야 합니다" % slug)
    if rel.suffix.lower() != ".png":
        _fail("%s: source_image는 PNG여야 합니다" % slug)
    src = repo_root / rel
    if not src.is_file():
        _fail("%s: source_image 파일이 없습니다: %s" % (slug, source_rel))
    if src.read_bytes()[:8] != PNG_SIGNATURE:
        _fail("%s: source_image가 PNG 형식이 아닙니다: %s" % (slug, source_rel))
    return src


def build_manifest(meta, repo_root=ROOT):
    repo_root = Path(repo_root)
    order = meta.get("order")
    cards = meta.get("cards")
    toolbox = meta.get("toolbox")
    if not isinstance(order, list) or not order:
        _fail("order는 토픽 목록이어야 합니다")
    if not all(isinstance(slug, str) and slug.strip() for slug in order):
        _fail("order에 빈 토픽 이름이 있습니다")
    if len(set(order)) != len(order):
        _fail("order에 중복된 토픽이 있습니다")
    if not isinstance(toolbox, str) or toolbox not in order:
        _fail("toolbox가 order에 있어야 합니다")
    if not isinstance(cards, dict):
        _fail("cards는 객체여야 합니다")
    missing = [slug for slug in order if slug not in cards]
    if missing:
        _fail("cards에 없는 토픽이 있습니다: %s" % ", ".join(missing))
    extra = [slug for slug in cards if slug not in order]
    if extra:
        _fail("order에 없는 카드가 있습니다: %s" % ", ".join(extra))
    topics_dir = repo_root / "topics"
    if not topics_dir.is_dir():
        _fail("topics 폴더가 없습니다: %s" % topics_dir)
    dirs = sorted(p.name for p in topics_dir.iterdir() if p.is_dir())
    if set(dirs) != set(order):
        _fail("topics 폴더와 order가 다릅니다 (폴더 %d개, order %d개)" % (len(dirs), len(order)))

    entries = []
    for slug in order:
        card = cards[slug]
        if not isinstance(card, dict):
            _fail("%s: 카드 항목은 객체여야 합니다" % slug)
        src = _check_source_image(card.get("source_image"), repo_root, slug)
        alt = card.get("image_alt")
        alt = alt.strip() if isinstance(alt, str) else ""
        if not alt:
            _fail("%s: image_alt가 비어 있으면 안 됩니다" % slug)
        readme_title, line = parse_topic_readme(repo_root / "topics" / slug / "README.md")
        override = card.get("title")
        if override is not None:
            title = override.strip() if isinstance(override, str) else ""
            if not title:
                _fail("%s: title 덮어쓰기가 비어 있으면 안 됩니다" % slug)
        else:
            title = readme_title
        if not title:
            _fail("%s: title이 비어 있으면 안 됩니다" % slug)
        if not line:
            _fail("%s: line이 비어 있으면 안 됩니다" % slug)
        entries.append({
            "slug": slug,
            "title": title,
            "line": line,
            "image_source": src.relative_to(repo_root).as_posix(),
            "image_alt": alt,
            "toolbox": slug == toolbox,
        })
    lesson_count = sum(1 for entry in entries if not entry["toolbox"])
    if lesson_count == len(entries):
        _fail("toolbox 토픽이 목록에 없습니다")
    return {
        "version": 1,
        "lesson_count": lesson_count,
        "toolbox": toolbox,
        "cards": entries,
    }


def manifest_text(manifest):
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def _js_string(text):
    return (text.replace("\\", "\\\\").replace("'", "\\'")
            .replace("\n", "\\n").replace("\r", "\\r"))


def _ts_card(entry, indent):
    pad = " " * indent
    return "\n".join([
        pad + "{",
        pad + "  slug: '%s'," % _js_string(entry["slug"]),
        pad + "  title: '%s'," % _js_string(entry["title"]),
        pad + "  line: '%s'," % _js_string(entry["line"]),
        pad + "  image: '/media/class/topics/%s.png'," % _js_string(entry["slug"]),
        pad + "  imageAlt: '%s'," % _js_string(entry["image_alt"]),
        pad + "},",
    ])


def _ts_toolbox(entry):
    return "\n".join([
        "export const toolboxTopic: LessonTopic = {",
        "  slug: '%s'," % _js_string(entry["slug"]),
        "  title: '%s'," % _js_string(entry["title"]),
        "  line: '%s'," % _js_string(entry["line"]),
        "  image: '/media/class/topics/%s.png'," % _js_string(entry["slug"]),
        "  imageAlt: '%s'," % _js_string(entry["image_alt"]),
        "};",
    ])


def render_ts(manifest):
    lessons = [entry for entry in manifest["cards"] if not entry["toolbox"]]
    toolbox = [entry for entry in manifest["cards"] if entry["toolbox"]]
    if len(toolbox) != 1:
        _fail("toolbox 카드는 정확히 하나여야 합니다")
    parts = [
        "export interface LessonTopic {",
        "  slug: string;",
        "  title: string;",
        "  line: string;",
        "  image: string;",
        "  imageAlt: string;",
        "}",
        "",
        "export const lessonTopics: LessonTopic[] = [",
    ]
    for entry in lessons:
        parts.append(_ts_card(entry, 2))
    parts.append("];")
    parts.append("")
    parts.append(_ts_toolbox(toolbox[0]))
    return "\n".join(parts) + "\n"


def export(manifest_path=DEFAULT_MANIFEST, builder_root=None,
           metadata_path=DEFAULT_METADATA, repo_root=ROOT):
    repo_root = Path(repo_root)
    if metadata_path is None:
        metadata_path = DEFAULT_METADATA
    meta = load_metadata(metadata_path)
    manifest = build_manifest(meta, repo_root)
    data = manifest_text(manifest).encode("utf-8")
    ts_text = render_ts(manifest)
    builder = None
    if builder_root is not None:
        builder = Path(builder_root)
        if not builder.is_dir():
            _fail("--builder-root가 폴더가 아닙니다: %s" % builder_root)
    manifest_path = Path(manifest_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_bytes(data)
    if builder is not None:
        data_dir = builder / "src" / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "lesson-topics.ts").write_bytes(ts_text.encode("utf-8"))
        (data_dir / "lesson-topics.manifest.json").write_bytes(data)
        media_dir = builder / "public" / "media" / "class" / "topics"
        media_dir.mkdir(parents=True, exist_ok=True)
        for entry in manifest["cards"]:
            src = repo_root / entry["image_source"]
            shutil.copyfile(str(src), str(media_dir / (entry["slug"] + ".png")))
    return manifest


def _parse_args(argv):
    manifest = DEFAULT_MANIFEST
    builder = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--manifest":
            if i + 1 >= len(argv):
                _fail("--manifest 값이 없습니다")
            manifest = argv[i + 1]
            i += 2
        elif arg.startswith("--manifest="):
            manifest = arg.split("=", 1)[1]
            i += 1
        elif arg == "--builder-root":
            if i + 1 >= len(argv):
                _fail("--builder-root 값이 없습니다")
            builder = argv[i + 1]
            i += 2
        elif arg.startswith("--builder-root="):
            builder = arg.split("=", 1)[1]
            i += 1
        else:
            _fail("알 수 없는 인자입니다: %s" % arg)
    return Path(manifest), builder


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    try:
        manifest_path, builder = _parse_args(argv)
        manifest = export(manifest_path=manifest_path, builder_root=builder)
    except ExportError as exc:
        message = " ".join(str(exc).split())
        sys.stderr.write("%s\n" % message)
        return 2
    sys.stdout.write("주제 카드 %d장을 %s에 썼습니다\n"
                     % (len(manifest["cards"]), manifest_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
