"""에이전트 팀 작은 버전: 매니저가 작업을 쪼개 배정 -> 격리 폴더의 모의 워커가 파일 생산 -> 증거 검토.

실제 모델 호출 없이도 전체 흐름이 돌아갑니다(모의 워커).
환경변수 AGENT_TEAM_WORKER_CMD에 "표준입력으로 프롬프트를 받아 결과 텍스트를 출력하는 명령"을 넣으면
그 명령의 출력을 워커 결과로 사용하는 실제 모델 경로가 켜집니다(기본값: 꺼짐, 모의 실행).

실행(저장소 맨 위에서): python3 topics/agent-team/run.py
"""

import csv
import os
import shlex
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
TASK_FILE = BASE / "data" / "tasks.csv"
OUT_DIR = BASE / "out"
WORKERS_DIR = OUT_DIR / "workers"

# 모의 워커 3명과 "남은 사용량"(할당량). 실제 서비스에서는 구독·API 남은 한도를 읽어 옵니다.
WORKERS = [
    {"name": "worker-a", "quota": 10},
    {"name": "worker-b", "quota": 7},
    {"name": "worker-c", "quota": 4},
]

RISK_ORDER = {"high": 0, "normal": 1, "low": 2}  # 위험도가 높은 작업부터 배정한다


def load_tasks(task_file=TASK_FILE):
    """작업 CSV(id, title, cost, risk, first_run_ok)를 읽어 리스트로 돌려준다."""
    tasks = []
    with task_file.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            tasks.append({
                "id": row["id"],
                "title": row["title"],
                "cost": int(row["cost"]),
                "risk": row["risk"],
                "first_run_ok": row["first_run_ok"].strip().lower() == "yes",
            })
    return tasks


def assign(tasks, workers=WORKERS):
    """매니저의 배정 규칙: 위험도 높은 작업부터, '살 수 있는' 워커 중 남은 할당량이 가장 큰 워커에게.

    돌려줌: plan(배정표) — 작업마다 {task, worker, worker_quota_after} 기록.
    """
    quotas = {w["name"]: w["quota"] for w in workers}
    plan = []
    for task in sorted(tasks, key=lambda t: RISK_ORDER.get(t["risk"], 9)):
        candidates = [name for name in quotas if quotas[name] >= task["cost"]]
        if not candidates:
            plan.append({"task": task, "worker": None, "quota_after": None})
            continue
        # 남은 할당량이 가장 큰 워커(같으면 목록 앞쪽)에게 준다 — 큰 몫이 큰 일을 맡는다.
        chosen = max(candidates, key=lambda name: (quotas[name], -candidates.index(name)))
        quotas[chosen] -= task["cost"]
        plan.append({"task": task, "worker": chosen, "quota_after": quotas[chosen]})
    return plan


def worker_note(task, worker_name, attempt):
    """워커가 제출할 작업 파일 본문. 기본은 모의 텍스트, env 설정 시 실제 명령의 출력을 사용한다."""
    prompt = "작업 {} ({}): 위험도 {}, 예상 비용 {}".format(
        task["id"], task["title"], task["risk"], task["cost"])
    cmd = os.environ.get("AGENT_TEAM_WORKER_CMD", "").strip()
    if cmd:
        proc = subprocess.run(
            shlex.split(cmd), input=prompt.encode("utf-8"),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
        body = proc.stdout.decode("utf-8", "replace").strip()
        source = "실제 모델 명령: {}".format(cmd)
    else:
        body = "(모의 워커) {} 구현과 자기 점검을 마쳤습니다.".format(task["title"])
        source = "모의 워커 — 실제 모델은 AGENT_TEAM_WORKER_CMD 환경변수로 연결"
    lines = [
        "# {} {}".format(task["id"], task["title"]),
        "",
        "- 담당 워커: {} ({}차 시도)".format(worker_name, attempt),
        "- 위험도: {} · 예상 비용: {}".format(task["risk"], task["cost"]),
        "",
        "## 결과",
        "",
        body,
        "",
        "## 검증",
        "",
        "- 출처: {}".format(source),
    ]
    if task["first_run_ok"] or attempt >= 2:
        # 1차가 정상인 작업, 또는 반려 뒤 다시 만든 2차 제출에는 실행 증거가 붙는다.
        lines += ["- 실행 증거: python3 -m unittest => exit 0"]
    return "\n".join(lines) + "\n"


def worker_file_name(task_id):
    return WORKERS_DIR / task_id / "result.md"


def review(task):
    """증거 게이트: 파일이 있고 '실행 증거: ... exit 0' 줄이 있어야 통과. 아니면 반려."""
    path = worker_file_name(task["id"])
    if not path.exists():
        return False, "결과 파일이 없음"
    text = path.read_text(encoding="utf-8")
    if "실행 증거:" not in text or "exit 0" not in text:
        return False, "실행 증거가 없음 — 말만으로는 완료가 아님"
    return True, "증거 확인"


def run_plan(plan):
    """모의 워커 실행 + 증거 게이트. 반려되면 매니저가 1회 되돌려 다시 만들게 한다."""
    log = []
    for row in plan:
        task = row["task"]
        if row["worker"] is None:
            log.append("{}: 배정 가능한 워커 없음(할당량 부족) — 미실행".format(task["id"]))
            continue
        worker_file_name(task["id"]).parent.mkdir(parents=True, exist_ok=True)
        attempt = 1
        worker_file_name(task["id"]).write_text(
            worker_note(task, row["worker"], attempt), encoding="utf-8")
        ok, reason = review(task)
        if not ok:
            log.append("{} 1차: 반려 ({}) → 매니저가 {}에 재작성 지시".format(
                task["id"], reason, row["worker"]))
            attempt = 2
            worker_file_name(task["id"]).write_text(
                worker_note(task, row["worker"], attempt), encoding="utf-8")
            ok, reason = review(task)
        log.append("{} {}차: {} ({})".format(
            task["id"], attempt, "통과" if ok else "거절", reason))
    return log


def render_plan(plan):
    lines = ["# 매니저 배정표", "", "| 작업 | 위험도 | 비용 | 담당 워커 | 배정 뒤 남은 할당량 |", "| --- | --- | --- | --- | --- |"]
    for row in plan:
        t = row["task"]
        worker = row["worker"] or "(배정 못 함)"
        quota = "-" if row["quota_after"] is None else str(row["quota_after"])
        lines.append("| {} {} | {} | {} | {} | {} |".format(
            t["id"], t["title"], t["risk"], t["cost"], worker, quota))
    return "\n".join(lines) + "\n"


def main():
    if not TASK_FILE.exists():
        print("작업 파일이 없습니다: {}".format(TASK_FILE))
        return 1
    tasks = load_tasks()
    plan = assign(tasks)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plan_file = OUT_DIR / "plan.md"
    plan_file.write_text(render_plan(plan), encoding="utf-8")
    log = run_plan(plan)
    (OUT_DIR / "review.md").write_text("# 증거 게이트 검토 기록\n\n" +
                                       "\n".join("- " + line for line in log) + "\n", encoding="utf-8")
    passed = sum(1 for line in log if "통과" in line)
    sent_back = sum(1 for line in log if "반려" in line)
    print("작업 {}건을 워커 {}명에게 배정 -> {}".format(len(tasks), len(WORKERS), plan_file))
    print("증거 게이트: 통과 {}건, 반려 뒤 재제작 {}건 -> {}".format(passed, sent_back, OUT_DIR / "review.md"))
    print("워커 결과 파일: {}".format(WORKERS_DIR / "<작업id>/result.md"))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
