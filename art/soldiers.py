"""Gravetide's people and things that were people: looks for the doll, and the poses they act out."""
import math
from multiprocessing import Pool
import numpy as np
from doll import Mat, Stage, Rig, Frame, STYLES, UPPER, FORE, THIGH, SHIN, curve, INK
from px import rgb, hash2, knee

# ── materials ───────────────────────────────────────────────────────────────

STEEL = Mat('#14171f #2b303c #4a5260 #717c8a #a2aeb6 #dfe6e2', 0.42, 10, 0.12)
MAIL = Mat('#12141a #262a33 #3d434e #59616c #7e8890 #a7b0b2', 0.12, 6, 0.14, grain=0.34)
BLACKIRON = Mat('#07080c #13161c #232931 #37414a #55646a #8fa7a2', 0.5, 12, 0.08)
RUST = Mat('#160f0d #2f2019 #4d3324 #6d4a30 #8c6c4a #b09a76', 0.2, 8, 0.12, grain=0.2)
GOLD = Mat('#2a1a0c #5a3b14 #92671f #c99a35 #ecc862 #fff2b0', 0.4, 10, 0.16)
BLUE = Mat('#090d1b #111c36 #1b2e56 #294677 #40669c #6f94c2', 0, amb=0.14)
LINEN = Mat('#2b2622 #4c443a #766a56 #a19377 #c8bb98 #e9dfc0', 0, amb=0.18)
LEATHER = Mat('#120c0a #2a1c14 #45301f #63472d #866440 #ae8a5c', 0.1, 8, 0.14)
WOOL = Mat('#15120f #2b251d #443a2c #60533d #7f7054 #a29370', 0, amb=0.16)
MOSS = Mat('#0d120e #1b251a #2c3b28 #41553a #5d7450 #86986c', 0, amb=0.15)
WOOD = Mat('#140d09 #2c1d12 #4a321e #6c4c2d #8f6b42 #b89362', 0, amb=0.2)
SKIN = Mat('#2a1916 #54352c #835646 #b27f65 #d6a888 #f0d2b4', 0, amb=0.2)
PALE = Mat('#2c1a1c #5c3a38 #8d6259 #bd9080 #dfbba6 #f7e2d0', 0, amb=0.2)
ROT = Mat('#0b1413 #18302b #2b4c43 #46705f #6f9880 #a7c4a0', 0.12, 8, 0.12)
BONE = Mat('#1d1812 #40382b #6d6350 #9c9178 #c9bf9f #efe8cb', 0.05, amb=0.16)
ROBE = Mat('#0a0407 #1a080d #300d14 #4c141c #6e2024 #943a32', 0, amb=0.12)
PITCH = Mat('#050509 #0d0e14 #181a22 #262a34 #3a424c #5a6a70', 0.1, 8, 0.12)
SLIME = Mat('#07110f #0f2622 #1b4038 #2f6152 #529070 #a5d69a', 0.5, 9, 0.1)
KELP = Mat('#0a130b #162512 #283d1c #40592a #637c3c #93a45a', 0, amb=0.14)
GLOW = Mat('#1f5a34 #4fae52 #a8ec78 #efffc4', glow=True)
FIRE = Mat('#7a2a10 #d8722a #ffc65c #fff4c4', glow=True)
HAIR = {
    'brown': Mat('#120b08 #2a1910 #442a19 #654026 #8b5e39 #b68a5a', 0.15, 8, 0.14), 'pale': Mat('#33291c #625136 #947e54 #c2ab78 #e3d2a2 #fbf3d2', 0.15, 8, 0.16),
    'black': Mat('#07070a #111218 #1d2029 #2e333e #485260 #6e7c88', 0.2, 8, 0.12), 'red': Mat('#190806 #3a120c #642013 #93371d #bd5a2e #e08d52', 0.15, 8, 0.14),
    'grey': Mat('#1c1c20 #38393e #5a5c5f #828482 #acaca2 #dcdac8', 0.1, 8, 0.16),
}
HORSE = {'bay': Mat('#0f0807 #24130d #3e2316 #5d3822 #825435 #ab7d54', 0.15, 6, 0.12), 'white': Mat('#23262e #474d58 #747c85 #a0a7aa #cbcfc9 #f0f0e4', 0.1, 6, 0.16),
         'dark': Mat('#07070a #121217 #1f2027 #30323b #494e58 #737c82', 0.25, 7, 0.1)}
EYE = (214, 255, 150)
RIM = {'b': (236, 176, 96), 'r': (112, 214, 128)}


def folds(st, frame, n=5.0, by=0.13):
    """Long creases down a cloth, in the frame's own axes."""
    def f(X, Y):
        u = ((X - frame.x) * frame.c + (Y - frame.y) * frame.s) / frame.k
        v = (-(X - frame.x) * frame.s + (Y - frame.y) * frame.c) / frame.k
        return np.sin(u * n * 2.2 + np.sin(v * 1.3) * 0.7) * by * np.clip(v + 0.6, 0.15, 1)
    return f


def locks(a, f, hair, strands, r=0.055):
    """Hair as overlapping locks, back to front, each a bent path from root to tip."""
    for i, pts in enumerate(strands):
        w = r * (0.8 + 0.5 * hash2(i, 5))
        a.cord(f.all(pts), w * f.k, w * 0.3 * f.k, hair, group=-30 if i % 3 else None, seam=0.66, bias=(hash2(i, 9) - 0.5) * 0.16, rim=r > 0.075 and i < 5)


def sweep(n, roots, tips, bend, k=1):
    """`n` locks spread between two curves of roots and tips."""
    R, T = curve(roots, False, 12), curve(tips, False, 12)
    out = []
    for i in range(n):
        u = i / (n - 1)
        p, q = R[int(u * (len(R) - 1))], T[int(u * (len(T) - 1))]
        j = (hash2(i, k) - 0.5) * 0.10
        m = ((p[0] + q[0]) / 2 + bend[0] + j, (p[1] + q[1]) / 2 + bend[1])
        out.append([p, m, (q[0] + j, q[1] + (hash2(i, k + 3) - 0.5) * 0.14)])
    return out


# ── heads ───────────────────────────────────────────────────────────────────
# Drawn in the head's frame: the origin is where the neck meets the skull, the crown is at y = -1.

def skull_shape(a, f, mat):
    """A living head, three-quarter view: cranium, brow, nose, jaw."""
    k, tex = f.k, None
    if a.rich:
        def tex(X, Y):
            """Brow, sockets, nose, cheeks and mouth, as soft hills and hollows of light."""
            u = ((X - f.x) * f.c + (Y - f.y) * f.s) / k
            v = (-(X - f.x) * f.s + (Y - f.y) * f.c) / k
            out = np.zeros_like(X)
            for x, y, rx, ry, by in PLANES + (AGE if a.old else ()):
                out += by * np.exp(-((u - x) / rx) ** 2 - ((v - y) / ry) ** 2)
            return out
    a.shape(f.all([(-0.02, -1.0), (0.26, -0.93), (0.38, -0.72), (0.40, -0.55), (0.40, -0.38), (0.36, -0.16), (0.24, -0.02), (0.08, 0.0), (-0.10, -0.12), (-0.24, -0.26), (-0.38, -0.44), (-0.42, -0.68), (-0.28, -0.92)]), mat, 0.42 * k, group=-9, tex=tex)


PLANES = ((0.07, -0.53, 0.13, 0.075, -0.34), (0.335, -0.53, 0.07, 0.07, -0.34), (0.20, -0.66, 0.24, 0.05, 0.12), (0.225, -0.47, 0.035, 0.14, 0.20), (0.165, -0.42, 0.03, 0.12, -0.16),
          (0.245, -0.345, 0.055, 0.04, 0.22), (0.23, -0.285, 0.08, 0.025, -0.30), (-0.02, -0.36, 0.13, 0.08, 0.14), (-0.10, -0.22, 0.10, 0.10, -0.22), (0.35, -0.30, 0.05, 0.10, -0.12), (0.21, -0.125, 0.09, 0.03, -0.22), (0.20, -0.06, 0.09, 0.05, 0.12))
AGE = ((0.09, -0.445, 0.10, 0.02, -0.20), (0.08, -0.26, 0.03, 0.09, -0.22), (0.12, -0.80, 0.22, 0.012, -0.16), (0.14, -0.74, 0.22, 0.012, -0.12), (-0.04, -0.27, 0.05, 0.07, -0.14))


def big_features(a, f, look, mat):
    """Eyes, brows and mouth at portrait size."""
    k, hair = f.k, look['hairmat']
    woman = look.get('build') == 'woman'
    dark, line = mat.tones[0], mat.tones[1]
    glow = look.get('eyes') == 'glow'
    for x, w in ((0.09, 0.095), (0.335, 0.062)):
        top = f.all([(x - w, -0.505), (x - w * 0.35, -0.555), (x + w * 0.4, -0.55), (x + w, -0.51)])
        white = f.all([(x - w, -0.505), (x - w * 0.35, -0.555), (x + w * 0.4, -0.55), (x + w, -0.51), (x + w * 0.3, -0.475), (x - w * 0.4, -0.475)])
        a.shape(white, GLOW if glow else LINEN, 0.05 * k, smooth=False, rim=False, seam=1, bias=0.3 if glow else 0.12)
        if not glow:
            i = f(x + w * 0.16, -0.528)
            iris = rgb(look.get('iris', '#4a6a8a'))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    a.dot((i[0] + dx, i[1] + dy), dark if dx == 0 and dy in (0, 1) else iris)
            a.dot((i[0] + 1, i[1] - 1), (240, 244, 240))
        a.path(top, INK, smooth=False)
        a.path([(p[0], p[1] - 1) for p in top[:3]], line, smooth=False)
        b = -0.02 if x < 0.2 else 0.0
        frown = look.get('frown', 0.02)
        s = 1 if x < 0.2 else -1
        o, i = (-1.35, 1.2) if x < 0.2 else (1.25, -1.2)          # outer end thin, inner end heavy
        a.shape(f.all([(x + w * o, -0.605 - frown), (x + w * o * 0.3, -0.668 - frown * 0.6), (x + w * i, -0.640 + frown), (x + w * i, -(0.605 if woman else 0.585) + frown), (x + w * o * 0.3, -0.632 - frown * 0.6)]), hair.dim(0.7), 0.04 * k, smooth=False, seam=0.8, rim=False)
    a.path(f.all([(0.19, -0.295), (0.215, -0.28), (0.23, -0.30)]), dark, over=True)
    a.dot(f(0.285, -0.295), dark)
    if not look.get('maw'):
        m = look.get('mouth', 0.0)
        a.path(f.all([(0.09, -0.165 - m), (0.17, -0.172), (0.23, -0.166), (0.315, -0.172 - m)]), dark, over=True)
        a.path(f.all([(0.14, -0.145), (0.22, -0.138), (0.28, -0.148)]), look.get('lip', mat).tones[3], over=True)
    if woman:                                             # lashes
        a.path(f.all([(-0.03, -0.505), (0.055, -0.565), (0.13, -0.56), (0.19, -0.515)]), INK, over=True)
        a.path(f.all([(0.27, -0.515), (0.31, -0.56), (0.36, -0.558), (0.41, -0.52)]), INK, over=True)
    if look.get('scar'):
        a.path(f.all([(-0.06, -0.72), (0.0, -0.5), (-0.02, -0.3)]), mat.tones[4], over=True); a.path(f.all([(-0.045, -0.72), (0.015, -0.5), (-0.005, -0.3)]), line, over=True)


