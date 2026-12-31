"""Gravetide's land: ground, trees, buildings, battle backdrops, icons and the campaign map.

One tile is 32 pixels. Ground is seen from above; everything that stands is drawn from the front.
"""
import math
import numpy as np
from px import Art, ramp, rgb, hash2
import soldiers
from doll import Stage, Frame, curve, INK
from soldiers import SLIME, KELP, GLOW, RIM

five = lambda m: [m.tones[i] for i in (0, 1, 2, 3, 4)]
STEEL, WOOD, LEATHER, SKIN = (five(m) for m in (soldiers.STEEL, soldiers.WOOD, soldiers.LEATHER, soldiers.SKIN))
HORSE = {n: five(m) for n, m in soldiers.HORSE.items()}
GOLDEN = [soldiers.GOLD.tones[i] for i in (0, 2, 4, 5)]
TEAM = {'b': dict(cloth=five(soldiers.BLUE), gold=GOLDEN), 'r': dict(cloth=five(soldiers.ROBE), gold=five(soldiers.BONE)[1:])}

GRASS = ramp('#26302a #303c31 #3b4938 #495840 #63704d')
DIRT = ramp('#2a231f #3a3029 #4c4034 #615240 #7c6b52')
ROCK = ramp('#1c1e26 #30333d #484c55 #666a6e #90928c')
WATER = ramp('#0a1419 #0f1f24 #162e32 #245048 #6da886')
LEAF = ramp('#0b110f #16211b #223227 #334735 #556849')
PINE = ramp('#080d10 #101a1c #1a2a2a #294039 #48604c')
STRAW = ramp('#2e2413 #5c4822 #927638 #c4a55c #ead9a0')
STONE = ramp('#1a1c25 #343843 #545a64 #7c8286 #b0b2a8')
PLASTER = ramp('#332a26 #5c4f43 #857560 #ab9b7e #cfc2a0')
FIRE = ramp('#6a1e0c #b84a16 #f0912c #ffcf62 #fff4c4')


def noise(a, k, scale, period=32):
    """Smooth, tiling noise in 0..1."""
    x, y = a.xx / scale, a.yy / scale
    n = period // scale
    x0, y0 = np.floor(x), np.floor(y)
    u, v = x - x0, y - y0
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    h = lambda i, j: hash2((x0 + i) % n, (y0 + j) % n, k)
    return (h(0, 0) * (1 - u) + h(1, 0) * u) * (1 - v) + (h(0, 1) * (1 - u) + h(1, 1) * u) * v


# ── ground ──────────────────────────────────────────────────────────────────

def grass(k, w=32, h=32, colors=GRASS):
    a = Art(w, h)
    # The same broad noise under every variant, so their edges meet.
    a.tone(np.ones((h, w), bool), 0.26 + noise(a, 1, 8) * 0.42, colors, 0.14)
    for i in range(9):
        x, y = int(hash2(i, k, 3) * 28) + 2, int(hash2(i, k, 4) * 27) + 3
        a.dot(x, y, colors[4]); a.dot(x, y + 1, colors[1]); a.dot(x + 1, y - 1, colors[4]); a.dot(x + 2, y, colors[1])
    if k == 2:
        for x, y in ((9, 11), (22, 20), (17, 6)):
            for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                a.dot(x + dx, y + dy, (150, 156, 160))
            a.dot(x, y, STRAW[2])
    if k == 3:
        for x, y in ((8, 22), (24, 9)):
            a.ball(x, y, 2.6, 1.9, ROCK)
    return a


def road(mask):
    a = grass(0)
    d = np.full((32, 32), 99.0)
    cx, cy = a.xx - 15.5, a.yy - 15.5
    arms = [(1, 0, -1), (2, 1, 0), (4, 0, 1), (8, -1, 0)]
    for bit, dx, dy in arms:
        if mask & bit:
            t = np.clip(cx * dx + cy * dy, 0, 17)
            d = np.minimum(d, np.hypot(cx - t * dx, cy - t * dy))
    if not mask:
        d = np.hypot(cx, cy)
    wob = (noise(a, 7, 4) - 0.5) * 2.6
    path = d + wob < 9
    a.put((d + wob < 10.6) & ~path, GRASS[0])
    a.tone(path, 0.45 + noise(a, 9, 4) * 0.4 - (d > 7) * 0.2, DIRT[1:], 0.15)
    for i in range(6):
        x, y = int(hash2(i, 1, 31) * 30), int(hash2(i, 2, 31) * 30)
        if d[y, x] < 7:
            a.dot(x, y, DIRT[4]); a.dot(x, y + 1, DIRT[1])
    return a


def water(f):
    a = Art(32, 32)
    p = math.tau * f / 8
    wave = np.sin(a.xx * math.tau / 32 * 2 + np.sin(a.yy * math.tau / 32 * 2 + p) * 1.2 + a.yy * math.tau / 16)
    a.tone(np.ones((32, 32), bool), 0.34 + noise(a, 3, 8) * 0.2 + wave * 0.12, WATER[:4], 0.12)
    for i in range(6):
        x, y = hash2(i, 4, 5) * 32, int(hash2(i, 5, 5) * 8) * 4
        n = 5 * math.sin(p + i * 1.3)
        for k in range(int(max(0, n))):
            a.dot((x + k) % 32, y, WATER[4])
    return a


