"""인터뷰 클립 작은 버전: 긴 영상을 문장 단위로 잘라 세로 클립 + 안전 영역 자막.

ffmpeg로 만든 샘플 긴 영상(테스트 패턴 + 소리)을 SRT 자막의 문장 시각에 맞춰 잘라
1080x1920 세로 클립으로 만들고, 자막을 피드 잘림 안전 영역(상하 285px 안쪽)에 넣어 굽습니다.
표준 라이브러리 + ffmpeg.

실행 (저장소 맨 위에서): python3 topics/interview-clip/run.py
출력: topics/interview-clip/out/ 안의 source.mp4, clips/clip-01.mp4 ...
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
SRT_FILE = BASE / "data" / "interview.srt"
OUT_DIR = BASE / "out"
SOURCE_FILE = OUT_DIR / "source.mp4"
CLIP_DIR = OUT_DIR / "clips"

WIDTH, HEIGHT = 1080, 1920        # 세로 클립 표준 해상도 (9:16)
SAFE_TOP, SAFE_BOTTOM = 285, 285  # 4:5 피드 미리보기 계산값: 1080*(16-12.5)/16 = 285px
SOURCE_SECONDS = 8                # 샘플 긴 영상 길이
SUB_FONT_SIZE = 50
SUB_Y = 1290                      # 자막 위쪽 y. 285..1635(안전 영역) 안에 있어야 한다.

FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # macOS 기본 한글 글꼴
    "C:/Windows/Fonts/malgun.ttf",                 # Windows 맑은 고딕
]

SRT_TIME_RE = re.compile(
    r"(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)")


def find_font():
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def parse_srt(text):
    """SRT를 읽어 [{start, end, text}] 초 단위 목록으로 바꾼다."""
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) < 2:
            continue
        match = SRT_TIME_RE.search(lines[1])
        if match is None:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = (int(g) for g in match.groups())
        start = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000
        end = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000
        cue_text = " ".join(lines[2:])
        if cue_text and end > start:
            cues.append({"start": start, "end": end, "text": cue_text})
    if not cues:
        raise ValueError("SRT에서 문장을 찾지 못했습니다")
    return cues


def assert_inside_safe_zone(cues):
    """자막이 안전 영역(상단 SAFE_TOP ~ 하단 HEIGHT-SAFE_BOTTOM) 안에 들어오는지 검사한다."""
    safe_top, safe_bottom = SAFE_TOP, HEIGHT - SAFE_BOTTOM
    sub_bottom = SUB_Y + SUB_FONT_SIZE
    if not (safe_top <= SUB_Y and sub_bottom <= safe_bottom):
        raise ValueError("자막 위치가 안전 영역을 벗어났습니다: y {}..{} (안전 영역 {}..{})".format(
            SUB_Y, sub_bottom, safe_top, safe_bottom))
    for cue in cues:
        if cue["end"] > SOURCE_SECONDS:
            raise ValueError("자막 시각이 샘플 영상 길이({}초)를 넘습니다: {}".format(
                SOURCE_SECONDS, cue["text"]))


def make_source_video(out_path=SOURCE_FILE):
    """테스트 패턴 + 소리로 샘플 긴 영상을 만든다(실제로는 공개 소스 영상이 여기에 옵니다)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30:duration={}".format(SOURCE_SECONDS),
         "-f", "lavfi", "-i", "sine=frequency=440:duration={}".format(SOURCE_SECONDS),
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", str(out_path)],
        check=True)


def render_subtitle_overlay(text, out_path, font_path):
    """문장 하나를 1080x1920 투명 자막 레이어로 그린다(글자는 안전 영역 안에 놓는다)."""
    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(font_path, SUB_FONT_SIZE)
    text_width = draw.textlength(text, font=font)
    draw.text(((WIDTH - text_width) / 2, SUB_Y), text, font=font,
              fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    image.save(out_path)


def cut_clip(cue, index, font_path):
    """문장 하나를 잘라 1080x1920 클립으로 만들고 안전 영역 안에 자막을 굽는다."""
    duration = cue["end"] - cue["start"]
    overlay_path = OUT_DIR / "subtitle-{:02d}.png".format(index)
    render_subtitle_overlay(cue["text"], overlay_path, font_path)
    out_path = CLIP_DIR / "clip-{:02d}.mp4".format(index)
    # 가로 원본을 세로 프레임으로: 높이를 1920으로 맞춰 늘린 뒤 가로 중앙 1080만 남기고
    # 그 위에 자막 레이어를 얹는다.
    filter_graph = ("[0:v]scale=-2:1920,crop={}:{}[bg];[bg][1:v]overlay=0:0".format(WIDTH, HEIGHT))
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-ss", "{:.3f}".format(cue["start"]), "-t", "{:.3f}".format(duration),
         "-i", str(SOURCE_FILE),
         "-i", str(overlay_path),
         "-filter_complex", filter_graph,
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
         str(out_path)],
        check=True)
    return out_path, duration


def main():
    if shutil.which("ffmpeg") is None:
        print("ffmpeg가 필요합니다. macOS: brew install ffmpeg")
        return 1
    font_path = find_font()
    if font_path is None:
        print("한글 글꼴을 찾지 못했습니다. AppleSDGothicNeo/malgun 글꼴이 필요합니다.")
        return 1
    cues = parse_srt(SRT_FILE.read_text(encoding="utf-8"))
    assert_inside_safe_zone(cues)
    print("SRT: 문장 {}개, 안전 영역 상하 {}px, 자막 y={} ({}px 글꼴)".format(
        len(cues), SAFE_TOP, SUB_Y, SUB_FONT_SIZE))

    make_source_video()
    print("샘플 긴 영상: {} ({}x{}, {}초, 테스트 패턴 + 소리)".format(
        SOURCE_FILE, 1920, 1080, SOURCE_SECONDS))

    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    total = 0.0
    for i, cue in enumerate(cues, start=1):
        out_path, duration = cut_clip(cue, i, font_path)
        total += duration
        print("클립 {:02d}: {:.1f}~{:.1f}초, {:.1f}초, \"{}\" -> {}".format(
            i, cue["start"], cue["end"], duration, cue["text"], out_path))
    print("완성: 클립 {}개, 합계 {:.1f}초 -> {}".format(len(cues), total, CLIP_DIR))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
