import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.delivery import check, transcript
from scripts.render_cover import check_layout
from scripts.render_top_cards import render_cards, render_inline


class DeliveryTests(unittest.TestCase):
    cuts = ({"in": 2, "out": 3.05}, {"in": 0, "out": 1.05}, {"in": 3, "out": 5})

    def test_check_rounds_cumulative_cut_times(self):
        result = check(self.cuts, {"jumps": [32], "exceptions": {"63": "圆窗"}})
        self.assertFalse(any(result.values()))

    def test_missing_extra_and_conflicting_exception(self):
        result = check(self.cuts, {"jumps": [32, 60], "exceptions": {"32": "圆窗"}})
        self.assertEqual(
            result, {"missing": [63], "extra": [60], "invalidExceptions": [32]}
        )

    def test_reject_unexplained_exception(self):
        with self.assertRaises(ValueError):
            check(self.cuts, {"jumps": [32], "exceptions": {"63": " "}})

    def test_chinese_transcript(self):
        rows = [
            {"start": 1, "text": "这是[原话]", "en": "Quote"},
            {"text": "我觉得可以。"},
        ]
        self.assertEqual(transcript(rows), "这是原话\n我觉得可以。\n")

    def test_keyword_html(self):
        self.assertEqual(
            render_inline("*第一步* <x>"), '<span class="hl">第一步</span> &lt;x&gt;'
        )

    def test_cards_reject_bad_range(self):
        with TemporaryDirectory() as d:
            cfg = Path(d) / "cards.json"
            cfg.write_text('{"cards":[{"start":2,"end":1}]}')
            with self.assertRaises(ValueError):
                render_cards(cfg, Path(d) / "cards")

    def test_wide_crop_face_guard(self):
        m = {
            "fontLoaded": True,
            "imagesLoaded": True,
            "photoFilter": "none",
            "card": {"width": 1440, "height": 1080},
            "faceGuard": [400, 80, 240, 260],
            "ratio": "43",
            "stickers": [],
            "rows": [],
        }
        self.assertTrue(check_layout(m)[0])
        m["faceGuard"][1] = 180
        self.assertFalse(check_layout(m)[0])
        m["faceGuard"] = None
        self.assertTrue(check_layout(m)[1])
