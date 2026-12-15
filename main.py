#!/usr/bin/env python3
"""Deny Everything: a golden retriever enthroned on an exploded sofa cushion.

Pure-stdlib deterministic raster cartoon. Draws at 2x and box-downsamples
to a 1024x1024 PNG at /output/entry.png (or argv[1]).
The gag in one frame: burst seam and torn flaps, a throne of white fluff,
and a smug dog on top of it -- chin up, eyes half shut, one paw raised in
a 'no questions' gesture, fluff wig on its head, insisting it saw nothing.
"""
import math
import os
import random
import struct
import sys
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
INK = (38, 34, 48)
WALL = (250, 231, 196)
WALL2 = (244, 214, 168)
FLOOR = (196, 132, 84)
FLOOR2 = (172, 110, 66)
SOFA = (20, 107, 107)
SOFA_D = (13, 76, 80)
SOFA_L = (35, 138, 134)
GOLD = (238, 166, 62)
GOLD_D = (205, 126, 38)
CREAM = (255, 240, 205)
FLUFF = (255, 255, 252)
FLUFF_S = (216, 222, 235)
PINK = (244, 138, 150)
RED = (214, 64, 64)

px = [bytearray(W * 3) for _ in range(H)]


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        r = px[y]
        i = x * 3
        r[i], r[i + 1], r[i + 2] = c


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0); x1 = min(W - 1, x1)
    if x1 < x0:
        return
    px[y][x0 * 3:(x1 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, int(x * S), int((x + w) * S) - 1, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int(cx - dx), int(cx + dx), c)


def poly(pts, c):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, int(nodes[i]), int(nodes[i + 1]), c)


def capsule(x1, y1, x2, y2, r, c):
    x1, y1, x2, y2, r = x1 * S, y1 * S, x2 * S, y2 * S, r * S
    lo_x, hi_x = int(min(x1, x2) - r), int(max(x1, x2) + r)
    lo_y, hi_y = int(min(y1, y2) - r), int(max(y1, y2) + r)
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy or 1
    for yy in range(lo_y, hi_y + 1):
        run = None
        for xx in range(lo_x, hi_x + 1):
            t = max(0.0, min(1.0, ((xx - x1) * dx + (yy - y1) * dy) / L2))
            d2 = (xx - (x1 + t * dx)) ** 2 + (yy - (y1 + t * dy)) ** 2
            inside = d2 <= r * r
            if inside and run is None:
                run = xx
            elif not inside and run is not None:
                span(yy, run, xx - 1, c); run = None
        if run is not None:
            span(yy, run, hi_x, c)


def line(pts, r, c):
    for a, b in zip(pts, pts[1:]):
        capsule(a[0], a[1], b[0], b[1], r, c)


def arc(cx, cy, rx, ry, a0, a1, r, c):
    pts = []
    n = max(8, int(abs(a1 - a0) / 6))
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    line(pts, r, c)


def rrect(x, y, w, h, rad, c, outline=None, ow=5):
    if outline:
        rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, rad + ow, outline)
    rect(x + rad, y, w - 2 * rad, h, c)
    rect(x, y + rad, w, h - 2 * rad, c)
    for cx, cy in ((x + rad, y + rad), (x + w - rad, y + rad),
                   (x + rad, y + h - rad), (x + w - rad, y + h - rad)):
        ellipse(cx, cy, rad, rad, c)


def blob(cx, cy, r, c=FLUFF, shade=True):
    """One puff of cushion fluff: shaded scalloped cloud."""
    if shade:
        ellipse(cx, cy + r * 0.16, r, r * 0.82, FLUFF_S)
    for dx, dy, rr in ((-0.55, 0.1, 0.55), (0.55, 0.1, 0.55), (0, -0.28, 0.62),
                       (-0.28, -0.05, 0.6), (0.3, -0.05, 0.6), (0, 0.18, 0.66)):
        ellipse(cx + dx * r, cy + dy * r, rr * r, rr * r * 0.86, c)


