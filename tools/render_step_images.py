#!/usr/bin/env python3
"""Render high-DPI white-background step images for Slide 3 and all 11 topics.

Designed at 360x210 CSS px (540x205 for 2x2 grids) and rendered at 3x scale
(1080x630 / 1620x615 PNG) with >=13px CSS main text so text stays >=12px at
1280x720 slide size.

Run from anywhere: python3 tools/render_step_images.py
"""

import base64
import html
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def card_css(w, h):
    return """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%dpx;height:%dpx;overflow:hidden;background:#ffffff;color:#1a1f2e;
  font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;}
.wrap{width:%dpx;height:%dpx;padding:8px 10px;display:flex;flex-direction:column;gap:6px;background:#ffffff;justify-content:center;}
table{width:100%%;border-collapse:collapse;font-size:13px;line-height:1.3;}
th{text-align:left;background:#f2f5f9;color:#334155;font-weight:700;padding:4px 6px;border-bottom:1.5px solid #cbd5e1;white-space:nowrap;}
td{padding:4px 6px;border-bottom:1px solid #e2e8f0;vertical-align:top;}
.box{background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:7px 9px;font-size:13px;line-height:1.4;}
.box-a{background:#eff4ff;border:1px solid #93c5fd;border-radius:7px;padding:7px 9px;font-size:13px;line-height:1.4;}
.box-g{background:#ecfdf5;border:1px solid #6ee7b7;border-radius:7px;padding:7px 9px;font-size:13px;line-height:1.4;}
.box-w{background:#fffbeb;border:1px solid #fcd34d;border-radius:7px;padding:7px 9px;font-size:13px;line-height:1.4;}
.box-r{background:#fef2f2;border:1px solid #fca5a5;border-radius:7px;padding:7px 9px;font-size:13px;line-height:1.4;}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12.5px;}
.sub{color:#475569;font-size:12.5px;line-height:1.35;}
.ok{color:#0e7a52;font-weight:700;}
.bad{color:#b91c1c;font-weight:700;}
.acc{color:#1d4ed8;font-weight:700;}
.warn{color:#b45309;font-weight:700;}
.row{display:flex;gap:8px;align-items:stretch;}
.col{flex:1;min-width:0;}
.pill{display:inline-block;padding:1px 7px;border-radius:6px;background:#e8eefc;color:#1d4ed8;font-size:12.5px;font-weight:700;margin:0 4px 4px 0;}
.pill-g{background:#e6f4ee;color:#0e7a52;}
.pill-w{background:#fdf3e3;color:#b45309;}
""" % (w, h, w, h)


def esc(text):
    return html.escape(str(text), quote=True)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def data_uri(path):
    raw = Path(path).read_bytes()
    ext = Path(path).suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/" + ext
    return "data:%s;base64,%s" % (mime, base64.b64encode(raw).decode("ascii"))


def render_html_to_png(html_doc, out_png, width=360, height=210, scale=3):
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        html_file = td_p / "card.html"
        html_file.write_text(html_doc, encoding="utf-8")
        ud = td_p / "ud"
        env = dict(os.environ, HOME=td)
        cmd = [
            CHROME,
            "--headless=new",
            "--use-mock-keychain",
            "--disable-gpu",
            "--no-sandbox",
            "--user-data-dir=" + str(ud),
            "--force-device-scale-factor=" + str(scale),
            "--window-size=%d,%d" % (width, height),
            "--screenshot=" + str(out_png),
            html_file.as_uri(),
        ]
        res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=20)
        if res.returncode != 0 or not out_png.is_file():
            raise RuntimeError("Chrome screenshot failed for %s: %s" % (out_png, res.stderr))


def card_doc(body_html, width=360, height=210):
    return (
        '<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>%s</style></head>'
        '<body><div class="wrap">%s</div></body></html>'
        % (card_css(width, height), body_html)
    )


def render_slide3_web_service():
    """Capture a crisp white screenshot of examples/service/app.py rendered page."""
    sys.path.insert(0, str(ROOT / "examples" / "service"))
    try:
        app_mod = load_module("ex_service_app", ROOT / "examples" / "service" / "app.py")
        store_mod = load_module("ex_service_store", ROOT / "examples" / "service" / "store.py")
        html_str = app_mod.render_page(store_mod.load_all())
    finally:
        sys.path.pop(0)
    html_str = html_str.replace("margin: 40px auto;", "margin: 12px auto; background: #fff; color: #1a1f2e;")
    out = ROOT / "slides" / "img" / "type-web-service.png"
    render_html_to_png(html_str, out, width=640, height=480, scale=2)
    return out


# ---------------- 11 Topics ----------------

def build_news_shorts():
    mod = load_module("ns_run", ROOT / "topics" / "news-shorts" / "run.py")
    texts = mod.collect_articles()
    facts = mod.extract_facts(texts)
    lines = mod.build_script(facts)
    mod.verify_script(lines, facts)
    steps = ROOT / "topics" / "news-shorts" / "sample" / "steps"

    # 1-2. Trigger + Collect + Raw archive
    rows = []
    for fname, content in sorted(texts.items()):
        title_line = [ln.strip() for ln in content.splitlines() if ln.strip() and not ln.startswith("[")][0]
        rows.append("<tr><td class='mono'>%s</td><td>%s</td></tr>" % (esc(fname), esc(title_line[:16] + "…")))
    render_html_to_png(card_doc(
        '<div class="box-a">새벽 예약 수집 → 원문 <span class="acc">%d건</span> 보관</div>'
        '<table><tr><th>원문 파일</th><th>기사 제목</th></tr>%s</table>' % (len(texts), "".join(rows))
    ), steps / "01-collect.png")

    # 3. Review Card (mock)
    render_html_to_png(card_doc(
        '<div class="box-w">수집 기사 중 쓸 거리만 카드로 선정</div>'
        '<div class="box">'
        '<div><span class="pill">선정</span> <b>한솔동 단오 축제 집계</b></div>'
        '<div class="sub" style="margin-top:4px">원문 3건 연결 → 교차검증 대기</div>'
        '</div>'
    ), steps / "02-review-card.png")

    # 4. Cross-check facts.json
    frows = []
    for fact, files in sorted(facts.items(), key=lambda x: (-len(x[1]), x[0])):
        frows.append("<tr><td class='ok'>%s</td><td>%d곳</td><td class='mono'>%s</td></tr>" % (
            esc(mod.format_fact(fact)), len(files), esc(", ".join(f.replace(".txt", "") for f in files))))
    render_html_to_png(card_doc(
        '<table><tr><th>확인 사실</th><th>출처</th><th>원문</th></tr>%s</table>'
        '<div class="box-w"><b>1곳만 등장 제외:</b> 500명·15만명·24개·4곳·30회</div>' % "".join(frows)
    ), steps / "03-facts.png")

    # 5. Script + Fact Gate
    render_html_to_png(card_doc(
        '<div class="box" style="font-size:13px;line-height:1.45">'
        '1. 오늘 확인한 뉴스 숫자, 세 가지만 봅시다.<br>'
        '2. 첫째, 세 곳 기사가 <b>9일</b>로 일치합니다.<br>'
        '3. 둘째, 두 곳 기사가 <b>12,000명</b>으로 일치…</div>'
        '<div class="box-g"><span class="ok">PASS</span> verify_script(): 5줄 대본 숫자 일치</div>'
    ), steps / "04-script.png")

    # 7-8. Human check + Publish / Calendar (mock)
    render_html_to_png(card_doc(
        '<div class="box-w"><b>사람 확인:</b> 제목·숫자·출처 확인 뒤 승인</div>'
        '<table><tr><th>상태</th><th>채널</th><th>제목</th></tr>'
        '<tr><td><span class="pill pill-g">승인</span></td><td>쇼츠</td><td>한솔동 축제 숫자 3선</td></tr>'
        '<tr><td><span class="pill pill-w">보류</span></td><td>릴스</td><td>출근 전 재확인 대기</td></tr></table>'
    ), steps / "06-human-pub.png")


