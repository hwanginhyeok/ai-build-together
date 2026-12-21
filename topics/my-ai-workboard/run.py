"""나만의 AI 업무판 작은 버전: 가상 자산·모델·업무 카드 -> 워커 배정 -> 업무판 HTML 한 장.

배정 규칙은 agent-team 주제의 것을 그대로 가져와 씁니다(같은 코드를 두 번 쓰지 않기 위함).
데이터는 전부 지어낸 가상 값이며, 실제 구독·계정·크레딧·업무 기록과는 무관합니다.

실행(저장소 맨 위에서): python3 topics/my-ai-workboard/run.py
"""

import importlib.util
import json
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT_DIR = BASE / "out"
BOARD_FILE = OUT_DIR / "board.html"

# agent-team 주제의 배정 규칙(assign)을 파일 경로로 불러와 재사용한다.
_team_spec = importlib.util.spec_from_file_location(
    "agent_team_run", Path(__file__).resolve().parents[1] / "agent-team" / "run.py")
team = importlib.util.module_from_spec(_team_spec)
_team_spec.loader.exec_module(team)

COLUMNS = ["대기", "진행", "검토 필요", "완료"]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_board(assets, models, tasks):
    """업무판 데이터를 만든다: agent-team 배정 규칙으로 워커를 정하고, 칸 상태를 정한다.

    - 배정받지 못한(어느 워커 남은 할당량으로도 못 하는) 업무 -> 대기
    - 배정된 업무 중 비용이 가장 큰 것 하나 -> 진행 (아직 돌고 있는 것으로 시뮬레이션)
    - 나머지: 첫 실행이 정상이었던 것 -> 완료, 문제가 있던 것 -> 검토 필요
    """
    workers = [{"name": m["name"], "quota": m["quota_left"]} for m in models]
    plan = team.assign(tasks, workers)
    assigned = [row for row in plan if row["worker"]]
    waiting = [row for row in plan if not row["worker"]]
    still_running = max(assigned, key=lambda row: row["task"]["cost"]) if assigned else None
    cards = {column: [] for column in COLUMNS}
    for row in waiting:
        cards["대기"].append({"task": row["task"], "worker": None, "quota_after": None,
                              "reason": "남은 할당량으로는 못 하는 큰 일 — 다음 주 초기화 후"})
    for row in assigned:
        if still_running and row["task"]["id"] == still_running["task"]["id"]:
            cards["진행"].append({"task": row["task"], "worker": row["worker"],
                                  "quota_after": row["quota_after"], "reason": "워커 실행 중(모의)"})
        elif row["task"]["first_run_ok"]:
            cards["완료"].append({"task": row["task"], "worker": row["worker"],
                                  "quota_after": row["quota_after"], "reason": "실행 증거 확인"})
        else:
            cards["검토 필요"].append({"task": row["task"], "worker": row["worker"],
                                       "quota_after": row["quota_after"],
                                       "reason": "첫 실행에 문제 — 다시 만든 뒤 검토"})
    return cards


