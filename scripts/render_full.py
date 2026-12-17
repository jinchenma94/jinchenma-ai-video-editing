"""逐帧合成已审定的 Motion Kits 工程，流式编码 30 fps HEVC。"""

import argparse
import json
import math
import os
import subprocess as sp
import tempfile
from contextlib import contextmanager
from pathlib import Path

from build_motion import probe_media


@contextmanager
def serve(project):
    server = Path(__file__).with_name("check_motion.mjs")
    with sp.Popen(
        ["node", str(server), "--serve", str(project)], stdout=sp.PIPE, text=True
    ) as child:
        try:
            url = child.stdout.readline().strip()
            if not url.startswith("http://127.0.0.1:"):
                raise RuntimeError("本地舞台未启动")
            yield url
        finally:
            child.terminate()


def encoder_for(size, choice):
    for codec in ["hevc_videotoolbox", "libx265"] if choice == "auto" else [choice]:
        probe = sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"color=s={size}:r=30",
                "-frames:v",
                "1",
                "-c:v",
                codec,
                "-f",
                "null",
                "-",
            ],
            check=False,
            capture_output=True,
        )
        if not probe.returncode:
            return codec
    raise RuntimeError("没有可用的 HEVC 编码器")


def capture(page, url, frames, pipe):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_function('!!document.querySelector("#host").motionStage')
    page.evaluate("""async () => {
      window.stage = document.querySelector('#host').motionStage;
      await document.fonts.ready;
      await Promise.all(Array.from(document.images, img => img.decode()));
      stage._videos.forEach(v => { v.preload='auto'; v.pause() });
    }""")
    page.wait_for_function("stage._videos.every(v => v.readyState >= 2)")
    for n in range(frames):
        page.evaluate("t => {stage.seek(t)}", n / 30)
        page.wait_for_function(
            "stage._videos.every(v => !v.seeking && v.readyState >= 2)"
        )
        page.evaluate(
            "() => new Promise(resolve => requestAnimationFrame(() => resolve(true)))"
        )
        if errors:
            raise RuntimeError(errors[0])
        pipe.write(page.screenshot(type="jpeg", quality=98))


def render(project, output, choice="auto", preview=False):
    from playwright.sync_api import sync_playwright

    cfg = json.loads((project / "hyperframes.json").read_text())
    duration = cfg["duration"]
    frames = math.floor(duration * 30 + 0.5)
    if "finalAudio" not in cfg or frames < 1:
        raise ValueError("请使用带审定音轨的 --scene 工程")
    audio = project / cfg["finalAudio"]
    video = next(
        s
        for s in probe_media(project / "assets/aroll.mp4")["streams"]
        if s["codec_type"] == "video"
    )
    dims = (video["width"], video["height"])
    if dims not in ((1920, 1080), (3840, 2160)) or video.get("color_transfer") in (
        "smpte2084",
        "arib-std-b67",
    ):
        raise ValueError("请先准备 1080p 或 UHD SDR 底片")
    scale = 2 if dims[0] == 3840 and not preview else 1
    codec = encoder_for("3840x2160" if scale == 2 else "1920x1080", choice)
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        result = Path(tmp) / "final.mp4"
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "mjpeg",
            "-framerate",
            "30",
            "-i",
            "pipe:0",
            "-i",
            str(audio),
            "-map",
            "0:v",
            "-map",
            "1:a:0",
            "-c:a",
            "copy",
            "-t",
            str(frames / 30),
            "-vf",
            "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
            "-c:v",
            codec,
            "-tag:v",
            "hvc1",
            "-b:v",
            "15M" if scale == 2 else "8M",
            "-g",
            "60",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_range",
            "tv",
            "-bsf:v",
            "hevc_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
            "-movflags",
            "+faststart",
            "-map_metadata",
            "-1",
            str(result),
        ]
        with serve(project) as url, sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome")
            page = browser.new_page(
                viewport={"width": 1920, "height": 1080}, device_scale_factor=scale
            )
            with sp.Popen(cmd, stdin=sp.PIPE) as process:
                capture(page, url.split("?")[0], frames, process.stdin)
            browser.close()
            if process.returncode:
                raise RuntimeError("FFmpeg 编码失败")
        streams = probe_media(result)["streams"]
        v = next(s for s in streams if s["codec_type"] == "video")
        a = next(s for s in streams if s["codec_type"] == "audio")
        if (
            v["width"] != 1920 * scale
            or v["height"] != 1080 * scale
            or v["codec_name"] != "hevc"
            or v["avg_frame_rate"] != "30/1"
            or int(v["nb_frames"]) != frames
            or abs(float(a["duration"]) - frames / 30) > 0.1
            or any(
                v.get(k) != "bt709"
                for k in ("color_space", "color_transfer", "color_primaries")
            )
        ):
            raise RuntimeError("帧数、规格或音画时长不符")
        os.link(result, output)
        print(
            codec,
            {
                key: v[key]
                for key in (
                    "width",
                    "height",
                    "avg_frame_rate",
                    "nb_frames",
                    "bit_rate",
                )
            },
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preview", action="store_true", help="按 1080p 输出审核版")
    parser.add_argument(
        "--encoder", choices=["auto", "hevc_videotoolbox", "libx265"], default="auto"
    )
    args = parser.parse_args()
    render(args.project, args.output, args.encoder, args.preview)
