"""좌판 대기열 작은 버전: 좌석 5개, 가득 차면 대기열, 빠지면 다음 순번 자동 입장.

실제 사이트의 "입장 세션" 로직만 따로 떼어낸 모의 실행입니다. 실제 사이트와 연결되지 않고,
시나리오 CSV(도착·체류 시간)를 읽어 텍스트 타임라인을 만듭니다.

실행(저장소 맨 위에서): python3 topics/craft-stall-queue/run.py
"""

import csv
import heapq
import sys
from collections import deque
from pathlib import Path

BASE = Path(__file__).resolve().parent
VISITOR_FILE = BASE / "data" / "visitors.csv"
OUT_DIR = BASE / "out"
TIMELINE_FILE = OUT_DIR / "timeline.txt"

CAPACITY = 5  # 좌석 수 — 가득 차면 대기열로


def load_visitors(visitor_file=VISITOR_FILE):
    """방문자 시나리오 CSV(name, arrive_min, stay_min)를 읽어 도착 시간 순으로 돌려준다."""
    visitors = []
    with visitor_file.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            visitors.append({"name": row["name"], "arrive": int(row["arrive_min"]),
                             "stay": int(row["stay_min"])})
    visitors.sort(key=lambda v: (v["arrive"], v["name"]))
    return visitors


def simulate(visitors, capacity=CAPACITY):
    """좌석·대기열 상태를 분 단위로 흉내 내고, 일어난 일을 타임라인으로 기록한다.

    - 도착: 좌석이 비어 있으면 즉시 입장, 가득 찼으면 대기열 맨 뒤에 줄을 선다.
    - 퇴장: 좌석이 비고, 대기열에 사람이 있으면 맨 앞 사람이 이 시각에 입장한다(다음 순번 승급).
    """
    timeline = []
    seats = {}            # 좌석에 앉은 손님 -> 퇴장 예정 시각
    departures = []       # (퇴장 시각, 손님) 최소 힙
    queue = deque()       # 대기열: (손님, arrive, stay, 줄 선 시각)
    queue_join = {}       # 손님 -> 줄 선 시각
    next_arrival = 0
    clock = 0
    seated_total = 0

    def admit(visitor, at):
        """좌석에 앉히고 퇴장을 예약한다."""
        nonlocal seated_total
        seats[visitor["name"]] = at + visitor["stay"]
        heapq.heappush(departures, (seats[visitor["name"]], visitor["name"]))
        seated_total += 1
        waited = at - queue_join.get(visitor["name"], visitor["arrive"])
        waited_text = " (대기 {}분)".format(waited) if waited > 0 else ""
        timeline.append("{:>3}분  {} 입장{} — 좌석 {}/{}".format(
            at, visitor["name"], waited_text, len(seats), capacity))
        return {"name": visitor["name"], "seat_at": at, "depart_at": at + visitor["stay"],
                "waited": waited}

    seated = []
    while True:
        # 이 시각에 퇴장할 손님부터 처리한다(퇴장 뒤 승급이 같은 분에 일어날 수 있다).
        while departures and departures[0][0] == clock:
            _, name = heapq.heappop(departures)
            del seats[name]
            timeline.append("{:>3}분  {} 퇴장 — 좌석 {}/{}".format(clock, name, len(seats), capacity))
            if queue:
                queued, _, stay, _ = queue.popleft()
                seated.append(admit({"name": queued, "arrive": queue_join[queued], "stay": stay},
                                    clock))
        if next_arrival < len(visitors) and visitors[next_arrival]["arrive"] == clock:
            visitor = visitors[next_arrival]
            next_arrival += 1
            if len(seats) < capacity:
                seated.append(admit(visitor, clock))
            else:
                queue.append((visitor["name"], visitor["arrive"], visitor["stay"], clock))
                queue_join[visitor["name"]] = clock
                timeline.append("{:>3}분  {} 대기열 참가 — {}번째 (좌석 {}/{})".format(
                    clock, visitor["name"], len(queue), len(seats), capacity))
        if not departures and next_arrival >= len(visitors):
            break
        clock += 1

    summary = {
        "visitors": len(visitors),
        "seated": seated_total,
        "promoted": sum(1 for s in seated if s["waited"] > 0),
        "longest_wait": max((s["waited"] for s in seated), default=0),
        "last_event_min": clock,
    }
    return timeline, seated, summary


def render(timeline, summary, capacity=CAPACITY):
    lines = ["# 좌판 대기열 시뮬레이션 타임라인 (좌석 {}개, 모의 실행)".format(capacity), ""]
    lines += timeline
    lines += [
        "",
        "## 요약",
        "",
        "- 방문자 {}명 · 좌석에 앉은 횟수 {}회 (대기열에서 승급 {}회)".format(
            summary["visitors"], summary["seated"], summary["promoted"]),
        "- 최장 대기: {}분".format(summary["longest_wait"]),
        "- 마지막 정리 시각: {}분".format(summary["last_event_min"]),
    ]
    return "\n".join(lines) + "\n"


def main():
    if not VISITOR_FILE.exists():
        print("시나리오 파일이 없습니다: {}".format(VISITOR_FILE))
        return 1
    visitors = load_visitors()
    timeline, seated, summary = simulate(visitors)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TIMELINE_FILE.write_text(render(timeline, summary), encoding="utf-8")
    for line in timeline:
        print(line)
    print()
    print("방문자 {}명 · 좌석 {}석 · 최장 대기 {}분 -> {}".format(
        summary["visitors"], CAPACITY, summary["longest_wait"], TIMELINE_FILE))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
