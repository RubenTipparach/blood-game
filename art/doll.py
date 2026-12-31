"""A paper doll, painted as pixels.

The method is the cut-out character kit from RubenTipparach/high-frontier-fan-game: a person is drawn
once, at rest, as rigid parts with one bone each. Limbs are capsules whose round ends sit on the
joints with the same radius on both sides, so no pose opens a seam. Posing only turns bones. Heads,
hands, hats and weapons are swaps, and what covers what is part of the rig.

Two things differ here. The view is three-quarter, facing right, because soldiers face each other.
And parts are not flat vectors: each is lit as a solid, then settled onto whole pixels of a short
colour ramp, so one doll gives clean pixel art at any size.

Units: one head = 1, y down. Bones hang straight down at rest; positive degrees turn clockwise.
"""
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from px import ramp, rgb, hash2, knee, BAYER

S = 4                                       # samples along each side of a pixel
KEY = np.array([0.42, -0.72, 0.55]); KEY /= np.linalg.norm(KEY)
HALF = KEY + np.array([0, 0, 1.0]); HALF /= np.linalg.norm(HALF)
INK = rgb('#07070c')


class Mat:
    """A material: tones from dark to light, and how it takes the light."""

    def __init__(self, tones, spec=0.0, sharp=14, amb=0.16, gain=1.0, grain=0.0, glow=False):
        self.tones, self.spec, self.sharp, self.amb, self.gain, self.grain, self.glow = ramp(tones), spec, sharp, amb, gain, grain, glow

    def dim(self, by=0.62):
        m = Mat('#000000', self.spec * 0.4, self.sharp, self.amb, self.gain, self.grain, self.glow)
        m.tones = [tuple(int(c * by) for c in t) for t in self.tones]
        return m


class Frame:
    """A bone's own axes: rest coordinates in, canvas pixels out."""

    def __init__(self, x, y, deg, k):
        r = math.radians(deg)
        self.x, self.y, self.deg, self.k, self.c, self.s = x, y, deg, k, math.cos(r), math.sin(r)

    def __call__(self, x, y):
        return self.x + (x * self.c - y * self.s) * self.k, self.y + (x * self.s + y * self.c) * self.k

    def all(self, pts):
        return [self(*p) for p in pts]

    def at(self, x, y, deg=0, k=1.0):
        px, py = self(x, y)
        return Frame(px, py, self.deg + deg, self.k * k)


def curve(pts, closed=True, n=6):
    """Catmull-Rom through the points."""
    m, out = len(pts), []
    for i in range(m if closed else m - 1):
        p = [pts[(i + j) % m] if closed else pts[min(max(i + j, 0), m - 1)] for j in (-1, 0, 1, 2)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * t + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t
                                    + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * t ** 3) for a in (0, 1)))
    return out if closed else out + [tuple(pts[-1])]


