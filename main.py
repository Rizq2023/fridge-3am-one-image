# fridge-3am-draw: draw ONE image of a fridge's secret 3 a.m. night life.
# Concept: the milk-carton night guard has FALLEN ASLEEP on duty, while
# behind him the whole fridge is escaping - pickles marching out of their
# tipped jar, a cake slice sliding down a spaghetti rope, peas sneaking
# out of a Tupperware. One frame, one joke, no words at all.
# Pure Python + Pillow, fully deterministic (no randomness). Renders at
# 2x and downscales with LANCZOS, writes /output/entry.png (1024x1024).
# Verified: two runs produce byte-identical output
# (sha256 8c40a5f0054e73b431ea3d724362558556800b5a82f1dd4533f6024bf4807b16).
import math
import os

from PIL import Image, ImageDraw

W = H = 1024
SS = 2  # supersampling factor
CW, CH = W * SS, H * SS

# ---- palette ----
NAVY = (16, 26, 42)
WALL_TOP = (62, 88, 116)
WALL_BOT = (22, 34, 52)
WALL_SIDE = (14, 22, 36)
SHELF_TOP = (158, 182, 200)
SHELF_EDGE = (104, 130, 156)
SHELF_LINE = (70, 92, 118)
GLOW = (255, 214, 130)
BULB = (255, 240, 190)
OUTLINE = (18, 26, 40)
WHITE = (246, 246, 240)
MILK_RED = (205, 62, 62)
PICKLE = (96, 164, 74)
PICKLE_DARK = (58, 116, 44)
CAKE_PINK = (246, 172, 192)
CAKE_CREAM = (252, 236, 212)
SPAGHETTI = (238, 214, 150)
PEA = (110, 190, 90)
EGG = (250, 246, 232)
CHEESE = (250, 206, 92)
CARROT = (240, 130, 50)
TOMATO = (214, 64, 52)
GRAPE = (128, 84, 168)
JAM = (178, 44, 54)
GLASS = (178, 206, 222)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def catmull_rom(points, samples=10):
    """Smooth closed curve through points (Catmull-Rom -> dense polyline)."""
    pts = points + points[:1]
    out = []
    n = len(points)
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    return out


class Painter:
    def __init__(self):
        self.img = Image.new("RGB", (CW, CH), NAVY)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.s = SS

    def x(self, v):
        return v * self.s

    def xy(self, px, py):
        return (px * self.s, py * self.s)

    def rect(self, x0, y0, x1, y1, fill, outline=None, width=2):
        self.d.rectangle([self.x(x0), self.x(y0), self.x(x1), self.x(y1)],
                         fill=fill, outline=outline,
                         width=int(width * self.s) if outline else 1)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, width=2):
        self.d.rounded_rectangle([self.x(x0), self.x(y0), self.x(x1), self.x(y1)],
                                 radius=int(r * self.s), fill=fill,
                                 outline=outline,
                                 width=int(width * self.s) if outline else 1)

    def ell(self, cx, cy, rx, ry, fill, outline=None, width=2):
        self.d.ellipse([self.x(cx - rx), self.x(cy - ry), self.x(cx + rx), self.x(cy + ry)],
                       fill=fill, outline=outline,
                       width=int(width * self.s) if outline else 1)

    def poly(self, pts, fill, outline=None, width=2):
        p = [(self.x(a), self.x(b)) for a, b in pts]
        self.d.polygon(p, fill=fill, outline=outline,
                       width=int(width * self.s) if outline else 1)

    def blob(self, pts, fill, outline=None, width=2):
        self.poly(catmull_rom(pts, 12), fill, outline, width)

    def line(self, pts, fill, width=3):
        p = [(self.x(a), self.x(b)) for a, b in pts]
        self.d.line(p, fill=fill, width=int(width * self.s), joint="curve")

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width=3):
        self.d.arc([self.x(cx - rx), self.x(cy - ry), self.x(cx + rx), self.x(cy + ry)],
                   a0, a1, fill=fill, width=int(width * self.s))