def features(a, f, look, mat):
    k = f.k
    if a.rich:
        return big_features(a, f, look, mat)
    dark, line = mat.tones[0], mat.tones[1]
    for x, w in ((0.09, 0.13), (0.33, 0.09)):
        if look.get('eyes') == 'glow':
            a.dot(f(x, -0.5), EYE); a.dot(f(x + 0.05, -0.5), EYE)
            continue
        p = f(x, -0.51)
        if a.fine:
            a.line(f(x - w, -0.60), f(x + w * 0.7, -0.585), look['hairmat'].tones[1], over=True)
            a.dot((p[0] - 1, p[1]), (222, 214, 198)) if x < 0.2 else None
            a.dot(p, dark); a.dot((p[0], p[1] - 1), line)
        else:
            a.dot(p, dark); a.dot((p[0], p[1] - 1), dark)
    if a.fine:
        a.line(f(0.26, -0.46), f(0.29, -0.32), mat.tones[2], over=True)
        a.dot(f(0.22, -0.29), mat.tones[2])
        a.line(f(0.12, -0.17), f(0.30, -0.17), line, over=True)


def head(a, r, look, t):
    f, k, kind = r.head, r.head.k, look['head']
    skin = look['skinmat']
    hair = look.get('hairmat')
    cloth = t['cloth']
    if kind == 'hood' and look.get('body') != 'bone':
        skull_shape(a, f, skin.dim(0.55 if not look.get('hero') else 0.85))
        features(a, f, look, skin)
        m = look.get('hoodmat', cloth)
        # The opening faces the viewer; the point hangs behind.
        a.shape(f.all([(0.02, -1.16), (0.30, -1.06), (0.46, -0.80), (0.30, -0.74), (0.08, -0.80), (-0.10, -0.62), (-0.12, -0.34), (0.0, -0.10), (0.16, 0.06), (0.30, 0.16), (0.0, 0.26), (-0.42, 0.16), (-0.52, -0.3), (-0.56, -0.72), (-0.36, -1.08)]), m, 0.3 * k, tex=folds(a, f, 4, 0.08))
        if a.rich:
            for q in ([(0.24, -1.02), (0.04, -0.92), (-0.14, -0.70), (-0.17, -0.36), (-0.04, -0.06)], [(0.10, -1.08), (-0.18, -0.92), (-0.30, -0.6), (-0.28, -0.2), (-0.14, 0.1)], [(-0.2, -1.06), (-0.42, -0.7), (-0.42, -0.2)]):
                a.path(f.all(q), m.tones[1], over=True)
                a.path([(x + 1, y) for x, y in f.all(q)], m.tones[4], over=True)
            locks(a, f, hair, sweep(6, [(0.06, -0.84), (0.26, -0.84)], [(-0.10, -0.44), (0.10, -0.74), (0.40, -0.68)], (-0.02, -0.03)), 0.055)
        if look.get('hero'):
            if a.rich:                                    # a braid: links laid over one another
                for i in range(14):
                    p = curve([(-0.13, -0.36), (-0.02, 0.0), (0.06, 0.4), (0.0, 1.1)], False, 5)[i]
                    a.ball(f(p[0] + (0.045 if i % 2 else -0.045), p[1]), 0.125 * k, 0.095 * k, hair, deg=-42 if i % 2 else 42, seam=0.4, rim=False)
            else:
                a.cord(f.all([(-0.16, -0.35), (-0.02, 0.0), (0.05, 0.35), (-0.02, 0.62)]), 0.12 * k, 0.06 * k, hair)
        return
    if kind == 'cult':
        m = look.get('hoodmat', cloth)
        a.shape(f.all([(-0.05, -1.42), (0.18, -1.12), (0.42, -0.82), (0.48, -0.42), (0.40, -0.02), (0.34, 0.2), (0.0, 0.30), (-0.44, 0.16), (-0.54, -0.3), (-0.52, -0.76), (-0.32, -1.12)]), m, 0.34 * k, tex=folds(a, f, 4, 0.08))
        a.shape(f.all([(0.14, -0.86), (0.40, -0.66), (0.42, -0.32), (0.30, -0.02), (0.06, -0.06), (-0.08, -0.34), (-0.05, -0.70)]), Mat('#030305 #060609 #0b0c10'), 0.2 * k, seam=1, rim=False)
        if look.get('mask'):
            a.shape(f.all([(0.18, -0.80), (0.38, -0.64), (0.39, -0.36), (0.26, -0.06), (0.08, -0.12), (-0.02, -0.38), (0.0, -0.66)]), look['mask'], 0.2 * k, seam=1)
            for x in (0.09, 0.30):
                a.dot(f(x, -0.48), INK); a.dot(f(x, -0.42), EYE)
            if a.fine:
                a.line(f(0.20, -0.36), f(0.20, -0.10), look['mask'].tones[1], over=True)
                a.dot(f(0.18, -0.68), (176, 40, 34)); a.dot(f(0.18, -0.76), (176, 40, 34))
        else:
            for x in (0.08, 0.30):
                a.dot(f(x, -0.46), EYE)
                if a.fine: a.dot(f(x + 0.08, -0.46), (90, 170, 80))
        return
    if look.get('body') == 'bone':
        a.shape(f.all([(-0.04, -1.0), (0.26, -0.93), (0.40, -0.70), (0.40, -0.48), (0.34, -0.30), (0.33, -0.14), (0.10, -0.12), (0.02, -0.26), (-0.24, -0.32), (-0.42, -0.52), (-0.42, -0.76), (-0.28, -0.94)]), skin, 0.36 * k, group=-9)
        a.shape(f.all([(0.30, -0.16), (0.30, -0.02), (0.14, 0.05), (0.02, -0.02), (-0.08, -0.26), (0.02, -0.24), (0.12, -0.11)]), skin, 0.1 * k, seam=0.3)
        for x, w in ((0.10, 0.11), (0.33, 0.07)):
            a.ball(f(x, -0.52), w * k, 0.12 * k, Mat('#050406 #080609 #0c0a0c'), seam=1, rim=False, need=0.34)
            a.dot(f(x + 0.02, -0.50), EYE)
        if a.fine:
            a.dot(f(0.25, -0.36), INK)
            for i in range(4):
                a.dot(f(0.10 + i * 0.07, -0.15), INK)
        if kind == 'hood':
            m = look.get('hoodmat', cloth)
            a.shape(f.all([(0.02, -1.14), (0.32, -1.04), (0.44, -0.84), (0.10, -0.86), (-0.14, -0.70), (-0.22, -0.36), (-0.12, -0.02), (0.06, 0.18), (-0.36, 0.18), (-0.52, -0.3), (-0.54, -0.74), (-0.34, -1.06)]), m, 0.26 * k, tex=folds(a, f, 4, 0.1))
        return
    if kind in ('great', 'abyss'):
        m = look.get('helm', STEEL)
        a.shape(f.all([(-0.28, -1.10), (0.24, -1.10), (0.44, -0.86), (0.46, -0.50), (0.40, 0.02), (0.18, 0.12), (-0.30, 0.10), (-0.46, -0.10), (-0.48, -0.84)]), m, 0.36 * k, smooth=False)
        a.line(f(0.0, -0.58), f(0.44, -0.58), INK, over=True)
        if a.fine:
            a.line(f(0.0, -0.52), f(0.44, -0.52), INK, over=True)
        trim = GOLD if kind == 'great' else BLACKIRON
        a.line(f(0.23, -1.06), f(0.23, 0.04), trim.tones[4], over=True)
        a.line(f(0.0, -0.66), f(0.45, -0.66), trim.tones[3], over=True)
        if a.fine:
            for i in range(3):
                a.dot(f(0.34, -0.36 + i * 0.12), INK); a.dot(f(0.12, -0.36 + i * 0.12), INK)
        if kind == 'great':
            a.cord(f.all([(0.0, -1.10), (-0.12, -1.42), (-0.46, -1.46), (-0.80, -1.10), (-0.86, -0.66)]), 0.14 * k, 0.06 * k, cloth)
        else:
            for x in (0.12, 0.36):
                a.dot(f(x, -0.56), EYE)
                if a.fine: a.dot(f(x + 0.07, -0.56), (120, 210, 100))
            a.cord(f.all([(-0.2, -1.02), (-0.44, -1.36), (-0.34, -1.72)]), 0.11 * k, 0.03 * k, BONE)
            a.cord(f.all([(0.2, -1.06), (0.42, -1.38), (0.36, -1.74)]), 0.10 * k, 0.03 * k, BONE)
            for i, x in enumerate((-0.10, 0.10, 0.30)):
                a.cord(f.all([(x, -0.02), (x + 0.08, 0.28), (x - 0.04, 0.52 + i % 2 * 0.12), (x + 0.10, 0.70)]), 0.09 * k, 0.03 * k, SLIME)
        return
    # Everyone else has a face.
    if hair and look.get('long'):
        w = look.get('wind', 0)
        a.shape(f.all([(-0.1, -1.05), (0.12, -0.9), (0.0, -0.4), (0.05, 0.3), (-0.12 - w * 0.4, 1.0), (-0.42 - w, 1.05 - w * 0.3), (-0.62 - w * 0.6, 0.5), (-0.58, -0.3), (-0.46, -0.85)]), hair, 0.24 * k, tex=folds(a, f, 7, 0.16))
    skull_shape(a, f, skin)
    features(a, f, look, skin)
    if look.get('beard'):
        a.shape(f.all([(-0.10, -0.32), (0.06, -0.22), (0.24, -0.24), (0.38, -0.26), (0.36, 0.02), (0.22, 0.30), (0.04, 0.16), (-0.12, -0.06)]), hair, 0.14 * k, tex=folds(a, f, 8, 0.14))
        if a.rich:
            n = 1.0 if look.get('head') == 'hat' else 0.8
            locks(a, f, hair, sweep(15, [(-0.13, -0.40), (-0.06, -0.12), (0.10, -0.08), (0.30, -0.08), (0.375, -0.22)], [(-0.08, 0.08), (0.02, 0.36 * n), (0.16, 0.62 * n), (0.30, 0.40 * n), (0.36, 0.06)], (0.03, 0.0)), 0.06)
            locks(a, f, hair, [[(0.20, -0.25), (0.10, -0.22), (0.02, -0.10)], [(0.24, -0.25), (0.33, -0.22), (0.37, -0.12)], [(0.20, -0.235), (0.12, -0.20), (0.05, -0.06)]], 0.045)
        elif a.fine: a.line(f(0.14, -0.16), f(0.28, -0.16), hair.tones[0], over=True)
    if look.get('maw'):
        for i, x in enumerate((-0.02, 0.10, 0.22, 0.33)):
            s = math.sin(look.get('beat', 0) * math.tau + i * 1.7) * 0.1
            a.cord(f.all([(x, -0.24), (x + 0.04 + s, 0.10), (x - 0.06 - s, 0.36 + (i % 2) * 0.12), (x + 0.10 + s, 0.62 + (i % 2) * 0.14)]), 0.085 * k, 0.03 * k, SLIME)
    if hair and a.rich and kind not in ('kettle', 'mitre'):
        if look.get('long'):
            locks(a, f, hair, sweep(16, [(0.02, -1.0), (-0.24, -0.98), (-0.40, -0.7)], [(-0.10, 1.0), (-0.36, 1.2), (-0.60, 0.9)], (-0.12, -0.1)), 0.085)
            locks(a, f, hair, sweep(9, [(0.05, -1.04), (0.10, -1.02)], [(-0.16, -0.30), (-0.10, 0.75)], (-0.16, -0.12)), 0.06)
            locks(a, f, hair, sweep(6, [(0.08, -1.03), (0.16, -1.0)], [(0.40, -0.72), (0.43, -0.40)], (0.14, -0.10)), 0.055)
        else:
            locks(a, f, hair, sweep(15, [(0.0, -1.03), (-0.26, -0.95), (-0.38, -0.7)], [(-0.12, -0.30), (-0.22, -0.02), (-0.46, -0.12)], (-0.10, -0.06)), 0.08)
            locks(a, f, hair, sweep(12, [(-0.08, -1.03), (0.12, -1.04), (0.22, -0.98)], [(-0.14, -0.50), (0.08, -0.72), (0.24, -0.76), (0.44, -0.70)], (0.05, -0.13)), 0.066)
    elif hair and kind not in ('kettle', 'mitre'):
        if look.get('long'):
            a.shape(f.all([(0.02, -1.10), (0.30, -1.0), (0.42, -0.74), (0.22, -0.82), (0.06, -0.78), (-0.12, -0.5), (-0.14, -0.1), (-0.10, 0.4), (-0.24, 0.75), (-0.42, 0.3), (-0.50, -0.4), (-0.46, -0.84), (-0.28, -1.06)]), hair, 0.2 * k, tex=folds(a, f, 7, 0.16))
        else:
            a.shape(f.all([(0.06, -1.10), (0.22, -1.06), (0.40, -0.98), (0.45, -0.76), (0.34, -0.80), (0.24, -0.70), (0.12, -0.80), (0.0, -0.66), (-0.10, -0.62), (-0.14, -0.30), (-0.24, -0.22), (-0.32, -0.02), (-0.44, -0.16), (-0.46, -0.5), (-0.47, -0.82), (-0.26, -1.04)]), hair, 0.16 * k, tex=folds(a, f, 9, 0.2))
    if kind == 'kettle':
        m = look.get('helm', STEEL)
        a.shape(f.all([(-0.44, -0.66), (-0.40, -0.95), (-0.12, -1.20), (0.18, -1.18), (0.40, -0.92), (0.44, -0.66)]), m, 0.3 * k)
        a.cord(f.all([(-0.66, -0.58), (-0.3, -0.68), (0.1, -0.70), (0.62, -0.60)]), 0.085 * k, 0.085 * k, m)
        if a.fine: a.path(f.all([(-0.34, -0.5), (-0.2, -0.1), (0.12, 0.04)]), LEATHER.tones[1], over=True)
    if kind == 'sallet':
        m = look.get('helm', STEEL)
        a.shape(f.all([(-0.40, -0.60), (-0.42, -0.92), (-0.12, -1.18), (0.22, -1.14), (0.46, -0.84), (0.48, -0.62), (0.0, -0.62), (-0.10, -0.36), (-0.34, -0.20), (-0.66, -0.10), (-0.52, -0.34)]), m, 0.28 * k)
        a.line(f(0.02, -1.14), f(0.46, -0.72), m.tones[5], over=True)
        a.cord(f.all([(-0.02, -1.14), (-0.30, -1.34), (-0.62, -1.24), (-0.84, -0.92)]), 0.10 * k, 0.04 * k, cloth)
    if kind == 'hat':
        a.shape(f.all([(-0.34, -0.80), (-0.28, -1.12), (0.0, -1.24), (0.26, -1.10), (0.34, -0.80)]), WOOL, 0.24 * k)
        a.cord(f.all([(-0.74, -0.62), (-0.3, -0.82), (0.2, -0.86), (0.72, -0.72)]), 0.07 * k, 0.07 * k, WOOL)
        a.line(f(-0.32, -0.90), f(0.33, -0.92), cloth.tones[3], over=True)
    if kind == 'circlet':
        a.path(f.all([(-0.46, -0.80), (-0.1, -0.86), (0.2, -0.84), (0.43, -0.76)]), GOLD.tones[4], over=True)
        a.dot(f(0.22, -0.88), (150, 214, 255)); a.dot(f(0.22, -0.81), (90, 150, 230))
    if kind == 'reaver':
        a.shape(f.all([(-0.62, -0.78), (-0.44, -1.06), (0.0, -1.34), (0.40, -1.10), (0.62, -0.76), (0.2, -0.88), (-0.2, -0.90)]), PITCH, 0.2 * k)
        a.path(f.all([(-0.60, -0.78), (-0.2, -0.92), (0.2, -0.90), (0.60, -0.76)]), GOLD.tones[2], over=True)
        if a.rich:
            a.ball(f(0.06, -1.08), 0.09 * k, 0.08 * k, BONE, rim=False); a.ball(f(0.07, -1.0), 0.05 * k, 0.045 * k, BONE, rim=False, seam=1)
            for x in (0.03, 0.10):
                a.ball(f(x, -1.07), 0.022 * k, 0.026 * k, PITCH.dim(0.3), seam=1, rim=False)
        else:
            a.dot(f(0.1, -1.08), BONE.tones[4]); a.dot(f(0.02, -1.08), BONE.tones[5])
    if kind == 'mitre':
        a.shape(f.all([(-0.40, -0.72), (-0.46, -1.20), (-0.10, -1.95), (0.02, -2.05), (0.16, -1.92), (0.46, -1.16), (0.44, -0.72), (0.02, -0.80)]), ROBE, 0.3 * k, smooth=False)
        a.path(f.all([(-0.42, -0.76), (0.02, -0.84), (0.45, -0.76)]), GOLD.tones[4], over=True)
        a.line(f(0.06, -1.90), f(0.10, -0.84), GOLD.tones[3], over=True)
        a.ball(f(0.08, -1.24), 0.13 * k, 0.09 * k, GLOW, seam=0.3, rim=False)
        a.dot(f(0.08, -1.24), INK)


