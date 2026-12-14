"""八月標本 / print animation. Layout coordinates 1600 x 900, raster 1920 x 1080."""

import bisect, subprocess, sys
from functools import lru_cache
from math import sin, cos, pi, exp
import numpy as np
import skia as sk
from PIL import Image
from pathlib import Path
from skia import Rect, Paint, Path as Curve

W, H = 1920, 1080
buffer = np.empty((H, W, 4), np.uint8)
surface = sk.Surface(buffer)
c = surface.getCanvas()
c.scale(1.2, 1.2)
INK = 0xFF171328
PINK = 0xFFFF1479
BLUSH = 0xFFFFBEDC
WHITE = 0xFFFFF9F3
RED = 0xFFD50759
VIOLET = 0xFF5435B6
BASE = "/usr/share/fonts/opentype/noto/"
faces = [
    sk.Typeface.MakeFromFile(BASE + "Noto" + name + ".ttc", i)
    for name, i in [
        ("SerifCJK-Bold", 0),
        ("SansCJK-Bold", 0),
        ("SansCJK-Regular", 2),
        ("SerifCJK-Regular", 0),
    ]
]


@lru_cache(None)
def font(n, f):
    a = sk.Font(faces[f], n)
    a.setSubpixel(True)
    a.setHinting(sk.FontHinting.kNone)
    return a


def pen(col, w=0, op=1):
    p = Paint(AntiAlias=True, Color=col)
    if w:
        p.setStyle(Paint.kStroke_Style)
        p.setStrokeWidth(w)
    p.setAlphaf(max(0, min(1, op)))
    return p


def text(s, x, y, n, col, f=0, stroke=0, op=1):
    a = font(int(n), f)
    c.drawString(s, x - a.measureText(s) / 2, y + n * 0.366, a, pen(col, stroke, op))


def box(x, y, w, h, col, op=1):
    c.drawRect(Rect.MakeXYWH(x - w / 2, y - h / 2, w, h), pen(col, 0, op))


def line(x, y, a, b, col, w=1, op=1):
    c.drawLine(x, y, a, b, pen(col, w, op))


def ring(x, y, r, col, w=1, op=1):
    c.drawCircle(x, y, r, pen(col, w, op))


def pivot(x, y, deg):
    c.save()
    c.translate(x, y)
    c.rotate(deg)


