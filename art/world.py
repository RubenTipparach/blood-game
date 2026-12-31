"""Seamless hull and wall textures, edge trims, and the blocks that exist in one world only."""
import math
import numpy as np
from px import Art, ramp, rgb, hash2

STEEL = ramp('#0a1117 #131e26 #1d2c35 #2a3d47 #3c545d #587378 #86a29f #c2d4c8')
WALL = ramp('#060b10 #0a1219 #0f1a22 #15232c #1c2f39 #274049')
STONE = ramp('#0e0308 #1b070d #2b0d13 #40151a #5a2020 #7d322a #ab5238 #dc8650')
DARK = ramp('#080205 #10040a #190810 #240c14 #32121a #451a1f')
BONE = ramp('#3b1a18 #6e3d2c #a8744a #d8b27c #f3e2b4')
AMBER = ramp('#3a1c10 #7a3c18 #c47324 #f0ab3c #ffe08a')
EMBER = ramp('#5a120c #a62c12 #e8621c #ffac3a #fff0a8')


def wrap(a, x, y, color):
    a.px[int(y) % a.h, int(x) % a.w] = (*color, 255)


def wrect(a, x, y, w, h, color):
    for j in range(int(h)):
        for i in range(int(w)):
            wrap(a, x + i, y + j, color)


def plate(a, x, y, w, h, c, k, seed, bolts=True):
    """One bevelled hull plate; `k` is its base tone in ramp `c`."""
    for j in range(h):
        for i in range(w):
            g = k + 0.35 - 0.7 * j / h + (hash2(x + i, y + j, seed) - 0.5) * 0.25
            t = int(np.clip(math.floor(g + 0.5 + a.dither[(y + j) % a.h, (x + i) % a.w] * 0.7), 0, len(c) - 1))
            wrap(a, x + i, y + j, c[t])
    wrect(a, x, y, w, 1, c[k + 1])
    wrect(a, x, y, 1, h, c[k + 1])
    wrect(a, x, y + h - 1, w, 1, c[max(k - 2, 0)])
    wrect(a, x + w - 1, y, 1, h, c[max(k - 2, 0)])
    if bolts:
        for bx, by in ((3, 3), (w - 5, 3), (3, h - 5), (w - 5, h - 5)):
            wrect(a, x + bx, y + by, 2, 2, c[max(k - 1, 0)])
            wrap(a, x + bx, y + by, c[k + 2])


