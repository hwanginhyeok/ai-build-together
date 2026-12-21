"""내 도구 상자 작은 버전: 임시 git 저장소 -> 업무 카드 -> 브랜치 작업 -> 비밀 검사 -> 병합 -> 업무판 HTML.

표준 라이브러리와 git만 사용합니다(네트워크·계정·외부 패키지 없음).
데이터와 키 형식(FAKE-KEY-...)은 전부 수업 연습용 가상 값입니다.

실행(저장소 맨 위에서): python3 topics/my-toolbox/run.py
"""

import html
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT_DIR = BASE / "out"
CARD_FILE = OUT_DIR / "card.md"
LOG_FILE = OUT_DIR / "git-log.txt"
BOARD_FILE = OUT_DIR / "board.html"

COLUMNS = ["대기", "진행", "검토 필요", "완료"]

# 실제 토큰 접두어와 겹치지 않는 교육용 가짜 키 형식만 검사한다.
SECRET_PATTERN = re.compile(r"FAKE-KEY-[A-Za-z0-9_-]{4,}")
DEMO_TIME = "2026-12-18T09:00:00+0900"
DEMO_DISPLAY_TIME = "2026-12-18 09:00"


def scan_secrets(text):
    """본문에서 차단해야 할 가짜 키 패턴을 찾아 리스트로 돌려준다."""
    return SECRET_PATTERN.findall(text)


def check_secret_gate(file_items):
    """(경로, 내용) 쌍을 검사해 비밀 패턴이 하나라도 있으면 (False, 적발 목록)을 돌려준다."""
    findings = []
    for path_label, content in file_items:
        for hit in scan_secrets(content):
            findings.append((str(path_label), hit))
    return (len(findings) == 0), findings


def build_work_card(card_id, title, branch, steps, evidence=None):
    """업무 계획과 단계 체크리스트를 담은 마크다운 업무 카드를 만든다."""
    lines = [
        "# {}: {}".format(card_id, title),
        "",
        "- 상태: {}".format("완료 (병합됨)" if evidence else "진행 중"),
        "- 작업 브랜치: `{}`".format(branch),
        "",
        "## 단계",
        "",
    ]
    for done, label in steps:
        mark = "x" if done else " "
        lines.append("- [{}] {}".format(mark, label))
    if evidence:
        lines += ["", "## 증거", "", "- `{}`".format(evidence)]
    return "\n".join(lines) + "\n"


def _git_env():
    """사용자 전역 설정에 기대지 않고 재현 가능한 커밋 해시를 만드는 git 환경변수."""
    env = dict(os.environ)
    env.update({
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Instructor Demo",
        "GIT_AUTHOR_EMAIL": "demo@example.invalid",
        "GIT_AUTHOR_DATE": DEMO_TIME,
        "GIT_COMMITTER_NAME": "Instructor Demo",
        "GIT_COMMITTER_EMAIL": "demo@example.invalid",
        "GIT_COMMITTER_DATE": DEMO_TIME,
        "LC_ALL": "C.UTF-8",
    })
    return env


