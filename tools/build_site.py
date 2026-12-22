#!/usr/bin/env python3
"""Build the public GitHub Pages site into docs/ from the repo content.

Standard library only (Python 3.9). Run from anywhere:

    python3 tools/build_site.py

The output is deterministic: running it twice gives byte-identical files
(no timestamps, no random ordering). tests/test_site.py fails when docs/ is
stale or when the build is not reproducible.
"""

import argparse
import hashlib
import html
import posixpath
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
VENDOR_DIR = ROOT / "tools" / "vendor"
MERMAID_FILE = VENDOR_DIR / "mermaid.min.js"

GITHUB_REPO = "https://github.com/hwanginhyeok/ai-build-together"
GITHUB_BLOB = GITHUB_REPO + "/blob/main"
SITE_TITLE = "AI로 같이 만들기"

# The three creator links live in ONE place: edit this list only.
CREATOR_LINKS = [
    ("포트폴리오", "https://hwanginhyeok.github.io/portfolio/"),
    ("YouTube", "https://www.youtube.com/@BE_ANALOGUE"),
    ("Instagram", "https://www.instagram.com/hwang.inhyeok/"),
]

# Pinned Mermaid. The file is vendored in tools/vendor/ and copied to
# docs/assets/ so the site works offline in a classroom.
MERMAID_VERSION = "11.17.2"
MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@%s/dist/mermaid.min.js" % MERMAID_VERSION
MERMAID_LICENSE = "MIT"

CONCEPTS = [
    {
        "slug": "ai-five-layers",
        "title": "AI 산업의 다섯 층",
        "blurb": "에너지 → 칩 → 인프라 → 모델 → 애플리케이션. 우리는 맨 위에서 만든다.",
    },
    {
        "slug": "llm-how-it-works",
        "title": "LLM은 어떻게 작동하나",
        "blurb": "토큰 · 다음 토큰 맞추기 · 컨텍스트 · 학습과 추론 · 환각 · 도구 호출",
    },
    {
        "slug": "calling-models",
        "title": "모델 부르는 법",
        "blurb": "채팅 앱 · API · 터미널 CLI · IDE — 문만 다르다.",
    },
    {
        "slug": "companies-and-models",
        "title": "회사와 모델 한눈에",
        "blurb": "미국 빅테크와 Meta · 중국 · 오픈웨이트 진영의 스펙트럼.",
    },
    {
        "slug": "saving-cost",
        "title": "싸게 쓰는 법",
        "blurb": "구독 vs API · 강+싼 조합 · 무료 티어 · 네오클라우드.",
    },
]

GROUPS = ["취업", "콘텐츠", "발행", "AI 팀", "거래", "서비스", "종합", "도구 상자"]

TOPICS = [
    {"slug": "job-hunt", "group": "취업", "title": "AI 취업 준비 시스템",
     "blurb": "공고 수집 → 경험 매칭·자소서 → 제출 → 면접 → 합격 비교 → 달력"},
    {"slug": "news-shorts", "group": "콘텐츠", "title": "매일 뉴스 쇼츠 파이프라인",
     "blurb": "수집 → 2곳 이상 숫자 검증 → 대본 → 세로 영상"},
    {"slug": "multi-image-judge", "group": "콘텐츠", "title": "여러 AI 이미지 + 비전 심판",
     "blurb": "여러 이미지 AI + 심판이 1등 한 장을 고른다"},
    {"slug": "blog-draft", "group": "콘텐츠", "title": "자료 → 사실 검증 → 블로그 초안",
     "blurb": "원문에 없는 숫자는 코드가 기각한다"},
    {"slug": "interview-clip", "group": "콘텐츠", "title": "인터뷰 클립 + 안전 영역 자막",
     "blurb": "문장 하나 = 클립 하나, 자막은 안전 영역 안에"},
    {"slug": "scheduled-posting", "group": "발행", "title": "승인 기반 예약 발행 + 달력",
     "blurb": "승인 영수증 없이는 발행 불가 (Fail-Closed)"},
    {"slug": "agent-team", "group": "AI 팀", "title": "매니저 AI + 워커 AI 팀",
     "blurb": "매니저 AI + 격리 워커 + 증거 게이트"},
    {"slug": "trading-journal", "group": "거래", "title": "매매 일지 + 아침 보고서",
     "blurb": "읽기 전용 일지·위험 신호·아침 보고서 (교육용)", "trading": True},
    {"slug": "paper-trading-bot", "group": "거래", "title": "모의 매매 봇",
     "blurb": "가상 데이터에 규칙 하나를 돌려보기 (교육용)", "trading": True},
    {"slug": "craft-stall-queue", "group": "서비스", "title": "좌판 사이트 — 좌석 5석과 대기열",
     "blurb": "좌석 5석 + FIFO 대기열 + 자동 승급"},
    {"slug": "receipt-review", "group": "서비스", "title": "영수증 리뷰 초안",
     "blurb": "메뉴-사진 1:1 매칭 + 저장 전 검사"},
    {"slug": "my-ai-workboard", "group": "종합", "title": "나만의 AI 업무판",
     "blurb": "자산·모델·업무 카드·워커를 한 화면에"},
    {"slug": "naver-blog-automation", "group": "콘텐츠", "title": "네이버 블로그 자동화",
     "blurb": "페르소나·댓글 게이트·노출·성장 리포트 (공개 키트 작은 버전)"},
    {"slug": "my-toolbox", "group": "도구 상자", "part": 9,
     "title": "내 도구 상자: git·프로젝트·업무판",
     "blurb": "업무 카드 → 격리 워커(worktree) → 비밀 검사 → 병합 → 종 알림 업무판"},
]

LESSON_COUNT = sum(1 for topic in TOPICS if topic.get("part") != 9)

EXAMPLES = [
    {"slug": "service", "title": "예약 웹서비스", "blurb": "남들도 쓰는 사이트 — 폼 + 목록 한 장"},
    {"slug": "personal-app", "title": "지출 기록 앱", "blurb": "나만 쓰는 도구 — 터미널 명령"},
    {"slug": "automation", "title": "반복 업무 자동화", "blurb": "CSV 여러 장 → 보고서 한 장"},
    {"slug": "shorts", "title": "세로 쇼츠 영상", "blurb": "대본 → 1080x1920 mp4"},
]

