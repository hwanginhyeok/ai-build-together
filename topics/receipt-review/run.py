"""영수증 리뷰 초안 작은 버전: 영수증 텍스트 + 사진 목록 -> 메뉴·사진 1:1 매칭 -> 초안 -> 저장 전 검사.

실제 블로그·업로드와는 연결되지 않는 모의 실행입니다. 영수증과 사진 목록은 전부 지어낸 값이며,
"이웃 방문·댓글 자동화" 같은 발행 자동화 기능은 이 주제에 포함되지 않습니다.

실행(저장소 맨 위에서): python3 topics/receipt-review/run.py
"""

import csv
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
RECEIPT_FILE = BASE / "data" / "receipt.txt"
PHOTO_FILE = BASE / "data" / "photos.csv"
OUT_DIR = BASE / "out"
DRAFT_FILE = OUT_DIR / "review_draft.md"
CHECKLIST_FILE = OUT_DIR / "checklist.md"


def load_receipt(receipt_file=RECEIPT_FILE):
    """영수증 텍스트를 읽어 상호, 메뉴 줄(이름·가격), 합계로 나눈다.

    메뉴·합계는 '----' 구분선 사이(품목 구간)에서만 읽는다 — 날짜·테이블 번호처럼
    숫자로 끝나는 다른 줄을 메뉴로 잘못 읽는 일을 막는다.
    """
    store = ""
    total = None
    menus = []
    price_pattern = re.compile(r"^(.*?)\s{1,}([\d,]+)$")
    in_items = False
    for raw_line in receipt_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("-"):
            in_items = not in_items
            continue
        if not line:
            continue
        if not in_items:
            store = store or line
            continue
        match = price_pattern.match(line)
        if not match:
            continue
        name, price = match.group(1).strip(), int(match.group(2).replace(",", ""))
        if name == "합계":
            total = price
        else:
            menus.append({"name": name, "price": price})
    return {"store": store, "menus": menus, "total": total}


def load_photos(photo_file=PHOTO_FILE):
    """사진 목록 CSV(photo_no, role, memo)를 읽어 사진 번호 순으로 돌려준다."""
    photos = []
    with photo_file.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            photos.append({"no": int(row["photo_no"]), "role": row["role"],
                           "memo": row["memo"].strip()})
    photos.sort(key=lambda p: p["no"])
    return photos


def norm(text):
    """이름 비교용 정규화: 공백 제거, 소문자화."""
    return re.sub(r"\s+", "", text).lower()


def match_menus(menus, photos):
    """영수증 메뉴와 'menu' 역할 사진을 1:1로 이어준다(사진 하나는 한 메뉴에만).

    규칙: 사진 메모가 메뉴 이름을 담고 있으면 연결. 못 찾으면 (메뉴, 없음)으로 남겨
    저장 전 검사에서 잡히게 한다.
    """
    unused = [p for p in photos if p["role"] == "menu"]
    matches = []
    for menu in menus:
        found = None
        for photo in unused:
            if norm(menu["name"]) in norm(photo["memo"]) or norm(photo["memo"]) in norm(menu["name"]):
                found = photo
                break
        if found is not None:
            unused.remove(found)
        matches.append({"menu": menu, "photo": found})
    return matches, unused


def render_draft(store, matches, total, photos):
    """블로그 리뷰 초안(뼈대)을 마크다운으로 만든다. 문장은 사람이 다듬을 자리를 표시한다."""
    lines = [
        "# {} 방문 후기 초안 (프로그램이 만든 뼈대)".format(store),
        "",
        "> 아래 문장은 저장 전에 사람이 다듬습니다. 사진 번호는 실제 사진 목록과 1:1로 연결됩니다.",
        "",
        "| 사진 | 메뉴 | 가격 | 초안 한 줄평(사람이 다듬을 것) |",
        "| --- | --- | --- | --- |",
    ]
    for m in matches:
        photo_label = "사진 {}번".format(m["photo"]["no"]) if m["photo"] else "**사진 없음**"
        lines.append("| {} | {} | {:,}원 | (여기에 먹은 느낌 한 줄) |".format(
            photo_label, m["menu"]["name"], m["menu"]["price"]))
    lines += [
        "",
        "합계: {:,}원".format(total if total is not None else 0),
    ]
    cover = next((p for p in photos if p["role"] == "cover"), None)
    receipt_photo = next((p for p in photos if p["role"] == "receipt"), None)
    if cover:
        lines += ["", "대표 사진: {}번 ({} — 메뉴 사진과 다른 역할)".format(cover["no"], cover["memo"])]
    if receipt_photo:
        lines += ["영수증 사진: {}번 (가격 검증용)".format(receipt_photo["no"])]
    return "\n".join(lines) + "\n"


def check(store, matches, unused_photos, total, photos, draft_text):
    """저장 전 검사: 1:1 연결, 남은 메뉴 사진, 합계 일치, 사진 번호 유효."""
    results = []
    unmatched = [m["menu"]["name"] for m in matches if m["photo"] is None]
    results.append(("메뉴-사진 1:1 연결",
                    not unmatched,
                    "메뉴 {}건 모두 연결".format(len(matches)) if not unmatched
                    else "연결 안 된 메뉴: " + ", ".join(unmatched)))
    results.append(("메뉴 역할 사진 남는 것 없음",
                    not unused_photos,
                    "모두 연결됨" if not unused_photos else
                    "연결 안 된 사진: " + ", ".join(str(p["no"]) for p in unused_photos)))
    menu_sum = sum(m["menu"]["price"] for m in matches)
    results.append(("영수증 합계 = 메뉴 합",
                    total is not None and total == menu_sum,
                    "{:,}원 = {:,}원".format(total or 0, menu_sum)))
    used_nos = [str(p["no"]) for p in photos]
    bad = [n for n in re.findall(r"사진 (\d+)번", draft_text) if n not in used_nos]
    results.append(("초안의 사진 번호가 목록에 있음",
                    not bad,
                    "모두 유효" if not bad else "목록에 없는 번호: " + ", ".join(bad)))
    passed = all(ok for _, ok, _ in results)
    return results, passed


def render_checklist(store, results, passed):
    lines = ["# 저장 전 검사 목록 — {}".format(store), ""]
    for name, ok, detail in results:
        lines.append("- [{}] {} — {}".format("x" if ok else " ", name, detail))
    lines += ["", "**결과: {}**".format("통과 — 저장 가능" if passed else "중단 — 위 항목을 고친 뒤 저장")]
    return "\n".join(lines) + "\n"


def main():
    if not RECEIPT_FILE.exists() or not PHOTO_FILE.exists():
        print("입력 파일이 없습니다: {} / {}".format(RECEIPT_FILE, PHOTO_FILE))
        return 1
    receipt = load_receipt()
    photos = load_photos()
    matches, unused = match_menus(receipt["menus"], photos)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    draft = render_draft(receipt["store"], matches, receipt["total"], photos)
    DRAFT_FILE.write_text(draft, encoding="utf-8")
    results, passed = check(receipt["store"], matches, unused, receipt["total"], photos, draft)
    CHECKLIST_FILE.write_text(render_checklist(receipt["store"], results, passed), encoding="utf-8")
    print("메뉴 {}건 중 사진 연결 {}건 -> {}".format(
        len(receipt["menus"]), sum(1 for m in matches if m["photo"]), DRAFT_FILE))
    print("저장 전 검사: {} -> {}".format("통과" if passed else "중단", CHECKLIST_FILE))
    return 0 if passed else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
