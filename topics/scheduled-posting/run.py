"""승인 게이트가 붙은 예약 발행·발행 달력 (로컬 모의 원장만 사용).

실제 SNS/블로그 계정, 비밀번호, 외부 업로드를 전혀 실행하지 않습니다.
표준 라이브러리만 사용합니다.

실행 (저장소 맨 위에서):
  python3 topics/scheduled-posting/run.py            # 승인 -> 예약 발행 전체 흐름 데모
  python3 topics/scheduled-posting/run.py calendar
  python3 topics/scheduled-posting/run.py approve post-2 --now 2026-12-08T09:00
  python3 topics/scheduled-posting/run.py publish --now 2026-12-08T12:00
"""

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
SEED_FILE = BASE / "data" / "queue.json"
OUT_DIR = BASE / "out"
STATE_FILE = OUT_DIR / "state.json"
CALENDAR_FILE = OUT_DIR / "calendar.md"
LEDGER_FILE = OUT_DIR / "publish-ledger.jsonl"

PUBLISHABLE_STATUSES = {"approved", "scheduled"}

# 데모가 항상 같은 결과를 보여주도록 시각을 고정한다.
DEMO_APPROVE_AT = "2026-12-08T09:00"
DEMO_PUBLISH_AT = "2026-12-08T12:00"


def load_queue(seed_file=SEED_FILE, state_file=STATE_FILE):
    """작업 상태(state_file)가 있으면 읽고, 없으면 초기 시드(seed_file)를 읽는다."""
    source = state_file if state_file.exists() else seed_file
    return json.loads(source.read_text(encoding="utf-8"))


def save_queue(items, state_file=STATE_FILE):
    """변경된 발행 큐 상태를 output/state.json에 저장한다."""
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def optional_ai_check(title, body):
    """POST_AI=openai 이고 OPENAI_API_KEY가 있으면 초안 점검 한 줄을 받아온다."""
    if os.environ.get("POST_AI") != "openai":
        return None
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None
    payload = json.dumps({
        "model": os.environ.get("POST_OPENAI_MODEL", "gpt-5-nano"),
        "messages": [
            {"role": "system", "content": "게시 전 오탈자·과장 표현이 없는지 한국어 한 문장으로 점검하세요."},
            {"role": "user", "content": "제목: {}\n본문: {}".format(title, body)},
        ],
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer {}".format(api_key)},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        return None


def approve_post(items, post_id, now_str):
    """승인 게이트: 본문이 비어 있지 않은 draft 글에만 승인 영수증을 기록한다."""
    for item in items:
        if item["id"] == post_id:
            if not item.get("body", "").strip():
                raise ValueError("본문이 비어 있어 승인할 수 없습니다: {}".format(post_id))
            if item["status"] == "published":
                raise ValueError("이미 발행 완료된 글입니다: {}".format(post_id))
            item["status"] = "approved"
            item["approved_at"] = now_str
            return item
    raise KeyError("해당 ID의 글을 찾을 수 없습니다: {}".format(post_id))


def run_due_posts(items, now_str, ledger_file=LEDGER_FILE):
    """예약 시각이 지난 글 중 승인 영수증이 있는 글만 모의 발행 원장에 기록한다."""
    now_dt = dt.datetime.fromisoformat(now_str)
    existing_ids = set()
    if ledger_file.exists():
        for line in ledger_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                existing_ids.add(json.loads(line)["id"])

    published_now = []
    skipped = []
    ledger_file.parent.mkdir(parents=True, exist_ok=True)

    for item in items:
        due_dt = dt.datetime.fromisoformat(item["publish_at"])
        if item["status"] == "published" or item["id"] in existing_ids:
            skipped.append((item["id"], "이미 발행됨"))
            continue
        if due_dt > now_dt:
            skipped.append((item["id"], "예약 시각 미도래 ({})".format(item["publish_at"])))
            continue
        if item["status"] not in PUBLISHABLE_STATUSES or not item.get("approved_at"):
            skipped.append((item["id"], "미승인({}) — 승인 없이 발행 불가".format(item["status"])))
            continue

        record = {
            "id": item["id"],
            "channel": item["channel"],
            "title": item["title"],
            "published_at": now_str,
            "approved_at": item["approved_at"],
            "mock_url": "https://example.invalid/posts/{}".format(item["id"]),
        }
        with ledger_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        item["status"] = "published"
        item["published_at"] = now_str
        published_now.append(record)

    return {"published": published_now, "skipped": skipped}


def render_calendar(items, calendar_file=CALENDAR_FILE):
    """전체 발행 큐 상태를 한눈에 보는 마크다운 달력 파일을 만든다."""
    counts = {}
    for item in items:
        counts[item["status"]] = counts.get(item["status"], 0) + 1

    lines = ["# 통합 발행 달력", ""]
    summary_parts = ["{}: {}건".format(k, counts[k]) for k in sorted(counts)]
    lines.append("전체 {}건 ({})".format(len(items), ", ".join(summary_parts)))
    lines.extend(["", "| ID | 채널 | 제목 | 예정 시각 | 상태 | 승인 시각 |", "| --- | --- | --- | --- | --- | --- |"])
    for item in sorted(items, key=lambda x: x["publish_at"]):
        approved = item.get("approved_at") or "-"
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            item["id"], item["channel"], item["title"], item["publish_at"], item["status"], approved,
        ))

    text = "\n".join(lines) + "\n"
    calendar_file.parent.mkdir(parents=True, exist_ok=True)
    calendar_file.write_text(text, encoding="utf-8")
    return text