def draw_background(p):
    # back wall: vertical gradient, warmer near the bulb at top centre
    for yy in range(0, CH, 4):
        t = yy / CH
        col = lerp(WALL_TOP, WALL_BOT, t)
        p.d.rectangle([0, yy, CW, yy + 4], fill=col)
    # side walls (darker), with a soft inner edge
    p.d.rectangle([0, 0, 54 * SS, CH], fill=WALL_SIDE)
    p.d.rectangle([CW - 54 * SS, 0, CW, CH], fill=WALL_SIDE)
    p.d.rectangle([54 * SS, 0, 62 * SS, CH], fill=(30, 46, 66))
    p.d.rectangle([CW - 62 * SS, 0, CW - 54 * SS, CH], fill=(30, 46, 66))
    # warm glow from the bulb, top centre: concentric translucent discs
    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r in range(520, 0, -8):
        a = int(72 * (1 - r / 520) ** 1.6)
        gd.ellipse([512 * SS - r * SS, 96 * SS - r * SS * 0.82,
                    512 * SS + r * SS, 96 * SS + r * SS * 0.82],
                   fill=GLOW + (a,))
    p.img.paste(Image.alpha_composite(p.img.convert("RGBA"), glow).convert("RGB"), (0, 0))
    p.d = ImageDraw.Draw(p.img, "RGBA")


def draw_bulb(p):
    # fixture + glowing bulb, top centre
    p.rrect(478, 34, 546, 58, 6, (40, 52, 68), OUTLINE, 2)
    p.ell(512, 88, 26, 30, BULB, OUTLINE, 2)
    p.ell(512, 88, 14, 17, (255, 252, 230))
    # light rays (short, soft)
    for ang in (-55, -28, 0, 28, 55):
        a = math.radians(ang)
        x0 = 512 + 34 * math.sin(a)
        y0 = 112 + 26 * math.cos(a)
        x1 = 512 + 62 * math.sin(a)
        y1 = 112 + 52 * math.cos(a)
        p.line([(x0, y0), (x1, y1)], (255, 226, 150, 170), 3)


def draw_shelf(p, y, x0=62, x1=962):
    # glass shelf: pale top face + darker front edge
    p.rrect(x0, y, x1, y + 14, 5, SHELF_TOP, SHELF_LINE, 2)
    p.rect(x0, y + 10, x1, y + 16, SHELF_EDGE)
    p.line([(x0 + 8, y + 3), (x1 - 8, y + 3)], (214, 230, 240, 160), 2)


def draw_jam_jar(p, cx, base):
    p.rrect(cx - 34, base - 78, cx + 34, base, 10, JAM, OUTLINE, 2)
    p.rrect(cx - 38, base - 96, cx + 38, base - 74, 6, (232, 190, 90), OUTLINE, 2)
    p.ell(cx - 16, base - 58, 10, 12, (226, 96, 104))
    p.line([(cx - 24, base - 30), (cx - 8, base - 30)], (232, 150, 158, 200), 3)


def draw_bottle(p, cx, base, body, cap, h=110):
    p.rrect(cx - 20, base - h, cx + 20, base, 9, body, OUTLINE, 2)
    p.rrect(cx - 12, base - h - 16, cx + 12, base - h + 2, 4, cap, OUTLINE, 2)
    p.line([(cx - 12, base - h + 18), (cx - 12, base - 26)], (255, 255, 255, 110), 3)


def draw_cheese(p, cx, base):
    p.ell(cx, base - 26, 46, 26, CHEESE, OUTLINE, 2)
    p.ell(cx - 26, base - 34, 7, 5, (222, 168, 52))
    p.ell(cx + 12, base - 20, 9, 6, (222, 168, 52))
    p.ell(cx + 24, base - 38, 5, 4, (222, 168, 52))
    p.line([(cx - 40, base - 12), (cx + 40, base - 12)], (222, 168, 52), 2)


def draw_butter_block(p, cx, base):
    p.rrect(cx - 34, base - 26, cx + 34, base, 6, (250, 220, 110), OUTLINE, 2)
    p.line([(cx - 34, base - 13), (cx + 34, base - 13)], (226, 188, 70), 2)