def build_multi_image_judge():
    mod = load_module("mij_run", ROOT / "topics" / "multi-image-judge" / "run.py")
    steps = ROOT / "topics" / "multi-image-judge" / "sample" / "steps"
    font_path = mod.find_font()

    # 1. Prompt + ratio
    render_html_to_png(card_doc(
        '<div class="box-a"><b>프롬프트:</b> 『한강 야경 사진전』 (1:1)</div>'
        '<div class="row">'
        '<div class="box col"><b>AI 1</b><br>한글 글자</div>'
        '<div class="box col"><b>AI 2</b><br>고해상도</div>'
        '<div class="box col"><b>AI 3</b><br>빠른 시안</div></div>'
    ), steps / "01-prompt.png")

    with tempfile.TemporaryDirectory() as td:
        cand_dir = Path(td)
        paths = mod.generate_candidates(out_dir=cand_dir, font_path=font_path)
        result = mod.rule_judge(paths)

        # 2. Save all candidates (actual 4 candidate PNGs)
        thumbs = "".join(
            '<div class="col" style="text-align:center">'
            '<img src="%s" style="width:78px;height:78px;border:1px solid #94a3b8;border-radius:6px">'
            '<div class="mono" style="margin-top:3px">후보 %d</div></div>'
            % (data_uri(p), idx) for idx, p in enumerate(paths, 1)
        )
        render_html_to_png(card_doc(
            '<div class="row">%s</div>'
            '<div class="box">generate_candidates(): 4장 모두 파일로 저장</div>' % thumbs
        ), steps / "02-candidates.png")

        # 3. Judge scoring
        srows = []
        for r in result["scores"]:
            sc = r["scores"]
            srows.append("<tr><td class='mono'>%s</td><td>%.1f</td><td>%.1f</td><td>%.1f</td><td class='acc'>%.1f</td></tr>" % (
                esc(r["file"].replace("candidate-", "#").replace(".png", "")),
                sc["resolution"], sc["contrast"], sc["text_safety"], r["total"]))
        render_html_to_png(card_doc(
            '<table><tr><th>후보</th><th>해상도</th><th>대비</th><th>안전</th><th>총점</th></tr>%s</table>' % "".join(srows)
        ), steps / "03-judge.png")

        # 4. Receipt JSON + Winner image
        win_uri = data_uri(cand_dir / result["winner"])
        render_html_to_png(card_doc(
            '<div class="row" style="align-items:center">'
            '<img src="%s" style="width:128px;height:128px;border:2px solid #0e7a52;border-radius:8px">'
            '<div class="col box mono" style="line-height:1.45">'
            'judge: "rule"<br>winner: "%s"<br>total: %.1f (1등)</div></div>'
            % (win_uri, esc(result["winner"]), result["scores"][0]["total"])
        ), steps / "04-receipt.png")

    # 5. Human confirm (mock)
    render_html_to_png(card_doc(
        '<div class="box-g"><span class="ok">1등 후보: candidate-1.png (10.0점)</span></div>'
        '<div class="box">☑ 실존 인물 없음 · ☑ 상표 없음 · ☑ 오탈자 없음</div>'
    ), steps / "05-human.png")


def build_blog_draft():
    mod = load_module("bd_run", ROOT / "topics" / "blog-draft" / "run.py")
    src = mod.load_source()
    facts = mod.extract_source_facts(src)
    cands = mod.load_candidates()
    steps = ROOT / "topics" / "blog-draft" / "sample" / "steps"

    # 1. Source material
    render_html_to_png(card_doc(
        '<div class="box">한솔서점 오픈 메모 — 손님 350명, 책 620권, 10~8시, 주차 40대, 2층</div>'
        '<div>%s</div>' % "".join('<span class="pill">%s</span>' % esc(mod.format_fact(f)) for f in sorted(facts))
    ), steps / "01-source.png")

    # 2. Draft candidates (show 3 representative lines + count)
    render_html_to_png(card_doc(
        '<div class="box" style="line-height:1.5">'
        '1. 첫날 손님은 350명이었습니다.<br>'
        '2. 첫날 620권의 책이 팔렸습니다.<br>'
        '4. 주차장은 <b>50대</b>까지 가능합니다.<br>'
        '<span class="sub">…총 5문장 후보 → 검증 게이트로 전달</span></div>'
    ), steps / "02-candidates.png")

    # 3. Verification gate
    render_html_to_png(card_doc(
        '<div class="box-g"><span class="ok">통과 4문장:</span> 350명 · 620권 · 10시~8시 · 2층</div>'
        '<div class="box-r"><span class="bad">기각 1문장:</span> "주차장은 50대까지…"<br>'
        '<span class="sub">사유: 원문에 없는 숫자 50 (원문은 40대)</span></div>'
    ), steps / "03-gate.png")

    # 5-6. Human approve + Publish + Log (mock)
    render_html_to_png(card_doc(
        '<div class="box-w"><b>사람 승인:</b> 제목·사진·숫자 검수 후 발행</div>'
        '<table><tr><th>시각</th><th>제목</th><th>발행 URL</th></tr>'
        '<tr><td class="mono">09:30</td><td>동네 서점 후기</td><td class="mono">example.invalid/12</td></tr></table>'
    ), steps / "05-human-pub.png")


