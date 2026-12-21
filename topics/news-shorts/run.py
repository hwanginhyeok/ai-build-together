"""뉴스 쇼츠 작은 버전: 기사 수집 -> 숫자 교차검증 -> 대본 -> 자막 카드 -> (선택)음성 -> 영상 초안.

data/articles/의 기사 텍스트에서 두 곳 이상 기사에 공통으로 나오는 숫자만 "확인된 사실"로 뽑고,
대본의 모든 숫자가 그 사실 안에 있는지 검증(게이트)한 뒤 세로 자막 영상 초안을 만듭니다.
표준 라이브러리 + Pillow + ffmpeg. 음성은 환경변수를 넣었을 때만 붙입니다.

실행 (저장소 맨 위에서): python3 topics/news-shorts/run.py
출력: topics/news-shorts/out/ 안의 facts.json, script.txt, news-short.mp4
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
ARTICLE_DIR = BASE / "data" / "articles"
OUT_DIR = BASE / "out"
FACTS_FILE = OUT_DIR / "facts.json"
SCRIPT_FILE = OUT_DIR / "script.txt"
OUTPUT_FILE = OUT_DIR / "news-short.mp4"

WIDTH, HEIGHT = 1080, 1920   # 세로 쇼츠 표준 해상도 (9:16)
SAFE_TOP, SAFE_BOTTOM = 285, 285  # 4:5 피드 미리보기에 잘리지 않는 상하 여백 (1080*(16-12.5)/16 계산값)
SECONDS_PER_LINE = 3.0       # 음성이 없을 때 장면 하나의 길이
MAX_FACT_LINES = 3           # 대본에 넣을 확인된 사실 개수
FONT_SIZE = 76
MARGIN = 140                 # 화면 양옆 여백

COUNT_WORDS = {2: "두", 3: "세", 4: "네", 5: "다섯"}

# 숫자 + 바로 붙은 한글 단위(명·일·억 등)만 사실 후보로 삼는다. 단위 없는 숫자는 비교에서 뺀다.
FACT_RE = re.compile(r"(\d[\d,]*)(억|만|천|명|일|곳|개|원|월|회|대)")
NUMBER_RE = re.compile(r"\d[\d,]*")

FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # macOS 기본 한글 글꼴
    "C:/Windows/Fonts/malgun.ttf",                 # Windows 맑은 고딕
]


def digits_of(token):
    """'12,000'처럼 쉼표가 섞인 숫자 표기를 비교용 숫자 문자열로 바꾼다."""
    return token.replace(",", "")


def fact_digits(fact):
    """'12,000명' 같은 사실 문자열에서 맨 앞의 숫자 부분만 떼어 낸다."""
    match = re.match(r"\d+", fact)
    return match.group(0) if match else ""


def format_fact(fact):
    """'12000명' -> '12,000명'처럼 세 자리마다 쉼표를 넣어 화면용으로 꾸민다."""
    digits, unit = fact_digits(fact), fact[len(fact_digits(fact)):]
    return "{:,}".format(int(digits)) + unit


def particle_ro(noun):
    """'9일'->'9일로', '12,000명'->'12,000명으로'처럼 조사 로/으로를 자동으로 붙인다."""
    code = ord(noun[-1])
    jong = (code - 0xAC00) % 28 if 0xAC00 <= code <= 0xD7A3 else 0
    if jong in (0, 8):  # 받침이 없거나 ㄹ 받침이면 '로'
        return noun + "로"
    return noun + "으로"


def find_font():
    """한글을 그릴 수 있는 글꼴 파일 경로를 찾는다. 없으면 None."""
    env_font = os.environ.get("NEWSHORTS_FONT")
    if env_font and Path(env_font).exists():
        return env_font
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def collect_articles(article_dir=ARTICLE_DIR):
    """기사 폴더의 txt 파일을 {파일명: 본문}으로 읽어 들인다(수집 단계)."""
    texts = {}
    for path in sorted(article_dir.glob("*.txt")):
        texts[path.name] = path.read_text(encoding="utf-8")
    if len(texts) < 2:
        raise ValueError("기사 텍스트가 2개 이상 필요합니다: {}".format(article_dir))
    return texts


def extract_facts(texts):
    """두 곳 이상의 기사에 공통으로 나오는 숫자+단위만 확인된 사실로 뽑는다(교차검증 단계).

    돌려주는 값: {사실 문자열: [출처 파일명, ...]}
    """
    seen_in = {}
    for name, text in texts.items():
        file_facts = set()
        for value, unit in FACT_RE.findall(text):
            if not unit:
                continue
            file_facts.add(digits_of(value) + unit)
        for fact in file_facts:
            seen_in.setdefault(fact, []).append(name)
    return {fact: files for fact, files in seen_in.items() if len(files) >= 2}


def build_script(facts):
    """확인된 사실만으로 5줄 대본을 만든다(대본 단계). 문장 안에 임의 숫자를 쓰지 않는다."""
    top = sorted(facts.items(), key=lambda item: (-len(item[1]), item[0]))[:MAX_FACT_LINES]
    ordinals = ["첫째", "둘째", "셋째", "넷째", "다섯째"]
    lines = ["오늘 확인한 뉴스 숫자, 세 가지만 봅시다."]
    for i, (fact, files) in enumerate(top):
        lines.append("{}, {} 곳의 기사가 {} 일치합니다.".format(
            ordinals[i], COUNT_WORDS[len(files)], particle_ro(format_fact(fact))))
    lines.append("확인 안 된 숫자는 대본에 넣지 않습니다.")
    return lines


def verify_script(lines, facts):
    """대본 검증 게이트: 대본의 모든 숫자가 확인된 사실 안에 있는지 검사한다."""
    known = {fact_digits(fact) for fact in facts}
    for line in lines:
        for token in NUMBER_RE.findall(line):
            if digits_of(token) not in known:
                raise ValueError("대본에 확인되지 않은 숫자가 있습니다: '{}' -> {}".format(token, line))
    return True


def wrap_text(draw, text, font, max_width):
    """그림 폭에 맞게 문장을 여러 줄로 나눈다."""
    lines = []
    current = ""
    for word in text.split(" "):
        candidate = word if not current else current + " " + word
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
            continue
        if current:
            lines.append(current)
        while draw.textlength(word, font=font) > max_width:
            cut = len(word)
            while cut > 1 and draw.textlength(word[:cut], font=font) > max_width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        current = word
    if current:
        lines.append(current)
    return lines


def render_caption(text, out_path, font_path):
    """문장 하나를 안전 영역 안에 놓인 1080x1920 자막 카드로 그린다."""
    image = Image.new("RGB", (WIDTH, HEIGHT), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(font_path, FONT_SIZE)
    lines = wrap_text(draw, text, font, WIDTH - MARGIN)
    line_height = FONT_SIZE + 40
    # 안전 영역(상하 SAFE_TOP/SAFE_BOTTOM 안쪽) 중앙에 문단을 놓는다.
    safe_top, safe_bottom = SAFE_TOP, HEIGHT - SAFE_BOTTOM
    y = (safe_top + safe_bottom - line_height * len(lines)) // 2
    for line in lines:
        text_width = draw.textlength(line, font=font)
        draw.text(((WIDTH - text_width) / 2, y), line, font=font, fill="#1A1F2E")
        y += line_height
    image.save(out_path)


def build_images(lines, font_path):
    """문장마다 자막 카드를 만들고 파일 경로 리스트를 돌려준다(카드 단계)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, line in enumerate(lines, start=1):
        out = OUT_DIR / "card-{:02d}.png".format(i)
        render_caption(line, out, font_path)
        paths.append(out)
    return paths