def draw_juice_box(p, cx, base, col):
    p.rrect(cx - 24, base - 74, cx + 24, base, 5, col, OUTLINE, 2)
    p.line([(cx + 8, base - 74), (cx + 18, base - 96)], (240, 240, 240), 4)
    p.rrect(cx - 24, base - 74, cx + 24, base - 56, 5, (255, 255, 255, 70))


def draw_yogurt(p, cx, base, col):
    p.poly([(cx - 22, base - 40), (cx + 22, base - 40), (cx + 16, base), (cx - 16, base)],
           col, OUTLINE, 2)
    p.ell(cx, base - 40, 22, 7, (250, 250, 246), OUTLINE, 2)


def draw_lettuce(p, cx, base):
    p.blob([(cx - 52, base - 8), (cx - 40, base - 44), (cx - 12, base - 58),
            (cx + 18, base - 52), (cx + 44, base - 34), (cx + 52, base - 8),
            (cx + 30, base + 2), (cx - 28, base + 2)],
           (96, 178, 92), OUTLINE, 2)
    p.arc(cx, base - 26, 26, 18, 200, 340, (60, 130, 60), 2)
    p.arc(cx - 14, base - 18, 14, 10, 200, 340, (60, 130, 60), 2)


def draw_tomato(p, cx, base):
    p.ell(cx, base - 24, 26, 24, TOMATO, OUTLINE, 2)
    p.poly([(cx, base - 52), (cx - 12, base - 40), (cx - 4, base - 40),
            (cx, base - 34), (cx + 4, base - 40), (cx + 12, base - 40)],
           (70, 150, 70), OUTLINE, 2)
    p.ell(cx - 10, base - 34, 6, 5, (240, 120, 110))


def draw_grapes(p, cx, base):
    pts = [(cx - 18, base - 62), (cx + 6, base - 66), (cx + 26, base - 52),
           (cx - 26, base - 38), (cx, base - 40), (cx + 20, base - 26),
           (cx - 8, base - 16), (cx + 12, base - 8)]
    for gx, gy in pts:
        p.ell(gx, gy, 11, 11, GRAPE, OUTLINE, 2)
    p.line([(cx, base - 66), (cx + 6, base - 84)], (90, 140, 70), 3)


def draw_carrot(p, cx, base, tilt=0):
    p.poly([(cx - 12, base - 52), (cx + 12, base - 52), (cx + 2 + tilt, base)],
           CARROT, OUTLINE, 2)
    for lx, ly in ((cx - 6, base - 62), (cx + 2, base - 66), (cx + 10, base - 60)):
        p.line([(cx, base - 52), (lx, ly)], (80, 160, 70), 3)


def draw_egg_carton(p, cx, base):
    p.rrect(cx - 78, base - 34, cx + 78, base, 8, (168, 178, 188), OUTLINE, 2)
    for i in range(6):
        ex = cx - 58 + i * 23
        p.ell(ex, base - 52, 12, 16, EGG, OUTLINE, 2)
        p.ell(ex - 4, base - 60, 4, 5, (255, 255, 255))
    p.line([(cx - 78, base - 34), (cx + 78, base - 34)], SHELF_LINE, 2)


def draw_tupperware(p, cx, base):
    # open container with peas sneaking out to the right
    p.rrect(cx - 72, base - 52, cx + 72, base, 10, (176, 208, 224, 235), OUTLINE, 2)
    p.line([(cx - 60, base - 40), (cx + 60, base - 40)], (255, 255, 255, 150), 3)
    # lid, ajar: a clear rounded lid leaning against the left rim
    p.poly([(cx - 108, base - 118), (cx - 46, base - 60), (cx - 26, base - 72),
            (cx - 88, base - 130)], (240, 244, 248), OUTLINE, 2)
    p.line([(cx - 100, base - 112), (cx - 40, base - 66)], (200, 210, 220), 2)
    # peas escaping in a line to the right
    for i, (px, py) in enumerate([(cx + 92, base - 10), (cx + 118, base - 8),
                                  (cx + 142, base - 12), (cx + 164, base - 8),
                                  (cx + 186, base - 12)]):
        p.ell(px, py, 11, 11, PEA, OUTLINE, 2)
        p.ell(px - 3, py - 4, 3, 3, (170, 230, 140))
        # tiny legs, mid-step
        leg = -4 if i % 2 == 0 else 4
        p.line([(px - 4, py + 9), (px - 7 + leg, py + 16)], OUTLINE, 2)
        p.line([(px + 4, py + 9), (px + 7 - leg, py + 16)], OUTLINE, 2)


