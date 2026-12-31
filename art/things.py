"""Candles, crates, hatches, glyphs, hazards, and the furniture of both worlds."""
import math
import numpy as np
from px import Art, ramp, rgb, hash2
from world import STEEL, STONE, BONE, AMBER, EMBER

INK_S, INK_R = rgb('#060b10'), rgb('#0d0308')
WAX = ramp('#4a2016 #a06a42 #d8b27c #f3e2b4 #fffbe4')
COLD = ramp('#0f1a20 #26363d #41565a #647b79 #93a69c')


def flame(a, x, y, t, size=1.0):
    """A tongue of fire with its base at (x, y); t runs 0..1 around the loop."""
    h = (15 + 2.2 * math.sin(t * math.tau) + 1.2 * math.sin(t * 2 * math.tau + 1)) * size
    for j in range(int(h) + 1):
        u = j / h
        w = 4.6 * size * (math.sin(min(1, u * 1.25 + 0.22) * math.pi) ** 0.8 if u < 0.62 else (1 - u) * 1.9)
        sway = math.sin(t * math.tau + u * 3.2) * 2.4 * u * u * size
        for i in range(-6, 7):
            d = abs(i - sway) / max(w, 0.35)
            if d <= 1:
                k = d + u * 0.55
                c = EMBER[4] if k < 0.55 else EMBER[3] if k < 0.95 else EMBER[2] if k < 1.3 else EMBER[1]
                a.dot(x + i, y - j, c)
    a.dot(x, y, rgb('#5a6cc0'))


def candle(p, lit, t=0.0, smoke=None):
    a = Art(32, 48)
    f = 47
    def stick(x, w, h, seed):
        a.limb(x, f - 2, x, f - h + 2, w, w - 0.4, p)
        a.rect(x - w + 1, f - h, 2 * w - 1, 1, p[4])
        a.rect(x - w + 2, f - h + 1, 2 * w - 3, 1, p[2])
        for k in range(3):                                      # runs of wax
            dx, ln = -w + 1 + k * w * 0.9, 3 + hash2(k, seed) * h * 0.5
            a.rect(x + dx, f - h, 1.4, ln, p[4])
            a.dot(x + dx, f - h + ln, p[3])
            a.dot(x + dx + 1, f - h + ln, p[1])
        a.rect(x, f - h - 3, 1, 3, rgb('#1a0a08'))
    a.limb(9, f - 1, 23, f - 1, 2.2, 2.2, p)                     # the pool
    stick(9, 3, 9, 1)
    stick(23, 3, 7, 2)
    stick(16, 4, 17, 3)
    a.outline(INK_R if lit or p is WAX else INK_S)
    if lit:
        flame(a, 16, f - 19, t)
        flame(a, 9, f - 11, t + 0.37, 0.55)
        flame(a, 23, f - 9, t + 0.71, 0.5)
    if smoke is not None:
        for k in range(26):
            q = k / 26
            y = f - 22 - q * 24
            x = 16 + math.sin(q * 7 - smoke * math.tau) * (1 + q * 4)
            if hash2(k, int(smoke * 8)) > q * 0.9:
                a.rect(x, y, 2 if q < 0.6 else 1, 1, rgb('#a08a7c'), int(190 * (1 - q)) + 20)
    return a


def crate_station():
    a = Art(32, 36)
    c = ramp('#241a14 #4a3522 #74552f #a07c40 #cda65a #f0d58c')
    m = STEEL
    a.rect(2, 3, 28, 32, c[1])
    for y in range(6, 32):
        for x in range(5, 27):
            a.dot(x, y, c[int(np.clip(2.9 - (y - 6) / 26 * 1.3 + a.dither[y, x] * 0.8, 1, 3))])
    for x in (10, 16, 22):                                       # corrugation
        a.rect(x, 7, 1, 24, c[1])
        a.rect(x + 1, 7, 1, 24, c[4])
    a.rect(2, 3, 28, 3, c[4]); a.rect(2, 3, 28, 1, c[5]); a.rect(2, 6, 28, 1, c[0])
    a.rect(2, 31, 28, 3, c[2]); a.rect(2, 30, 28, 1, c[0]); a.rect(2, 34, 28, 1, c[0])
    a.rect(2, 3, 3, 32, c[3]); a.rect(2, 3, 1, 32, c[4]); a.rect(27, 3, 3, 32, c[2]); a.rect(29, 3, 1, 32, c[0])
    for x in (2, 25):                                            # steel corners
        for y in (3, 29):
            a.rect(x, y, 5, 6, m[4]); a.rect(x, y, 5, 1, m[6]); a.rect(x, y + 5, 5, 1, m[1]); a.dot(x + 2, y + 2, m[1])
    a.rect(9, 14, 14, 9, m[1]); a.rect(10, 15, 12, 7, m[3]); a.rect(10, 15, 12, 1, m[5])
    a.rect(12, 17, 8, 1, AMBER[3]); a.rect(12, 19, 5, 1, AMBER[2])
    a.rect(18, 19, 2, 1, rgb('#d0452a'))
    a.outline(INK_S)
    return a


