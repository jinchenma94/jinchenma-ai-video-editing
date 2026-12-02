"""生成本仓库的原创短音效，标准库即可运行。没有采样或外部录音。"""

import wave
from array import array
from math import exp, pi, sin
from pathlib import Path
from random import Random

RATE = 44100
# (onset, duration, frequency, end frequency, gain, noise mix)
SOUNDS = {
    "click": [(0, 0.055, 1150, 560, 0.5, 0.42)],
    "pop": [(0, 0.16, 580, 126, 0.64, 0.03)],
    "whoosh-short": [(0, 0.23, 430, 1800, 0.38, 0.85)],
    "typing": [
        (t, 0.037, 800 + 125 * i, 340, 0.35, 0.65)
        for i, t in enumerate((0, 0.063, 0.16, 0.23))
    ],
    "confirm": [(0, 0.11, 660, 665, 0.45, 0.02), (0.085, 0.18, 990, 995, 0.4, 0.01)],
    "error": [(0, 0.14, 400, 280, 0.37, 0.03), (0.13, 0.20, 290, 188, 0.39, 0.03)],
    "ping": [(0, 0.26, 1450, 1410, 0.30, 0)],
    "chime": [(0, 0.2, 740, 740, 0.35, 0), (0.095, 0.24, 1110, 1110, 0.28, 0)],
    "stamp": [(0, 0.12, 235, 78, 0.55, 0.42)],
    "step": [(0, 0.09, 240, 160, 0.4, 0.18)],
    "level-up": [
        (i * 0.066, 0.09, f, f, 0.25, 0) for i, f in enumerate((440, 554, 660, 880))
    ],
    "coin": [(0, 0.085, 1046, 1046, 0.32, 0), (0.074, 0.22, 1568, 1568, 0.26, 0)],
    "impact": [(0, 0.18, 160, 62, 0.45, 0.38)],
}
# Alternate cues for specific actions; never layer all of them on a scene.
SOUNDS.update(
    {
        "key-press": [(0, 0.075, 690, 270, 0.41, 0.55)],
        "bubble": [(0, 0.11, 360, 790, 0.33, 0.02)],
        "notification": [(0, 0.19, 830, 840, 0.29, 0.01)],
        "water-drop": [(0, 0.28, 760, 1970, 0.34, 0.02)],
        "comic-pause": [(0, 0.19, 158, 76, 0.30, 0.28)],
        "tap": [(0, 0.074, 740, 242, 0.42, 0.28)],
        "comic-croak": [
            (0, 0.10, 300, 155, 0.31, 0.22),
            (0.102, 0.10, 249, 135, 0.25, 0.18),
        ],
        "quick-exit": [(0, 0.25, 1300, 240, 0.23, 0.35)],
        "double-exit": [
            (0, 0.13, 1100, 280, 0.23, 0.32),
            (0.115, 0.18, 1340, 205, 0.19, 0.32),
        ],
        "idea": [(0, 0.13, 900, 1530, 0.23, 0.3), (0.10, 0.15, 1790, 1790, 0.26, 0.02)],
        "sting": [(0, 0.19, 880, 176, 0.36, 0.30)],
        "payment": [
            (0, 0.14, 587, 587, 0.35, 0.01),
            (0.12, 0.20, 880, 880, 0.31, 0.01),
        ],
        "coin-roll": [
            (i * 0.047, 0.09, 1380 - 75 * i, 1740 - 75 * i, 0.21, 0) for i in range(7)
        ],
        "glitch": [
            (i * 0.043, 0.022, 205 + 190 * i, 100, 0.28, 0.68) for i in range(5)
        ],
        "sweep": [(0, 0.60, 230, 1780, 0.32, 0.78)],
    }
)


def synth(name, notes, dest):
    samples = array("h")
    rng = Random(name)
    for frame in range(int(max(t + d for t, d, *_ in notes) * RATE)):
        sample = 0
        for onset, duration, f0, f1, gain, noise in notes:
            t = frame / RATE - onset
            if 0 <= t < duration:
                phase = 2 * pi * (f0 * t + (f1 - f0) * t * t / (2 * duration))
                env = (
                    min(1, t / 0.003)
                    * exp(-4 * t / duration)
                    * min(1, (duration - t) / 0.009)
                )
                sample += (
                    gain * env * ((1 - noise) * sin(phase) + noise * rng.uniform(-1, 1))
                )
        samples.append(round(32767 * max(-1, min(1, sample))))
    with wave.open(str(dest / (name + ".wav")), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(samples.tobytes())


if __name__ == "__main__":
    dest = Path(__file__).resolve().parents[1] / "assets/sfx"
    dest.mkdir(exist_ok=True)
    for name, notes in SOUNDS.items():
        synth(name, notes, dest)