def bridge():
    a = Art(32, 32)
    for y in range(32):
        for x in range(3, 29):
            v = 0.62 + (hash2(y // 4, 1, 8) - 0.5) * 0.3 + (hash2(x // 3, y // 4, 9) - 0.5) * 0.16
            a.px[y, x] = (*WOOD[1 + min(3, int(max(0, v) * 4))], 255) if y % 4 else (*WOOD[0], 255)
    for x in (1, 28):
        a.rect(x, 0, 3, 32, WOOD[2]); a.rect(x, 0, 1, 32, WOOD[4]); a.rect(x + 2, 0, 1, 32, WOOD[0])
    return a


def soil(crop):
    a = Art(32, 32)
    a.tone(np.ones((32, 32), bool), 0.42 + np.sin(a.yy * math.tau / 8) * 0.28 + (noise(a, 5, 4) - 0.5) * 0.25, DIRT[:4] if crop else DIRT, 0.12)
    return a


def rocky(k):
    a = Art(32, 32)
    a.tone(np.ones((32, 32), bool), 0.3 + noise(a, k, 8) * 0.35 + noise(a, k + 1, 4) * 0.25, ROCK[:4], 0.16)
    return a


def knoll():
    """The top of a hill: dry grass with a worn rim, so it stands out from the plain."""
    a = grass(1, colors=ramp('#3c4034 #4b503f #5c614a #727558 #929270'))
    edge = np.minimum(np.minimum(a.xx, 31 - a.xx), np.minimum(a.yy, 31 - a.yy)) + np.floor(noise(a, 4, 4) * 2.4)
    a.put(edge < 1.5, rgb('#8c8c6c')); a.put((edge >= 1.5) & (edge < 2.5), rgb('#3a3e34'))
    return a


def gravel():
    a = grass(1)
    m = np.hypot(a.xx - 15.5, a.yy - 15.5) + (noise(a, 6, 4) - 0.5) * 7 < 13.5
    a.tone(m, 0.35 + noise(a, 8, 4) * 0.5, ROCK[1:], 0.2)
    return a


def bank(kind):
    """The side of a raised or sunken tile."""
    a = Art(32, 32)
    full = np.ones((32, 32), bool)
    if kind == 'earth':
        a.tone(full, 0.72 - a.yy / 60 + (noise(a, 12, 8) - 0.5) * 0.4 - (np.abs(a.yy - 12 - np.sin(a.xx * 0.4) * 2) < 1) * 0.15, DIRT[:4], 0.12)
        for i in range(5):
            a.ball(hash2(i, 3, 2) * 32, 9 + hash2(i, 4, 2) * 20, 2.6, 1.8, ROCK)
        lip = 3 + np.round(np.abs(np.sin(a.xx * 0.8)) * 3 + hash2(a.xx, 0, 3) * 2)
        a.put(a.yy < lip, GRASS[1]); a.put(a.yy < lip - 2, GRASS[2])
    else:
        a.tone(full, 0.7 - a.yy / 55 + (noise(a, 14, 8) - 0.5) * 0.6 - (np.abs((a.xx * 0.7 + a.yy) % 16 - 8) < 0.8) * 0.2, ROCK[:4], 0.14)
    return a


def overlay(color, light, f=0):
    a = Art(32, 32)
    edge = (a.xx < 2) | (a.yy < 2) | (a.xx > 29) | (a.yy > 29)
    a.put(~edge, color, 105)
    a.put((((a.xx + a.yy).astype(int) + f * 4) % 16 < 2) & ~edge, light, 120)
    a.put(edge, light, 215)
    a.put(((a.xx < 1) | (a.xx > 30)) & ((a.yy < 1) | (a.yy > 30)), light, 0)
    return a


def cursor(f):
    a = Art(40, 40)
    o = [0, 1, 2, 1][f]
    for sx in (0, 1):
        for sy in (0, 1):
            for t, c in ((4, INK), (2, (255, 250, 214))):
                p = o + (4 - t) // 2
                n = 11 - (4 - t)
                x, y = p if not sx else 40 - p - n, p if not sy else 40 - p - t
                a.rect(x, y, n, t, c)
                x, y = p if not sx else 40 - p - t, p if not sy else 40 - p - n
                a.rect(x, y, t, n, c)
    return a


def shadow(w, h):
    a = Art(w, h)
    d = np.hypot((a.xx - w / 2 + .5) / (w / 2), (a.yy - h / 2 + .5) / (h / 2))
    a.put(d < 1, (20, 24, 40), 80)
    a.put(d < 0.8, (20, 24, 40), 120)
    return a


# ── what grows ──────────────────────────────────────────────────────────────

def oak(k):
    """A dead tree. Nothing has come into leaf since the star went out."""
    a = Stage(48, 56, (120, 140, 150), 0.3)
    wood = soldiers.Mat('#0a0908 #1a1613 #2d2722 #443c34 #62584a #877b66', amb=0.12)
    def limb(x, y, deg, n, r, depth, i):
        bend = (hash2(i, k, depth) - 0.5) * 46
        x1, y1 = x + math.cos(math.radians(deg)) * n, y + math.sin(math.radians(deg)) * n
        mx, my = (x + x1) / 2 + bend * 0.05, (y + y1) / 2
        if depth:
            for j in range(2 + (hash2(i, k, 7) > 0.6)):
                limb(x1, y1, deg + (-34 + 34 * j) + (hash2(i, j, k + 9) - 0.5) * 38, n * (0.62 + hash2(i, j, k) * 0.24), r * 0.62, depth - 1, i * 3 + j + 1)
        a.cord([(x, y), (mx, my), (x1, y1)], r, r * 0.62, wood, group=1, need=0.32)
    limb(24, 53, -92 + (k - 1) * 6, 17, 3.0, 3, 1)
    for x in (-5, 0, 6):
        a.cord([(24, 50), (24 + x, 54.5)], 2, 0.8, wood, smooth=False, group=1)
    a.outline()
    return a


def pine(k):
    a = Art(32, 52)
    a.rect(14, 44, 4, 7, WOOD[2]); a.rect(14, 44, 1, 7, WOOD[3])
    for i in range(4):
        y0, h, w = 33 - i * 9.5, 15, 13.5 - i * 2.4
        t = (a.yy - y0) / h
        m = (t >= 0) & (t < 1 - 0.12 * (np.sin(a.xx * 1.7 + k + i) > 0)) & (np.abs(a.xx - 16) < t * w + 0.7)
        a.seam(m, PINE[0])
        a.tone(m, 0.62 - t * 0.35 + (a.xx - 16) / 32 + (hash2(a.xx, a.yy, k) - 0.5) * 0.3, PINE[1:], 0.1)
    a.outline(INK)
    return a


def peak(k):
    a = Art(64, 60)
    ridges = [((30, 4), 27, 54), ((48, 24), 15, 34), ((13, 27), 13, 31)] if k == 0 else [((36, 8), 26, 50), ((16, 20), 15, 38), ((52, 32), 11, 26)]
    for (x, y), w, h in reversed(ridges):
        t = (a.yy - y) / h
        jag = np.round(np.sin(a.yy * 0.6 + k) * 1.5 + hash2(np.floor(a.yy / 3), x, 4) * 3)
        m = (t >= 0) & (t <= 1) & (np.abs(a.xx - x) < t * w + jag * np.clip(t * 5, 0, 1) - 0.4) & (a.yy < 59)
        a.seam(m, ROCK[0])
        crest = x + np.sin(a.yy * 0.33 + k) * 3.5
        lit = np.where(a.xx > crest, 0.80, 0.34) - t * 0.18 + (hash2(np.floor((a.xx + a.yy) / 4), np.floor((a.xx - a.yy) / 5), k) - .5) * 0.3
        a.tone(m, lit, ROCK, 0.12)
        snow = m & (t < 0.30 + 0.07 * np.sin(a.xx * 1.1 + k))
        a.put(snow, (150, 160, 172)); a.put(snow & (a.xx < crest), (86, 96, 116))
    a.outline(INK)
    return a


def tussock(k):
    """Boulders and brush for the high ground."""
    a = Art(32, 24)
    a.ball(10 + k * 3, 16, 7, 6, ROCK, dither=0.2); a.ball(20, 18, 5, 4, ROCK, dither=0.2)
    a.ball(26 - k * 18, 19, 4, 3.4, LEAF, dither=0.3)
    a.outline(INK)
    return a


def wheat(f, h=22):
    a = Art(32, 28)
    for i in range(15):
        x = 2 + i * 2 + hash2(i, 1) * 1.5
        top = 28 - h + hash2(i, 2) * 5
        sway = math.sin(math.tau * f / 4 + i * 0.35) * 2
        a.line(x, 27, x + sway, top + 5, STRAW[1])
        a.limb(x + sway, top + 5, x + sway * 1.4, top, 1.5, 0.9, STRAW, seam=False)
        a.dot(x + sway * 1.4, top - 1, STRAW[4])
    a.outline(rgb('#120d08'))
    return a


def ore(f):
    a = Art(36, 28)
    for x, y, r in ((9, 20, 7), (26, 19, 8), (17, 14, 9), (18, 22, 7)):
        a.ball(x, y, r, r * 0.82, ROCK, dither=0.2)
    for i, (x, y) in enumerate(((13, 10), (20, 14), (27, 16), (9, 18), (17, 20), (24, 22), (16, 13))):
        a.ball(x, y, 2.6, 2.1, GOLDEN[:1] + GOLDEN, seam=True)
    x, y = ((20, 12), (28, 15), (9, 16), (0, 0))[f]
    if f < 3:
        for d in range(-3, 4):
            a.dot(x + d, y, (255, 255, 240)); a.dot(x, y + d, (255, 255, 240))
    a.outline(INK)
    return a


def crop():
    a = Art(32, 16)
    for i in range(6):
        x = 4 + i * 5
        a.ball(x, 11, 2.6, 2.8, LEAF, seam=False)
        a.dot(x, 8, STRAW[3]); a.dot(x + 1, 7, STRAW[4]); a.dot(x - 1, 8, STRAW[2])
    a.outline(INK)
    return a


# ── what people build ───────────────────────────────────────────────────────

def wall(a, x, y, w, h, colors, brick=True):
    m = (a.xx >= x) & (a.xx < x + w) & (a.yy >= y) & (a.yy < y + h)
    a.seam(m, INK)
    lit = 0.78 - (a.xx - x) / w * -0.08 - (a.yy - y) / h * 0.22 - (a.xx - x < 2) * 0.2
    if brick:
        row = np.floor((a.yy - y) / 4)
        joint = ((a.yy - y) % 4 < 1) | ((a.xx + row * 3) % 7 < 1)
        lit = lit - joint * 0.24 + (hash2(np.floor((a.xx + row * 3) / 7), row, 6) - .5) * 0.2
    a.tone(m, lit, colors[1:], 0.05)


def frame(a, x, y, w, h, posts):
    """Timbers over plaster."""
    for p in posts:
        a.rect(x + p, y, 2, h, WOOD[1]); a.rect(x + p, y, 1, h, WOOD[2])
    a.rect(x, y + h // 2, w, 2, WOOD[1]); a.rect(x, y, w, 2, WOOD[1])


def roof(a, x, y, w, h, over, colors, lean=0.35):
    """A pitched roof seen from the front and above; `y` is its ridge."""
    t = (a.yy - y) / h
    m = (t >= 0) & (t < 1) & (a.xx >= x - over * t + (1 - t) * lean * h * 0.4) & (a.xx < x + w + over * t - (1 - t) * lean * h * 0.4)
    a.seam(m, INK)
    row = np.floor((a.yy - y) / 4)
    lit = 0.88 - t * 0.38 - ((a.yy - y) % 4 < 1) * 0.2 - ((a.xx + row * 3) % 6 < 1) * 0.12 + (hash2(np.floor((a.xx + row * 3) / 6), row, 2) - .5) * 0.16
    a.tone(m, lit, colors[1:])
    a.put(m & (t < 1.5 / h), colors[4])
    a.put(m & (t >= 1 - 1.2 / h), colors[0])


def door(a, x, y, w, h):
    a.rect(x - 1, y - 1, w + 2, h + 1, WOOD[0])
    a.rect(x, y, w, h, WOOD[1])
    for k in range(0, w, 3):
        a.rect(x + k, y, 1, h, WOOD[2])
    a.dot(x + w - 2, y + h // 2, STRAW[3])


def window(a, x, y, w=4, h=5):
    a.rect(x - 1, y - 1, w + 2, h + 2, WOOD[0]); a.rect(x, y, w, h, FIRE[3]); a.rect(x, y, w, 1, FIRE[4])
    a.rect(x + w // 2, y, 1, h, WOOD[1])


def flag(a, x, y, t, f, h=16):
    a.rect(x, y, 1, h, WOOD[3]); a.dot(x, y - 1, STRAW[3])
    for i in range(10):
        dy = round(math.sin(i * 0.7 - f * math.tau / 4) * 1.3 * i / 9)
        for j in range(6):
            a.dot(x + 1 + i, y + 1 + j + dy, t['cloth'][3 if j < 2 else 2])
        a.dot(x + 1 + i, y + 6 + dy, t['cloth'][1])


def crenels(a, x, y, w, colors):
    for i in range(0, w, 6):
        a.rect(x + i - 1, y - 5, 5, 6, INK); a.rect(x + i, y - 4, 3, 5, colors[3]); a.rect(x + i, y - 4, 3, 1, colors[4])


def centre(t, f):
    a = Art(72, 76)
    wall(a, 26, 16, 20, 30, STONE); window(a, 34, 22)
    roof(a, 25, 3, 22, 14, 3, t['cloth'], 1.4)
    wall(a, 10, 46, 52, 27, PLASTER, False); frame(a, 10, 46, 52, 27, (0, 12, 38, 50))
    roof(a, 12, 32, 48, 17, 5, t['cloth'])
    door(a, 31, 58, 10, 15); window(a, 15, 61, 5, 5); window(a, 51, 61, 5, 5)
    a.ball(36, 53, 3, 3, t['gold'])
    flag(a, 36, -3 + 4, t, f, 6)
    a.outline(INK)
    return a


def house(t, f):
    a = Art(48, 52)
    a.rect(33, 10, 6, 14, STONE[2]); a.rect(33, 10, 2, 14, STONE[1]); a.rect(32, 9, 8, 3, STONE[3])
    wall(a, 8, 30, 32, 19, PLASTER, False); frame(a, 8, 30, 32, 19, (0, 10, 20, 30))
    roof(a, 9, 15, 30, 18, 4, t['cloth'])
    door(a, 20, 38, 7, 11); window(a, 11, 41, 5, 5); window(a, 32, 41, 5, 5)
    a.outline(INK)
    return a


def barracks(t, f):
    a = Art(58, 56)
    wall(a, 6, 32, 44, 21, STONE)
    roof(a, 8, 16, 40, 18, 4, t['cloth'])
    door(a, 22, 40, 11, 13)
    for x in (14, 41):
        a.ball(x, 43, 4.6, 5.4, t['cloth']); a.ball(x, 43, 1.6, 1.6, t['gold'], seam=False)
    a.line(21, 26, 34, 14, STEEL[4]); a.line(21, 14, 34, 26, STEEL[4]); a.line(22, 26, 35, 14, STEEL[2]); a.line(22, 14, 35, 26, STEEL[2])
    flag(a, 45, 5, t, f)
    a.outline(INK)
    return a


def archery(t, f):
    a = Art(62, 54)
    for x in (6, 28, 47):
        a.rect(x, 24, 3, 27, WOOD[2]); a.rect(x, 24, 1, 27, WOOD[3])
    wall(a, 8, 30, 40, 9, WOOD, True)
    roof(a, 8, 10, 40, 16, 4, t['cloth'])
    for x in (17, 38):
        for r, c in ((8, STRAW[1]), (7, (168, 158, 134)), (5, TEAM['r']['cloth'][2]), (3, (168, 158, 134)), (1.4, TEAM['r']['cloth'][2])):
            a.put(np.hypot(a.xx - x, a.yy - 42) <= r, c)
        a.line(x + 1, 42, x + 7, 37, WOOD[3]); a.rect(x + 7, 35, 2, 2, (255, 255, 255))
    flag(a, 49, 3, t, f)
    a.outline(INK)
    return a


def market(t, f):
    """A stall under a striped awning, open late."""
    a = Art(66, 56)
    a.rect(10, 26, 46, 27, WOOD[0])                          # the dark under the awning
    for x in (8, 32, 55):
        a.rect(x, 14, 3, 39, WOOD[2]); a.rect(x, 14, 1, 39, WOOD[3])
    for k, (x, y) in enumerate(((15, 32), (22, 31), (40, 31), (48, 32))):    # hung goods
        a.rect(x, 26, 1, y - 26, WOOD[1])
        a.limb(x, y, x, y + 4, 1.8, 2.4, LEATHER if k % 2 else HORSE['bay'])
    wall(a, 6, 41, 54, 12, WOOD, True)
    for x, c in ((10, STRAW), (15, STRAW), (20, STRAW), (39, GOLDEN[:1] + GOLDEN), (43, GOLDEN[:1] + GOLDEN), (41, GOLDEN[:1] + GOLDEN), (50, LEAF), (55, LEAF)):
        a.ball(x, 40 - (x == 41) * 3, 2.8, 2.2, c)
    a.limb(28, 39, 28, 35, 2.6, 1.6, five(soldiers.RUST)); a.limb(33, 39, 33, 36, 2.2, 1.4, STONE)
    cream = PLASTER
    for i in range(10):                                      # awning, stripe by stripe
        c = t['cloth'] if i % 2 == 0 else cream
        for y in range(12, 28):
            lean = (y - 12) / 16
            x0, x1 = 33 + (i - 5) * (5.2 + lean * 1.3), 33 + (i - 4) * (5.2 + lean * 1.3)
            hem = 27 if abs((x0 + x1) / 2 - 33) > 60 else 28
            a.rect(round(x0), y, max(1, round(x1) - round(x0)), 1, c[4 if y < 14 else 3 if y < 20 else 2 if y < 25 else 1])
        x = 33 + (i - 4.5) * 6.5
        a.ball(x, 28, 3.2, 2.6, c)
    a.ball(33, 33, 2.4, 3, FIRE); a.rect(32, 28, 2, 2, WOOD[1])   # lamp
    flag(a, 58, 1, t, f, 14)
    a.outline(INK)
    return a


def stable(t, f):
    a = Art(56, 56)
    wall(a, 6, 32, 44, 21, WOOD, True)
    roof(a, 8, 13, 40, 21, 4, t['cloth'])
    a.rect(12, 38, 14, 15, WOOD[0]); a.rect(30, 38, 14, 15, WOOD[0])
    for x, c in ((15, 'bay'), (33, 'white')):
        a.limb(x, 52, x + 3, 44, 3.6, 3, HORSE[c]); a.limb(x + 3, 43, x + 8, 46, 2.8, 2.1, HORSE[c]); a.limb(x + 1, 42, x + 1, 39, 1.2, .6, HORSE[c]); a.dot(x + 5, 43, INK)
    for x in (12, 30):
        a.rect(x, 48, 14, 2, WOOD[3]); a.rect(x, 51, 14, 2, WOOD[2])
    a.ball(28, 24, 4, 4, STRAW); a.ball(28, 25, 2, 2.6, [WOOD[0]] * 5, seam=False)
    a.outline(INK)
    return a


def smithy(t, f):
    a = Art(56, 58)
    wall(a, 34, 6, 11, 30, STONE); a.rect(33, 5, 13, 3, STONE[3])
    wall(a, 7, 34, 42, 21, STONE)
    roof(a, 9, 19, 38, 17, 4, t['cloth'])
    a.rect(12, 41, 14, 14, WOOD[0]); 
    for i in range(12):
        h = 4 + 5 * abs(math.sin(i * 1.7 + f * 1.9))
        for j in range(int(h)):
            a.dot(13 + i, 54 - j, FIRE[min(4, 4 - int(j * 0.5))])
    a.rect(33, 48, 10, 3, STEEL[3]); a.rect(30, 48, 4, 2, STEEL[2]); a.rect(36, 51, 4, 3, STEEL[1]); a.rect(34, 53, 8, 2, STEEL[2])
    a.outline(INK)
    return a


def mill(t, f):
    a = Art(64, 72)
    s = (a.yy - 24) / 44
    m = (s >= 0) & (s <= 1) & (np.abs(a.xx - 32) < 9 + s * 6)
    a.seam(m, INK)
    a.tone(m, 0.75 + (a.xx - 32) / 40 - ((a.yy % 5) < 1) * 0.15, PLASTER[1:], 0.08)
    roof(a, 24, 10, 16, 16, 5, t['cloth'], 1.2)
    door(a, 28, 56, 8, 12); window(a, 30, 42, 5, 6)
    for k in range(4):
        u = math.tau * (k / 4 + f / 32) + 0.2
        c, d = math.cos(u), math.sin(u)
        along, over = (a.xx - 32) * c + (a.yy - 28) * d, (a.yy - 28) * c - (a.xx - 32) * d
        sail = (along >= 5) & (along < 25) & (over >= 0) & (over < 7)
        a.put(sail, (150, 140, 118)); a.put(sail & ((along % 5 < 1) | (over >= 6)), WOOD[2])
        a.line(32, 28, 32 + c * 25, 28 + d * 25, WOOD[1])
    a.ball(32, 28, 2.6, 2.6, WOOD)
    a.outline(INK)
    return a


def mine(t, f):
    a = Art(48, 48)
    for x, y, r in ((9, 38, 9), (39, 38, 9), (15, 25, 10), (33, 25, 10), (24, 19, 10)):
        a.ball(x, y, r, r * 0.95, ROCK, dither=0.2)
    a.rect(15, 27, 18, 19, INK)
    for x in (13, 32):
        a.rect(x, 25, 3, 21, WOOD[2]); a.rect(x, 25, 1, 21, WOOD[4])
    a.rect(11, 23, 26, 4, WOOD[2]); a.rect(11, 23, 26, 1, WOOD[4])
    a.limb(18, 40, 30, 40, 3.4, 3.4, STEEL)
    for i in range(6):
        a.ball(17 + i * 2.5, 36 - i % 2, 1.9, 1.7, STRAW, seam=False)
    a.ball(20, 44, 2, 2, WOOD); a.ball(28, 44, 2, 2, WOOD)
    flag(a, 24, 3, t, f, 12)
    a.outline(INK)
    return a


def castle(t, f):
    a = Art(80, 88)
    wall(a, 28, 22, 24, 40, STONE); crenels(a, 28, 22, 24, STONE); window(a, 38, 30, 4, 7)
    for x in (4, 58):
        wall(a, x, 34, 18, 51, STONE); crenels(a, x, 34, 18, STONE)
        a.rect(x + 7, 44, 3, 8, INK); a.rect(x + 7, 62, 3, 8, INK)
    wall(a, 22, 50, 36, 35, STONE); crenels(a, 22, 50, 36, STONE)
    gate = (np.abs(a.xx - 39.5) < 8) & (a.yy > 68) & (a.yy < 85) | (np.hypot(a.xx - 39.5, a.yy - 68) < 8)
    a.put(gate, INK)
    a.put(gate & ((a.xx % 4 < 1) | (a.yy % 5 < 1)), STEEL[2])
    for x in (25, 50):
        a.rect(x, 54, 5, 14, t['cloth'][2]); a.rect(x, 54, 1, 14, t['cloth'][3]); a.dot(x + 2, 59, t['gold'][3]); a.dot(x + 2, 68, t['cloth'][2])
    flag(a, 40, 4, t, f, 15); flag(a, 12, 16, t, f + 1, 14); flag(a, 67, 16, t, f + 2, 14)
    a.outline(INK)
    return a


# ── what the cult raises ────────────────────────────────────────────────────

BASALT = ramp('#07090c #12171b #1f282b #324040 #55685f')
HIDE = ramp('#120c0b #2a1c18 #453027 #64483a #8a6a52')
BONES = five(soldiers.BONE)


def theirs(w, h):
    a = Stage(w, h, RIM['r'], 0.35)
    a.yy, a.xx = np.mgrid[0:h, 0:w].astype(float)
    return a


def arms(a, spots, f, r=2.6):
    """Tentacles out of the ground: (x, y, height, lean)."""
    for i, (x, y, n, lean) in enumerate(spots):
        s = math.sin(math.tau * (f / 4 + i * 0.37)) * 1.6
        a.cord([(x, y), (x - lean * 0.3, y - n * 0.4), (x + lean + s, y - n * 0.85), (x + lean * 2 + s * 1.6, y - n), (x + lean * 2.2 + s, y - n * 0.72)], r, 0.8, SLIME)


def eye(a, x, y, r=3.0, f=0):
    a.ball((x, y), r, r * 0.72, GLOW, seam=0.3, rim=False)
    a.line((x, y - r * 0.55), (x, y + r * 0.4), INK)


BLACK = soldiers.Mat('#06080a #0f1417 #1b2326 #2c3939 #465954 #7a917f', 0.12, 8, 0.12)
HIDES = soldiers.Mat('#0f0a09 #211612 #38271f #523a2e #735442 #9a7a60', 0, amb=0.14)
BON = soldiers.BONE


def slab(a, pts, mat=None, bulge=4):
    grit = lambda X, Y: (hash2(np.floor(X / 3), np.floor(Y / 4), 3) - 0.5) * 0.10
    a.shape(pts, mat or BLACK, bulge, smooth=False, tex=grit)


def fane(t, f):
    """Their town centre: an idol of the Sleeper, seated on black steps between standing stones."""
    a = theirs(80, 92)
    arms(a, ((12, 84, 34, -4), (68, 84, 38, 4)), f, 3.2)
    slab(a, [(10, 34), (19, 30), (22, 80), (8, 80)]); slab(a, [(70, 34), (61, 30), (58, 80), (72, 80)])
    slab(a, [(7, 28), (30, 24), (31, 31), (7, 35)]); slab(a, [(73, 28), (50, 24), (49, 31), (73, 35)])
    m = soldiers.Mat('#07100e #0f211d #1c3830 #2f5549 #4c7b66 #86ab86', 0.2, 8, 0.12)
    for s in (-1, 1):                                       # wings
        a.shape([(40 + s * 8, 40), (40 + s * 20, 18), (40 + s * 25, 34), (40 + s * 21, 56), (40 + s * 8, 62)], m.dim(0.6), 6, smooth=False)
        a.line((40 + s * 9, 42), (40 + s * 22, 24), m.tones[0]); a.line((40 + s * 9, 48), (40 + s * 23, 40), m.tones[0])
    a.shape([(26, 78), (28, 56), (32, 42), (48, 42), (52, 56), (54, 78)], m, 8)
    a.capsule((33, 62), (24, 74), 6, 5, m); a.capsule((47, 62), (56, 74), 6, 5, m)
    a.capsule((31, 46), (26, 62), 4.4, 3.4, m); a.capsule((49, 46), (54, 62), 4.4, 3.4, m)
    a.ball((40, 30), 11, 12.5, m)
    for i in range(7):
        x = 32 + i * 2.7
        s = math.sin(math.tau * f / 4 + i) * 1.0
        a.cord([(x, 35), (x - 1 + s, 43), (x + (i - 3) * 0.8 - s, 53 + i % 2 * 3)], 1.9, 0.9, m)
    for s in (-1, 1):
        a.shape([(40 + s * 2, 32), (40 + s * 4.5, 28), (40 + s * 8.5, 27), (40 + s * 6, 31.5)], GLOW, 2, smooth=False, rim=False, seam=0.3)
    slab(a, [(8, 76), (72, 76), (74, 82), (6, 82)]); slab(a, [(4, 82), (76, 82), (78, 89), (2, 89)])
    for x in (15, 64):
        for j in range(5):
            u = (f + j) % 4
            a.dot((x + (j % 3) - 1, 74 - j - u * 0.6), GLOW.tones[min(3, 1 + (4 - j) // 2)])
        a.dot((x, 75), BON.tones[3]); a.dot((x - 1, 75), BON.tones[2]); a.dot((x + 1, 75), BON.tones[2])
    a.outline()
    return a


def hut(t, f):
    a = theirs(50, 52)
    a.shape([(6, 48), (10, 30), (20, 16), (25, 12), (30, 16), (40, 30), (44, 48)], HIDES, 9, tex=lambda X, Y: np.sin(X * 0.9 + np.abs(X - 25) * 0.4) * 0.09)
    for s in (-1, 1):
        a.cord([(25 + s * 17, 49), (25 + s * 13, 28), (25 + s * 2, 13), (25 - s * 4, 5)], 1.7, 1.1, BON)
    a.shape([(19, 48), (21, 34), (25, 29), (29, 34), (31, 48)], soldiers.Mat('#040405 #08080a #0d0d10'), 3, rim=False)
    a.dot((23, 41), GLOW.tones[2]); a.dot((27, 41), GLOW.tones[2])
    a.ball((25, 26), 3, 2.8, BON); a.dot((24, 26), INK); a.dot((26, 26), INK)
    a.outline()
    return a


def pool(t, f):
    """Where the drowned are raised: a cistern under an arch."""
    a = theirs(62, 58)
    for s in (-1, 1):
        a.cord([(31 + s * 22, 50), (31 + s * 24, 30), (31 + s * 15, 13), (31 + s * 1, 9)], 4.2, 3.0, BLACK)
    a.ball((31, 11), 4.6, 4.6, BLACK); eye(a, 31, 11, 3.0)
    a.ball((31, 45), 25, 9, BLACK)
    a.ball((31, 43.5), 20, 5.6, soldiers.Mat('#0c2a1c #1b5a38 #3f9a58 #8fe088', glow=True), rim=False)
    for i in range(4):
        u = (f / 4 + i * 0.27) % 1
        a.dot((20 + i * 7, 44 - u * 12), GLOW.tones[2]); a.dot((21 + i * 7, 40 - u * 9), GLOW.tones[1])
    a.cord([(26, 45), (25, 36), (27, 31)], 1.9, 1.2, soldiers.ROT); a.cord([(37, 46), (39, 38), (37, 34), (38, 31)], 1.9, 1.2, soldiers.ROT)
    for x in (12, 20, 31, 42, 50):
        a.ball((x, 52 + (x % 3)), 2.4, 2.2, BON); a.dot((x - 1, 52 + (x % 3)), INK); a.dot((x + 1, 52 + (x % 3)), INK)
    a.outline()
    return a


def ossuary(t, f):
    a = theirs(62, 56)
    slab(a, [(8, 26), (54, 26), (56, 52), (6, 52)])
    slab(a, [(3, 28), (14, 14), (48, 14), (59, 28)])
    for j in range(3):
        for i in range(6):
            x, y = 13 + i * 7 + j % 2 * 2, 33 + j * 7
            a.ball((x, y), 2.9, 2.7, BON, rim=False); a.dot((x - 1, y), INK); a.dot((x + 1, y), INK)
    for x in (12, 50):
        a.cord([(x, 14), (x + (x - 31) * 0.12, 6), (x, 0)], 2, 0.7, BON)
    eye(a, 31, 21, 4.0)
    a.outline()
    return a


def pens(t, f):
    a = theirs(60, 56)
    for i in range(5):
        x = 8 + i * 11
        a.cord([(x, 50), (x - 1, 30), (x + 3, 13), (x + 9, 7)], 2.4, 1.1, BON)
    a.shape([(4, 24), (14, 13), (48, 11), (57, 23), (46, 21), (38, 28), (28, 21), (18, 28), (12, 21)], HIDES, 5, smooth=False)
    a.capsule((18, 44), (34, 42), 6, 6, soldiers.HORSE['dark']); a.capsule((34, 40), (41, 33), 4, 3, soldiers.HORSE['dark']); a.capsule((41, 33), (48, 37), 3, 2, BON)
    a.dot((43, 33), GLOW.tones[3])
    for x in (15, 21, 32, 37):
        a.capsule((x, 46), (x, 52), 1.6, 1.2, soldiers.HORSE['dark'])
    for y in (42, 49):
        a.cord([(3, y), (30, y + 1), (57, y)], 1.4, 1.4, soldiers.WOOD)
    a.outline()
    return a


def altar(t, f):
    a = theirs(58, 60)
    slab(a, [(37, 8), (46, 4), (49, 40), (35, 40)])
    slab(a, [(6, 30), (52, 30), (54, 56), (4, 56)])
    slab(a, [(3, 32), (16, 18), (44, 18), (56, 32)])
    a.shape([(12, 55), (12, 42), (19, 36), (26, 42), (26, 55)], soldiers.Mat('#040605 #060a08'), 3, rim=False)
    for i in range(12):
        h = 4 + 6 * abs(math.sin(i * 1.7 + f * 1.9))
        for j in range(int(h)):
            a.dot((13 + i, 54 - j), GLOW.tones[max(0, 3 - int(j * 0.45))])
    a.capsule((33, 50), (47, 50), 2.4, 2.0, soldiers.BLACKIRON); a.capsule((40, 50), (40, 55), 2, 3, soldiers.BLACKIRON)
    eye(a, 40, 25, 3.2)
    a.outline()
    return a


def bonemill(t, f):
    a = theirs(64, 74)
    a.shape([(22, 68), (24, 26), (32, 14), (40, 26), (42, 68)], BLACK, 9, smooth=False)
    slab(a, [(17, 28), (32, 8), (47, 28)])
    for k in range(4):
        u = math.tau * (k / 4 + f / 32) + 0.2
        c, d = math.cos(u), math.sin(u)
        a.shape([(32 + c * 6, 30 + d * 6), (32 + c * 24, 30 + d * 24), (32 + c * 21 - d * 9, 30 + d * 21 + c * 9), (32 + c * 12 - d * 5, 30 + d * 12 + c * 5), (32 + c * 8 - d * 8, 30 + d * 8 + c * 8)], HIDES, 3, smooth=False)
        a.cord([(32, 30), (32 + c * 13, 30 + d * 13), (32 + c * 26, 30 + d * 26)], 1.5, 1.0, BON, smooth=False)
    a.ball((32, 30), 3.4, 3.2, BON); a.dot((31, 30), INK); a.dot((33, 30), INK)
    a.shape([(28, 68), (28, 58), (32, 54), (36, 58), (36, 68)], soldiers.Mat('#040605 #060a08'), 2, rim=False); a.dot((31, 62), GLOW.tones[2]); a.dot((33, 62), GLOW.tones[2])
    a.outline()
    return a


def pit(t, f):
    a = theirs(52, 50)
    for x, y, r in ((9, 40, 9), (43, 40, 9), (15, 26, 10), (37, 26, 10), (26, 19, 11)):
        a.ball((x, y), r, r * 0.95, BLACK)
    a.shape([(14, 47), (15, 33), (26, 25), (37, 33), (38, 47)], soldiers.Mat('#030405 #050708'), 4, rim=False)
    for i in range(5):
        a.cord([(17 + i * 4.6, 29 + abs(i - 2) * 2), (17.5 + i * 4.4, 35 + abs(i - 2))], 1.2, 0.5, BON)
    for i in range(6):
        a.ball((18 + i * 3.2, 45 - i % 2), 2, 1.8, soldiers.GOLD)
    arms(a, ((21, 44, 13, -3), (32, 44, 15, 3)), f, 1.9)
    a.outline()
    return a


def spire(t, f):
    """Their castle."""
    a = theirs(84, 104)
    arms(a, ((8, 98, 40, -3), (76, 98, 46, 3), (20, 100, 26, -4)), f, 3.4)
    for x, y0, w in ((16, 44, 9), (68, 40, 9)):
        slab(a, [(x - w, 98), (x - w * 0.7, y0 + 14), (x, y0), (x + w * 0.7, y0 + 14), (x + w, 98)])
        eye(a, x, y0 + 26, 2.6)
    slab(a, [(18, 98), (24, 58), (30, 26), (36, 20), (42, 2), (48, 20), (54, 26), (60, 58), (66, 98)], bulge=8)
    for s in (-1, 1):
        a.cord([(42 + s * 13, 40), (42 + s * 21, 32), (42 + s * 19, 18)], 2.6, 0.8, BLACK)
        a.cord([(42 + s * 18, 66), (42 + s * 28, 56), (42 + s * 26, 42)], 2.8, 0.8, BLACK)
    eye(a, 42, 34, 6.0)
    for x, y in ((36, 54), (48, 54), (42, 62)):
        a.shape([(x - 1.5, y + 5), (x - 1.5, y), (x, y - 2.5), (x + 1.5, y), (x + 1.5, y + 5)], GLOW, 2, smooth=False, rim=False)
    a.shape([(33, 98), (33, 84), (42, 74), (51, 84), (51, 98)], soldiers.Mat('#030405 #060807'), 4, rim=False)
    for i in range(5):
        a.cord([(35 + i * 3.6, 79 + abs(i - 2) * 2.4), (35.4 + i * 3.4, 86 + abs(i - 2) * 1.6)], 1.5, 0.5, BON)
        a.cord([(35 + i * 3.6, 98), (35.4 + i * 3.4, 92)], 1.5, 0.5, BON)
    a.outline()
    return a


BUILDINGS = [('centre', centre, fane, 4), ('house', house, hut, 1), ('barracks', barracks, pool, 4), ('range', archery, ossuary, 1), ('stable', stable, pens, 1),
             ('smithy', smithy, altar, 4), ('mill', mill, bonemill, 8), ('mine', mine, pit, 4), ('castle', castle, spire, 4), ('market', market, None, 4)]


# ── the battle screen ───────────────────────────────────────────────────────

def colossus(k=30, w=220, h=130):
    """The Sleeper, far off and very large. Mostly mist; all of it is watching."""
    a = Stage(w, h, (60, 110, 90), 0.25)
    m = soldiers.Mat('#0a1214 #0e191b #132224 #192c2d #203838 #2b4a46', amb=0.2)
    f = Frame(w / 2, h * 0.56, 0, k)
    for s in (-1, 1):
        a.shape(f.all([(s * 0.8, 1.8), (s * 1.2, 0.2), (s * 2.4, -1.6), (s * 3.3, -0.6), (s * 2.7, 0.3), (s * 3.2, 1.2), (s * 2.4, 2.4)]), m.dim(0.8), 0.5 * k, smooth=False)
        a.line(f(s * 1.2, 0.2), f(s * 3.3, -0.6), m.tones[0]); a.line(f(s * 1.1, 0.6), f(s * 2.7, 0.3), m.tones[0])
    a.shape(f.all([(-1.5, 2.6), (-1.9, 1.0), (-1.2, 0.25), (1.2, 0.25), (1.9, 1.0), (1.5, 2.6)]), m, 0.9 * k)
    a.shape(f.all([(0, -1.4), (0.55, -1.25), (0.8, -0.7), (0.62, -0.1), (0.4, 0.4), (-0.4, 0.4), (-0.62, -0.1), (-0.8, -0.7), (-0.55, -1.25)]), m, 0.8 * k)
    for i in range(9):
        x = -0.5 + i * 0.125
        z = 0.2 * math.sin(i * 2.1)
        a.cord(f.all([(x, -0.05), (x * 1.3 + z * 0.4, 0.5), (x * 1.6 - z, 1.0), (x * 2.1 + z, 1.5)]), 0.11 * k, 0.04 * k, m)
    for s in (-1, 1):
        a.shape(f.all([(s * 0.14, -0.28), (s * 0.34, -0.46), (s * 0.56, -0.48), (s * 0.42, -0.26)]), GLOW, 0.1 * k, seam=0.4, rim=False)
    return a


BW, BH = 320, 200


def backdrop(kind, watched=False):
    a = Art(BW, BH)
    full = np.ones((BH, BW), bool)
    mx, my = 160, 60
    halo = np.clip(1 - np.hypot(a.xx - mx, (a.yy - my) * 1.1) / 120, 0, 1)
    drift = np.sin(a.xx * 0.021 + np.sin(a.yy * 0.09) * 1.6) * np.sin(a.yy * 0.17 + a.xx * 0.012) * 0.10
    a.tone(full, 0.08 + a.yy / 260 + halo ** 1.6 * 0.55 + drift, ramp('#080b10 #0c1217 #121b20 #1a272a #253736 #355047 #4f7359'), 0.12)
    r0 = 25 if watched else 17
    a.ball(mx, my, r0, r0, ramp('#2f4a3a #7f9f74 #a9c48e #cfe2ac #ecf4cc'), seam=False)
    for x, y, r in ((-5, -3, 3.4), (4, 5, 2.6), (3, -6, 1.8)):
        a.ball(mx + x, my + y, r, r * 0.8, ramp('#7f9f74 #7f9f74 #8fae7e'), seam=False)

    def ridge(base, amp, k, colors, f):
        top = base - amp * (np.sin(a.xx * f + k) * 0.5 + np.sin(a.xx * f * 2.7 + k * 3) * 0.3 + np.sin(a.xx * f * 7 + k) * 0.12)
        a.tone(a.yy > top, 0.95 - (a.yy - top) / 36, colors, 0.15)
    ridge(104, 16, 1, ramp('#121a1e #18242a #20302f'), 0.026)
    if watched:
        stamp(a, colossus(26, 220, 116), 50, 36)
    ridge(124, 10, 4, ramp('#0d1316 #11191c #172324'), 0.04)
    if kind == 'forest':
        for i in range(22):
            s = pine(i) if i % 3 == 1 else oak(i)
            s.px[..., :3] = (s.px[..., :3] * (0.32 if i < 12 else 0.62)).astype(np.uint8)
            stamp(a, s, int(i * 33 % 340) - 24, 74 + (i // 12) * 14 + int(hash2(i, 5) * 8))
    if kind == 'town':
        for i, (b, x) in enumerate(((house, -14), (smithy, 34), (centre, 86), (house, 168), (mill, 214), (house, 276))):
            s = b(TEAM['b'], i)
            dark = ~((s.px[..., 0] > 180) & (s.px[..., 2] < 150))
            s.px[dark, :3] = (s.px[dark, :3] * 0.42).astype(np.uint8)
            stamp(a, s, x, 130 - s.h)
    if kind == 'hill':
        for i in range(8):
            s = peak(i % 2)
            s.px[..., :3] = (s.px[..., :3] * 0.5).astype(np.uint8)
            stamp(a, s, i * 44 - 20, 66 + i % 3 * 8)
    if kind == 'road':
        for x, n in ((34, 46), (290, 40)):                       # gibbets by the way
            a.rect(x, 132 - n, 3, n, WOOD[1]); a.rect(x, 132 - n, 1, n, WOOD[2]); a.rect(x - 12, 132 - n, 18, 3, WOOD[1])
            a.rect(x - 10, 135 - n, 1, 7, STEEL[1]); a.limb(x - 9.5, 145 - n, x - 9.5, 156 - n, 3, 2, STEEL[:4]); a.ball(x - 9.5, 145 - n, 2, 2, BONES, seam=False)
    ground = {'road': DIRT, 'hill': ROCK, 'town': DIRT}.get(kind, GRASS)
    g = a.yy > 128 + np.sin(a.xx * 0.05) * 1.5
    a.tone(g, 0.10 + (a.yy - 128) / 120 + np.sin(a.xx * 0.09 + a.yy * 0.4) * 0.05 + (hash2(np.floor(a.xx / 6), np.floor(a.yy / 2), 4) - .5) * 0.16, ground, 0.16)
    if kind in ('field', 'forest'):
        for i in range(90):
            x, y = int(hash2(i, 1) * 318), 134 + int(hash2(i, 2) * 64)
            a.line(x, y, x - 1, y - 4, GRASS[0]); a.line(x + 1, y, x + 3, y - 4, GRASS[3 if y < 165 else 4])
    else:
        a.put(g & (a.yy < 131 + np.sin(a.xx * 0.5) * 1.6), GRASS[0])
    for i in range(16):
        x, y = hash2(i, 1, 3) * 320, 138 + hash2(i, 2, 3) * 58
        if i % 5 == 0:
            a.ball(x, y, 3, 2.7, BONES[:4]); a.dot(x - 1, y, INK); a.dot(x + 1, y, INK)
        else:
            a.ball(x, y, 2.4, 1.4, ROCK)
    # Mist where the ground begins.
    m = np.exp(-((a.yy - 128 - np.sin(a.xx * 0.03) * 4) / 9) ** 2) * (0.7 + 0.3 * np.sin(a.xx * 0.045 + 1))
    for lvl, by in ((0.62, 0.22), (0.35, 0.16), (0.8, 0.2)):
        on = m + a.dither * 0.35 > lvl
        a.px[on, :3] = (a.px[on, :3] * (1 - by) + np.array((92, 122, 112)) * by).astype(np.uint8)
    return a


def stamp(a, s, x, y):
    for j, i in zip(*np.nonzero(s.px[..., 3])):
        if 0 <= y + j < a.h and 0 <= x + i < a.w:
            a.px[y + j, x + i] = s.px[j, i]


# ── icons ───────────────────────────────────────────────────────────────────

HEART = ramp('#3a0a10 #7a1a20 #b23a34 #d8644c #f0a080')


def icon(kind):
    a = Art(16, 16)
    if kind == 'food':
        for x, s in ((8, 0), (5, -2), (11, 2)):
            a.line(8, 14, x + s, 6, STRAW[1])
            for k in range(4):
                a.ball(x + s, 3 + k * 2, 1.7, 1.2, STRAW, seam=False)
    if kind == 'gold':
        a.ball(8, 8, 6, 6, STRAW); a.ball(8, 8, 3.4, 3.4, STRAW); a.rect(7, 6, 2, 4, STRAW[1])
    if kind == 'people':
        a.limb(8, 12, 8, 15, 5, 5, TEAM['b']['cloth']); a.ball(8, 5, 3.6, 3.8, SKIN)
    if kind == 'attack':
        a.line(4, 12, 13, 3, STEEL[4]); a.line(5, 12, 13, 4, STEEL[3]); a.line(3, 9, 7, 13, STRAW[2]); a.line(2, 14, 4, 12, WOOD[2])
    if kind == 'defence':
        t = (a.yy - 2) / 12
        a.tone((t >= 0) & (t <= 1) & (np.abs(a.xx - 7.5) < 6 - np.clip(t - .4, 0, 1) ** 1.5 * 11), 0.85 - (a.xx / 28) - t * .2, TEAM['b']['cloth'][1:])
        a.rect(7, 3, 2, 9, STRAW[3])
    if kind == 'move':
        a.limb(6, 3, 6, 9, 2.6, 2.4, LEATHER); a.limb(6, 11, 11, 12, 2.4, 2, LEATHER); a.rect(4, 14, 10, 1, INK); a.rect(4, 2, 5, 2, LEATHER[4])
    if kind == 'heart':
        a.ball(5, 6, 3.2, 3.2, HEART, seam=False); a.ball(10, 6, 3.2, 3.2, HEART, seam=False)
        a.put((a.yy >= 6) & (np.abs(a.xx - 7.5) < 13.5 - a.yy) & (np.abs(a.xx - 7.5) < 6.4), HEART[2]); a.rect(4, 4, 2, 2, (255, 230, 214))
    if kind == 'turn':
        a.rect(3, 2, 10, 2, WOOD[3]); a.rect(3, 13, 10, 2, WOOD[3])
        for y in range(4, 13):
            w = abs(y - 8) + 1
            a.rect(8 - w, y, w * 2, 1, (222, 238, 240) if y < 7 or w < 2 else STRAW[2] if y > 10 or y < 9 else (222, 238, 240))
        a.rect(7, 5, 2, 6, STRAW[2])
    if kind == 'crown':
        for x, y in ((3, 5), (8, 3), (13, 5)):
            a.limb(8 + (x - 8) * .7, 11, x, y, 2.4, 0.8, STRAW, seam=False)
        a.rect(3, 10, 11, 3, STRAW[2]); a.rect(3, 10, 11, 1, STRAW[4]); a.rect(7, 10, 3, 2, TEAM['r']['cloth'][2])
    if kind == 'build':
        a.line(3, 14, 10, 6, WOOD[3]); a.line(4, 14, 11, 6, WOOD[1]); a.limb(7, 3, 13, 8, 2.2, 2.2, STEEL)
    a.outline(INK)
    return a


# ── the campaign map ────────────────────────────────────────────────────────

def parchment():
    a = Art(320, 208)
    def field(scale, k):
        x, y = a.xx / scale, a.yy / scale
        x0, y0 = np.floor(x), np.floor(y)
        u, v = x - x0, y - y0
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        return (hash2(x0, y0, k) * (1 - u) + hash2(x0 + 1, y0, k) * u) * (1 - v) + (hash2(x0, y0 + 1, k) * (1 - u) + hash2(x0 + 1, y0 + 1, k) * u) * v
    n = field(44, 1) * .5 + field(20, 2) * .3 + field(9, 3) * .2
    edge = np.minimum(np.minimum(a.xx, 319 - a.xx) / 60, np.minimum(a.yy, 207 - a.yy) / 46)
    land = n * 0.7 + np.clip(edge, 0, 1) * 0.62
    sea = land < 0.62
    paper = ramp('#0f181a #15211f #1c2b27 #26382f')
    a.tone(sea, 0.35 + land * 0.7 + np.sin(a.yy * 0.9 + np.sin(a.xx * 0.12) * 2) * 0.06, paper, 0.2)
    a.tone(~sea, 0.2 + n * 0.8, ramp('#544533 #64533c #766247 #887254'), 0.25)
    coast = ~sea & (np.roll(sea, 1, 0) | np.roll(sea, -1, 0) | np.roll(sea, 1, 1) | np.roll(sea, -1, 1))
    a.put(coast, rgb('#0b0c0c'))
    wild = ~sea & (field(30, 7) > 0.6)
    a.tone(wild, 0.3 + field(9, 8) * .6, ramp('#3c4234 #48503d #565e47'), 0.3)
    # The river, and the king's road through every mission
    for x in range(20, 300):
        y = 118 + math.sin(x * 0.03) * 16 + math.sin(x * 0.09) * 5
        for d in range(-2, 3):
            if not sea[int(y + d), x]:
                a.dot(x, y + d, rgb('#1e4440') if abs(d) < 2 else rgb('#0f1614'))
    for i in range(len(NODES) - 1):
        (x0, y0), (x1, y1) = NODES[i], NODES[i + 1]
        steps = int(math.hypot(x1 - x0, y1 - y0))
        for k in range(0, steps):
            u = k / steps
            if k % 7 < 4:
                bend = math.sin(u * math.pi) * (9 if i % 2 else -9)
                x, y = x0 + (x1 - x0) * u - (y1 - y0) / steps * bend, y0 + (y1 - y0) * u + (x1 - x0) / steps * bend
                a.rect(x, y, 2, 2, rgb('#b3372c'))
    near = lambda x, y, r: any(math.hypot(x - i, y - j) < r for i, j in NODES)
    for i in range(130):
        x, y = int(hash2(i, 1, 21) * 290) + 6, int(hash2(i, 2, 21) * 170) + 10
        if sea[min(207, y + 18), min(319, x + 10)] or sea[y, x] or near(x + 8, y + 12, 22) or abs(y + 12 - 118 - math.sin(x * .03) * 16) < 16:
            continue
        s = peak(i % 2) if i % 3 == 0 else pine(i)
        small = Art(s.w // 2, s.h // 2)
        small.px = s.px[::2, ::2][:s.h // 2, :s.w // 2].copy()
        stamp(a, small, x, y)
    rim = np.minimum(np.minimum(a.xx, 319 - a.xx), np.minimum(a.yy, 207 - a.yy))
    # Things in the water, and the eye that watches the whole march
    s = Stage(320, 208, (50, 100, 80), 0.2)
    m = soldiers.Mat('#070c0c #0c1514 #13211e #1c3029 #284339 #3b5d4c')
    for i, (x, y, n, z) in enumerate(((16, 40, 34, 5), (300, 60, 44, -6), (306, 150, 36, -5), (20, 196, 40, 6), (236, 200, 34, -5), (92, 14, 20, 4))):
        s.cord([(x, y), (x + z, y - n * 0.4), (x - z, y - n * 0.75), (x + z, y - n), (x + z * 2.4, y - n * 0.86), (x + z * 2, y - n * 0.66)], 4.2, 1.0, m)
        s.cord([(x + z * 2, y + 2), (x + z * 3.4, y - n * 0.3), (x + z * 3, y - n * 0.55)], 3, 0.8, m)
    s.outline()
    over = (s.px[..., 3] > 0) & sea
    a.px[over] = s.px[over]
    a.put(rim < 3, rgb('#0a0a0c')); a.put((rim >= 3) & (rim < 5), rgb('#6a5230')); a.put(rim == 5, rgb('#0a0a0c'))
    return a


NODES = [(62, 160), (112, 152), (150, 118), (206, 140), (226, 84), (152, 56)]


def add(atlas):
    atlas.add('grass', [grass(k) for k in range(4)])
    atlas.add('road', [road(m) for m in range(16)])
    atlas.add('water', [water(f) for f in range(8)])
    atlas.add('bridge', bridge())
    atlas.add('wheatland', soil(False)); atlas.add('farmland', soil(True))
    atlas.add('knoll', knoll())
    atlas.add('rocky', [rocky(20), rocky(30)]); atlas.add('gravel', gravel())
    atlas.add('bank', [bank('earth'), bank('rock')])
    for name, c, l in (('go', (48, 104, 196), (156, 206, 255)), ('strike', (178, 30, 34), (255, 140, 112)), ('raise', (222, 170, 40), (255, 242, 170))):
        atlas.add(f'tile_{name}', [overlay(c, l, f) for f in range(4)])
    atlas.add('cursor', [cursor(f) for f in range(4)])
    atlas.add('shadow', shadow(28, 14)); atlas.add('shade', shadow(52, 26))
    atlas.add('oak', [oak(k) for k in range(3)], 24, 54); atlas.add('pine', [pine(k) for k in range(3)], 16, 50)
    atlas.add('peak', [peak(0), peak(1)], 32, 58); atlas.add('tussock', [tussock(0), tussock(1)], 16, 22)
    atlas.add('wheat', [wheat(f) for f in range(4)], 16, 27); atlas.add('ore', [ore(f) for f in range(4)], 18, 26)
    atlas.add('crop', crop(), 16, 15)
    for name, ours, their, n in BUILDINGS:
        for c, draw in (('b', ours), ('r', their)):
            if not draw:
                continue
            fr = [draw(TEAM[c], f) for f in range(n)]
            atlas.add(f'{name}_{c}', fr, fr[0].w // 2, fr[0].h - 3)
    for kind in ('food', 'gold', 'people', 'attack', 'defence', 'move', 'heart', 'turn', 'build'):
        atlas.add(f'icon_{kind}', icon(kind))
    atlas.add('crown', icon('crown'), 8, 14)
    atlas.add('campaign', parchment())
    atlas.add('colossus', colossus(), 110, 118)
    plain = Art(4, 4)
    plain.rect(0, 0, 4, 4, (255, 255, 255))
    atlas.add('plain', plain)


def add_backdrops(atlas):
    for kind in ('field', 'forest', 'hill', 'road', 'town'):
        atlas.add(f'back_{kind}', backdrop(kind))
    for kind in ('field', 'road'):
        atlas.add(f'back_{kind}_watched', backdrop(kind, True))