def crate_rite(open_):
    """A reliquary with a face in it. It is an audience, so sometimes it looks."""
    a = Art(32, 36)
    w = ramp('#16060a #2f0f12 #51201a #7a3625 #a85a35 #d8925a')
    a.rect(2, 3, 28, 32, w[1])
    for y in range(6, 32):
        for x in range(4, 28):
            g = 2.4 - (y - 6) / 26 * 1.2 + math.sin(x * 1.7) * 0.5 + a.dither[y, x] * 0.6
            a.dot(x, y, w[int(np.clip(g, 1, 3))])
    a.rect(2, 3, 28, 1, w[5]); a.rect(2, 4, 28, 2, w[4]); a.rect(2, 6, 28, 1, w[0])
    a.rect(2, 31, 28, 3, w[3]); a.rect(2, 30, 28, 1, w[0])
    a.rect(2, 3, 2, 32, w[3]); a.rect(28, 3, 2, 32, w[2])
    a.ball(16, 18, 9, 10.5, BONE, dither=0.3)
    for s in (-1, 1):                                            # brow, socket, eye
        a.put(np.hypot((a.xx - 16 - s * 3.9) / 2.9, (a.yy - 17) / 2.5) <= 1, w[0])
        if open_ > 0.6:
            a.rect(16 + s * 3.9 - 1, 16, 2, 3, EMBER[3]); a.dot(16 + s * 3.9, 17, EMBER[4])
        elif open_ > 0.2:
            a.rect(16 + s * 3.9 - 1, 17, 2, 1, EMBER[2])
        else:
            a.rect(16 + s * 4 - 2, 17, 4, 1, BONE[2])
    a.line(16, 18, 15, 21, BONE[1]); a.dot(16, 21, BONE[1])
    if open_ > 0.6:                                              # it sings when it looks
        a.rect(14, 23, 5, 4, w[0]); a.rect(15, 26, 3, 1, w[2])
    else:
        a.rect(14, 24, 5, 1, w[0]); a.dot(13, 25, BONE[1]); a.dot(19, 25, BONE[1])
    a.line(11, 13, 14, 12, BONE[1]); a.line(18, 12, 21, 13, BONE[1])
    for x, y in ((4, 7), (25, 7), (4, 27), (25, 27)):
        a.ball(x + 1, y + 1, 1.8, 1.8, AMBER)
    a.outline(INK_R)
    return a


