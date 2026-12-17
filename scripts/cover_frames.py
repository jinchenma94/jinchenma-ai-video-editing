"""均匀抽取原片帧并记录时间，供 Agent 比较表情、清晰度和排字空间。"""

import argparse
import json
import subprocess
from pathlib import Path


def candidates(video, out, count=12):
    if not 1 <= count <= 100:
        raise ValueError("取帧数量应为 1–100")
    duration = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(video),
            ]
        )
    )
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for n in range(count):
        t = round((n + 0.5) * duration / count, 4)
        name = f"frame-{n + 1:02}.jpg"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(t),
                "-i",
                str(video),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(out / name),
            ],
            check=True,
        )
        if not (out / name).is_file():
            raise ValueError(f"{t} 秒未能取帧")
        rows.append({"source": video.name, "seconds": t, "frame": name})
    (out / "frames.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--count", type=int, default=12)
    args = parser.parse_args()
    candidates(args.video, args.out, args.count)
