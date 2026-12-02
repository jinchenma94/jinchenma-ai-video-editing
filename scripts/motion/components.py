"""暗黑科技风组件。场景参数来自用户审定的 JSON，字幕和人物媒体独立叠加。"""

from math import pi

from .drawing import (
    BLUE,
    GOLD,
    MINT,
    MUTED,
    RED,
    WHITE,
    box,
    circle,
    cue,
    grid,
    group,
    label,
    line,
    rect,
)


def camera(s):
    items = s["items"]
    nodes = []
    for i, item in enumerate(items):
        x = 120 + i * 270
        if i:
            nodes.append(line(x - 70, 265, x, 265, GOLD))
        nodes.append(cue(box(x, 210, 200, 106, item), i if s["id"] == "C1b" else 0))
    return group(*nodes, data_camera=s["id"], data_nodes=len(items))


def flip(s):
    return ""  # Two CSS 3D faces are mounted outside SVG in project.py.


def flowing(s):
    parts = [rect(80, 232, 840, 84), line(122, 274, 875, 274, GOLD)]
    for i, item in enumerate(s["items"]):
        x = 122 + 753 * i / max(1, len(s["items"]) - 1)
        parts += [
            cue(
                circle(x, 274, 13, MINT)
                + label(x, 362 if i % 2 else 196, item, 30, anchor="middle", width=190),
                i,
            )
        ]
    return "".join(parts) + circle(122, 274, 9, WHITE, data_travel=753)


def sections(s):
    return group(grid(s["items"], focus=s.get("focus", 0)), data_chapter="") + cue(
        label(940, 428, s["items"][s.get("focus", 0)], 28, GOLD, "end"), len(s["items"])
    )


def progress_ring(x, y, r, value, color=GOLD, maximum=100):
    length = 2 * pi * r
    return group(
        circle(x, y, r, "none", stroke="#454b54", stroke_width=17),
        circle(
            x,
            y,
            r,
            "none",
            stroke=color,
            stroke_width=17,
            stroke_linecap="round",
            stroke_dasharray=length,
            stroke_dashoffset=length,
            transform=f"rotate(-90 {x} {y})",
            data_arc=length * (1 - value / maximum),
        ),
    )


def number(s):
    v = s["values"][0]
    return group(
        label(500, 320, v, 160, GOLD, "middle", data_count=v),
        label(500, 400, s.get("unit", ""), 38, MUTED, "middle"),
        data_badge="",
    )


def ratio(s):
    v = s["values"][0]
    return progress_ring(500, 277, 130, v) + label(
        500, 300, f"{v:g}%", 75, WHITE, "middle"
    )


def rows(s):
    items = s["items"]
    selected = s.get("focus", len(items) - 1)
    h = min(85, 300 / len(items) - 8)
    groups = []
    for i, item in enumerate(items):
        y = 135 + i * (h + 8)
        body = box(
            75, y, 850, h, item, BLUE if i != selected else GOLD, min(35, h * 0.55)
        )
        groups.append(cue(body, i, data_selected="yes" if i == selected else "no"))
    return group(*groups, data_message="")


def paper(s):
    items = s["items"]
    out = [rect(65, 131, 870, 306, "#f3f1e9", "#fffffe", 13)]
    for i, item in enumerate(items):
        y = 159 + i * (244 / max(len(items), 1))
        if i == s.get("focus", len(items) - 1):
            out.append(cue(rect(91, y, 815, 44, "#ffe09c", "none", 5), i))
        out.append(cue(label(105, y + 33, item, 32, "#22272b", width=782), i, "write"))
        if s["id"] == "B3" and i == 0:
            out.append(cue(line(100, y + 20, 835, y + 20, RED, 4), 1))
    if s["id"] == "B3":
        out.append(
            cue(
                group(
                    rect(728, 352, 162, 60, "#143d30", MINT, 8),
                    label(807, 393, s.get("stamp", "定稿"), 32, MINT, "middle", 136),
                ),
                len(items),
                "stamp",
            )
        )
    return "".join(out)