class Stage:
    """The canvas parts are laid on, back to front."""

    def __init__(self, w, h, rim=(120, 150, 200), rim_mix=0.5):
        self.w, self.h, self.rim, self.rim_mix = w, h, np.array(rim), rim_mix
        self.px = np.zeros((h, w, 4), np.uint8)
        self.group = np.zeros((h, w), int)
        self.dither = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
        self.next = 1
        self.fine = self.rich = False
        self.trails = []

    def box(self, xs, ys, pad=1):
        x0, x1 = max(0, math.floor(min(xs)) - pad), min(self.w, math.ceil(max(xs)) + pad)
        y0, y1 = max(0, math.floor(min(ys)) - pad), min(self.h, math.ceil(max(ys)) + pad)
        return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None

    def grid(self, b):
        x0, y0, x1, y1 = b
        return np.meshgrid(x0 + (np.arange((x1 - x0) * S) + 0.5) / S, y0 + (np.arange((y1 - y0) * S) + 0.5) / S)

    def lay(self, b, mask, nx, ny, nz, mat, tex=None, group=None, seam=0.42, need=0.5, rim=True, bias=0.0):
        """Settle a lit, finely sampled part onto pixels."""
        if b is None or not mask.any():
            return
        x0, y0, x1, y1 = b
        w, h = x1 - x0, y1 - y0
        cell = lambda v: (v * mask).reshape(h, S, w, S).sum((1, 3))
        n = cell(np.ones_like(nx))
        on = n >= need * S * S
        n = np.maximum(n, 1)
        if mat.glow:
            lit = np.clip(nz, 0, 1)
        else:
            lit = mat.amb + (1 - mat.amb) * np.clip(nx * KEY[0] + ny * KEY[1] + nz * KEY[2], 0, 1) * mat.gain
            if mat.spec:
                lit = lit + mat.spec * np.clip(nx * HALF[0] + ny * HALF[1] + nz * HALF[2], 0, 1) ** mat.sharp
        if tex is not None:
            lit = lit + tex
        lit = cell(lit) / n + bias + self.dither[y0:y1, x0:x1] * mat.grain
        tones = np.array(mat.tones, float)
        if self.rich:                          # portraits blend each ramp into more steps
            at = np.linspace(0, len(tones) - 1, len(tones) + 3)
            tones = np.stack([np.interp(at, range(len(tones)), tones[:, c]) for c in range(3)], 1)
            lit = lit + self.dither[y0:y1, x0:x1] * 0.03
        k = len(tones)
        color = tones[np.clip(np.floor(lit * k), 0, k - 1).astype(int)].astype(float)
        if rim and not mat.glow:
            edge = cell((-nx * 0.95 - ny * 0.25 - nz * 0.45)) / n
            r = (edge > 0.42)[..., None]
            color = np.where(r, color * (1 - self.rim_mix) + self.rim * self.rim_mix, color)
        gid = group
        if gid is None:
            gid = self.next; self.next += 1
        # A new part throws a thin shadow on the older parts beside it.
        if seam < 1:
            big = np.zeros((self.h + 2, self.w + 2), bool)
            big[y0 + 1:y1 + 1, x0 + 1:x1 + 1] = on
            near = (big[:-2, 1:-1] | big[2:, 1:-1] | big[1:-1, :-2] | big[1:-1, 2:]) & ~big[1:-1, 1:-1]
            near &= (self.px[..., 3] > 0) & (self.group != gid)
            self.px[near, :3] = (self.px[near, :3] * seam).astype(np.uint8)
        part = self.px[y0:y1, x0:x1]
        part[on] = np.concatenate([np.clip(color, 0, 255), np.full((h, w, 1), 255.0)], 2).astype(np.uint8)[on]
        self.group[y0:y1, x0:x1][on] = gid

    # ── parts ──
    def capsule(self, p, q, r0, r1, mat, **kw):
        b = self.box((p[0] - r0, p[0] + r0, q[0] - r1, q[0] + r1), (p[1] - r0, p[1] + r0, q[1] - r1, q[1] + r1))
        if b is None:
            return
        X, Y = self.grid(b)
        dx, dy = q[0] - p[0], q[1] - p[1]
        ll = dx * dx + dy * dy
        t = np.clip(((X - p[0]) * dx + (Y - p[1]) * dy) / ll, 0, 1) if ll > 1e-9 else np.zeros_like(X)
        r = np.maximum(r0 + (r1 - r0) * t, 0.05)
        ox, oy = (X - p[0] - dx * t) / r, (Y - p[1] - dy * t) / r
        d = np.hypot(ox, oy)
        self.lay(b, d <= 1, ox, oy, np.sqrt(np.clip(1 - d * d, 0, 1)), mat, **kw)

    def ball(self, p, rx, ry, mat, deg=0, **kw):
        m = max(rx, ry)
        b = self.box((p[0] - m, p[0] + m), (p[1] - m, p[1] + m))
        if b is None:
            return
        X, Y = self.grid(b)
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        u, v = ((X - p[0]) * c + (Y - p[1]) * s) / rx, (-(X - p[0]) * s + (Y - p[1]) * c) / ry
        d = np.hypot(u, v)
        self.lay(b, d <= 1, u * c - v * s, u * s + v * c, np.sqrt(np.clip(1 - d * d, 0, 1)), mat, **kw)

    def cord(self, pts, r0, r1, mat, smooth=True, **kw):
        """A tapering strand: a tentacle, a lock of hair, the limb of a bow."""
        pts = curve(pts, False, 5) if smooth else pts
        m = max(r0, r1)
        b = self.box([p[0] - m for p in pts] + [p[0] + m for p in pts], [p[1] - m for p in pts] + [p[1] + m for p in pts])
        if b is None:
            return
        X, Y = self.grid(b)
        best, ox, oy = np.full(X.shape, 9.0), np.zeros(X.shape), np.zeros(X.shape)
        n = len(pts) - 1
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            dx, dy = bx - ax, by - ay
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            r = np.maximum(r0 + (r1 - r0) * (i + t) / n, 0.05)
            u, v = (X - ax - dx * t) / r, (Y - ay - dy * t) / r
            d = np.hypot(u, v)
            m = d < best
            best, ox, oy = np.where(m, d, best), np.where(m, u, ox), np.where(m, v, oy)
        self.lay(b, best <= 1, ox, oy, np.sqrt(np.clip(1 - best ** 2, 0, 1)), mat, **kw)

    def shape(self, pts, mat, bulge=3.0, smooth=True, holes=(), tex=None, **kw):
        """Any outline, puffed up like a cushion so that it takes the light. `tex(X, Y)` adds to it."""
        pts = curve(pts) if smooth else pts
        b = self.box([p[0] for p in pts], [p[1] for p in pts])
        if b is None:
            return
        x0, y0, x1, y1 = b
        im = Image.new('1', ((x1 - x0) * S, (y1 - y0) * S))
        d = ImageDraw.Draw(im)
        put = lambda ps, v: d.polygon([((x - x0) * S - 0.5, (y - y0) * S - 0.5) for x, y in ps], fill=v)
        put(pts, 1)
        for h in holes:
            put(h, 0)
        mask = np.array(im)
        X, Y = self.grid(b)
        deep = ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1] / S
        t = np.clip(deep / bulge, 0, 1)
        z = ndimage.gaussian_filter(bulge * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)), S * min(bulge, 6) * 0.22)
        gy, gx = np.gradient(z, 1 / S)
        n = np.sqrt(gx * gx + gy * gy + 1)
        self.lay(b, mask, -gx / n, -gy / n, 1 / n, mat, tex=None if tex is None else tex(X, Y), **kw)

    # ── single pixels ──
    def dot(self, p, color, a=255):
        x, y = math.floor(p[0]), math.floor(p[1])
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y, x] = (*color, a)

    def line(self, p, q, color, over=False):
        n = max(1, int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) * 1.01))
        for i in range(n + 1):
            x, y = math.floor(p[0] + (q[0] - p[0]) * i / n), math.floor(p[1] + (q[1] - p[1]) * i / n)
            if 0 <= x < self.w and 0 <= y < self.h and (not over or self.px[y, x, 3]):
                self.px[y, x] = (*color, 255)

    def path(self, pts, color, smooth=True, **kw):
        pts = curve(pts, False) if smooth else pts
        for p, q in zip(pts, pts[1:]):
            self.line(p, q, color, **kw)

    def outline(self, color=INK):
        a = np.zeros((self.h + 2, self.w + 2), bool)
        a[1:-1, 1:-1] = self.px[..., 3] > 0
        near = (a[:-2, 1:-1] | a[2:, 1:-1] | a[1:-1, :-2] | a[1:-1, 2:]) & ~a[1:-1, 1:-1]
        self.px[near] = (*color, 255)

    def trail(self, pts, tones):
        """The arc a blade leaves in the air, thinning to nothing: over the empty pixels only."""
        a, b = pts
        X, Y = np.meshgrid(np.arange(self.w) + 0.5, np.arange(self.h) + 0.5)
        n = len(a) - 1
        for i in range(n):
            quad = [a[i], a[i + 1], b[i + 1], b[i]]
            im = Image.new('1', (self.w, self.h))
            ImageDraw.Draw(im).polygon(quad, fill=1)
            u = (i + 1) / n
            on = np.array(im) & (self.px[..., 3] == 0) & (self.dither + 0.5 < u * 1.5)
            self.px[on] = (*tones[min(len(tones) - 1, int(u * len(tones)))], 255)


