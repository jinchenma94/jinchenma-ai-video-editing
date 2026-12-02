"""在 1000 × 500 的设计画布上生成可逐帧寻址的 SVG。"""

from html import escape
from math import ceil
from unicodedata import east_asian_width

GOLD = "#f4bd36"
MINT = "#73dfbb"
BLUE = "#91b8ff"
RED = "#ff8589"
WHITE = "#f4f5f7"
MUTED = "#b0b7c2"
GLASS = "url(#glass)"


def el(tag, body="", **attrs):
    pairs = " ".join(
        f'{key.replace("_", "-")}="{escape(str(value), quote=True)}"'
        for key, value in attrs.items()
        if value is not None
    )
    return f"<{tag} {pairs}>{body}</{tag}>"


def group(*children, **attrs):
    return el("g", "".join(children), **attrs)


def rect(x, y, w, h, fill=GLASS, stroke="#727986", radius=17, **attrs):
    return el(
        "rect",
        x=x,
        y=y,
        width=w,
        height=h,
        rx=radius,
        fill=fill,
        stroke=stroke,
        **attrs,
    )


def line(x1, y1, x2, y2, color=MUTED, weight=3, **attrs):
    return el(
        "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=weight, **attrs
    )


def circle(x, y, r, fill, **attrs):
    return el("circle", cx=x, cy=y, r=r, fill=fill, **attrs)


def label(x, y, value, size=36, color=WHITE, anchor="start", width=900, **attrs):
    value = str(value)
    units = sum(1 if east_asian_width(c) in "FWA" else 0.58 for c in value)
    return el(
        "text",
        escape(value),
        x=x,
        y=y,
        fill=color,
        text_anchor=anchor,
        font_size=min(size, width / max(1, units)),
        font_weight=650,
        **attrs,
    )


def cue(body, index=0, motion="rise", **attrs):
    return group(body, data_cue=index, data_motion=motion, **attrs)


def box(x, y, w, h, text, accent=GOLD, size=38):
    return group(
        rect(x, y, w, h),
        rect(x + 2, y + 16, 5, h - 32, accent, "none", 2),
        label(
            x + w / 2, y + h / 2 + size * 0.3, text, size, anchor="middle", width=w - 28
        ),
    )


def grid(items, *, focus=None, wall=False):
    cols = min(3, len(items))
    rows = ceil(len(items) / cols)
    w = 910 / cols - 15
    h = min(120, 278 / rows - 12)
    parts = []
    for i, text in enumerate(items):
        x, y = 48 + (i % cols) * (w + 15), 148 + (i // cols) * (h + 12)
        body = box(x, y, w, h, text, MINT if wall else GOLD)
        if focus == i:
            body += cue(
                rect(x, y, w, h, "none", GOLD, 17, stroke_width=4), len(items), "pulse"
            )
        parts.append(cue(body, i if not wall else 0))
    return "".join(parts)