# ── weapons ─────────────────────────────────────────────────────────────────

def weapon(a, kind, x, y, deg, k, look, t):
    f = Frame(x, y, deg, k)                         # along +x
    thick = 0.055 if a.fine else 0.075
    if kind in ('spear', 'harpoon', 'lance'):
        back, fwd = {'spear': (-1.9, 2.5), 'harpoon': (-1.9, 2.3), 'lance': (-1.1, 3.6)}[kind]
        a.cord(f.all([(back, 0), (fwd, 0)]), (thick if kind != 'lance' else 0.10) * k, thick * k * 0.9, WOOD, smooth=False, need=0.34)
        if kind == 'harpoon':
            for y1 in (-0.24, 0, 0.24):
                a.cord(f.all([(fwd - 0.1, 0), (fwd + 0.12, y1), (fwd + 0.62 - abs(y1) * 0.4, y1)]), 0.06 * k, 0.045 * k, RUST, smooth=False, need=0.3)
        else:
            a.shape(f.all([(fwd - 0.08, -0.08), (fwd + 0.18, -0.15), (fwd + 0.72, 0), (fwd + 0.18, 0.15), (fwd - 0.08, 0.08)]), look.get('blade', STEEL), 0.1 * k, smooth=False, need=0.34)
            if look.get('pennon', True):
                u = look.get('beat', 0) * math.tau
                a.shape(f.all([(fwd - 0.15, 0.04), (fwd - 0.5, 0.36 + 0.06 * math.sin(u)), (fwd - 1.05, 0.44 + 0.1 * math.sin(u + 1)), (fwd - 0.85, 0.2), (fwd - 1.0, 0.04)]), t['cloth'], 0.2 * k, smooth=False)
        if kind == 'lance':
            a.shape(f.all([(0.28, -0.05), (0.12, -0.26), (0.02, -0.26), (0.02, 0.26), (0.12, 0.26), (0.28, 0.05)]), look.get('blade', STEEL), 0.12 * k, smooth=False)
    elif kind in ('sword', 'great', 'cutlass', 'kris'):
        n = {'sword': 1.75, 'great': 2.35, 'cutlass': 1.6, 'kris': 1.45}[kind]
        m = look.get('blade', STEEL)
        if kind == 'cutlass':
            pts = [(0.14, -0.07), (0.8, -0.16), (n, -0.42), (n - 0.06, -0.14), (0.9, 0.12), (0.14, 0.08)]
        elif kind == 'kris':
            pts = [(0.12, -0.09), (0.42, -0.02), (0.70, -0.14), (1.0, -0.03), (n, -0.10), (1.1, 0.10), (0.78, 0.02), (0.5, 0.13), (0.12, 0.09)]
        else:
            pts = [(0.12, -0.085), (n - 0.24, -0.07), (n, 0.0), (n - 0.24, 0.07), (0.12, 0.085)]
        a.shape(f.all(pts), m, 0.1 * k, smooth=kind in ('cutlass', 'kris'), need=0.36)
        if a.fine and kind in ('sword', 'great'):
            a.line(f(0.2, 0.0), f(n - 0.4, 0.0), m.tones[2], over=True)
        a.line(f(0.10, -0.26), f(0.10, 0.26), GOLD.tones[3])
        a.line(f(-0.05, 0), f(-0.36 if kind == 'great' else -0.2, 0), LEATHER.tones[2])
        a.dot(f(-0.42 if kind == 'great' else -0.26, 0), GOLD.tones[4])
    elif kind in ('mattock', 'sickle', 'scythe'):
        n = 2.6 if kind == 'scythe' else 1.25
        a.cord(f.all([(-0.5 if n < 2 else -1.5, 0), (n, 0)]), thick * k, thick * k, WOOD, smooth=False, need=0.34)
        if kind == 'mattock':
            a.shape(f.all([(n - 0.12, -0.52), (n + 0.12, -0.12), (n + 0.12, 0.12), (n - 0.06, 0.5), (n - 0.14, 0.1), (n - 0.14, -0.1)]), STEEL, 0.1 * k)
        else:
            z = 1.5 if kind == 'scythe' else 0.8
            a.shape(f.all([(n, -0.06), (n + 0.12, 0.3 * z), (n - 0.1, 0.75 * z), (n - 0.55, z), (n - 0.22, 0.66 * z), (n - 0.1, 0.3 * z), (n - 0.1, 0.05)]), look.get('blade', STEEL), 0.1 * k, need=0.36)
    elif kind == 'bow':
        d = look.get('draw', 0)
        pts = [(-0.30 - d * 0.12, -1.25 + d * 0.1), (-0.02, -0.9), (0.14, -0.35), (0.10, 0), (0.14, 0.35), (-0.02, 0.9), (-0.30 - d * 0.12, 1.25 - d * 0.1)]
        m = look.get('bowmat', WOOD)
        a.cord(f.all(pts[:4]), 0.045 * k, 0.085 * k, m, need=0.3, group=-20)
        a.cord(f.all(pts[3:]), 0.085 * k, 0.045 * k, m, need=0.3, group=-20)
        return f(*pts[0]), f(*pts[-1])


def shield(a, p, k, look, t, deg=0):
    f = Frame(*p, deg, k)
    if look['shield'] == 'round':
        a.ball(p, 0.56 * k, 0.66 * k, look.get('shieldmat', WOOD))
        X = lambda A, B: 0
        a.ball(p, 0.17 * k, 0.19 * k, look.get('helm', STEEL))
        if a.fine:
            for i in range(10):
                u = i * math.tau / 10
                a.dot(f(math.cos(u) * 0.46, math.sin(u) * 0.55), STEEL.tones[4])
        return
    a.shape(f.all([(-0.44, -0.62), (0.0, -0.70), (0.44, -0.62), (0.46, -0.1), (0.28, 0.46), (0.0, 0.84), (-0.28, 0.46), (-0.46, -0.1)]), look.get('shieldmat', t['cloth']), 0.36 * k)
    if t is TEAM['b']:
        # The lantern of the Vigil.
        for q in (((0, -0.42), (0, 0.42)), ((-0.26, -0.12), (0.26, -0.12))):
            a.line(f(*q[0]), f(*q[1]), GOLD.tones[4], over=True)
        a.ball(f(0, -0.12), 0.13 * k, 0.15 * k, FIRE, seam=0.4, rim=False)
    else:
        a.ball(f(0, -0.05), 0.22 * k, 0.15 * k, GLOW, seam=0.3, rim=False)
        a.dot(f(0, -0.05), INK)


# ── the body ────────────────────────────────────────────────────────────────

TEAM = {'b': dict(cloth=BLUE, rim=RIM['b']), 'r': dict(cloth=ROBE, rim=RIM['r'])}


