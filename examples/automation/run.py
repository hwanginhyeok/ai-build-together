"""여러 개의 CSV 매출 파일을 읽어 한 장의 요약 보고서(output/report.md)를 만든다.

실행: python3 run.py
"""

import csv
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
REPORT_FILE = BASE / "output" / "report.md"


def read_sales(csv_path):
    """CSV 파일 하나를 읽어 {파일명, 날짜, 항목, 금액} 리스트로 돌려준다."""
    rows = []
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rows.append({
                "file": csv_path.name,
                "date": row["date"],
                "item": row["item"],
                "amount": int(row["amount"]),
            })
    return rows


def summarize(rows):
    """전체 행을 파일별 소계, 항목별 합계, 총합으로 묶는다."""
    per_file = {}
    per_item = {}
    total = 0
    for row in rows:
        per_file[row["file"]] = per_file.get(row["file"], 0) + row["amount"]
        per_item[row["item"]] = per_item.get(row["item"], 0) + row["amount"]
        total += row["amount"]
    return {"per_file": per_file, "per_item": per_item, "total": total, "count": len(rows)}


def render_report(summary):
    """요약을 마크다운 보고서 글로 만든다."""
    lines = ["# 매출 요약 보고서", ""]
    lines.append("총 {}건, 합계 {:,}원".format(summary["count"], summary["total"]))
    lines.append("")
    lines.append("## 파일별 소계")
    lines.append("")
    lines.append("| 파일 | 합계 |")
    lines.append("| --- | --- |")
    for name, subtotal in summary["per_file"].items():
        lines.append("| {} | {:,}원 |".format(name, subtotal))
    lines.append("")
    lines.append("## 항목별 합계")
    lines.append("")
    lines.append("| 항목 | 합계 |")
    lines.append("| --- | --- |")
    for name, subtotal in summary["per_item"].items():
        lines.append("| {} | {:,}원 |".format(name, subtotal))
    lines.append("")
    lines.append("## 총합")
    lines.append("")
    lines.append("**{:,}원** ({}건)".format(summary["total"], summary["count"]))
    return "\n".join(lines) + "\n"


def main(data_dir=DATA_DIR, report_file=REPORT_FILE):
    csv_files = sorted(data_dir.glob("*.csv"))
    if not csv_files:
        print("data/ 폴더에 CSV 파일이 없습니다. 파일을 넣고 다시 실행해 주세요.")
        return 1
    rows = []
    for path in csv_files:
        rows.extend(read_sales(path))
    summary = summarize(rows)
    report_file.parent.mkdir(parents=True, exist_ok=True)
    report_file.write_text(render_report(summary), encoding="utf-8")
    print("보고서를 만들었습니다: {}".format(report_file))
    print("CSV {}개, 거래 {}건, 합계 {:,}원".format(len(csv_files), summary["count"], summary["total"]))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
