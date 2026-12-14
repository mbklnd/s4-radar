# SPDX-License-Identifier: GPL-3.0-only
"""RADAR factory wavetables as closed forms of (phase x, position p), both 0..1.

picture.glsl repeats these formulas so the screen draws the frames that play.
Keep the two in step when editing either.
"""
from math import asin, atan2, cos, floor, pi, sin, tanh

TAU = 2 * pi
FRAMES, SIZE = 16, 128
NAMES = ("SawSq", "Formant", "Pulse", "Organ", "Bell", "Harm", "Fold", "Digital")


def wave(index, x, p):
    t = TAU * x
    s = sin(t)
    if index == 0:    # saw to rounded square
        saw = atan2(.9 * s, 1 - .9 * cos(t)) / asin(.9)
        return saw + (tanh(4 * s) / tanh(4) - saw) * p
    if index == 1:    # windowed sine sweeping up through the formants
        return 1.2 * sin(t * (1 + 7 * p)) * (1 - x) * (1 - x)
    if index == 2:    # pulse width
        return tanh(6 * (s - (2 * p - 1) * .9))
    if index == 3:    # drawbars fading through harmonics 2, 3, 4, 6, 8
        y = .6 * s
        for k, h in enumerate((2, 3, 4, 6, 8)):
            y += max(0, 1 - abs(4 * p - k)) * sin(h * t)
        return .62 * y
    if index == 4:    # FM bell, ratio 3
        return sin(t + (.3 + 4 * p) * sin(3 * t))
    if index == 5:    # one harmonic at a time over the fundamental
        h = 1 + 7 * p
        n = floor(h)
        return .8 * (.5 * s + .7 * ((1 - (h - n)) * sin(n * t) + (h - n) * sin((n + 1) * t)))
    if index == 6:    # wavefolder
        return sin(pi / 2 * (1 + 6 * p) * s)
    if index == 7:    # coarse steps
        q = 8 - 6.5 * p
        return max(-1, min(1, floor((s + .35 * p * sin(5 * t)) * q + .5) / q))
    return s          # the Capture table before the first grab


def cycle(index, p):
    """One frame: zero mean, peak .9."""
    data = [wave(index, i / SIZE, p) for i in range(SIZE)]
    mean = sum(data) / SIZE
    data = [v - mean for v in data]
    peak = max(1e-9, max(abs(v) for v in data))
    return [.9 * v / peak for v in data]