def build_interview_clip():
    mod = load_module("ic_run", ROOT / "topics" / "interview-clip" / "run.py")
    cues = mod.parse_srt(mod.SRT_FILE.read_text(encoding="utf-8"))
    mod.assert_inside_safe_zone(cues)
    steps = ROOT / "topics" / "interview-clip" / "sample" / "steps"

    # 1-2. Source + SRT
    rows = "".join(
        "<tr><td class='mono'>%.1f–%.1fs</td><td>%s</td></tr>" % (c["start"], c["end"], esc(c["text"][:16] + "…"))
        for c in cues[:3]
    )
    render_html_to_png(card_doc(
        '<div class="box-a">원본: 1920×1080 8초 + SRT %d문장</div>'
        '<table><tr><th>구간</th><th>자막</th></tr>%s</table>' % (len(cues), rows)
    ), steps / "01-source.png")

    # 3. Cut list
    crows = "".join(
        "<tr><td class='mono'>clip-%02d</td><td class='mono'>%.1f→%.1fs</td><td>%.1f초</td></tr>"
        % (i, c["start"], c["end"], c["end"] - c["start"])
        for i, c in enumerate(cues, 1)
    )
    render_html_to_png(card_doc(
        '<table><tr><th>클립</th><th>구간</th><th>길이</th></tr>%s</table>' % crows
    ), steps / "02-cut.png")

    # 5. Safe zone gate
    render_html_to_png(card_doc(
        '<div class="box-g"><span class="ok">PASS</span> assert_inside_safe_zone() 통과<br>'
        '허용 구간: y 285px ~ 1635px</div>'
        '<div class="box">자막 위치: <b>y = %d~%dpx</b> (%dpx 글꼴)<br>'
        '<span class="sub">범위 이탈 시 빌드 즉시 실패</span></div>'
        % (mod.SUB_Y, mod.SUB_Y + mod.SUB_FONT_SIZE, mod.SUB_FONT_SIZE)
    ), steps / "04-safezone.png")

    # 6-7. Human approve + publish (mock)
    render_html_to_png(card_doc(
        '<div class="box-w"><b>사람 승인:</b> 출처 표기·자막 오탈자 점검</div>'
        '<table><tr><th>클립</th><th>안전영역</th><th>상태</th></tr>'
        '<tr><td class="mono">clip-01..04</td><td class="ok">통과</td><td>승인 대기</td></tr></table>'
    ), steps / "05-human-pub.png")