def draw_pickle(p, cx, cy, s=1.0, step=0, general=False):
    """One marching pickle: capsule body, bumps, eyes, tiny legs."""
    w, h = 15 * s, 26 * s
    p.rrect(cx - w, cy - h, cx + w, cy + h, int(13 * s), PICKLE, OUTLINE, 2)
    for bx, by in ((-8, -14), (7, -4), (-6, 8), (8, 14)):
        p.ell(cx + bx * s, cy + by * s, 3.5 * s, 3.5 * s, PICKLE_DARK)
    # eyes (looking forward, to the right)
    p.ell(cx + 2 * s, cy - 10 * s, 2.6 * s, 3.4 * s, WHITE)
    p.ell(cx + 8 * s, cy - 10 * s, 2.6 * s, 3.4 * s, WHITE)
    p.ell(cx + 3 * s, cy - 10 * s, 1.4 * s, 1.8 * s, OUTLINE)
    p.ell(cx + 9 * s, cy - 10 * s, 1.4 * s, 1.8 * s, OUTLINE)
    # marching legs
    a = 5 if step % 2 == 0 else -5
    p.line([(cx - 5 * s, cy + h - 2), (cx - 9 * s + a, cy + h + 10 * s)], OUTLINE, 2)
    p.line([(cx + 5 * s, cy + h - 2), (cx + 9 * s - a, cy + h + 10 * s)], OUTLINE, 2)
    if general:
        # toothpick sword raised high
        p.line([(cx + 12 * s, cy - 6 * s), (cx + 30 * s, cy - 44 * s)], SPAGHETTI, 3)
        p.ell(cx + 30 * s, cy - 44 * s, 3 * s, 3 * s, (240, 220, 180))
        # tiny cheese-slice flag on a second toothpick
        p.line([(cx - 12 * s, cy - 6 * s), (cx - 12 * s, cy - 40 * s)], SPAGHETTI, 3)
        p.poly([(cx - 12 * s, cy - 40 * s), (cx + 6 * s, cy - 34 * s),
                (cx - 12 * s, cy - 28 * s)], CHEESE, OUTLINE, 2)


def draw_tipped_jar(p, cx, base):
    # pickle jar knocked on its side, open mouth to the right, lid off
    p.rrect(cx - 62, base - 46, cx + 62, base - 2, 16, (190, 216, 228, 220), OUTLINE, 2)
    # two pickles still visible through the glass, so it reads as a pickle jar
    p.ell(cx - 30, base - 26, 12, 16, PICKLE, OUTLINE, 2)
    p.ell(cx + 2, base - 26, 12, 16, PICKLE, OUTLINE, 2)
    p.ell(cx + 62, base - 24, 10, 22, (120, 150, 168), OUTLINE, 2)
    p.ell(cx - 62, base - 24, 12, 22, (190, 216, 228, 220), OUTLINE, 2)
    p.line([(cx - 40, base - 34), (cx + 30, base - 34)], (255, 255, 255, 130), 3)
    # lid lying beside it
    p.ell(cx - 92, base - 8, 16, 7, (232, 190, 90), OUTLINE, 2)


def draw_cake(p, cx, base):
    # round cake on a plate, one slice already gone (wedge gap at front-right)
    p.ell(cx, base - 6, 78, 12, (240, 244, 248), OUTLINE, 2)
    p.ell(cx, base - 52, 64, 46, CAKE_CREAM, OUTLINE, 2)
    p.ell(cx, base - 62, 64, 30, CAKE_PINK, OUTLINE, 2)
    # wedge gap: the missing slice, shown as a shadowed cut face (NOT black)
    p.poly([(cx + 8, base - 60), (cx + 62, base - 40), (cx + 58, base - 10),
            (cx + 8, base - 16)], (198, 174, 148), OUTLINE, 2)
    p.line([(cx + 8, base - 60), (cx + 8, base - 16)], (160, 134, 108), 2)
    # cherry on top + frosting drips
    p.ell(cx - 20, base - 84, 10, 10, (200, 40, 50), OUTLINE, 2)
    for dx in (-40, -8, 26, 52):
        p.ell(cx + dx, base - 66, 6, 8, CAKE_PINK)


