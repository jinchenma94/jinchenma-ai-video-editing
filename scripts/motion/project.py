"""把可移植的分镜参数编译为独立 HyperFrames 工程。"""

import json
import math
import shutil
import subprocess
import wave
from html import escape
from pathlib import Path

from .components import COMPONENTS
from .drawing import label, rect

ROOT = Path(__file__).resolve().parents[2]
MIN_ITEMS = {
    "A3": 1,
    "A5": 1,
    "A7": 2,
    "B1": 2,
    "B2": 1,
    "B3": 2,
    "B4": 1,
    "B5": 2,
    "B6": 2,
    "B7": 2,
    "B8": 2,
    "B9": 2,
    "B10": 2,
    "B11": 2,
    "B12": 2,
    "B13": 2,
    "B14": 3,
    "B15": 2,
    "B18": 1,
    "C1a": 2,
    "C1b": 2,
    "C3": 2,
    "C4": 2,
    "C5a": 2,
    "C5b": 2,
    "A2": 2,
}
VALS = {
    "A4": 1,
    "A5": 1,
    "A8": 1,
    "B4": 1,
    "B5": 2,
    "B6": 2,
    "B13": 2,
    "B15": 2,
    "B17": 1,
}
EXACT = {"C3": 2, "B5": 2, "B13": 2, "B14": 3}
SOUND = ROOT / "assets/sfx"


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def input_file(folder, name, extensions):
    if (
        not isinstance(name, str)
        or Path(name).suffix.lower() not in extensions
        or not (folder / name).is_file()
    ):
        raise ValueError(f"素材缺失或格式不支持：{name}")
    return folder / name


def validate(s, folder):
    key = s["id"]
    if key not in COMPONENTS:
        raise ValueError(f"未知组件 {key}")
    items = s.get("items", [])
    if (
        not isinstance(items, list)
        or not MIN_ITEMS.get(key, 0) <= len(items) <= 8
        or any(not isinstance(x, str) or not x.strip() for x in items)
    ):
        raise ValueError(f"{key} 的 items 需要 {MIN_ITEMS.get(key, 0)} 至 8 项非空文字")
    if key in EXACT and len(items) != EXACT[key]:
        raise ValueError(f"{key} 需要 {EXACT[key]} 项")
    v = s.get("values", [])
    if (
        not isinstance(v, list)
        or any(not number(x) for x in v)
        or len(v) < VALS.get(key, 0)
    ):
        raise ValueError(f"{key} 需要有效数值 values")
    if key in ("B5", "B6", "B13", "B15") and len(v) != len(items):
        raise ValueError(f"{key} 的数据和标签数量须相等")
    if key in ("B5", "B6", "B13") and min(v) < 0:
        raise ValueError("长度或耗时不能为负数")
    if key in ("A8", "B17") and not 0 <= v[0] <= 100:
        raise ValueError("比例范围是 0 至 100")
    if "focus" in s and (type(s["focus"]) != int or not 0 <= s["focus"] < len(items)):
        raise ValueError("focus 超出 items 范围")
    if s.get("kind", "定义") not in {"定义", "例子", "结论", "警告"}:
        raise ValueError("未知信息卡类型")
    dur = s["end"] - s["start"]
    beats = s.get("beats", [])
    if (
        not isinstance(beats, list)
        or any(not number(x) or not 0 <= x < dur for x in beats)
        or beats != sorted(beats)
    ):
        raise ValueError("beats 要填递增的场景内秒数")
    pattern = s.get("pattern")
    if pattern is not None and (
        pattern not in ("focus", "cycle") or key not in ("C5a", "C5b")
    ):
        raise ValueError("focus / cycle 模式用于 C5a 或 C5b")
    if "highlights" in s and any(
        type(i) != int or not 0 <= i < len(items) for i in s["highlights"]
    ):
        raise ValueError("highlights 使用 items 的下标")
    if key == "B16":
        input_file(folder, s.get("media"), {".png", ".jpeg", ".jpg", ".webp", ".mp4"})
        region = s.get("region", [])
        if (
            len(region) != 4
            or any(not number(x) or x < 0 for x in region)
            or min(region[2:]) <= 0
            or region[0] + region[2] > 1
            or region[1] + region[3] > 1
        ):
            raise ValueError("region 填素材内归一化的 [左,上,宽,高]")
    if mode(s) not in ("studio", "corner", "cutout", "headline"):
        raise ValueError("未知人物状态")
    if mode(s) in ("cutout", "headline"):
        input_file(folder, s.get("foreground"), {".webp", ".png", ".webm", ".mov"})
    if s.get("side", "left") not in ("left", "right"):
        raise ValueError("side 只能为 left 或 right")
    for sound in s.get("sfx", []):
        if (
            sound["name"] not in {p.stem for p in SOUND.glob("*.wav")}
            or not number(sound["at"])
            or not 0 <= sound["at"] < dur
            or not number(sound.get("volume", 0.38))
            or not 0 <= sound.get("volume", 0.38) <= 1
        ):
            raise ValueError("音效名称、时间或音量无效")