# 5x7 bitmap font, only the glyphs the speech bubble needs.
FONT = {
    "I": ["111", "010", "010", "010", "010", "010", "111"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    ".": ["0", "0", "0", "0", "0", "0", "1"],
    " ": ["000"] * 7,
}


def text(x, y, s, scale, c=INK):
    cx = x
    for ch in s:
        g = FONT[ch]
        for row_i, row in enumerate(g):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * scale, y + row_i * scale, scale, scale, c)
        cx += (len(g[0]) + 1) * scale
    return cx - x


def text_w(s, scale):
    return sum((len(FONT[ch][0]) + 1) * scale for ch in s) - scale


def draw():
    rng = random.Random(20261215)
    # --- room -------------------------------------------------------------
    rect(0, 0, 1024, 780, WALL)
    for i in range(6):                       # faint wallpaper stripes
        rect(40 + i * 170, 0, 46, 780, WALL2)
    rect(0, 780, 1024, 244, FLOOR)
    for i in range(5):
        line([(0, 824 + i * 46), (1024, 824 + i * 46)], 3, FLOOR2)
    ellipse(512, 905, 430, 78, (226, 178, 120))          # rug
    ellipse(512, 905, 430, 78, (226, 178, 120))
    arc(512, 905, 398, 66, 0, 360, 4, RED)

    # crooked picture frame, knocked askew by the blast
    poly([(96, 84), (300, 58), (318, 212), (114, 238)], INK)
    poly([(112, 96), (290, 74), (304, 200), (126, 222)], (170, 216, 228))
    ellipse(208, 128, 34, 34, (250, 205, 84))            # little sun
    poly([(126, 222), (196, 150), (252, 222)], (110, 176, 120))
    poly([(196, 222), (262, 164), (304, 200), (304, 214)], (88, 150, 104))

    # --- sofa -------------------------------------------------------------
    for lx in (150, 838):                                # legs
        poly([(lx, 846), (lx + 34, 846), (lx + 28, 912), (lx + 6, 912)], (90, 56, 36))
    rrect(118, 318, 788, 430, 56, SOFA, INK, 6)          # back
    rrect(150, 348, 330, 300, 44, SOFA_L, SOFA_D, 4)     # back cushions
    rrect(544, 348, 330, 300, 44, SOFA_L, SOFA_D, 4)
    for bx in (315, 709):                                # buttons
        ellipse(bx, 470, 10, 10, SOFA_D)
        ellipse(bx, 560, 10, 10, SOFA_D)
    rrect(118, 660, 788, 196, 40, SOFA, INK, 6)          # base
    rrect(176, 640, 252, 108, 34, SOFA_L, SOFA_D, 4)     # surviving seat cushions
    rrect(596, 640, 252, 108, 34, SOFA_L, SOFA_D, 4)
    rrect(74, 452, 150, 404, 58, SOFA, INK, 6)           # arms
    rrect(800, 452, 150, 404, 58, SOFA, INK, 6)
    ellipse(149, 470, 62, 34, SOFA_L)
    ellipse(875, 470, 62, 34, SOFA_L)

    # the exploded middle cushion: dark torn cavity + jagged flaps
    poly([(404, 668), (620, 668), (656, 756), (368, 756)], (24, 44, 48))
    for flap in ([(404, 676), (272, 586), (352, 692), (282, 758), (420, 752)],
                 [(620, 676), (752, 582), (672, 692), (744, 760), (604, 752)],
                 [(452, 672), (478, 596), (512, 664), (546, 596), (574, 672)]):
        poly(flap, SOFA_L)
        line(flap + [flap[0]], 4, INK)
    for i in range(7):                                   # burst stitches
        x = 424 + i * 30
        line([(x, 700), (x + 14, 724)], 4, CREAM)

    # --- fluff throne (behind / under the dog) ----------------------------
    for cx, cy, r in ((300, 742, 86), (724, 742, 86), (392, 700, 92),
                      (632, 700, 92), (512, 716, 108), (250, 800, 74),
                      (774, 800, 74), (512, 806, 118), (368, 812, 92),
                      (656, 812, 92)):
        blob(cx, cy, r)
    blob(149, 438, 44); blob(875, 438, 44)               # fluff on both arms
    for cx, cy, r in ((268, 612, 64), (756, 612, 64), (316, 540, 46),
                      (708, 540, 46)):                   # stuffing fountain
        blob(cx, cy, r)

    # --- the dog, enthroned ----------------------------------------------
    # tail thumping happily out the right side, fluff on the tip
    line([(640, 760), (770, 716), (838, 640)], 34, GOLD_D)
    line([(640, 760), (770, 716), (838, 640)], 26, GOLD)
    blob(846, 632, 34)
    # haunches and body, chest out
    ellipse(512, 706, 196, 178, INK)
    ellipse(512, 700, 188, 170, GOLD)
    ellipse(386, 772, 92, 82, INK); ellipse(386, 766, 84, 76, GOLD_D)
    ellipse(638, 772, 92, 82, INK); ellipse(638, 766, 84, 76, GOLD_D)
    ellipse(512, 688, 118, 150, CREAM)                   # cream chest
    for i in range(3):                                   # chest fur tufts
        y = 612 + i * 64
        arc(512, y, 52 - i * 8, 26, 25, 155, 6, GOLD)
    # planted left front leg, paw squarely on the fluff
    capsule(438, 690, 430, 836, 40, INK)
    capsule(438, 690, 430, 836, 32, GOLD)
    ellipse(434, 700, 44, 52, GOLD)
    ellipse(430, 848, 52, 34, INK); ellipse(430, 844, 46, 29, GOLD)
    for dx in (-24, 0, 24):
        line([(430 + dx, 832), (430 + dx, 854)], 5, INK)
    # hind paws splayed either side, utterly relaxed
    for cx in (322, 702):
        ellipse(cx, 856, 62, 36, INK); ellipse(cx, 851, 55, 31, GOLD)
        for dx in (-28, 0, 28):
            ellipse(cx + dx, 840, 11, 13, PINK)
    # raised right paw: 'talk to the paw, no questions'
    capsule(586, 660, 690, 596, 40, INK)
    capsule(586, 660, 690, 596, 32, GOLD)
    ellipse(716, 566, 58, 66, INK); ellipse(716, 562, 51, 59, GOLD)
    ellipse(716, 584, 27, 24, PINK)                      # main pad
    for dx, dy in ((-34, -34), (-12, -46), (12, -46), (34, -34)):
        ellipse(716 + dx, 566 + dy, 12, 15, PINK)

    # head: chin up, ears flopped, smug as a king
    poly([(392, 300), (330, 330), (322, 520), (372, 584), (424, 520), (420, 360)], GOLD_D)
    line([(392, 300), (330, 330), (322, 520), (372, 584), (424, 520)], 6, INK)
    poly([(632, 300), (694, 330), (702, 520), (652, 584), (600, 520), (604, 360)], GOLD_D)
    line([(632, 300), (694, 330), (702, 520), (652, 584), (600, 520)], 6, INK)
    ellipse(512, 392, 172, 156, INK)
    ellipse(512, 386, 164, 148, GOLD)
    ellipse(512, 330, 120, 74, (246, 190, 96))           # forehead light
    # muzzle, nose in the air
    ellipse(512, 474, 104, 76, INK)
    ellipse(512, 468, 97, 70, CREAM)
    ellipse(512, 430, 44, 32, INK)
    ellipse(496, 418, 14, 9, (120, 116, 140))            # nose shine
    # smug asymmetric smile, one corner curled higher
    arc(512, 470, 58, 44, 18, 148, 7, INK)
    arc(576, 492, 20, 16, -70, 60, 7, INK)
    line([(512, 458), (512, 486)], 6, INK)
    ellipse(560, 528, 26, 34, INK)                       # tongue tip, unbothered
    ellipse(560, 526, 21, 30, PINK)
    line([(560, 506), (560, 546)], 4, (214, 96, 112))
    # half-shut eyes glancing sideways, brows raised in innocence
    for cx in (440, 584):
        ellipse(cx, 382, 35, 31, FLUFF)
        ellipse(cx + 16, 390, 14, 15, INK)               # pupils slid sideways
        ellipse(cx + 21, 384, 5, 6, FLUFF)
        poly([(cx - 38, 382), (cx + 38, 374), (cx + 38, 340),
              (cx - 38, 340)], GOLD)                     # heavy half-shut lid
        arc(cx, 382, 37, 31, 190, 350, 6, INK)
        line([(cx - 37, 380), (cx + 37, 372)], 7, INK)  # lid edge, dead level
    arc(440, 326, 44, 20, 205, 330, 8, INK)              # brows, raised innocent
    arc(584, 320, 44, 20, 210, 335, 8, INK)
    # fluff wig perched on top, plus one puff stuck to the nose
    blob(452, 252, 54); blob(548, 244, 60); blob(504, 224, 52)
    blob(560, 448, 20, shade=False)

    for cx, cy, r in ((252, 846, 62), (772, 846, 62), (512, 884, 66)):
        blob(cx, cy, r)                                  # pile spilling forward
    # torn cushion flaps curling up either side of the dog's hips
    for flap in ([(330, 724), (252, 620), (300, 726), (246, 788), (348, 800)],
                 [(694, 724), (772, 620), (724, 726), (778, 788), (676, 800)]):
        poly(flap, SOFA_L)
        line(flap + [flap[0]], 5, INK)
    blob(282, 700, 40); blob(742, 700, 40)
    # the cushion's corpse on the floor, seam burst, stuffing escaping
    corpse = [(96, 902), (300, 872), (348, 928), (300, 986), (120, 992),
              (72, 946)]
    poly(corpse, SOFA)
    line(corpse + [corpse[0]], 6, INK)
    line([(120, 916), (316, 892)], 5, CREAM)             # split seam
    for i in range(6):
        x = 140 + i * 32
        line([(x, 908 - i * 4), (x + 12, 928 - i * 4)], 4, CREAM)
    blob(212, 896, 46); blob(292, 918, 36)

    # --- fluff everywhere else -------------------------------------------
    for cx, cy, r in ((128, 902, 58), (896, 902, 58), (240, 936, 66),
                      (784, 936, 66), (512, 946, 72), (96, 700, 40),
                      (928, 700, 40)):
        blob(cx, cy, r)
    for _ in range(46):                                  # airborne + scattered puffs
        x = rng.uniform(50, 974); y = rng.uniform(120, 960)
        if 330 < x < 694 and 210 < y < 880:              # keep the dog clear
            continue
        blob(x, y, rng.uniform(10, 30))
    for _ in range(90):                                  # loose fibres
        x = rng.uniform(40, 984); y = rng.uniform(90, 980)
        if 340 < x < 684 and 220 < y < 870:
            continue
        a = rng.uniform(0, 6.28)
        line([(x, y), (x + 16 * math.cos(a), y + 16 * math.sin(a))], 3, FLUFF)

    # --- speech bubble -----------------------------------------------------
    poly([(726, 200), (664, 296), (792, 240)], FLUFF)
    line([(726, 200), (664, 296)], 6, INK)
    line([(792, 240), (664, 296)], 6, INK)
    rrect(606, 48, 390, 164, 42, FLUFF, INK, 7)
    scale = 8
    text(801 - text_w("I SAW", scale) // 2, 78, "I SAW", scale)
    text(801 - text_w("NOTHING.", scale) // 2, 78 + 7 * scale + 14,
         "NOTHING.", scale)


def png_bytes():
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0, r1 = px[2 * y], px[2 * y + 1]
        for x in range(1024):
            i = x * 6
            raw += bytes(((r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4,
                          (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4,
                          (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(png_bytes())


if __name__ == "__main__":
    main()
