"""여러 이미지 만들고 심판으로 고르기 (작은 버전).

API 키가 없어도 돌아가도록, 후보 이미지 4장은 이 코드가 Pillow로 직접 만들고
심판은 규칙 기반 점수표(해상도·대비·텍스트 안전)로 채점해 1등을 고릅니다.
환경변수(OPENAI_API_KEY + MULTI_JUDGE_MODEL)를 넣으면 실제 비전 모델에게 점수를 묻고,
실패하면 자동으로 규칙 기반 심판으로 되돌아옵니다.

실행 (저장소 맨 위에서): python3 topics/multi-image-judge/run.py
출력: topics/multi-image-judge/out/ 안의 candidates/, winner.png, receipt.json
"""

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
OUT_DIR = BASE / "out"
CANDIDATE_DIR = OUT_DIR / "candidates"
RECEIPT_FILE = OUT_DIR / "receipt.json"
WINNER_FILE = OUT_DIR / "winner.png"

PROMPT = "『한강 야경 사진전』 포스터 이미지, 흰 배경에 짙은 잉크 제목"
FONT_CANDIDATES = [
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # macOS 기본 한글 글꼴
    "C:/Windows/Fonts/malgun.ttf",                 # Windows 맑은 고딕
]

# 점수표 가중치: 텍스트 안전(가장자리 침범) 0.4, 대비 0.3, 해상도 0.3
WEIGHTS = {"text_safety": 0.4, "contrast": 0.3, "resolution": 0.3}
EDGE_BAND_RATIO = 0.06   # 가장자리 밴드: 이미지 외곻 6% 두께
CONTRAST_DELTA = 60      # 배경과 명암 차가 이 값보다 크면 글자 픽셀로 본다


