"""A small pixel-art renderer: hard-edged shaded solids, palette ramps, dithering, outlines.

Nothing is antialiased. A solid gets a normal at each pixel, the light picks a tone from a short
colour ramp, and an ordered dither breaks up the bands on large surfaces.
"""
import math
import numpy as np
from PIL import Image

LIGHT = np.array([0.30, -0.78, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(text):
    """Dark to light."""
    return [rgb(c) for c in text.split()]


def hash2(x, y, k=0):
    """Repeatable noise in 0..1; x and y may be arrays."""
    v = np.sin(np.asarray(x) * 127.1 + np.asarray(y) * 311.7 + k * 74.7) * 43758.5453
    return v - np.floor(v)


class Art:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = np.zeros((h, w, 4), np.uint8)
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)
        self.dither = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]

    # ── raw pixels ──
    def put(self, mask, color, alpha=255):
        self.px[mask] = (*color, alpha)

    def rect(self, x, y, w, h, color, alpha=255):
        x, y = int(x), int(y)
        self.px[max(y, 0):max(y + int(h), 0), max(x, 0):max(x + int(w), 0)] = (*color, alpha)

    def dot(self, x, y, color, alpha=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y, x] = (*color, alpha)

    def line(self, x0, y0, x1, y1, color, alpha=255):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            self.dot(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, color, alpha)

    def tone(self, mask, value, colors, dither=0.0):
        """Fill `mask` from a ramp by `value` in 0..1."""
        n = len(colors)
        idx = np.clip(np.floor((value + self.dither * dither) * n), 0, n - 1).astype(int)
        table = np.array([(*c, 255) for c in colors], np.uint8)
        self.px[mask] = table[idx[mask]]

    # ── shaded solids ──
    def seam(self, mask, color):
        """Where a new part overlaps older ones, a dark line keeps them apart."""
        m = np.zeros((self.h + 2, self.w + 2), bool)
        m[1:-1, 1:-1] = mask
        near = m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]
        self.px[near & ~mask & (self.px[..., 3] > 0)] = (*color, 255)

    def limb(self, x0, y0, x1, y1, r0, r1, colors, seam=True, dither=0.0, bias=0.0):
        """A capsule whose radius runs from r0 to r1."""
        dx, dy = x1 - x0, y1 - y0
        ll = dx * dx + dy * dy
        t = np.clip(((self.xx - x0) * dx + (self.yy - y0) * dy) / ll, 0, 1) if ll else np.zeros_like(self.xx)
        r = r0 + (r1 - r0) * t
        ox, oy = self.xx - (x0 + dx * t), self.yy - (y0 + dy * t)
        d = np.hypot(ox, oy)
        mask = d <= r
        rr = np.maximum(r, 0.6)
        nz = np.sqrt(np.clip(1 - (d / rr) ** 2, 0, 1))
        lit = (ox / rr * LIGHT[0] + oy / rr * LIGHT[1] + nz * LIGHT[2]) * 0.55 + 0.46 + bias
        if seam:
            self.seam(mask, colors[0])
        self.tone(mask, lit, colors[1:], dither)
        return mask

    def ball(self, x, y, rx, ry, colors, seam=True, dither=0.0, bias=0.0):
        nx, ny = (self.xx - x) / rx, (self.yy - y) / ry
        d = np.hypot(nx, ny)
        mask = d <= 1
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        lit = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) * 0.55 + 0.46 + bias
        if seam:
            self.seam(mask, colors[0])
        self.tone(mask, lit, colors[1:], dither)
        return mask

    def outline(self, color):
        a = np.zeros((self.h + 2, self.w + 2), bool)
        a[1:-1, 1:-1] = self.px[..., 3] > 0
        near = a[:-2, 1:-1] | a[2:, 1:-1] | a[1:-1, :-2] | a[1:-1, 2:]
        self.put(near & ~a[1:-1, 1:-1], color)


def knee(x0, y0, x1, y1, a, b, bend):
    """The middle joint of a two-part limb."""
    dx, dy = x1 - x0, y1 - y0
    d = min(max(math.hypot(dx, dy), 0.01), a + b - 0.01)
    base = math.atan2(dy, dx)
    c = max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d)))
    ang = base + bend * math.acos(c)
    return x0 + a * math.cos(ang), y0 + a * math.sin(ang)


class Atlas:
    """Sprites as rows of frames, packed into one PNG with a JSON index."""

    def __init__(self, width=1024, gap=0):
        self.width, self.gap, self.items = width, gap, []

    def add(self, name, frames, ax=0, ay=0):
        frames = frames if isinstance(frames, list) else [frames]
        self.items.append((name, frames, ax, ay))

    def pack_tight(self):
        """Each frame cut to what is drawn: its place is [x, y, w, h, left, top]."""
        cells = []
        for name, frames, _, _ in self.items:
            for i, f in enumerate(frames):
                ys, xs = np.nonzero(f.px[..., 3])
                cells.append((name, i, xs.min(), ys.min(), f.px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
        cells.sort(key=lambda c: (-c[4].shape[0], c[0], c[1]))
        x = y = row = 0
        where = {}
        for name, i, l, t, p in cells:
            h, w = p.shape[:2]
            if x + w > self.width:
                x, y, row = 0, y + row, 0
            where[name, i] = [x, y, w, h, int(l), int(t)]
            x, row = x + w, max(row, h)
        sheet = np.zeros((y + row, self.width, 4), np.uint8)
        for name, i, _, _, p in cells:
            x, y, w, h = where[name, i][:4]
            sheet[y:y + h, x:x + w] = p
        index = {name: {'w': fr[0].w, 'h': fr[0].h, 'ax': ax, 'ay': ay, 'at': [where[name, i] for i in range(len(fr))]} for name, fr, ax, ay in self.items}
        return Image.fromarray(sheet), index

    def pack(self):
        cells = [(f.h, f.w, name, i, f) for name, frames, _, _ in self.items for i, f in enumerate(frames)]
        cells.sort(key=lambda c: (-c[0], c[2], c[3]))
        x = y = row = 0
        where = {}
        for h, w, name, i, f in cells:
            if x + w > self.width:
                x, y, row = 0, y + row, 0
            where[name, i] = (x, y, f)
            x, row = x + w + self.gap, max(row, h + self.gap)
        sheet = np.zeros((y + row, self.width, 4), np.uint8)
        for (x, y, f) in where.values():
            sheet[y:y + f.h, x:x + f.w] = f.px
        index = {name: {'w': fr[0].w, 'h': fr[0].h, 'ax': ax, 'ay': ay,
                        'at': [list(where[name, i][:2]) for i in range(len(fr))]}
                 for name, fr, ax, ay in self.items}
        return Image.fromarray(sheet), index
