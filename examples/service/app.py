"""아주 작은 예약 웹서비스: 한 장의 페이지(신청 폼 + 예약 목록).

표준 라이브러리만 사용. 실행: python3 app.py  ->  http://127.0.0.1:8000
"""

import html
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from store import add, load_all

PORT = 8000

PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>우리 동네 대관 예약</title>
<style>
  body { font-family: sans-serif; max-width: 640px; margin: 40px auto; padding: 0 16px; }
  table { border-collapse: collapse; width: 100%; }
  th, td { border: 1px solid #ccc; padding: 8px; }
  .ok { background: #e8f7ec; padding: 12px; }
  .error { background: #fdecea; padding: 12px; }
</style>
</head>
<body>
<h1>우리 동네 대관 예약</h1>
__MESSAGE__
<h2>신청 폼</h2>
<form method="post" action="/reserve">
  <p>이름 <input name="name" value="__NAME__"></p>
  <p>날짜 (예: 2026-12-24) <input name="date" value="__DATE__"></p>
  <p>시간 (예: 14:00) <input name="time" value="__TIME__"></p>
  <p><button type="submit">신청하기</button></p>
</form>
<h2>예약 목록 (__COUNT__건)</h2>
<table>
  <tr><th>번호</th><th>이름</th><th>날짜</th><th>시간</th></tr>
  __ROWS__
</table>
</body>
</html>
"""


def validate(name, date, time):
    """입력값을 검사해 문제 문구 리스트를 돌려준다. 비어 있으면 정상."""
    errors = []
    if not name:
        errors.append("이름을 입력해 주세요.")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        errors.append("날짜는 2026-12-24 처럼 써 주세요.")
    try:
        datetime.strptime(time, "%H:%M")
    except ValueError:
        errors.append("시간은 14:00 처럼 써 주세요.")
    return errors


def render_page(reservations, message="", message_kind="ok", name="", date="", time=""):
    """예약 목록과 폼을 붙여 한 장의 HTML을 만든다."""
    rows = "".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            r["id"], html.escape(r["name"]), html.escape(r["date"]), html.escape(r["time"])
        )
        for r in reservations
    )
    block = '<p class="{}">{}</p>'.format(message_kind, html.escape(message)) if message else ""
    return (PAGE.replace("__MESSAGE__", block)
                .replace("__ROWS__", rows)
                .replace("__COUNT__", str(len(reservations)))
                .replace("__NAME__", html.escape(name))
                .replace("__DATE__", html.escape(date))
                .replace("__TIME__", html.escape(time)))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self._send(200, render_page(load_all()))
        else:
            self._send(404, "<h1>404 — 없는 페이지</h1>")

    def do_POST(self):
        if self.path != "/reserve":
            self._send(404, "<h1>404 — 없는 페이지</h1>")
            return
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        name = form.get("name", [""])[0].strip()
        date = form.get("date", [""])[0].strip()
        time = form.get("time", [""])[0].strip()
        errors = validate(name, date, time)
        if errors:
            body = render_page(load_all(), " / ".join(errors), "error", name, date, time)
            self._send(400, body)
            return
        add(name, date, time)
        # 저장 후 새로고침해도 다시 저장되지 않게 목록 페이지로 돌려보낸다
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def _send(self, code, body):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    server = HTTPServer(("127.0.0.1", PORT), Handler)
    print("예약 서비스 열림: http://127.0.0.1:{}  (끄기: Ctrl+C)".format(PORT))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("서버를 종료합니다.")


if __name__ == "__main__":
    main()
