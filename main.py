#!/usr/bin/env python3
"""Wordless picture: Santa's reindeer caught napping on Christmas Eve.

Draws a 1024x1024 PNG with Pillow at 3x supersampling, then downscales
for clean edges. Output: $MAKEFUN_OUTPUT_DIR/entry.png, else
/output/entry.png, else ./entry.png next to this file (local preview).
No text anywhere in the picture - the gag is purely visual:
a reindeer sprawled asleep in the snow, harness slipped half off,
reins slack, while Santa taps his foot beside the waiting sleigh.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 3                 # supersample factor
W = H = 1024
random.seed(1225)

# palette
INK = (43, 32, 54)
NIGHT_TOP = (16, 24, 64)
NIGHT_BOT = (58, 74, 138)
SNOW = (240, 246, 255)
SNOW_SH = (186, 205, 238)
BROWN = (146, 96, 62)
BROWN_D = (110, 68, 42)
BROWN_L = (190, 138, 96)
CREAM = (246, 226, 196)
RED = (205, 38, 48)
RED_D = (158, 24, 36)
GOLD = (250, 196, 64)
GOLD_D = (214, 150, 34)
GREEN = (28, 96, 70)
GREEN_D = (18, 66, 52)
SKIN = (250, 199, 160)
WHITE = (255, 255, 255)


def sc(p):
    return (p[0] * S, p[1] * S)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), NIGHT_TOP)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def ell(self, box, fill, outline=None, width=1):
        b = [v * S for v in box]
        self.d.ellipse(b, fill=fill, outline=outline,
                       width=max(1, int(width * S)) if outline else 1)

    def circle(self, c, r, fill, outline=None, width=1):
        self.ell([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill, outline, width)

    def poly(self, pts, fill, outline=None, width=1):
        p = [sc(q) for q in pts]
        self.d.polygon(p, fill=fill)
        if outline:
            self.d.line(p + [p[0]], fill=outline, width=max(1, int(width * S)),
                        joint="curve")

    def line(self, pts, fill, width=4):
        p = [sc(q) for q in pts]
        w = max(1, int(width * S))
        self.d.line(p, fill=fill, width=w, joint="curve")
        r = width / 2
        for q in (pts[0], pts[-1]):
            self.circle(q, r, fill)

    def arc(self, box, a0, a1, fill, width=4):
        b = [v * S for v in box]
        self.d.arc(b, a0, a1, fill=fill, width=max(1, int(width * S)))

    def rrect(self, box, rad, fill, outline=None, width=1):
        b = [v * S for v in box]
        self.d.rounded_rectangle(b, radius=rad * S, fill=fill,
                                 outline=outline,
                                 width=max(1, int(width * S)) if outline else 1)

    def rot_ell(self, c, rx, ry, ang, fill, outline=None, width=1):
        pts = []
        for i in range(72):
            t = 2 * math.pi * i / 72
            x, y = rx * math.cos(t), ry * math.sin(t)
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append((c[0] + x * ca - y * sa, c[1] + x * sa + y * ca))
        self.poly(pts, fill, outline, width)


def bez(p0, p1, p2, p3=None, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        if p3 is None:
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        else:
            x = ((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0]
                 + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0])
            y = ((1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1]
                 + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def glow(cv, c, r, color, alpha=90):
    pad = r + 40
    x0, y0 = max(0, int((c[0] - pad) * S)), max(0, int((c[1] - pad) * S))
    x1 = min(W * S, int((c[0] + pad) * S)); y1 = min(H * S, int((c[1] + pad) * S))
    layer = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([(c[0] - r) * S - x0, (c[1] - r) * S - y0,
                (c[0] + r) * S - x0, (c[1] + r) * S - y0], fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(9 * S))
    base = cv.img.crop((x0, y0, x1, y1)).convert("RGBA")
    cv.img.paste(Image.alpha_composite(base, layer).convert("RGB"), (x0, y0))
    cv.d = ImageDraw.Draw(cv.img, "RGBA")


def background(cv):
    # night gradient
    for y in range(H):
        t = y / H
        col = tuple(int(NIGHT_TOP[i] + (NIGHT_BOT[i] - NIGHT_TOP[i]) * t)
                    for i in range(3))
        cv.d.line([(0, y * S), (W * S, y * S)], fill=col, width=S)
    # aurora ribbons
    for k, (col, off, amp) in enumerate([((90, 230, 190, 46), 60, 46),
                                         ((140, 120, 255, 38), 118, 58),
                                         ((90, 200, 255, 30), 176, 40)]):
        pts = [(x, off + amp * math.sin(x / 190 + k * 1.7)) for x in range(-20, 1060, 20)]
        pts += [(x, off + 74 + amp * math.sin(x / 190 + k * 1.7)) for x in range(1040, -40, -20)]
        cv.poly(pts, col)
    # stars
    for _ in range(210):
        x, y = random.uniform(0, W), random.uniform(0, 560)
        r = random.uniform(1.2, 3.4)
        a = random.randint(120, 255)
        cv.circle((x, y), r, (255, 255, 240, a))
        if r > 2.9:
            cv.line([(x - 8, y), (x + 8, y)], (255, 255, 240, 130), 1.6)
            cv.line([(x, y - 8), (x, y + 8)], (255, 255, 240, 130), 1.6)
    # moon, top-left, with a sleepy crescent face shadow
    glow(cv, (128, 122), 118, (255, 240, 190), 70)
    cv.circle((128, 122), 66, (252, 240, 198), INK, 4)
    cv.circle((104, 100), 13, (238, 222, 168))
    cv.circle((152, 142), 10, (238, 222, 168))
    cv.circle((138, 92), 8, (238, 222, 168))
    cv.arc([96, 108, 128, 136], 15, 165, (190, 168, 110), 4)   # closed eye
    cv.arc([126, 132, 156, 156], 20, 150, (190, 168, 110), 4)  # small smile


def pine(cv, x, base, h, col=GREEN_D, snow=True):
    cv.rrect([x - 7, base - 26, x + 7, base], 4, (92, 60, 40))
    for i in range(4):
        wdt = h * (0.46 - i * 0.085)
        yb = base - 14 - i * h * 0.21
        yt = yb - h * 0.42
        cv.poly([(x - wdt / 2, yb), (x + wdt / 2, yb), (x, yt)], col)
        if snow:
            cv.poly([(x - wdt * 0.30, yb - h * 0.10), (x + wdt * 0.30, yb - h * 0.10),
                     (x, yt + h * 0.10)], (232, 242, 255, 200))


def ground_and_trees(cv):
    # distant hill + tree line
    hill = [(x, 648 - 60 * math.sin(x / 300 + 0.6)) for x in range(0, 1025, 32)]
    cv.poly(hill + [(1024, 1024), (0, 1024)], (150, 176, 224))
    for x in range(18, 1024, 64):
        pine(cv, x + random.uniform(-12, 12), 660 - 44 * math.sin(x / 300 + 0.6),
             random.uniform(120, 190), (24, 62, 78))
    # main snow field
    field = [(x, 716 - 26 * math.sin(x / 260)) for x in range(0, 1025, 32)]
    cv.poly(field + [(1024, 1024), (0, 1024)], SNOW)
    cv.poly(field + [(x, 748 - 26 * math.sin(x / 260)) for x in range(1024, -1, -32)],
            (214, 228, 250))
    # framing pines
    pine(cv, 44, 800, 360)
    pine(cv, 986, 790, 330)
    pine(cv, 96, 760, 250)
    # sparkles in snow
    for _ in range(90):
        x, y = random.uniform(10, 1014), random.uniform(740, 1006)
        cv.circle((x, y), random.uniform(1.4, 3), (255, 255, 255, 190))
    # footprints trailing from sleigh toward reindeer (Santa paced here)
    for i in range(7):
        x, y = 852 - i * 34, 866 + (i % 2) * 20 - i * 2
        cv.rot_ell((x, y), 15, 7, -0.25, SNOW_SH)


def gift(cv, cx, cy, w, h, body, ribbon, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)

    def tr(dx, dy):
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
    cv.poly([tr(-w/2, -h/2), tr(w/2, -h/2), tr(w/2, h/2), tr(-w/2, h/2)],
            body, INK, 3.5)
    cv.poly([tr(-w*0.09, -h/2), tr(w*0.09, -h/2), tr(w*0.09, h/2), tr(-w*0.09, h/2)],
            ribbon)
    cv.poly([tr(-w/2, -h*0.09), tr(w/2, -h*0.09), tr(w/2, h*0.09), tr(-w/2, h*0.09)],
            ribbon)
    cv.rot_ell(tr(-w*0.16, -h/2 - 6), w*0.17, h*0.13, ang - 0.5, ribbon, INK, 2.5)
    cv.rot_ell(tr(w*0.16, -h/2 - 6), w*0.17, h*0.13, ang + 0.5, ribbon, INK, 2.5)


def sleigh(cv):
    """Waiting sleigh, right side, loaded and ready - nobody pulling it."""
    glow(cv, (830, 560), 210, (255, 190, 110), 46)
    # runners
    cv.line(bez((648, 742), (760, 772), (958, 748), (986, 690)), GOLD_D, 13)
    cv.line(bez((986, 690), (1002, 646), (972, 622), (946, 646)), GOLD_D, 12)
    cv.line([(716, 700), (724, 754)], GOLD_D, 11)
    cv.line([(902, 692), (906, 748)], GOLD_D, 11)
    # gift sack bulging behind the seat
    cv.rot_ell((884, 512), 104, 96, -0.18, (122, 74, 46), INK, 4)
    cv.rot_ell((852, 470), 62, 48, -0.4, (146, 94, 58))
    cv.poly([(838, 424), (884, 400), (918, 434), (880, 452)], (104, 62, 38), INK, 3.5)
    gift(cv, 806, 452, 84, 72, (36, 132, 150), GOLD, -0.14)
    gift(cv, 924, 438, 74, 64, (96, 66, 170), (255, 170, 200), 0.18)
    gift(cv, 866, 404, 62, 54, RED, CREAM, 0.06)
    # sleigh body: swooping red shell with gold trim
    body = (bez((646, 596), (700, 690), (830, 706), (946, 664))
            + bez((946, 664), (986, 640), (982, 566), (930, 540))
            + bez((930, 540), (850, 596), (730, 600), (646, 596)))
    cv.poly(body, RED, INK, 4.5)
    trim = bez((662, 612), (760, 676), (880, 672), (944, 618))
    cv.line(trim, GOLD, 9)
    # seat back + cushion
    cv.rrect([742, 512, 946, 612], 34, RED_D, INK, 4)
    cv.rrect([762, 530, 926, 596], 26, (232, 92, 92))
    for x in (800, 848, 896):
        cv.circle((x, 564), 7, GOLD_D)
    # front curl + lantern hanging, still lit for the trip that isn't happening
    cv.line(bez((652, 600), (618, 580), (622, 534), (656, 528)), GOLD, 11)
    cv.line([(656, 528), (656, 556)], INK, 4)
    glow(cv, (656, 592), 66, (255, 205, 110), 110)
    cv.rrect([634, 556, 678, 624], 12, (70, 52, 40), INK, 3.5)
    cv.rrect([644, 568, 668, 612], 8, (255, 214, 120))
    cv.circle((656, 590), 10, (255, 244, 200))
    # string of lights along the sleigh rim
    cols = [(255, 90, 90), (255, 200, 80), (110, 230, 160), (110, 180, 255),
            (255, 140, 210)]
    rim = bez((700, 640), (800, 692), (900, 676), (952, 622), 60)
    for i in range(0, len(rim), 6):
        x, y = rim[i]
        glow(cv, (x, y + 8), 20, cols[(i // 6) % 5], 70)
        cv.circle((x, y + 8), 8, cols[(i // 6) % 5], INK, 2)


def santa(cv):
    """Santa standing by the sleigh: hands on hips, foot tapping, watch checked."""
    x = 700
    # soft shadow
    cv.rot_ell((x + 6, 872), 96, 20, 0, SNOW_SH)
    # tapping-foot motion arcs
    for r in (30, 48, 66):
        cv.arc([x + 52 - r, 838 - r, x + 52 + r, 838 + r], 300, 40, (120, 140, 190), 4)
    # legs + boots (one boot raised mid-tap)
    cv.rrect([x - 58, 742, x - 12, 838], 18, RED_D, INK, 4)
    cv.rrect([x + 14, 742, x + 58, 824], 18, RED_D, INK, 4)
    cv.poly([(x - 66, 830), (x - 4, 830), (x - 4, 866), (x - 88, 866),
             (x - 88, 846)], (52, 38, 34), INK, 4)
    cv.poly([(x + 8, 812), (x + 62, 800), (x + 84, 830), (x + 30, 848),
             (x + 10, 836)], (52, 38, 34), INK, 4)
    cv.rrect([x - 64, 820, x - 8, 842], 9, WHITE, INK, 3)
    cv.rrect([x + 10, 796, x + 62, 818], 9, WHITE, INK, 3)
    # round belly suit
    cv.rot_ell((x, 664), 96, 112, 0, RED, INK, 4.5)
    cv.rrect([x - 10, 566, x + 10, 706], 8, WHITE)
    cv.rrect([x - 92, 692, x + 92, 730], 14, (52, 38, 34), INK, 3.5)
    cv.rrect([x - 26, 690, x + 26, 732], 8, None, GOLD, 9)
    cv.poly([(x - 96, 742), (x + 96, 742), (x + 84, 772), (x - 84, 772)], WHITE, INK, 3.5)
    # left arm: hand planted on hip, elbow out
    cv.line(bez((x - 78, 606), (x - 138, 640), (x - 128, 700), (x - 84, 716)), RED, 40)
    cv.line(bez((x - 78, 606), (x - 138, 640), (x - 128, 700), (x - 84, 716)), INK, 44)
    cv.line(bez((x - 78, 606), (x - 138, 640), (x - 128, 700), (x - 84, 716)), RED, 36)
    cv.circle((x - 82, 714), 21, WHITE, INK, 3.5)
    cv.circle((x - 78, 722), 15, SKIN, INK, 3)
    # right arm raised, pointing at his wristwatch
    cv.line(bez((x + 76, 600), (x + 148, 580), (x + 156, 520), (x + 146, 470)), INK, 44)
    cv.line(bez((x + 76, 600), (x + 148, 580), (x + 156, 520), (x + 146, 470)), RED, 36)
    cv.circle((x + 146, 468), 20, WHITE, INK, 3.5)
    cv.circle((x + 148, 446), 17, SKIN, INK, 3)
    # wristwatch, big and readable, hands near midnight
    cv.circle((x + 152, 506), 28, GOLD, INK, 4)
    cv.circle((x + 152, 506), 21, WHITE)
    cv.line([(x + 152, 506), (x + 152, 489)], INK, 4)
    cv.line([(x + 152, 506), (x + 165, 513)], INK, 4)
    cv.circle((x + 152, 506), 3.5, RED)
    # head, beard, exasperated face looking down at the reindeer
    cv.circle((x - 6, 508), 58, SKIN, INK, 4.5)
    beard = (bez((x - 62, 500), (x - 66, 596), (x - 20, 640), (x - 4, 596))
             + bez((x - 4, 596), (x + 14, 644), (x + 52, 600), (x + 50, 502))
             + bez((x + 50, 502), (x + 24, 548), (x - 36, 548), (x - 62, 500)))
    cv.poly(beard, WHITE, INK, 4)
    cv.circle((x - 34, 522), 13, (250, 160, 150, 170))   # cheeks
    cv.circle((x + 24, 522), 13, (250, 160, 150, 170))
    cv.circle((x - 6, 512), 11, (244, 150, 140), INK, 3)  # nose
    # eyes glancing sideways-down, one brow raised high
    for ex in (x - 30, x + 18):
        cv.ell([ex - 11, 486, ex + 11, 506], WHITE, INK, 3)
        cv.circle((ex - 4, 500), 5, INK)
    cv.line([(x - 44, 476), (x - 16, 484)], WHITE, 9)
    cv.line([(x + 4, 464), (x + 34, 474)], WHITE, 9)
    # flat unimpressed mouth under the moustache
    cv.line([(x - 24, 544), (x + 12, 544)], (150, 90, 90), 5)
    cv.rot_ell((x - 22, 534), 24, 10, 0.35, WHITE)
    cv.rot_ell((x + 10, 534), 24, 10, -0.35, WHITE)
    # hat flopped over, pompom dangling
    cv.poly(bez((x - 64, 478), (x - 40, 404), (x + 44, 396), (x + 84, 442))
            + bez((x + 84, 442), (x + 96, 486), (x + 70, 500), (x + 58, 478))
            + [(x - 64, 478)], RED, INK, 4.5)
    cv.rrect([x - 68, 460, x + 62, 494], 16, WHITE, INK, 4)
    cv.circle((x + 76, 492), 20, WHITE, INK, 3.5)


def antler(cv, base, flip, lights=False):
    bx, by = base
    main = bez((bx, by), (bx + flip * 6, by - 78), (bx + flip * 34, by - 138),
               (bx + flip * 66, by - 176))
    cv.line(main, (96, 66, 44), 15)
    cv.line(main, (128, 92, 60), 9)
    for t, ln, ang in [(0.30, 62, -0.9), (0.55, 74, -0.75), (0.78, 60, -0.55)]:
        px, py = main[int(t * (len(main) - 1))]
        tip = (px + flip * ln * math.cos(ang + 0.9), py - ln * 0.92)
        cv.line(bez((px, py), (px + flip * ln * 0.3, py - ln * 0.55), tip),
                (128, 92, 60), 8)
    if lights:
        # tangled string of Christmas lights he fell asleep in
        cols = [(255, 90, 90), (255, 200, 80), (110, 230, 160), (110, 180, 255)]
        wire = []
        for i in range(41):
            t = i / 40
            wire.append((bx + flip * (10 + 92 * t),
                         by - 26 - 128 * t + 20 * math.sin(t * 12)))
        cv.line(wire, (40, 70, 52), 3.5)
        for i in range(2, 41, 4):
            x, y = wire[i]
            glow(cv, (x, y + 10), 18, cols[(i // 4) % 4], 80)
            cv.circle((x, y + 10), 8, cols[(i // 4) % 4], INK, 2)


def reindeer(cv):
    """The star: sprawled on his side in the snow, fast asleep."""
    # snow hollow he has melted into, plus shadow
    cv.rot_ell((392, 856), 300, 52, 0, SNOW_SH)
    cv.rot_ell((392, 848), 272, 42, 0, (222, 234, 252))
    # gift he is using as a pillow
    gift(cv, 196, 806, 150, 104, (36, 132, 150), GOLD, -0.10)
    # far legs sticking up, hooves flopped (he rolled over mid-harness)
    for (hx, hy, kx, ky, fx, fy) in [(470, 700, 520, 596, 478, 548),
                                     (566, 716, 636, 624, 596, 574)]:
        cv.line(bez((hx, hy), ((hx + kx) / 2, (hy + ky) / 2), (kx, ky)), INK, 38)
        cv.line(bez((hx, hy), ((hx + kx) / 2, (hy + ky) / 2), (kx, ky)), BROWN_D, 32)
        cv.line(bez((kx, ky), ((kx + fx) / 2 + 14, (ky + fy) / 2), (fx, fy)), INK, 32)
        cv.line(bez((kx, ky), ((kx + fx) / 2 + 14, (ky + fy) / 2), (fx, fy)), BROWN_D, 25)
        cv.rot_ell((fx - 4, fy - 8), 26, 17, -0.7, (52, 38, 34), INK, 3.5)
    # tail, puffed and still
    cv.rot_ell((640, 712), 40, 28, -0.6, CREAM, INK, 3.5)
    # big round body on its side
    cv.rot_ell((428, 744), 238, 128, -0.06, BROWN, INK, 5)
    cv.rot_ell((440, 788), 196, 84, -0.04, CREAM)          # belly
    cv.rot_ell((380, 692), 150, 62, -0.10, BROWN_L)        # back highlight
    # spots
    for (sx, sy, sr) in [(330, 706, 17), (392, 676, 13), (520, 700, 15),
                         (576, 740, 12), (300, 752, 12)]:
        cv.circle((sx, sy), sr, (206, 164, 122, 200))
    # near legs sprawled out front, totally relaxed
    for (hx, hy, kx, ky, fx, fy) in [(330, 824, 268, 884, 188, 884),
                                     (540, 836, 566, 900, 492, 916)]:
        cv.line(bez((hx, hy), ((hx + kx) / 2, (hy + ky) / 2 + 10), (kx, ky)), BROWN, 44)
        cv.line(bez((kx, ky), ((kx + fx) / 2, (ky + fy) / 2), (fx, fy)), BROWN, 36)
        cv.rot_ell((fx - 14, fy), 30, 18, 0.1, (52, 38, 34), INK, 3.5)
    # neck flopped onto the gift pillow
    cv.line(bez((300, 716), (248, 730), (226, 756), (224, 782)), BROWN, 96)
    cv.line(bez((300, 716), (248, 730), (226, 756), (224, 782)), INK, 100)
    cv.line(bez((300, 716), (248, 730), (226, 756), (224, 782)), BROWN, 92)
    # antlers (one tangled in lights)
    antler(cv, (252, 668), -1, lights=True)
    antler(cv, (316, 656), 1)
    # ears: one flopped over his eye like a sleep mask
    cv.rot_ell((330, 690), 52, 24, 0.55, BROWN_D, INK, 3.5)
    cv.rot_ell((330, 690), 34, 13, 0.55, (240, 180, 170))
    # head resting sideways on the pillow
    cv.rot_ell((246, 736), 104, 88, 0.22, BROWN, INK, 5)
    cv.rot_ell((196, 778), 66, 48, 0.30, CREAM, INK, 4)    # muzzle
    # glowing red nose, dimming as he sleeps
    glow(cv, (150, 762), 62, (255, 80, 80), 95)
    cv.circle((150, 762), 27, (232, 44, 52), INK, 4)
    cv.circle((141, 752), 8, (255, 170, 170))
    # blissful closed eye + raised contented brow
    cv.arc([218, 700, 276, 744], 12, 168, INK, 7)
    cv.arc([224, 678, 272, 706], 200, 330, BROWN_D, 6)
    cv.circle((286, 766), 17, (250, 160, 150, 160))        # cheek
    # open snoring mouth, tongue lolling out, drool strand to the snow
    cv.rot_ell((212, 812), 30, 21, 0.25, (96, 44, 52), INK, 3.5)
    cv.rot_ell((196, 834), 17, 26, 0.35, (246, 140, 160), INK, 3)
    cv.line(bez((228, 828), (234, 856), (230, 876)), (170, 220, 255), 5)
    cv.circle((230, 882), 7, (170, 220, 255))
    # Santa hat slipped down over one side of his head
    cv.poly(bez((238, 662), (286, 606), (348, 612), (356, 660))
            + [(300, 682), (250, 684)], RED, INK, 4)
    cv.rrect([232, 652, 360, 686], 16, WHITE, INK, 3.5)
    cv.circle((356, 664), 17, WHITE, INK, 3)
    # ---- harness, half on: the whole joke ----
    # chest strap on, but slipped crooked across the belly
    strap = bez((372, 640), (404, 740), (392, 830), (360, 880))
    cv.line(strap, INK, 40)
    cv.line(strap, RED, 32)
    for t in (0.18, 0.42, 0.66, 0.88):
        x, y = strap[int(t * (len(strap) - 1))]
        cv.circle((x, y), 11, GOLD, INK, 2.5)
        cv.circle((x - 3, y - 4), 3.5, (255, 240, 190))
    # collar around the neck, hanging loose and lopsided
    collar = bez((268, 676), (330, 716), (322, 796), (262, 828))
    cv.line(collar, INK, 34)
    cv.line(collar, (36, 132, 150), 26)
    for t in (0.15, 0.4, 0.65, 0.9):
        x, y = collar[int(t * (len(collar) - 1))]
        cv.circle((x + 6, y + 12), 12, GOLD, INK, 2.5)
        cv.line([(x + 2, y + 18), (x + 10, y + 18)], GOLD_D, 3)
    # the other strap never made it on: trailing unbuckled in the snow
    loose = bez((392, 866), (486, 918), (596, 896), (668, 928))
    cv.line(loose, INK, 30)
    cv.line(loose, RED_D, 22)
    bx, by = loose[-1]
    cv.rrect([bx - 4, by - 22, bx + 44, by + 22], 8, None, GOLD, 10)  # buckle
    for t in (0.25, 0.55, 0.82):
        x, y = loose[int(t * (len(loose) - 1))]
        cv.circle((x, y - 14), 10, GOLD, INK, 2.5)
    # slack reins looping from collar across the snow to the sleigh
    rein = bez((318, 742), (470, 842), (590, 760), (646, 644))
    cv.line(rein, (96, 62, 38), 9)
    rein2 = bez((322, 768), (486, 884), (606, 796), (652, 678))
    cv.line(rein2, (122, 82, 50), 8)
    # half-eaten carrot dropped beside him + spilled cocoa mug
    cv.poly([(96, 902), (168, 884), (172, 906), (104, 928)], (244, 128, 44), INK, 3.5)
    cv.line([(158, 890), (186, 862)], GREEN, 8)
    cv.line([(164, 896), (198, 878)], GREEN, 8)
    cv.rot_ell((742, 918), 44, 14, 0, (150, 96, 62, 200))  # cocoa puddle
    cv.rrect([716, 884, 756, 922], 10, (36, 132, 150), INK, 3.5)
    cv.arc([748, 890, 776, 916], 290, 80, INK, 5)
    # sleep bubbles drifting up from his nose (no letters, just bubbles)
    for (bx2, by2, br) in [(168, 700, 13), (140, 648, 19), (168, 584, 27),
                           (132, 506, 37), (176, 420, 48)]:
        cv.circle((bx2, by2), br, (210, 232, 255, 105), (255, 255, 255, 210), 3)
        cv.circle((bx2 - br * 0.35, by2 - br * 0.35), br * 0.22, (255, 255, 255, 220))
    # little crescent + stars inside the biggest bubble: dreaming of sleep itself
    cv.circle((176, 420), 24, (252, 240, 198))
    cv.circle((190, 412), 20, (120, 140, 200, 255))
    cv.circle((146, 396), 5, GOLD)
    cv.circle((206, 446), 4, GOLD)


def snowfall(cv):
    for _ in range(150):
        x, y = random.uniform(0, W), random.uniform(0, H)
        r = random.uniform(2, 6.5)
        cv.circle((x, y), r, (255, 255, 255, random.randint(120, 235)))


def main():
    cv = Canvas()
    background(cv)
    ground_and_trees(cv)
    sleigh(cv)
    reindeer(cv)
    santa(cv)
    snowfall(cv)
    img = cv.img.resize((W, H), Image.LANCZOS)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        img.save(path, optimize=True)
    except OSError:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
        img.save(path, optimize=True)
    print(path, img.size, os.path.getsize(path))


if __name__ == "__main__":
    main()
