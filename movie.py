import cv2 as c, numpy as np, sys, subprocess, bisect
from PIL import Image, ImageFont, ImageDraw
from math import *
from functools import lru_cache

c.setNumThreads(1)
W, H, F = 1280, 720, 24
art = []
for i in range(6):
    a = c.imread(f"{i}.png")
    assert a is not None
    h, w = np.array(a.shape[:2]) // 2
    for y in [0, h]:
        for x in [0, w]:
            art.append(a[y + 10 : y + h - 10, x + 10 : x + w - 10])
lyrics = [l.strip().split(" ") for l in open("lyrics.txt")]
starts = [int(l[0]) for l in lyrics] + [203]
beat = 60 / 153
snap = lambda t: round((t - 0.135) / beat) * beat + 0.135
cuts = [
    (0, 18),
    (3, 19),
    (5, 1),
    (10, 12),
    (12, 2),
    (15, 18),
    (18, 0),
    (22, 2),
    (25, 16),
    (28, 17),
    (31, 3),
    (32, 1),
    (35, 12),
    (37, 5),
    (39, 7),
    (42, 6),
    (44, 22),
    (47, 4),
    (49, 12),
    (52, 14),
    (53, 15),
    (56, 13),
    (60, 20),
    (63, 23),
    (66, 22),
    (69, 18),
    (72, 3),
    (76, 6),
    (79, 19),
    (82, 16),
    (85, 1),
    (88, 17),
    (91, 0),
    (94, 2),
    (97, 12),
    (99, 16),
    (100, 17),
    (103, 18),
    (106, 14),
    (109, 15),
    (113, 13),
    (116, 12),
    (119, 10),
    (122, 8),
    (125, 11),
    (128, 15),
    (132, 14),
    (135, 13),
    (139, 15),
    (142, 12),
    (144, 16),
    (145, 2),
    (146, 0),
    (147, 3),
    (148, 6),
    (149, 22),
    (150, 7),
    (152, 4),
    (153, 21),
    (155, 5),
    (158, 6),
    (160, 22),
    (162, 4),
    (165, 12),
    (166, 14),
    (169, 13),
    (172, 23),
    (174, 20),
    (177, 6),
    (179, 9),
    (182, 10),
    (185, 8),
    (188, 11),
    (190, 18),
    (192, 1),
    (193, 3),
    (195, 2),
    (196, 19),
    (198, 20),
    (201, 22),
    (203, 10),
    (206, 9),
    (212, 9),
]
times = [0] + [snap(i) for i, j in cuts[1:-1]] + [212.0]
hits, amp = np.loadtxt("hits.txt").T
white = (244, 251, 255)
ink = (56, 29, 18)
red = (65, 53, 237)


