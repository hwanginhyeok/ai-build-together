"""대본(script/script.txt) -> 자막 이미지 -> 세로 9:16 쇼츠 영상(output/shorts.mp4).

필요: 파이썬 3+, Pillow(pip install -r requirements.txt), ffmpeg(시스템에 설치).
실행: python3 make_video.py
선택: SHORTS_TTS=edge 로 실행하면 무료 TTS(edge-tts)로 음성을 붙입니다.
"""

import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
SCRIPT_FILE = BASE / "script" / "script.txt"
BUILD_DIR = BASE / "build"
OUTPUT_FILE = BASE / "output" / "shorts.mp4"

WIDTH, HEIGHT = 1080, 1920   # 세로 쇼츠 표준 해상도 (9:16)
SECONDS_PER_LINE = 3.0       # 음성이 없을 때 장면 하나의 길이
FONT_SIZE = 72
MARGIN = 160                 # 화면 양옆 여백

FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # macOS 기본 한글 글꼴
    "C:/Windows/Fonts/malgun.ttf",                 # Windows 맑은 고딕
]


def find_font():
    """한글을 그릴 수 있는 글꼴 파일 경로를 찾는다. 없으면 None."""
    env_font = os.environ.get("SHORTS_FONT")
    if env_font and Path(env_font).exists():
        return env_font
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def read_lines(script_file=SCRIPT_FILE):
    """대본 파일에서 빈 줄을 빼고 문장 리스트를 만든다. 한 줄 = 한 장면."""
    return [line.strip() for line in script_file.read_text(encoding="utf-8").splitlines()
            if line.strip()]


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
        # 단어 하나가 폭보다 길면 글자 단위로 쪼갠다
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
    """문장 하나를 1080x1920 자막 이미지로 그린다."""
    image = Image.new("RGB", (WIDTH, HEIGHT), "#111827")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(font_path, FONT_SIZE)
    lines = wrap_text(draw, text, font, WIDTH - MARGIN)
    line_height = FONT_SIZE + 40
    total_height = line_height * len(lines)
    y = (HEIGHT - total_height) // 2
    for line in lines:
        text_width = draw.textlength(line, font=font)
        draw.text(((WIDTH - text_width) / 2, y), line, font=font, fill="#F9FAFB")
        y += line_height
    image.save(out_path)


def build_images(lines, font_path, build_dir=BUILD_DIR):
    """문장마다 자막 이미지를 만들고, 파일 경로 리스트를 돌려준다."""
    build_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, line in enumerate(lines, start=1):
        out = build_dir / "line-{:02d}.png".format(i)
        render_caption(line, out, font_path)
        paths.append(out)
    return paths


def make_narration(lines, build_dir=BUILD_DIR):
    """SHORTS_TTS=edge일 때만: 무료 TTS(edge-tts)로 줄마다 mp3를 만든다. 아니면 None.

    실패하면 음성 없이 진행하기 위해 None을 돌려준다.
    """
    if os.environ.get("SHORTS_TTS") != "edge":
        return None
    voice = os.environ.get("SHORTS_TTS_VOICE", "")
    if not voice:
        print("SHORTS_TTS_VOICE 에 음성 이름을 지정하세요. (목록: edge-tts --list-voices)")
        return None
    try:
        import edge_tts
    except ImportError:
        print("edge-tts가 없습니다. 설치: python3 -m pip install edge-tts")
        return None
    build_dir.mkdir(parents=True, exist_ok=True)

    async def save_one(text, out_path):
        await edge_tts.Communicate(text, voice).save(str(out_path))

    loop = asyncio.new_event_loop()
    try:
        paths = []
        for i, line in enumerate(lines, start=1):
            out = build_dir / "line-{:02d}.mp3".format(i)
            loop.run_until_complete(save_one(line, out))
            paths.append(out)
        return paths
    except Exception as error:
        print("음성 생성에 실패해 음성 없이 진행합니다: {}".format(error))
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
    """자막 이미지들을 ffmpeg로 이어 붙여 mp4 하나를 만든다."""
    # concat 목록 파일. fps=30 필터가 마지막 장면 길이까지 맞춰 주므로 반복 항목은 넣지 않습니다.
    list_file = BUILD_DIR / "images.txt"
    entries = []
    for path, seconds in zip(image_paths, durations):
        entries.append("file '{}'".format(path.resolve()))
        entries.append("duration {}".format(seconds))
    list_file.write_text("\n".join(entries) + "\n", encoding="utf-8")

    command = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file)]
    if audio_paths:
        audio_list = BUILD_DIR / "audio.txt"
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
        print("ffmpeg가 필요합니다. macOS: brew install ffmpeg / Windows: winget install ffmpeg")
        return 1
    if not SCRIPT_FILE.exists():
        print("script/script.txt 파일에 대본을 한 줄씩 적어주세요.")
        return 1
    lines = read_lines()
    if not lines:
        print("script/script.txt가 비어 있습니다. 한 줄에 장면 하나입니다.")
        return 1
    font_path = find_font()
    if font_path is None:
        print("한글 글꼴을 찾지 못했습니다. SHORTS_FONT 환경변수에 글꼴 파일 경로를 지정해 주세요.")
        return 1
    print("글꼴: {}".format(font_path))
    image_paths = build_images(lines, font_path)
    print("자막 이미지 {}장 완성".format(len(image_paths)))
    audio_paths = make_narration(lines)
    durations = scene_durations(lines, audio_paths)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(image_paths, durations, audio_paths)
    print("영상 완성: {} ({}장면, 총 {:.1f}초, {}x{})".format(
        OUTPUT_FILE, len(lines), sum(durations), WIDTH, HEIGHT))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