def mode(s):
    if s["id"] in ("A1", "A6"):
        return "headline"
    return s.get(
        "person", "corner" if s["id"][0] in "BC" or s["id"] == "A9" else "studio"
    )


def mounted_file(folder, assets, source, name):
    file = folder / source
    dest = assets / (name + file.suffix.lower())
    shutil.copyfile(file, dest)
    return "assets/" + dest.name


def asset_node(src, attrs, *, media_offset=0):
    if Path(src).suffix in (".mp4", ".webm", ".mov"):
        return f'<video {attrs} muted playsinline data-media-start="{media_offset}" src="{src}"></video>'
    return f'<img {attrs} alt="" src="{src}">'


def build_scene(s, index, folder, assets, offset):
    key = s["id"]
    pos = s["start"] - offset
    length = s["end"] - s["start"]
    person = mode(s)
    side = s.get("side", "left")
    head = label(52, 92, s["text"], 56, width=887)
    art = COMPONENTS[key](s)
    section = f"scene-{index}"
    body = ""
    extra = []
    if key in ("A1", "A6") or person == "headline":
        body = f'<div class="headline">{escape(s["text"])}</div>'
    elif key not in ("B16",) and (art or key == "A9"):
        if key == "A9":
            art = rect(100, 160, 800, 230) + label(
                500, 305, s.get("result", s["text"]), 64, anchor="middle", width=735
            )
        body = f'<svg class="board" viewBox="0 0 1000 500">{head}{art}</svg>'
    if key == "C3":
        faces = "".join(
            f'<div class="flip-face {face}">{escape(value)}</div>'
            for face, value in zip(("front", "reverse"), s["items"])
        )
        body = f'<div class="flip-host"><div class="flip-object">{faces}</div></div>'
    if key == "B16":
        src = mounted_file(folder, assets, s["media"], f"insert-{index}")
        # Match the framing box to the aspect ratio of the actual source, including letterboxing.
        result = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "csv=p=0:s=x",
                folder / s["media"],
            ],
            text=True,
        )
        iw, ih = map(int, result.strip().split("x"))
        x, y, w, h = s["region"]
        attrs = f'id="insert-{index}"'
        if src.endswith(".mp4"):
            attrs += f' class="clip" data-start="{pos}" data-duration="{length}" data-track-index="4"'
        node = asset_node(src, attrs)
        body += (
            f'<div class="media-area"><div class="screen" style="--ratio:{iw / ih}"><div class="screen-inner">'
            f'{node}<div class="target" style="left:{100 * x}%;top:{100 * y}%;width:{100 * w}%;height:{100 * h}%"></div>'
            f'</div></div></div><div class="screen-title">{escape(s["text"])}</div>'
        )
    if person in ("cutout", "headline"):
        src = mounted_file(folder, assets, s["foreground"], f"foreground-{index}")
        attrs = f'id="matte-{index}" class="matte {person} {side}"'
        if Path(src).suffix in (".webm", ".mov"):
            attrs = (
                attrs.replace('class="', 'class="clip ')
                + f' data-start="{pos}" data-duration="{length}" data-track-index="5"'
            )
        # Foreground videos are trimmed per scene, starting with that scene's first frame.
        body += asset_node(src, attrs)
    for j, evt in enumerate(s.get("sfx", [])):
        name = evt["name"]
        wav = SOUND / (name + ".wav")
        if not (assets / wav.name).exists():
            shutil.copyfile(wav, assets / wav.name)
        with wave.open(str(wav)) as f:
            seconds = f.getnframes() / f.getframerate()
        at = evt["at"]
        extra.append(
            f'<audio id="sfx-{index}-{j}" class="clip" data-start="{pos + at}" '
            f'data-duration="{min(seconds, length - at)}" data-track-index="{10 + j}" '
            f'data-volume="{evt.get("volume", 0.38)}" src="assets/{wav.name}"></audio>'
        )
    # HyperFrames seeks timed videos using absolute project seconds. A second
    # timed ancestor would offset them twice. Let GSAP gate only their graphics.
    if "<video " in body:
        timing = (
            'class="media-scene ' + person + " " + side + '" style="visibility:hidden"'
        )
    else:
        timing = f'class="clip {person} {side}" data-start="{pos}" data-duration="{length}" data-track-index="2"'
    tags = f'<section id="{section}" {timing}>{body}</section>'
    config = {
        "id": key,
        "start": pos,
        "duration": length,
        "person": person,
        "side": side,
        "beats": s.get("beats", []),
        "count": len(s.get("items", [])),
        "region": s.get("region"),
        "index": index,
        "pattern": s.get("pattern"),
        "focus": s.get("focus", 0),
    }
    return tags + "".join(extra), config


