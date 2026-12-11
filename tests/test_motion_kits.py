# -*- coding: utf-8 -*-
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL_DIR = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / 'scripts'))

from stage import motion_kits as mk


class MotionKitsStageTests(unittest.TestCase):
    def test_available_styles_includes_dark_tech_flat(self):
        styles = mk.available_styles()
        self.assertIn('dark-tech-flat', styles)

    def test_build_segment_creates_hyperframes_project(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            fake_aroll = td_path / 'in.mp4'
            fake_person = td_path / 'in.webm'
            fake_cover = td_path / 'cover.jpg'
            fake_aroll.write_bytes(b'aroll')
            fake_person.write_bytes(b'person')
            fake_cover.write_bytes(b'cover')

            seg = mk.build_segment(
                td_path / 'hf-demo',
                duration=12.5,
                start=3.25,
                name='seg-demo',
                style='dark-tech-flat',
                aroll=fake_aroll,
                person_matte=fake_person,
                cover=fake_cover,
                script_body=(
                    'import { createStage } from "./motion-kits/core/engine.js";\n'
                    'const stage = createStage(host, { duration: 12.5, hyperframes: true });\n'
                ),
            )

            html = (seg / 'index.html').read_text(encoding='utf-8')
            cfg = json.loads((seg / 'hyperframes.json').read_text(encoding='utf-8'))
            self.assertEqual(cfg['name'], 'seg-demo')
            self.assertEqual(cfg['style'], 'dark-tech-flat')
            self.assertEqual(cfg['start'], 3.25)
            self.assertIn('data-composition-id="main"', html)
            self.assertIn('data-duration="12.5000"', html)
            self.assertIn('./motion-kits/styles/dark-tech-flat/theme.css', html)
            self.assertIn('id="mk-cover"', html)
            self.assertIn('core/preview.js', html)
            self.assertTrue((seg / 'motion-kits' / 'core' / 'engine.js').exists())
            self.assertTrue((seg / 'motion-kits' / 'styles' / 'dark-tech-flat' / 'components.js').exists())
            self.assertTrue((seg / 'assets' / 'aroll.mp4').exists())
            self.assertTrue((seg / 'assets' / 'person.webm').exists())
            self.assertTrue((seg / 'assets' / 'cover.jpg').exists())

    def test_build_segment_rejects_unknown_style(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                mk.build_segment(
                    pathlib.Path(td) / 'hf-bad',
                    duration=5.0,
                    style='non-existent-style',
                    script_body='',
                )

    @unittest.skipUnless(shutil.which('node'), '需要 Node.js')
    def test_production_cues_reject_unsafe_timing_and_pip_slot(self):
        module = mk.MOTION_KITS_DIR / 'styles/dark-tech-flat/production.js'
        subprocess.run(['node', '--input-type=module', '-e', """
            import assert from 'node:assert/strict';
            const { cueHud, cueScreenshot } = await import(process.argv[1]);
            const stage = { duration: 6, pipCfg: { face: [960, 480], r: 260, d: 220 },
              _pLast: { shot: 1, pip: 0 } };
            assert.throws(() => cueHud(stage, { start: 3, end: 6 }), /段尾前两帧/);
            assert.throws(() => cueScreenshot(stage, { start: 1, end: 4, slot: 'pip-right' }), /左下、左上或右上/);
            assert.throws(() => cueScreenshot(stage, { start: 1, end: 4, src: './assets/real.png',
              target: [0.8, 0.1, 0.25, 0.1] }), /完整落在图片内/);
        """, module.as_uri()], check=True)


if __name__ == '__main__':
    unittest.main()
