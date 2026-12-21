"""my-ai-workboard 주제 테스트: agent-team 배정 규칙 재사용, 업무판 칸, 가상 데이터만."""

import importlib.util
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "my-ai-workboard"


def load_module(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


board = load_module("topic_my_ai_workboard", TOPIC_DIR / "run.py")


class MyAiWorkboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = board.load_json(TOPIC_DIR / "data" / "assets.json")
        cls.models = board.load_json(TOPIC_DIR / "data" / "models.json")
        raw_tasks = board.load_json(TOPIC_DIR / "data" / "tasks.json")
        cls.tasks = [{"id": t["id"], "title": t["title"], "cost": t["cost"], "risk": t["risk"],
                      "first_run_ok": t["first_run_ok"] == "yes"} for t in raw_tasks]
        cls.cards = board.build_board(cls.assets, cls.models, cls.tasks)

    def test_reuses_agent_team_assign(self):
        # 배정 규칙을 복제하지 않고 agent-team 주제의 run.py에서 불러온 것이다.
        self.assertEqual(Path(board.team.__file__).resolve(),
                         (TOPIC_DIR.parent / "agent-team" / "run.py").resolve())

    def test_assignment_respects_quotas(self):
        quotas = {m["name"]: m["quota_left"] for m in self.models}
        spent = {}
        for column in board.COLUMNS:
            for item in self.cards[column]:
                if item["worker"]:
                    spent[item["worker"]] = spent.get(item["worker"], 0) + item["task"]["cost"]
                    self.assertLessEqual(spent[item["worker"]], quotas[item["worker"]])

    def test_all_four_columns_populated(self):
        self.assertEqual(len(self.cards["대기"]), 1)       # 남은 할당량으로 못 하는 큰 일
        self.assertEqual(len(self.cards["진행"]), 1)       # 배정된 것 중 가장 큰 일
        self.assertEqual(len(self.cards["검토 필요"]), 1)   # 첫 실행에 문제가 있던 것
        self.assertEqual(len(self.cards["완료"]), 2)

    def test_waiting_task_is_the_biggest_unfit_one(self):
        waiting = self.cards["대기"][0]["task"]
        self.assertEqual(waiting["id"], "w05")             # 비용 6 > 어떤 워커의 남은 할당량
        self.assertIn("다음 주", self.cards["대기"][0]["reason"])

    def test_board_html_is_self_contained(self):
        html = board.render_board(self.cards, self.assets, self.models, "2026-12-08 15:00")
        for column in board.COLUMNS:
            self.assertIn(column, html)
        self.assertIn("w05", html)
        self.assertIn("가상", html)                         # 가상 데이터 고지
        self.assertNotIn("http://", html.replace("http://www.w3.org", ""))  # 외부 참조 없음
        self.assertNotIn("https://", html)

    def test_sample_data_has_no_real_identities(self):
        blob = (TOPIC_DIR / "data" / "assets.json").read_text(encoding="utf-8") + \
            (TOPIC_DIR / "data" / "models.json").read_text(encoding="utf-8") + \
            (TOPIC_DIR / "data" / "tasks.json").read_text(encoding="utf-8")
        for banned in ("GPT", "Claude", "Gemini", "OpenAI", "@", "kr", "github.com"):
            self.assertNotIn(banned, blob)


if __name__ == "__main__":
    unittest.main()
