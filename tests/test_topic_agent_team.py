"""agent-team 주제 테스트: 매니저 배정, 모의 워커 결과, 증거 게이트 반려·통과."""

import importlib.util
import os
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "agent-team"


def load_module(module_name, file_name):
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


team = load_module("topic_agent_team", "run.py")


class AgentTeamTest(unittest.TestCase):
    def setUp(self):
        # 실제 모델 명령 경로가 켜져 있으면 테스트가 외부 명령을 부르지 않게 끈다.
        os.environ.pop("AGENT_TEAM_WORKER_CMD", None)
        self.tasks = team.load_tasks()

    def test_assign_covers_all_tasks_within_quota(self):
        plan = team.assign(self.tasks)
        self.assertEqual(len(plan), len(self.tasks))
        quotas = {w["name"]: w["quota"] for w in team.WORKERS}
        for row in plan:
            self.assertIsNotNone(row["worker"], "할당량 합계가 작업 비용보다 크면 전부 배정돼야 한다")
            self.assertGreaterEqual(row["quota_after"], 0)
        # 배정 뒤 남은 할당량 = 처음 할당량 - 담은 작업 비용 합 (마지막 배정 줄의 값과 같다)
        spent = {}
        last_quota = {}
        for row in plan:
            spent[row["worker"]] = spent.get(row["worker"], 0) + row["task"]["cost"]
            last_quota[row["worker"]] = row["quota_after"]
        for name, total_spent in spent.items():
            self.assertEqual(quotas[name] - total_spent, last_quota[name])

    def test_high_risk_task_goes_to_biggest_quota_worker(self):
        plan = team.assign(self.tasks)
        first = plan[0]
        self.assertEqual(first["task"]["risk"], "high")            # 위험도 높은 작업부터
        self.assertEqual(first["worker"], "worker-a")              # 남은 할당량이 가장 큰 워커
        self.assertEqual(first["quota_after"], 5)

    def test_evidence_gate_rejects_then_accepts(self):
        plan = team.assign(self.tasks)
        log = team.run_plan(plan)
        sent_back = [l for l in log if "반려" in l]
        self.assertEqual(len(sent_back), 1)                        # first_run_ok=no 한 건만 반려
        self.assertIn("t03", sent_back[0])
        passed = [l for l in log if "통과" in l]
        self.assertEqual(len(passed), len(self.tasks))
        for task in self.tasks:                                    # 워커 결과 파일이 전부 생긴다
            path = team.worker_file_name(task["id"])
            self.assertTrue(path.exists())
            self.assertIn("실행 증거:", path.read_text(encoding="utf-8"))
            self.assertIn("exit 0", path.read_text(encoding="utf-8"))

    def test_first_attempt_without_evidence_is_rejected_by_review(self):
        task = next(t for t in self.tasks if not t["first_run_ok"])
        text = team.worker_note(task, "worker-x", attempt=1)
        self.assertNotIn("실행 증거:", text)                        # 1차 제출엔 증거가 없다
        team.worker_file_name(task["id"]).parent.mkdir(parents=True, exist_ok=True)
        team.worker_file_name(task["id"]).write_text(text, encoding="utf-8")
        ok, reason = team.review(task)
        self.assertFalse(ok)
        self.assertIn("증거", reason)

    def test_plan_render_is_table(self):
        plan = team.assign(self.tasks)
        text = team.render_plan(plan)
        self.assertIn("| 작업 | 위험도 | 비용 | 담당 워커 | 배정 뒤 남은 할당량 |", text)
        self.assertIn("worker-a", text)


if __name__ == "__main__":
    unittest.main()