@lru_cache(None)
def glyph(s, n, color, cn):
    f = ImageFont.truetype(
        "/usr/share/fonts/opentype/noto/Noto"
        + ("SansCJK-Regular" if cn else "SerifCJK-Bold")
        + ".ttc",
        n,
        index=2 if cn else 0,
    )
    a = Image.new("RGBA", (int(f.getlength(s)) + 18, n * 2))
    ImageDraw.Draw(a).text(
        (a.width // 2, n),
        s,
        font=f,
        anchor="mm",
        fill=color,
        stroke_width=0 if color == ink else max(1, n // 25),
        stroke_fill=ink,
    )
    b = a.getbbox()
    if not b:
        return None
    z = np.array(a.crop(b))
    return z[:, :, :3].copy(), z[:, :, 3].copy()


def put(s, x, y, n, col=white, cn=False, opacity=1):
    g = glyph(s, n, col, cn)
    if not g or opacity <= 0:
        return
    a, m = g
    h, w = m.shape
    x = int(x - w / 2)
    y = int(y - h / 2)
    if x < 0 or x + w > W or y < 0 or y + h > H:
        return
    r = im[y : y + h, x : x + w]
    alpha = c.cvtColor(m, c.COLOR_GRAY2BGR)
    if opacity < 1:
        alpha = c.convertScaleAbs(alpha, alpha=opacity)
    r[:] = c.add(
        c.multiply(a, alpha, scale=1 / 255), c.multiply(r, 255 - alpha, scale=1 / 255)
    )


rng = np.random.default_rng(45)
particles = rng.random((95, 5)).tolist()


def drift(t, water, loud):
    for i, (u, v, z, p, q) in enumerate(particles[: 85 if loud else 36]):
        phase = 6 * p + t * (2 + q * 3)
        r = 2 + 12 * z**4
        x = int((u * 1500 + t * (35 + z * 135) + 45 * sin(t + q * 7)) % 1500 - 100)
        y = int(
            (
                v * 800
                + t * (30 + 75 * z) * (-1 if water else 1)
                + 36 * sin(phase * 0.52)
            )
            % 800
            - 40
        )
        if water:
            c.circle(im, (x, y), int(r * 0.65), (239, 221, 161), 1, c.LINE_AA)
            c.circle(im, (x + 1, y - 1), 1, white, -1)
        else:
            c.ellipse(
                im,
                (x, y),
                (int(r), int(r * 0.52 * abs(cos(phase)))),
                phase * 43,
                0,
                360,
                (201, 189, 255) if p < 0.6 else white,
                -1,
                c.LINE_AA,
            )


def frame(t):
    global im
    k = bisect.bisect(times, t) - 1
    idx = cuts[k][1]
    age = t - times[k]
    u = age / (times[k + 1] - times[k])
    j = bisect.bisect(starts, t) - 1
    loud = 37 <= t < 66 or 113 <= t < 128 or 150 <= t < 188
    b = bisect.bisect(hits, t) - 1
    pulse = min(1, amp[b] / 75) * exp(-10 * (t - hits[b])) if b >= 0 else 0
    a = art[idx]
    h, w = a.shape[:2]
    scale = (
        1.04
        + (0.23 if loud else 0.13) * (u if k % 2 else 1 - u)
        + (0.017 if loud else 0.005) * pulse
        + (0.34 if k in (3, 7, 24, 35, 49, 60, 72) else 0)
    )
    dw, dh = w / scale, h / scale
    x = (w - dw) * (0.15 + 0.7 * (u if k % 3 else 1 - u))
    y = (h - dh) * (0.43 + 0.19 * sin(t * 0.8))
    im = c.warpAffine(
        a,
        np.float32([[dw / W, 0, x], [0, dh / H, y]]),
        (W, H),
        flags=c.INTER_LINEAR | c.WARP_INVERSE_MAP,
    )
    card = j in [6, 26, 36, 44]
    if card:
        im[:] = red if j in [36, 44] else ink
    if idx in (16, 17, 5, 21) and not card:
        # railway posts pass close to the lens
        xx = int(1600 * ((age * 1.28 if loud else age * 0.61) % 1)) - 150
        if age < (0.78 if loud else 1.63):
            c.fillConvexPoly(
                im, np.array([[xx, 0], [xx + 55, 0], [xx - 20, H], [xx - 85, H]]), ink
            )
    if 139 <= t < 150:
        for m in range(4):
            radius = int(680 * ((t * 0.636 + m / 4) % 1))
            c.circle(im, (640, 360), radius, white, 1, c.LINE_AA)
        put("八 月 の 残 像", 640, 362, 36)
    drift(t, idx in range(12, 16), loud)
    if idx in (9, 15) and not card:
        # perspective projection of a twisting strip in the sea breeze
        for strand in range(1):
            prev = None
            for ii in range(101):
                v = ii / 100
                ph = 10 * v - 3 * t
                z = 2 + 0.52 * sin(ph * 0.64)
                yy = 222 + 80 * sin(ph) + 35 * sin(ph * 1.73)
                half = 27 * cos(ph * 1.12) / z
                x = int(1500 * v - 100)
                y = int(yy + 365 + 135 * cos(t * 0.77))
                pair = [(x, int(y - half)), (x, int(y + half))]
                if prev:
                    c.fillConvexPoly(
                        im,
                        np.array(prev + pair[::-1]),
                        red if half > 0 else (57, 33, 153),
                        c.LINE_AA,
                    )
                prev = pair
    if 4.6 < t < 11.5 or 203 <= t:
        f = min(1, (t - 4.6) * 2, (11.5 - t) * 2) if t < 12 else min(1, t - 203)
        put("刹那、夏が終わっていく", 640, 334, 80, opacity=f)
        put(
            "こ は な ら む     /     E N D   O F   S U M M E R",
            640,
            426,
            22,
            opacity=f,
        )
    if 0 <= j < len(lyrics) and not 139 <= t < 150:
        _, jp, zh = lyrics[j]
        d = t - starts[j]
        dur = starts[j + 1] - starts[j]
        vertical = (
            j in (1, 2, 11, 16, 18, 24, 31, 32, 33, 40, 45, 47, 51, 54) and not card
        )
        split = jp.find("　") if vertical else -1
        length = max(split, len(jp) - 1 - split) if split > 0 else len(jp)
        n = (
            min(50, 508 // length)
            if vertical
            else min(148 if card else 83 if loud else 62, 1060 // len(jp))
        )
        step = n * 1.06
        for m, ch in enumerate(jp):
            delay = min(0.65, dur * 0.25) * m / len(jp)
            phase = max(0, (d - delay) / min(0.32, dur * 0.2))
            f = min(1, phase * 2)
            off = (m - (len(jp) - 1) / 2) * step
            X, Y = (
                (133, 329 + off)
                if vertical
                else (640 + off, 342 if card else 503 if loud else 554)
            )
            if vertical and split > 0:
                X = 197 if m < split else 115
                Y = (
                    310 + (m - (split - 1) / 2) * step
                    if m < split
                    else 344 + (m - split - 1 - (len(jp) - split - 2) / 2) * step
                )
            Y += 36 * (1 - min(phase, 1)) ** 3 + sin(t * 4 + m * 0.62) * (
                9 if "ゆら" in jp or "ふら" in jp else 2
            )
            if ch in "愛夏涙心刹那" and not card and f > 0.5:
                (
                    c.rectangle(
                        im,
                        (int(X - n * 0.52), int(Y - n * 0.56)),
                        (int(X + n * 0.52), int(Y + n * 0.56)),
                        red,
                        -1,
                    )
                )
            put(ch, X, Y, n, opacity=f)
        width = 14 * len(zh) + 24
        c.rectangle(im, (640 - width, 608), (640 + width, 651), ink, -1)
        put(zh, 640, 629, 27, white, True)
    for yy in [0, 686]:
        im[yy : yy + 34] = ink
    put("刹那、夏が終わっていく", 145, 17, 16)
    put("K O H A N A L A M", 1160, 17, 14)
    c.line(im, (40, 703), (1240, 703), (106, 80, 70), 1)
    c.line(im, (40, 703), (40 + int(t / 212 * 1200), 703), red, 3)
    if age < 0.16 and loud and not card:
        im = c.convertScaleAbs(
            im, alpha=0.65 + age * 2.1875, beta=85 * (1 - age / 0.16)
        )
    return (
        c.convertScaleAbs(im, alpha=max(0, min(1, t * 1.3, (212 - t) * 0.56)))
        if t < 1 or t > 210
        else im
    )


if __name__ == "__main__":
    if "test" in sys.argv:
        c.imwrite(
            "/tmp/check.jpg",
            np.vstack(
                [
                    np.hstack([c.resize(frame(t), (320, 180)) for t in row])
                    for row in np.array(
                        [
                            7,
                            13,
                            20,
                            31.5,
                            38,
                            44,
                            48,
                            54,
                            61,
                            77,
                            88.6,
                            103,
                            115,
                            124,
                            138,
                            146,
                            152.5,
                            159,
                            173,
                            186,
                            190.6,
                            194,
                            199,
                            207,
                        ]
                    ).reshape(-1, 4)
                ]
            ),
        )
    else:
        proc = subprocess.Popen(
            f"ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgr24 -s 1280x720 -r {F} -i - -i song.mp3 -c:v libx264 -threads 3 -preset veryfast -crf 18 -maxrate 3300k -bufsize 4500k -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart web/summer.mp4".split(),
            stdin=subprocess.PIPE,
        )
        for i in range(212 * F):
            proc.stdin.write(frame(i / F).data)
            if i % 480 == 0:
                print(i / F, flush=True)
        proc.stdin.close()
        sys.exit(proc.wait())
