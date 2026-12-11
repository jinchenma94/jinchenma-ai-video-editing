import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from motion.project import COMPONENTS, build_scene, validate


class MotionTests(unittest.TestCase):
    def test_catalog_compiles_every_active_component(self):
        folder = ROOT / "examples"
        rows = json.loads((folder / "components.json").read_text())
        self.assertCountEqual([row["id"] for row in rows], COMPONENTS)
        with tempfile.TemporaryDirectory() as directory:
            for i, row in enumerate(rows):
                with self.subTest(component=row["id"]):
                    validate(row, folder)
                    html, state = build_scene(
                        row, i, folder, Path(directory), row["start"]
                    )
                    self.assertEqual(state["start"], 0)
                    self.assertIn(f'id="scene-{i}"', html)

    def test_foreground_video_has_only_one_timed_ancestor_chain(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "person.webm").touch()
            assets = folder / "assets"
            assets.mkdir()
            row = {
                "id": "A1",
                "start": 3,
                "end": 4,
                "foreground": "person.webm",
                "text": "标题",
            }
            markup, _ = build_scene(row, 0, folder, assets, 0)
            self.assertNotIn("data-start", markup.split(">", 1)[0])
            self.assertIn('data-start="3"', markup.split("<video", 1)[1])

    def test_region_must_be_on_the_source(self):
        scene = {
            "id": "B16",
            "text": "演示",
            "start": 2,
            "end": 4,
            "media": "../templates/motion-kits/assets/model-room-poster.webp",
            "region": [0.9, 0.2, 0.2, 0.2],
        }
        with self.assertRaisesRegex(ValueError, "region"):
            validate(scene, ROOT / "examples")

    def test_sample_rebases_sfx_and_escapes_text(self):
        scene = {
            "id": "B7",
            "start": 3,
            "end": 6,
            "text": "<示例>",
            "items": ["甲", "乙"],
            "sfx": [{"name": "click", "at": 0.75}],
        }
        with tempfile.TemporaryDirectory() as directory:
            html, _ = build_scene(scene, 0, ROOT / "examples", Path(directory), 3)
            self.assertIn("&lt;示例&gt;", html)
            self.assertIn('data-start="0.75"', html)
            self.assertTrue((Path(directory) / "click.wav").is_file())