# ── the skeleton ────────────────────────────────────────────────────────────

# `map` is the same doll pushed toward a bigger head and shorter legs, which is what survives at
# forty pixels; `duel` keeps its natural six heads.
STYLES = {
    'duel': dict(k=12.2, leg=0.97, torso=1.0, head=1.12, limb=1.26, hand=1.16, fine=True),
    'map': dict(k=6.9, leg=0.78, torso=0.92, head=1.5, limb=1.36, hand=1.35, fine=False),
}
BUILD = {
    'man': dict(sh=0.50, w=0.42, hip=0.39, r=1.0), 'big': dict(sh=0.62, w=0.55, hip=0.48, r=1.22),
    'woman': dict(sh=0.42, w=0.31, hip=0.38, r=0.88), 'thin': dict(sh=0.42, w=0.27, hip=0.27, r=0.72),
}
THIGH, SHIN, UPPER, FORE = 1.45, 1.42, 0.98, 0.92


class Rig:
    """Where every joint is for one pose. Hands and feet are given; elbows and knees follow."""

    def __init__(self, st, build, x, ground, pose, seat=None):
        k, leg, tor = st['k'], st['leg'], st['torso']
        self.k, self.st, self.b = k, st, BUILD[build]
        b = self.b
        hx, hy = pose.get('hip', (0, 0))
        if seat is None:
            self.pelvis = (x + hx * k, ground - ((THIGH + SHIN) * leg * 0.997 + 0.2 - hy) * k)
        else:
            self.pelvis = (seat[0] + hx * k, seat[1] + hy * k)
        self.torso = Frame(*self.pelvis, pose.get('lean', 0), k * tor)
        self.root = Frame(*self.pelvis, 0, k)
        self.head = Frame(*self.torso(0.06, -1.88), pose.get('lean', 0) * 0.4 + pose.get('nod', 0), k * st['head'])
        chest = self.torso(0, -1.5)
        self.arms, self.legs = [], []
        for i, side in enumerate(('near', 'far')):
            sx = -b['sh'] if side == 'near' else b['sh'] * 0.82
            s = self.torso(sx, -1.5)
            tx, ty = pose.get(side, (0.2, 1.5))
            target = (chest[0] + tx * k * tor, chest[1] + ty * k * tor)
            e = knee(*s, *target, UPPER * k * tor, FORE * k * tor, pose.get('bend', (1, 1))[i])
            d = math.hypot(target[0] - e[0], target[1] - e[1]) or 1
            w = (e[0] + (target[0] - e[0]) / d * FORE * k * tor, e[1] + (target[1] - e[1]) / d * FORE * k * tor)
            self.arms.append((s, e, w))
            h = self.root(-0.17 if side == 'near' else 0.17, 0.04)
            if seat is None:
                fx, lift, toe = pose.get('feet', ((-0.50, 0, 0), (0.52, 0, 0)))[i]
                f = (x + fx * k * (0.5 + leg / 2), ground - (0.2 + lift) * k)
            else:
                fx, fy, toe = pose.get('feet', ((0.62, 1.85, 8), (0.8, 1.75, 8)))[i]
                f = (self.pelvis[0] + fx * k, self.pelvis[1] + fy * k * (0.6 + leg * 0.4))
            n = knee(*h, *f, THIGH * k * leg, SHIN * k * leg, -1)
            self.legs.append((h, n, f, toe))


def bone(st, p, q, r0, r1, mat, group, **kw):
    st.capsule(p, q, r0, r1, mat, group=group, **kw)
