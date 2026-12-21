"""예약 데이터를 JSON 파일에 저장하고 읽는 코드."""

import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "reservations.json"


def load_all(data_file=DATA_FILE):
    """저장된 예약 전체를 리스트로 읽어온다. 파일이 없으면 빈 리스트."""
    if not data_file.exists():
        return []
    return json.loads(data_file.read_text(encoding="utf-8"))


def save_all(items, data_file=DATA_FILE):
    """예약 전체를 JSON 파일에 덮어쓴다."""
    data_file.parent.mkdir(parents=True, exist_ok=True)
    data_file.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def add(name, date, time, data_file=DATA_FILE):
    """예약 하나를 맨 뒤에 추가하고, 추가된 예약을 돌려준다."""
    items = load_all(data_file)
    item = {"id": len(items) + 1, "name": name, "date": date, "time": time}
    items.append(item)
    save_all(items, data_file)
    return item
