"""interview-clip 토픽 테스트: SRT 파싱, 안전 영역 검사, 클립 크기와 길이."""

import importlib.util
import sys
import unittest
from pathlib import Path

TOPIC_DIR = Path(__file__).resolve().parents[1] / "topics" / "interview-clip"
sys.path.insert(0, str(TOPIC_DIR))


def load_module(module_name, file_name):
    """topics 폴더의 스크립트를 이름 충돌 없이 불러온다."""
    spec = importlib.util.spec_from_file_location(module_name, TOPIC_DIR / file_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ic = load_module("interview_clip_run", "run.py")


class InterviewClipTopicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cues = ic.parse_srt(ic.SRT_FILE.read_text(encoding="utf-8"))

    def test_parses_four_cues(self):
        self.assertEqual(len(self.cues), 4)
        self.assertEqual(self.cues[0]["start"], 0.5)
        self.assertAlmostEqual(self.cues[0]["end"], 2.0)
        self.assertIn("안녕하세요", self.cues[0]["text"])

    def test_subtitles_inside_safe_zone(self):
        # 벗어나는 자막이 있으면 ValueError로 실패한다
        ic.assert_inside_safe_zone(self.cues)
        safe_top, safe_bottom = ic.SAFE_TOP, ic.HEIGHT - ic.SAFE_BOTTOM
        self.assertTrue(safe_top <= ic.SUB_Y)
        self.assertTrue(ic.SUB_Y + ic.SUB_FONT_SIZE <= safe_bottom)

    def test_out_of_range_time_is_refused(self):
        bad = [{"start": 0.0, "end": 99.0, "text": "영상보다 긴 문장"}]
        with self.assertRaises(ValueError):
            ic.assert_inside_safe_zone(bad)

    def test_subtitle_overlay_size(self):
        font_path = ic.find_font()
        if font_path is None:
            self.skipTest("한글 글꼴이 없는 환경입니다")
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "subtitle-01.png"
            ic.render_subtitle_overlay("테스트 문장입니다", out, font_path)
            with Image.open(out) as image:
                self.assertEqual(image.size, (ic.WIDTH, ic.HEIGHT))
                self.assertEqual(image.mode, "RGBA")


if __name__ == "__main__":
    unittest.main()