BUILD_TYPES = [
    {
        "num": "①",
        "name": "웹 서비스",
        "def": "남들도 접속해 쓰는 사이트",
        "examples": [("service", "예약 웹서비스")],
        "topics": [("craft-stall-queue", "좌판 사이트 대기열"),
                   ("receipt-review", "영수증 리뷰 초안")],
    },
    {
        "num": "②",
        "name": "나만의 앱 · 소프트웨어",
        "def": "나 혼자 쓰는 도구",
        "examples": [("personal-app", "지출 기록 앱")],
        "topics": [("trading-journal", "매매 일지 (교육용)"),
                   ("my-ai-workboard", "나만의 AI 업무판")],
    },
    {
        "num": "③",
        "name": "업무 자동화",
        "def": "반복 작업을 기계가 대신",
        "examples": [("automation", "CSV → 보고서")],
        "topics": [("job-hunt", "AI 취업 준비"),
                   ("blog-draft", "블로그 초안"),
                   ("scheduled-posting", "예약 발행")],
    },
    {
        "num": "④",
        "name": "쇼츠 생성",
        "def": "짧은 영상을 자동 제작",
        "examples": [("shorts", "세로 쇼츠")],
        "topics": [("news-shorts", "뉴스 쇼츠"),
                   ("interview-clip", "인터뷰 클립")],
    },
    {
        "num": "⑤",
        "name": "트레이딩 봇",
        "def": "시세 데이터 → 규칙 → 기록·주문 (사람 승인)",
        "examples": [],
        "topics": [("paper-trading-bot", "모의 매매 봇 (교육용)"),
                   ("trading-journal", "매매 일지 (교육용)")],
        "trading": True,
    },
    {
        "num": "⑥",
        "name": "그 밖의 것",
        "def": "구조로 바꾸면 무엇이든",
        "examples": [],
        "topics": [("agent-team", "AI 팀"),
                   ("multi-image-judge", "이미지 + 심판"),
                   ("my-ai-workboard", "AI 업무판"),
                   ("my-toolbox", "내 도구 상자")],
    },
]

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
VIDEO_EXT = {".mp4", ".webm", ".mov"}
PREVIEW_EXT = {".md", ".txt", ".csv", ".json", ".jsonl", ".py"}
HTML_EXT = {".html"}


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def esc(text):
    return html.escape(text, quote=False)


def esc_attr(text):
    return html.escape(text, quote=True)


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rel_link(from_dir, target):
    """Relative link from a docs-relative directory to a docs-relative target.

    A target ending with "/" (or the empty string) is treated as a directory
    pretty URL and gets a trailing slash.
    """
    is_dir = target.endswith("/") or target == ""
    clean = target.rstrip("/") or "."
    start = from_dir or "."
    rel = posixpath.relpath(clean, start)
    if is_dir:
        return "./" if rel == "." else rel + "/"
    return rel


def repo_rel(source_dir, href_path):
    """Normalise source_dir/href_path into a repo-relative POSIX path."""
    joined = posixpath.join(source_dir, href_path)
    parts = []
    for part in joined.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    return "/".join(parts)


# --------------------------------------------------------------------------
# Markdown: validation + conversion (only the constructs the repo uses)
# --------------------------------------------------------------------------

class UnsupportedMarkdown(Exception):
    pass


FENCE_RE = re.compile(r"^```([A-Za-z0-9_+.-]*)\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LIST_RE = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
HR_RE = re.compile(r"^\s*([-*_])\1{2,}\s*$")
CODE_SPAN_RE = re.compile(r"`[^`]*`")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
REF_LINK_RE = re.compile(r"^\s*\[[^\]]+\]:")
BARE_URL_RE = re.compile(r"(https?://[^\s<>\x00]+)")
TOKEN_RE = re.compile("\x00(\\d+)\x00")


def validate_markdown(text, name="<markdown>"):
    """Raise UnsupportedMarkdown on constructs the converter does not handle."""
    lines = text.splitlines()
    in_fence = False
    visible = []
    for lineno, line in enumerate(lines, 1):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("~~~"):
            raise UnsupportedMarkdown("%s:%d: tilde fences are not supported" % (name, lineno))
        probe = CODE_SPAN_RE.sub("", line)
        if re.search(r"<[A-Za-z/!]", probe):
            raise UnsupportedMarkdown(
                "%s:%d: raw HTML outside inline code is not supported: %r"
                % (name, lineno, line))
        if REF_LINK_RE.match(probe):
            raise UnsupportedMarkdown(
                "%s:%d: reference-style links are not supported: %r" % (name, lineno, line))
        if line[:4] == "    " and not LIST_RE.match(line) and not TABLE_SEP_RE.match(line):
            raise UnsupportedMarkdown(
                "%s:%d: indented code blocks are not supported: %r" % (name, lineno, line))
        visible.append(probe)
    if in_fence:
        raise UnsupportedMarkdown("%s: unclosed fenced code block" % name)
    # Emphasis: we only support **bold**. Pair it across lines, then any
    # remaining single asterisk is an unsupported construct.
    joined = "\n".join(visible).replace("**", "")
    if "*" in joined:
        raise UnsupportedMarkdown(
            "%s: single-asterisk emphasis is not supported (only **bold**)" % name)


def _split_row(line):
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_table_start(lines, i):
    if i + 1 >= len(lines):
        return False
    if "|" not in lines[i]:
        return False
    return bool(TABLE_SEP_RE.match(lines[i + 1]))


class Resolver:
    """Map source-relative links to where the site should point."""

    def __init__(self, mode, source_dir=None, docs_dir=None):
        self.mode = mode
        self.source_dir = source_dir or ""
        self.docs_dir = docs_dir or ""

    def resolve(self, href, kind="link"):
        href = href.strip()
        if not href:
            return href
        if href.startswith(("http://", "https://", "mailto:", "tel:")):
            return href
        if href.startswith("#"):
            return href
        path, frag = (href.split("#", 1) + [None])[:2] if "#" in href else (href, None)
        frag = ("#" + frag) if frag is not None else ""

        if self.mode == "concept":
            return href  # concept sources already use output-relative links

        if self.mode == "topic":
            if path.startswith("sample/"):
                return path + frag
            rel = repo_rel(self.source_dir, path)
            return GITHUB_BLOB + "/" + rel + frag

        if self.mode == "topics-index":
            rel = repo_rel(self.source_dir, path)
            if rel.startswith("topics/") and rel.endswith("/README.md"):
                slug = rel.split("/")[1]
                return rel_link(self.docs_dir, "topics/%s/" % slug)
            if rel == "examples/README.md":
                return rel_link(self.docs_dir, "examples/")
            if rel == "topics/README.md":
                return rel_link(self.docs_dir, "topics/")
            return GITHUB_BLOB + "/" + rel + frag

        if self.mode == "examples-index":
            rel = repo_rel(self.source_dir, path)
            if rel == "topics/README.md":
                return rel_link(self.docs_dir, "topics/")
            if rel == "examples/README.md":
                return rel_link(self.docs_dir, "examples/")
            return GITHUB_BLOB + "/" + rel + frag

        if self.mode == "example":
            rel = repo_rel(self.source_dir, path)
            return GITHUB_BLOB + "/" + rel + frag

        # sources / raw: leave relative paths as GitHub links
        rel = repo_rel(self.source_dir, path)
        return GITHUB_BLOB + "/" + rel + frag


def _inline(text, resolver):
    tokens = []

    def save(fragment):
        tokens.append(fragment)
        return "\x00%d\x00" % (len(tokens) - 1)

    def code_repl(match):
        return save("<code>%s</code>" % esc(match.group(0)[1:-1]))

    text = re.sub(r"`([^`]+)`", code_repl, text)

    def image_repl(match):
        alt = esc(match.group(1))
        src = resolver.resolve(match.group(2), "image")
        return save('<img src="%s" alt="%s" loading="lazy">'
                    % (esc_attr(src), alt))

    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", image_repl, text)

    def link_repl(match):
        label = match.group(1)
        href = html.unescape(match.group(2).strip())
        href = resolver.resolve(href, "link")
        label_html = BOLD_RE.sub(r"<strong>\1</strong>", esc(label))
        return save('<a href="%s">%s</a>' % (esc_attr(href), label_html))

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_repl, text)

    def url_repl(match):
        raw = match.group(1)
        trail = ""
        while raw and raw[-1] in ".,;:)]}":
            trail = raw[-1] + trail
            raw = raw[:-1]
        target = raw
        return save('<a href="%s">%s</a>' % (esc_attr(target), esc(raw))) + trail

    text = BARE_URL_RE.sub(url_repl, text)

    text = esc(text)
    text = BOLD_RE.sub(r"<strong>\1</strong>", text)

    for _ in range(len(tokens) + 2):
        replaced = TOKEN_RE.sub(lambda m: tokens[int(m.group(1))], text)
        if replaced == text:
            break
        text = replaced
    return text