def _git(repo_dir, args, env):
    """임시 저장소 안에서 git 명령을 실행하고 실패 시 예외를 낸다."""
    proc = subprocess.run(
        ["git", "-C", str(repo_dir)] + args,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError("git {} failed: {}".format(" ".join(args), proc.stderr.strip()))
    return proc.stdout.strip()


def run_git_workflow(repo_dir):
    """임시 git 저장소에서 카드 작성 -> 브랜치 -> 비밀 검사 차단 -> 병합까지 실행한다."""
    repo_dir = Path(repo_dir)
    env = _git_env()

    subprocess.run(
        ["git", "init", "-b", "main", str(repo_dir)],
        env=env,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    (repo_dir / "README.md").write_text("# 도구 상자 연습 저장소\n", encoding="utf-8")
    (repo_dir / "board_bell.py").write_text(
        'def format_bell(count):\n    return "새 알림 {}건".format(count)\n',
        encoding="utf-8",
    )
    _git(repo_dir, ["add", "README.md", "board_bell.py"], env)
    _git(repo_dir, ["commit", "-m", "chore: init demo repo"], env)

    # 1) 업무 카드 생성 + 작업 브랜치 분기 (메인은 그대로 보호)
    branch = "feat/c01-board-bell"
    _git(repo_dir, ["checkout", "-b", branch], env)

    cards_dir = repo_dir / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)
    initial_card = build_work_card(
        "c01",
        "업무판 종 알림 배지 추가",
        branch,
        [(True, "격리 브랜치 만들기"), (False, "종 알림 함수 추가"), (False, "비밀 검사 통과 후 병합")],
    )
    (cards_dir / "c01.md").write_text(initial_card, encoding="utf-8")

    # 2) 가짜 키(FAKE-KEY-...)가 섞인 초안을 비밀 검사로 먼저 차단한다(커밋하지 않음).
    unsafe_draft = (
        'DEMO_TOKEN = "FAKE-KEY-DEMO-0001"\n'
        'def format_bell(count):\n'
        '    return "새 알림 {}건".format(count)\n'
    )
    blocked_ok, blocked_hits = check_secret_gate([("board_bell.py", unsafe_draft)])
    if blocked_ok:
        raise RuntimeError("secret gate failed to block FAKE-KEY-DEMO-0001")

    # 3) 키를 제거한 깨끗한 코드로 고친 뒤 검사를 통과해 커밋한다.
    clean_code = (
        'def format_bell(count):\n'
        '    if count <= 0:\n'
        '        return "알림 없음"\n'
        '    return "종 알림 {}건 도착".format(count)\n'
    )
    clean_ok, clean_hits = check_secret_gate([("board_bell.py", clean_code)])
    if not clean_ok or clean_hits:
        raise RuntimeError("secret gate rejected clean code")

    (repo_dir / "board_bell.py").write_text(clean_code, encoding="utf-8")
    final_card = build_work_card(
        "c01",
        "업무판 종 알림 배지 추가",
        branch,
        [(True, "격리 브랜치 만들기"), (True, "종 알림 함수 추가"), (True, "비밀 검사 통과 후 병합")],
        evidence="python3 -m unittest tests.test_topic_my_toolbox => exit 0",
    )
    (cards_dir / "c01.md").write_text(final_card, encoding="utf-8")
    _git(repo_dir, ["add", "board_bell.py", "cards/c01.md"], env)
    _git(repo_dir, ["commit", "-m", "feat(c01): add bell summary with secret check"], env)

    # 4) 매니저 검토·병합: main으로 돌아와 병합 커밋(--no-ff)을 남긴다.
    _git(repo_dir, ["checkout", "main"], env)
    _git(repo_dir, ["merge", "--no-ff", branch, "-m", "merge(c01): merge board bell card"], env)

    git_log = _git(repo_dir, ["log", "--oneline", "--graph", "--decorate", "--all"], env) + "\n"
    head_sha = _git(repo_dir, ["rev-parse", "--short", "HEAD"], env)
    return {
        "card_id": "c01",
        "branch": branch,
        "head_sha": head_sha,
        "card_md": final_card,
        "git_log": git_log,
        "blocked_findings": blocked_hits,
    }


def build_board_cards(git_summary):
    """업무 카드들을 대기·진행·검토 필요·완료 네 칸으로 정리한다."""
    sha = git_summary["head_sha"]
    cards = {
        "대기": [
            {
                "id": "c04",
                "title": "예약 깨우기 주기 점검 (대기 카드 확인)",
                "meta": "담당: 예약 깨우기 · 대기 중",
                "detail": "정해진 시각마다 대기 칸을 확인해 다음 작업을 깨운다",
            },
        ],
        "진행": [
            {
                "id": "c03",
                "title": "요약표 초안 정리 (격리 폴더 실행)",
                "meta": "브랜치: feat/c03-summary · 워커 B",
                "detail": "자기 worktree 폴더에서만 수정 중 (main 보호)",
            },
        ],
        "검토 필요": [
            {
                "id": "c02",
                "title": "영수증 검사 규칙 추가",
                "meta": "브랜치: feat/c02-receipt · 비밀 검사 통과",
                "detail": "실행 증거(exit 0) 첨부됨 — 매니저 AI 검토 대기",
            },
        ],
        "완료": [
            {
                "id": git_summary["card_id"],
                "title": "업무판 종 알림 배지 추가",
                "meta": "main 병합 ({}) · 종 알림 전달됨".format(sha),
                "detail": "가짜 키(FAKE-KEY) 차단 확인 후 깨끗한 커밋만 병합",
            },
            {
                "id": "c00",
                "title": "연습 저장소 초기 뼈대 만들기",
                "meta": "main 기준선 · 완료",
                "detail": "기본 파일과 테스트 준비 완료",
            },
        ],
    }
    return cards


def render_board_html(cards, git_summary, now_text=DEMO_DISPLAY_TIME):
    """외부 파일·네트워크 없이 열리는 흰 배경 한 장짜리 업무판 HTML을 만든다."""
    esc = html.escape
    blocked_list = ", ".join(hit for _, hit in git_summary["blocked_findings"])
    cols_html = []
    for col in COLUMNS:
        items = cards[col]
        card_blocks = []
        for item in items:
            card_blocks.append(
                '<div class="card">'
                '<div class="cid">{cid}</div>'
                '<div class="ctitle">{title}</div>'
                '<div class="cmeta">{meta}</div>'
                '<div class="cdetail">{detail}</div>'
                '</div>'.format(
                    cid=esc(item["id"]),
                    title=esc(item["title"]),
                    meta=esc(item["meta"]),
                    detail=esc(item["detail"]),
                )
            )
        cols_html.append(
            '<section class="col">'
            '<h2>{col} <span class="cnt">{cnt}</span></h2>'
            '{body}'
            '</section>'.format(
                col=esc(col),
                cnt=len(items),
                body="".join(card_blocks),
            )
        )

    return """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>내 도구 상자 업무판 (예시 화면 · 가상 데이터)</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px 24px; background: #ffffff; color: #1a1f2e;
    font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
    line-height: 1.45;
  }}
  .top {{
    display: flex; align-items: center; justify-content: space-between;
    flex-wrap: wrap; gap: 10px; margin-bottom: 12px;
    border-bottom: 1px solid #d7dde6; padding-bottom: 12px;
  }}
  h1 {{ font-size: 20px; margin: 0; }}
  .sub {{ font-size: 12.5px; color: #5b6472; margin: 2px 0 0; }}
  .badges {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .pill {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 5px 11px; border-radius: 999px; font-size: 12.5px; font-weight: 700;
    border: 1px solid #d7dde6; background: #f2f5f9; color: #1a1f2e;
  }}
  .pill.bell {{ background: #e8eefc; border-color: #1d4ed8; color: #1d4ed8; }}
  .pill.wake {{ background: #e6f4ee; border-color: #0e7a52; color: #0e7a52; }}
  .gate {{
    background: #fdf3e3; border: 1px solid #b45309; color: #7c4a03;
    border-radius: 8px; padding: 8px 12px; font-size: 12.5px; margin-bottom: 14px;
  }}
  .board {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
  .col {{
    background: #f6f8fb; border: 1px solid #d7dde6; border-radius: 10px;
    padding: 10px; min-height: 240px;
  }}
  .col h2 {{ font-size: 14.5px; margin: 0 0 8px; display: flex; justify-content: space-between; }}
  .cnt {{ color: #5b6472; font-weight: 700; }}
  .card {{
    background: #ffffff; border: 1px solid #d7dde6; border-radius: 8px;
    padding: 8px 10px; margin-bottom: 8px;
  }}
  .cid {{ font-size: 11.5px; font-weight: 800; color: #1d4ed8; }}
  .ctitle {{ font-size: 13.5px; font-weight: 700; margin: 2px 0; }}
  .cmeta {{ font-size: 11.5px; color: #0e7a52; font-weight: 600; }}
  .cdetail {{ font-size: 11.5px; color: #5b6472; margin-top: 3px; }}
  .foot {{
    margin-top: 12px; font-size: 12px; color: #5b6472;
    border-top: 1px solid #e2e8f0; padding-top: 8px;
  }}
</style>
</head>
<body>
  <header class="top">
    <div>
      <h1>내 도구 상자 업무판 <span style="font-size:12.5px;color:#5b6472;font-weight:600;">(예시 화면 · 가상 데이터)</span></h1>
      <p class="sub">갱신 시각: {now} · 마지막 병합: main ({sha}) · 브랜치: {branch}</p>
    </div>
    <div class="badges">
      <span class="pill bell">종 알림 1건: {card_id} 완료 · 운영자 확인 대기</span>
      <span class="pill wake">예약 깨우기: 대기 {waiting_cnt}건 감시 중</span>
    </div>
  </header>
  <div class="gate">
    <strong>비밀 검사 기록:</strong> <code>{blocked}</code> 포함 초안 차단 → 키 제거 뒤 깨끗한 커밋만 병합 완료
  </div>
  <main class="board">{columns}</main>
  <footer class="foot">
    예시 화면(가상 데이터): 임시 폴더의 연습용 git 저장소에서 실행한 결과이며 실제 계정·서버·업무 기록이 아닙니다.
  </footer>
</body>
</html>
""".format(
        now=esc(now_text),
        sha=esc(git_summary["head_sha"]),
        branch=esc(git_summary["branch"]),
        card_id=esc(git_summary["card_id"]),
        waiting_cnt=len(cards["대기"]),
        blocked=esc(blocked_list),
        columns="".join(cols_html),
    )


def run_demo(out_dir=OUT_DIR):
    """전체 작은 버전을 실행해 card.md, git-log.txt, board.html을 만든다."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp_dir:
        git_summary = run_git_workflow(Path(tmp_dir) / "demo-repo")
    cards = build_board_cards(git_summary)
    board_html = render_board_html(cards, git_summary)

    (out_dir / "card.md").write_text(git_summary["card_md"], encoding="utf-8")
    (out_dir / "git-log.txt").write_text(git_summary["git_log"], encoding="utf-8")
    (out_dir / "board.html").write_text(board_html, encoding="utf-8")
    return {
        "git_summary": git_summary,
        "cards": cards,
        "out_dir": out_dir,
    }


def main():
    result = run_demo(OUT_DIR)
    cards = result["cards"]
    summary = " · ".join("{} {}".format(col, len(cards[col])) for col in COLUMNS)
    blocked = ", ".join(hit for _, hit in result["git_summary"]["blocked_findings"])
    print("임시 git 저장소에서 카드 작성 -> 브랜치 -> 병합 완료 ({})".format(result["git_summary"]["head_sha"]))
    print("비밀 검사 차단: {} (커밋 전 차단)".format(blocked))
    print("업무판을 만들었습니다: topics/my-toolbox/out/board.html")
    print("칸별 카드 수: {}".format(summary))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
