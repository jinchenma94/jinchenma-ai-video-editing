"""Render black-gold flat sticky-tab top info cards (#F4BD36) for talking-head videos.

Supports *keyword* inline syntax in title/subtitle to highlight key words in brand gold.
Hook cards omit the top tab by default; topic cards show clean numeric tabs (01, 02, ...).

Usage:
    python3 render_top_cards.py <cards.json> --out <out_dir>
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

CHROME = (
    shutil.which("google-chrome")
    or shutil.which("chromium")
    or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)

DEFAULT_THEME = {
    "accent": "#F4BD36",  # 金沙黄
    "bg": "#15161B",  # 黑金深炭底
    "ink": "#FAFAF8",  # 主文字柔白
    "sub_ink": "#D4D4D8",  # 副文字浅灰白
    "tab_ink": "#15161B",  # 金底黑字
    "border": "#F4BD36",  # 金色描边
    "shadow": "rgba(244, 189, 54, 0.32)",
    "width": 1080,
    "height": 380,
    "margin_x": 40,
    "y": 118,
}

HTML_TMPL = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: {width}px;
  height: {height}px;
  background: transparent;
  overflow: hidden;
  font-family: "PingFang SC", "Hiragino Sans GB", sans-serif;
}}
.wrap {{
  padding: 16px {margin_x}px 0 {margin_x}px;
}}
.tab {{
  display: inline-block;
  background: {accent};
  color: {tab_ink};
  font-size: {tab_size}px;
  font-weight: 900;
  padding: 6px 28px 5px 28px;
  border-radius: 15px 15px 0 0;
  margin-left: 26px;
  border: 3px solid {border};
  border-bottom: none;
  letter-spacing: 1px;
}}
.body {{
  background: {bg};
  border: 3px solid {border};
  border-radius: {radius};
  padding: {pad_y}px 36px {pad_bottom}px 36px;
  box-shadow: 0 10px 0 {shadow};
}}
.t1 {{
  font-size: {t1_size}px;
  font-weight: 900;
  color: {ink};
  line-height: 1.16;
  letter-spacing: 0.5px;
}}
.t2 {{
  font-size: {t2_size}px;
  font-weight: 600;
  color: {sub_ink};
  line-height: 1.26;
  margin-top: 10px;
}}
.hl {{
  color: {accent};
}}
</style>
</head>
<body>
  <div class="wrap">
    {tab_block}
    <div class="body">
      <div class="t1">{title}</div>
      {sub_block}
    </div>
  </div>
</body>
</html>
"""


def render_inline(text: str) -> str:
    """Escape HTML and convert *keyword* to <span class="hl">keyword</span>."""
    escaped = html.escape(text)
    return re.sub(r"\*([^*]+)\*", r'<span class="hl">\1</span>', escaped)


def render_cards(config_path: Path, out_dir: Path, chrome=CHROME) -> list[dict]:
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    theme = {**DEFAULT_THEME, **cfg.get("theme", {})}
    if not cfg["cards"]:
        raise ValueError("至少提供一张卡片")
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError("请使用空目录")
    for card in cfg["cards"]:
        if not (0 <= card["start"] < card["end"] and math.isfinite(card["end"])):
            raise ValueError("卡片时间范围无效")
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    topic_num = 0
    for idx, card in enumerate(cfg["cards"], 1):
        kind = card.get("kind", "topic")
        is_hook = kind == "hook"
        if not is_hook:
            topic_num += 1

        # Hook cards omit tab by default unless explicit non-empty label is given
        raw_label = card.get("label")
        if raw_label is None:
            label = "" if is_hook else f"{topic_num:02d}"
        else:
            label = str(raw_label).strip()

        tab_block = f'<div class="tab">{html.escape(label)}</div>' if label else ""
        radius = "0 26px 26px 26px" if label else "26px"
        title_html = render_inline(card["title"])
        subtitle = card.get("subtitle", "").strip()
        sub_block = (
            f'<div class="t2">{render_inline(subtitle)}</div>' if subtitle else ""
        )

        doc = HTML_TMPL.format(
            width=theme["width"],
            height=theme["height"],
            margin_x=theme["margin_x"],
            accent=theme["accent"],
            bg=theme["bg"],
            ink=theme["ink"],
            sub_ink=theme["sub_ink"],
            tab_ink=theme["tab_ink"],
            border=theme["border"],
            shadow=theme["shadow"],
            tab_size=34,
            radius=radius,
            pad_y=28 if is_hook else 24,
            pad_bottom=30 if is_hook else 26,
            t1_size=card.get("t1_size", 76 if is_hook else 68),
            t2_size=card.get("t2_size", 52 if is_hook else 48),
            tab_block=tab_block,
            title=title_html,
            sub_block=sub_block,
        )
        hp = out_dir / f"card_{idx:02d}.html"
        pp = out_dir / f"card_{idx:02d}.png"
        hp.write_text(doc, encoding="utf-8")
        with tempfile.TemporaryDirectory() as profile:
            subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--force-device-scale-factor=1",
                    f"--user-data-dir={profile}",
                    "--default-background-color=00000000",
                    "--no-first-run",
                    f"--window-size={theme['width']},{theme['height']}",
                    f"--screenshot={pp.resolve()}",
                    hp.resolve().as_uri(),
                ],
                check=True,
                timeout=60,
                capture_output=True,
            )
        if not pp.is_file():
            raise RuntimeError("未生成卡片")
        results.append(
            {
                "index": idx,
                "kind": kind,
                "png": str(pp),
                "start": float(card["start"]),
                "end": float(card["end"]),
                "y": int(card.get("y", theme["y"])),
            }
        )
    manifest = out_dir / "manifest.json"
    manifest.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return results


def compose(cards, source, output):
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(source),
            ]
        )
    )
    video = next(t for t in info["streams"] if t["codec_type"] == "video")
    cmd = ["ffmpeg", "-v", "error", "-n", "-i", str(source)]
    filters = []
    prev = "0:v"
    last = 0
    for i, card in enumerate(cards, 1):
        a, b, y = card["start"], card["end"], card["y"]
        if (
            a < last
            or b > float(info["format"]["duration"])
            or not 0 <= y < video["height"]
        ):
            raise ValueError("卡片时间重叠、乱序或超出视频范围")
        last = b
        cmd += ["-loop", "1", "-framerate", "30", "-t", str(b - a), "-i", card["png"]]
        fade = min(0.18, (b - a) / 3)
        filters += [
            (
                f"[{i}:v]scale={video['width']}:-2,format=rgba,fade=in:d={fade}:alpha=1,"
                f"fade=out:st={b - a - fade}:d={fade}:alpha=1,setpts=PTS+{a}/TB[c{i}]"
            ),
            f"[{prev}][c{i}]overlay=0:{y}:eof_action=pass:enable='between(t,{a},{b})'[v{i}]",
        ]
        prev = f"v{i}"
    subprocess.run(
        cmd
        + [
            "-filter_complex",
            ";".join(filters),
            "-map",
            f"[{prev}]",
            "-map",
            "0:a?",
            "-c:a",
            "copy",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            str(output),
        ],
        check=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("config", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--chrome", default=CHROME)
    ap.add_argument("--video", type=Path)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    if bool(args.video) != bool(args.output):
        ap.error("--video 与 --output 一起使用")
    res = render_cards(args.config, args.out.resolve(), args.chrome)
    if args.video:
        compose(res, args.video, args.output)
    print(f"Rendered {len(res)} cards -> {args.out}")


if __name__ == "__main__":
    main()