def compile_project(args, width, height, duration, gsap, scenes):
    folder = args.plan.parent
    for s in scenes:
        validate(s, folder)
    captions = json.loads(args.captions.read_text()) if args.captions else []
    for c in captions:
        if (
            not number(c["start"])
            or not number(c["end"])
            or c["end"] <= c["start"]
            or not isinstance(c["text"], str)
        ):
            raise ValueError("字幕需要 start、end 和 text")
    offset = 0
    if args.sample is not None:
        if not 1 <= args.sample <= len(scenes):
            raise ValueError("样片序号超出场景数量")
        scenes = [scenes[args.sample - 1]]
        offset = scenes[0]["start"]
        duration = scenes[0]["end"] - offset
    args.output.mkdir(parents=True, exist_ok=False)
    assets = args.output / "assets"
    assets.mkdir()
    for f in [gsap, ROOT / "assets/motion.css", ROOT / "assets/motion.js"]:
        shutil.copyfile(f, assets / f.name)
    base = assets / "base.mp4"
    if args.sample is None:
        shutil.copyfile(args.video, base)
    else:
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(offset),
                "-i",
                args.video,
                "-t",
                str(duration),
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                base,
            ],
            check=True,
        )
    tags = []
    configs = []
    for i, s in enumerate(scenes):
        markup, config = build_scene(s, i, folder, assets, offset)
        tags.append(markup)
        configs.append(config)
    for i, c in enumerate(captions):
        start = max(offset, c["start"])
        end = min(offset + duration, c["end"])
        if end > start:
            text = escape(c["text"])
            keyword = c.get("highlight", "")
            if keyword:
                text = text.replace(
                    escape(keyword), f"<strong>{escape(keyword)}</strong>", 1
                )
            tags.append(
                f'<div id="cap-{i}" class="clip caption" data-track-index="8" '
                f'data-start="{start - offset}" data-duration="{end - start}">{text}</div>'
            )
    page = (ROOT / "assets/motion.html").read_text()
    for key, value in {
        "W": width,
        "H": height,
        "D": duration,
        "ORIENT": "portrait" if height > width else "wide",
        "SCENES": "\n".join(tags),
        "CONFIG": json.dumps(configs),
    }.items():
        page = page.replace("{{" + key + "}}", str(value))
    (args.output / "index.html").write_text(page)