def bars(s):
    items, values = s["items"], s["values"]
    maximum = max(values) or 1
    indices = (
        sorted(range(len(values)), key=lambda i: -values[i])
        if s["id"] == "B6"
        else range(len(values))
    )
    parts = []
    for k, i in enumerate(indices):
        y = 153 + k * (248 / len(items))
        parts.append(
            cue(
                group(
                    label(55, y + 20, items[i], 29, width=190),
                    rect(
                        248,
                        y,
                        520 * values[i] / maximum,
                        26,
                        GOLD if values[i] == maximum else BLUE,
                        "none",
                        8,
                        data_grow="",
                    ),
                    label(
                        795, y + 23, f"{values[i]:g}{s.get('unit', '')}", 28, width=155
                    ),
                ),
                k,
            )
        )
    if s["id"] == "B5" and values[0] > 0:
        parts.append(
            cue(
                label(939, 427, f"{values[1] / values[0]:.2g} ×", 48, MINT, "end"),
                len(items),
            )
        )
    return "".join(parts)


def steps(s):
    items = s["items"]
    n = len(items)
    w = 880 / n
    out = [line(72, 307, 925, 307, "#5a606a", 3)]
    for i, item in enumerate(items):
        x = 59 + i * w
        out.append(
            cue(
                group(
                    rect(x, 196, w - 14, 140),
                    label(x + 15, 238, f"{i + 1:02}", 28, GOLD),
                    label(x + (w - 14) / 2, 300, item, 36, WHITE, "middle", w - 36),
                ),
                i,
            )
        )
    return "".join(out)


def hub(s):
    items = s["items"]
    join = s["id"] == "B11"
    cx = 500
    parts = [cue(box(300, 130, 400, 88, s["text"], GOLD), len(items) if join else 0)]
    for i, item in enumerate(items):
        x = 72 + (i + 0.5) * 850 / len(items)
        branch = line(cx, 219, x, 326, BLUE, 4)
        leaf = box(x - 410 / len(items), 320, 820 / len(items), 79, item, MINT, 33)
        parts.append(cue(branch + leaf, i if join else i + 1))
    return "".join(parts)


def layers(s):
    parts = []
    for i, t in enumerate(s["items"]):
        r = 52 + 20 * i
        parts.append(
            cue(
                circle(
                    340,
                    280,
                    r,
                    "none",
                    stroke=[GOLD, BLUE, MINT][i % 3],
                    stroke_width=6,
                )
                + label(590, 170 + 42 * i, t, 32, width=345),
                i,
                "pulse",
            )
        )
    return "".join(parts)


def timers(s):
    parts = []
    mx = max(s["values"]) or 1
    for i, (name, v) in enumerate(zip(s["items"], s["values"])):
        x = [289, 710][i]
        parts.append(
            cue(
                progress_ring(x, 266, 91, v, [BLUE, GOLD][i], mx)
                + label(x, 286, v, 52, WHITE, "middle", data_count=v)
                + label(
                    x, 409, name + " " + s.get("unit", ""), 33, MUTED, "middle", 390
                ),
                i,
            )
        )
    return "".join(parts)


def trim(s):
    a, b, c = s["items"]
    return group(
        box(60, 215, 260, 101, a, MINT),
        box(365, 215, 260, 101, b, RED),
        box(672, 215, 260, 101, c, MINT),
        data_trim="",
    ) + cue(line(381, 263, 613, 263, RED, 5), 1)


def trend(s):
    values = s["values"]
    labels = s["items"]
    lo = min(values)
    hi = max(values)
    n = len(values)
    points = [
        (94 + i * 802 / (n - 1), 340 - 160 * (v - lo) / (hi - lo or 1))
        for i, v in enumerate(values)
    ]
    parts = [
        line(94, 350, 900, 350),
        label(916, 149, s.get("unit", ""), 25, MUTED, "end"),
    ]
    for i, (x, y) in enumerate(points):
        path = (
            line(
                *points[i - 1],
                x,
                y,
                GOLD,
                6,
                pathLength=1,
                stroke_dasharray="1",
                data_draw="",
            )
            if i
            else ""
        )
        parts.append(
            cue(
                path
                + circle(x, y, 9, MINT)
                + label(x, 394, labels[i], 24, MUTED, "middle", 800 / n)
                + label(x, y - 16, values[i], 28, WHITE, "middle")
                + (
                    circle(x, y, 19, "none", stroke=GOLD, stroke_width=3)
                    if i == s.get("focus", n - 1)
                    else ""
                ),
                i,
            )
        )
    return "".join(parts)