def _render_list(lines, i, resolver):
    n = len(lines)
    first = LIST_RE.match(lines[i])
    base_indent = len(first.group(1))
    kind = "ol" if first.group(2)[0].isdigit() else "ul"
    parts = ["<%s>" % kind]
    while i < n:
        match = LIST_RE.match(lines[i])
        if not match:
            break
        indent = len(match.group(1))
        item_kind = "ol" if match.group(2)[0].isdigit() else "ul"
        if indent != base_indent or item_kind != kind:
            break
        content = match.group(3)
        i += 1
        child = []
        while i < n:
            line = lines[i]
            if not line.strip():
                break
            lead = len(line) - len(line.lstrip(" "))
            if lead > base_indent:
                child.append(line)
                i += 1
            else:
                break
        inner = _inline(content, resolver)
        if child:
            min_lead = min(len(line) - len(line.lstrip(" ")) for line in child)
            child = [line[min_lead:] for line in child]
            inner += _render_blocks(child, resolver)
        parts.append("<li>%s</li>" % inner)
    parts.append("</%s>" % kind)
    return "".join(parts), i


def _mermaid_for_site(code):
    """Keep Mermaid diagrams readable on narrow screens.

    The source pipelines are left-to-right. Rendered at the site's text width
    that makes an 8-step pipeline a 2500px-wide strip with ~5px text, so for
    the site we stack them top-to-bottom. Same boxes and arrows, just vertical.
    """
    return re.sub(r"(?m)^(\s*(?:flowchart|graph))\s+LR\b", r"\1 TB", code, count=1)


def _render_blocks(lines, resolver):
    out = []
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        if not raw.strip():
            i += 1
            continue

        if raw.startswith("```"):
            fence = FENCE_RE.match(raw.rstrip())
            if not fence:
                raise UnsupportedMarkdown("bad fence: %r" % raw)
            lang = fence.group(1)
            i += 1
            code_lines = []
            while i < n and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i >= n:
                raise UnsupportedMarkdown("unclosed fence")
            i += 1
            code = "\n".join(code_lines)
            if lang == "mermaid":
                out.append('<div class="diagram"><pre class="mermaid">%s</pre></div>'
                           % esc(_mermaid_for_site(code)))
            else:
                cls = (' class="language-%s"' % esc_attr(lang)) if lang else ""
                out.append("<pre><code%s>%s</code></pre>" % (cls, esc(code)))
            continue

        heading = HEADING_RE.match(raw)
        if heading:
            level = len(heading.group(1))
            out.append("<h%d>%s</h%d>"
                       % (level, _inline(heading.group(2), resolver), level))
            i += 1
            continue

        if raw.startswith(">"):
            quote_lines = []
            while i < n and lines[i].startswith(">"):
                body = lines[i][1:]
                if body.startswith(" "):
                    body = body[1:]
                quote_lines.append(body)
                i += 1
            joined = " ".join(line for line in quote_lines if line.strip())
            out.append("<blockquote><p>%s</p></blockquote>" % _inline(joined, resolver))
            continue

        if _is_table_start(lines, i):
            header = _split_row(lines[i])
            i += 2
            rows = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(_split_row(lines[i]))
                i += 1
            width = len(header)
            for row in rows:
                if len(row) != width:
                    raise UnsupportedMarkdown("table row has %d cells, header has %d: %r"
                                              % (len(row), width, row))
            pieces = ['<div class="table-wrap"><table><thead><tr>']
            for cell in header:
                pieces.append("<th>%s</th>" % _inline(cell, resolver))
            pieces.append("</tr></thead><tbody>")
            for row in rows:
                pieces.append("<tr>")
                for cell in row:
                    pieces.append("<td>%s</td>" % _inline(cell, resolver))
                pieces.append("</tr>")
            pieces.append("</tbody></table></div>")
            out.append("".join(pieces))
            continue

        if LIST_RE.match(raw):
            rendered, i = _render_list(lines, i, resolver)
            out.append(rendered)
            continue

        if HR_RE.match(raw):
            out.append("<hr>")
            i += 1
            continue

        if len(raw) - len(raw.lstrip(" ")) > 0:
            raise UnsupportedMarkdown("indented paragraph/continuation: %r" % raw)

        para = [raw.strip()]
        i += 1
        while i < n:
            nxt = lines[i]
            if not nxt.strip():
                break
            if nxt.startswith("```") or nxt.startswith(">") or HEADING_RE.match(nxt):
                break
            if LIST_RE.match(nxt) or HR_RE.match(nxt):
                break
            if _is_table_start(lines, i):
                break
            if len(nxt) - len(nxt.lstrip(" ")) > 0:
                break
            para.append(nxt.strip())
            i += 1
        out.append("<p>%s</p>" % _inline(" ".join(para), resolver))
    return "".join(out)