def build_scheduled_posting():
    mod = load_module("sp_run", ROOT / "topics" / "scheduled-posting" / "run.py")
    items = mod.load_queue(seed_file=mod.SEED_FILE, state_file=Path("/nonexistent"))
    steps = ROOT / "topics" / "scheduled-posting" / "sample" / "steps"

    # 1. Seed queue
    srows = "".join(
        "<tr><td class='mono'>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
        % (esc(x["id"]), esc(x["channel"]), esc(x["title"][:9] + "…"), esc(x["status"]))
        for x in items
    )
    render_html_to_png(card_doc(
        '<table><tr><th>ID</th><th>채널</th><th>제목</th><th>상태</th></tr>%s</table>' % srows
    ), steps / "01-seed.png")

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        app_item = mod.approve_post(items, "post-2", mod.DEMO_APPROVE_AT)
        # 2. Approval channel
        render_html_to_png(card_doc(
            '<div class="box-g"><span class="ok">승인: %s</span> (%s)<br>승인 시각: <span class="mono">%s</span></div>'
            '<div class="box-w"><span class="warn">미승인: post-3</span> (approved_at 없음 → 차단)</div>'
            % (esc(app_item["id"]), esc(app_item["title"][:12]), esc(app_item["approved_at"]))
        ), steps / "02-gate.png")

        # 3. Publish execution + unknown branch
        res = mod.run_due_posts(items, mod.DEMO_PUBLISH_AT, ledger_file=td_p / "ledger.jsonl")
        pub_txt = ", ".join(r["id"] for r in res["published"])
        render_html_to_png(card_doc(
            '<div class="box-g"><span class="ok">모의 발행 (%d건):</span> %s</div>'
            '<div class="box">건너뜀: post-3(미승인), post-4(시각 미도래)</div>'
            '<div class="box-w"><span class="warn">미확인 분기:</span> 타임아웃 시 재전송 금지</div>'
            % (len(res["published"]), esc(pub_txt))
        ), steps / "03-publish-unknown.png")

        # 4. Ledger JSONL
        ledger_lines = (td_p / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
        lrows = "".join(
            '<tr><td class="mono">%s</td><td class="mono">%s</td></tr>'
            % (esc(ln.split('"id": "')[1].split('"')[0]), esc(ln.split('"published_at": "')[1].split('"')[0]))
            for ln in ledger_lines
        )
        render_html_to_png(card_doc(
            '<table><tr><th>원장 ID</th><th>발행 시각</th></tr>%s</table>'
            '<div class="box-a">이미 원장에 있는 ID는 재실행해도 건너뜁니다(멱등성).</div>' % lrows
        ), steps / "04-ledger.png")


def build_agent_team():
    mod = load_module("at_run", ROOT / "topics" / "agent-team" / "run.py")
    tasks = mod.load_tasks()
    plan = mod.assign(tasks)
    steps = ROOT / "topics" / "agent-team" / "sample" / "steps"

    # 1. Human tasks
    trows = "".join(
        "<tr><td class='mono'>%s</td><td>%s</td><td>%s</td><td>%d</td></tr>"
        % (esc(t["id"]), esc(t["title"][:11] + "…"), esc(t["risk"]), t["cost"])
        for t in tasks[:4]
    )
    render_html_to_png(card_doc(
        '<table><tr><th>ID</th><th>작업 (5건 중 4건)</th><th>위험</th><th>비용</th></tr>%s</table>' % trows
    ), steps / "01-tasks.png")

    # 2-3. Manager + Model quota allocation
    prows = "".join(
        "<tr><td class='mono'>%s</td><td class='acc'>%s</td><td>%s</td></tr>"
        % (esc(r["task"]["id"]), esc(r["worker"]), esc(r["quota_after"]))
        for r in plan[:4]
    )
    render_html_to_png(card_doc(
        '<table><tr><th>작업</th><th>담당 워커</th><th>남은 할당량</th></tr>%s</table>'
        '<div class="sub">위험도 높은 일부터 잔여 한도 큰 워커에 배정 (총 5건)</div>' % prows
    ), steps / "02-assign.png")

    with tempfile.TemporaryDirectory() as td:
        mod.WORKERS_DIR = Path(td) / "workers"
        log = mod.run_plan(plan)
        # 4. Isolated worker folders
        render_html_to_png(card_doc(
            '<div class="box mono" style="line-height:1.45">'
            '# t03 예약 폼 입력 검증 코드<br>'
            '- 담당: worker-a (2차 시도)<br>'
            '- 실행 증거: unittest => <span class="ok">exit 0</span></div>'
            '<div class="box-a">경로: <span class="mono">out/workers/t03/result.md</span></div>'
        ), steps / "03-workers.png")

        # 5. Evidence gate + rejection loop
        render_html_to_png(card_doc(
            '<div class="box-w"><span class="warn">t03 1차 반려:</span> 실행 증거 누락 → 재작성 지시</div>'
            '<div class="box-g"><span class="ok">2차 통과:</span> t03 · t02 · t04 · t01 · t05 (5/5)</div>'
            '<div class="sub">실행 명령과 exit 0 출력 없으면 완료 불인정</div>'
        ), steps / "04-gate.png")

    # 6. Human merge review (mock)
    render_html_to_png(card_doc(
        '<div class="box-w"><b>워커 직접 병합 금지:</b> 사람 검토 후 합치기</div>'
        '<div class="box">☑ 5건 증거 확인 · ☑ 비밀파일 접근 없음 · ☑ 병합 승인</div>'
    ), steps / "05-merge.png")


def build_trading_journal():
    mod = load_module("tj_run", ROOT / "topics" / "trading-journal" / "run.py")
    fills = mod.load_fills()
    trades = mod.build_trades(fills)
    warn_list = mod.flags(fills, trades)
    steps = ROOT / "topics" / "trading-journal" / "sample" / "steps"

    # 1-2. Read-only market + human order boundary (mock)
    render_html_to_png(card_doc(
        '<div class="box-a"><b>공개 시세(읽기 전용):</b> 평균가·한계선 표시만</div>'
        '<div class="box-w"><b>사람 주문 승인:</b> 수량·종목은 사람이 직접 실행</div>'
        '<div class="sub">Gate.io USDT 무기한 선물 (가상 교육용)</div>'
    ), steps / "01-market-human.png")

    # 3. Exchange fills CSV
    frows = "".join(
        "<tr><td class='mono'>%s</td><td class='mono'>%s</td><td>%s</td><td>%s</td></tr>"
        % (f["dt"].strftime("%m-%d %H:%M"), esc(f["symbol"]), esc(f["side"]), f["price"])
        for f in fills[:4]
    )
    render_html_to_png(card_doc(
        '<table><tr><th>시각</th><th>종목</th><th>구분</th><th>가격</th></tr>%s</table>'
        '<div class="sub">총 10건 가상 체결 (data/fills.csv)</div>' % frows
    ), steps / "02-fills.png")

    # 4. Cumulative journal
    jrows = "".join(
        "<tr><td>%s</td><td class='mono'>%s→%s</td><td>%.1fh</td><td class='%s'>%.2f</td></tr>"
        % (esc(t["symbol"]), t["entry_at"].strftime("%H:%M"), t["exit_at"].strftime("%H:%M"),
           t["hours"], "ok" if t["pnl"] > 0 else "bad", t["pnl"])
        for t in trades[-3:]
    )
    render_html_to_png(card_doc(
        '<table><tr><th>종목</th><th>보유 구간</th><th>시간</th><th>손익</th></tr>%s</table>'
        '<div class="sub">총 7건 완결 매매 누적 (out/journal.csv)</div>' % jrows
    ), steps / "03-journal.png")

    # 5. Risk flags
    render_html_to_png(card_doc(
        '<div class="box-w" style="line-height:1.45">'
        '• 분할 진입 <b>5회</b> — SOXL<br>'
        '• 손실 장기 보유 — SOXL 5건, BTC 1건<br>'
        '• 하루 손실 한도 초과 — <span class="bad">-279.42</span> (한도 -20)</div>'
        '<div class="sub">flags(): 총 %d건 위험 신호 (읽기 전용)</div>' % len(warn_list)
    ), steps / "04-flags.png")


def build_paper_trading_bot():
    mod = load_module("pt_run", ROOT / "topics" / "paper-trading-bot" / "run.py")
    prices = mod.load_prices()
    orders, final_equity = mod.simulate(prices)
    steps = ROOT / "topics" / "paper-trading-bot" / "sample" / "steps"
    W, H = 540, 205

    # 1. Price CSV SVG chart
    closes = [p["close"] for p in prices]
    lo, hi = min(closes), max(closes)
    pts = []
    for idx, c in enumerate(closes):
        x = 18 + idx / max(1, len(closes) - 1) * 484
        y = 122 - (c - lo) / max(1e-9, hi - lo) * 86
        pts.append("%.1f,%.1f" % (x, y))
    svg = (
        '<svg viewBox="0 0 520 150" style="width:100%%;height:150px;background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px">'
        '<polyline fill="none" stroke="#1d4ed8" stroke-width="2.5" points="%s"/>'
        '<text x="18" y="22" font-size="13.5" fill="#334155">가상 종가 62거래일 (%s ~ %s)</text>'
        '<text x="18" y="141" font-size="13" fill="#475569">최저 %.1f · 최고 %.1f (실제 시장과 무관)</text>'
        '</svg>' % (" ".join(pts), prices[0]["date"], prices[-1]["date"], lo, hi)
    )
    render_html_to_png(card_doc(
        svg + '<div class="sub">시작 현금 1,000,000원 · 주문당 수수료 0.1%</div>', width=W, height=H
    ), steps / "01-prices.png", width=W, height=H)

    # 2. Rule decision
    drows = []
    for idx in (0, 2, 3, 4):
        ma = mod.moving_average(prices, idx)
        act = mod.decide(prices, idx)
        drows.append("<tr><td class='mono'>%s</td><td>%.1f</td><td>%s</td><td class='%s'>%s</td></tr>" % (
            prices[idx]["date"], prices[idx]["close"],
            "-" if ma is None else ("%.1f" % ma),
            "acc" if act == "buy" else ("warn" if act == "sell" else "sub"), act))
    render_html_to_png(card_doc(
        '<table><tr><th>날짜</th><th>종가</th><th>3일 평균</th><th>신호</th></tr>%s</table>'
        '<div class="box">종가 &gt; 3일 평균 → buy · 이하 → sell · 3일 미만 → hold</div>' % "".join(drows),
        width=W, height=H
    ), steps / "02-decide.png", width=W, height=H)

    # 3. Order simulation
    orows = "".join(
        "<tr><td class='mono'>%s</td><td class='%s'>%s</td><td>%.1f</td><td>%.2f</td><td class='mono'>%s</td></tr>"
        % (o["date"], "acc" if o["action"] == "buy" else "warn", o["action"], o["price"], o["units"],
           "{:,}".format(o["cash_after"]))
        for o in orders[:4]
    )
    render_html_to_png(card_doc(
        '<table><tr><th>날짜</th><th>행동</th><th>가격</th><th>수량</th><th>현금</th></tr>%s</table>'
        '<div class="box-w">총 22건 모의 주문 (실전 연결 시 사람 승인 필수)</div>' % orows,
        width=W, height=H
    ), steps / "03-order.png", width=W, height=H)

    # 4. Orders + Report
    ret_pct = (final_equity / mod.START_CASH - 1) * 100
    render_html_to_png(card_doc(
        '<div class="box-w"><b>최종 자산:</b> {:,}원 (시작 {:,}원, <span class="bad">{:.2f}%</span>)<br>'
        '오르내림이 잦은 가격에서 단순 규칙이 수수료(0.1%)에 밀린 결과</div>'
        '<div class="box">산출물: <span class="mono">sample/orders.csv</span> (22건) · <span class="mono">sample/report.md</span><br>'
        '<span class="sub">가상 데이터 연습 결과이며 투자 조언이 아닙니다.</span></div>'.format(
            round(final_equity), mod.START_CASH, ret_pct),
        width=W, height=H
    ), steps / "04-report.png", width=W, height=H)


def build_craft_stall_queue():
    mod = load_module("csq_run", ROOT / "topics" / "craft-stall-queue" / "run.py")
    visitors = mod.load_visitors()
    timeline, seated, summary = mod.simulate(visitors)
    steps = ROOT / "topics" / "craft-stall-queue" / "sample" / "steps"

    # 1. Visitors mobile web
    vrows = "".join(
        "<tr><td>%s</td><td>%d분</td><td>%d분</td></tr>" % (esc(v["name"]), v["arrive"], v["stay"])
        for v in visitors[:4]
    )
    render_html_to_png(card_doc(
        '<table><tr><th>손님 (총 9명)</th><th>도착</th><th>체류</th></tr>%s</table>'
        '<div class="box-a">최대 동시 입장 CAPACITY = 5석</div>' % vrows
    ), steps / "01-visitors.png")

    # 2-3. 5 seats + FIFO queue
    tlines = "<br>".join(esc(ln.strip()) for ln in timeline[5:9])
    render_html_to_png(card_doc(
        '<div class="box mono" style="line-height:1.45">%s</div>'
        '<div class="box-g">승급 %d회 · 최장 대기 %d분 (5석 유지)</div>'
        % (tlines, summary["promoted"], summary["longest_wait"])
    ), steps / "02-seats-queue.png")

    # 4. Pick & Hold (mock)
    render_html_to_png(card_doc(
        '<div class="box-a"><b>손님-6 화면:</b> 입장 후 그릇 홀드 (예시 화면)</div>'
        '<div class="row">'
        '<div class="box col"><b>청자 찻잔 #12</b><br><span class="ok">홀드 09:42</span></div>'
        '<div class="box col"><b>백자 접시 #04</b><br><span class="sub">타인 홀드 중</span></div></div>'
    ), steps / "03-pick-hold.png")

    # 5. Order & Pay (mock)
    render_html_to_png(card_doc(
        '<div class="box-g"><b>주문 #A-104 결제 완료</b> (예시 화면)</div>'
        '<table><tr><th>항목</th><th>상태</th></tr>'
        '<tr><td>결제 확인</td><td class="ok">완료 · 재고 차감</td></tr>'
        '<tr><td>퇴장 처리</td><td class="acc">좌석 반납 → 1번 승급</td></tr></table>'
    ), steps / "04-order-pay.png")

    # 6-7. Photo pipeline + Alert (mock)
    render_html_to_png(card_doc(
        '<div class="box"><b>사진 정리:</b> 분류·업로드 (저작권 사람 확인)</div>'
        '<div class="box-w"><b>사업자 알림 (예시):</b><br>'
        '· [입장] 손님-6 대기 9분 후 입장 (5/5)<br>'
        '· [결제] 주문 #A-104 완료</div>'
    ), steps / "05-photo-alert.png")


def build_receipt_review():
    mod = load_module("rr_run", ROOT / "topics" / "receipt-review" / "run.py")
    receipt = mod.load_receipt()
    photos = mod.load_photos()
    matches, unused = mod.match_menus(receipt["menus"], photos)
    draft = mod.render_draft(receipt["store"], matches, receipt["total"], photos)
    results, passed = mod.check(receipt["store"], matches, unused, receipt["total"], photos, draft)
    steps = ROOT / "topics" / "receipt-review" / "sample" / "steps"

    # 1. Input receipt + photos
    render_html_to_png(card_doc(
        '<div class="box"><b>가상 영수증:</b> 메뉴 4건 · 합계 52,000원</div>'
        '<table><tr><th>사진</th><th>역할</th><th>메모</th></tr>'
        '<tr><td>1번</td><td class="mono">cover</td><td>매장 외관</td></tr>'
        '<tr><td>2~5번</td><td class="mono">menu</td><td>트러플 파스타 외 3</td></tr>'
        '<tr><td>6번</td><td class="mono">receipt</td><td>영수증</td></tr></table>'
    ), steps / "01-input.png")

    # 2. Extract menu lines
    mrows = "".join(
        "<tr><td>%s</td><td class='mono'>{:,}원</td></tr>".format(m["price"]) % esc(m["name"])
        for m in receipt["menus"][:3]
    )
    render_html_to_png(card_doc(
        '<table><tr><th>추출 메뉴 (4건 중 3건)</th><th>가격</th></tr>%s'
        '<tr><th>영수증 합계 (날짜·테이블 제외)</th><th class="acc">{:,}원</th></tr></table>'.format(receipt["total"]) % mrows
    ), steps / "02-extract.png")

    # 3. 1:1 photo match
    mtrows = "".join(
        "<tr><td>%s</td><td class='ok'>사진 %d번</td></tr>"
        % (esc(m["menu"]["name"][:11]), m["photo"]["no"])
        for m in matches
    )
    render_html_to_png(card_doc(
        '<table><tr><th>메뉴</th><th>1:1 연결 사진</th></tr>%s</table>' % mtrows
    ), steps / "03-match.png")

    # 4. Pre-save fail-closed check
    crows = "".join(
        "<li><span class='ok'>[x]</span> %s</li>" % esc(n)
        for n, ok, d in results
    )
    render_html_to_png(card_doc(
        '<div class="box-g"><ul style="list-style:none;font-size:13px;line-height:1.6">%s</ul></div>'
        '<div class="box-w">하나라도 실패 시 저장 중단 (exit 1)</div>' % crows
    ), steps / "04-check.png")

    # 5-6. Draft saved + human publish (mock)
    render_html_to_png(card_doc(
        '<div class="box"><b>초안 저장:</b> <span class="mono">review_draft.md</span> (1:1 표 생성)</div>'
        '<div class="box-w"><b>사람 검수·발행 (예시):</b> 개인정보 지우고 문장 다듬기</div>'
    ), steps / "05-draft-pub.png")


def build_my_ai_workboard():
    mod = load_module("maw_run", ROOT / "topics" / "my-ai-workboard" / "run.py")
    assets = mod.load_json(mod.BASE / "data" / "assets.json")
    models = mod.load_json(mod.BASE / "data" / "models.json")
    raw_tasks = mod.load_json(mod.BASE / "data" / "tasks.json")
    tasks = [{"id": t["id"], "title": t["title"], "cost": t["cost"], "risk": t["risk"],
              "first_run_ok": t["first_run_ok"] == "yes"} for t in raw_tasks]
    cards = mod.build_board(assets, models, tasks)
    steps = ROOT / "topics" / "my-ai-workboard" / "sample" / "steps"

    # 1. Assets
    arows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        esc(a["name"]), esc(a["role"]), "있음" if a.get("gpu") else "없음") for a in assets["machines"])
    render_html_to_png(card_doc(
        '<table><tr><th>장비</th><th>역할</th><th>GPU</th></tr>%s</table>'
        '<div class="box">구독 2종 포함 · 비밀값(키·비밀번호) 미포함</div>' % arows
    ), steps / "01-assets.png")

    # 2. Models & quotas
    mrows = "".join("<tr><td class='acc'>%s</td><td>%s</td><td><b>%d</b></td></tr>" % (
        esc(m["name"]), esc(m["plan"]), m["quota_left"]) for m in models)
    render_html_to_png(card_doc(
        '<table><tr><th>워커</th><th>플랜</th><th>남은 할당량</th></tr>%s</table>'
        '<div class="sub">agent-team의 assign() 재사용</div>' % mrows
    ), steps / "02-models.png")

    # 3. Task cards
    trows = "".join("<tr><td class='mono'>%s</td><td>%s</td><td>%d</td><td>%s</td></tr>" % (
        esc(t["id"]), esc(t["title"][:12] + "…"), t["cost"], esc(t["risk"])) for t in tasks[:4])
    render_html_to_png(card_doc(
        '<table><tr><th>ID</th><th>업무 (5건 중 4건)</th><th>비용</th><th>위험</th></tr>%s</table>' % trows
    ), steps / "03-tasks.png")

    # 4-5. Worker assign + Review gate
    st_rows = []
    for col in mod.COLUMNS:
        for item in cards[col]:
            st_rows.append("<tr><td class='mono'>%s</td><td>%s</td><td>%s</td></tr>" % (
                esc(item["task"]["id"]), esc(col), esc(item["worker"] or "미정")))
    render_html_to_png(card_doc(
        '<table><tr><th>카드</th><th>상태</th><th>배정 워커</th></tr>%s</table>' % "".join(st_rows[:4])
    ), steps / "04-assign-review.png")