def draw_spaghetti_rope(p, x0, y0, x1, y1):
    pts = []
    steps = 26
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t + 7 * math.sin(t * math.pi * 5)
        y = y0 + (y1 - y0) * t
        pts.append((x, y))
    p.line(pts, SPAGHETTI, 4)
    p.line([(x - 2, y + 2) for x, y in pts], (206, 176, 108), 2)


def draw_escaping_slice(p, cx, cy, s=1.3):
    # the missing cake slice, sliding down the rope
    pts = [(cx, cy - 34), (cx + 34, cy - 6), (cx + 30, cy + 18), (cx, cy + 10)]
    pts = [(cx + (a - cx) * s, cy + (b - cy) * s) for a, b in pts]
    p.poly(pts, CAKE_CREAM, OUTLINE, 2)
    top = [(cx, cy - 34), (cx + 34, cy - 6), (cx + 26, cy - 2), (cx, cy - 20)]
    top = [(cx + (a - cx) * s, cy + (b - cy) * s) for a, b in top]
    p.poly(top, CAKE_PINK, OUTLINE, 2)
    p.ell(cx + 22 * s, cy - 2, 5, 5, (200, 40, 50), OUTLINE, 2)


def draw_milk_guard(p, cx, base):
    """The big sleeping milk carton, leaning on a butter dish."""
    # butter dish he leans on (left)
    bx = cx - 168
    p.rrect(bx - 46, base - 34, bx + 46, base, 8, (250, 220, 110), OUTLINE, 2)
    p.ell(bx, base - 40, 46, 12, (252, 232, 140), OUTLINE, 2)
    # carton body: slight lean (top shifted left)
    top_shift = -22
    x0, x1 = cx - 118, cx + 118
    y_top, y_bot = base - 300, base
    pts = [(x0 + top_shift, y_top + 62), (x1 + top_shift, y_top + 62),
           (x1, y_bot), (x0, y_bot)]
    p.poly(pts, WHITE, OUTLINE, 3)
    # gable top
    p.poly([(x0 + top_shift, y_top + 62), (cx + top_shift, y_top),
            (x1 + top_shift, y_top + 62)], (238, 238, 232), OUTLINE, 3)
    p.line([(cx + top_shift, y_top), (cx + top_shift, y_top + 62)], OUTLINE, 2)
    # red band + red stripe
    p.poly([(x0 + top_shift + 2, y_top + 96), (x1 + top_shift - 2, y_top + 96),
            (x1 - 2, y_top + 138), (x0 + 2, y_top + 138)], MILK_RED)
    p.line([(x0 + 6, y_top + 150), (x0 + 6, y_bot - 8)], MILK_RED, 4)
    # cow spots (kept clear of the face zone below the red band;
    # none on the gable: a spot there read as a hole in v1)
    p.blob([(cx + 40, base - 66), (cx + 68, base - 78), (cx + 80, base - 50),
            (cx + 54, base - 42)], OUTLINE)
    p.blob([(cx - 92, base - 60), (cx - 70, base - 70), (cx - 62, base - 46),
            (cx - 84, base - 36)], OUTLINE)
    # CLOSED eyes below the red band: two downward sleepy curves
    p.arc(cx - 52, base - 140, 20, 13, 20, 160, OUTLINE, 4)
    p.arc(cx + 52, base - 140, 20, 13, 20, 160, OUTLINE, 4)
    # sleepy little mouth (small "o"), well below the band
    p.ell(cx, base - 100, 7, 9, OUTLINE)
    # cheek blush
    p.ell(cx - 84, base - 132, 12, 8, (244, 170, 170, 160))
    p.ell(cx + 84, base - 132, 12, 8, (244, 170, 170, 160))
    # bottle-cap helmet, bigger and clearly on the gable peak
    hx, hy = cx + top_shift - 6, y_top - 12
    p.ell(hx, hy, 44, 14, (232, 190, 90), OUTLINE, 2)
    p.line([(hx - 40, hy - 2), (hx + 40, hy - 2)], (206, 160, 60), 2)
    # Z's floating up to the right (sleep symbol, not words)
    for i, (zx, zy, zs) in enumerate([(cx + 150, base - 330, 16),
                                      (cx + 196, base - 372, 22),
                                      (cx + 250, base - 420, 28)]):
        p.line([(zx, zy), (zx + zs, zy), (zx, zy + zs), (zx + zs, zy + zs)],
               (200, 220, 240, 235), 4)


