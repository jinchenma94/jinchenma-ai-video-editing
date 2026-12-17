"""可选实机测试。RUN_VIDEO_TESTS=1 python -m pytest tests/test_browser_delivery.py"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    os.environ.get("RUN_VIDEO_TESTS") == "1", "需要 Chrome、Playwright、Node 与 FFmpeg"
)
class BrowserDeliveryTests(unittest.TestCase):
    def test_seek_and_export(self):
        from playwright.sync_api import sync_playwright

        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            from render_full import render, serve
        finally:
            sys.path.pop(0)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            scene = work / "scene.js"
            scene.write_text("""import { createStage } from './motion-kits/core/engine.js';
const stage = createStage(host, { ...options, person: 'full' });""")
            for seconds, size in [(12, "1920x1080"), (0.5, "3840x2160")]:
                src = work / f"{size}.mp4"
                project = work / size
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-f",
                        "lavfi",
                        "-i",
                        f"testsrc2=s={size}:r=30:d={seconds}",
                        "-f",
                        "lavfi",
                        "-i",
                        f"sine=d={seconds}",
                        "-c:v",
                        "libx264",
                        "-preset",
                        "ultrafast",
                        "-c:a",
                        "aac",
                        str(src),
                    ],
                    check=True,
                )
                subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "scripts/build_motion.py"),
                        "--scene",
                        str(scene),
                        "--video",
                        str(src),
                        "--duration",
                        str(seconds),
                        str(project),
                    ],
                    check=True,
                )
            with serve(work / "1920x1080") as url, sync_playwright() as pw:
                browser = pw.chromium.launch(channel="chrome")
                page = browser.new_page()
                page.goto(url)
                page.set_default_timeout(5000)

                def click(label):
                    page.get_by_role("button", name=label, exact=True).click()

                def position():
                    return float(page.locator("input").input_value())

                for label, t in [
                    ("后退5秒", 0),
                    ("前进5秒", 5),
                    ("前进5秒", 10),
                    ("前进5秒", 12),
                    ("后退5秒", 7),
                ]:
                    click(label)
                    self.assertEqual(position(), t)
                click("播放")
                click("后退5秒")
                page.wait_for_function(
                    "Number(document.querySelector('input').value)>2.1"
                )
                click("暂停")
                self.assertTrue(2 < position() < 5)
                browser.close()
            render(work / "3840x2160", work / "final.mp4")
            render(
                work / "3840x2160", work / "preview.mp4", preview=True, choice="libx265"
            )
