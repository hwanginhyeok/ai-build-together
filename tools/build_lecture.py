#!/usr/bin/env python3
"""Build a single self-contained offline lecture HTML file.

Standard library only (Python 3.9+). Run from anywhere:

    python3 tools/build_lecture.py

Generates lecture/ai-build-together-lecture.html from:
- slides/index.html (+ slides/img/original/* and topics/*/sample/* inlined)
- slides/notes.md (speaker notes, hidden by default, toggled with N)
- topics/*/README.md (13-field summary sheets inserted after each topic slide)
- sources/sources.md (full source appendix at the end)

Deterministic: running twice produces byte-identical output.
"""

import argparse
import base64
import html
import mimetypes
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "lecture" / "ai-build-together-lecture.html"

sys.path.insert(0, str(ROOT / "tools"))
import build_site  # noqa: E402


MIME_MAP = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
}

SLIDE_RE = re.compile(
    r'(<section\b[^>]*class="[^"]*\bslide\b[^"]*"[^>]*>)(.*?)(</section>)',
    re.S,
)
IMG_SRC_RE = re.compile(r'(<img\b[^>]*\bsrc=")([^"]+)(")')
DATA_TOPIC_RE = re.compile(r'\bdata-topic="([^"]+)"')
ID_RE = re.compile(r'\bid="([^"]+)"')
DATA_SEC_RE = re.compile(r'\bdata-sec="([^"]+)"')
SLIDE_REFS_RE = re.compile(
    r'(<text\b[^>]*\bdata-slide-refs="([^"]+)"'
    r'(?:[^>]*\bdata-slide-suffix="([^"]*)")?[^>]*>)(.*?)(</text>)',
    re.S,
)


def esc(text):
    return html.escape(text, quote=False)


def esc_attr(text):
    return html.escape(text, quote=True)


def _inline_images(fragment, base_dir):
    """Replace local <img src="..."> with data URIs; reject external URLs."""
    def repl(match):
        prefix, raw_src, suffix = match.group(1), match.group(2), match.group(3)
        lowered = raw_src.strip().lower()
        if lowered.startswith("data:"):
            return match.group(0)
        if lowered.startswith(("http://", "https://", "//")):
            raise ValueError("External image URL not allowed in lecture: %r" % raw_src)
        path = (base_dir / raw_src).resolve()
        if not path.is_file():
            raise FileNotFoundError("Missing image referenced by slide: %s (%s)" % (raw_src, path))
        ext = path.suffix.lower()
        mime = MIME_MAP.get(ext) or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return "%sdata:%s;base64,%s%s" % (prefix, mime, encoded, suffix)

    return IMG_SRC_RE.sub(repl, fragment)


def _inline_md_text(text):
    """Render inline markdown (bold, code, links, bare URLs) for lecture tables/notes."""
    resolver = build_site.Resolver("sources", "sources", "")
    rendered = build_site._inline(text, resolver)
    return rendered.replace("<a href=", '<a target="_blank" rel="noopener" href=')


def _parse_notes(notes_path):
    """Return (notes_by_num: dict[int, tuple[str, str]], tips_html: str)."""
    md = notes_path.read_text(encoding="utf-8")
    sections = []
    cur_title = None
    cur_lines = []
    for line in md.splitlines():
        if line.startswith("## "):
            if cur_title is not None:
                sections.append((cur_title, "\n".join(cur_lines).strip()))
            cur_title = line[3:].strip()
            cur_lines = []
        elif cur_title is not None:
            cur_lines.append(line)
    if cur_title is not None:
        sections.append((cur_title, "\n".join(cur_lines).strip()))

    by_num = {}
    tips_html = ""
    for title, body in sections:
        m = re.match(r"^(\d+)\s*·\s*(.*)$", title)
        if m:
            num = int(m.group(1))
            by_num[num] = (title, _inline_md_text(body).replace("\n", "<br>"))
        elif "진행 팁" in title:
            items = []
            for ln in body.splitlines():
                ln = ln.strip()
                if ln.startswith("- "):
                    items.append("<li>%s</li>" % _inline_md_text(ln[2:]))
            tips_html = "<ul>%s</ul>" % "".join(items) if items else _inline_md_text(body)
    return by_num, tips_html


