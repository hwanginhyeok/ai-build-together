"""네이버 블로그 자동화 작은 버전: 페르소나 -> 댓글 게이트 -> 검색 노출 -> 성장 리포트.

공개 키트 naver-blog-automation v0.2의 핵심 게이트를 오프라인·결정론적으로 연습합니다.
표준 라이브러리 + Pillow만 사용하며 네트워크·키·실제 브라우저·실제 네이버 호출이 없습니다.
모든 블로그 아이디·주소·수치는 수업 연습용 가상 값(demo-blog)입니다.

실행 (저장소 맨 위에서): python3 topics/naver-blog-automation/run.py
출력: topics/naver-blog-automation/out/ 안의 persona.json, comment-gate.json,
      exposure.json, growth.md, naver-blog-automation.md, preview.png
"""

import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
OUT_DIR = BASE / "out"

KST = timezone(timedelta(hours=9))
POST_URL = "https://blog.naver.com/demo-blog/101"
TARGET_URL = POST_URL
QUERY = "데모 블로그 자동화"
TOP_N = 3
MAX_PER_DAY = 3
MIN_INTERVAL_SECONDS = 300
MAX_REPLY_LENGTH = 220
POLITE_REQUIRED = True

PERSONA_FILES = [DATA_DIR / "persona-sample-1.md", DATA_DIR / "persona-sample-2.md"]
COMMENTS_FILE = DATA_DIR / "comments.json"
CANDIDATES_FILE = DATA_DIR / "reply-candidates.json"
STATE_FILE = DATA_DIR / "comment-state.json"
SEARCH_FILE = DATA_DIR / "search.html"
METRICS_FILE = DATA_DIR / "metrics.json"

FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # macOS 기본 한글 글꼴
    "C:/Windows/Fonts/malgun.ttf",                 # Windows 맑은 고딕
]

EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50]")
SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")
URL_RE = re.compile(r"(https?://|www\.)\S+", re.I)
SPAM_WORDS = ("무료 체험", "클릭", "지금 확인", "선착순", "당첨")
QUESTION_WORDS = ("어떻게", "무엇", "뭐", "왜", "있나요", "할까요", "인가요")
PRAISE_WORDS = ("감사", "고마", "좋아요", "최고", "정리", "잘 봤")


def find_font():
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# (a) 페르소나: 표본 글에서 어투·문장 길이·이모지 통계를 결정론적으로 뽑는다
# --------------------------------------------------------------------------

def split_sentences(text):
    sentences = []
    for raw in SENTENCE_RE.findall(text):
        sentence = raw.strip()
        if not sentence:
            continue
        if not re.search(r"[가-힣A-Za-z0-9]", sentence):
            continue
        sentences.append(sentence)
    return sentences


def classify_ending(sentence):
    core = sentence.strip().rstrip(".!?…").strip()
    core = EMOJI_RE.sub("", core).strip()
    if core.endswith("니다"):
        return "합니다체"
    if core.endswith(("요", "죠")):
        return "해요체"
    return "기타"


def extract_persona(texts, identity_terms=("demo-blog",)):
    sentences = []
    per_document = []
    emoji_count = 0
    for text in texts:
        pieces = split_sentences(text)
        per_document.append(len(pieces))
        sentences.extend(pieces)
        emoji_count += len(EMOJI_RE.findall(text))
    endings = {"해요체": 0, "합니다체": 0, "기타": 0}
    for sentence in sentences:
        endings[classify_ending(sentence)] += 1
    total_chars = sum(len(sentence) for sentence in sentences)
    count = len(sentences)
    return {
        "documents": len(texts),
        "sentences": count,
        "sentences_per_document": per_document,
        "avg_sentence_length": round(total_chars / count, 1) if count else 0.0,
        "endings": endings,
        "endings_ratio": {key: round(value / count, 3) if count else 0.0
                          for key, value in endings.items()},
        "emoji_count": emoji_count,
        "emoji_per_sentence": round(emoji_count / count, 2) if count else 0.0,
        "identity_terms": list(identity_terms),
    }


def persona_identity_leak(text, persona):
    lowered = text.lower()
    return any(term.lower() in lowered for term in persona.get("identity_terms", []))


