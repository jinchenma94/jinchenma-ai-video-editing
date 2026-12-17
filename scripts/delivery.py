"""核对定剪帧，或从正式版字幕留存中文正文。"""

import argparse
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path


def check(cuts, shots):
    if not cuts:
        raise ValueError("缺少定剪片段")
    elapsed = Decimal(0)
    frames = set()
    for i, cut in enumerate(cuts):
        length = Decimal(str(cut["out"])) - Decimal(str(cut["in"]))
        if length <= 0:
            raise ValueError("切段时长必须为正")
        if i:
            frames.add(int((elapsed * 30).to_integral_value(rounding=ROUND_HALF_UP)))
        elapsed += length
    jumps = shots["jumps"]
    if any(type(i) is not int for i in jumps) or len(set(jumps)) != len(jumps):
        raise ValueError("景别硬切须为不重复的整数帧")
    exceptions = shots.get("exceptions", {})
    if any(
        not isinstance(reason, str) or not reason.strip()
        for reason in exceptions.values()
    ):
        raise ValueError("请注明例外原因")
    skipped = set(map(int, exceptions))
    actual = set(jumps)
    return {
        "missing": sorted(frames - actual - skipped),
        "extra": sorted(actual - frames),
        "invalidExceptions": sorted((skipped - frames) | (skipped & actual)),
    }


def transcript(rows):
    lines = [
        re.sub(r"\[([^\]]+)\]", r"\1", r["text"].strip())
        for r in rows
        if r["text"].strip()
    ]
    if not lines:
        raise ValueError("没有字幕正文")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "text"])
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    data = json.loads(args.source.read_text())
    if args.action == "check":
        result = check(data, json.loads(args.target.read_text()))
        print(json.dumps(result))
        raise SystemExit(int(any(result.values())))
    body = transcript(data)
    with args.target.open("x", encoding="utf-8") as output:
        output.write(body)