def _parse_sources(sources_path):
    """Parse sources/sources.md table rows and extra note sections."""
    md = sources_path.read_text(encoding="utf-8")
    lines = md.splitlines()
    intro = ""
    rows = []
    extra_sections = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not intro and line.strip() and not line.startswith("#") and not line.startswith("|"):
            intro = line.strip()
        if line.strip().startswith("| # |"):
            i += 2  # skip header + separator
            while i < n and lines[i].strip().startswith("|"):
                cells = build_site._split_row(lines[i])
                if len(cells) >= 6:
                    rows.append(cells[:6])
                i += 1
            continue
        if line.startswith("## "):
            heading = line[3:].strip()
            i += 1
            bullets = []
            cur = []
            while i < n and not lines[i].startswith("## "):
                s = lines[i].strip()
                if s.startswith("- "):
                    if cur:
                        bullets.append(" ".join(cur))
                    cur = [s[2:].strip()]
                elif s and cur:
                    cur.append(s)
                i += 1
            if cur:
                bullets.append(" ".join(cur))
            extra_sections.append((heading, bullets))
            continue
        i += 1
    return intro, rows, extra_sections


def _summary_slides_for_topic(topic, idx_in_topics):
    """Build 2 slides (6 rows + 7 rows) from topics/<slug>/README.md."""
    slug = topic["slug"]
    readme = ROOT / "topics" / slug / "README.md"
    md = readme.read_text(encoding="utf-8")
    _, _, section = build_site.split_summary_section(md)
    if section is None:
        raise ValueError("Missing ## 프로젝트 요약표 in %s" % readme)
    rows = build_site.parse_summary_rows(section)
    if len(rows) != 13:
        raise ValueError("%s: expected 13 summary rows, got %d" % (slug, len(rows)))

    # Split 6 + 7 so character volume per slide stays balanced (~600-700 chars each).
    chunks = [
        ("1/2 · 개요 · 대상 · 준비 · 비용", rows[:6]),
        ("2/2 · 범위 · 확장 · 개념 · 주의", rows[6:]),
    ]
    resolver = build_site.Resolver("topic", "topics/%s" % slug, "")
    out_slides = []
    for part_idx, (part_label, chunk) in enumerate(chunks, 1):
        trs = []
        for label, content in chunk:
            if label.strip() == "구성도·예시":
                content = content.replace("아래 실제 시스템 구성도 그림", "앞 장의 시스템 구성도")
                content = content.replace("아래 구성도", "앞 장의 구성도")
            lbl_html = build_site._inline(label, resolver)
            val_html = build_site._inline(content, resolver).replace(
                "<a href=", '<a target="_blank" rel="noopener" href='
            )
            trs.append('<tr><th scope="row">%s</th><td>%s</td></tr>' % (lbl_html, val_html))
        slide_id = "summary-%s-%d" % (slug, part_idx)
        notice = (
            '<div class="sum-notice">교육용 · 투자 조언 아님 — 가상 데이터 기반 소프트웨어 연습</div>'
            if topic.get("trading") and part_idx == 1 else ""
        )
        kicker = (
            "9 · 내 도구 상자 요약표 (%s)" % esc(part_label)
            if topic.get("part") == 9
            else "8 · 주제 %d/%d 요약표 (%s)" % (idx_in_topics + 1, sum(1 for t in build_site.TOPICS if t.get("part") != 9), esc(part_label))
        )
        back_label = "← 내 도구 상자 슬라이드로" if topic.get("part") == 9 else "← 주제 슬라이드로"
        sec_label = "9 · 내 도구 상자 요약표" if topic.get("part") == 9 else "8 · 주제 요약표"
        note_title = (
            "9부 · 내 도구 상자 요약표 (%d/2) — %s" % (part_idx, topic["title"])
            if topic.get("part") == 9
            else "주제 %d 요약표 (%d/2) — %s" % (idx_in_topics + 1, part_idx, topic["title"])
        )
        inner = (
            '<div class="kicker">%s</div>'
            '<div class="sum-head">'
            '<h2>%s — 프로젝트 요약표</h2>'
            '<a class="sref sum-back" href="#topic-%s">%s</a>'
            '</div>'
            '%s'
            '<div class="grow sum-wrap">'
            '<table class="sum-tbl"><tbody>%s</tbody></table>'
            '</div>'
            '<div class="slide-src">원천: topics/%s/README.md (13칸 프로젝트 요약표, 자동 생성)</div>'
            % (
                kicker,
                esc(topic["title"]),
                esc_attr(slug),
                back_label,
                notice,
                "".join(trs),
                esc(slug),
            )
        )
        out_slides.append({
            "attrs": 'class="slide" id="%s" data-sec="%s" data-summary-for="%s"' % (
                esc_attr(slide_id), esc_attr(sec_label), esc_attr(slug)
            ),
            "inner": inner,
            "note_title": note_title,
            "note_html": "<p><code>topics/%s/README.md</code>의 13칸 프로젝트 요약표에서 자동 생성되었습니다. 왼쪽 위 링크로 주제 설명 슬라이드로 돌아갈 수 있습니다.</p>" % esc(slug),
        })
    return out_slides