def dress(a, r, look, t, pose, astride=False, part='all'):
    """Lay every part of a person down in drawing order."""
    k, st, b, body = r.k, r.st, r.b, look.get('body', 'flesh')
    lm = st['limb'] * b['r'] * (0.5 if body == 'bone' else 1)
    skin, cloth = look['skinmat'], t['cloth']
    sleeve, legs, plate = look.get('sleeve', cloth), look.get('legs', LEATHER), look.get('plate')
    kind = look['arm']
    wind, beat = pose.get('wind', 0.1), pose.get('beat', 0)
    look = dict(look, beat=beat, wind=wind * 0.5, draw=pose.get('draw', 0))
    boots = look.get('boots', LEATHER)
    T = r.torso

    def leg(i):
        h, n, f, toe = r.legs[i]
        m = legs if i == 0 else legs.dim()
        R = [0.235, 0.175, 0.12] if body != 'bone' else [0.16, 0.15, 0.13]
        g = 100 + i
        a.capsule(h, n, R[0] * lm * k, R[1] * lm * k, m, group=g)
        a.capsule(n, f, R[1] * lm * k, R[2] * lm * k, m, group=g)
        if body == 'bone':
            a.ball(n, 0.13 * k, 0.12 * k, m, group=g)
        if plate:
            pm = plate if i == 0 else plate.dim()
            a.ball(n, 0.20 * lm * k, 0.22 * lm * k, pm)
        fr = Frame(*f, toe, k)
        if look.get('bare') or body == 'bone':
            a.shape(fr.all([(-0.12, -0.04), (0.08, -0.08), (0.40, 0.10), (0.42, 0.19), (-0.14, 0.19)]), skin if i == 0 else skin.dim(), 0.12 * k, group=g)
        else:
            bm = boots if i == 0 else boots.dim()
            mid = (f[0] + (n[0] - f[0]) * 0.42, f[1] + (n[1] - f[1]) * 0.42)
            a.capsule(mid, f, 0.165 * lm * k, 0.14 * lm * k, bm, group=g + 10)
            a.shape(fr.all([(-0.16, -0.10), (0.10, -0.12), (0.34, 0.02), (0.44, 0.19), (-0.17, 0.19)]), bm, 0.14 * k, group=g + 10)

    def arm(i):
        s, e, w = r.arms[i]
        m = sleeve if i == 0 else sleeve.dim()
        g = 120 + i
        R = [0.175, 0.14, 0.105] if body != 'bone' else [0.14, 0.12, 0.10]
        fore = m if not look.get('barearm') else (skin if i == 0 else skin.dim())
        a.capsule(s, e, R[0] * lm * k, R[1] * lm * k, m, group=g)
        a.capsule(e, w, R[1] * lm * k, R[2] * lm * k, fore, group=g)
        if look.get('bell'):                                # a robe's wide cuff
            d = math.degrees(math.atan2(w[1] - e[1], w[0] - e[0]))
            c = Frame(*w, d, k)
            a.shape(c.all([(-0.75, -0.13), (-0.06, -0.2), (0.0, 0.05), (-0.12, 0.42), (-0.75, 0.14)]), m, 0.18 * k, group=g)
        elif a.fine and not look.get('barearm') and body != 'bone':
            mid = (e[0] + (w[0] - e[0]) * 0.5, e[1] + (w[1] - e[1]) * 0.5)
            a.capsule(mid, w, 0.135 * lm * k, 0.12 * lm * k, look.get('glove', LEATHER) if i == 0 else look.get('glove', LEATHER).dim(), group=g + 10)
        if plate:
            pm = plate if i == 0 else plate.dim()
            a.ball(e, 0.155 * lm * k, 0.155 * lm * k, pm)
            sm = Frame(*s, r.torso.deg, k)
            a.shape(sm.all([(-0.30, 0.10), (-0.26, -0.18), (0.0, -0.28), (0.24, -0.16), (0.27, 0.12), (0.12, 0.30), (-0.14, 0.32)]), pm, 0.2 * k)
            if a.fine and look.get('trim'):
                a.path(sm.all([(-0.28, 0.12), (0.0, 0.24), (0.25, 0.12)]), GOLD.tones[3], over=True)

    def fist(i, over=True):
        s, e, w = r.arms[i]
        d = math.atan2(w[1] - e[1], w[0] - e[0])
        hm = plate or look.get('handmat') or (skin if not a.fine or look.get('barearm') or look.get('bell') or body == 'bone' else look.get('glove', LEATHER))
        hm = hm if i == 0 else hm.dim()
        q = 0.135 * st['hand'] * k * (0.85 if body == 'bone' else 1)
        a.ball((w[0] + math.cos(d) * 0.08 * k, w[1] + math.sin(d) * 0.08 * k), q * 1.1, q, hm, deg=math.degrees(d))

    def cape():
        m = look['cape']
        n, w = math.sin(beat * math.tau) * 0.10, wind
        long = look.get('capelen', 3.4) * (0.7 + st['leg'] * 0.3)
        f = Frame(*T(0, -1.62), 0, k)
        pts = [(-0.02, -0.06), (0.42, 0.05), (0.42, 0.6), (0.22 - w * 0.5, long * 0.6), (0.18 - w * 1.4, long * 0.94), (-0.3 - w * 1.7, long - w * 0.9 + n), (-0.72 - w * 2.0, long * 0.96 - w * 1.2 - n), (-0.80 - w * 1.2, long * 0.55), (-0.62, 0.7), (-0.52, 0.10)]
        if look.get('rags'):
            pts = pts[:4] + [(0.25 - w, long * 0.8), (-0.02 - w * 1.4, long * 0.98), (-0.18 - w * 1.5, long * 0.74), (-0.48 - w * 1.8, long + n), (-0.66 - w * 1.8, long * 0.76)] + pts[-3:]
        a.shape(f.all(pts), m, 0.42 * k, smooth=not look.get('rags'), tex=folds(a, f, 5, 0.17))

    def trunk():
        if body == 'bone':
            for i in range(7):
                a.ball(T(0.02, -1.55 + i * 0.24), 0.09 * k, 0.085 * k, skin, group=300)
            a.shape(T.all([(-0.30, -0.14), (0.0, -0.05), (0.30, -0.14), (0.24, 0.14), (0.0, 0.10), (-0.24, 0.14)]), skin, 0.14 * k)
            n = 5 if a.fine else 3
            for i in range(n):
                y = -1.5 + i * (0.8 / (n - 1)) * 0.95
                w = 0.40 - abs(i - n * 0.4) * 0.03
                a.cord(T.all([(-0.04, y - 0.04), (-w, y + 0.06), (-w * 0.7, y + 0.18), (0.05, y + 0.20), (w * 0.86, y + 0.12), (w, y)]), 0.05 * k, 0.05 * k, skin, need=0.3, seam=0.6)
            a.cord(T.all([(-b['sh'], -1.52), (0, -1.6), (b['sh'] * 0.8, -1.52)]), 0.07 * k, 0.07 * k, skin)
        else:
            s, w, h = b['sh'], b['w'], b['hip']
            m = look.get('chest', cloth)
            pts = [(-0.15, -1.76), (-s + 0.02, -1.66), (-s - 0.12, -1.42), (-s * 1.02, -1.0), (-w, -0.5), (-h, -0.02), (-0.1, 0.12), (h * 0.95, -0.02), (w * 0.95, -0.5), (s * 1.02 + 0.03, -1.05), (s * 0.95 + 0.04, -1.45), (s * 0.8, -1.66), (0.18, -1.76)]
            a.shape(T.all(pts), m, 0.44 * k, tex=None if m.spec > 0.3 else folds(a, T, 4, 0.07), group=300)
            if look.get('ribs') and a.fine:
                for i in range(3):
                    a.path(T.all([(-0.34, -1.12 + i * 0.17), (-0.1, -1.02 + i * 0.17), (0.02, -1.10 + i * 0.17)]), skin.tones[1], over=True)
                    a.path(T.all([(0.34, -1.12 + i * 0.17), (0.2, -1.02 + i * 0.17), (0.1, -1.08 + i * 0.17)]), skin.tones[1], over=True)
            if m.spec > 0.3 and a.fine:                     # a breastplate's keel and lames
                a.line(T(0.16, -1.6), T(0.12, -0.7), m.tones[4], over=True)
                for y in (-0.52, -0.34):
                    a.path(T.all([(-w, y), (0.0, y + 0.10), (w, y)]), m.tones[1], over=True)

    def skirt():
        """Cloth from the waist down, hung off both legs. `skirt` is its length: 1 the knee, 2 the ankle."""
        m, n = look.get('skirtmat', cloth), look['skirt']
        kn, fo = [r.legs[i][1] for i in (0, 1)], [r.legs[i][2] for i in (0, 1)]
        def down(i, u):
            h = r.legs[i][0]
            if u <= 1: return h[0] + (kn[i][0] - h[0]) * u, h[1] + (kn[i][1] - h[1]) * u
            return kn[i][0] + (fo[i][0] - kn[i][0]) * (u - 1), kn[i][1] + (fo[i][1] - kn[i][1]) * (u - 1)
        lo = [down(i, n) for i in (0, 1)]
        md = [down(i, n * 0.5) for i in (0, 1)]
        l, rr = min(lo), max(lo)
        ml, mr = min(md)[0], max(md)[0]
        base = max(lo[0][1], lo[1][1])
        fl = 0.24 + 0.07 * n
        W, E = T(-b['hip'] - 0.04, -0.30), T(b['hip'] + 0.02, -0.30)
        sway = math.sin(beat * math.tau) * 0.06 * k
        pts = [W, (ml - 0.30 * k, (W[1] + base) / 2), (l[0] - fl * k - wind * 0.5 * k + sway, base - 0.06 * k)]
        steps = 6 if look.get('rags') else 4
        for i in range(1, steps):
            u = i / steps
            jag = (0.22 if i % 2 else -0.05) if look.get('rags') else 0.05 * (i % 2)
            pts.append((l[0] - fl * k + (rr[0] - l[0] + 2 * fl * k) * u + sway, base + (0.06 - jag) * k))
        pts += [(rr[0] + fl * k + sway * 0.4, base - 0.08 * k), (mr + 0.28 * k, (E[1] + base) / 2), E]
        f = Frame(*T(0, -0.3), 0, k)
        a.shape(pts, m, 0.34 * k, smooth=not look.get('rags'), tex=folds(a, f, 5.5, 0.2), group=301)

    def extras():
        if look.get('belt', True) and body != 'bone':
            a.path(T.all([(-b['w'] - 0.06, -0.36), (0, -0.27), (b['w'] + 0.02, -0.36)]), LEATHER.tones[1], over=True)
            if a.fine:
                a.path(T.all([(-b['w'] - 0.06, -0.28), (0, -0.19), (b['w'] + 0.02, -0.28)]), LEATHER.tones[2], over=True)
                a.dot(T(0.10, -0.26), GOLD.tones[4]); a.dot(T(0.17, -0.26), GOLD.tones[3])
        if look.get('tabard'):
            a.shape(T.all([(-0.16, -1.62), (0.30, -1.62), (0.33, -0.9), (0.28, -0.30), (-0.20, -0.30), (-0.22, -0.9)]), cloth, 0.3 * k, smooth=False, tex=folds(a, T, 5, 0.1), group=300)
            c = T(0.06, -1.08)
            if a.fine:
                a.ball(c, 0.11 * k, 0.13 * k, GOLD, seam=1, rim=False)
                a.line(T(0.06, -1.38), T(0.06, -0.78), GOLD.tones[4], over=True); a.line(T(-0.12, -1.10), T(0.24, -1.10), GOLD.tones[4], over=True)
            else:
                a.dot(c, GOLD.tones[4]); a.dot((c[0], c[1] - 1), GOLD.tones[4]); a.dot((c[0], c[1] + 1), GOLD.tones[3])
        if look.get('sash'):
            a.cord(T.all([(-0.34, -1.6), (0.02, -1.0), (0.32, -0.45)]), 0.075 * k, 0.075 * k, look['sash'])
        if look.get('kelp'):
            u = math.sin(beat * math.tau) * 0.05
            for x, y, n in ((-0.38, -1.62, 1.3), (0.10, -1.55, 0.9), (0.34, -1.6, 1.1)):
                a.cord(T.all([(x, y), (x + 0.10 + u, y + n * 0.4), (x - 0.04, y + n * 0.7), (x + 0.06 + u, y + n)]), 0.06 * k, 0.03 * k, KELP, need=0.34)
        if look.get('barnacles'):
            for i in range(5 if a.fine else 2):
                p = T(-0.46 + hash2(i, 2) * 0.34, -1.62 + hash2(i, 5) * 0.5)
                a.ball(p, 0.07 * k, 0.06 * k, BONE, need=0.3)
        if look.get('chain'):
            a.path(T.all([(-0.24, -1.62), (0.02, -1.12), (0.26, -1.60)]), GOLD.tones[3], over=True)
            a.ball(T(0.03, -1.06), 0.10 * k, 0.12 * k, GLOW, seam=0.4, rim=False)

    # ── back to front ──
    if part in ('all', 'back'):
        if look.get('cape'):
            cape()
        if kind == 'bow' and look.get('quiver', True):
            q = T.at(-0.36, -1.3, 24)
            a.capsule(q(0, -0.35), q(0, 0.8), 0.17 * k, 0.13 * k, LEATHER)
            for i in range(3):
                a.line(q(-0.1 + i * 0.1, -0.5), q(-0.1 + i * 0.1, -0.78), LINEN.tones[4 - i % 2])
    ang = pose.get('ang', -80)
    N, F = r.arms[0][2], r.arms[1][2]
    two = look.get('twohand') and pose.get('grip', True)
    arm(1)
    if not astride:
        leg(1)
        leg(0)
    trunk()
    if look.get('skirt') and not astride:
        skirt()
    extras()
    if a.rich and body != 'bone':
        a.shape([T(-0.34, -1.60), r.head(-0.20, -0.30), r.head(0.12, -0.02), r.head(0.17, 0.06), T(0.26, -1.62)], skin.dim(0.72), 0.24 * k, seam=0.5)
    else:
        a.capsule(T(0.03, -1.66), r.head(0.02, -0.12), 0.13 * lm * k, 0.13 * lm * k, look.get('neckmat', skin))
    if look.get('gorget'):
        a.shape(T.all([(-0.22, -1.82), (0.26, -1.82), (0.34, -1.58), (0.06, -1.48), (-0.30, -1.58)]), plate or STEEL, 0.16 * k)
    head(a, r, look, t)
    if look.get('shield'):
        shield(a, (F[0] + 0.02 * k, F[1] + 0.06 * k), k * st['hand'] * 0.96, look, t, r.torso.deg * 0.5 + pose.get('tilt', 0))
    if kind == 'bow':
        ends = weapon(a, 'bow', F[0], F[1], ang, k * 0.98, look, t)
        d = pose.get('draw', 0)
        hold = N if d else ((ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2)
        for e in ends:
            a.line(e, hold, LINEN.tones[4])
        if pose.get('nocked'):
            c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            tip = (N[0] + c * 2.0 * k, N[1] + s_ * 2.0 * k)
            a.line(N, tip, WOOD.tones[5]); a.dot(tip, STEEL.tones[5]); a.dot((tip[0] + 1, tip[1]), STEEL.tones[5])
        fist(1)
    else:
        weapon(a, kind, N[0], N[1], ang, k * (1 if a.fine else 1.02), look, t)
        if look.get('flame'):
            f = Frame(N[0], N[1], ang, k)
            for i in range(9 if a.fine else 5):
                u = hash2(i, int(beat * 8), 7)
                a.dot(f(0.4 + i * (1.9 / (9 if a.fine else 5)), -0.18 - u * 0.12), FIRE.tones[2 + (u > 0.6)] if look['flame'] is FIRE else GLOW.tones[2])
        if two and not astride:
            fist(1)
    if pose.get('smear') and not a.rich:
        cx, cy, r0, r1, a0, a1 = pose['smear']
        o = r.torso(0, -1.5)
        P = lambda d, q: (o[0] + (cx + math.cos(math.radians(d)) * q) * k, o[1] + (cy + math.sin(math.radians(d)) * q * 0.9) * k)
        ds = np.linspace(a0, a1, 12)
        a.trails.append(([P(d, r1) for d in ds], [P(d, r1 - (r1 - r0) * (i / 11) ** 0.8) for i, d in enumerate(ds)], (FIRE.tones if look.get('flame') else GLOW.tones[:3] + GLOW.tones[2:] if t is TEAM['r'] else [(70, 84, 104), (140, 156, 172), (214, 226, 232)])))
    arm(0)
    fist(0)


# ── mounts ──────────────────────────────────────────────────────────────────

def horse(a, x, ground, k, look, t, pose):
    """Returns the saddle. `gait` 0 stands and 1 gallops; `rear` lifts the front by that many degrees."""
    coat, dead, z = look['coat'], look.get('dead'), k * 0.86
    ph, gait, rear, beat = pose.get('phase', 0), pose.get('gait', 0), pose.get('rear', 0), pose.get('beat', 0)
    mane = look.get('mane', HAIR['black'])
    bob = -0.22 * abs(math.sin(math.tau * ph)) * gait + (0.03 * math.sin(beat * math.tau) if not gait else 0)
    pitch = -rear + 5 * math.sin(math.tau * ph + 0.7) * gait
    f = Frame(x - rear * 0.012 * z, ground - (4.05 - bob - rear * 0.006) * z, pitch, z)       # middle of the back
    fat = 0.74 if dead else 1.0
    croup, chest = f(-1.55, 0.75), f(1.45, 0.72)

    def leg(front, off, near):
        m = coat if near else coat.dim(0.55)
        hipx, hipy = f(1.40 if front else -1.55, 1.05)
        g = 200 + front * 2 + near
        if gait:
            u = (ph + off) % 1
            fx = x + ((1.45 if front else -1.55) + 1.75 * math.cos(math.tau * u)) * z
            fy = ground - (0.18 + max(0, 1.25 * math.sin(math.tau * u))) * z
        elif rear and front:
            fx, fy = hipx + (1.1 + off * 0.8) * z, hipy + (1.35 - off * 0.5) * z
        else:
            fx, fy = x + ((1.62 if front else -2.02) + off * 0.5 - 0.12) * z, ground - 0.18 * z
        w = fat * 0.98
        if front:
            kx, ky = knee(hipx, hipy, fx, fy, 1.52 * z, 1.55 * z, -1)
            a.capsule((hipx, hipy - 0.1 * z), (kx, ky), 0.46 * w * z, 0.20 * w * z, m, group=g)
        else:
            kx, ky = knee(hipx, hipy, fx, fy, 1.55 * z, 1.62 * z, 1)
            a.capsule((hipx, hipy - 0.25 * z), (kx, ky), 0.66 * w * z, 0.20 * w * z, m, group=g)
        a.ball((kx, ky), 0.21 * z, 0.22 * z, m, group=g)
        a.capsule((kx, ky), (fx, fy - 0.1 * z), 0.165 * w * z, 0.125 * w * z, m, group=g)
        d = 22 if gait and fy < ground - 0.4 * z else 0
        h = Frame(fx, fy, d, z)
        a.shape(h.all([(-0.17, -0.26), (0.15, -0.26), (0.30, 0.18), (-0.20, 0.18)]), PITCH if near else PITCH.dim(), 0.14 * z, smooth=False, group=g + 20)

    leg(True, 0.14, False)
    leg(False, 0.60, False)
    # Tail
    s = 0.12 * math.sin(math.tau * (ph + beat))
    a.cord(f.all([(-2.15, 0.35), (-2.6 - gait * 0.5, 0.7 - gait * 0.35), (-2.75 - gait * 1.0 + s, 1.5 - gait * 0.9), (-2.6 - gait * 1.5 - s, 2.4 - gait * 1.4)]), 0.20 * z, 0.09 * z, mane if not dead else KELP)
    # Barrel, chest and croup are one mass
    a.shape(f.all([(-2.15, 0.35), (-1.6, 0.02), (-0.6, 0.16), (0.5, 0.12), (1.3, -0.06), (1.95, 0.25), (2.12, 0.85), (1.75, 1.50), (0.9, 1.62), (-0.2, 1.62 - (0.35 if dead else 0)), (-1.2, 1.46 - (0.2 if dead else 0)), (-2.0, 1.35), (-2.3, 0.85)]), coat, 0.95 * z, group=210)
    if dead:
        for i in range(6 if a.fine else 4):
            q = -0.9 + i * (1.9 / (5 if a.fine else 3))
            a.cord(f.all([(q, 0.35), (q + 0.16, 0.85), (q + 0.02, 1.32)]), 0.07 * z, 0.05 * z, BONE, need=0.34)
    # Neck and head
    nod = pose.get('hnod', 0) + 4 * math.sin(math.tau * ph) * gait
    n = Frame(*f(1.55, 0.30), pitch * 0.4 + nod + (18 if gait else 0), z)
    a.shape(n.all([(-0.75, -0.10), (-0.40, -0.9), (0.30, -1.80), (0.78, -2.05), (1.02, -1.70), (0.78, -1.20), (0.60, -0.4), (0.62, 0.55), (-0.1, 0.8)]), coat, 0.5 * z, group=210)
    hd = Frame(*n(0.72, -1.78), pitch * 0.3 + nod * 0.6 + (10 if gait else 26), z)
    face = BONE if dead else coat
    a.cord(hd.all([(-0.10, -0.30), (-0.16, -0.62)]), 0.12 * z, 0.05 * z, coat)
    a.shape(hd.all([(-0.32, -0.26), (0.10, -0.40), (0.55, -0.25), (1.18, 0.04), (1.42, 0.24), (1.36, 0.50), (1.02, 0.56), (0.62, 0.46), (0.22, 0.56), (-0.22, 0.42)]), face, 0.30 * z)
    a.cord(hd.all([(0.10, -0.32), (0.12, -0.68)]), 0.11 * z, 0.05 * z, coat)
    e = hd(0.32, -0.06)
    a.dot(e, EYE if t is TEAM['r'] else INK)
    if a.fine:
        a.dot((e[0] + 1, e[1]), EYE if t is TEAM['r'] else INK)
        a.dot(hd(1.24, 0.22), INK)
        a.line(hd(1.36, 0.42), hd(1.02, 0.36), coat.tones[0], over=True)
    # Mane
    for i in range(6 if a.fine else 4):
        u = i / (5 if a.fine else 3)
        p = (-0.62 + u * 1.18, -0.35 - u * 1.62)
        a.cord(n.all([p, (p[0] - 0.22 - gait * 0.25, p[1] + 0.08), (p[0] - 0.24 - gait * 0.5 + s, p[1] + 0.55 - gait * 0.35)]), 0.15 * z, 0.06 * z, mane if not dead else KELP, group=230)
    if look.get('barding'):
        m = look.get('bardmat', t['cloth'])
        sw = lambda q: 0.10 * math.sin(math.tau * (ph + beat) + q)
        pts = [(-2.2, 0.25), (-1.5, -0.06), (-0.5, 0.08), (0.6, 0.06), (1.35, -0.12), (2.0, 0.2), (2.22, 0.9), (2.15 + sw(0), 2.05), (1.6, 2.25 + sw(1)), (1.05 + sw(2), 1.95), (0.3, 1.78), (-0.6, 1.75), (-1.15 + sw(3), 2.0), (-1.8, 2.35 + sw(4)), (-2.45 + sw(5), 2.1), (-2.4, 0.9)]
        a.shape(f.all(pts), m, 0.8 * z, tex=folds(a, f, 3.2, 0.15), group=240)
        hem = [pts[i] for i in (7, 8, 9, 10, 11, 12, 13, 14)]
        a.path(f.all([(p[0], p[1] - 0.08) for p in hem]), (GOLD if t is TEAM['b'] else BONE).tones[3], over=True)
        a.shape(hd.all([(-0.22, -0.30), (0.12, -0.42), (0.62, -0.25), (1.20, 0.05), (1.10, 0.28), (0.4, 0.18), (-0.18, 0.20)]), look.get('plate') or BONE, 0.2 * z)
        a.dot(e, EYE if t is TEAM['r'] else INK)
    else:
        a.shape(f.all([(-0.95, 0.10), (0.75, 0.06), (0.95, 1.0), (0.5, 1.25), (-0.7, 1.25), (-1.05, 0.95)]), t['cloth'], 0.5 * z, tex=folds(a, f, 3, 0.1), group=240)
        a.path(f.all([(0.93, 0.92), (0.5, 1.14), (-0.7, 1.14), (-1.02, 0.86)]), (GOLD if t is TEAM['b'] else BONE).tones[3], over=True)
    if not dead:
        a.path(hd.all([(0.98, 0.50), (0.88, -0.10)]), LEATHER.tones[3], over=True)
        a.line(hd(0.98, 0.36), f(0.75, 0.1), LEATHER.tones[2])
    a.capsule(f(-0.75, 0.04), f(0.45, 0.02), 0.20 * z, 0.20 * z, LEATHER)
    leg(False, 0.10 if gait else 0.0, True)
    leg(True, 0.62 if gait else 0.0, True)
    return f(-0.10, -0.12), pitch


# ── poses ───────────────────────────────────────────────────────────────────

def smooth(u): return u * u * (3 - 2 * u)


def stride(t, reach=0.95, lift=0.6):
    t %= 1
    if t < 0.55:
        return reach * (1 - 2 * t / 0.55), 0, 0
    u = (t - 0.55) / 0.45
    return reach * (2 * smooth(u) - 1), lift * math.sin(math.pi * u), 26 * math.sin(math.pi * u) - 14 * u


GUARD = {
    'spear': dict(near=(0.62, 0.62), ang=-86, far=(0.92, 0.55)),
    'harpoon': dict(near=(0.62, 0.66), ang=-80, far=(0.30, 1.35)),
    'sword': dict(near=(0.35, 1.18), ang=-42, far=(0.86, 0.62)),
    'kris': dict(near=(0.72, 0.86), ang=-62, far=(0.42, 1.25)),
    'cutlass': dict(near=(0.50, 1.18), ang=-34, far=(0.60, 1.15)),
    'great': dict(near=(0.42, 0.98), ang=-66, far=(0.52, 1.12)),
    'mattock': dict(near=(0.36, 1.20), ang=-58, far=(0.70, 0.95)),
    'sickle': dict(near=(0.50, 1.10), ang=-50, far=(0.34, 1.35)),
    'bow': dict(near=(0.10, 1.45), ang=8, far=(1.05, 0.95)),
}
# Keyed attacks: wind up, commit, land, hold, recover.
S = dict
ATTACK = {
    'spear': [S(hip=(-0.25, 0.1), lean=-8, near=(-0.35, 0.72), ang=-14, far=(0.95, 0.5), feet=((-0.8, 0, 0), (0.5, 0, 0))),
              S(hip=(-0.45, 0.25), lean=-14, near=(-0.85, 0.66), ang=-6, far=(0.9, 0.5), feet=((-0.95, 0, 0), (0.55, 0.2, -12))),
              S(hip=(0.55, 0.5), lean=24, near=(1.35, 0.42), ang=0, far=(0.5, 0.7), feet=((-1.25, 0, 14), (1.55, 0, 0)), wind=0.7),
              S(hip=(0.70, 0.55), lean=28, near=(1.62, 0.40), ang=1, far=(0.3, 0.8), feet=((-1.25, 0, 18), (1.6, 0, 0)), wind=0.8),
              S(hip=(0.60, 0.5), lean=24, near=(1.4, 0.44), ang=1, far=(0.4, 0.7), feet=((-1.2, 0, 14), (1.55, 0, 0)), wind=0.5),
              S(hip=(0.1, 0.15), lean=6, near=(0.5, 0.65), ang=-40, far=(0.9, 0.55), feet=((-0.6, 0, 0), (0.8, 0, 0)), wind=0.2)],
    'sword': [S(hip=(-0.15, 0.1), lean=-6, near=(-0.5, -0.5), ang=-120, far=(0.95, 0.5), feet=((-0.7, 0, 0), (0.45, 0, 0))),
              S(hip=(-0.3, 0.15), lean=-14, near=(-0.62, -1.0), ang=-152, far=(1.0, 0.45), feet=((-0.85, 0, 0), (0.5, 0.25, -14))),
              S(hip=(0.5, 0.4), lean=20, near=(1.45, -0.1), ang=-8, far=(-0.1, 0.9), feet=((-1.1, 0, 12), (1.4, 0, 0)), wind=0.7, smear=(0.2, -0.1, 1.9, 3.1, -118, 2)),
              S(hip=(0.62, 0.5), lean=28, near=(1.15, 1.1), ang=48, far=(-0.35, 0.8), feet=((-1.15, 0, 16), (1.45, 0, 0)), wind=0.8, smear=(0.2, 0.0, 2.2, 2.9, -30, 62)),
              S(hip=(0.55, 0.45), lean=24, near=(1.0, 1.2), ang=56, far=(-0.2, 0.9), feet=((-1.1, 0, 12), (1.4, 0, 0)), wind=0.4),
              S(hip=(0.1, 0.12), lean=6, near=(0.5, 1.1), ang=0, far=(0.8, 0.65), feet=((-0.55, 0, 0), (0.75, 0, 0)), wind=0.2)],
    'bow': [S(near=(0.95, 0.35), ang=0, far=(1.25, 0.2), feet=((-0.6, 0, 0), (0.6, 0, 0)), draw=0.2, nocked=True),
            S(lean=-4, near=(0.25, 0.02), ang=-5, far=(1.6, -0.12), feet=((-0.65, 0, 0), (0.6, 0, 0)), draw=0.7, nocked=True, bend=(1, 1)),
            S(lean=-6, near=(-0.12, -0.05), ang=-6, far=(1.68, -0.18), feet=((-0.7, 0, 0), (0.6, 0, 0)), draw=1, nocked=True),
            S(lean=-8, near=(-0.55, -0.02), ang=-6, far=(1.68, -0.2), feet=((-0.7, 0, 0), (0.6, 0, 0))),
            S(lean=-4, near=(-0.5, 0.1), ang=0, far=(1.6, -0.1), feet=((-0.65, 0, 0), (0.6, 0, 0))),
            S(near=(0.0, 1.1), ang=8, far=(1.2, 0.6), feet=((-0.5, 0, 0), (0.55, 0, 0)))],
}
ATTACK['harpoon'] = ATTACK['spear']
for n in ('kris', 'cutlass', 'mattock', 'sickle', 'great'):
    ATTACK[n] = ATTACK['sword']
HURT = S(hip=(-0.35, 0.15), lean=-20, nod=-14, near=(-0.75, 0.75), ang=-150, far=(0.75, 0.2), feet=((-0.8, 0, 0), (0.45, 0, -10)), wind=-0.2)
FALL = [S(hip=(-0.6, 0.7), lean=-34, nod=-16, near=(-0.9, 0.2), ang=-140, far=(0.6, -0.4), feet=((-0.5, 0, 0), (0.8, 0.3, -30))),
        S(hip=(-1.0, 1.55), lean=-62, nod=-10, near=(-0.9, -0.6), ang=-160, far=(0.4, -0.9), feet=((-0.2, 0, -10), (1.2, 0.35, -40))),
        S(hip=(-0.9, 2.42), lean=-80, nod=0, near=(-0.7, -0.9), ang=-178, far=(0.2, -0.9), feet=((1.1, 0.02, -50), (1.7, 0.1, -60)), tilt=-60, down=True)]


def finish(a):
    a.outline()
    for p, q, tones in a.trails:
        a.trail((p, q), tones)
    return a


def person(look, t, style, pose, W, H, X, G):
    st = STYLES[style]
    a = Stage(W, H, t['rim'], 0.42)
    a.fine = st['fine']
    r = Rig(st, look.get('build', 'man'), X, G, pose)
    dress(a, r, look, t, pose)
    return finish(a)


def rider(look, t, style, pose, W, H, X, G):
    st = STYLES[style]
    a = Stage(W, H, t['rim'], 0.42)
    a.fine = st['fine']
    # Cape and off-side arm go behind the horse's neck but over its back.
    seat, pitch = horse(a, X, G, st['k'] * (1.0 if style == 'duel' else 0.94), look, t, pose)
    r = Rig(st, look.get('build', 'man'), X, G, dict(pose, lean=pose.get('lean', 0) + pitch * 0.4), seat)
    dress(a, r, look, t, pose, astride=True)
    h, n, f, toe = r.legs[0]
    k, m = st['k'], look.get('plate') or look.get('legs', LEATHER)
    lm = st['limb'] * (0.5 if look.get('body') == 'bone' else 1)
    if look.get('skirt'):
        a.shape([r.torso(-0.42, -0.3), r.torso(0.36, -0.3), (n[0] + 0.25 * k, n[1] + 0.1 * k), (n[0], n[1] + 0.55 * k), (h[0] - 0.2 * k, n[1] + 0.35 * k)], look.get('skirtmat', t['cloth']), 0.3 * k, group=301, tex=folds(a, r.torso, 5, 0.15))
    a.capsule(h, n, 0.24 * lm * k, 0.18 * lm * k, m, group=101)
    a.capsule(n, f, 0.18 * lm * k, 0.13 * lm * k, m, group=101)
    if look.get('plate'):
        a.ball(n, 0.20 * lm * k, 0.22 * lm * k, m)
    fr = Frame(*f, toe, k)
    a.shape(fr.all([(-0.16, -0.10), (0.10, -0.12), (0.34, 0.02), (0.44, 0.19), (-0.17, 0.19)]), look.get('boots', LEATHER), 0.14 * k)
    return finish(a)


def foot_poses(look):
    kind = look['arm']
    g = GUARD[kind]
    slump = look.get('slump', 0)
    out = {'idle': [], 'walk': [], 'hit': [], 'hurt': [HURT], 'fall': FALL}
    for i in range(6):
        b = math.sin(i / 6 * math.tau)
        out['idle'].append(dict(g, hip=(0, 0.05 + 0.035 * b), lean=slump, nod=slump * 0.5, near=(g['near'][0], g['near'][1] + 0.04 * b), far=(g['far'][0], g['far'][1] + 0.05 * b), beat=i / 6, wind=0.1 + 0.05 * b))
    for i in range(8):
        p = i / 8
        s = math.sin(math.tau * p)
        w = dict(g, hip=(0.1, 0.12 + 0.09 * math.cos(2 * math.tau * p)), lean=9 + slump, feet=(stride(p), stride(p + 0.5)), beat=p, wind=0.42 + 0.06 * s)
        w['near'] = (g['near'][0] - 0.22 * s, g['near'][1] - 0.05)
        if not look.get('shield'):
            w['far'] = (g['far'][0] + 0.35 * s, g['far'][1])
        w['ang'] = g['ang'] + 6 * s
        out['walk'].append(w)
    for i, q in enumerate(ATTACK[kind]):
        q = dict(q, beat=i / 6)
        q.setdefault('hip', (0, 0.08))
        if look.get('twohand'):
            q['far'] = (q['near'][0] + 0.12, q['near'][1] + 0.12)
        out['hit'].append(q)
    if look.get('twohand'):
        for q in out['walk']:
            q['far'] = (q['near'][0] + 0.1, q['near'][1] + 0.14)
    return out


def ride_poses(look):
    lance = look['arm'] == 'lance'
    g = dict(near=(0.45, 1.05), ang=-74, far=(0.95, 0.95)) if lance else dict(near=(0.35, 1.05), ang=-52, far=(0.95, 0.95))
    out = {'idle': [], 'walk': [], 'hit': [], 'hurt': [], 'fall': []}
    for i in range(6):
        b = math.sin(i / 6 * math.tau)
        out['idle'].append(dict(g, beat=i / 6, hnod=3 * b, lean=2, near=(g['near'][0], g['near'][1] + 0.04 * b), wind=0.1 + 0.04 * b))
    level = dict(near=(0.30, 0.95), ang=-6) if lance else dict(near=(-0.2, -0.6), ang=-128)
    for i in range(8):
        out['walk'].append(dict(g, phase=i / 8, gait=1, lean=16, wind=0.8 + 0.1 * math.sin(i), ang=g['ang'] + 26))
    out['hit'] = [
        dict(g, **{**level, 'near': (0.1, 0.9) if lance else (-0.2, -0.3)}, rear=14, lean=4, wind=0.2),
        dict(g, **level, rear=26, lean=10, wind=0.3),
        dict(g, phase=0.1, gait=1, lean=26, near=(0.75, 0.85) if lance else (1.4, 0.3), ang=2 if lance else 4, wind=1.0, **({} if lance else {'smear': (0.2, 0.1, 1.9, 3.0, -110, 12)})),
        dict(g, phase=0.25, gait=1, lean=28, near=(0.85, 0.85) if lance else (1.1, 1.1), ang=3 if lance else 42, wind=1.0, **({} if lance else {'smear': (0.2, 0.1, 2.2, 2.8, -20, 55)})),
        dict(g, phase=0.4, gait=1, lean=20, near=(0.7, 0.9) if lance else (0.9, 1.2), ang=0 if lance else 50, wind=0.8),
        dict(g, lean=6, near=(0.5, 1.0), ang=-40, wind=0.3)]
    out['hurt'] = [dict(g, rear=20, lean=-22, nod=-14, near=(-0.5, 0.8), ang=-140, wind=-0.2)]
    out['fall'] = [dict(g, rear=24, lean=-40, nod=-20, near=(-0.8, 0.1), ang=-150, far=(0.6, -0.4))]
    return out


# ── the engines ─────────────────────────────────────────────────────────────

def ram(t, style, W, H, X, G, roll, push):
    a = Stage(W, H, t['rim'], 0.42)
    a.fine = STYLES[style]['fine']
    k = STYLES[style]['k'] * (0.92 if a.fine else 0.9)
    f = Frame(X, G, 0, k)
    wheel = lambda x, m: (a.ball(f(x, -0.75), 0.75 * k, 0.75 * k, m), a.ball(f(x, -0.75), 0.52 * k, 0.52 * k, m.dim(0.6), seam=1, rim=False),
                          [a.line(f(x - 0.62 * math.cos(roll + i * math.pi / 3), -0.75 - 0.62 * math.sin(roll + i * math.pi / 3)), f(x + 0.62 * math.cos(roll + i * math.pi / 3), -0.75 + 0.62 * math.sin(roll + i * math.pi / 3)), m.tones[4]) for i in range(3)], a.ball(f(x, -0.75), 0.17 * k, 0.17 * k, STEEL))
    for x in (-1.6, 1.7):
        a.ball(f(x + 0.25, -0.8), 0.7 * k, 0.7 * k, WOOD.dim(0.5))
    a.capsule(f(-2.4 + push, -2.0), f(3.0 + push, -2.0), 0.40 * k, 0.40 * k, WOOD)
    for x in (-1.7, -0.2, 1.3):
        a.capsule(f(x + push, -2.42), f(x + push, -1.6), 0.10 * k, 0.10 * k, STEEL)
    a.shape(f.all([(2.7 + push, -2.6), (3.4 + push, -2.4), (3.9 + push, -2.0), (3.4 + push, -1.6), (2.7 + push, -1.45)]), STEEL, 0.4 * k, smooth=False)
    a.shape(f.all([(-2.3, -1.35), (2.4, -1.35), (2.4, -0.95), (-2.3, -0.95)]), WOOD, 0.2 * k, smooth=False)
    for x in (-1.9, 1.8):
        a.capsule(f(x, -1.2), f(x * 0.92, -3.6), 0.13 * k, 0.13 * k, WOOD)
    row = lambda X_, Y_: -0.22 * (((Y_ - G) / k * 2.4) % 1 < 0.16) + (hash2(np.floor((X_ - X) / k * 2 + np.floor((Y_ - G) / k * 2.4) * 0.5), np.floor((Y_ - G) / k * 2.4), 3) - 0.5) * 0.22
    a.shape(f.all([(-2.5, -3.0), (-1.5, -4.9), (1.5, -4.9), (2.6, -3.0)]), WOOL, 0.5 * k, smooth=False, tex=row)
    a.shape(f.all([(-0.5, -4.9), (0.5, -4.9), (0.62, -2.9), (0, -2.6), (-0.62, -2.9)]), t['cloth'], 0.4 * k, smooth=False)
    a.ball(f(0, -3.8), 0.2 * k, 0.24 * k, FIRE, rim=False)
    for x in (-1.6, 1.7):
        wheel(x, WOOD)
    a.outline()
    return a


def shoggoth(t, style, W, H, X, G, p, reach=0.0, sink=0.0):
    """What the cult brings to a wall. `p` is a phase; `reach` throws its arms forward."""
    a = Stage(W, H, t['rim'], 0.5)
    a.fine = STYLES[style]['fine']
    k = STYLES[style]['k'] * 0.94
    f = Frame(X, G, 0, k)
    u = lambda i, n=1: math.sin(math.tau * (p * n + i * 0.37))
    def arm(i, x, y, n, front):
        s = 0.35 * u(i)
        back = -1 if x < 0 else 1
        if back > 0 and reach:
            pts = [(x, y), (x + 1.0 + reach * 0.8, y - 0.9 + s), (x + 1.7 + reach * 2.2, y - 0.4 - s), (x + 2.0 + reach * 3.0, y + 0.5 + s)]
        else:
            pts = [(x, y), (x + back * 0.8, y - n * 0.6 + s), (x + back * (1.3 + 0.3 * u(i + 2)), y - n + s), (x + back * 0.9, y - n - 0.7 + s), (x + back * (0.4 + 0.3 * u(i + 1)), y - n - 0.6)]
        a.cord(f.all(pts), 0.36 * k, 0.09 * k, SLIME if front else SLIME.dim(0.55))
    for i, (x, y, n) in enumerate(((-1.5, -1.9, 1.7), (-0.4, -3.0, 1.5), (0.9, -2.8, 1.8), (1.6, -1.8, 1.3))):
        arm(i, x, y + sink, n, False)
    h = sink * 0.9
    a.shape(f.all([(-2.5 - sink * 0.4, 0.0), (-2.5, -0.9 + h * 0.3), (-1.9, -2.2 + 0.1 * u(1) + h * 0.7), (-0.9, -3.3 + 0.12 * u(2) + h), (0.3, -3.6 + 0.12 * u(3) + h), (1.4, -2.9 + 0.1 * u(4) + h), (2.1, -1.6 + h * 0.6), (2.6, -0.6), (2.6 + sink * 0.5, 0.0), (0, 0.1)]), SLIME, 1.5 * k)
    low = lambda y, r: min(y, -r * 0.8)
    for i, (x, y, r) in enumerate(((-1.3, -1.7, 0.6), (0.2, -2.5, 0.7), (1.3, -1.3, 0.55), (-0.5, -0.9, 0.6), (0.6, -0.6, 0.4))):
        a.ball(f(x + 0.08 * u(i, 1), low(y + h * 0.7 + 0.08 * u(i + 3), r)), r * k, r * 0.86 * k, SLIME, seam=0.72)
    # A mouth, and more eyes than it needs
    m = 0.26 + 0.10 * u(5) + reach * 0.2
    a.shape(f.all([(0.4, -1.75 + h * 0.6), (1.2, -1.95 + h * 0.6), (1.95, -1.55 + h * 0.6), (1.75, -1.35 + m + h * 0.5), (1.05, -1.40 + m * 1.6 + h * 0.5), (0.5, -1.45 + m + h * 0.5)]), Mat('#050306 #12070c #2a0d14 #45141c'), 0.3 * k, rim=False)
    for i in range(5):
        q = f(0.62 + i * 0.26, -1.82 + abs(i - 1.6) * 0.05 + h * 0.6)
        a.dot(q, BONE.tones[5]); a.dot((q[0], q[1] + 1), BONE.tones[4]) if a.fine else None
    for i, (x, y, r) in enumerate(((0.75, -2.6, 0.30), (-0.45, -2.35, 0.22), (1.65, -2.15, 0.18), (-1.4, -1.5, 0.24), (-0.1, -1.4, 0.17), (0.1, -3.15, 0.16))):
        if (i + int(p * 6)) % 6 == 5:
            continue
        e = f(x, low(y + h * 0.8, r))
        a.ball(e, r * k, r * 0.85 * k, GLOW, seam=0.3, rim=False, need=0.4)
        a.line((e[0] + 0.05 * k, e[1] - r * 0.6 * k), (e[0] + 0.05 * k, e[1] + r * 0.6 * k), INK)
    for i, (x, y, n) in enumerate(((-1.9, -0.8, 1.0), (1.2, -1.0, 0.9), (2.1, -0.7, 0.7))):
        arm(i + 5, x, min(y + h * 0.3, -0.3), n, True)
    a.outline()
    return a


# ── who they are ────────────────────────────────────────────────────────────

def L(**kw):
    kw.setdefault('skinmat', SKIN)
    if 'hair' in kw:
        kw['hairmat'] = HAIR[kw.pop('hair')]
    kw.setdefault('hairmat', HAIR['brown'])
    return kw


LOOKS = {
    'villager_b': L(arm='mattock', head='hat', sleeve=LINEN, chest=WOOL, skirt=0.75, skirtmat=WOOL, legs=LINEN, barearm=True, sash=BLUE, beard=True),
    'spearman_b': L(arm='spear', head='kettle', sleeve=LINEN, chest=MAIL, tabard=True, skirt=0.85, shield='kite', legs=LEATHER),
    'swordsman_b': L(arm='sword', head='great', sleeve=MAIL, chest=MAIL, tabard=True, skirt=0.9, shield='kite', legs=MAIL, plate=STEEL, trim=True, boots=STEEL),
    'archer_b': L(arm='bow', head='hood', hoodmat=MOSS, sleeve=LINEN, chest=LEATHER, skirt=0.6, skirtmat=MOSS, legs=LEATHER, sash=BLUE, build='thin'),
    'horseman_b': L(arm='sword', head='sallet', sleeve=MAIL, chest=MAIL, tabard=True, skirt=0.6, legs=LEATHER, coat=HORSE['bay'], gorget=True),
    'knight_b': L(arm='lance', head='great', sleeve=MAIL, chest=STEEL, plate=STEEL, trim=True, tabard=True, legs=MAIL, coat=HORSE['dark'], barding=True, shield='kite', boots=STEEL, gorget=True),
    'villager_r': L(arm='sickle', head='cult', hoodmat=WOOL, sleeve=WOOL, chest=WOOL, skirt=1.35, skirtmat=WOOL, rags=True, bare=True, skinmat=PALE, build='thin', slump=10, blade=RUST, legs=PALE, barearm=True),
    'spearman_r': L(arm='harpoon', head='kettle', helm=RUST, skinmat=ROT, eyes='glow', sleeve=ROT, chest=ROT, ribs=True, barearm=True, skirt=0.9, skirtmat=WOOL, rags=True, legs=ROT, bare=True, kelp=True, barnacles=True, slump=12, handmat=ROT),
    'swordsman_r': L(arm='kris', head='cult', mask=GOLD, sleeve=ROBE, bell=True, chest=ROBE, skirt=1.8, skinmat=PALE, blade=BONE, chain=True, slump=3),
    'archer_r': L(arm='bow', head='hood', body='bone', hoodmat=PITCH, skinmat=BONE, sleeve=BONE, legs=BONE, bowmat=BONE, skirt=0.75, skirtmat=PITCH, rags=True, quiver=True),
    'horseman_r': L(arm='scythe', head='cult', hoodmat=PITCH, sleeve=PITCH, bell=True, chest=PITCH, skirt=1.0, skirtmat=PITCH, skinmat=BONE, legs=PITCH, boots=PITCH, coat=HORSE['dark'], dead=True, cape=PITCH, rags=True, blade=RUST, handmat=BONE),
    'knight_r': L(arm='lance', head='abyss', helm=BLACKIRON, sleeve=PITCH, chest=BLACKIRON, plate=BLACKIRON, legs=PITCH, skinmat=ROT, coat=HORSE['dark'], barding=True, bardmat=ROBE, shield='kite', shieldmat=BLACKIRON, blade=BLACKIRON, boots=BLACKIRON, gorget=True),
    'ysolde': L(arm='great', head='circlet', hair='pale', long=True, skinmat=PALE, build='woman', sleeve=MAIL, chest=STEEL, plate=STEEL, trim=True, tabard=True, skirt=0.9, legs=MAIL, boots=STEEL, cape=BLUE, twohand=True, flame=FIRE, hero=True, gorget=True),
    'corin': L(arm='lance', head='hair', hair='brown', sleeve=MAIL, chest=STEEL, plate=STEEL, trim=True, tabard=True, legs=MAIL, coat=HORSE['white'], mane=HAIR['grey'], barding=True, cape=BLUE, capelen=2.4, boots=STEEL, hero=True, gorget=True),
    'maud': L(arm='bow', head='hood', hoodmat=MOSS, hair='red', skinmat=PALE, build='woman', sleeve=LINEN, chest=LEATHER, skirt=0.7, skirtmat=MOSS, legs=LEATHER, cape=MOSS, capelen=2.9, rags=True, hero=True, sash=BLUE),
    'drusk': L(arm='cutlass', head='reaver', hair='black', beard=True, build='big', sleeve=LINEN, chest=LEATHER, skirt=1.0, skirtmat=PITCH, legs=PITCH, cape=ROBE, capelen=3.0, barnacles=True, sash=ROBE, hero=True, eyes='glow', skinmat=ROT, barearm=True),
    'varr': L(arm='lance', head='mitre', maw=True, skinmat=ROT, eyes='glow', build='big', sleeve=ROBE, chest=ROBE, bell=True, chain=True, skirt=1.0, legs=PITCH, boots=PITCH, coat=HORSE['dark'], dead=True, barding=True, bardmat=PITCH, plate=None, cape=ROBE, capelen=3.4, rags=True, blade=BONE, handmat=ROT, hero=True, pennon=False),
}
for q in ('great', 'scythe'):
    GUARD.setdefault(q, GUARD['great'])

CELL = {'map': ((72, 62, 32, 57), (92, 74, 42, 69)), 'duel': ((132, 110, 58, 102), (170, 132, 78, 124))}
KEEP = {'map': ('idle', 'walk', 'hit'), 'duel': ('idle', 'walk', 'hit', 'hurt', 'fall')}


def frames(job):
    name, style = job
    if name in ('ram_b', 'ram_r'):
        c = CELL[style][1]
        t = TEAM[name[-1]]
        if name == 'ram_b':
            out = {'idle': [ram(t, style, *c, 0, 0)], 'walk': [ram(t, style, *c, i / 8 * math.pi / 3 * 2, 0.12 * math.sin(i * math.tau / 8)) for i in range(8)],
                   'hit': [ram(t, style, *c, 0, q) for q in (-0.7, -1.1, 0.7, 0.9, 0.5, 0)], 'hurt': [ram(t, style, *c, 0, -0.3)], 'fall': [ram(t, style, *c, 0, 0)]}
        else:
            out = {'idle': [shoggoth(t, style, *c, i / 6) for i in range(6)], 'walk': [shoggoth(t, style, *c, i / 8, 0.12) for i in range(8)],
                   'hit': [shoggoth(t, style, *c, 0.1 + i * 0.1, q) for i, q in enumerate((0.0, 0.0, 0.9, 1.0, 0.6, 0.2))], 'hurt': [shoggoth(t, style, *c, 0.3, 0, 0.5)],
                   'fall': [shoggoth(t, style, *c, 0.4, 0, q) for q in (1.0, 1.7, 2.3)]}
        return name, style, c, {p: out[p] for p in KEEP[style]}
    look = LOOKS[name]
    mounted = 'coat' in look
    t = TEAM['r' if name in ('drusk', 'varr') or name.endswith('_r') else 'b']
    c = CELL[style][mounted]
    poses = (ride_poses if mounted else foot_poses)(look)
    return name, style, c, {p: [(rider if mounted else person)(look, t, style, q, *c) for q in poses[p]] for p in KEEP[style]}


def paint(style, names=None):
    names = names or [*LOOKS, 'ram_b', 'ram_r']
    with Pool() as pool:
        return pool.map(frames, [(n, style) for n in names], chunksize=1)


# ── portraits ───────────────────────────────────────────────────────────────

FACES = {
    'ysolde': dict(LOOKS['ysolde'], fur=HAIR['grey'], iris='#5f8fb0', frown=0.012, scar=True, lip=Mat('#2a1214 #4a2224 #7c4440 #a86058 #c47a6c #e0a090')),
    'corin': dict(LOOKS['corin'], iris='#6a7a48', frown=0.005, mouth=0.012, fur=HAIR['brown']),
    'maud': dict(LOOKS['maud'], iris='#4d8a5a', frown=0.012, mouth=-0.004),
    'tam': dict(LOOKS['villager_b'], iris='#6b5a48', hairmat=HAIR['grey'], old=True, frown=-0.01, mantle=WOOL),
    'drusk': dict(LOOKS['drusk'], fur=HAIR['black'], frown=0.05, old=True),
    'varr': dict(LOOKS['varr'], frown=0.05, old=True),
}


def portrait(name, W=112, H=112):
    look = FACES[name]
    t = TEAM['r' if name in ('drusk', 'varr') else 'b']
    a = Stage(W, H, t['rim'], 0.5)
    a.fine = a.rich = True
    a.old = look.get('old')
    k = 35 if name == 'varr' else 48
    st = dict(k=k, leg=1, torso=1.0, head=1.16, limb=1.3, hand=1.1, fine=True)
    pose = dict(near=(-0.5, 1.8), far=(0.7, 1.8), ang=70, wind=0.1, beat=0.1)
    r = Rig(st, look.get('build', 'man'), W * 0.44, H + 3.18 * k + 1.02 * k, pose)
    look = dict(look, shield=None, flame=None)
    # Close to, a face needs more light in its shadows than a whole body does.
    s = look['skinmat']
    lit = Mat('#000000', s.spec, s.sharp, 0.5 if look.get('hero') or name == 'tam' else 0.34, 0.95)
    lit.tones = s.tones
    look['skinmat'] = lit
    dress(a, r, look, t, pose)
    # A heavy cloak over both shoulders, fastened at the collarbone.
    m, T = look.get('mantle', look.get('cape') or MOSS), r.torso
    fold = lambda X, Y: np.sin((X * 0.9 + (Y - H) * 0.5) * 0.42 + np.sin(Y * 0.12) * 1.1) * 0.13
    if look.get('mantle', True):
        a.shape(T.all([(-0.22, -1.72), (-0.52, -1.72), (-0.98, -1.44), (-1.14, -0.8), (-1.1, -0.2), (-0.5, -0.2), (-0.34, -0.9), (-0.12, -1.42)]), m, 0.3 * k, tex=fold)
        a.shape(T.all([(0.30, -1.70), (0.56, -1.66), (0.90, -1.40), (1.04, -0.7), (1.0, -0.2), (0.62, -0.2), (0.48, -0.9), (0.26, -1.42)]), m.dim(0.75), 0.3 * k, tex=fold)
        if look.get('fur'):
            for i in range(34):
                u = i / 33
                p = curve([(-1.0, -1.35), (-0.55, -1.70), (-0.05, -1.46), (0.42, -1.66), (0.92, -1.36)], False, 9)[int(u * 35)]
                d = (hash2(i, 2) - 0.5) * 0.18
                a.cord(T.all([(p[0], p[1] - 0.05), (p[0] + d, p[1] + 0.10), (p[0] + d * 1.6, p[1] + 0.26 + hash2(i, 4) * 0.08)]), 0.075 * k, 0.02 * k, look['fur'], seam=0.6, rim=False)
        a.ball(T(-0.16, -1.44), 0.085 * k, 0.085 * k, GOLD); a.ball(T(0.28, -1.44), 0.075 * k, 0.075 * k, GOLD)
        a.path([(x, y) for x, y in T.all([(-0.16, -1.44), (0.06, -1.34), (0.28, -1.44)])], GOLD.tones[3], over=True)
    a.outline()
    return a


def deep(W=112, H=112):
    """What Varr prays to."""
    a = Stage(W, H, RIM['r'], 0.35)
    a.fine = a.rich = True
    k = 44
    f = Frame(W * 0.5, H * 0.60, 0, k)
    m = SLIME.dim(0.52)
    for s in (-1, 1):
        a.shape(f.all([(s * 0.6, 1.4), (s * 1.0, 0.3), (s * 1.75, -0.35), (s * 1.5, 0.5), (s * 1.8, 1.4)]), SLIME.dim(0.32), 0.5 * k)
    a.shape(f.all([(0, -1.32), (0.5, -1.2), (0.78, -0.72), (0.66, -0.25), (0.5, 0.2), (0, 0.4), (-0.5, 0.2), (-0.66, -0.25), (-0.78, -0.72), (-0.5, -1.2)]), m, 0.8 * k)
    for s in (-1, 1):
        a.shape(f.all([(s * 0.15, -0.26), (s * 0.34, -0.44), (s * 0.56, -0.47), (s * 0.42, -0.25)]), GLOW, 0.1 * k, seam=0.2, rim=False)
        a.line(f(s * 0.36, -0.43), f(s * 0.36, -0.26), INK)
        a.cord(f.all([(s * 0.03, -0.20), (s * 0.20, -0.42), (s * 0.48, -0.60), (s * 0.74, -0.62)]), 0.11 * k, 0.05 * k, m, seam=0.4)
        a.cord(f.all([(s * 0.05, -0.62), (s * 0.18, -0.92), (s * 0.30, -1.22)]), 0.07 * k, 0.03 * k, m, seam=0.55)
        for y, x in ((-0.72, 0.36), (-0.80, 0.55)):
            a.ball(f(s * x, y), 0.055 * k, 0.045 * k, GLOW, seam=0.3, rim=False)
    for i in range(9):
        x = -0.52 + i * 0.13
        z = 0.22 * math.sin(i * 2.1)
        a.cord(f.all([(x, -0.12 + abs(x) * 0.1), (x * 1.3 + z * 0.4, 0.42), (x * 1.5 - z, 0.86 + hash2(i, 3) * 0.2), (x * 1.9 + z, 1.4)]), 0.125 * k, 0.045 * k, m if i % 2 else SLIME.dim(0.68), seam=0.35)
    a.outline()
    return a


def add(atlas, style='map'):
    for name, _, c, sheets in paint(style):
        for pose, fr in sheets.items():
            atlas.add(f'{name}_{pose}', fr, c[2], c[3])
    if style == 'map':
        for name in FACES:
            atlas.add(f'face_{name}', portrait(name))
        atlas.add('face_deep', deep())


if __name__ == '__main__':
    import sys
    from PIL import Image
    out, style, scale, names = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
    rows = []
    for n in names:
        n, _, pick = n.partition(':')
        _, _, c, sh = frames((n, style))
        fr = [f for p, fs in sh.items() if not pick or p in pick.split('+') for f in fs]
        rows.append(np.concatenate([f.px for f in fr], 1))
    w = max(r.shape[1] for r in rows)
    im = Image.new('RGBA', (w, sum(r.shape[0] for r in rows)), '#39423f')
    y = 0
    for r in rows:
        im.alpha_composite(Image.fromarray(r), (0, y)); y += r.shape[0]
    im.resize((im.width * scale, im.height * scale), 0).convert('RGB').save(out)
