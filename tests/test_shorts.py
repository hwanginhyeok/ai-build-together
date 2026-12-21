"""shorts 예제 테스트: 대본 읽기, 장면 길이, 자막 이미지 크기."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLE_DIR = Path(__file__).resolve().parents[1] / "examples" / "shorts"
sys.path.insert(0, str(EXAMPLE_DIR))


def load_module(module_name, file_name):
    """examples 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, EXAMPLE_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mv = load_module("shorts_make_video", "make_video.py")


class ShortsTest(unittest.TestCase):
    def test_read_script_lines(self):
        lines = mv.read_lines()
        self.assertEqual(len(lines), 4)  # 샘플 대본은 4장면
        self.assertTrue(all(lines))      # 빈 줄은 걸러진다

    def test_fixed_durations_without_audio(self):
        durations = mv.scene_durations(["a", "b", "c"], None)
        self.assertEqual(durations, [mv.SECONDS_PER_LINE] * 3)

    def test_caption_image_size(self):
        font_path = mv.find_font()
        if font_path is None:
            self.skipTest("한글 글꼴이 없는 환경입니다")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "line-01.png"
            mv.render_caption("테스트 문장입니다", out, font_path)
            from PIL import Image
            with Image.open(out) as image:
                self.assertEqual(image.size, (mv.WIDTH, mv.HEIGHT))


if __name__ == "__main__":
    unittest.main()