def convert_markdown(text, resolver, name="<markdown>"):
    validate_markdown(text, name)
    return _render_blocks(text.splitlines(), resolver)


# --------------------------------------------------------------------------
# Page shell
# --------------------------------------------------------------------------

SITE_CSS = r"""
:root{
  color-scheme: light;
  --bg:#ffffff; --ink:#1a1f2e; --sub:#5b6472; --line:#d7dde6;
  --soft:#f2f5f9; --accent:#1d4ed8; --accent-soft:#e8eefc;
  --green:#0e7a52; --warn:#b45309; --warn-soft:#fdf3e3;
  --code-bg:#f6f8fb; --code-ink:#23304a;
}
*{ box-sizing:border-box; }
html{ -webkit-text-size-adjust:100%; }
body{
  margin:0; background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR","Segoe UI",sans-serif;
  line-height:1.68; overflow-wrap:break-word;
}
a{ color:var(--accent); }
img, video, iframe{ max-width:100%; }
.wrap p > img{ max-height:520px; width:auto; border:1px solid var(--line); border-radius:10px; }
.topbar{
  position:sticky; top:0; z-index:20; background:var(--bg);
  border-bottom:1px solid var(--line);
}
.topbar-inner{
  max-width:960px; margin:0 auto; padding:10px 20px;
  display:flex; align-items:center; gap:16px; flex-wrap:wrap;
}
.brand{ font-weight:800; color:var(--ink); text-decoration:none; font-size:16px; }
.topbar nav{ display:flex; gap:12px; flex-wrap:wrap; font-size:14px; }
.topbar nav a{ color:var(--sub); text-decoration:none; padding:3px 0; }
.topbar nav a:hover{ color:var(--accent); }
.topbar nav a.current{ color:var(--accent); font-weight:700; }
.wrap{ max-width:960px; margin:0 auto; padding:40px 20px 72px; }
.wrap h1{ font-size:34px; line-height:1.25; letter-spacing:-.01em; margin:0 0 18px; }
.wrap h2{ font-size:24px; line-height:1.3; margin:40px 0 12px; }
.wrap h3{ font-size:19px; margin:26px 0 8px; }
.wrap p{ margin:0 0 14px; }
.wrap ul, .wrap ol{ padding-left:24px; margin:0 0 16px; }
.wrap li{ margin:4px 0; }
.wrap li > ul, .wrap li > ol{ margin:6px 0; }
blockquote{
  margin:0 0 18px; padding:12px 16px; background:var(--warn-soft);
  border-left:4px solid var(--warn); border-radius:0 8px 8px 0; color:var(--ink);
}
blockquote p{ margin:0; font-size:15.5px; }
.lead{ font-size:18px; color:var(--sub); }
.muted{ color:var(--sub); }
small{ color:var(--sub); }
code{
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  background:var(--code-bg); border:1px solid var(--line); border-radius:5px;
  padding:1px 5px; font-size:.9em;
}
pre{
  background:var(--code-bg); border:1px solid var(--line); border-radius:12px;
  padding:14px 16px; overflow:auto; margin:0 0 18px;
}
pre code{ background:none; border:0; padding:0; font-size:13.5px; line-height:1.55; }
.table-wrap{ overflow-x:auto; margin:0 0 18px; border:1px solid var(--line); border-radius:12px; }
table{ width:100%; border-collapse:collapse; font-size:14.5px; }
th, td{ text-align:left; padding:9px 12px; border-bottom:1px solid var(--line); vertical-align:top; }
th{ background:var(--soft); color:var(--sub); font-weight:700; white-space:nowrap; }
tr:last-child td{ border-bottom:0; }
.summary-sheet h2{ margin-top:28px; }
table.summary-table{ table-layout:fixed; width:100%; min-width:0; }
.summary-table th{ width:5.6em; white-space:normal; vertical-align:top; }
.summary-table td{ overflow-wrap:anywhere; }
hr{ border:0; border-top:1px solid var(--line); margin:30px 0; }
.diagram{
  background:#ffffff; border:1px solid var(--line); border-radius:12px;
  padding:14px; margin:0 0 18px; overflow-x:auto;
}
.diagram pre.mermaid{
  margin:0; padding:0; background:none; border:0; overflow:visible;
  display:flex; justify-content:center;
}
.diagram svg{ max-width:100%; height:auto; }
.notice{
  background:var(--warn-soft); border:1px solid var(--warn); color:var(--warn);
  border-radius:10px; padding:10px 14px; font-weight:700; font-size:14px; margin-bottom:20px;
}
.grid{ display:grid; gap:16px; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); }
.card{
  display:block; background:var(--soft); border:1px solid var(--line);
  border-radius:14px; padding:18px 20px; text-decoration:none; color:var(--ink);
}
a.card:hover{ border-color:var(--accent); }
.card h3{ margin:0 0 6px; font-size:18px; color:var(--accent); }
.card p{ margin:0; color:var(--sub); font-size:14.5px; }
.section-h{ margin:36px 0 14px; font-size:13px; font-weight:800; letter-spacing:.14em;
  color:var(--accent); text-transform:uppercase; }
.artifacts{ margin-top:44px; border-top:1px solid var(--line); padding-top:8px; }
.artifact-grid{ display:grid; gap:18px; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); }
.artifact{ border:1px solid var(--line); border-radius:12px; overflow:hidden; background:var(--soft); }
.artifact img, .artifact video, .artifact iframe{
  display:block; width:100%; height:auto; background:#fff;
  border:0; border-bottom:1px solid var(--line);
}
.artifact iframe{ height:340px; }
.artifact .body{ padding:10px 12px; }
.artifact .body a{ font-weight:600; text-decoration:none; }
.artifact pre.snippet{ margin:8px 0 0; max-height:180px; font-size:12px; }
.pager{ display:flex; justify-content:space-between; gap:12px; margin-top:48px;
  border-top:1px solid var(--line); padding-top:18px; font-size:14px; }
.pager a{ text-decoration:none; }
.foot{ border-top:1px solid var(--line); margin-top:56px; padding-top:18px; color:var(--sub); font-size:13.5px; }
.foot a{ color:var(--sub); }
.foot .creator a{ margin-right:12px; }
.cta{ background:var(--accent-soft); border:1px solid var(--accent); border-radius:14px;
  padding:18px 20px; margin:28px 0; }
.cta h3{ margin:0 0 6px; color:var(--accent); }
.cta p{ margin:0; color:var(--ink); }
@media (max-width:640px){
  .wrap{ padding:26px 16px 56px; }
  .wrap h1{ font-size:27px; }
  .wrap h2{ font-size:21px; }
  .topbar-inner{ padding:8px 14px; gap:8px; }
  .brand{ font-size:15px; }
  .topbar nav{ gap:10px; font-size:13px; }
  pre{ font-size:12.5px; }
  table{ min-width:560px; }
  table.summary-table{ min-width:0; }
  .summary-table th{ width:4.6em; padding:8px 9px; font-size:13.5px; }
  .summary-table td{ padding:8px 9px; }
}
"""

