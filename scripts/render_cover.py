"""Render three cover ratios from local JSON/HTML, preserving source photo tones.

Requires Playwright, local Chrome and ffmpeg. Asset paths are relative to JSON.
"""

import argparse
import base64
import hashlib
import json
import mimetypes
import re
import shutil
import subprocess
from itertools import pairwise
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "templates/cover/cover.html"


def data_uri(path):
    path = Path(path)
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def overlaps(a, b):
    return (
        a["x"] < b["right"]
        and a["right"] > b["x"]
        and a["y"] < b["bottom"]
        and a["bottom"] > b["y"]
    )


def check_layout(m):
    errors, manual = [], []
    if m.get("systemFont"):
        manual.append("使用系统字体，需检查缺字和字重")
    if not m["fontLoaded"]:
        errors.append("字体未加载")
    if not m["imagesLoaded"]:
        errors.append("底图或贴图未加载")
    if m["photoFilter"] != "none":
        errors.append("底图出现额外滤镜")
    w, h = m["card"]["width"], m["card"]["height"]
    face = None
    if m["faceGuard"] is not None:
        x, y, fw, fh = m["faceGuard"]
        face = {"x": x, "y": y, "right": x + fw, "bottom": y + fh}
        if fw <= 0 or fh <= 0 or x < 0 or y < 0 or x + fw > w or y + fh > h:
            errors.append("脸部保护框未完整落在画面内")
        if m["ratio"] == "43" and (y < 135 or y + fh > 945):
            errors.append("脸部保护框超出16:9裁切范围")
    else:
        manual.append("未标定 face_guard；需目视确认完整露脸")
    boxes = [(f"标题{i + 1}", row["box"]) for i, row in enumerate(m["rows"])]
    boxes += [(f"贴图{i + 1}", box) for i, box in enumerate(m["stickers"])]
    for label, box in boxes:
        if (
            box["x"] < 8
            or box["right"] > w - 8
            or box["y"] < 8
            or box["bottom"] > h - 8
        ):
            errors.append(f"{label}超出边界")
        if face and overlaps(face, box):
            errors.append(f"{label}遮挡脸部保护框")
        if (
            label.startswith("标题")
            and m["ratio"] == "43"
            and (box["y"] < 135 or box["bottom"] > 945)
        ):
            errors.append(f"{label}超出4:3标题安全区")
    for i, (label, box) in enumerate(boxes):
        for other, obox in boxes[i + 1 :]:
            if overlaps(box, obox):
                errors.append(f"{label}与{other}重叠")
    return errors, manual


def render(config_path, out, chrome=None, overwrite=False):
    from playwright.sync_api import sync_playwright

    config_path = Path(config_path).resolve()
    cfg = json.loads(config_path.read_text())
    for field in ("background", "title_lines", "ratios"):
        if field not in cfg:
            raise ValueError(f"缺少配置 {field}")
    if not cfg["title_lines"] or any(
        not line.get("text")
        or not re.fullmatch(r"#[0-9A-Fa-f]{6}", line.get("color", ""))
        for line in cfg["title_lines"]
    ):
        raise ValueError("title_lines 需要非空文字和 #RRGGBB 颜色")
    gradient = cfg.get("gradient", True)
    if not isinstance(gradient, (bool, dict)):
        raise TypeError("gradient 应为布尔值或含 stops 的对象")
    if isinstance(gradient, dict):
        stops = gradient.get("stops", [])
        if (
            len(stops) < 2
            or any(
                len(s) != 2 or not 0 <= s[0] <= 100 or not 0 <= s[1] <= 1 for s in stops
            )
            or any(a[0] >= b[0] for a, b in pairwise(stops))
        ):
            raise ValueError("gradient.stops 需要按位置递增的 [百分比, 黑色透明度]")
    resolve = lambda name: (config_path.parent / name).resolve()
    source = resolve(cfg["background"])
    cfg["background"] = data_uri(source)
    cfg["font"] = data_uri(resolve(cfg["font"])) if cfg.get("font") else None
    for ratio, size in [("34", [1080, 1440]), ("43", [1440, 1080])]:
        z = cfg["ratios"].setdefault(ratio, {})
        if z.get("size", size) != size:
            raise ValueError(f"{ratio} 输出尺寸应为 {size}")
        pos = z.get("object_position", [50, 50])
        if len(pos) != 2 or any(not 0 <= n <= 100 for n in pos):
            raise ValueError("object_position 需要两个 0–100 的百分比")
        if z.get("face_guard") is not None and len(z["face_guard"]) != 4:
            raise ValueError("face_guard 需要 x、y、宽、高")
        if z.get("background"):
            z["background"] = data_uri(resolve(z["background"]))
        for sticker in z.get("stickers", []):
            if len(sticker["box"]) != 4 or min(sticker["box"][2:]) <= 0:
                raise ValueError("贴图 box 需要 x、y、正的宽和高")
            sticker["src"] = data_uri(resolve(sticker["src"]))
    chrome = (
        chrome
        or shutil.which("google-chrome")
        or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    )
    if not Path(chrome).is_file() or not shutil.which("ffmpeg"):
        raise RuntimeError("需要本机 Chrome 和 ffmpeg；可用 --chrome 指定浏览器路径")
    out = Path(out).resolve()
    if out.exists() and any(out.iterdir()) and not overwrite:
        raise FileExistsError(f"{out} 非空，请使用新版本目录或 --overwrite")
    out.mkdir(parents=True, exist_ok=True)
    html_path = out / "cover.html"
    config_js = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")
    html_path.write_text(
        TEMPLATE.read_text().replace("/*COVER_CONFIG*/ null", config_js)
    )
    reports = []
    for ratio, name, size in [("34", "3x4", "1080,1440"), ("43", "4x3", "1440,1080")]:
        png = out / f"封面-{name}.png"
        width, height = map(int, size.split(","))
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=chrome)
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(html_path.as_uri() + "?r=" + ratio)
            m = json.loads(page.locator("#layout-metrics").text_content(timeout=10000))
            page.screenshot(path=str(png))
            browser.close()
        m["errors"], m["manualChecks"] = check_layout(m)
        reports.append(m)
        if not m["errors"]:
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    str(png),
                    "-frames:v",
                    "1",
                    "-q:v",
                    "2",
                    str(out / f"封面-{name}.jpg"),
                ],
                check=True,
            )
    report = {
        "sourceConfig": str(config_path),
        "background": str(source),
        "backgroundSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "brightnessAdjustment": False,
        "contrastAdjustment": False,
        "saturationAdjustment": False,
        "ratios": reports,
    }
    (out / "layout-check.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    if any(m["errors"] for m in reports):
        raise ValueError(f"版面检查未通过，见 {out / 'layout-check.json'}")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(out / "封面-4x3.png"),
            "-vf",
            "crop=1440:810:0:135",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out / "封面-16x9.jpg"),
        ],
        check=True,
    )
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("config", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--chrome")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    try:
        report = render(a.config, a.out, a.chrome, a.overwrite)
    except (
        TypeError,
        ValueError,
        OSError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as exc:
        ap.exit(1, str(exc) + "\n")
    print(
        json.dumps(
            {
                "output": str(a.out.resolve()),
                "manualChecks": [m["manualChecks"] for m in report["ratios"]],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