def draw_crisper(p):
    # bottom crisper drawer: fills the empty wall below the bottom shelf
    p.rrect(100, 918, 924, 994, 10, (52, 74, 100), OUTLINE, 2)
    p.rrect(100, 918, 924, 934, 10, (72, 96, 124))
    # celery stalks + a lemon peeking over the drawer rim
    for cx in (210, 246):
        p.rrect(cx - 10, 868, cx + 10, 922, 8, (110, 190, 90), OUTLINE, 2)
        p.ell(cx, 862, 14, 10, (140, 210, 110), OUTLINE, 2)
    p.ell(830, 892, 34, 24, (240, 214, 80), OUTLINE, 2)
    p.ell(818, 884, 8, 6, (250, 232, 130))
    # drawer handle
    p.rrect(462, 948, 562, 966, 8, (88, 112, 140), OUTLINE, 2)


def draw_scene():
    p = Painter()
    draw_background(p)
    draw_bulb(p)
    # ---- top shelf (y=330) ----
    draw_shelf(p, 330)
    draw_jam_jar(p, 150, 330)
    draw_bottle(p, 235, 330, (96, 150, 90), (220, 190, 90))
    draw_bottle(p, 305, 330, (150, 110, 70), (200, 60, 60), h=92)
    draw_cheese(p, 400, 330)
    draw_butter_block(p, 480, 330)
    # tipped pickle jar + the marching pickles (top-right)
    draw_tipped_jar(p, 640, 330)
    for i, px in enumerate((736, 776, 816, 856, 896, 934)):
        draw_pickle(p, px, 300, s=0.92, step=i, general=(i == 0))
    # ---- middle shelf (y=560) ----
    draw_shelf(p, 560)
    draw_cake(p, 205, 560)
    draw_grapes(p, 330, 560)
    draw_carrot(p, 385, 560)
    draw_carrot(p, 415, 560, tilt=6)
    # cake slice escaping down a spaghetti rope over the shelf edge
    draw_spaghetti_rope(p, 262, 566, 292, 700)
    draw_escaping_slice(p, 292, 712)
    # egg carton, right of the guard
    draw_egg_carton(p, 830, 560)
    # ---- bottom shelf (y=800) ----
    # (lettuce dropped: it sat fully behind the guard; tomatoes/juice fill the gap)
    draw_shelf(p, 800)
    draw_tupperware(p, 190, 800)
    draw_tomato(p, 660, 800)
    draw_tomato(p, 712, 800)
    draw_juice_box(p, 782, 800, (240, 150, 60))
    draw_juice_box(p, 842, 800, (120, 180, 110))
    draw_yogurt(p, 908, 800, (250, 220, 235))
    draw_crisper(p)
    # ---- the guard, big in the foreground (overlaps middle + bottom shelves) ----
    draw_milk_guard(p, 520, 872)
    # vignette: darken the corners so the eye stays on the guard
    vig = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for r in range(700, 0, -10):
        a = int(46 * (1 - r / 700) ** 2)
        vd.ellipse([512 * SS - r * SS, 512 * SS - r * SS,
                    512 * SS + r * SS, 512 * SS + r * SS],
                   outline=(10, 16, 28, a), width=10 * SS)
    p.img = Image.alpha_composite(p.img.convert("RGBA"), vig).convert("RGB")
    return p.img.resize((W, H), Image.LANCZOS).convert("RGB")


def main():
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    img = draw_scene()
    img.save(out_path, "PNG")
    size = os.path.getsize(out_path)
    print(f"wrote {out_path} ({size} bytes, {img.size[0]}x{img.size[1]})")


if __name__ == "__main__":
    main()