def dots(s):
    v = s["values"][0]
    parts = [
        circle(
            77 + (i % 20) * 30,
            193 + (i // 20) * 39,
            10,
            MINT if i < round(v) else "#4a4e58",
            data_dot=i if i < round(v) else None,
        )
        for i in range(100)
    ]
    return "".join(parts) + label(812, 300, f"{v:g}%", 78, GOLD, "middle", 235)


def info(s):
    kind = s.get("kind", "定义")
    color = {"定义": BLUE, "例子": MINT, "结论": GOLD, "警告": RED}[kind]
    return cue(
        group(
            rect(60, 157, 880, 215),
            rect(60, 173, 7, 182, color, "none"),
            label(104, 224, kind, 32, color),
            label(104, 308, s["items"][0], 55, width=782),
        )
    )


def pipeline(s):
    return group(
        box(65, 184, 252, 145, s["items"][0], BLUE),
        line(319, 259, 644, 259, BLUE, 8),
        rect(648, 160, 257, 190),
        rect(661, 190, 231, 145, MINT, "none", 10, data_fill=""),
        label(777, 397, s["items"][-1], 35, WHITE, "middle", 255),
        circle(326, 259, 13, GOLD, data_travel=310),
    )


def document_count(s):
    return paper(s) + label(
        850, 405, s["values"][0], 55, "#223e34", "end", data_count=s["values"][0]
    )


def evidence(s):
    return group(
        rect(105, 158, 790, 223),
        label(151, 229, s["items"][0], 40, width=692),
        rect(150, 260, 696, 84, "#f3f1e9", "none", 12),
        label(
            803, 324, f"{s['values'][0]:g} {s.get('unit', '')}", 54, "#273530", "end"
        ),
    )


def keywords(s):
    items = s["items"]
    selected = s.get("highlights", [s.get("focus", len(items) - 1)])
    cols = min(3, len(items))
    rows = (len(items) + cols - 1) // cols
    w = 910 / cols - 15
    h = min(120, 278 / rows - 12)
    parts = []
    for i, item in enumerate(items):
        x = 48 + (i % cols) * (w + 15)
        y = 148 + (i // cols) * (h + 12)
        parts.append(group(box(x, y, w, h, item, BLUE), data_item=i))
        if i in selected and not s.get("pattern"):
            parts.append(
                cue(
                    rect(x, y, w, h, "none", GOLD, 17, stroke_width=5),
                    selected.index(i) + 1,
                )
            )
    return "".join(parts)


def tags(s):
    parts = []
    for i, value in enumerate(s["items"]):
        w = 870 / len(s["items"])
        x = 62 + i * w
        parts.append(
            cue(
                rect(x, 225, w - 10, 90, "#25353e", MINT, 44)
                + label(x + (w - 10) / 2, 283, value, 36, WHITE, "middle", w - 30),
                i,
                "pulse",
            )
        )
    return "".join(parts)


def decision(s):
    return steps(s) + cue(
        label(930, 420, s.get("result", s["items"][-1]), 42, MINT, "end", 850),
        len(s["items"]),
    )


def ai_steps(s):
    return (
        cue(box(78, 120, 844, 62, s.get("prompt", s["text"]), BLUE, 30))
        + steps(s)
        + cue(
            label(922, 424, s.get("result", s["items"][-1]), 42, MINT, "end", 818),
            len(s["items"]),
        )
    )


COMPONENTS = {
    "C1a": camera,
    "C1b": camera,
    "C2": lambda s: grid(s["items"]) if s.get("items") else "",
    "C3": flip,
    "C4": flowing,
    "C5a": lambda s: group(
        keywords(s) if s.get("pattern") else grid(s["items"], wall=True), data_wall=""
    ),
    "C5b": keywords,
    "A1": lambda s: "",
    "A2": sections,
    "A3": tags,
    "A4": number,
    "A5": evidence,
    "A6": lambda s: "",
    "A7": decision,
    "A8": ratio,
    "A9": lambda s: "",
    "B1": rows,
    "B2": paper,
    "B3": paper,
    "B4": document_count,
    "B5": bars,
    "B6": bars,
    "B7": steps,
    "B8": ai_steps,
    "B9": pipeline,
    "B10": hub,
    "B11": hub,
    "B12": layers,
    "B13": timers,
    "B14": trim,
    "B15": trend,
    "B16": lambda s: "",
    "B17": dots,
    "B18": info,
}