def render_board(cards, assets, models, now_text):
    """업무판 화면(HTML 한 장)을 만든다. 외부 파일·네트워크 없이 스스로 열리는 페이지."""
    quota_rows = "".join(
        "<td>{}</td><td>{}</td><td>{}</td><td>{}</td>".format(
            m["name"], m["plan"], m["quota_left"], m["resets"]) for m in models)
    machine_rows = "".join(
        "<td>{}</td><td>{}</td><td>{}</td>".format(
            a["name"], a["role"], "있음" if a.get("gpu") else "없음") for a in assets["machines"])
    columns_html = ""
    for column in COLUMNS:
        items = cards[column]
        cards_html = ""
        for item in items:
            cards_html += (
                '<div class="card"><div class="tid">{id} {risk}</div>'
                '<div class="ttl">{title}</div>'
                '<div class="who">{who}</div><div class="why">{reason}</div></div>').format(
                    id=item["task"]["id"], risk=item["task"]["risk"],
                    title=item["task"]["title"],
                    who="워커: {} (남은 할당량 {})".format(item["worker"], item["quota_after"])
                        if item["worker"] else "워커 미정",
                    reason=item["reason"])
        if not cards_html:
            cards_html = '<div class="empty">비어 있음</div>'
        columns_html += '<div class="col"><h2>{} <span class="count">{}</span></h2>{}</div>'.format(
            column, len(items), cards_html)
    return """<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><title>나만의 AI 업무판 (연습용 가상 데이터)</title>
<style>
 body{{font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;margin:0;padding:22px;
      background:#fff;color:#1a1f2e;line-height:1.5}}
 h1{{font-size:22px;margin:0 0 4px}} .sub{{color:#5b6472;font-size:13px;margin-bottom:14px}}
 table{{border-collapse:collapse;font-size:13px;margin:0 0 16px}} th,td{{border:1px solid #d7dde6;padding:4px 10px}}
 th{{background:#f2f5f9}}
 .board{{display:flex;gap:12px;align-items:flex-start}}
 .col{{flex:1;background:#f6f8fb;border:1px solid #d7dde6;border-radius:10px;padding:10px;min-height:260px}}
 .col h2{{font-size:15px;margin:0 0 8px}} .count{{color:#5b6472;font-weight:400;font-size:13px}}
 .card{{background:#fff;border:1px solid #d7dde6;border-radius:8px;padding:8px 10px;margin-bottom:8px}}
 .tid{{font-size:12px;color:#1d4ed8;font-weight:700}} .ttl{{font-size:14px;font-weight:600;margin:2px 0}}
 .who{{font-size:12px;color:#0e7a52}} .why{{font-size:12px;color:#5b6472}}
 .empty{{color:#9aa3b2;font-size:13px}}
 .warn{{margin-top:14px;font-size:12.5px;color:#7c4a03;background:#fdf3e3;border:1px solid #b45309;
       border-radius:8px;padding:8px 12px}}
</style></head>
<body>
<h1>나만의 AI 업무판 <span class="sub-inline" style="font-size:13px;color:#5b6472">(연습용 가상 데이터)</span></h1>
<p class="sub">만든 시각: {now} · 배정 규칙: agent-team 주제와 같은 것(남은 할당량이 큰 워커부터)</p>
<h2 style="font-size:15px">가용 자산 (모의)</h2>
<table><tr><th>장비</th><th>역할</th><th>GPU</th></tr>{machines}</table>
<h2 style="font-size:15px">모델·워커와 남은 할당량 (모의)</h2>
<table><tr><th>워커</th><th>플랜</th><th>남은 양</th><th>초기화</th></tr>{quotas}</table>
<div class="board">{columns}</div>
<div class="warn">이 업무판은 지어낸 가상 자료로 돌린 연습 결과입니다. 실제 계정·구독·크레딧·업무 기록이 아닙니다.</div>
</body></html>
""".format(now=now_text, machines=machine_rows, quotas=quota_rows, columns=columns_html)


def main():
    assets = load_json(BASE / "data" / "assets.json")
    models = load_json(BASE / "data" / "models.json")
    tasks = load_json(BASE / "data" / "tasks.json")
    tasks = [{"id": t["id"], "title": t["title"], "cost": t["cost"], "risk": t["risk"],
              "first_run_ok": t["first_run_ok"] == "yes"} for t in tasks]
    cards = build_board(assets, models, tasks)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    now_text = time.strftime("%Y-%m-%d %H:%M")
    BOARD_FILE.write_text(render_board(cards, assets, models, now_text), encoding="utf-8")
    summary = " · ".join("{} {}".format(column, len(cards[column])) for column in COLUMNS)
    print("업무판을 만들었습니다: topics/my-ai-workboard/out/board.html")
    print("칸별 업무 수: {}".format(summary))
    print("(가상 자료 연습 · 실제 계정·구독·업무 기록이 아닙니다)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