def find_font():
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def draw_card(size, font_size, style, font_path):
    """후보 이미지 한 장을 만든다. style로 좋은 예와 나쁜 예를 내며 만든다."""
    image = Image.new("RGB", (size, size), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(font_path, font_size)
    fill = {"low-contrast": "#E2E8F0"}.get(style, "#1A1F2E")
    if style == "overflow":
        # 글자가 화면 밖으로 삐져나가는 나쁜 예: 왼쪽 끝에 길게 그려 오른쪽으로 넘친다.
        text = "한강 야경 사진전 안내문이 길게 흘러 넘칩니다"
        draw.text((20, size // 2 - font_size), text, font=font, fill=fill)
        return image
    lines = ["한강 야경", "사진전"] if size >= 1024 else ["한강 야경 사진전"]
    y = size // 2 - font_size
    for line in lines:
        width = draw.textlength(line, font=font)
        draw.text(((size - width) / 2, y), line, font=font, fill=fill)
        y += font_size + 24
    return image


def generate_candidates(out_dir=CANDIDATE_DIR, font_path=None):
    """후보 4장을 만든다(실제로는 여러 이미지 AI를 동시에 호출하는 자리)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = [
        ("candidate-1.png", 1024, 96, "clean"),
        ("candidate-2.png", 1024, 96, "low-contrast"),
        ("candidate-3.png", 1024, 170, "overflow"),
        ("candidate-4.png", 512, 60, "clean"),
    ]
    paths = []
    for name, size, font_size, style in plan:
        image = draw_card(size, font_size, style, font_path)
        path = out_dir / name
        image.save(path)
        paths.append(path)
    return paths


def clamp(value, low=0.0, high=10.0):
    return max(low, min(high, value))


def score_resolution(image):
    """작은 해상도는 나중에 늘릴 때 깨지므로 감점한다."""
    return clamp(min(image.size) / 1024 * 10)


def score_contrast(image):
    """글자와 배경 중간값의 명암 차이가 클수록 글자가 잘 읽힌다."""
    grayscale = image.convert("L")
    pixels = sorted(grayscale.getdata())
    median = pixels[len(pixels) // 2]
    bright = pixels[int(len(pixels) * 0.999)]
    dark = pixels[int(len(pixels) * 0.001)]
    diff = max(bright - median, median - dark)
    return clamp((diff - 40) / 160 * 10)


def score_text_safety(image):
    """가장자리 밴드에 배경과 다른(글자 같은) 픽셀이 들어오면 잘려 보인다는 뜻이므로 감점한다."""
    grayscale = image.convert("L")
    width, height = grayscale.size
    band = max(8, int(min(width, height) * EDGE_BAND_RATIO))
    pixels = grayscale.load()
    sample = sorted(grayscale.getdata())
    bg = sample[len(sample) // 2]
    band_pixels = 0
    edge_text_pixels = 0
    for y in range(height):
        in_band = y < band or y >= height - band
        for x in range(width):
            if in_band or x < band or x >= width - band:
                band_pixels += 1
                if abs(pixels[x, y] - bg) > CONTRAST_DELTA:
                    edge_text_pixels += 1
    if band_pixels == 0:
        return 0.0
    return clamp(10 - (edge_text_pixels / band_pixels) * 300)


def rule_judge(image_paths):
    """규칙 기반 심판: 점수표 세 항목으로 채점해 1등을 고른다."""
    rows = []
    for path in image_paths:
        with Image.open(path) as image:
            scores = {
                "resolution": round(score_resolution(image), 1),
                "contrast": round(score_contrast(image), 1),
                "text_safety": round(score_text_safety(image), 1),
            }
        total = sum(WEIGHTS[key] * scores[key] for key in WEIGHTS)
        rows.append({"file": path.name, "scores": scores, "total": round(total, 1)})
    rows.sort(key=lambda row: -row["total"])
    return {"by": "rule", "scores": rows, "winner": rows[0]["file"]}


def ai_judge(image_paths):
    """환경변수(OPENAI_API_KEY + MULTI_JUDGE_MODEL)가 있을 때만 실제 비전 모델에게 묻는다.

    실패하면 None을 돌려 호출한 쪽이 규칙 기반 심판으로 되돌아가게 한다.
    """
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    model = os.environ.get("MULTI_JUDGE_MODEL", "").strip()
    if not api_key or not model:
        return None
    content = [{
        "type": "text",
        "text": "각 이미지를 주제 일치·글자 선명·구도 10점 만점으로 채점하고 "
                "가장 좋은 이미지를 골라 {\"files\":[{\"file\":\"candidate-N.png\","
                "\"scores\":{\"topic\":n,\"text\":n,\"composition\":n},\"total\":n}],"
                "\"winner\":\"파일명\"} 형식의 JSON만 답해주세요.",
    }]
    for path in image_paths:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        content.append({"type": "image_url",
                        "image_url": {"url": "data:image/png;base64," + encoded}})
    payload = json.dumps({"model": model, "messages": [{"role": "user", "content": content}]}).encode("utf-8")
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer {}".format(api_key)},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"]
        result = json.loads(text[text.index("{"): text.rindex("}") + 1])
        result["by"] = "ai:{}".format(model)
        return result
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        return None


def build_overview(image_paths, rows, font_path, out_path):
    """후보 4장과 점수를 한 장의 미리보기 이미지로 모아 만든다."""
    from PIL import ImageDraw
    cell = 512
    gap = 8
    canvas = Image.new("RGB", (cell * 2 + gap * 3, (cell + 60) * 2 + gap * 3), "#FFFFFF")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(font_path, 28)
    by_file = {row["file"]: row for row in rows}
    for i, path in enumerate(image_paths):
        col, row_index = i % 2, i // 2
        x = gap + col * (cell + gap)
        y = gap + row_index * (cell + 60 + gap)
        with Image.open(path) as image:
            canvas.paste(image.resize((cell, cell)), (x, y))
        draw.rectangle([x, y, x + cell - 1, y + cell - 1], outline="#D7DDE6", width=2)
        row = by_file.get(path.name, {})
        label = "{}  total {}".format(path.name, row.get("total", "?"))
        draw.text((x + 8, y + cell + 14), label, font=font, fill="#1A1F2E")
    canvas.save(out_path)


def main():
    font_path = find_font()
    if font_path is None:
        print("한글 글꼴을 찾지 못했습니다. AppleSDGothicNeo/malgun 글꼴이 필요합니다.")
        return 1
    paths = generate_candidates(font_path=font_path)
    print("후보 생성: {}장을 코드로 만들었습니다 -> {}".format(len(paths), CANDIDATE_DIR))

    result = ai_judge(paths)
    if result is None:
        print("심판: 규칙 기반 점수표로 채점합니다 (실제 모델을 쓰려면 OPENAI_API_KEY와 "
              "MULTI_JUDGE_MODEL 환경변수를 넣으세요)")
        result = rule_judge(paths)
    else:
        print("심판: 비전 모델({})이 채점했습니다".format(result["by"]))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = result.get("scores") or result.get("files")
    overview_path = OUT_DIR / "overview.png"
    build_overview(paths, rows, font_path, overview_path)
    RECEIPT_FILE.write_text(json.dumps(
        {"prompt": PROMPT, "judge": result["by"], "candidates": rows,
         "winner": result["winner"]}, ensure_ascii=False, indent=2), encoding="utf-8")
    winner_path = CANDIDATE_DIR / result["winner"]
    Image.open(winner_path).save(WINNER_FILE)

    print("점수표:")
    for row in rows:
        print("  - {} total={} scores={}".format(row.get("file"), row.get("total"), row.get("scores")))
    print("1등: {} -> {}".format(result["winner"], WINNER_FILE))
    print("후보 한눈에 보기: {}".format(overview_path))
    print("영수증: {}".format(RECEIPT_FILE))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