MERMAID_JS = r"""
<script src="%s"></script>
<script>
(function () {
  function render() {
    if (!window.mermaid) { return; }
    mermaid.initialize({
      startOnLoad: false,
      theme: "neutral",
      securityLevel: "loose",
      fontFamily: '-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif'
    });
    mermaid.run({ querySelector: ".mermaid" }).catch(function () {});
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", render);
  } else {
    render();
  }
})();
</script>
"""

NAV_SECTIONS = [
    ("home", "", "홈"),
    ("concepts", "concepts/", "개념"),
    ("build-types", "build-types.html", "무엇을 만들고 싶은가"),
    ("topics", "topics/", "주제"),
    ("examples", "examples/", "예제"),
    ("slides", "slides/", "슬라이드"),
    ("sources", "sources/", "출처"),
]


def _nav_html(docs_dir, current):
    links = []
    for key, target, label in NAV_SECTIONS:
        href = rel_link(docs_dir, target)
        cls = ' class="current"' if key == current else ""
        links.append('<a href="%s"%s>%s</a>' % (esc_attr(href), cls, esc(label)))
    home = rel_link(docs_dir, "")
    return ('<header class="topbar"><div class="topbar-inner">'
            '<a class="brand" href="%s">%s</a><nav>%s</nav></div></header>'
            % (esc_attr(home), esc(SITE_TITLE), "".join(links)))


def _creator_html():
    parts = []
    for label, url in CREATOR_LINKS:
        parts.append('<a href="%s">%s</a>' % (esc_attr(url), esc(label)))
    return "".join(parts)


def _foot_html(docs_dir):
    repo = GITHUB_REPO
    return ('<footer class="foot"><p class="creator">만든 사람 — %s</p>'
            '<p>강의자료·예제·출처는 공개 저장소에 있습니다: '
            '<a href="%s">%s</a></p>'
            '<p>거래 주제는 소프트웨어 만들기 연습이며 투자 조언이 아닙니다.</p></footer>'
            % (_creator_html(), esc_attr(repo), esc(repo)))


def page_html(docs_dir, title, description, content, current, has_mermaid=False,
              pager=""):
    assets = rel_link(docs_dir, "assets/").rstrip("/")
    body = content + pager + _foot_html(docs_dir)
    return (
        "<!doctype html>\n<html lang=\"ko\">\n<head>\n"
        "<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>%s</title>\n"
        "<meta name=\"description\" content=\"%s\">\n"
        "<link rel=\"stylesheet\" href=\"%s/site.css\">\n"
        "</head>\n<body>\n%s\n<main class=\"wrap\">%s</main>\n%s\n</body>\n</html>\n"
        % (esc(title), esc_attr(description), esc_attr(assets),
           _nav_html(docs_dir, current), body,
           (MERMAID_JS % (esc_attr(assets) + "/mermaid.min.js")) if has_mermaid else "")
    )


# --------------------------------------------------------------------------
# Content helpers
# --------------------------------------------------------------------------

def _read(path):
    return path.read_text(encoding="utf-8")


def _first_heading(md):
    for line in md.splitlines():
        m = re.match(r"^#\s+(.*\S)\s*$", line)
        if m:
            return m.group(1)
    return ""


def _copy_sample(slug, out):
    src = ROOT / "topics" / slug / "sample"
    if not src.is_dir():
        return
    dst = out / "topics" / slug / "sample"
    shutil.copytree(src, dst)