def run_demo(items, state_file=STATE_FILE, calendar_file=CALENDAR_FILE, ledger_file=LEDGER_FILE):
    """인자 없이 실행하면 승인 -> 예약 발행 전체 흐름을 고정 시각으로 한 번에 보여준다."""
    print("== 데모: 초안 승인 -> 예약 발행 (로컬 모의 원장, 고정 시각 사용) ==")
    try:
        item = approve_post(items, "post-2", DEMO_APPROVE_AT)
        print("승인 완료: {} ({})".format(item["id"], item["approved_at"]))
    except (KeyError, ValueError) as exc:
        print("승인 거절: {}".format(exc))
    result = run_due_posts(items, DEMO_PUBLISH_AT, ledger_file=ledger_file)
    save_queue(items, state_file=state_file)
    render_calendar(items, calendar_file=calendar_file)
    for rec in result["published"]:
        print("발행됨: {} [{}] {} -> {}".format(rec["id"], rec["channel"], rec["title"], rec["mock_url"]))
    for pid, reason in result["skipped"]:
        print("건너뜀: {} ({})".format(pid, reason))
    print("발행 달력: {}".format(calendar_file))
    print("발행 원장: {}".format(ledger_file))
    return 0


def main(argv=None, seed_file=SEED_FILE, state_file=STATE_FILE,
         calendar_file=CALENDAR_FILE, ledger_file=LEDGER_FILE):
    parser = argparse.ArgumentParser(description="승인 게이트 기반 예약 발행 관리기")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("calendar", help="발행 달력 마크다운 생성")

    app_p = sub.add_parser("approve", help="초안 승인 영수증 기록")
    app_p.add_argument("post_id", help="승인할 글 ID (예: post-2)")
    app_p.add_argument("--now", default=dt.datetime.now().strftime("%Y-%m-%dT%H:%M"), help="승인 시각")

    pub_p = sub.add_parser("publish", help="예약 시각이 지난 승인 글 모의 발행")
    pub_p.add_argument("--now", default=dt.datetime.now().strftime("%Y-%m-%dT%H:%M"), help="기준 현재 시각")

    args = parser.parse_args(argv)
    items = load_queue(seed_file=seed_file, state_file=state_file)

    if args.cmd is None:
        return run_demo(items, state_file=state_file, calendar_file=calendar_file,
                        ledger_file=ledger_file)

    if args.cmd == "calendar":
        render_calendar(items, calendar_file=calendar_file)
        print("발행 달력을 만들었습니다: {}".format(calendar_file))
        for item in sorted(items, key=lambda x: x["publish_at"]):
            print("- [{}] {} ({}) -> {}".format(item["status"], item["id"], item["publish_at"], item["title"]))
        return 0

    if args.cmd == "approve":
        try:
            dt.datetime.fromisoformat(args.now)
            item = approve_post(items, args.post_id, args.now)
        except (KeyError, ValueError) as exc:
            print("승인 거절: {}".format(exc))
            return 2
        save_queue(items, state_file=state_file)
        render_calendar(items, calendar_file=calendar_file)
        note = optional_ai_check(item["title"], item["body"])
        print("승인 완료: {} ({})".format(item["id"], item["approved_at"]))
        if note:
            print("[AI 점검] {}".format(note))
        return 0

    if args.cmd == "publish":
        try:
            dt.datetime.fromisoformat(args.now)
        except ValueError:
            print("시각 형식이 잘못되었습니다. 예: 2026-12-08T12:00")
            return 2
        result = run_due_posts(items, args.now, ledger_file=ledger_file)
        save_queue(items, state_file=state_file)
        render_calendar(items, calendar_file=calendar_file)
        print("모의 발행 완료: {}건".format(len(result["published"])))
        for rec in result["published"]:
            print("- 발행됨: {} [{}] {} -> {}".format(rec["id"], rec["channel"], rec["title"], rec["mock_url"]))
        for pid, reason in result["skipped"]:
            print("- 건너뜀: {} ({})".format(pid, reason))
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