def _chunk_source_rows(rows, max_rows=8, max_chars=1550):
    """Split source table rows into pages that comfortably fit 1280x720."""
    pages = []
    cur = []
    cur_chars = 0
    for row in rows:
        weight = sum(len(c) for c in row) + 40
        if cur and (len(cur) >= max_rows or cur_chars + weight > max_chars):
            pages.append(cur)
            cur = []
            cur_chars = 0
        cur.append(row)
        cur_chars += weight
    if cur:
        pages.append(cur)
    return pages


def _map_slide_col(slide_col, orig_to_combined):
    """Translate 35-slide numbers in sources.md into combined-lecture numbers."""
    return re.sub(
        r"\b(\d+)\b",
        lambda m: str(orig_to_combined.get(int(m.group(1)), m.group(1))),
        slide_col,
    )


def _appendix_slides(sources_path, orig_to_combined):
    """Build paginated appendix slides from sources/sources.md."""
    intro, rows, extra_sections = _parse_sources(sources_path)
    pages = _chunk_source_rows(rows)
    total_pages = len(pages) + (1 if extra_sections else 0)
    slides = []

    for p_idx, page_rows in enumerate(pages, 1):
        trs = []
        for num, slide_col, claim, url, read_day, note in page_rows:
            mapped_slide = _map_slide_col(slide_col, orig_to_combined)
            trs.append(
                '<tr>'
                '<td class="n">%s</td>'
                '<td class="n">%s</td>'
                '<td>%s</td>'
                '<td class="src-url">%s</td>'
                '<td class="n">%s</td>'
                '<td>%s</td>'
                '</tr>'
                % (
                    _inline_md_text(num),
                    _inline_md_text(mapped_slide),
                    _inline_md_text(claim),
                    _inline_md_text(url),
                    _inline_md_text(read_day),
                    _inline_md_text(note),
                )
            )
        slide_id = "appendix-sources" if p_idx == 1 else ("appendix-sources-%d" % p_idx)
        intro_html = '<p class="lead" style="font-size:14.5px; margin-bottom:8px;">%s</p>' % _inline_md_text(intro) if p_idx == 1 and intro else ""
        inner = (
            '<div class="kicker">부록 · 전체 출처 목록 (%d/%d)</div>'
            '<h2>출처 목록 (sources/sources.md)</h2>'
            '%s'
            '<div class="grow app-wrap">'
            '<table class="app-tbl">'
            '<thead><tr><th style="width:34px">#</th><th style="width:66px">슬라이드</th><th>주장(사실)</th><th style="width:270px">URL</th><th style="width:46px">열람</th><th style="width:170px">비고</th></tr></thead>'
            '<tbody>%s</tbody>'
            '</table>'
            '</div>'
            '<div class="slide-src">원천: sources/sources.md (자동 생성 · 열람일 08=2026-12-08, 10=2026-12-10, 17=2026-12-17)</div>'
            % (p_idx, total_pages, intro_html, "".join(trs))
        )
        slides.append({
            "attrs": 'class="slide" id="%s" data-sec="부록 · 출처"' % esc_attr(slide_id),
            "inner": inner,
            "note_title": "부록 · 출처 목록 (%d/%d)" % (p_idx, total_pages),
            "note_html": "<p><code>sources/sources.md</code>에서 자동 생성된 전체 출처 목록입니다. 수업 재사용 전 모델명·가격을 원문 URL에서 다시 확인하세요.</p>",
        })

    if extra_sections:
        cards = []
        for heading, bullets in extra_sections:
            mapped_bullets = [
                re.sub(
                    r"슬라이드\s+(\d+)",
                    lambda m: "슬라이드 %d" % orig_to_combined.get(int(m.group(1)), int(m.group(1))),
                    b,
                )
                for b in bullets
            ]
            lis = "".join("<li>%s</li>" % _inline_md_text(b) for b in mapped_bullets)
            cards.append('<div class="card"><h3>%s</h3><ul class="pts" style="font-size:15.5px; margin-top:8px;">%s</ul></div>' % (esc(heading), lis))
        inner = (
            '<div class="kicker">부록 · 전체 출처 목록 (%d/%d)</div>'
            '<h2>미확인 항목 및 슬라이드 안 가정 계산</h2>'
            '<div class="grow" style="display:flex; flex-direction:column; gap:16px; margin-top:8px;">%s</div>'
            '<div class="slide-src">원천: sources/sources.md (미확인 및 계산 가정, 자동 생성)</div>'
            % (total_pages, total_pages, "".join(cards))
        )
        slides.append({
            "attrs": 'class="slide" id="appendix-sources-notes" data-sec="부록 · 출처"',
            "inner": inner,
            "note_title": "부록 · 미확인 항목 및 가정 계산 (%d/%d)" % (total_pages, total_pages),
            "note_html": "<p>벤더 원문에서 확인되지 않아 슬라이드 수치에서 제외한 항목과 수업 예시용 가정 계산 근거입니다.</p>",
        })
    return slides