@lru_cache(None)
def art(i):
    # Chroma matte for the generated plates. Recover edge colour without green spill.
    p = min(i, 5) if i < 9 else 6
    a = np.asarray(Image.open(f"plates/{p}.png").convert("RGB"))
    if i >= 5:
        h, w = a.shape[:2]
        q = (i - 5) % 4
        x = q % 2 * (w // 2)
        y = q // 2 * (h // 2)
        if i < 9:
            l, u, r, b = [
                (0, 10, 650, 580),
                (662, 10, 1254, 600),
                (30, 603, 429, 1254),
                (444, 703, 1254, 1232),
            ][i - 5]
            a = a[u:b, l:r]
        else:
            a = a[y + 3 : y + h // 2 - 3, x + 3 : x + w // 2 - 3]
    rgb = a.astype("float32")
    if i < 9:
        d = rgb[:, :, 1] - np.maximum(rgb[:, :, 0], rgb[:, :, 2])
        alpha = np.clip(1 - (d - 5) / 215, 0, 1)
        rgb[:, :, 1] = np.minimum(rgb[:, :, 1], (rgb[:, :, 0] + rgb[:, :, 2]) / 2 + 2)
        rgb = np.minimum(255, rgb / np.maximum(alpha[:, :, None], 0.01))
    else:
        alpha = np.ones(a.shape[:2])
    rgba = np.dstack([rgb, 255 * alpha]).astype("uint8")
    return sk.Image.fromarray(
        rgba,
        colorType=sk.ColorType.kRGBA_8888_ColorType,
        alphaType=sk.AlphaType.kUnpremul_AlphaType,
    ).makeRasterImage()


def plate(i, x, y, w, angle=0, op=1, tint=None):
    img = art(i)
    h = w * img.height() / img.width()
    pivot(x, y, angle)
    p = pen(WHITE, 0, op)
    if tint:
        p.setColorFilter(sk.ColorFilters.Blend(tint, sk.BlendMode.kSrcIn))
    c.drawImageRect(
        img,
        Rect.MakeXYWH(-w / 2, -h / 2, w, h),
        sk.SamplingOptions(sk.FilterMode.kLinear),
        p,
    )
    c.restore()


rng = np.random.default_rng(831)
dust = rng.random((160, 5)).tolist()
noise = np.zeros((H, W, 4), np.uint8)
noise[:, :, 3] = rng.integers(0, 24, (H, W))
paper = sk.Image.fromarray(noise, colorType=sk.ColorType.kRGBA_8888_ColorType)


def petals(t, col, count):
    for a, b, r, v, q in dust[:count]:
        x = (1720 * a + t * (21 + 70 * r) + 30 * sin(t + v * 7)) % 1720 - 60
        y = (1000 * b + t * (20 + 55 * v)) % 1000 - 50
        z = 2 + q**4 * 17
        pivot(x, y, 360 * v + t * (52 * r - 16))
        c.scale(z, z * (0.25 + 0.7 * abs(sin(t * 2 + v * 10))))
        c.drawPath(
            Curve()
            .moveTo(0, 1)
            .quadTo(-1.2, 0, -0.35, -1.2)
            .lineTo(0, -0.85)
            .lineTo(0.38, -1.17)
            .quadTo(0.94, 0.08, 0, 1),
            pen(col),
        )
        c.restore()


def thread(t, col, y=560, sw=4, amp=1):
    # A single continuous cubic spline unwinds across the proscenium
    a = sin(2.1 * t) * amp
    b = cos(t * 1.1) * amp
    p = Curve().moveTo(-60, y + 115 * a)
    p.cubicTo(250, y - 270 * b, 416, y + 330 * a, 700, y)
    p.cubicTo(820, y - 200 * b, 815, y + 170 * a, 960, y + 50 * a)
    p.cubicTo(1230, y + 330 * b, 1440, y - 300 * a, 1660, y - 125 * b)
    c.drawPath(p, pen(col, sw))


def dial(t, x, y, r, col, full):
    ring(x, y, r, col, 1.4)
    ring(x, y, r - 9, col, 0.8)
    pivot(x, y, t * 6)
    for i in range(48):
        line(0, r - 4, 0, r + (17 if i % 6 == 0 else 4), col, 1.3)
        if i % 12 == 0:
            box(0, r + 22, 7, 7, col)
        c.rotate(7.5)
    c.restore()
    if full:
        for i in range(3):
            pivot(x, y, i * 60 - t * 10)
            c.drawOval(
                Rect.MakeXYWH(-r * 1.52, -0.34 * r, r * 3.04, r * 0.68),
                pen(col, 1.4, 0.84),
            )
            ring(r * 1.52, 0, 7, col, 0)
            c.restore()


def cross(x, y, col):
    line(x - 12, y, x + 12, y, col, 1.7)
    line(x, y - 12, x, y + 12, col, 1.7)


def stamp(title, x, y, n, fg, bg, degrees=0):
    pivot(x, y, degrees)
    box(0, 0, len(title) * n + n * 0.82, n * 1.42, bg)
    text(title, 0, -n * 0.04, n, fg)
    c.restore()


# On-screen lines split by meaning, read from the right in vertical layouts.
words = [a.strip().split(" ") for a in open("lyrics.txt")]
starts = [int(x[0]) for x in words] + [203]
division = [
    4,
    4,
    5,
    5,
    4,
    3,
    0,
    7,
    4,
    6,
    6,
    4,
    3,
    4,
    5,
    2,
    7,
    1,
    4,
    3,
    8,
    6,
    6,
    6,
    4,
    3,
    0,
    3,
    6,
    7,
    5,
    2,
    7,
    4,
    1,
    4,
    0,
    5,
    5,
    1,
    3,
    4,
    5,
    2,
    4,
    4,
    1,
    4,
    1,
    7,
    4,
    3,
    3,
    3,
    4,
]
for key, val in {4: 5, 12: 2, 20: 6, 22: 5, 28: 5, 37: 6, 40: 2, 51: 2, 52: 5}.items():
    division[key] = val
# S = dark-on-rose, M = magenta, N = night, W = ivory, V = violet
# H mounted wings, P profile, K suspended, R reaching, F free, E eyes, X type card
score = """
6S PS KS 6W PW 7S XN KS
HM EM RM HW PN XW KN HM RW HW FS
PS 7W KV RM KS PN 5W XN 7S
KV PN KN HV RN KN 5N
RM XM HM RN HM EN XM KM RM HW RW FS FW
HW 7S PS 5W 6S EW FW
""".split()
assert len(score) == len(division) == len(words)
pal = {
    "S": (BLUSH, INK, PINK),
    "M": (PINK, INK, WHITE),
    "N": (INK, WHITE, PINK),
    "W": (WHITE, INK, PINK),
    "V": (VIOLET, WHITE, BLUSH),
}
beat = 60 / 153


def snap(t):
    return 0.135 + round((t - 0.135) / beat) * beat


hits, strength = np.loadtxt("hits.txt").T


def strike(t):
    k = bisect.bisect(hits, t) - 1
    return 0 if k < 0 else min(1, strength[k] / 65) * exp(-11 * (t - hits[k]))


def title(t, end=False):
    c.clear(WHITE if end else BLUSH)
    x = 1140 if not end else 1025
    if not end:
        ring(x, 415, 485, PINK, 0)
        dial(t, x, 416, 504, INK, False)
        plate(0, x, 504 + 5 * sin(t), 983)
        thread(t, INK, 720, 2)
    else:
        ring(x, 450, 260, BLUSH, 0)
        dial(t, x, 450, 294, INK, False)
        plate(5, x, 445, 535, 4 * sin(t))
    petals(t, PINK, 48 if not end else 10)
    pivot(342, 383, -7 if not end else 0)
    text("刹那", -6, 12, 257, PINK)
    text("刹那", 0, 0, 257, INK)
    box(-25, -169, 468, 2, INK)
    text("八　月　標　本　　　　*　　　　〇　八　三　一", -25, -200, 23, INK)
    stamp("、夏が終わっていく", 0, 188, 56, WHITE, INK)
    text("こ は な ら む", 0, 290, 32, INK)
    c.restore()


def eye(t, d, mode):
    blink = (d + 0.04) % 2.75
    pose = (
        11
        if 0.26 < blink < 0.42
        else 10 if 0.18 < blink < 0.51 else 12 if mode == 40 else 9
    )
    if mode == 53:
        pose = 11 if d < 0.72 else 9
    c.save()
    h = 310 if mode != 53 else 450
    c.clipRect(Rect.MakeXYWH(0, 416 - h / 2, 1600, h))
    plate(pose, 800, 416 + 0.105 * 1630, 1630)
    c.restore()
    line(0, 413 - h / 2, 1600, 413 - h / 2, PINK, 6)
    line(0, 419 + h / 2, 1600, 419 + h / 2, PINK, 6)


def character(i, x, y, w, t, shade, offset=0):
    if offset:
        plate(i, x - offset, y + offset, w, tint=shade)
    plate(i, x, y, w)


def phrase(s, x, y, size, fg, bg, ac, d, span, vertical=True, rot=0, highlight=True):
    pivot(x, y, rot)
    for k, ch in enumerate(s):
        phase = max(0, min(1, (d - min(0.42, span * 0.2) * k / len(s)) / 0.16))
        if not phase:
            continue
        delay = 1 - (1 - phase) ** 3
        u = (k - (len(s) - 1) * 0.5) * size * 1.12
        px, py = (0, u) if vertical else (u, 0)
        px += size * 0.4 * (1 - delay)
        focus = highlight and ch in "夏愛涙心花夢嵐空"
        if focus:
            box(px, py, size * 1.06, size * 1.06, fg, phase)
        text(ch, px, py - size * 0.042, size, bg if focus else fg, 0, 0, phase)
    c.restore()


def burst(t, fg, num=24):
    pivot(800, 423, t * 2)
    for i in range(num):
        line(0, 312 + 55 * sin(i + 4 * t), 0, 950, fg, 1 + (i % 3) * 1.6, 0.75)
        c.rotate(360 / num)
    c.restore()


def ribbon_word(s, t, y, color):
    phrase(
        s,
        800,
        y,
        min(138, 1360 / (1.12 * len(s))),
        color,
        INK,
        PINK,
        t,
        2,
        False,
        0,
        False,
    )


def interlude(t):
    # From a pinned specimen to a row of independently tilting wings.
    u = t - 139
    m = int((t - snap(139)) / beat)
    c.clear(INK)
    if u < 4.7:
        for k in range(9):
            x = (k - 4) * 216 + 800
            e = sin(2 * u + k * 0.74)
            line(x, 0, x, 428 + 115 * e, WHITE, 1)
            plate(5, x, 428 + 115 * e, 193, 13 * e, tint=PINK if k == 4 else None)
        stamp("八 月 標 本", 800, 735, 46, INK, BLUSH)
    elif u < 9.4:
        for k in range(3):
            x = 800 + 515 * (k - 1)
            box(x, 450, 499, 635, BLUSH if k != 1 else PINK)
            c.save()
            c.clipRect(Rect.MakeXYWH(x - 249, 133, 498, 634))
            pict = [6, 7, 5, 8, 3, 0][(k + m // 2) % 6]
            plate(pict, x, 450, 525 if pict != 0 else 820, 4 * sin(t + k))
            c.restore()
        thread(t, WHITE, 450, 3.5)
    else:
        eye(t, u - 9.4, 40)
        for x in [260, 1340]:
            cross(x, 112, WHITE)
            cross(x, 802, WHITE)


def compose(t, j):
    _, jp, zh = words[j]
    jp = jp.replace("　", "")
    cut = division[j]
    a, b = jp[:cut], jp[cut:]
    age = t - starts[j]
    span = starts[j + 1] - starts[j]
    v = age / span
    kind, scheme = score[j]
    bg, fg, ac = pal[scheme]
    pulse = strike(t)
    c.clear(bg)
    # The same visual rhyme returns at three different intensities.
    if kind == "X":
        burst(t, ac, 32)
        ring(800, 430, 378, bg, 0)
        ring(800, 430, 378, fg, 2.3)
        if j == 36:
            phrase(
                jp,
                800,
                405,
                258 + int(35 * exp(-age * 11)),
                WHITE,
                INK,
                PINK,
                age,
                span,
                False,
                -6,
                False,
            )
        else:
            ribbon_word(jp, age, 417, fg)
    elif kind == "E":
        eye(t, age, j)
        phrase(
            jp, 800, 695, min(97, 1290 / (1.12 * len(jp))), fg, bg, ac, age, span, False
        )
    else:
        # Side columns open from the right. On long notes, the printed icon grows behind the singer.
        large = {
            0: "花",
            4: "炎",
            8: "逢",
            10: "刹那",
            11: "愛",
            14: "弱",
            15: "刹那",
            16: "愛",
            17: "夏",
            21: "嵐",
            22: "越",
            23: "何",
            27: "炎",
            28: "心",
            30: "弱",
            31: "刹那",
            32: "愛",
            33: "？",
            34: "夏",
            35: "逢",
            37: "時",
            38: "刹那",
            39: "夏",
            42: "弱",
            43: "刹那",
            44: "愛",
            45: "愛",
            46: "夏",
            47: "愛",
            48: "夏",
            49: "空",
            54: "愛",
        }.get(j)
        if large and j != 4:
            if len(large) == 2:
                for k, ch in enumerate(large):
                    text(ch, 390 + 820 * k, 375, 690, ac, 0, 0, 0.95)
            elif kind == "K" or kind.isnumeric():
                text(large, 800, 394, 805, ac, 0, 0, 0.89)
            else:
                for x in [371, 1229]:
                    text(large, x, 390, 575, ac, 0, 2.5, 0.55)
        centered = kind != "P"
        xx = 800 if centered else 1072
        flip = 1 if j % 2 else -1
        if kind == "K":
            dial(t, 800, 418, 329, fg, j in (14, 28, 30, 42))
            for k in range(3):
                thread(t + k * 1.85, ac, 290 + k * 145, 2.1, 1.44)
            plate(3, 800 + 13 * sin(t), 391, 856, 0)
        if kind in "HRF":
            # The center stays still for long stretches; a second ink impression hits on the snare.
            if kind == "H":
                dial(t, xx, 423, 366, fg, False)
            if kind == "R":
                burst(t, fg, 28)
            i = {"H": 0, "R": 2, "F": 4}[kind]
            z = 1.0 if j not in [35, 39, 43, 45] else (1 if age < 1.39 else 1.12)
            w = (1010 if i == 0 else 965) * z
            if kind == "F":
                w = 1090
            if kind in "RF":
                for k in [-1, 1]:
                    line(xx + k * w / 2, 0, xx + k * w / 2, 900, fg, 2, 0.8)
            yy = w / 2 + (6 if i == 0 else -5)
            character(i, xx, yy, w, t, ac, 14 + int(5 * pulse))
            if kind != "F":
                thread(t, ac, 661, 4, 1.02)
        if kind == "P":
            ring(1092, 417, 392, ac, 0)
            dial(t, 1092, 417, 399, fg, False)
            plate(1, 1065, 540, 1080)
            thread(t, ac, 764, 3)
        if kind.isnumeric():
            i = int(kind)
            dial(t, 800, 423, 310, fg, i == 5)
            if i == 7:
                pivot(800, 0, 7 * sin(t * 2.5))
                plate(i, 0, 370, 510)
                c.restore()
            else:
                plate(i, 800, 429, 562 + 38 * sin(age * 0.75), 7 * sin(t * 1.6))
        petals(t, fg if scheme == "M" else ac, 18 if j < 35 else 47)
        if j in (17, 34, 39, 46, 48):
            phrase("夏", 182, 380, 229, fg, bg, ac, age, span, False, 0, False)
            phrase(b, 1435, 423, 84, fg, bg, ac, age - 0.10, span, True)
        else:
            sizes = [
                min(94 if kind in "HRF" else 80, 675 / (max(1, len(s)) * 1.12))
                for s in (a, b)
            ]
            for k, (s, size) in enumerate(zip([a, b], sizes)):
                x = [1430, 170][k] if centered else [425, 260][k]
                y = 404 if centered else 356 + 108 * k
                if kind in ("R", "F") or j in (10, 15, 31, 38, 43):
                    box(x, y, size * 1.36, size * (1.12 * len(s) + 0.56), fg)
                    phrase(
                        s,
                        x,
                        y,
                        size,
                        WHITE if scheme == "M" else bg,
                        fg,
                        ac,
                        age - 0.1 * k,
                        span,
                    )
                else:
                    phrase(s, x, y, size, fg, bg, ac, age - 0.1 * k, span)
    # Snap to an insert, leaving the vocal line readable in a new setting.
    insert = {
        5: (1.55, 8),
        7: (3.2, 0),
        16: (3.10, 8),
        17: (3.12, 5),
        23: (3.15, 8),
        27: (3.14, 1),
        28: (4.71, 0),
        32: (3.13, 8),
        33: (3.9, 3),
        38: (3.15, 0),
        45: (3.14, 8),
        46: (3.14, 4),
        54: (2.35, 4),
    }
    if j in insert and t >= snap(starts[j] + insert[j][0]):
        start = snap(starts[j] + insert[j][0])
        u = (t - start) / (starts[j + 1] - start)
        obj = insert[j][1]
        c.clear(INK if j != 54 else WHITE)
        c.save()
        c.clipRect(Rect.MakeXYWH(0, 132, 1600, 595))
        c.clear(WHITE if j in (46, 54) else BLUSH if j < 35 else PINK)
        if obj == 8:
            dial(t, 800, 439, 401, fg, True)
            plate(8, 800, 521, 1790 + 120 * u)
        elif obj == 5:
            for ix in range(5):
                plate(5, 160 + 320 * ix, 430 + 115 * sin(t * 1.7 + ix), 278)
        else:
            plate(
                obj,
                800,
                {"0": 910, "1": 654, "3": 951, "4": 801}[str(obj)],
                1710 + 80 * u,
            )
        c.restore()
        if j in (7, 28, 33, 38):
            thread(t, RED, 536, 7)
        phrase(
            jp,
            800,
            65,
            min(69, 1370 / (1.12 * len(jp))),
            INK if j == 54 else WHITE,
            INK,
            PINK,
            1,
            1,
            False,
            0,
            False,
        )
    # Keep the translation out of the type choreography.
    box(800, 842, 35 * len(zh) + 74, 60, WHITE if bg == INK else INK)
    text(zh, 800, 839, 34, INK if bg == INK else WHITE, 2)


def draw(t):
    if t < 3.27:
        c.clear(INK)
        dial(t, 800, 450, 306, BLUSH, True)
        plate(5, 800, 450, 442 + 110 * t, 0)
        thread(t, PINK, 450, 4)
    elif t < 12:
        title(t)
    elif 139 <= t < 150:
        interlude(t)
    elif t >= 203:
        title(t, True)
    else:
        compose(t, bisect.bisect(starts, t) - 1)
    # The recurring refrain has its own single-beat typographic cut.
    for start, char in [
        (42, "刹那"),
        (56, "刹那"),
        (119, "刹那"),
        (155, "時間"),
        (169, "刹那"),
        (179, "夏"),
    ]:
        dt = t - snap(start)
        if 0 <= dt < beat:
            c.save()
            c.clipRect(Rect.MakeXYWH(0, 0, 1600, 789))
            c.clear(PINK if start < 150 else INK)
            n = 610 if len(char) > 1 else 750
            for k, ch in enumerate(char):
                shift = 0 if dt > 0.14 else 48 * (-1) ** k
                text(ch, 800 + (k - 0.5 * (len(char) - 1)) * 625, 374 + shift, n, WHITE)
            thread(t, INK if start < 150 else PINK, 412, 12, 1.55)
            c.restore()
    # Registration marks.
    for x in (44, 1556):
        for y in (44, 856):
            cross(x, y, INK if t < 12 and t > 3.3 or t > 203 else RED)
    c.save()
    c.resetMatrix()
    c.drawImage(paper, 0, 0)
    c.restore()
    if t < 0.6 or t > 210.3:
        box(800, 450, 1600, 900, INK, max(1 - t / 0.6, (t - 210.3) / 1.7))
    return buffer


if __name__ == "__main__":
    import cv2

    if "proof" in sys.argv:
        frames = [
            6,
            17,
            26,
            30,
            36,
            38,
            41,
            44,
            51,
            58,
            64,
            70,
            92,
            104,
            111,
            118,
            133,
            147,
            152.5,
            159,
            163,
            180,
            201,
            206,
        ]
        a = [
            cv2.resize(draw(t)[:, :, 2::-1], (336, 189), interpolation=cv2.INTER_AREA)
            for t in frames
        ]
        cv2.imwrite(
            "/tmp/aug.jpg",
            np.vstack([np.hstack(a[i : i + 4]) for i in range(0, len(a), 4)]),
        )
    else:
        p = subprocess.Popen(
            "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgba -s 1920x1080 -r 12 -i - -i song.mp3 -vf fps=24 -c:v libx264 -threads 3 -preset veryfast -crf 17 -maxrate 3350k -bufsize 4500k -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart web/august.mp4".split(),
            stdin=subprocess.PIPE,
        )
        for i in range(212 * 12):
            p.stdin.write(draw(i / 12).data)
            if i % 240 == 0:
                print(i // 12, flush=True)
        p.stdin.close()
        sys.exit(p.wait())