def hatch_station(k, ready):
    """The way out; k is how far the leaves have slid apart."""
    a = Art(64, 56)
    m = STEEL
    a.rect(6, 4, 52, 52, m[2]); a.rect(6, 4, 52, 2, m[6]); a.rect(6, 6, 52, 2, m[4]); a.rect(6, 4, 2, 52, m[4]); a.rect(56, 4, 2, 52, m[0])
    for x in (8, 50):
        for y in range(10, 54):
            a.rect(x, y, 6, 1, (AMBER[3] if y < 34 else AMBER[2]) if ((y + x) // 5) % 2 else m[0])
    a.rect(14, 12, 36, 44, m[0])
    if k > 0:                                                    # white light beyond
        for y in range(12, 56):
            for x in range(15, 49):
                d = abs(x - 32) / 17 + a.dither[y, x] * 0.5
                a.dot(x, y, rgb('#fffbe4') if d < 0.45 else rgb('#d8f0dc') if d < 0.8 else rgb('#8fc8bd'))
    off = int(round(k * 15))
    for s in (0, 1):
        x0 = 15 - off if s == 0 else 32 + off
        for x in range(17):
            for y in range(12, 56):
                q = x0 + x
                if 15 <= q < 49:
                    a.dot(q, y, m[int(np.clip(4.2 - (y - 12) / 44 * 1.6 + a.dither[y, q] * 0.6, 2, 4))])
                    if x in (0, 16):
                        a.dot(q, y, m[6] if x == 0 else m[1])
                    if y in (24, 40) or (28 <= y <= 36 and x in (5, 11)):
                        a.dot(q, y, m[1])
                    if y in (25, 41):
                        a.dot(q, y, m[6])
    light = rgb('#7df0a0') if ready else rgb('#e8482e')
    a.rect(24, 6, 16, 4, m[0]); a.rect(26, 7, 12, 2, light); a.rect(26, 7, 5, 1, rgb('#ffffff') if ready else rgb('#ffa080'))
    a.outline(INK_S)
    return a


def hatch_rite(t):
    a = Art(64, 56)
    c = STONE
    b = 0.5 + 0.5 * math.sin(t * math.tau)
    a.put((np.hypot((a.xx - 32) / 25, (a.yy - 30) / 27) <= 1) | ((np.abs(a.xx - 32) < 25) & (a.yy > 30)), c[2])
    for y in range(4, 56):                                       # arch stones
        for x in range(6, 58):
            d = max(np.hypot((x - 32) / 25, (y - 30) / 27) if y <= 30 else abs(x - 32) / 25, 0)
            if 0.74 < d <= 1:
                ang = int((math.atan2(min(y, 30) - 30.01, x - 32) * 4) + 20) if y <= 30 else y // 9
                a.dot(x, y, c[4 if ang % 2 else 3] if d < 0.94 else c[6])
                if d < 0.78:
                    a.dot(x, y, c[0])
            elif d <= 0.74:
                a.dot(x, y, INK_R)
    flesh = ramp('#2a080e #4d1016 #7a1f20 #a83a2e #d1654a #f0a076')
    for s in (-1, 1):                                            # fingers of bone, closed over the gap
        for k in range(5):
            y = 18 + k * 8
            reach = 14 - b * 1.6 + (k % 2) * 2
            a.limb(32 + s * 19, y + 2, 32 + s * (19 - reach), y - 1 + b, 3.6, 1.3, flesh)
            a.limb(32 + s * (23 - reach), y - 1 + b, 32 + s * (18 - reach), y + b, 1.3, 0.8, BONE)
    a.outline(INK_R)
    return a


def glyph(t, hot):
    a = Art(48, 48)
    c = 24
    ink = [rgb('#7a2310'), rgb('#e8621c'), rgb('#ffc24a'), rgb('#fff3b8')] if hot else [rgb('#1a2b32'), rgb('#36525a'), rgb('#4f7278'), rgb('#6d9596')]
    d = np.hypot(a.xx - c, a.yy - c)
    if hot:
        glow = d + a.dither * 9
        a.put(glow < 17, ink[0], 90)
    for r, k in ((21.5, 1), (20.5, 2), (14.5, 1)):
        a.put(np.abs(d - r) < 0.55, ink[k])
    spin = t * math.tau / 8                                       # eight runes: one step loops the ring
    for k in range(8):
        q = math.tau * k / 8 + spin
        x, y = c + math.cos(q) * 17.6, c + math.sin(q) * 17.6
        shape = [(0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (1, -1), (-1, 1)] if k % 2 else [(-1, -2), (0, -1), (1, 0), (0, 1), (-1, 2), (-1, 0)]
        for dx, dy in shape:
            a.dot(x + dx, y + dy, ink[3 if (k + int(t * 8)) % 4 == 0 else 2])
    pts = [(c + math.cos(-spin * 2 + math.tau * k / 5 * 2 - 1.57) * 13.5, c + math.sin(-spin * 2 + math.tau * k / 5 * 2 - 1.57) * 13.5) for k in range(6)]
    if not hot:
        pts = [(c + math.cos(math.tau * k / 5 * 2 - 1.57) * 13.5, c + math.sin(math.tau * k / 5 * 2 - 1.57) * 13.5) for k in range(6)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        a.line(x0, y0, x1, y1, ink[1])
    return a


def arrow(hot):
    a = Art(12, 14)
    col = (rgb('#fff3b8'), rgb('#3b0d08')) if hot else (rgb('#a8c8c0'), rgb('#0a1117'))
    for j in range(6):
        a.rect(j + 0.5, 6 + j, 11 - 2 * j, 1, col[0])
    a.rect(4, 1, 3, 6, col[0])
    a.outline(col[1])
    return a


def plate(p, down):
    a = Art(32, 12)
    y = 6 if down else 2
    a.rect(1, 9, 30, 3, p[0]); a.rect(2, 9, 28, 1, p[2])
    a.rect(4, y, 24, 11 - y, p[2]); a.rect(4, y, 24, 1, p[4]); a.rect(5, y + 1, 22, 2, p[3])
    if not down:
        for x in range(6, 26, 4):
            a.rect(x, 7, 2, 2, p[1])
    a.outline(rgb('#07090c'))
    return a


def gate(w):
    """One 32px length of a door; the page repeats it."""
    a = Art(32, 32)
    if w == 's':
        g = ramp('#20140c #4a2f16 #7d5420 #b98432 #edc05c #fff0b0')
        for x0 in (4, 13, 22):
            for x in range(6):
                a.rect(x0 + x, 0, 1, 32, g[[2, 4, 5, 3, 2, 1][x]])
            a.rect(x0 - 1, 0, 1, 32, INK_S); a.rect(x0 + 6, 0, 1, 32, INK_S)
        for y in (6, 22):
            a.rect(2, y, 28, 5, g[3]); a.rect(2, y, 28, 1, g[5]); a.rect(2, y + 4, 28, 1, g[0])
            for x in (6, 15, 24):
                a.rect(x, y + 2, 2, 1, g[1])
    else:
        for x0, k in ((8, 0), (16, 2), (24, 4)):                  # vertebrae
            for y in range(-8, 40, 8):
                a.limb(x0, y + k, x0, y + k + 5, 2.6, 1.8, BONE)
                a.dot(x0 - 3, y + k + 1, BONE[2]); a.dot(x0 + 3, y + k + 1, BONE[1])
        for y in (9, 25):
            a.limb(3, y, 29, y, 1.8, 1.8, ramp('#2a080e #4d1016 #7a1f20 #a83a2e #d1654a'))
        a.outline(INK_R)
    return a


def shards(i):
    """Hull breach: vacuum ice, with a glint passing across it."""
    a = Art(32, 32)
    c = ramp('#0a1a26 #17394a #2f6a7c #63aab2 #b0e2da #ffffff')
    for x, h, lean, w in ((4, 15, -2, 4), (28, 13, 2, 4), (11, 23, -1, 5), (22, 20, 2, 5), (16, 28, 1, 5)):
        for j in range(h):
            u = j / h
            half = w * (1 - u) ** 0.85
            cx = x + lean * u * 2
            for q in np.arange(-half, half + 0.5):
                lit = 4 if q < -half * 0.35 else 3 if q < half * 0.15 else 1
                if (j + int(q * 2) + x) % 9 == 0:
                    lit -= 1
                if abs((x + q + j * 0.6) - (i * 9 - 12)) < 1.8:
                    lit = 5
                a.dot(cx + q, 31 - j, c[max(lit, 1)])
    a.outline(INK_S)
    return a


def teeth(i, n=8):
    """The same breach in the Rite: it has grown arms."""
    a = Art(32, 32)
    t = math.tau * i / n
    flesh = ramp('#1c060a #4d1016 #8a2420 #bf4a32 #ec8a58')
    for k, (x, h) in enumerate(((3, 14), (29, 15), (9, 21), (23, 19), (16, 26))):
        px_, py = x, 33.0
        for s in range(7):
            u = (s + 1) / 7
            nx = x + math.sin(t + k * 1.9 + u * 2.6) * 5.0 * u
            ny = 33 - h * u
            a.limb(px_, py, nx, ny, 3.4 * (1 - u * 0.75) + 0.5, 3.4 * (1 - (u + 0.14) * 0.75) + 0.4, flesh, seam=s == 0)
            px_, py = nx, ny
        a.limb(px_, py + 1, px_, py - 2, 1.2, 0.5, BONE)
    a.outline(INK_R)
    return a


def spark(i):
    """A torn power cable. Its ends meet the neighbours', so a run of them reads as one arc."""
    a = Art(32, 32)
    a.limb(-2, 29, 34, 29, 2.4, 2.4, ramp('#0a0f14 #1c2830 #2d3f48 #45606a #6d8f92'))
    for x in (7, 23):
        a.rect(x, 26, 3, 6, AMBER[2]); a.rect(x, 26, 3, 1, AMBER[4])
    a.rect(13, 27, 5, 2, AMBER[1]); a.rect(14, 26, 3, 1, AMBER[3])
    pts = [(x, 16 + (0 if x in (0, 32) else (hash2(x, i, 21) - 0.5) * 20)) for x in range(0, 33, 4)]
    for off, col in ((1, rgb('#2f8fb0')), (-1, rgb('#2f8fb0')), (0, rgb('#f4ffff'))):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            a.line(x0, y0 + off, x1, y1 + off, col)
    for k in range(2):                                            # forks to the cable
        x, y = pts[2 + k * 3 + i % 2]
        for s in range(6):
            nx, ny = x + (hash2(s, i, k) - 0.5) * 7, y + (28 - y) / (6 - s)
            a.line(x, y, nx, ny, rgb('#8fe6ee'))
            x, y = nx, ny
        a.rect(x - 1, 26, 3, 2, rgb('#ffffff'))
    return a


def cord():
    a = Art(32, 32)
    c = ramp('#1c060a #35100f #5a2018 #803a26 #b0623c')
    a.limb(-2, 29, 34, 29, 2.4, 2.4, c)
    for x in range(-2, 34, 5):
        a.line(x, 27, x + 3, 31, c[1])
    return a


def tray(w):
    """Hangs under a candle that has no floor."""
    a = Art(32, 12)
    c = STEEL if w == 's' else AMBER
    a.rect(4, 1, 24, 3, c[3]); a.rect(4, 1, 24, 1, c[-1]); a.rect(7, 4, 18, 2, c[2]); a.rect(12, 6, 8, 2, c[1])
    a.outline(INK_S if w == 's' else INK_R)
    return a


def chain(w):
    a = Art(6, 16)
    c = STEEL if w == 's' else AMBER
    for y in (0, 8):
        a.rect(2, y, 2, 4, c[2]); a.dot(2, y, c[4]); a.rect(1, y + 4, 4, 4, c[1]); a.rect(2, y + 5, 2, 2, (0, 0, 0), 0)
        a.dot(1, y + 4, c[3])
    return a


# ── furniture: a dead thing in the Station, what it was in the Rite ────────

def console(i):
    a = Art(48, 48)
    m = [tuple(int(v * 0.8) for v in c) for c in STEEL]
    a.rect(8, 28, 32, 20, m[2]); a.rect(8, 28, 32, 1, m[5]); a.rect(8, 28, 2, 20, m[3]); a.rect(38, 28, 2, 20, m[0])
    a.rect(13, 33, 10, 11, m[1]); a.rect(14, 34, 8, 9, m[3]); a.rect(26, 34, 9, 2, m[0]); a.rect(26, 38, 9, 2, m[0])
    for y in range(6):                                            # sloping desk
        a.rect(5 + y * 0.5, 22 + y, 38 - y, 1, m[4 - (y > 2)])
    a.rect(4, 22, 40, 1, m[6])
    for k in range(9):
        a.rect(9 + k * 3.4, 24 + (k % 2), 2, 1, [rgb('#c4512e'), rgb('#3f8f92'), AMBER[2]][(k * 5 + i // 2) % 3])
    a.rect(10, 3, 28, 18, m[1]); a.rect(10, 3, 28, 1, m[5]); a.rect(12, 5, 24, 14, rgb('#061218'))
    for r in range(4):
        w = int(6 + hash2(r, 2) * 14)
        a.rect(14, 7 + r * 3, w, 1, rgb('#2f7f84') if (r + i) % 4 else rgb('#8fe0d8'))
    a.rect(12, 5 + (i * 3) % 14, 24, 1, rgb('#174850'))
    a.rect(20, 21, 8, 2, m[2])
    a.outline(INK_S)
    return a


def altar(i):
    a = Art(48, 48)
    c = [tuple(int(v * 0.85) for v in q) for q in STONE]
    b = 0.5 + 0.5 * math.sin(math.tau * i / 8)
    a.rect(10, 26, 28, 22, c[3]); a.rect(5, 20, 38, 6, c[4]); a.rect(5, 20, 38, 1, c[7]); a.rect(5, 25, 38, 2, c[0])
    a.rect(7, 44, 34, 4, c[4]); a.rect(7, 44, 34, 1, c[6])
    for x in (13, 32):
        a.rect(x, 28, 3, 15, c[5]); a.rect(x + 2, 28, 1, 15, c[1])
    d = np.hypot((a.xx - 24), (a.yy - 35))
    a.put(np.abs(d - 5.5) < 0.6, EMBER[1 + (b > 0.5)])
    a.rect(23, 31, 2, 8, EMBER[2 if b > 0.3 else 1])
    a.limb(19, 18, 29, 18, 1.6, 1.6, BONE)                         # a book of parts, open
    a.limb(17, 17, 23, 14, 1.8, 1.4, BONE); a.limb(31, 17, 25, 14, 1.8, 1.4, BONE)
    for k in range(5):
        y = 12 - ((i / 8 + k / 5) % 1) * 11
        a.dot(20 + hash2(k, 1) * 9 + math.sin(y) * 1.5, y, EMBER[3])
    for k in range(6):                                             # cloth
        x = 18 + k * 2
        a.rect(x, 21, 2, 9 + (k % 2), ramp('#5a1016 #7a1d1a')[k % 2])
    a.outline(INK_R)
    return a


def lamp(i):
    a = Art(32, 48)
    m = STEEL
    on = i not in (2, 5)
    a.rect(15, 0, 2, 12, m[1]); a.rect(15, 0, 1, 12, m[4])
    for y in range(7):
        a.rect(15 - y - 1, 12 + y, 4 + y * 2, 1, m[4 if y < 2 else 3])
    a.rect(8, 19, 17, 2, m[5]); a.rect(8, 21, 17, 1, m[0])
    a.rect(11, 21, 11, 2, rgb('#d8fff4') if on else rgb('#28444a'))
    a.outline(INK_S)
    return a


def censer(i):
    a = Art(48, 56)
    t = math.tau * i / 12
    ang = math.sin(t) * 0.26
    x, y = 24 + math.sin(ang) * 32, math.cos(ang) * 32
    for k in range(0, 30, 3):
        q = k / 32
        a.rect(24 + (x - 24) * q, y * q, 2, 2, AMBER[2 if k % 2 else 1])
    a.ball(x, y + 5, 6.5, 5.6, AMBER, dither=0.3)
    a.rect(x - 6, y + 4, 13, 1, AMBER[0])
    for k in range(-4, 6, 3):
        a.rect(x + k, y + 6, 1, 2, EMBER[3])
    a.limb(x, y - 2, x, y, 2.4, 3, AMBER)
    a.outline(INK_R)
    for k in range(9):
        q = ((i / 12) + k / 9) % 1
        a.dot(x - math.cos(t) * q * 12 + math.sin(k * 3 + q * 5) * 2, y + 13 + q * 9, rgb('#a06a50'), int(170 * (1 - q)))
    return a


def cables():
    a = Art(48, 64)
    c = ramp('#05090d #101a21 #1c2b34 #2c424c #44606a')
    for x, ln, bow, r in ((14, 44, 7, 1.7), (22, 58, -5, 1.4), (31, 36, 5, 1.9)):
        px_, py = x, -2
        for s in range(1, 13):
            u = s / 12
            nx, ny = x + math.sin(u * 3) * bow, u * ln
            a.limb(px_, py, nx, ny, r, r, c, seam=s == 1)
            px_, py = nx, ny
        for q in (-1, 0, 1):
            a.line(px_, py, px_ + q * 3, py + 5, AMBER[1 + abs(q)])
    a.outline(INK_S)
    return a


def banner(i):
    a = Art(48, 64)
    c = ramp('#26070c #450d12 #681518 #8c2420 #b03c2c')
    t = math.tau * i / 8
    for y in range(3, 60):
        u = y / 60
        off = math.sin(t - u * 4) * 2.2 * u
        for x in range(12, 36):
            fork = abs(x - 24)
            if y > 48 + fork * 0.9:
                continue
            g = 1.6 + math.sin(x * 0.55 + u * 3 - t) * 0.9 + a.dither[y, x] * 0.7
            a.dot(x + off, y, c[int(np.clip(round(g), 0, 4))])
            r = math.hypot(x - 23.5, (y - 25))
            if abs(r - 8) < 0.7 or (abs(x - 23.5) < 1 and 13 < y < 38) or (abs(fork - (y - 20) * 0.9) < 0.8 and 20 < y < 28):
                a.dot(x + off, y, BONE[2 if y < 28 else 1])
        a.dot(12 + off, y, AMBER[1]); a.dot(35 + off, y, AMBER[1])
    a.limb(8, 2, 40, 2, 1.6, 1.6, AMBER)
    a.outline(INK_R)
    return a


# ── the long window ────────────────────────────────────────────────────────

def planet():
    a = Art(176, 176)
    n = (a.xx - 88) / 86, (a.yy - 88) / 86
    d = np.hypot(*n)
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    lit = -n[0] * 0.72 - n[1] * 0.5 + nz * 0.35
    lat = n[1] + n[0] * 0.28
    band = np.sin(lat * 13 + np.sin(n[0] * 5 + lat * 4) * 0.5) * 0.5 + np.sin(lat * 31) * 0.22
    v = np.clip(lit * 0.95 + band * 0.13 + 0.12, 0, 1)
    a.tone(d <= 1, v, ramp('#04080e #081521 #0e2734 #174250 #2a646c #4d8f8c #8fc0a8 #dfe6bc'), 0.55)
    storm = np.hypot((n[0] + 0.32) / 0.2, (lat + 0.12) / 0.075)
    a.tone((storm < 1) & (d <= 1), v + 0.12 - storm * 0.12, ramp('#170e10 #3a2018 #7a4a2c #c08a50 #f0d08c'), 0.7)
    halo = (d > 1) & (d < 1.035) & (lit > 0.15)
    a.put(halo, rgb('#5fb0ae'))
    return a


def stars():
    a = Art(256, 160)
    a.rect(0, 0, 256, 160, rgb('#03060b'))
    neb = sum(np.sin(a.xx * f / 40 + k) * np.cos(a.yy * f / 34 - k * 2) / f for k, f in enumerate((1, 2, 3.7)))
    a.put(neb + a.dither > 0.7, rgb('#06101a'))
    a.put(neb + a.dither > 1.15, rgb('#0b1c28'))
    for i in range(230):
        x, y, b = hash2(i, 1) * 256, hash2(i, 2) * 160, hash2(i, 3)
        a.dot(x, y, rgb('#2f4757') if b < 0.6 else rgb('#7d9aa2') if b < 0.92 else rgb('#f4fbe8'))
        if b > 0.975:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a.dot(x + dx, y + dy, rgb('#4d7480'))
    return a


def visitor(open_):
    """What stands outside during the Rite. The pupil is separate, so it can follow you."""
    a = Art(224, 128)
    skin = ramp('#0a0205 #18060a #2a0b10 #421317 #631f1c #8c3524')
    n = np.hypot((a.xx - 112) / 116, (a.yy - 64) / 70)
    fold = np.sin(n * 26 + np.arctan2(a.yy - 64, a.xx - 112) * 3) * 0.12
    a.tone(np.ones((128, 224), bool), np.clip(0.62 - n * 0.42 + fold, 0, 1), skin, 0.8)
    u = (a.xx - 112) / 92
    lid = 46 * np.sqrt(np.clip(1 - u * u, 0, 1)) * max(open_, 0.03)
    inside = (np.abs(u) < 1) & (np.abs(a.yy - 64) < lid)
    r = np.hypot(a.xx - 112, (a.yy - 64) * 1.06)
    ang = np.arctan2(a.yy - 64, a.xx - 112)
    a.tone(inside, np.clip(0.85 - np.abs(u) * 0.55 - np.abs(a.yy - 64) / 130, 0, 1), ramp('#3a0d0c #6e2418 #a35a30 #d09a58 #eccb8c'), 0.6)
    vein = (np.sin(ang * 17 + np.sin(r * 0.18) * 1.6) > 0.94) & (r > 46)
    a.put(inside & vein, rgb('#8c2a1a'))
    fibre = np.sin(ang * 42 + np.sin(r * 0.3)) * 0.12
    a.tone(inside & (r < 43), np.clip(0.95 - np.abs(r - 24) / 26 + fibre, 0, 1), ramp('#2a0705 #6b1a08 #b8400c #f08018 #ffc246 #fff0a0'), 0.6)
    a.put(inside & (np.abs(r - 43) < 1.6), rgb('#1a0504'))
    rim = (np.abs(u) < 1.02) & (np.abs(np.abs(a.yy - 64) - lid) < 1.8)
    a.put(rim, skin[5])
    a.put((np.abs(u) < 1) & (np.abs(a.yy - 64) < lid) & (a.yy - 64 < -lid + 7), rgb('#4a1410'))
    return a


def pupil():
    a = Art(24, 64)
    d = np.hypot((a.xx - 11.5) / 8.5, (a.yy - 31.5) / 29)
    a.put(d <= 1.12, rgb('#5a1406'))
    a.put(d <= 1, rgb('#050102'))
    a.rect(6, 14, 3, 6, rgb('#ffe9b0')); a.rect(6, 22, 2, 2, rgb('#c8702c'))
    return a


def frame(w):
    a = Art(248, 152)
    c = STEEL if w == 's' else STONE
    edge = (a.xx < 12) | (a.xx >= 236) | (a.yy < 12) | (a.yy >= 140)
    corner = (np.abs(a.xx - 123.5) - 100 + np.abs(a.yy - 75.5) - 52) > 0
    m = edge | corner
    a.tone(m, 0.42 - a.yy / 152 * 0.12, c[:6], 0.35)
    inner = np.zeros_like(m)
    inner[1:-1, 1:-1] = m[1:-1, 1:-1] & ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
    a.put(inner, c[6])
    a.rect(0, 0, 248, 2, c[5]); a.rect(0, 150, 248, 2, c[0]); a.rect(0, 0, 2, 152, c[4]); a.rect(246, 0, 2, 152, c[0])
    for x in range(8, 244, 24):
        for y in (4, 145):
            a.rect(x, y, 3, 3, c[0]); a.dot(x, y, c[6])
    for x in (84, 160):                                           # mullions
        a.rect(x, 12, 5, 128, c[2]); a.rect(x, 12, 1, 128, c[5]); a.rect(x + 4, 12, 1, 128, c[0])
    a.outline(c[0])
    return a


def add(atlas):
    atlas.add('candle_lit', [candle(WAX, True, i / 8) for i in range(8)], 16, 48)
    atlas.add('candle_out', [candle(WAX, False, smoke=i / 8) for i in range(8)], 16, 48)
    atlas.add('candle_s', candle(COLD, False), 16, 48)
    atlas.add('crate_s', crate_station(), 2, 3)
    atlas.add('crate_r', [crate_rite(o) for o in (0, 0, 0, 0.4, 1, 1, 1, 0.4)], 2, 3)
    atlas.add('hatch_s', [hatch_station(0, False)] + [hatch_station(k / 5, True) for k in range(6)], 32, 56)
    atlas.add('hatch_r', [hatch_rite(i / 8) for i in range(8)], 32, 56)
    atlas.add('glyph_r', [glyph(i / 16, True) for i in range(16)], 24, 24)
    atlas.add('glyph_s', glyph(0, False), 24, 24)
    atlas.add('arrow_r', arrow(True), 6, 7)
    atlas.add('arrow_s', arrow(False), 6, 7)
    atlas.add('plate_s', [plate(AMBER, d) for d in (0, 1)], 16, 12)
    atlas.add('plate_r', [plate(BONE, d) for d in (0, 1)], 16, 12)
    atlas.add('gate_s', gate('s'))
    atlas.add('gate_r', gate('r'))
    atlas.add('breach_s', [shards(i) for i in range(8)])
    atlas.add('breach_r', [teeth(i) for i in range(8)])
    atlas.add('cable_s', [spark(i) for i in range(8)])
    atlas.add('cable_r', cord())
    atlas.add('desk_s', [console(i) for i in range(8)], 24, 48)
    atlas.add('desk_r', [altar(i) for i in range(8)], 24, 48)
    atlas.add('lamp_s', [lamp(i) for i in range(6)], 16, 0)
    atlas.add('lamp_r', [censer(i) for i in range(12)], 24, 0)
    atlas.add('hang_s', cables(), 24, 0)
    atlas.add('hang_r', [banner(i) for i in range(8)], 24, 0)
    for w in 'sr':
        atlas.add(f'tray_{w}', tray(w), 16, 0)
        atlas.add(f'chain_{w}', chain(w), 3, 0)
    atlas.add('planet', planet())
    atlas.add('stars', stars())
    atlas.add('visitor', [visitor(o) for o in (1, 0.62, 0.22, 0)])
    atlas.add('pupil', pupil(), 12, 32)
    atlas.add('frame_s', frame('s'))
    atlas.add('frame_r', frame('r'))