LECTURE_EXTRA_CSS = r"""
  /* Summary sheet & source appendix tables */
  .sum-head{ display:flex; align-items:baseline; justify-content:space-between; gap:16px; margin-bottom:6px; }
  .sum-back{ font-size:13.5px; font-weight:700; text-decoration:none; }
  .sum-notice{
    background:var(--warn-soft); border:1px solid var(--warn); color:var(--warn);
    border-radius:8px; padding:5px 12px; font-size:13px; font-weight:700; margin-bottom:8px;
  }
  .sum-wrap{ min-height:0; }
  table.sum-tbl{ width:100%; border-collapse:collapse; font-size:13.5px; line-height:1.42; table-layout:fixed; }
  table.sum-tbl th{
    width:118px; text-align:left; font-size:13px; font-weight:700; color:var(--sub);
    background:var(--soft); padding:7px 10px; border-bottom:1px solid var(--line); vertical-align:top;
  }
  table.sum-tbl td{
    padding:7px 12px; border-bottom:1px solid var(--line); vertical-align:top;
    overflow-wrap:anywhere; color:var(--ink);
  }
  table.sum-tbl tr:last-child th, table.sum-tbl tr:last-child td{ border-bottom:none; }
  table.sum-tbl code{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:.9em; background:var(--code-bg); padding:1px 4px; border-radius:4px; }

  .app-wrap{ min-height:0; }
  table.app-tbl{ width:100%; border-collapse:collapse; font-size:12px; line-height:1.38; table-layout:fixed; }
  table.app-tbl th{
    text-align:left; font-size:12px; font-weight:700; color:var(--sub);
    border-bottom:2px solid var(--line); padding:5px 7px; background:var(--soft);
  }
  table.app-tbl td{
    padding:5px 7px; border-bottom:1px solid var(--line); vertical-align:top; overflow-wrap:anywhere;
  }
  table.app-tbl td.src-url a{ color:var(--accent); text-decoration:underline; word-break:break-all; }
  table.app-tbl tr:last-child td{ border-bottom:none; }

  /* HUD & Modals */
  .hud button.pill{ width:auto; padding:0 9px; font-size:12.5px; font-weight:600; }
  .hud button.pill.active{ background:var(--accent-soft); color:var(--accent); border-color:var(--accent); }
  .overlay{
    position:absolute; inset:0; z-index:40; background:rgba(16,20,29,.42);
    display:none; align-items:center; justify-content:center; padding:32px;
  }
  .overlay.open{ display:flex; }
  .toc-box{
    width:100%; max-width:1060px; max-height:640px; overflow:auto;
    background:var(--bg); color:var(--ink); border:1px solid var(--line);
    border-radius:16px; padding:24px 28px; box-shadow:0 20px 50px rgba(0,0,0,.22);
  }
  .toc-top{ display:flex; align-items:center; justify-content:space-between; margin-bottom:14px; }
  .toc-top h2{ font-size:22px; margin:0; }
  .toc-close{
    background:none; border:1px solid var(--line); color:var(--sub);
    border-radius:8px; padding:4px 10px; font-size:13px; cursor:pointer;
  }
  .toc-cols{ display:grid; grid-template-columns:1fr 1.45fr; gap:20px; }
  .toc-sec-h{ font-size:12px; font-weight:800; letter-spacing:.1em; color:var(--accent); text-transform:uppercase; margin:12px 0 6px; }
  .toc-sec-h:first-child{ margin-top:0; }
  .toc-list{ display:flex; flex-direction:column; gap:5px; }
  .toc-item{
    display:flex; align-items:center; justify-content:space-between; gap:10px;
    background:var(--soft); border:1px solid var(--line); border-radius:9px;
    padding:7px 11px; font-size:13.5px; color:var(--ink); text-decoration:none; cursor:pointer;
  }
  .toc-item:hover{ border-color:var(--accent); color:var(--accent); }
  .toc-item .tnum{ font-size:12px; color:var(--sub); font-variant-numeric:tabular-nums; white-space:nowrap; }
  .toc-topic-row{ display:flex; gap:6px; align-items:stretch; }
  .toc-topic-row .toc-item.main{ flex:1; }
  .toc-topic-row .toc-item.sub{ padding:7px 9px; font-size:12px; color:var(--accent); font-weight:700; white-space:nowrap; }

  .notes-drawer{
    position:absolute; left:24px; right:24px; bottom:50px; z-index:35;
    background:var(--bg); color:var(--ink); border:1px solid var(--accent);
    border-radius:14px; padding:14px 18px; max-height:230px; overflow:auto;
    box-shadow:0 12px 32px rgba(0,0,0,.22); display:none;
  }
  .notes-drawer.open{ display:block; }
  .notes-head{ display:flex; align-items:center; justify-content:space-between; margin-bottom:6px; font-size:13px; color:var(--accent); font-weight:800; }
  .notes-body{ font-size:14.5px; line-height:1.55; color:var(--ink); }
  .notes-tips{ margin-top:10px; padding-top:8px; border-top:1px solid var(--line); font-size:12.5px; color:var(--sub); }
  .notes-tips ul{ padding-left:18px; margin:4px 0 0; }

  @media print{
    @page{ size:1280px 720px; margin:0; }
    html, body{ height:auto; overflow:visible !important; display:block !important; background:#ffffff !important; color:#1a1f2e !important; }
    #bar, .hud, .overlay, .notes-drawer, .lightbox{ display:none !important; }
    .stage{ width:1280px !important; height:auto !important; transform:none !important; }
    .slide{
      position:relative !important; inset:auto !important; display:flex !important;
      width:1280px !important; height:720px !important;
      page-break-after:always; break-after:page; overflow:hidden;
    }
    .slide:last-of-type{ page-break-after:auto; break-after:auto; }
  }
"""


