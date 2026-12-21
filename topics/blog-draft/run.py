"""블로그 초안 작은 버전: 원문 재료 -> 사실 검증 -> 초안 본문 + 미리보기 이미지.

data/source.txt(원문 재료)의 숫자를 뽑아 두고, data/draft-candidates.txt의 초안 문장을
한 문장씩 검증합니다. 원문에 없는 숫자가 들어간 문장은 이유를 출력하며 기각하고,
통과한 문장만 블로그 초안(out/blog-draft.md)과 미리보기 이미지(out/preview.png)로 모읍니다.
표준 라이브러리 + Pillow. 실제 LLM 호출은 하지 않습니다.

실행 (저장소 맨 위에서): python3 topics/blog-draft/run.py
출력: topics/blog-draft/out/ 안의 source-facts.json, fact-check.json, blog-draft.md, preview.png
"""

import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
SOURCE_FILE = BASE / "data" / "source.txt"
DRAFT_FILE = BASE / "data" / "draft-candidates.txt"
OUT_DIR = BASE / "out"
FACTS_FILE = OUT_DIR / "source-facts.json"
CHECK_FILE = OUT_DIR / "fact-check.json"
DRAFT_MD_FILE = OUT_DIR / "blog-draft.md"
PREVIEW_FILE = OUT_DIR / "preview.png"

FACTS_RE = re.compile(r"(\d[\d,]*)(억|만|천|명|권|시|대|개|원|일|곳|층)")
NUMBER_RE = re.compile(r"\d[\d,]*")
TITLE = "동네 서점이 문을 열었습니다"

FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # macOS 기본 한글 글꼴
    "C:/Windows/Fonts/malgun.ttf",                 # Windows 맑은 고딕
]


def fact_digits(fact):
    """'620권' 같은 사실 문자열에서 맨 앞의 숫자 부분만 떼어 낸다."""
    match = re.match(r"\d+", fact)
    return match.group(0) if match else ""


def format_fact(fact):
    digits, unit = fact_digits(fact), fact[len(fact_digits(fact)):]
    return "{:,}".format(int(digits)) + unit


def find_font():
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def load_source(source_file=SOURCE_FILE):
    """원문 재료를 읽는다."""
    return source_file.read_text(encoding="utf-8")


def load_candidates(draft_file=DRAFT_FILE):
    """초안 후보 문장을 읽는다. 주석(#, 검증 대상 아님)과 빈 줄은 건너뛴다."""
    sentences = []
    for line in draft_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            sentences.append(line)
    if not sentences:
        raise ValueError("초안 후보 문장이 없습니다: {}".format(draft_file))
    return sentences


def extract_source_facts(source_text):
    """원문에서 숫자+단위 사실을 {사실: [출처]} 형태로 뽑는다."""
    facts = {}
    for value, unit in FACTS_RE.findall(source_text):
        if not unit:
            continue
        fact = value.replace(",", "") + unit
        facts.setdefault(fact, ["source.txt"])
    return facts


def check_sentence(sentence, facts):
    """한 문장의 모든 숫자가 원문 사실 안에 있는지 검사한다.

    통과하면 None, 원문에 없는 숫자가 있으면 기각 사유 문자열을 돌려준다.
    """
    known = {fact_digits(fact) for fact in facts}
    unknown = []
    for token in NUMBER_RE.findall(sentence):
        if token.replace(",", "") not in known:
            unknown.append(token)
    if unknown:
        return "원문에 없는 숫자: {} (원문의 숫자: {})".format(
            ", ".join(unknown), ", ".join(format_fact(f) for f in sorted(facts)))
    return None


def build_markdown(title, sentences):
    """통과한 문장으로 블로그 초안 마크다운을 만든다."""
    lines = ["# {}".format(title), ""]
    lines.extend(sentences)
    lines.extend(["", "<!-- 이 초안은 발행 전 사람이 확인합니다. -->", ""])
    return "\n".join(lines)


def render_preview(title, out_path, font_path):
    """블로그 대표 이미지(미리보기)를 그린다. 1200x630."""
    width, height = 1200, 630
    image = Image.new("RGB", (width, height), "#F4EFE6")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, height - 90, width, height], fill="#2F5D50")
    font = ImageFont.truetype(font_path, 64)
    sub_font = ImageFont.truetype(font_path, 34)
    title_width = draw.textlength(title, font=font)
    draw.text(((width - title_width) / 2, height / 2 - 80), title, font=font, fill="#2B2B2B")
    subtitle = "동네 소식 블로그 초안 — 원문 검증 통과 문장만 사용"
    sub_width = draw.textlength(subtitle, font=sub_font)
    draw.text(((width - sub_width) / 2, height / 2 + 30), subtitle, font=sub_font, fill="#6B6B6B")
    image.save(out_path)


def main():
    font_path = find_font()
    if font_path is None:
        print("한글 글꼴을 찾지 못했습니다. AppleSDGothicNeo/malgun 글꼴이 필요합니다.")
        return 1
    source_text = load_source()
    facts = extract_source_facts(source_text)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FACTS_FILE.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    print("원문 재료: 숫자 사실 {}개 -> {}".format(len(facts), FACTS_FILE))
    print("  - " + ", ".join(format_fact(f) for f in sorted(facts)))

    sentences = load_candidates()
    accepted = []
    rejected = []
    for sentence in sentences:
        reason = check_sentence(sentence, facts)
        if reason is None:
            print("통과: {}".format(sentence))
            accepted.append(sentence)
        else:
            print("기각: {} -> {}".format(sentence, reason))
            rejected.append({"sentence": sentence, "reason": reason})

    CHECK_FILE.write_text(json.dumps(
        {"accepted": accepted, "rejected": rejected}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("검증 결과: 통과 {}문장, 기각 {}문장 -> {}".format(len(accepted), len(rejected), CHECK_FILE))

    DRAFT_MD_FILE.write_text(build_markdown(TITLE, accepted), encoding="utf-8")
    print("블로그 초안: {} -> {}".format(TITLE, DRAFT_MD_FILE))
    render_preview(TITLE, PREVIEW_FILE, font_path)
    print("미리보기 이미지: {} (1200x630)".format(PREVIEW_FILE))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