def _snippet(path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()
    shown = lines[:12]
    text = "\n".join(shown)
    if len(lines) > 12:
        text += "\n…"
    return esc(text)


def _artifact_card(name, url, path):
    ext = path.suffix.lower()
    href = esc_attr(url)
    size = path.stat().st_size
    if ext in IMAGE_EXT:
        media = '<img src="%s" alt="%s" loading="lazy">' % (href, esc_attr(name))
        return '<div class="artifact">%s<div class="body"><a href="%s">%s</a> <span class="muted">%s B</span></div></div>' % (media, href, esc(name), size)
    if ext in VIDEO_EXT:
        media = '<video controls preload="metadata" src="%s"></video>' % href
        return '<div class="artifact">%s<div class="body"><a href="%s">%s</a> <span class="muted">%s B</span></div></div>' % (media, href, esc(name), size)
    if ext in HTML_EXT:
        media = '<iframe src="%s" title="%s" loading="lazy"></iframe>' % (href, esc_attr(name))
        return '<div class="artifact">%s<div class="body"><a href="%s">%s</a> <span class="muted">%s B</span></div></div>' % (media, href, esc(name), size)
    if ext in PREVIEW_EXT and size <= 8000:
        return ('<div class="artifact"><div class="body"><a href="%s">%s</a> '
                '<span class="muted">%s B</span><pre class="snippet">%s</pre></div></div>'
                % (href, esc(name), size, _snippet(path)))
    return ('<div class="artifact"><div class="body"><a href="%s">%s</a> '
            '<span class="muted">%s B</span></div></div>' % (href, esc(name), size))


def _artifacts_html(slug):
    sample = ROOT / "topics" / slug / "sample"
    if not sample.is_dir():
        return ""
    files = sorted(p for p in sample.iterdir() if p.is_file())
    if not files:
        return ""
    cards = []
    for path in files:
        cards.append(_artifact_card(path.name, "sample/" + path.name, path))
    return ('<section class="artifacts"><h2>샘플 파일 (sample/)</h2>'
            '<p class="muted">작은 버전을 돌려 나온 결과물 사본입니다. 그림은 바로, 영상은 플레이어로, '
            '문서·데이터는 링크와 짧은 미리보기로 봅니다.</p>'
            '<div class="artifact-grid">%s</div></section>' % "".join(cards))


SUMMARY_HEADING = "## 프로젝트 요약표"


def split_summary_section(md):
    """Return (before, after, section) around the project summary section.

    section is None when the README has no `## 프로젝트 요약표` heading. The
    summary is rendered as its own narrow table so it reads at 390 px wide.
    """
    lines = md.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == SUMMARY_HEADING:
            start = i
            break
    if start is None:
        return md, "", None
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith("## "):
            end = j
            break
    before = "\n".join(lines[:start]).rstrip()
    after = "\n".join(lines[end:])
    section = "\n".join(lines[start:end])
    return before, after, section


def parse_summary_rows(section):
    """Pull (label, content) pairs out of the summary markdown table."""
    table_lines = [line for line in section.splitlines()
                   if line.strip().startswith("|")]
    rows = []
    for line in table_lines[2:]:
        cells = _split_row(line)
        if len(cells) >= 2:
            rows.append((cells[0], cells[1]))
    return rows


def summary_sheet_html(rows, resolver):
    parts = ['<section class="summary-sheet"><h2>프로젝트 요약표</h2>'
             '<div class="table-wrap"><table class="summary-table"><tbody>']
    for label, content in rows:
        parts.append('<tr><th scope="row">%s</th><td>%s</td></tr>'
                     % (_inline(label, resolver), _inline(content, resolver)))
    parts.append('</tbody></table></div></section>')
    return "".join(parts)


# --------------------------------------------------------------------------
# Page builders
# --------------------------------------------------------------------------

def build_home(out):
    docs_dir = ""
    content = """
<h1>AI로 같이 만들기</h1>
<p class="lead">AI 도구로 “내가 만들고 싶은 것 하나”를 같이 만드는 1:1 수업의 공개 자료입니다. 수업은 목표를 정하고, 시스템 구조도(블록도)부터 그린 뒤, 그 그림을 코드로 옮겨 갑니다.</p>
<p>개발자가 아니어도 됩니다. 직장인·가게 사장님·1인 창업가가 3시간 동안 “하나를 처음부터 끝까지” 만들어 보는 것을 목표로 합니다. 슬라이드·주제·예제·출처를 전부 무료로 공개합니다.</p>

<h2>세 가지로 들어오세요</h2>
<div class="grid">
  <a class="card" href="concepts/"><h3>개념부터</h3><p>AI 산업의 다섯 층, LLM 작동 방식, 모델 부르는 법, 회사와 가격, 싸게 쓰는 법을 5개 페이지로.</p></a>
  <a class="card" href="build-types.html"><h3>무엇을 만들고 싶은가</h3><p>서비스 · 나만의 앱 · 자동화 · 쇼츠 · 트레이딩 봇 · 그 밖 — 유형을 고르면 맞는 예제와 주제로 안내합니다.</p></a>
  <a class="card" href="topics/"><h3>주제 %d선 + 9부 도구 상자</h3><p>실제로 만들어 둔 시스템 %d개와 도구 상자 카드. 구성도 · 결과물 · 코드 · 작은 실행 버전을 주제별로.</p></a>
</div>

<div class="cta">
  <h3>수업 신청</h3>
  <p>1:1 수업 안내와 신청 페이지를 준비하고 있습니다. 곧 이 자리에서 열립니다. (아직 링크와 가격은 없습니다.)</p>
</div>

<h2>이 사이트를 쓰는 법</h2>
<ul>
  <li><strong>개념</strong>은 슬라이드 순서대로 읽으면 됩니다. 각 페이지는 그림(구조도)에서 시작합니다.</li>
  <li><strong>주제</strong> 페이지는 설명 → 실제 시스템 구성도 → 결과물 → 코드 → 홈페이지 → 개념 → 주의 순서입니다. 코드 링크는 GitHub의 실제 파일로 갑니다.</li>
  <li>발표용 슬라이드는 <a href="slides/">슬라이드</a>에서 전체 화면으로 엽니다. 그림은 인터넷 없이도 보이도록 파일을 저장소에 넣어 두었습니다.</li>
  <li>수치·모델·가격의 출처와 열람일은 <a href="sources/">출처</a>에 모아 두었습니다.</li>
</ul>

<h2>빠르게 시작하기 (저장소에서)</h2>
<pre><code>python3 -m unittest discover -s tests -t .   # 테스트 전체
python3 topics/agent-team/run.py             # 주제 하나를 명령 한 줄로 실행</code></pre>
<p class="muted">저장소: <a href="https://github.com/hwanginhyeok/ai-build-together">github.com/hwanginhyeok/ai-build-together</a></p>
""" % (LESSON_COUNT, LESSON_COUNT)
    write_text(out / "index.html",
               page_html(docs_dir, SITE_TITLE + " — 무료 공개 강의자료",
                         "AI로 만들고 싶은 것 하나를 같이 만드는 1:1 수업의 공개 강의자료. 개념·주제 %d선·예제·출처." % LESSON_COUNT,
                         content, "home"))


def build_concepts(out):
    docs_dir = "concepts"
    listing = ['<h1>개념</h1><p class="lead">AI를 쓰려면 먼저 구조를 알아야 합니다. 슬라이드의 개념 파트를 다섯 페이지로 옮겼습니다. 각 페이지는 그 파트의 그림에서 시작합니다.</p><div class="grid">']
    for concept in CONCEPTS:
        listing.append('<a class="card" href="%s.html"><h3>%s</h3><p>%s</p></a>'
                       % (esc_attr(concept["slug"]), esc(concept["title"]), esc(concept["blurb"])))
    listing.append("</div>")
    write_text(out / "concepts" / "index.html",
               page_html(docs_dir, "개념 — " + SITE_TITLE,
                         "AI 산업의 다섯 층, LLM 작동 방식, 모델 부르는 법, 회사와 모델, 싸게 쓰는 법.",
                         "".join(listing), "concepts"))

    slugs = [c["slug"] for c in CONCEPTS]
    for idx, concept in enumerate(CONCEPTS):
        slug = concept["slug"]
        source = ROOT / "slides" / "concepts" / (slug + ".md")
        text = _read(source)
        resolver = Resolver("concept", "slides/concepts", docs_dir)
        body = convert_markdown(text, resolver, "slides/concepts/%s.md" % slug)
        pager_parts = []
        if idx > 0:
            prev = CONCEPTS[idx - 1]
            pager_parts.append('<a href="%s.html">← %s</a>'
                               % (esc_attr(prev["slug"]), esc(prev["title"])))
        else:
            pager_parts.append('<a href="./">← 개념 목록</a>')
        if idx + 1 < len(CONCEPTS):
            nxt = CONCEPTS[idx + 1]
            pager_parts.append('<a href="%s.html">%s →</a>'
                               % (esc_attr(nxt["slug"]), esc(nxt["title"])))
        else:
            pager_parts.append('<a href="%s">무엇을 만들고 싶은가 →</a>'
                               % esc_attr(rel_link(docs_dir, "build-types.html")))
        pager = '<nav class="pager">%s</nav>' % "".join(pager_parts)
        write_text(out / "concepts" / (slug + ".html"),
                   page_html(docs_dir, concept["title"] + " — " + SITE_TITLE,
                             concept["blurb"], body, "concepts",
                             has_mermaid=True, pager=pager))


def build_build_types(out):
    docs_dir = ""
    cards = []
    for item in BUILD_TYPES:
        links = []
        for slug, label in item["examples"]:
            links.append('<a href="%s">예제 · %s</a>'
                         % (esc_attr(rel_link(docs_dir, "examples/%s/" % slug)), esc(label)))
        for slug, label in item["topics"]:
            links.append('<a href="%s">주제 · %s</a>'
                         % (esc_attr(rel_link(docs_dir, "topics/%s/" % slug)), esc(label)))
        notice = ('<p class="notice" style="margin:10px 0 0;">교육용 · 투자 조언 아님: '
                  '소프트웨어 만드는 방법을 배우는 예제입니다.</p>') if item.get("trading") else ""
        cards.append('<div class="card"><h3>%s %s</h3><p>%s</p><p class="links">%s</p>%s</div>'
                     % (esc(item["num"]), esc(item["name"]), esc(item["def"]),
                        " · ".join(links), notice))
    content = ('<h1>무엇을 만들고 싶은가</h1>'
               '<p class="lead">“AI를 배우고 싶다”보다 “이것을 만들고 싶다”가 훨씬 빠릅니다. 아래에서 하나를 고르면, 그 유형의 예제와 주제로 안내합니다.</p>'
               '<div class="grid">%s</div>'
               '<h2>고르는 요령</h2>'
               '<ul><li>처음이면 <strong>나만의 앱</strong>이나 <strong>업무 자동화</strong>가 가장 빨리 결과를 봅니다.</li>'
               '<li>남에게 보여줄 것이면 <strong>웹 서비스</strong>나 <strong>쇼츠</strong>로 시작하세요.</li>'
               '<li>거래 봇은 <strong>교육용</strong>입니다 — 실제 돈·계좌 없이 가상 데이터로 구조만 연습합니다.</li></ul>'
               % "".join(cards))
    write_text(out / "build-types.html",
               page_html(docs_dir, "무엇을 만들고 싶은가 — " + SITE_TITLE,
                         "서비스·나만의 앱·자동화·쇼츠·트레이딩 봇·그 밖 — 유형별 예제와 주제 안내.",
                         content, "build-types"))


def build_topics(out):
    docs_dir = "topics"
    groups_html = []
    for group in GROUPS:
        cards = []
        for topic in TOPICS:
            if topic["group"] != group:
                continue
            href = rel_link(docs_dir, "topics/%s/" % topic["slug"])
            cards.append('<a class="card" href="%s"><h3>%s</h3><p>%s</p></a>'
                         % (esc_attr(href), esc(topic["title"]), esc(topic["blurb"])))
        groups_html.append('<h2 class="section-h">%s</h2><div class="grid">%s</div>'
                           % (esc(group), "".join(cards)))
    content = ('<h1>주제 %d선 + 9부 도구 상자</h1>'
               '<p class="lead">수업에서 같이 만들어 볼 수 있는 시스템 %d개와 9부 도구 상자입니다. 각 주제는 같은 틀을 따릅니다 — '
               '한 줄 설명 → 프로젝트 요약표 → 실제 시스템 구성도 → 결과물 → 코드 → 홈페이지 → 개념 → 주의.</p>'
               '<p>작은 버전은 모두 표준 라이브러리만으로 명령 한 줄에 돌아갑니다. 결과물 사본은 각 주제의 <code>sample/</code>에 있습니다.</p>'
               '<div class="cta"><h3>한눈에 보는 요약표</h3>'
               '<p>수업 주제 %d선과 9부 도구 상자를 제목·한 줄 개요·결과물·필요한 것·난이도·예상 비용으로 한 표에 모았습니다. '
               '<a href="%s">주제 요약표 열기 →</a></p></div>'
               % (LESSON_COUNT, LESSON_COUNT, LESSON_COUNT,
                  esc_attr(rel_link(docs_dir, "topics/summary/")))
               + "".join(groups_html) +
               '<p class="muted" style="margin-top:28px;">거래 그룹 두 주제는 <strong>소프트웨어 만들기 연습이며 투자 조언이 아닙니다.</strong> '
               '데이터는 전부 가상입니다. 유형별 기본 예제는 <a href="%s">예제</a>에 있습니다.</p>'
               % esc_attr(rel_link(docs_dir, "examples/")))
    write_text(out / "topics" / "index.html",
               page_html(docs_dir, "주제 %d선 + 9부 도구 상자 — " % LESSON_COUNT + SITE_TITLE,
                         "취업·콘텐츠·발행·AI 팀·거래·서비스·종합으로 묶은 실제 시스템 %d선과 9부 도구 상자." % LESSON_COUNT,
                         content, "topics"))

    order = [t["slug"] for t in TOPICS]
    for idx, topic in enumerate(TOPICS):
        slug = topic["slug"]
        source = ROOT / "topics" / slug / "README.md"
        md = _read(source)
        resolver = Resolver("topic", "topics/%s" % slug, "topics/%s" % slug)
        before, after, section = split_summary_section(md)
        body = convert_markdown(before, resolver, "topics/%s/README.md" % slug)
        if section is not None:
            body += summary_sheet_html(parse_summary_rows(section), resolver)
            body += convert_markdown(after, resolver, "topics/%s/README.md" % slug)
        has_mermaid = "class=\"mermaid\"" in body
        if topic.get("trading"):
            body = ('<div class="notice">교육용 · 투자 조언 아님 — 소프트웨어를 만드는 구조를 배우는 '
                    '자료이며, 실제 계좌·잔고·수익과 무관합니다.</div>' + body)
        body += _artifacts_html(slug)
        pager_parts = []
        if idx > 0:
            prev = TOPICS[idx - 1]
            pager_parts.append('<a href="%s">← %s</a>'
                               % (esc_attr(rel_link("topics/%s" % slug, "topics/%s/" % prev["slug"])),
                                  esc(prev["title"])))
        else:
            pager_parts.append('<a href="%s">← 주제 목록</a>'
                               % esc_attr(rel_link("topics/%s" % slug, "topics/")))
        if idx + 1 < len(TOPICS):
            nxt = TOPICS[idx + 1]
            pager_parts.append('<a href="%s">%s →</a>'
                               % (esc_attr(rel_link("topics/%s" % slug, "topics/%s/" % nxt["slug"])),
                                  esc(nxt["title"])))
        else:
            pager_parts.append('<a href="%s">주제 목록 →</a>'
                               % esc_attr(rel_link("topics/%s" % slug, "topics/")))
        pager = '<nav class="pager">%s</nav>' % "".join(pager_parts)
        _copy_sample(slug, out)
        write_text(out / "topics" / slug / "index.html",
                   page_html("topics/%s" % slug, topic["title"] + " — " + SITE_TITLE,
                             topic["blurb"], body, "topics",
                             has_mermaid=has_mermaid, pager=pager))


def build_summary(out):
    docs_dir = "topics/summary"
    md = _read(ROOT / "topics" / "SUMMARY.md")
    resolver = Resolver("topics-index", "topics", docs_dir)
    body = convert_markdown(md, resolver, "topics/SUMMARY.md")
    write_text(out / "topics" / "summary" / "index.html",
               page_html(docs_dir, "주제 요약표 — " + SITE_TITLE,
                         "수업 주제 %d선과 9부 도구 상자의 제목·한 줄 개요·결과물·필요한 것·난이도·예상 비용을 한 표에." % LESSON_COUNT,
                         body, "topics"))


def build_examples(out):
    docs_dir = "examples"
    md = _read(ROOT / "examples" / "README.md")
    resolver = Resolver("examples-index", "examples", docs_dir)
    body = convert_markdown(md, resolver, "examples/README.md")
    cards = []
    for item in EXAMPLES:
        href = rel_link(docs_dir, "examples/%s/" % item["slug"])
        cards.append('<a class="card" href="%s"><h3>%s</h3><p>%s</p></a>'
                     % (esc_attr(href), esc(item["title"]), esc(item["blurb"])))
    body += '<h2>예제 하나씩 열기</h2><div class="grid">%s</div>' % "".join(cards)
    write_text(out / "examples" / "index.html",
               page_html(docs_dir, "예제 — " + SITE_TITLE,
                         "서비스·나만의 앱·자동화·쇼츠 네 가지 기본 예제.",
                         body, "examples", has_mermaid=True))

    for item in EXAMPLES:
        slug = item["slug"]
        md = _read(ROOT / "examples" / slug / "README.md")
        resolver = Resolver("example", "examples/%s" % slug, "examples/%s" % slug)
        body = convert_markdown(md, resolver, "examples/%s/README.md" % slug)
        pager = ('<nav class="pager"><a href="%s">← 예제 목록</a>'
                 '<a href="%s">주제 %d선 →</a></nav>'
                 % (esc_attr(rel_link("examples/%s" % slug, "examples/")),
                    esc_attr(rel_link("examples/%s" % slug, "topics/")), LESSON_COUNT))
        write_text(out / "examples" / slug / "index.html",
                   page_html("examples/%s" % slug, item["title"] + " — " + SITE_TITLE,
                             item["blurb"], body, "examples",
                             has_mermaid=('class="mermaid"' in body), pager=pager))


def build_slides(out):
    deck = _read(ROOT / "slides" / "index.html")
    back = ('<a href="../index.html" style="position:fixed;top:10px;right:12px;z-index:9999;'
            'font:600 13px/1 -apple-system,BlinkMacSystemFont,\'Apple SD Gothic Neo\',sans-serif;'
            'color:#1d4ed8;background:#ffffff;border:1px solid #d7dde6;border-radius:999px;'
            'padding:7px 12px;text-decoration:none;">← 자료실</a>')
    if "</body>" in deck:
        deck = deck.replace("</body>", back + "\n</body>", 1)
    else:
        deck += back
    write_text(out / "slides" / "index.html", deck)
    img_dir = ROOT / "slides" / "img"
    if img_dir.is_dir():
        shutil.copytree(img_dir, out / "slides" / "img")


def build_sources(out):
    docs_dir = "sources"
    md = _read(ROOT / "sources" / "sources.md")
    resolver = Resolver("sources", "sources", docs_dir)
    body = convert_markdown(md, resolver, "sources/sources.md")
    write_text(out / "sources" / "index.html",
               page_html(docs_dir, "출처 — " + SITE_TITLE,
                         "슬라이드에 쓴 모델 이름·가격·회사 사실의 출처와 열람일.",
                         body, "sources"))


def build_assets(out):
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    write_text(assets / "site.css", SITE_CSS.strip() + "\n")
    if not MERMAID_FILE.is_file():
        raise SystemExit("missing vendored mermaid: %s" % MERMAID_FILE)
    shutil.copyfile(str(MERMAID_FILE), str(assets / "mermaid.min.js"))
    digest = sha256_file(MERMAID_FILE)
    third_party = (
        "# Third-party assets\n\n"
        "## Mermaid\n\n"
        "- File: `mermaid.min.js`\n"
        "- Version: %s\n"
        "- Source: %s\n"
        "- License: %s (Copyright (c) 2014-present, Knut Sveidqvist and contributors)\n"
        "- SHA-256: `%s`\n"
        "- Vendored so the site renders diagrams offline (no external requests).\n"
        % (MERMAID_VERSION, MERMAID_URL, MERMAID_LICENSE, digest)
    )
    write_text(assets / "THIRD_PARTY.md", third_party)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def markdown_sources():
    """All markdown the site is responsible for (used by tests)."""
    paths = []
    paths.append(ROOT / "topics" / "README.md")
    paths.append(ROOT / "topics" / "SUMMARY.md")
    for topic in TOPICS:
        paths.append(ROOT / "topics" / topic["slug"] / "README.md")
    paths.append(ROOT / "examples" / "README.md")
    for item in EXAMPLES:
        paths.append(ROOT / "examples" / item["slug"] / "README.md")
    paths.append(ROOT / "sources" / "sources.md")
    paths.append(ROOT / "slides" / "notes.md")
    paths.append(ROOT / "README.md")
    for concept in CONCEPTS:
        paths.append(ROOT / "slides" / "concepts" / (concept["slug"] + ".md"))
    return paths


def build(out_dir):
    out = Path(out_dir)
    if out.resolve() == ROOT.resolve():
        raise SystemExit("refusing to build over the repository root")
    if out.exists():
        shutil.rmtree(str(out))
    out.mkdir(parents=True)
    build_assets(out)
    build_home(out)
    build_concepts(out)
    build_build_types(out)
    build_topics(out)
    build_summary(out)
    build_examples(out)
    build_slides(out)
    build_sources(out)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build docs/ for GitHub Pages.")
    parser.add_argument("--out", default=str(DOCS),
                        help="output directory (default: docs/)")
    args = parser.parse_args(argv)
    out = build(args.out)
    sys.stdout.write("built %s\n" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