# --------------------------------------------------------------------------
# (b) 댓글 게이트: 분류 -> 답글 초안 -> 승인 digest -> 상한 -> 새 댓글 확인
# --------------------------------------------------------------------------

def classify_comment(text):
    if URL_RE.search(text) or any(word in text for word in SPAM_WORDS):
        return "spam"
    if "?" in text or any(word in text for word in QUESTION_WORDS):
        return "question"
    if any(word in text for word in PRAISE_WORDS):
        return "praise"
    return "other"


def strip_markup(text):
    out = text
    out = re.sub(r"<[^>]+>", "", out)
    out = re.sub(r"\[(?:H\d|unknown_\d+)\]", "", out, flags=re.I)
    out = re.sub(r"^\s*\[[ xX]\]\s*", "", out, flags=re.M)
    out = re.sub(r"^\s*[-*+]\s+", "", out, flags=re.M)
    out = re.sub(r"^\s*#{1,6}\s*", "", out, flags=re.M)
    out = out.replace("`", "")
    out = re.sub(r"\*\*|__", "", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def is_polite(text):
    core = text.strip().rstrip(".!?~").strip()
    core = EMOJI_RE.sub("", core).strip()
    core = core.rstrip(".!?~").strip()
    return core.endswith(("요", "죠", "니다"))


def prepare_reply(comment_class, persona, candidates):
    accepted = None
    rejected = []
    for raw in candidates.get(comment_class, []):
        text = strip_markup(raw)
        if not text:
            rejected.append({"candidate": raw, "reason": "comment_empty"})
            continue
        if URL_RE.search(text):
            rejected.append({"candidate": raw, "reason": "comment_link_forbidden"})
            continue
        if POLITE_REQUIRED and not is_polite(text):
            rejected.append({"candidate": raw, "reason": "comment_polite_guard"})
            continue
        if persona_identity_leak(text, persona):
            rejected.append({"candidate": raw, "reason": "persona_identity_leak"})
            continue
        if len(text) > MAX_REPLY_LENGTH:
            text = text[:MAX_REPLY_LENGTH]
        accepted = {"candidate": raw, "text": text, "markup_stripped": text != raw}
        break
    return accepted, rejected


def reply_digest(comment_id, post_url, text):
    payload = json.dumps(
        {"comment_id": comment_id, "post_url": post_url, "text": text},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def check_approval(comment, text, approval):
    if not approval:
        return "not_approved"
    if (approval.get("comment_id") != comment["comment_id"]
            or approval.get("post_url") != comment["post_url"]):
        return "digest_mismatch"
    expected = reply_digest(comment["comment_id"], comment["post_url"], text)
    if approval.get("digest") != expected:
        return "digest_mismatch"
    return None


def parse_kst(timestamp):
    return datetime.fromisoformat(timestamp).astimezone(KST)


def attempt_time(attempt):
    stamp = attempt.get("finished_at") or attempt.get("started_at")
    return parse_kst(stamp)


def check_limits(attempts, now_iso, max_per_day=MAX_PER_DAY,
                 min_interval_seconds=MIN_INTERVAL_SECONDS):
    """일일 상한(게시+미확인 시도 모두 계산)과 최소 간격을 검사한다."""
    now = parse_kst(now_iso)
    counted = [a for a in attempts
               if a.get("status") in ("posted", "unknown") and attempt_time(a) <= now]
    today = [a for a in counted
             if attempt_time(a).astimezone(KST).date() == now.astimezone(KST).date()]
    if len(today) >= max_per_day:
        return "comment_daily_cap_reached", len(today)
    if counted:
        last = max(attempt_time(a) for a in counted)
        if (now - last).total_seconds() < min_interval_seconds:
            return "comment_interval_not_elapsed", len(today)
    return None, len(today)


def check_once_only(attempts, post_url, comment_id):
    """대상 댓글(post_url, comment_id) 단위 once-only: 시작·미확인·게시 시도가 있으면 막는다."""
    reasons = {"started": "comment_in_progress",
               "unknown": "comment_outcome_unknown",
               "posted": "comment_already_posted"}
    for attempt in attempts:
        if (attempt.get("post_url") == post_url
                and attempt.get("comment_id") == comment_id
                and attempt.get("status") in reasons):
            return reasons[attempt["status"]]
    return None


def check_new_comment(before_ids, after_comments, expected_text):
    """등록 뒤 기존에 없던 새 댓글 항목이 정규화 본문과 정확히 같을 때만 성공으로 본다."""
    before = set(before_ids)
    expected = strip_markup(expected_text)
    for comment in after_comments:
        if comment.get("comment_id") in before:
            continue
        if strip_markup(comment.get("text", "")) == expected:
            return {"status": "posted", "posted_comment_id": comment["comment_id"],
                    "matched_new_entry": True}
    return {"status": "unknown", "posted_comment_id": None, "matched_new_entry": False}


# --------------------------------------------------------------------------
# (c) 검색 노출: 검색 결과 HTML fixture -> 정규화 URL 순위
# --------------------------------------------------------------------------

class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def canonical_blog_url(url):
    parsed = urlparse(url.strip())
    host = (parsed.netloc or "").lower().split(":")[0]
    if host not in ("blog.naver.com", "m.blog.naver.com"):
        return None
    path = parsed.path or ""
    if "postview.naver" in path.lower():
        query = parse_qs(parsed.query)
        blog_id = (query.get("blogId") or [""])[0]
        log_no = (query.get("logNo") or [""])[0]
        if blog_id and log_no:
            return "https://blog.naver.com/%s/%s" % (blog_id, log_no)
        return None
    parts = [part for part in path.split("/") if part]
    if len(parts) >= 2 and re.fullmatch(r"\d+", parts[1]):
        return "https://blog.naver.com/%s/%s" % (parts[0], parts[1])
    return None


def parse_search_results(html_text):
    parser = _LinkParser()
    parser.feed(html_text)
    results = []
    seen = set()
    for href in parser.hrefs:
        canonical = canonical_blog_url(href)
        if canonical and canonical not in seen:
            seen.add(canonical)
            results.append({"rank": len(results) + 1, "url": canonical})
    return results


def exposure_report(html_text, target_url, top_n=TOP_N, query=QUERY):
    results = parse_search_results(html_text)
    target = canonical_blog_url(target_url) or target_url
    rank = next((item["rank"] for item in results if item["url"] == target), None)
    warning = None
    if rank is None or rank > top_n:
        warning = "exposure_missing"
    return {
        "query": query,
        "top_n": top_n,
        "result_count": len(results),
        "results": results,
        "target_url": target,
        "rank": rank,
        "warning": warning,
    }


# --------------------------------------------------------------------------
# (d) 성장 리포트: 로컬 지표 + 게이트 상태 -> 스냅샷 + Markdown 리포트
# --------------------------------------------------------------------------

def build_growth_snapshot(metrics, gate, exposure, persona):
    rows = sorted(metrics, key=lambda row: (row["date"], row["url"]))
    totals = {}
    for key in ("views", "likes", "comments"):
        values = [row.get(key) for row in rows if row.get(key) is not None]
        totals[key] = sum(values)
    top_rows = sorted(rows, key=lambda row: (-(row.get("views") or 0), row["date"], row["url"]))[:3]
    return {
        "period": {"from": rows[0]["date"], "to": rows[-1]["date"]} if rows else {"from": None, "to": None},
        "metric_rows": len(rows),
        "totals": totals,
        "top_posts": [
            {"date": row["date"], "url": row["url"], "views": row.get("views"),
             "likes": row.get("likes"), "comments": row.get("comments")}
            for row in top_rows
        ],
        "comment_gate": {
            "posted": gate["summary"]["posted"],
            "blocked": gate["summary"]["blocked"],
            "skipped_spam": gate["summary"]["skipped_spam"],
        },
        "exposure": {"target_rank": exposure["rank"], "result_count": exposure["result_count"]},
        "persona": {"sentences": persona["sentences"],
                    "avg_sentence_length": persona["avg_sentence_length"]},
    }


def render_growth_markdown(snapshot):
    period = snapshot["period"]
    totals = snapshot["totals"]
    lines = [
        "# 성장 리포트 (데모)",
        "",
        "기간: %s ~ %s · 지표 %d행" % (period["from"], period["to"], snapshot["metric_rows"]),
        "",
        "## 기간 합계",
        "",
        "| 지표 | 합계 |",
        "| --- | --- |",
        "| 조회 | %s |" % totals["views"],
        "| 공감 | %s |" % totals["likes"],
        "| 댓글 | %s |" % totals["comments"],
        "",
        "## 조회수 상위 글",
        "",
        "| 순위 | 날짜 | 글 | 조회 | 공감 | 댓글 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for idx, row in enumerate(snapshot["top_posts"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (
            idx, row["date"], row["url"], row["views"], row["likes"], row["comments"]))
    gate = snapshot["comment_gate"]
    lines.extend([
        "",
        "## 댓글 게이트",
        "",
        "| 게시 | 차단 | 스팸 건너뜀 |",
        "| --- | --- | --- |",
        "| %s | %s | %s |" % (gate["posted"], gate["blocked"], gate["skipped_spam"]),
        "",
        "## 검색 노출",
        "",
        "대상 글 순위: %s위 / 결과 %s건 (상위 %s 기준)" % (
            snapshot["exposure"]["target_rank"], snapshot["exposure"]["result_count"], TOP_N),
        "",
    ])
    return "\n".join(lines)


# --------------------------------------------------------------------------
# (e) 실행 요약 + 미리보기 이미지
# --------------------------------------------------------------------------

def render_preview(out_path, persona, gate, exposure, snapshot, font_path):
    width, height = 1200, 630
    image = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(font_path, 52)
    sub_font = ImageFont.truetype(font_path, 27)
    body_font = ImageFont.truetype(font_path, 25)
    small_font = ImageFont.truetype(font_path, 21)

    draw.rectangle([0, 0, width, 12], fill="#1D4ED8")
    draw.text((64, 62), "네이버 블로그 자동화 — 작은 버전", font=title_font, fill="#1A1F2E")
    draw.text((64, 138), "공개 키트 v0.2의 핵심 게이트를 오프라인으로 연습합니다 (실제 네이버 호출 없음)",
              font=sub_font, fill="#475569")

    endings = persona["endings"]
    rows = [
        ("페르소나", "샘플 %d편 · 문장 %d개 · 평균 %.1f자 · 해요체 %d · 합니다체 %d · 이모지 %d개" % (
            persona["documents"], persona["sentences"], persona["avg_sentence_length"],
            endings["해요체"], endings["합니다체"], persona["emoji_count"])),
        ("댓글 게이트", "댓글 %d건 → 스팸 %d건 건너뜀 · 답글 %d건 게시 · 상한 도달 차단 · unknown도 상한에 계산" % (
            gate["summary"]["total_comments"], gate["summary"]["skipped_spam"],
            gate["summary"]["posted"])),
        ("검색 노출", "결과 %d건 중 대상 %s위 · 누락 시 exposure_missing 경고" % (
            exposure["result_count"],
            str(exposure["rank"]) if exposure["rank"] is not None else "없음")),
        ("성장 리포트", "%s ~ %s · 조회 %d · 공감 %d · 댓글 %d" % (
            snapshot["period"]["from"], snapshot["period"]["to"],
            snapshot["totals"]["views"], snapshot["totals"]["likes"], snapshot["totals"]["comments"])),
    ]
    y = 210
    for label, value in rows:
        draw.rectangle([64, y, width - 64, y + 78], fill="#F8FAFC", outline="#CBD5E1")
        draw.rectangle([64, y, 70, y + 78], fill="#1D4ED8")
        draw.text((90, y + 10), label, font=body_font, fill="#1D4ED8")
        draw.text((90, y + 42), value, font=small_font, fill="#1A1F2E")
        y += 92
    draw.text((64, 588), "topics/naver-blog-automation/run.py · 표준 라이브러리 + Pillow",
              font=small_font, fill="#64748B")
    image.save(out_path)


def render_report(persona, gate, exposure, snapshot):
    endings = persona["endings"]
    lines = [
        "# 네이버 블로그 자동화 — 작은 버전 실행 결과",
        "",
        "공개 키트 naver-blog-automation v0.2의 핵심 게이트를 오프라인으로 연습한 결과입니다.",
        "모든 블로그 아이디·주소·수치는 가상 값(demo-blog)입니다.",
        "",
        "## 1. 페르소나",
        "",
        "- 샘플 %d편 → 문장 %d개, 평균 %.1f자" % (
            persona["documents"], persona["sentences"], persona["avg_sentence_length"]),
        "- 어투: 해요체 %d · 합니다체 %d · 기타 %d" % (
            endings["해요체"], endings["합니다체"], endings["기타"]),
        "- 이모지: %d개 (문장당 %.2f)" % (persona["emoji_count"], persona["emoji_per_sentence"]),
        "- 산출물: `persona.json`",
        "",
        "## 2. 댓글 게이트",
        "",
        "- 댓글 %d건: 질문 %d · 칭찬 %d · 스팸 %d (스팸은 건너뜀)" % (
            gate["summary"]["total_comments"], gate["summary"]["question"],
            gate["summary"]["praise"], gate["summary"]["spam"]),
        "- 답글 초안 %d건 · 게시 %d건 · 차단 %d건 · once-only 차단 %d건" % (
            gate["summary"]["drafts"], gate["summary"]["posted"],
            gate["summary"]["blocked"], gate["summary"]["once_only_blocked"]),
        "- 승인 digest 불일치 → `digest_mismatch` 로 거부, 상한 %d/일(게시+unknown) · 최소 간격 %d초" % (
            MAX_PER_DAY, MIN_INTERVAL_SECONDS),
        "- 산출물: `comment-gate.json`",
        "",
        "## 3. 검색 노출",
        "",
        "- 검색어: %s · 결과 %d건 중 대상 %s위 · 경고: %s" % (
            exposure["query"], exposure["result_count"],
            str(exposure["rank"]) if exposure["rank"] is not None else "없음",
            exposure["warning"] or "없음"),
        "- 누락 데모: %s위 (%s)" % (
            "없음" if exposure["missing_demo"]["rank"] is None else exposure["missing_demo"]["rank"],
            exposure["missing_demo"]["warning"] or "없음"),
        "- 산출물: `exposure.json`",
        "",
        "## 4. 성장 리포트",
        "",
        "- 기간: %s ~ %s · 지표 %d행" % (
            snapshot["period"]["from"], snapshot["period"]["to"], snapshot["metric_rows"]),
        "- 합계: 조회 %d · 공감 %d · 댓글 %d" % (
            snapshot["totals"]["views"], snapshot["totals"]["likes"], snapshot["totals"]["comments"]),
        "- 상위 글 1위: %s (조회 %d)" % (
            snapshot["top_posts"][0]["url"], snapshot["top_posts"][0]["views"]),
        "- 산출물: `growth.md`",
        "",
        "## 미리보기",
        "",
        "![네이버 블로그 자동화 미리보기](preview.png)",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# 데모 실행
# --------------------------------------------------------------------------

def run_demo(out_dir=OUT_DIR):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    texts = [path.read_text(encoding="utf-8") for path in PERSONA_FILES]
    persona = extract_persona(texts)
    write_json(out / "persona.json", persona)

    comments = load_json(COMMENTS_FILE)
    candidates = load_json(CANDIDATES_FILE)
    state = load_json(STATE_FILE)
    max_per_day = int(state.get("max_per_day", MAX_PER_DAY))
    min_interval = int(state.get("min_interval_seconds", MIN_INTERVAL_SECONDS))
    clock = state["clock"]
    attempts = [dict(attempt) for attempt in state["attempts"]]
    page_comments = [dict(item) for item in state["page_comments"]]

    _, initial_counted = check_limits(attempts, clock["question_post"],
                                      max_per_day, min_interval)
    results = []
    for comment in comments:
        comment_class = classify_comment(comment["text"])
        entry = {
            "comment_id": comment["comment_id"],
            "post_url": comment["post_url"],
            "classification": comment_class,
        }
        if comment_class == "spam":
            entry.update({"status": "skipped", "reason": "comment_spam_skipped"})
            results.append(entry)
            continue

        accepted, rejected = prepare_reply(comment_class, persona, candidates)
        entry["candidates_rejected"] = rejected
        if accepted is None:
            entry.update({"status": "blocked", "reason": rejected[-1]["reason"] if rejected else "comment_empty"})
            results.append(entry)
            continue
        draft_text = accepted["text"]
        entry["draft"] = {"text": draft_text, "markup_stripped": accepted["markup_stripped"]}

        wrong_digest = reply_digest(comment["comment_id"], comment["post_url"], draft_text + " (수정)")
        wrong_approval = {"comment_id": comment["comment_id"], "post_url": comment["post_url"],
                          "digest": wrong_digest}
        correct_approval = {"comment_id": comment["comment_id"], "post_url": comment["post_url"],
                            "digest": reply_digest(comment["comment_id"], comment["post_url"], draft_text)}
        entry["approval"] = {
            "wrong_digest": wrong_digest,
            "wrong_digest_check": check_approval(comment, draft_text, wrong_approval),
            "missing_check": check_approval(comment, draft_text, None),
            "digest": correct_approval["digest"],
            "correct_check": check_approval(comment, draft_text, correct_approval),
        }

        gate_checks = []
        approval_error = check_approval(comment, draft_text, correct_approval)
        if approval_error:
            entry.update({"status": "blocked", "reason": approval_error, "gate_checks": gate_checks})
            results.append(entry)
            continue

        if comment_class == "praise":
            for key in ("praise_interval_check", "praise_cap_check"):
                at = clock[key]
                once = check_once_only(attempts, comment["post_url"], comment["comment_id"])
                limit_reason, counted = check_limits(attempts, at, max_per_day, min_interval)
                reason = once or limit_reason
                gate_checks.append({"at": at, "once_only": once, "limit": limit_reason,
                                    "counted_today": counted, "result": reason or "allowed"})
            entry["gate_checks"] = gate_checks
            entry.update({"status": "blocked", "reason": gate_checks[-1]["result"]})
            results.append(entry)
            continue

        # question: 승인 OK -> 상한/간격 OK -> 게시 시뮬레이션 -> 새 댓글 성공 확인
        at = clock["question_post"]
        once = check_once_only(attempts, comment["post_url"], comment["comment_id"])
        limit_reason, counted = check_limits(attempts, at, max_per_day, min_interval)
        reason = once or limit_reason
        gate_checks.append({"at": at, "once_only": once, "limit": limit_reason,
                            "counted_today": counted, "result": reason or "allowed"})
        entry["gate_checks"] = gate_checks
        if reason:
            entry.update({"status": "blocked", "reason": reason})
            results.append(entry)
            continue

        before_ids = [item["comment_id"] for item in page_comments]
        after_comments = page_comments + [{"comment_id": state["new_comment_id"], "text": draft_text}]
        new_check = check_new_comment(before_ids, after_comments, draft_text)
        entry["new_comment_check"] = new_check
        if new_check["status"] == "posted":
            attempts.append({
                "reply_id": "r-1200",
                "post_url": comment["post_url"],
                "comment_id": comment["comment_id"],
                "text": draft_text,
                "status": "posted",
                "finished_at": at,
            })
            entry.update({"status": "posted", "posted_comment_id": new_check["posted_comment_id"]})
        else:
            attempts.append({
                "reply_id": "r-1200",
                "post_url": comment["post_url"],
                "comment_id": comment["comment_id"],
                "text": draft_text,
                "status": "unknown",
                "started_at": at,
            })
            entry.update({"status": "blocked", "reason": "comment_outcome_unknown"})
        results.append(entry)

    once_unknown = check_once_only(
        attempts, POST_URL, "c-0910")
    final_reason, final_counted = check_limits(
        attempts, clock["praise_cap_check"], max_per_day, min_interval)

    counts = {"question": 0, "praise": 0, "spam": 0, "other": 0}
    for entry in results:
        counts[entry["classification"]] += 1
    gate = {
        "settings": {
            "max_per_day": max_per_day,
            "min_interval_seconds": min_interval,
            "polite_required": POLITE_REQUIRED,
            "max_length": MAX_REPLY_LENGTH,
        },
        "initial_attempts": state["attempts"],
        "results": results,
        "once_only_check": {
            "post_url": POST_URL,
            "comment_id": "c-0910",
            "result": once_unknown,
        },
        "summary": {
            "total_comments": len(results),
            "question": counts["question"],
            "praise": counts["praise"],
            "spam": counts["spam"],
            "skipped_spam": sum(1 for r in results if r["status"] == "skipped"),
            "drafts": sum(1 for r in results if "draft" in r),
            "posted": sum(1 for r in results if r["status"] == "posted"),
            "blocked": sum(1 for r in results if r["status"] == "blocked"),
            "once_only_blocked": 1 if once_unknown else 0,
            "counted_today_initial": initial_counted,
            "counted_today_final": final_counted,
            "final_limit_reason": final_reason,
        },
    }
    write_json(out / "comment-gate.json", gate)

    html_text = SEARCH_FILE.read_text(encoding="utf-8")
    exposure = exposure_report(html_text, TARGET_URL)
    exposure["missing_demo"] = exposure_report(
        html_text, "https://blog.naver.com/demo-blog/999")
    exposure["missing_demo"].pop("missing_demo", None)
    write_json(out / "exposure.json", exposure)

    metrics = load_json(METRICS_FILE)
    snapshot = build_growth_snapshot(metrics, gate, exposure, persona)
    growth_md = render_growth_markdown(snapshot)
    (out / "growth.md").write_text(growth_md, encoding="utf-8")

    report_md = render_report(persona, gate, exposure, snapshot)
    (out / "naver-blog-automation.md").write_text(report_md, encoding="utf-8")

    font_path = find_font()
    if font_path is None:
        raise RuntimeError("한글 글꼴을 찾지 못했습니다. AppleSDGothicNeo/malgun 글꼴이 필요합니다.")
    render_preview(out / "preview.png", persona, gate, exposure, snapshot, font_path)

    return {
        "persona": persona,
        "gate": gate,
        "exposure": exposure,
        "growth": snapshot,
        "growth_md": growth_md,
        "report_md": report_md,
        "files": ["persona.json", "comment-gate.json", "exposure.json",
                  "growth.md", "naver-blog-automation.md", "preview.png"],
    }


def main():
    try:
        result = run_demo(OUT_DIR)
    except RuntimeError as exc:
        print(str(exc))
        return 1
    persona = result["persona"]
    gate = result["gate"]
    exposure = result["exposure"]
    snapshot = result["growth"]
    endings = persona["endings"]
    print("1 페르소나: 샘플 {}편 -> 문장 {}개 · 평균 {}자 · 해요체 {} · 합니다체 {} · 이모지 {}개 -> {}".format(
        persona["documents"], persona["sentences"], persona["avg_sentence_length"],
        endings["해요체"], endings["합니다체"], persona["emoji_count"], OUT_DIR / "persona.json"))
    print("2 댓글 게이트: {}건(질문 {}·칭찬 {}·스팸 {}) -> 스팸 건너뜀 · 답글 {}건 게시 · 차단 {}건 · 상한 {}/{} -> {}".format(
        gate["summary"]["total_comments"], gate["summary"]["question"],
        gate["summary"]["praise"], gate["summary"]["spam"],
        gate["summary"]["posted"], gate["summary"]["blocked"],
        gate["summary"]["counted_today_final"], gate["settings"]["max_per_day"],
        OUT_DIR / "comment-gate.json"))
    print("3 검색 노출: 결과 {}건 중 대상 {}위 (누락 데모 경고: {}) -> {}".format(
        exposure["result_count"], exposure["rank"],
        exposure["missing_demo"]["warning"], OUT_DIR / "exposure.json"))
    print("4 성장 리포트: {} ~ {} · 조회 {} · 공감 {} · 댓글 {} -> {}".format(
        snapshot["period"]["from"], snapshot["period"]["to"],
        snapshot["totals"]["views"], snapshot["totals"]["likes"],
        snapshot["totals"]["comments"], OUT_DIR / "growth.md"))
    print("결과: {} · {}".format(OUT_DIR / "naver-blog-automation.md", OUT_DIR / "preview.png"))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
