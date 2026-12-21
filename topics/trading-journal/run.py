"""매매 일지 작은 버전: 가상 체결 CSV -> 누적 일지 -> 위험 신호 -> 아침 HTML 보고서.

이 도구는 기록·분석·보고만 하는 "읽기 전용" 프로그램입니다. 주문을 보내는 기능이 전혀 없습니다.
데이터는 전부 지어낸 것이며, 실제 계좌·잔고·수익과는 무관합니다. 교육용이며 투자 조언이 아닙니다.

실행(저장소 맨 위에서): python3 topics/trading-journal/run.py
"""

import csv
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
FILL_FILE = BASE / "data" / "fills.csv"
OUT_DIR = BASE / "out"
JOURNAL_FILE = OUT_DIR / "journal.csv"
REPORT_FILE = OUT_DIR / "morning_report.html"

FEE_RATE = 0.0005          # 체결 금액의 0.05%를 수수료로 냅니다(가상 설정)
SPLIT_LIMIT = 5            # 한 포지션 분할 진입 경고 횟수
HOLD_LIMIT_HOURS = 2       # 손실 거래 보유 경고 시간
DAILY_LOSS_LIMIT = 20.0    # 하루 실현 손실 경고 한도(가상 단위 USDT)


def load_fills(fill_file=FILL_FILE):
    """체결 CSV(date, time, symbol, side, qty, price)를 읽어 리스트로 돌려준다."""
    fills = []
    with fill_file.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            fills.append({
                "dt": datetime.strptime(row["date"] + " " + row["time"], "%Y-%m-%d %H:%M"),
                "symbol": row["symbol"],
                "side": row["side"],
                "qty": float(row["qty"]),
                "price": float(row["price"]),
                "fee": round(float(row["qty"]) * float(row["price"]) * FEE_RATE, 4),
            })
    return fills


def build_trades(fills):
    """체결을 매매 기록으로 묶는다: 같은 종목에서 buy는 포지션을 열고 sell은 가장 오래된 포지션을 닫는다.

    하나의 매매 기록 = 종목, 진입(여러 번 분할 가능), 청산, 보유 시간, 손익.
    """
    open_positions = {}  # symbol -> [entry, ...]
    trades = []
    for fill in fills:
        if fill["side"] == "buy":
            open_positions.setdefault(fill["symbol"], []).append(fill)
            continue
        for entry in open_positions.get(fill["symbol"], []):
            pnl = (fill["price"] - entry["price"]) * entry["qty"] - entry["fee"] - fill["fee"] * (
                entry["qty"] / fill["qty"] if fill["qty"] else 0)
            trades.append({
                "symbol": fill["symbol"],
                "entry_at": entry["dt"],
                "exit_at": fill["dt"],
                "hours": round((fill["dt"] - entry["dt"]).total_seconds() / 3600, 2),
                "entry_price": entry["price"],
                "exit_price": fill["price"],
                "qty": entry["qty"],
                "pnl": round(pnl, 2),
            })
        open_positions[fill["symbol"]] = []
    return trades


def count_splits(fills):
    """종목별로 '한 포지션의 최대 분할 진입 횟수'(청산 사이 연속 진입의 최댓값)를 센다."""
    streak = {}
    splits = {}
    for fill in fills:
        symbol = fill["symbol"]
        if fill["side"] == "buy":
            streak[symbol] = streak.get(symbol, 0) + 1
            splits[symbol] = max(splits.get(symbol, 0), streak[symbol])
        else:
            streak[symbol] = 0
    return splits


def flags(fills, trades):
    """위험 신호 규칙: 분할 진입 과다, 손실 거래 장기 보유, 하루 손실 한도 초과."""
    out = []
    splits = count_splits(fills)
    for symbol, count in splits.items():
        if count >= SPLIT_LIMIT:
            out.append("분할 진입 {}회 — {} 종목에서 한 포지션을 {}번에 나눠 잡았습니다".format(
                count, symbol, count))
    long_losses = {}  # (날짜, 종목) -> [보유시간, ...]
    for t in trades:
        if t["pnl"] < 0 and t["hours"] > HOLD_LIMIT_HOURS:
            key = (t["exit_at"].strftime("%m-%d"), t["symbol"])
            long_losses.setdefault(key, []).append(t["hours"])
    for (day, symbol), hours in sorted(long_losses.items()):
        out.append("손실 거래 장기 보유 — {} {} {}건 (보유 {}~{}시간, 한도 {}시간)".format(
            day, symbol, len(hours), min(hours), max(hours), HOLD_LIMIT_HOURS))
    per_day = {}
    for t in trades:
        per_day[t["exit_at"].date()] = per_day.get(t["exit_at"].date(), 0.0) + t["pnl"]
    for day, pnl in sorted(per_day.items()):
        if pnl < -DAILY_LOSS_LIMIT:
            out.append("하루 손실 한도 초과 — {} 실현 손익 {} (한도 -{})".format(
                day, pnl, DAILY_LOSS_LIMIT))
    return out