def hull_station():
    a = Art(128, 128)
    c = STEEL
    layout = [(0, 0, 64, 32), (64, 0, 32, 32), (96, 0, 32, 64), (0, 32, 32, 64), (32, 32, 64, 32),
              (32, 64, 32, 32), (64, 64, 64, 32), (0, 96, 64, 32), (64, 96, 32, 32), (96, 96, 32, 32)]
    for n, (x, y, w, h) in enumerate(layout):
        plate(a, x, y, w, h, c, 2 + (n % 3 == 1), n)
        if n in (1, 8):                                       # louvres
            for r in range(4):
                wrect(a, x + 7, y + 8 + r * 5, w - 14, 2, c[0])
                wrect(a, x + 7, y + 10 + r * 5, w - 14, 1, c[4])
        if n in (2, 3):                                       # a recessed conduit
            wrect(a, x + 11, y + 6, 10, h - 12, c[0])
            wrect(a, x + 12, y + 6, 3, h - 12, c[3])
            wrect(a, x + 13, y + 6, 1, h - 12, c[5])
            wrect(a, x + 17, y + 6, 3, h - 12, ramp('#4a2418 #7a3c20')[1])
            for r in (14, h - 18):
                wrect(a, x + 10, y + r, 12, 3, c[4])
                wrect(a, x + 10, y + r + 3, 12, 1, c[0])
        if n in (4,):                                         # stencil
            for k, bar in enumerate('1101001110101100'):
                if bar == '1':
                    wrect(a, x + 10 + k * 2, y + 12, 2, 6, c[5] if k % 3 else c[4])
        if n in (0, 6, 7):                                    # scratches and rust
            for s in range(5):
                sx, sy = x + 6 + hash2(s, n) * (w - 24), y + 6 + hash2(n, s) * (h - 14)
                for q in range(int(4 + hash2(s, s) * 7)):
                    wrap(a, sx + q, sy + q // 3, c[4])
                    wrap(a, sx + q, sy + q // 3 + 1, c[1])
        for s in range(w // 6):                               # grime streaks from the top seam
            sx, ln = x + 2 + hash2(s, n, 3) * (w - 4), 3 + hash2(n, s, 4) * h * 0.4
            for q in range(int(ln)):
                if (q + s) % 2 or q < ln / 2:
                    wrap(a, sx, y + 1 + q, c[1])
    return a


def wall_station():
    a = Art(256, 128)
    c = WALL
    for x in range(0, 256, 64):
        for y in (0, 64):
            n = x // 64 + y // 16
            plate(a, x + 8, y, 56, 64, c, 2, n, bolts=False)
            wrect(a, x + 14, y + 7, 44, 50, c[1])
            plate(a, x + 15, y + 8, 42, 48, c, 1 + (n % 3 == 0), n + 9, bolts=False)
            if n % 4 == 1:
                for r in range(6):
                    wrect(a, x + 21, y + 14 + r * 6, 30, 2, c[0])
                    wrect(a, x + 21, y + 16 + r * 6, 30, 1, c[4])
            if n % 4 == 2:                                    # dead readouts
                wrect(a, x + 20, y + 14, 32, 18, c[0])
                wrect(a, x + 21, y + 15, 30, 16, ramp('#081318 #0c1d24')[1])
                for r in range(3):
                    wrect(a, x + 23, y + 18 + r * 4, 8 + 6 * r, 1, rgb('#1d4048'))
        # A girder
        plate(a, x, y - y, 8, 128, c, 3, x, bolts=False)
        wrect(a, x + 3, 0, 2, 128, c[1])
        for r in range(4, 128, 16):
            wrap(a, x + 1, r, c[5])
            wrap(a, x + 6, r, c[5])
    for y, tone in ((40, 3), (46, 2)):                        # service pipes
        wrect(a, 0, y, 256, 4, c[tone])
        wrect(a, 0, y, 256, 1, c[5])
        wrect(a, 0, y + 4, 256, 2, c[0])
        for x in range(24, 256, 64):
            wrect(a, x, y - 1, 6, 6, c[4])
            wrect(a, x, y + 5, 6, 1, c[0])
    return a


def hull_rite():
    a = Art(128, 128)
    c = STONE
    for r in range(8):
        y, x = r * 16, int(hash2(r, 1) * 24)
        end = x + 128
        while x < end:
            w = min([20, 28, 36, 24][int(hash2(x, r) * 4)], end - x)
            if end - x - w < 12:
                w = end - x
            k = 2 + (hash2(x, r, 2) > 0.62)
            for j in range(16):
                for i in range(w):
                    corner = (i in (0, w - 1)) and (j in (0, 15))
                    edge = i == 0 or j == 0
                    low = i >= w - 2 or j >= 14
                    g = k + 0.3 - 0.5 * j / 16 + (hash2(i // 2 + x, j // 2 + y, 7) - 0.5) * 1.1
                    if edge:
                        g = k + 1.2
                    if low:
                        g = k - 1.4
                    if corner or i == w - 1 or j == 15:
                        g = 0
                    wrap(a, x + i, y + j, c[int(np.clip(math.floor(g + 0.5), 0, 5))])
            if hash2(x, r, 3) > 0.72:                         # a carved mark, still warm
                gx, gy = x + w // 2, y + 7
                for dx, dy in ((0, -4), (0, -3), (0, -2), (0, 0), (0, 1), (0, 2), (-3, -1), (-2, -2), (3, -1), (2, -2), (-2, 3), (2, 3), (-1, 0), (1, 0)):
                    wrap(a, gx + dx, gy + dy + 1, c[0])
                    wrap(a, gx + dx, gy + dy, rgb('#a83a1a'))
            x += w
    # Veins working through the joints
    for v in range(5):
        x, y = hash2(v, 11) * 128, hash2(v, 12) * 128
        ang = hash2(v, 13) * 6.28
        for s in range(70):
            ang += (hash2(s, v, 14) - 0.5) * 0.9
            x, y = x + math.cos(ang), y + math.sin(ang)
            wrap(a, x, y + 1, c[0])
            wrap(a, x, y, rgb('#7a2620') if s % 9 else rgb('#c2542c'))
            if s < 40:
                wrap(a, x + 1, y, rgb('#4d1719'))
    return a


def wall_rite():
    """A blind arcade: pointed arches between clustered columns."""
    a = Art(256, 128)
    c = DARK
    for x in range(256):
        for y in range(128):
            i, cell = x % 64, x // 64
            u = abs(i - 32)
            # Inside the arch when under two circles meeting at the point
            spring, rad = 52, 34
            inside = u < 23 and (y > spring or math.hypot(u + rad - 23, y - spring) < rad)
            rim = u < 27 and (y > spring or math.hypot(u + rad - 23, y - spring) < rad + 4)
            n = hash2(x // 2, y // 2, cell) - 0.5
            if inside:
                g = 0.4 + n * 0.7 + (0.9 if (y > 70 and y % 16 == 0) else 0)
            elif rim:
                g = 3.4 if i < 32 else 2.2
                if (y // 6) % 2 == 0:
                    g -= 0.8
            elif u > 27:                                       # columns
                q = u - 27
                g = [2.6, 4.2, 3.2, 1.2, 3.6][min(4, int(q))] + n * 0.5
                if y % 64 in (50, 51, 54):
                    g += 1
            else:
                g = 1.8 + n
                if y % 12 == 0:
                    g = 0.7
            a.px[y, x] = (*c[int(np.clip(round(g + a.dither[y, x] * 0.5), 0, 5))], 255)
    for cell in range(4):                                      # a figure painted inside each arch
        cx = cell * 64 + 32
        glow = [rgb('#3d1216'), rgb('#54191a')]
        for t in np.arange(0, math.tau, 0.05):
            r = 11 + (cell % 2) * 2
            a.dot(cx + math.cos(t) * r, 62 + math.sin(t) * r, glow[1])
        for k in range(12):
            t = math.tau * k / 12
            a.line(cx + math.cos(t) * 14, 62 + math.sin(t) * 14, cx + math.cos(t) * (17 + k % 2 * 3), 62 + math.sin(t) * (17 + k % 2 * 3), glow[0])
        if cell % 2:
            for t in np.arange(0, math.tau, 0.05):
                a.dot(cx + math.cos(t) * 7, 62 + math.sin(t) * 3.5, glow[1])
            a.rect(cx - 1, 60, 2, 5, glow[1])
        else:
            a.line(cx, 54, cx, 72, glow[1])
            a.line(cx - 6, 58, cx, 63, glow[1])
            a.line(cx + 6, 58, cx, 63, glow[1])
    return a


# ── trims: strips laid along the open sides of the hull ────────────────────

def trims_station(atlas):
    c = STEEL
    top = Art(128, 10)                                          # a grated walkway
    top.rect(0, 0, 128, 1, c[7])
    top.rect(0, 1, 128, 2, c[5])
    top.rect(0, 3, 128, 1, c[3])
    top.rect(0, 4, 128, 4, c[0])
    for x in range(0, 128, 4):
        top.rect(x, 4, 2, 3, c[3])
        top.dot(x, 4, c[5])
    top.rect(0, 8, 128, 1, c[4])
    top.rect(0, 9, 128, 1, c[0], 150)
    for x in range(0, 128, 32):
        top.rect(x, 0, 1, 9, c[1])
        top.rect(x + 1, 1, 1, 7, c[6])
        if x == 64:
            for k in range(1, 30):
                if ((k + 1) // 4) % 2:
                    top.rect(x + k, 1, 1, 2, AMBER[2 + (k % 4 == 0)])
    atlas.add('top_s', top)
    low = Art(128, 8)
    low.rect(0, 7, 128, 1, c[1])
    low.rect(0, 5, 128, 2, c[4])
    low.rect(0, 4, 128, 1, c[5])
    low.rect(0, 3, 128, 1, c[0])
    for x in range(8, 128, 24):
        low.rect(x, 3, 6, 5, c[3])
        low.rect(x, 3, 6, 1, c[5])
    atlas.add('low_s', low)
    side = Art(8, 128)
    for x, k in ((0, 5), (1, 4), (2, 3), (3, 0), (4, 2), (5, 0)):
        side.rect(x, 0, 1, 128, c[k])
    for y in range(6, 128, 16):
        side.rect(0, y, 5, 4, c[4])
        side.rect(0, y, 5, 1, c[6])
        side.rect(0, y + 4, 5, 1, c[0])
    atlas.add('side_s', side)


def trims_rite(atlas):
    c = STONE
    top = Art(128, 12)
    for x in range(128):                                        # worn slabs under spilt wax
        slab = x % 26
        top.rect(x, 0, 1, 1, c[7])
        top.rect(x, 1, 1, 2, c[6])
        top.rect(x, 3, 1, 3, c[4])
        top.rect(x, 6, 1, 1, c[0])
        if slab == 0:
            top.rect(x, 0, 1, 6, c[1])
        if slab == 1:
            top.rect(x, 1, 1, 5, c[5])
        d = max(0, math.sin(x * 0.21) * 3 + math.sin(x * 0.53 + 1) * 2.4 + hash2(x // 2, 3) * 2)
        if d > 1.2:
            top.rect(x, 0, 1, 1, BONE[4])
            top.rect(x, 1, 1, int(d) + 1, BONE[3] if x % 3 else BONE[2])
            top.rect(x, int(d) + 2, 1, 1, BONE[1])
    atlas.add('top_r', top)
    low = Art(128, 8)
    low.rect(0, 7, 128, 1, c[5])
    low.rect(0, 5, 128, 2, c[4])
    low.rect(0, 4, 128, 1, c[0])
    for x in range(0, 128, 8):
        low.rect(x + 1, 5, 5, 3, c[3])
        low.rect(x + 1, 5, 5, 1, c[6])
    atlas.add('low_r', low)
    side = Art(8, 128)
    for y in range(128):
        w = 3 + int(1.5 + 1.5 * math.sin(y * 0.3) + hash2(y // 3, 5) * 1.5)
        side.rect(0, y, w, 1, c[3])
        side.rect(0, y, 1, 1, c[6])
        side.rect(1, y, 1, 1, c[5])
        side.rect(w, y, 1, 1, c[0])
    for y in range(10, 128, 21):
        side.rect(0, y, 5, 1, c[0])
    atlas.add('side_r', side)


# ── blocks, one frame for each set of matching neighbours (1 up, 2 right, 4 down, 8 left) ──

def bulkhead(mask):
    a = Art(32, 32)
    c = ramp('#10191f #22333b #35505a #4b6f77 #6b9699 #9cc4be #dcf0dc')
    for y in range(32):
        for x in range(32):
            a.dot(x, y, c[int(np.clip(2.6 - y / 32 + a.dither[y, x] * 0.8, 1, 3))])
    a.rect(5, 5, 22, 22, c[0])
    a.rect(6, 6, 20, 20, c[2])
    for k in range(-20, 40, 10):                                # hazard chevrons on the panel
        for y in range(20):
            for q in range(5):
                x = 6 + k + y + q
                if 6 <= x < 26:
                    a.dot(x, 6 + y, AMBER[2 if y < 13 else 1])
    a.rect(6, 6, 20, 1, c[1])
    a.rect(10, 12, 12, 8, c[0])
    a.rect(11, 13, 10, 6, c[3])
    a.rect(11, 13, 10, 1, c[5])
    a.rect(15, 15, 2, 2, rgb('#8ff0e4'))
    for x, y in ((2, 2), (28, 2), (2, 28), (28, 28)):
        a.rect(x, y, 2, 2, c[0])
        a.dot(x, y, c[5])
    if not mask & 1:
        a.rect(0, 0, 32, 1, c[6]); a.rect(0, 1, 32, 2, c[4]); a.rect(0, 3, 32, 1, c[0])
    else:
        a.rect(0, 0, 32, 1, c[0])
    if not mask & 4:
        a.rect(0, 28, 32, 1, c[0]); a.rect(0, 29, 32, 2, c[3]); a.rect(0, 31, 32, 1, c[0])
    if not mask & 8:
        a.rect(0, 0, 1, 32, c[5]); a.rect(1, 1, 2, 30, c[3])
    if not mask & 2:
        a.rect(31, 0, 1, 32, c[0]); a.rect(29, 1, 2, 30, c[3])
    return a


def growth(mask):
    a = Art(32, 32)
    flesh = ramp('#1c060a #360c12 #5a171a #7f2723 #a83f2f #cf6a48')
    f = np.zeros((32, 32))
    for i, (x, y) in enumerate(((6, 7), (17, 5), (27, 9), (9, 18), (21, 17), (4, 27), (15, 28), (27, 26))):
        r = 6 + hash2(i, mask % 3) * 2.5
        d = np.hypot(a.xx - x, a.yy - y) / r
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        f = np.maximum(f, np.where(d < 1, nz * 0.42 - (a.yy - y) / r * 0.36 - (a.xx - x) / r * 0.12 + 0.2, 0))
    a.tone(np.ones((32, 32), bool), f, flesh, 0.35)
    for x0, y0, bend in ((3, 11, 2.2), (2, 22, -1.8)):           # ribs
        for x in range(x0, 30):
            y = y0 + bend * math.sin((x - x0) / 27 * math.pi) * 1.6
            a.dot(x, y - 1, BONE[4]); a.dot(x, y, BONE[3]); a.dot(x, y + 1, BONE[2]); a.dot(x, y + 2, flesh[0])
    edge = np.zeros((32, 32), bool)
    wav = lambda t, k: 1.2 + 1.2 * math.sin(t * 0.8 + k) + hash2(t, k)
    for t in range(32):
        if not mask & 1:
            a.dot(t, 0, BONE[4]); a.dot(t, 1, BONE[3]); a.dot(t, 2, BONE[2] if t % 5 else flesh[1]); a.dot(t, 3, flesh[0])
        if not mask & 4:
            edge[32 - int(wav(t, 1)):, t] = True
        if not mask & 8:
            edge[t, :int(wav(t, 2) * 0.8)] = True
        if not mask & 2:
            edge[t, 32 - int(wav(t, 3) * 0.8):] = True
    if not mask & 1:
        edge[:3] = False
    a.px[edge] = 0
    return a


def ghost(mask, color, kind):
    """What the other world has here: a faint outline, so a crossing can be planned."""
    a = Art(32, 32)
    for y in range(32):
        for x in range(32):
            if kind == 's' and (x + y) % 8 == 0:
                a.dot(x, y, color, 34)
            if kind == 'r' and (x * 3 + y * 5) % 16 == 0:
                a.dot(x, y, color, 60)
    for t in range(32):
        on = t % 8 < 5
        for bit, x, y in ((1, t, 0), (4, t, 31), (8, 0, t), (2, 31, t)):
            if not mask & bit and on:
                a.dot(x, y, color, 170)
    for bits, xs, ys in ((9, (0, 1), (0, 1)), (3, (30, 31), (0, 1)), (12, (0, 1), (30, 31)), (6, (30, 31), (30, 31))):
        if not mask & bits:
            for x in xs:
                for y in ys:
                    a.dot(x, y, color, 255)
    return a


def add(atlas):
    atlas.add('hull_s', hull_station())
    atlas.add('hull_r', hull_rite())
    atlas.add('wall_s', wall_station())
    atlas.add('wall_r', wall_rite())
    trims_station(atlas)
    trims_rite(atlas)
    atlas.add('steel', [bulkhead(m) for m in range(16)])
    atlas.add('flesh', [growth(m) for m in range(16)])
    atlas.add('steel_ghost', [ghost(m, rgb('#e08a5a'), 'r') for m in range(16)])
    atlas.add('flesh_ghost', [ghost(m, rgb('#7fd4cf'), 's') for m in range(16)])