def build_my_toolbox():
    """Render sample/card.md, sample/git-log.txt, sample/board.html, sample/board.png and step PNGs."""
    mod = load_module("mt_run", ROOT / "topics" / "my-toolbox" / "run.py")
    sample_dir = ROOT / "topics" / "my-toolbox" / "sample"
    res = mod.run_demo(out_dir=sample_dir)
    steps = sample_dir / "steps"

    # Full board.png (rendered from sample/board.html)
    board_html = (sample_dir / "board.html").read_text(encoding="utf-8")
    render_html_to_png(board_html, sample_dir / "board.png", width=980, height=580, scale=2)

    # 1-2. Request -> Work card (card.md)
    card_lines = [esc(ln) for ln in res["git_summary"]["card_md"].splitlines() if ln.strip()][:7]
    render_html_to_png(card_doc(
        '<div class="box-a"><b>운영자 요청</b> → 마크다운 업무 카드 <span class="mono">card.md</span></div>'
        '<div class="box mono" style="font-size:12px;line-height:1.42">%s</div>'
        % "<br>".join(card_lines)
    ), steps / "01-card.png")

    # 3-4. Isolated worktrees + evidence report (mock)
    render_html_to_png(card_doc(
        '<div class="box"><b>격리 폴더 · 브랜치 (git worktree)</b></div>'
        '<table><tr><th>워커</th><th>폴더 / 브랜치</th><th>보고 증거</th></tr>'
        '<tr><td>워커 A</td><td class="mono">wt-c01 · feat/c01</td><td class="ok">unittest exit 0</td></tr>'
        '<tr><td>워커 B</td><td class="mono">wt-c03 · feat/c03</td><td class="acc">작성 중 (main 안전)</td></tr></table>'
        '<div class="sub">메인은 건드리지 않고 각자 폴더에서만 수정</div>'
    ), steps / "02-worktree.png")

    # 5. Manager review + test + merge (git-log.txt)
    log_lines = [esc(ln) for ln in res["git_summary"]["git_log"].strip().splitlines()]
    render_html_to_png(card_doc(
        '<div class="box-g"><b>매니저 AI:</b> 코드 리뷰 · 테스트 통과 · <span class="mono">main</span> 병합</div>'
        '<div class="box mono" style="font-size:12px;line-height:1.45">%s</div>'
        % "<br>".join(log_lines)
    ), steps / "03-merge-log.png")

    # 6. Secret scan (gitleaks / FAKE-KEY blocked) -> push
    blocked_key = res["git_summary"]["blocked_findings"][0][1]
    render_html_to_png(card_doc(
        '<div class="box-r"><b>차단됨:</b> <span class="mono">%s</span> 검출 — 커밋/푸시 중지</div>'
        '<div class="box-g"><b>재검사 통과:</b> 키 제거 후 <span class="mono">gitleaks exit 0</span> → 푸시 허용</div>'
        % esc(blocked_key)
    ), steps / "04-secret-scan.png")

    # 9. Scheduled wake-up checking waiting cards (mock)
    render_html_to_png(card_doc(
        '<div class="box-w"><b>예약 깨우기 (주기 점검):</b> 대기 칸 <span class="acc">1건</span> 발견</div>'
        '<div class="box"><b>c04</b> 예약 깨우기 주기 점검<br>'
        '<span class="sub">상태 확인 → 다음 워커에게 바로 이어 주기</span></div>'
    ), steps / "06-wakeup.png")