def write_journal(trades, journal_file=JOURNAL_FILE):
    """완결된 매매 기록을 일지 CSV로 저장한다(실제 운영에서는 매일 누적 덧붙이기)."""
    journal_file.parent.mkdir(parents=True, exist_ok=True)
    with journal_file.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["entry_at", "exit_at", "symbol", "qty",
                         "entry_price", "exit_price", "hours", "pnl"])
        for t in trades:
            writer.writerow([t["entry_at"].strftime("%Y-%m-%d %H:%M"),
                             t["exit_at"].strftime("%Y-%m-%d %H:%M"),
                             t["symbol"], t["qty"], t["entry_price"], t["exit_price"],
                             t["hours"], t["pnl"]])


def render_report(trades, warn_list):
    """아침 보고서 1장을 HTML로 만든다."""
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    best = max(trades, key=lambda t: t["pnl"]) if trades else None
    worst = min(trades, key=lambda t: t["pnl"]) if trades else None

    def row(t):
        if t is None:
            return "<tr><td colspan=\"5\">거래 없음</td></tr>"
        return ("<tr><td>{}</td><td>{} → {}</td><td>{}</td><td>{}</td><td>{}</td></tr>").format(
            t["symbol"], t["entry_at"].strftime("%m-%d %H:%M"), t["exit_at"].strftime("%H:%M"),
            t["qty"], t["pnl"], t["hours"])

    flags_html = "".join("<li>{}</li>".format(w) for w in warn_list) or "<li>위험 신호 없음</li>"
    return """<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><title>아침 매매 복기 보고서 (연습용)</title>
<style>
 body{{font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;max-width:760px;margin:32px auto;padding:0 16px;line-height:1.6;color:#1a1f2e}}
 h1{{font-size:26px}} h2{{font-size:19px;margin-top:28px;border-left:4px solid #1d4ed8;padding-left:8px}}
 table{{border-collapse:collapse;width:100%;font-size:14.5px}} th,td{{border-bottom:1px solid #d7dde6;padding:6px 8px;text-align:left}}
 .warn li{{margin-bottom:4px}} .note{{color:#5b6472;font-size:13.5px}}
 .disclaimer{{background:#fdf3e3;border:1px solid #b45309;color:#7c4a03;padding:10px 14px;border-radius:8px;font-size:14px;margin-top:28px}}
</style></head>
<body>
<h1>아침 매매 복기 보고서 <small style="font-size:14px;color:#5b6472">(지어낸 가상 데이터 · 연습용)</small></h1>
<p>거래 장소 가정: Gate.io(해외 암호화폐 거래소)의 USDT 무기한 선물 — SOXL도 이 거래소의 선물 종목명입니다(미국 ETF가 아님).</p>
<h2>어제 요약</h2>
<p>완결 매매 {n}건 — 이긴 거래 {w}건 · 진 거래 {l}건</p>
<h2>가장 크게 이긴 거래 / 진 거래</h2>
<table><tr><th>종목</th><th>진입 → 청산</th><th>수량</th><th>손익</th><th>보유(시간)</th></tr>{best}{worst}</table>
<h2>위험 신호 (규칙 자동 표시)</h2>
<ul class="warn">{flags}</ul>
<h2>일지 원장</h2>
<p class="note">체결 기록은 <code>out/journal.csv</code>에 누적됩니다. 매일 아침 보고서의 숫자는 거래소 정산 합계와 대조해야 믿을 수 있습니다.</p>
<div class="disclaimer">이 보고서는 지어낸 가상 체결 데이터로 돌린 <b>소프트웨어 연습 결과</b>입니다. 교육용이며 투자 조언이 아닙니다.
수익 보장·매매 전략 추천이 전혀 없고, 실제 잔고·포지션·수익과는 무관합니다. 선물·파생상품 거래는 원금 손실 위험이 있습니다.</div>
</body></html>
""".format(n=len(trades), w=len(wins), l=len(losses),
           best=row(best), worst=row(worst), flags=flags_html)


def main():
    if not FILL_FILE.exists():
        print("체결 파일이 없습니다: {}".format(FILL_FILE))
        return 1
    fills = load_fills()
    trades = build_trades(fills)
    write_journal(trades)
    warn_list = flags(fills, trades)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(render_report(trades, warn_list), encoding="utf-8")
    print("체결 {}건 -> 매매 기록 {}건 -> {}".format(len(fills), len(trades), JOURNAL_FILE))
    print("위험 신호 {}건 -> {}".format(len(warn_list), REPORT_FILE))
    print("(가상 데이터 연습 · 교육용, 투자 조언 아님)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
