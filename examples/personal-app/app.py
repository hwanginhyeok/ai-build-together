"""나만의 지출 기록 앱: 터미널에서 더하고, 보고, 합계를 본다.

실행:
  python3 app.py add 12000 점심    # 오늘 12,000원 지출 추가
  python3 app.py list              # 전체 목록과 합계
  python3 app.py total             # 합계만
"""

import json
import sys
from datetime import date
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "expenses.json"


def load_items(data_file=DATA_FILE):
    """기록 전체를 읽어온다. 파일이 없으면 빈 리스트."""
    if not data_file.exists():
        return []
    return json.loads(data_file.read_text(encoding="utf-8"))


def save_items(items, data_file=DATA_FILE):
    """기록 전체를 파일에 덮어쓴다."""
    data_file.parent.mkdir(parents=True, exist_ok=True)
    data_file.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def add_item(amount, memo, data_file=DATA_FILE):
    """오늘 날짜로 기록 하나를 추가하고, 추가된 기록을 돌려준다."""
    items = load_items(data_file)
    item = {"date": date.today().isoformat(), "amount": amount, "memo": memo}
    items.append(item)
    save_items(items, data_file)
    return item


def total_amount(items):
    """기록 전체의 금액 합계."""
    return sum(item["amount"] for item in items)


def print_list(items):
    """기록을 한 줄씩 보기 좋게 출력한다."""
    for item in items:
        print("{}  {:>10,}원  {}".format(item["date"], item["amount"], item["memo"]))


def print_usage():
    print("사용법:")
    print("  python3 app.py add 12000 점심   # 지출 추가")
    print("  python3 app.py list             # 전체 목록과 합계")
    print("  python3 app.py total            # 합계만")


def main(argv):
    if len(argv) == 3 and argv[0] == "add":
        try:
            amount = int(argv[1])
        except ValueError:
            print("금액은 숫자로 써 주세요. 예: python3 app.py add 12000 점심")
            return 2
        item = add_item(amount, argv[2])
        print("추가됨: {}  {:,}원  {}".format(item["date"], item["amount"], item["memo"]))
        return 0
    if len(argv) == 1 and argv[0] == "list":
        items = load_items()
        print_list(items)
        print("합계: {:,}원 ({}건)".format(total_amount(items), len(items)))
        return 0
    if len(argv) == 1 and argv[0] == "total":
        items = load_items()
        print("{:,}원 ({}건)".format(total_amount(items), len(items)))
        return 0
    print_usage()
    return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows 콘솔에서 한글 깨짐 방지
    sys.exit(main(sys.argv[1:]))