def build_naver_blog_automation():
    """Render topics/naver-blog-automation sample outputs and 5 step images from the real run."""
    mod = load_module("nba_run", ROOT / "topics" / "naver-blog-automation" / "run.py")
    sample_dir = ROOT / "topics" / "naver-blog-automation" / "sample"
    steps = sample_dir / "steps"
    steps.mkdir(parents=True, exist_ok=True)
    res = mod.run_demo(out_dir=sample_dir)
    persona, gate = res["persona"], res["gate"]
    exposure, growth = res["exposure"], res["growth"]
    endings = persona["endings"]

    # 1. Persona stats from 2 demo samples
    render_html_to_png(card_doc(
        '<div class="box-a"><b>① 페르소나 추출</b> — 샘플 %d편 → <span class="mono">persona.json</span></div>'
        '<table><tr><th>항목</th><th>값</th></tr>'
        '<tr><td>문장 수</td><td><b>%d</b>개</td></tr>'
        '<tr><td>평균 문장 길이</td><td>%.1f자</td></tr>'
        '<tr><td>어투 비율</td><td><span class="ok">해요체 %d</span> · 합니다체 %d · 기타 %d</td></tr>'
        '<tr><td>이모지</td><td>%d개 (문장당 %.2f)</td></tr></table>'
        % (persona["documents"], persona["sentences"], persona["avg_sentence_length"],
           endings["해요체"], endings["합니다체"], endings["기타"],
           persona["emoji_count"], persona["emoji_per_sentence"])
    ), steps / "01-persona.png")

    # 2. Comment gate: triage, spam skip, polite guard, digest, caps
    rows = []
    for entry in gate["results"]:
        label = {"question": "질문", "praise": "칭찬", "spam": "스팸"}.get(entry["classification"], entry["classification"])
        if entry["status"] == "posted":
            state = "<span class='ok'>게시</span>"
        elif entry["status"] == "skipped":
            state = "<span class='bad'>건너뜀</span>"
        else:
            state = "<span class='warn'>차단</span>"
        rows.append("<tr><td class='mono'>%s</td><td>%s</td><td>%s · %s</td></tr>" % (
            esc(entry["comment_id"]), esc(label), state, esc(entry.get("reason") or "승인·상한 통과")))
    question = next(r for r in gate["results"] if r["classification"] == "question")
    rejected = question["candidates_rejected"][0]["reason"] if question["candidates_rejected"] else "-"
    render_html_to_png(card_doc(
        '<div class="box-a"><b>② 댓글 게이트</b> — 스팸 건너뜀 · 승인 답글만 1회 게시</div>'
        '<table><tr><th>댓글</th><th>분류</th><th>결과</th></tr>%s</table>'
        '<div class="sub">잘못된 digest → <b>digest_mismatch</b> · 반말 후보 → %s · 상한 %d/일(unknown 포함)</div>'
        % ("".join(rows), esc(rejected), gate["settings"]["max_per_day"])
    ), steps / "02-comment-gate.png")

    # 3. Exposure rank from the search fixture
    erows = "".join(
        "<tr><td>%d</td><td class='mono%s'>%s</td></tr>" % (
            item["rank"],
            " ok" if item["url"] == exposure["target_url"] else "",
            esc(item["url"]))
        for item in exposure["results"]
    )
    render_html_to_png(card_doc(
        '<div class="box-a"><b>③ 검색 노출 점검</b> — 검색어 「%s」</div>'
        '<table><tr><th>순위</th><th>정규화 URL</th></tr>%s</table>'
        '<div class="box-w">대상 글: <b>%s위</b> · 누락 데모 경고: <span class="mono">%s</span></div>'
        % (esc(exposure["query"]), erows, exposure["rank"],
           esc(exposure["missing_demo"]["warning"] or "없음"))
    ), steps / "03-exposure.png")

    # 4. Growth snapshot/report
    total_rows = "".join(
        "<tr><td>%s</td><td class='acc'>%d</td></tr>" % (label, growth["totals"][key])
        for key, label in (("views", "조회"), ("likes", "공감"), ("comments", "댓글")))
    top = growth["top_posts"][0]
    render_html_to_png(card_doc(
        '<div class="box-a"><b>④ 성장 리포트</b> — %s ~ %s</div>'
        '<table><tr><th>지표</th><th>합계</th></tr>%s</table>'
        '<div class="box-g">조회 1위: <span class="mono">%s</span> (%d회)</div>'
        % (growth["period"]["from"], growth["period"]["to"], total_rows,
           esc(top["url"]), top["views"])
    ), steps / "04-growth.png")

    # 5. Approval / publish boundary (mock)
    digest_short = question["approval"]["digest"][:12]
    render_html_to_png(card_doc(
        '<div class="box-w"><b>⑤ 승인 경계:</b> digest = sha256(comment_id, post_url, text)</div>'
        '<div class="box mono" style="font-size:12px">digest: %s…<br>오늘 계산 %d/%d (posted+unknown)</div>'
        '<div class="box-g"><b>공개 키트:</b> 발행 기본 비공개 · 글당 1회 · 자동 재시도 없음</div>'
        '<div class="sub">실제 네이버 화면은 미검증(모의 fixture 검증) — 예시 화면</div>'
        % (esc(digest_short), gate["summary"]["counted_today_final"],
           gate["settings"]["max_per_day"])
    ), steps / "05-boundary.png")