def make_narration(lines):
    """NEWSHORTS_TTS=edge일 때만: 무료 TTS(edge-tts)로 줄마다 mp3를 만든다. 아니면 None.

    실패하면 음성 없이 진행하기 위해 None을 돌려준다.
    """
    if os.environ.get("NEWSHORTS_TTS") != "edge":
        print("음성: 건너뜀 (NEWSHORTS_TTS=edge NEWSHORTS_TTS_VOICE=이름 으로 넣을 수 있습니다)")
        return None
    voice = os.environ.get("NEWSHORTS_TTS_VOICE", "")
    if not voice:
        print("음성: NEWSHORTS_TTS_VOICE에 음성 이름이 없어 건너뜁니다.")
        return None
    try:
        import edge_tts
    except ImportError:
        print("음성: edge-tts가 없어 건너뜁니다. 설치: python3 -m pip install edge-tts")
        return None
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    async def save_one(text, out_path):
        await edge_tts.Communicate(text, voice).save(str(out_path))

    loop = asyncio.new_event_loop()
    try:
        paths = []
        for i, line in enumerate(lines, start=1):
            out = OUT_DIR / "voice-{:02d}.mp3".format(i)
            loop.run_until_complete(save_one(line, out))
            paths.append(out)
        print("음성: {}개 파일 완성".format(len(paths)))
        return paths
    except Exception as error:
        print("음성: 생성에 실패해 음성 없이 진행합니다 ({})".format(error))
        return None
    finally:
        loop.close()