def build_lecture(out_path=DEFAULT_OUT):
    out_path = Path(out_path)
    deck_html = (ROOT / "slides" / "index.html").read_text(encoding="utf-8")

    # Extract CSS from slides/index.html
    style_m = re.search(r"<style>(.*?)</style>", deck_html, re.S)
    if not style_m:
        raise ValueError("Could not locate <style> in slides/index.html")
    base_css = style_m.group(1)

    # Extract shared SVG defs
    defs_m = re.search(r"(<!-- shared arrow markers -->.*?</svg>)", deck_html, re.S)
    shared_defs = defs_m.group(1) if defs_m else ""

    notes_by_num, tips_html = _parse_notes(ROOT / "slides" / "notes.md")
    topic_map = {t["slug"]: (idx, t) for idx, t in enumerate(build_site.TOPICS)}

    BASE_SLIDE_COUNT = 56
    slides = []
    deck_matches = list(SLIDE_RE.finditer(deck_html))
    if len(deck_matches) != BASE_SLIDE_COUNT:
        raise ValueError("Expected %d base slides in slides/index.html, got %d" % (BASE_SLIDE_COUNT, len(deck_matches)))

    orig_to_combined = {}
    for orig_idx, m in enumerate(deck_matches, 1):
        open_tag, inner, _ = m.group(1), m.group(2), m.group(3)
        attrs = open_tag[len("<section"):-1].strip()
        inlined_inner = _inline_images(inner, ROOT / "slides")
        note_title, note_html = notes_by_num.get(orig_idx, ("슬라이드 %d" % orig_idx, ""))
        orig_to_combined[orig_idx] = len(slides) + 1
        slides.append({
            "attrs": attrs,
            "inner": inlined_inner,
            "note_title": note_title,
            "note_html": note_html,
        })
        topic_m = DATA_TOPIC_RE.search(open_tag)
        if topic_m:
            slug = topic_m.group(1)
            t_idx, topic = topic_map[slug]
            slides.extend(_summary_slides_for_topic(topic, t_idx))

    appendix_start_idx = len(slides) + 1
    slides.extend(_appendix_slides(ROOT / "sources" / "sources.md", orig_to_combined))

    # Compute final 1-based slide numbers by slide id and section
    id_to_num = {}
    sec_first = {}
    for pos, s in enumerate(slides, 1):
        id_m = ID_RE.search(s["attrs"])
        if id_m:
            id_to_num[id_m.group(1)] = pos
        sec_m = DATA_SEC_RE.search(s["attrs"])
        if sec_m:
            sec_name = sec_m.group(1)
            if sec_name not in sec_first:
                sec_first[sec_name] = pos

    total_count = len(slides)
    summary_count = sum(1 for s in slides if "data-summary-for=" in s["attrs"])
    appendix_count = total_count - BASE_SLIDE_COUNT - summary_count

    # Rewrite dynamic slide counts & cross-references in combined slides
    def rewrite_refs(text):
        text = re.sub(
            r'<span class="deck-repo-note">.*?</span>\s*\(<span class="deck-total">총 \d+장</span>\)\.',
            '이 파일 하나에 모든 슬라이드·주제 요약표·출처 부록이 함께 들어 있습니다 '
            '(<span class="deck-total">총 %d장 (본문 %d · 요약표 %d · 출처 %d)</span>).'
            % (total_count, BASE_SLIDE_COUNT, summary_count, appendix_count),
            text,
            flags=re.S,
        )
        text = re.sub(
            r'<span class="deck-closing-note">.*?</span>',
            '이 파일 하나에 전체 슬라이드·주제 요약표·출처 부록이 들어 있습니다.',
            text,
            flags=re.S,
        )
        text = text.replace(
            '<span class="deck-total">총 %d장</span>' % BASE_SLIDE_COUNT,
            '<span class="deck-total">총 %d장 (본문 %d · 요약표 %d · 출처 %d)</span>'
            % (total_count, BASE_SLIDE_COUNT, summary_count, appendix_count),
        )

        def ref_repl(rm):
            open_t, refs_csv, suffix, _, close_t = rm.groups()
            nums = [str(id_to_num[rid.strip()]) for rid in refs_csv.split(",") if rid.strip() in id_to_num]
            label = " · ".join(nums) + "장" + (suffix or "") + " →"
            return open_t + label + close_t

        return SLIDE_REFS_RE.sub(ref_repl, text)

    section_tags = []
    for pos, s in enumerate(slides, 1):
        rewritten = rewrite_refs(s["inner"])
        note_attr = ' data-note-idx="%d"' % (pos - 1)
        section_tags.append("<section %s%s>\n%s\n</section>" % (s["attrs"], note_attr, rewritten))

    # Build Contents (M) modal links
    concept_secs = [
        ("표지", "AI로 같이 만들기 (표지)", sec_first.get("AI로 같이 만들기", 1)),
        ("1", "1부 · 무엇을 만들고 싶은가", sec_first.get("1 · 무엇을 만들지", 3)),
        ("2", "2부 · AI 산업의 다섯 층", sec_first.get("2 · 다섯 층", 5)),
        ("3", "3부 · LLM은 어떻게 작동하나", sec_first.get("3 · LLM 작동", 7)),
        ("4", "4부 · 모델을 부르는 4가지 방법", sec_first.get("4 · 호출 방법", 13)),
        ("5", "5부 · 회사와 모델 한눈에", sec_first.get("5 · 회사와 모델", 16)),
        ("6", "6부 · 싸게 쓰는 법", sec_first.get("6 · 싸게 쓰는 법", 18)),
        ("7", "7부 · 개념 → 오늘의 만들기", sec_first.get("7 · 오늘의 만들기", 21)),
        ("8", "8부 · 주제 %d선 지도" % build_site.LESSON_COUNT,
         sec_first.get("8 · 주제 13선", 23)),
        ("9", "9부 · 내 도구 상자", sec_first.get("9 · 내 도구 상자", 49)),
    ]
    concept_links = "".join(
        '<a class="toc-item" data-jump="%d"><span>%s</span><span class="tnum">%d장</span></a>'
        % (p - 1, esc(lbl), p)
        for _, lbl, p in concept_secs
    )

    topic_links = []
    for idx, t in enumerate(build_site.TOPICS):
        slug = t["slug"]
        t_pos = id_to_num["topic-%s" % slug]
        s_pos = id_to_num["summary-%s-1" % slug]
        prefix = "9부." if t.get("part") == 9 else ("%d." % (idx + 1))
        topic_links.append(
            '<div class="toc-topic-row">'
            '<a class="toc-item main" data-jump="%d"><span>%s %s</span><span class="tnum">%d장</span></a>'
            '<a class="toc-item sub" data-jump="%d">요약표 (%d–%d장)</a>'
            '</div>'
            % (t_pos - 1, prefix, esc(t["title"]), t_pos, s_pos - 1, s_pos, s_pos + 1)
        )

    checklist_pos = id_to_num["s-checklist"]
    appendix_pos = appendix_start_idx

    toc_html = (
        '<div class="overlay" id="toc-modal" role="dialog" aria-modal="true" aria-label="강의 목차">'
        '<div class="toc-box">'
        '<div class="toc-top"><h2>목차 (M)</h2><button class="toc-close" id="toc-close" type="button">닫기 (Esc)</button></div>'
        '<div class="toc-cols">'
        '<div>'
        '<div class="toc-sec-h">개념 (1–9부)</div><div class="toc-list">%s</div>'
        '<div class="toc-sec-h">체크리스트 &amp; 출처</div><div class="toc-list">'
        '<a class="toc-item" data-jump="%d"><span>체크리스트 · 오늘 만들 것 정하기</span><span class="tnum">%d장</span></a>'
        '<a class="toc-item" data-jump="%d"><span>전체 출처 부록 (%d장)</span><span class="tnum">%d–%d장</span></a>'
        '</div>'
        '</div>'
        '<div>'
        '<div class="toc-sec-h">주제 %d선 + 9부 도구 상자 (요약표)</div><div class="toc-list">%s</div>'
        '</div>'
        '</div></div></div>'
        % (
            concept_links,
            checklist_pos - 1, checklist_pos,
            appendix_pos - 1, appendix_count, appendix_pos, total_count,
            build_site.LESSON_COUNT,
            "".join(topic_links),
        )
    )

    notes_json_items = []
    for s in slides:
        t_esc = s["note_title"].replace("\\", "\\\\").replace('"', '\\"')
        h_esc = s["note_html"].replace("\\", "\\\\").replace('"', '\\"').replace("</script>", "<\\/script>")
        notes_json_items.append('{"t":"%s","h":"%s"}' % (t_esc, h_esc))
    tips_esc = tips_html.replace("\\", "\\\\").replace('"', '\\"').replace("</script>", "<\\/script>")

    script = r"""<script>
(function(){
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var stage = document.getElementById('stage');
  var numEl = document.getElementById('num');
  var secEl = document.getElementById('sec');
  var bar = document.getElementById('bar');
  var tocModal = document.getElementById('toc-modal');
  var tocBtn = document.getElementById('toc-btn');
  var notesDrawer = document.getElementById('notes-panel');
  var notesBtn = document.getElementById('notes-btn');
  var notesTitle = document.getElementById('notes-title');
  var notesBody = document.getElementById('notes-body');
  var NOTES = [""" + ",".join(notes_json_items) + r"""];
  var i = 0;

  function clamp(n){ return Math.max(0, Math.min(slides.length - 1, n)); }
  function renderNotes(){
    var item = NOTES[i] || {t: '', h: ''};
    notesTitle.textContent = '발표자 노트 (N) — ' + item.t;
    notesBody.innerHTML = item.h || '<p class="muted">이 슬라이드에는 별도 발표자 노트가 없습니다.</p>';
  }
  function show(n){
    i = clamp(n);
    slides.forEach(function(s, k){ s.classList.toggle('on', k === i); });
    numEl.textContent = (i + 1) + ' / ' + slides.length;
    secEl.textContent = slides[i].getAttribute('data-sec') || '';
    bar.style.width = ((i + 1) / slides.length * 100) + '%';
    renderNotes();
    try { history.replaceState(null, '', '#' + (i + 1)); } catch(e) {}
  }
  function toggleToc(force){
    var open = (typeof force === 'boolean') ? force : !tocModal.classList.contains('open');
    tocModal.classList.toggle('open', open);
    tocBtn.classList.toggle('active', open);
  }
  function toggleNotes(force){
    var open = (typeof force === 'boolean') ? force : !notesDrawer.classList.contains('open');
    notesDrawer.classList.toggle('open', open);
    notesBtn.classList.toggle('active', open);
  }
  function fit(){
    var s = Math.min(window.innerWidth / 1280, window.innerHeight / 720);
    stage.style.transform = 'scale(' + s + ')';
  }
  window.addEventListener('resize', fit);
  fit();

  var lb = document.createElement('div');
  lb.id = 'lightbox';
  lb.className = 'lightbox';
  lb.setAttribute('role', 'dialog');
  lb.setAttribute('aria-modal', 'true');
  lb.setAttribute('aria-label', '이미지 크게 보기');
  lb.innerHTML = '<div class="lb-box"><img id="lb-img" alt=""><div class="lb-cap" id="lb-cap"></div><div class="lb-hint">클릭하거나 Esc를 누르면 닫힙니다</div></div>';
  document.body.appendChild(lb);
  var lbImg = document.getElementById('lb-img');
  var lbCap = document.getElementById('lb-cap');
  function openLb(src, cap){
    lbImg.src = src; lbImg.alt = cap || ''; lbCap.textContent = cap || '';
    lb.classList.add('open');
  }
  function closeLb(){ lb.classList.remove('open'); }
  lb.addEventListener('click', function(e){ e.stopPropagation(); closeLb(); });

  document.addEventListener('keydown', function(e){
    if (e.key === 'Escape'){
      if (lb.classList.contains('open')){ e.preventDefault(); closeLb(); return; }
      toggleToc(false); toggleNotes(false); return;
    }
    if (lb.classList.contains('open')) return;
    if (e.key === 'm' || e.key === 'M'){ e.preventDefault(); toggleToc(); return; }
    if (e.key === 'n' || e.key === 'N'){ e.preventDefault(); toggleNotes(); return; }
    if (e.key === 'd' || e.key === 'D'){ document.body.classList.toggle('dark'); return; }
    if (tocModal.classList.contains('open')) return;
    if (['ArrowRight','ArrowDown','PageDown',' '].indexOf(e.key) >= 0){ e.preventDefault(); show(i + 1); }
    else if (['ArrowLeft','ArrowUp','PageUp'].indexOf(e.key) >= 0){ e.preventDefault(); show(i - 1); }
    else if (e.key === 'Home'){ show(0); }
    else if (e.key === 'End'){ show(slides.length - 1); }
  });

  stage.addEventListener('click', function(e){
    var stepImg = e.target.closest('.step-img img');
    if (stepImg){
      e.preventDefault(); e.stopPropagation();
      var card = stepImg.closest('.step-card');
      var capEl = card && card.querySelector('.step-cap');
      openLb(stepImg.src, (capEl && capEl.textContent) || stepImg.alt);
      return;
    }
    if (e.target.closest('.ctl, #toc-modal, #notes-panel, a, button')) return;
    if (e.clientX < window.innerWidth * 0.22) show(i - 1); else show(i + 1);
  });

  document.addEventListener('click', function(e){
    var jumpEl = e.target.closest('[data-jump]');
    if (jumpEl){
      e.preventDefault(); e.stopPropagation();
      var idx = parseInt(jumpEl.getAttribute('data-jump'), 10);
      if (!isNaN(idx)){ show(idx); toggleToc(false); }
      return;
    }
    var a = e.target.closest('a[href^="#"], a[xlink\\:href^="#"]');
    if (!a) return;
    var href = a.getAttribute('href') || a.getAttribute('xlink:href') || '';
    var targetId = href.slice(1);
    if (!targetId) return;
    var idx2 = slides.findIndex(function(s){ return s.id === targetId; });
    if (idx2 >= 0){ e.preventDefault(); e.stopPropagation(); show(idx2); }
  });

  tocModal.addEventListener('click', function(e){
    if (e.target === tocModal) toggleToc(false);
  });
  document.getElementById('toc-close').addEventListener('click', function(){ toggleToc(false); });
  document.getElementById('notes-close').addEventListener('click', function(){ toggleNotes(false); });
  tocBtn.addEventListener('click', function(e){ e.stopPropagation(); toggleToc(); });
  notesBtn.addEventListener('click', function(e){ e.stopPropagation(); toggleNotes(); });
  document.getElementById('prev').addEventListener('click', function(e){ e.stopPropagation(); show(i - 1); });
  document.getElementById('next').addEventListener('click', function(e){ e.stopPropagation(); show(i + 1); });
  document.getElementById('theme').addEventListener('click', function(e){
    e.stopPropagation(); document.body.classList.toggle('dark');
  });

  var rawHash = (location.hash || '').slice(1);
  var hashIdx = rawHash ? slides.findIndex(function(s){ return s.id === rawHash; }) : -1;
  var h = parseInt(rawHash, 10);
  show(hashIdx >= 0 ? hashIdx : (isNaN(h) ? 0 : h - 1));
})();
</script>"""

    hud_html = (
        '<div class="hud">'
        '<div style="display:flex; align-items:center; gap:8px;">'
        '<span class="ctl"><button id="prev" aria-label="이전">‹</button></span>'
        '<span class="ctl"><button id="next" aria-label="다음">›</button></span>'
        '<span class="ctl"><button class="pill" id="toc-btn" type="button" title="목차 열기 (M)">목차 (M)</button></span>'
        '<span class="ctl"><button class="pill" id="notes-btn" type="button" title="발표자 노트 (N)">노트 (N)</button></span>'
        '<span id="sec" style="margin-left:6px;"></span>'
        '</div>'
        '<div style="display:flex; align-items:center; gap:10px;">'
        '<span class="ctl"><button id="theme" aria-label="다크 모드 전환" title="다크 모드 전환 (D)">◐</button></span>'
        '<span id="num"></span>'
        '</div>'
        '</div>'
    )

    notes_drawer_html = (
        '<div class="notes-drawer" id="notes-panel" role="region" aria-label="발표자 노트">'
        '<div class="notes-head"><span id="notes-title">발표자 노트 (N)</span>'
        '<button class="toc-close" id="notes-close" type="button">닫기</button></div>'
        '<div class="notes-body" id="notes-body"></div>'
        '<div class="notes-tips"><b>진행 팁</b>%s</div>'
        '</div>'
        % tips_html
    )

    out_html = (
        '<!doctype html>\n<html lang="ko">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>AI로 같이 만들기 — 전체 강의자료</title>\n'
        '<style>%s\n%s</style>\n'
        '</head>\n<body>\n%s\n<div id="bar"></div>\n<div class="stage" id="stage">\n%s\n%s\n%s\n%s\n</div>\n%s\n</body>\n</html>\n'
        % (
            base_css,
            LECTURE_EXTRA_CSS,
            shared_defs,
            "\n\n".join(section_tags),
            toc_html,
            notes_drawer_html,
            hud_html,
            script,
        )
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out_html)
    return out_path, total_count


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build self-contained lecture HTML.")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output HTML path")
    args = parser.parse_args(argv)
    out, count = build_lecture(args.out)
    sys.stdout.write("built %s (%d slides, %d bytes)\n" % (out, count, out.stat().st_size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