def build_job_hunt():
    """Render topics/job-hunt sample outputs and 6 step images from the real run."""
    mod = load_module("jh_run", ROOT / "topics" / "job-hunt" / "run.py")
    sample_dir = ROOT / "topics" / "job-hunt" / "sample"
    steps = sample_dir / "steps"
    steps.mkdir(parents=True, exist_ok=True)
    res = mod.run_pipeline(out_dir=sample_dir)
    parsed = res["parsed"]
    matches = res["matches"]
    offers = res["offers"]
    answers = res["answers"]
    schedule = mod.load_inputs()[3]

    def cut(text, limit):
        return text if len(text) <= limit else text[:limit - 1] + "…"

    # 1. Collect: posting -> must/preferred requirement table
    rows = []
    picks = [("필수", parsed["must"][0]), ("필수", parsed["must"][1]),
             ("우대", parsed["preferred"][0]), ("우대", parsed["preferred"][-1])]
    for kind, req in picks:
        rows.append("<tr><td class='%s'>%s</td><td>%s</td></tr>" % (
            "acc" if kind == "필수" else "sub", esc(kind), esc(cut(req, 25))))
    render_html_to_png(card_doc(
        '<div class="box-a"><b>① 수집:</b> 공고 1건 → 필수 <b>%d</b> · 우대 <b>%d</b> 요건</div>'
        '<table><tr><th>구분</th><th>요건 (일부)</th></tr>%s</table>'
        % (len(parsed["must"]), len(parsed["preferred"]), "".join(rows))
    ), steps / "01-collect.png")

    # 2. Organize: facts matched to requirements + exact-length Korean essay
    counted = {key: sum(1 for row in matches if row["status"] == key) for key in ("충족", "부분", "공백")}
    essay = (sample_dir / "jasoseol_ko.md").read_text(encoding="utf-8").split("---", 1)[-1].strip()
    render_html_to_png(card_doc(
        '<div class="box-g"><b>② 정리:</b> 자소서 <b>%d자</b> (450~500 범위 통과)</div>'
        '<div class="box-a">요건 매칭 %d개 — 충족 %d · 부분 %d · 공백 %d</div>'
        '<div class="box" style="line-height:1.4">%s…</div>'
        % (res["jasoseol_len"], len(matches), counted["충족"], counted["부분"], counted["공백"],
           esc(cut(essay, 72)))
    ), steps / "02-write.png")

    # 3. Apply: 3 short answers with ranges + 5-item checklist
    arows = "".join(
        "<tr><td class='mono'>%s</td><td>%s</td><td class='ok'>%d자</td><td class='sub'>%d~%d</td></tr>"
        % (esc(item["key"]), esc(cut(item["question"], 12)), item["length"],
           item["range"][0], item["range"][1])
        for item in answers
    )
    render_html_to_png(card_doc(
        '<table><tr><th>문항</th><th>질문</th><th>글자 수</th><th>기준</th></tr>%s</table>' % arows
        + '<div class="box-w"><b>③ 제출 검수 체크리스트 5항목:</b> 첨부 형식 · 파일명 · 수치 일치 · 공백 정직성 · 연락처·동의</div>'
    ), steps / "03-apply.png")

    # 4. Interview: 5 predicted questions with fact links + gap warning
    short_titles = ["플랫폼화 설계", "Bus-off·OTA", "입고검사 플랫폼", "협업·리팩토링", "공백·3개월 적응"]
    qlines = "<br>".join(
        "%s <b>%s</b> — <span class='acc'>%s</span>"
        % (
            "<span class='acc'>Q%d</span>" % idx,
            esc(short_titles[idx - 1] if idx <= len(short_titles) else cut(item["title"], 10)),
            esc(", ".join(item["facts"])),
        )
        for idx, item in enumerate(mod.INTERVIEW_QUESTIONS, 1)
    )
    render_html_to_png(card_doc(
        '<div class="box-a"><b>④ 면접:</b> 예상 질문 5개 + 사실 연결</div>'
        '<div class="box" style="line-height:1.42;font-size:13px">%s</div>'
        '<div class="box-w"><b>공백 경고:</b> ISO 13849 기능안전 · 엘리베이터·PIO 경험 없음</div>'
        % qlines
    ), steps / "04-interview.png")

    # 5. Offer: 2 offers comparison
    a, b = offers["A"], offers["B"]
    render_html_to_png(card_doc(
        '<table><tr><th>비교 항목</th><th>오퍼 A</th><th>오퍼 B</th></tr>'
        "<tr><td>2년 누적 기대 보상</td><td class='acc'>%s만</td><td>%s만</td></tr>"
        "<tr><td>주간 통근 시간</td><td>%.1f시간</td><td class='ok'>%.1f시간</td></tr>"
        "<tr><td>가중 점수 (5점)</td><td class='acc'>%.2f</td><td>%.2f</td></tr></table>"
        '<div class="box-g"><b>⑤ 합격 추천:</b> %s — 가중 점수 %.2f vs %.2f</div>'
        % (mod._fmt_int(a["two_year_total"]), mod._fmt_int(b["two_year_total"]),
           a["commute_weekly_hours"], b["commute_weekly_hours"],
           a["weighted"], b["weighted"], esc(a["label"]), a["weighted"], b["weighted"])
    ), steps / "05-offer.png")

    # 6. Calendar: RFC 5545 checks and 3 events
    labels = {"doc-deadline": "서류 마감", "tech-interview-1": "1차 면접", "final-result": "결과 발표"}
    crows = "".join(
        "<tr><td>%s</td><td class='mono' style='white-space:nowrap'>%s</td><td>%d</td></tr>"
        % (esc(labels.get(event["key"], cut(event["summary"], 10))),
           event["start"][5:16].replace("T", " "), len(event["alarms"]))
        for event in schedule["events"]
    )
    info = res["ics"]
    render_html_to_png(card_doc(
        '<div class="box-g"><b>⑥ 달력:</b> RFC 5545 검증 통과 (오류 0건)</div>'
        '<table><tr><th>일정</th><th>시작 (KST)</th><th>알림</th></tr>%s</table>' % crows
        + '<div class="box" style="line-height:1.4">VTIMEZONE Asia/Seoul · VEVENT %d · VALARM %d<br>줄 ≤ 75바이트(최대 %d) · CRLF</div>'
        % (info["events"], info["alarms"], info["max_line_bytes"])
    ), steps / "06-calendar.png")


def main():
    builders = [
        ("slide3:web-service", render_slide3_web_service),
        ("job-hunt", build_job_hunt),
        ("news-shorts", build_news_shorts),
        ("multi-image-judge", build_multi_image_judge),
        ("blog-draft", build_blog_draft),
        ("interview-clip", build_interview_clip),
        ("scheduled-posting", build_scheduled_posting),
        ("agent-team", build_agent_team),
        ("trading-journal", build_trading_journal),
        ("paper-trading-bot", build_paper_trading_bot),
        ("craft-stall-queue", build_craft_stall_queue),
        ("receipt-review", build_receipt_review),
        ("my-ai-workboard", build_my_ai_workboard),
        ("naver-blog-automation", build_naver_blog_automation),
        ("my-toolbox", build_my_toolbox),
    ]
    for label, fn in builders:
        fn()
        print("rendered:", label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