def audio_duration(path):
    """ffprobe로 오디오 파일 길이(초)를 읽는다."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def scene_durations(lines, audio_paths):
    """장면별 길이: 음성이 있으면 음성 길이, 없으면 고정 3초."""
    if audio_paths is None:
        return [SECONDS_PER_LINE] * len(lines)
    return [audio_duration(p) for p in audio_paths]


def run_ffmpeg(image_paths, durations, audio_paths=None):
    """자막 카드들을 ffmpeg로 이어 붙여 mp4 하나로 만든다(영상 초안 단계)."""
    list_file = OUT_DIR / "cards.txt"
    entries = []
    for path, seconds in zip(image_paths, durations):
        entries.append("file '{}'".format(path.resolve()))
        entries.append("duration {}".format(seconds))
    list_file.write_text("\n".join(entries) + "\n", encoding="utf-8")

    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
               "-f", "concat", "-safe", "0", "-i", str(list_file)]
    if audio_paths:
        audio_list = OUT_DIR / "voices.txt"
        audio_list.write_text("\n".join("file '{}'".format(p.resolve()) for p in audio_paths) + "\n",
                              encoding="utf-8")
        command += ["-i", str(audio_list)]
    command += ["-vf", "fps=30,format=yuv420p", "-c:v", "libx264"]
    if audio_paths:
        command += ["-c:a", "aac", "-shortest"]
    command.append(str(OUTPUT_FILE))
    subprocess.run(command, check=True)


def main():
    if shutil.which("ffmpeg") is None:
        print("ffmpeg가 필요합니다. macOS: brew install ffmpeg")
        return 1
    font_path = find_font()
    if font_path is None:
        print("한글 글꼴을 찾지 못했습니다. NEWSHORTS_FONT 환경변수에 글꼴 파일 경로를 지정해 주세요.")
        return 1

    texts = collect_articles()
    print("수집: 기사 {}개 ({})".format(len(texts), ", ".join(sorted(texts))))

    facts = extract_facts(texts)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FACTS_FILE.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    print("교차검증: 두 곳 이상 일치한 숫자 {}개 -> {}".format(len(facts), FACTS_FILE))
    for fact, files in sorted(facts.items(), key=lambda item: -len(item[1])):
        print("  - {} ({}곳: {})".format(format_fact(fact), len(files), ", ".join(files)))

    lines = build_script(facts)
    SCRIPT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("대본: {}줄 -> {}".format(len(lines), SCRIPT_FILE))
    verify_script(lines, facts)
    print("대본 게이트: 모든 숫자가 확인된 사실과 일치합니다.")

    image_paths = build_images(lines, font_path)
    print("카드: {}장 완성 ({}x{}, 안전 영역 상하 {}px) ".format(
        len(image_paths), WIDTH, HEIGHT, SAFE_TOP))

    audio_paths = make_narration(lines)
    durations = scene_durations(lines, audio_paths)
    run_ffmpeg(image_paths, durations, audio_paths)
    print("영상 초안 완성: {} ({}장면, 총 {:.1f}초)".format(OUTPUT_FILE, len(lines), sum(durations)))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
