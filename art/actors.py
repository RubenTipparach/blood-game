"""The salvager, the crew, and the things that watch."""
import math
import numpy as np
from px import Art, ramp, rgb, knee, hash2

SUIT = {
    's': dict(suit=ramp('#2a2f3d #59606e #8b9296 #c3c3b4 #f0ead2'), trim=ramp('#4a2016 #8c3b1c #d0652a #f39a45 #ffd08a'),
              dark=ramp('#12161f #242b38 #37424f #536270 #7d8f96'), pack=ramp('#1b222e #36424f #53646c #7c8f90 #aebcb2'),
              glass=ramp('#0b1a26 #123448 #1d6078 #46a9b8 #b8f4ee'), ink=rgb('#0a0d15')),
    'r': dict(suit=ramp('#33131a #6b2f2b #a55a3d #dc9a5e #ffe0a0'), trim=ramp('#3b0d12 #7a1d1a #bb3b22 #ea7434 #ffc070'),
              dark=ramp('#14060c #2a0d13 #45191b #6b2c24 #9a4a30'), pack=ramp('#200a10 #431a1c #6f2f28 #a05038 #cf8450'),
              glass=ramp('#2a0d08 #6b2609 #c2600f #ffb02e #fff3b8'), ink=rgb('#0d0308')),
}
FW, FH, FX, FY = 48, 52, 24, 47   # frame size, and the point between the feet


def salvager(p, hip=(0, -12), lean=0.0, feet=((-3, 0), (3, 0)), hands=((-1, -13), (6, -12)),
             head=(0, 0), toes=(0, 0), squash=0.0, glint=0, lamp=True):
    a = Art(FW, FH)
    hx, hy = FX + hip[0], FY + hip[1]
    sx, sy = hx + lean * 7, hy - 8 + squash            # shoulders
    nx, ny = sx + lean * 3 + head[0], sy - 9 + squash * 0.5 + head[1]

    def leg(i, dx, ramp_, boot):
        fx, fy = FX + feet[i][0] + dx, FY + feet[i][1] - 4
        kx, ky = knee(hx + dx, hy, fx, fy, 5.0, 5.0, -1)
        a.limb(hx + dx, hy, kx, ky, 3.4, 3.0, ramp_)
        a.limb(kx, ky, fx, fy, 3.0, 2.6, ramp_)
        t = toes[i]
        a.limb(fx - 0.5, fy + 2, fx + 3.2 * math.cos(t), fy + 2 + 3.2 * math.sin(t), 2.4, 2.0, boot)
        # Sole
        for k in range(-2, 6):
            a.dot(fx + k * math.cos(t), fy + 4 + k * math.sin(t), p['ink'])

    def arm(i, dx, ramp_, front):
        x, y = FX + hands[i][0], FY + hands[i][1]
        ex, ey = knee(sx + dx, sy + 1, x, y, 5.0, 5.0, 1)
        a.limb(sx + dx, sy + 1, ex, ey, 3.0, 2.6, ramp_)
        a.limb(ex, ey, x, y, 2.6, 2.2, ramp_)
        a.ball(x, y, 2.7, 2.7, p['dark'] if not front else p['trim'])

    far = [p['suit'][0]] + p['suit'][:4]
    arm(0, 1.5, far, False)
    leg(0, 1, far, p['dark'])
    # Life support, with a strap light and two tanks
    a.limb(sx - 8, sy - 1, hx - 8, hy - 3, 4.6, 4.2, p['pack'])
    a.rect(sx - 11, sy + 2, 6, 1, p['pack'][0])
    a.rect(sx - 10, sy + 4, 2, 2, p['trim'][3])
    # Torso, hips, belt
    a.limb(sx, sy + 1, hx, hy - 1, 6.2, 5.0, p['suit'])
    belt = (np.abs(a.yy - (hy - 1)) < 1) & (np.abs(a.xx - hx) < 5.4)
    a.put(belt, p['dark'][2])
    a.rect(hx + 1, hy - 2, 2, 2, p['trim'][3])
    leg(1, -1, p['suit'], p['dark'])
    a.rect(FX + (hip[0] + feet[1][0]) / 2 - 1, hy + 4, 3, 2, p['trim'][2])
    # Chest panel
    cx, cy = sx + 1 + lean * 2, sy + 1
    a.rect(cx, cy, 5, 4, p['dark'][1])
    a.rect(cx, cy, 5, 1, p['dark'][3])
    a.dot(cx + 1, cy + 2, p['glass'][3 if glint != 2 else 4])
    a.dot(cx + 3, cy + 2, p['trim'][3 if glint != 1 else 4])
    # Collar and helmet
    a.limb(sx - 3, sy - 3, sx + 4, sy - 3, 2.0, 2.0, p['dark'])
    a.ball(nx, ny, 8.6, 8.2, p['suit'])
    a.limb(nx - 7, ny + 1, nx - 7, ny + 2, 2.2, 2.2, p['trim'])
    glass = a.ball(nx + 3.0, ny + 0.4, 5.9, 5.2, p['glass'], bias=-0.16)
    a.put(glass & (np.abs(a.xx - (nx - 0.5)) < 1) & (np.abs(a.yy - (ny - 1.5)) < 2), p['glass'][4])
    a.dot(nx + 2 + glint, ny - 3, p['glass'][4])
    a.dot(nx + 6, ny + 2, p['glass'][3])
    if lamp:
        a.rect(nx + 1, ny - 9, 4, 2, p['trim'][2])
        a.rect(nx + 4, ny - 9, 2, 2, p['glass'][4])
    arm(1, -1.5, p['suit'], True)
    a.outline(p['ink'])
    return a


def run_foot(t):
    t %= 1
    if t < 0.5:
        return 8 - 32 * t, 0, 0
    u = (t - 0.5) * 2
    x = -8 + 16 * (u * u * (3 - 2 * u))
    return x, -8 * math.sin(math.pi * u) ** 0.8, (0.9 * (1 - u) - 0.35 * u) if u > 0.02 else 0.4


def salvager_sheets(p):
    out = {}
    tau = math.tau
    out['idle'] = []
    for i in range(8):
        b = 0.5 - 0.5 * math.cos(tau * i / 8)
        out['idle'].append(salvager(p, hip=(0, -12 + round(b)), hands=((-1 + b, -13 + b), (5, -12 + b * 1.4)),
                                    head=(0, round(b) * 0.0), glint=[0, 0, 0, 1, 2, 0, 0, 0][i]))
    out['run'] = []
    for i in range(8):
        t = i / 8
        f0, f1 = run_foot(t + 0.5), run_foot(t)
        bob = -1.6 * abs(math.sin(tau * t))
        s = math.sin(tau * t + 0.6)
        out['run'].append(salvager(p, hip=(1, -11.5 + bob), lean=0.38, feet=(f0[:2], f1[:2]), toes=(f0[2], f1[2]),
                                   hands=((2 + 8 * s, -14 - 2.5 * abs(s)), (2 - 8 * s, -14 - 2.5 * abs(s)))))
    out['push'] = []
    for i in range(8):
        t = i / 8
        f0, f1 = run_foot(t + 0.5), run_foot(t)
        f0, f1 = (f0[0] * 0.75 - 4, f0[1] * 0.5, f0[2]), (f1[0] * 0.75 - 4, f1[1] * 0.5, f1[2])
        out['push'].append(salvager(p, hip=(-4, -10.5 - 0.8 * abs(math.sin(tau * t))), lean=0.75, feet=(f0[:2], f1[:2]),
                                    toes=(f0[2], f1[2]), hands=((8, -15), (9, -12)), head=(-1, 1)))
    out['jump'] = [
        salvager(p, hip=(0, -13), lean=0.15, feet=((-4, 1), (3, -2)), toes=(1.0, 0.5), hands=((-6, -18), (8, -20))),
        salvager(p, hip=(0, -14), lean=0.1, feet=((-5, -2), (4, -5)), toes=(0.9, 0.3), hands=((-7, -17), (9, -19))),
    ]
    out['fall'] = [
        salvager(p, hip=(0, -13), lean=-0.05, feet=((-5, -4), (5, -3)), toes=(0.3, -0.2), hands=((-8, -22), (9, -22)), head=(0, 1)),
        salvager(p, hip=(0, -13), lean=-0.05, feet=((-5, -3), (5, -4)), toes=(0.4, -0.3), hands=((-9, -20), (10, -20)), head=(0, 1)),
    ]
    out['land'] = [
        salvager(p, hip=(0, -7), lean=0.3, feet=((-6, 0), (6, 0)), hands=((-7, -8), (9, -7)), squash=2, head=(1, 2)),
        salvager(p, hip=(0, -9), lean=0.2, feet=((-5, 0), (5, 0)), hands=((-5, -10), (8, -9)), squash=1, head=(0, 1)),
        salvager(p, hip=(0, -11), lean=0.05, feet=((-3, 0), (4, 0)), hands=((-2, -12), (6, -11))),
    ]
    # Unmade from the feet up, into drifting motes.
    out['die'] = []
    for i in range(10):
        k = i / 9
        base = salvager(p, hip=(0, -13), lean=-0.45, feet=((-4, -3), (6, -5)), toes=(0.3, -0.5),
                        hands=((-9, -22), (7, -24)), head=(-1, 1))
        d = Art(FW, FH)
        for y, x in zip(*np.nonzero(base.px[..., 3])):
            n = hash2(x, y, 5)
            gone = k * 1.7 - (FH - y) / FH * 0.6 - n * 0.35
            if gone < 0:
                d.px[y, x] = base.px[y, x]
            elif gone < 0.45 and n > 0.45:
                hot = [p['glass'][4], p['trim'][4], p['trim'][3], p['trim'][1]][min(3, int(gone * 9))]
                d.dot(x + math.sin(n * 40 + gone * 8) * gone * 12, y - gone * 34, hot)
        out['die'].append(d)
    return out


# ── the crew ───────────────────────────────────────────────────────────────
ROBE = ramp('#0e0408 #1f0a10 #3a1217 #5c1d1c #8a3423')


def chorister(i, n=8):
    """A robed singer on their knees, swaying, arms lifted on the long notes."""
    a = Art(44, 56)
    t = math.tau * i / n
    sway, lift = math.sin(t) * 1.8, 0.5 - 0.5 * math.cos(t)
    x, floor = 20, 55
    a.limb(x - 6, floor - 3, x + 7, floor - 3, 5, 4.5, ROBE, dither=0.4)
    a.limb(x + sway, floor - 27, x - 1, floor - 6, 5.5, 9.5, ROBE, dither=0.5)
    for k in (-5, -1, 4):                                   # folds
        a.line(x + sway * 0.6 + k * 0.6, floor - 22, x + k * 1.5, floor - 2, ROBE[1])
    hx, hy = x + 1.5 + sway * 1.5, floor - 35 - lift
    ax, ay = x + 13 + sway, floor - 33 - lift * 9
    a.limb(x + 2 + sway, floor - 26, x + 9 + sway, floor - 25 - lift * 4, 3.6, 3.4, ROBE)
    a.limb(x + 9 + sway, floor - 25 - lift * 4, ax, ay, 3.4, 4.2, ROBE)
    a.limb(ax + 1, ay - 3, ax + 2, ay - 6, 1.4, 0.8, ramp('#2a0f10 #7a4632 #b87a50 #e0b07a'))
    a.ball(hx, hy, 6.6, 7.4, ROBE, dither=0.4)
    a.limb(hx - 4, hy - 4, hx - 7, hy - 5, 3, 1.2, ROBE)     # hood's point
    a.put(np.hypot((a.xx - hx - 2.6) / 3.6, (a.yy - hy - 1) / 4.6) <= 1, rgb('#080205'))
    a.dot(hx + 3, hy, rgb('#ffb54a'))
    a.dot(hx + 5, hy, rgb('#ffb54a'))
    if lift > 0.4:                                           # an open mouth
        a.rect(hx + 3, hy + 3, 2, 2, rgb('#7a1d1a'))
    a.outline(rgb('#0a0306'))
    return a


def husk():
    """The same person, nine years later: an empty suit where they knelt."""
    a = Art(44, 56)
    c = ramp('#0d141a #1c272e #2d3c43 #46585c #6c7f7d')
    d = ramp('#0a0f14 #141c23 #202c33 #31424a #4a5e63')
    x, f = 20, 55
    a.limb(x - 6, f - 20, x - 7, f - 9, 4.5, 4.5, d)
    a.limb(x, f - 21, x - 2, f - 7, 6.5, 6.5, c, dither=0.4)
    a.limb(x - 1, f - 6, x + 11, f - 9, 4, 3.4, c)
    a.limb(x + 11, f - 9, x + 14, f - 3, 3.4, 3, c)
    a.limb(x + 12, f - 2, x + 18, f - 2, 2.4, 2, d)
    a.limb(x + 1, f - 18, x + 7, f - 11, 3.2, 2.8, c)
    a.limb(x + 7, f - 11, x + 9, f - 5, 2.8, 2.4, c)
    a.ball(x + 5, f - 28, 8.4, 8.0, c, dither=0.4)
    a.ball(x + 8, f - 26, 5.6, 5.0, ramp('#05080c #070c11 #0c151b #16262e #2f4a52'))
    for q in ((0, 0, 4, 3), (4, 3, 2, 6), (4, 3, 7, 4)):     # cracked glass
        a.line(x + 5 + q[0], f - 29 + q[1], x + 5 + q[2], f - 29 + q[3], rgb('#8fb0ae'))
    a.outline(rgb('#05080b'))
    return a


# ── the watchers ───────────────────────────────────────────────────────────
LID = ramp('#1c060a #3d1014 #6b1f1c #9c3a28 #cf6b43')
SCLERA = ramp('#5c2a22 #a87450 #d8b27c #f1dcae #fff6da')


def eye(open_=1.0, look=0.0, pulse=0.0):
    a = Art(40, 40)
    cx, cy = 20, 20
    for k in range(9):                                       # roots gripping the wall
        t = math.tau * k / 9 + 0.3
        r = 17 + 1.5 * math.sin(k * 2.7 + pulse * math.tau)
        a.limb(cx + math.cos(t) * 11, cy + math.sin(t) * 11, cx + math.cos(t + 0.25) * r, cy + math.sin(t + 0.25) * r, 3.2, 1.0, LID)
    a.ball(cx, cy, 14.5, 14, LID, dither=0.3)
    ball = np.hypot((a.xx - cx) / 11.6, (a.yy - cy) / (10.6 * max(open_, 0.02))) <= 1
    if open_ > 0.12:
        full = Art(40, 40)
        full.ball(cx, cy, 11.6, 10.8, SCLERA, dither=0.5)
        for k in range(8):                                   # veins
            t = math.tau * k / 8 + 0.2
            for r in np.arange(5.5, 11, 0.5):
                w = t + 0.25 * math.sin(r * 1.3 + k)
                full.dot(cx + math.cos(w) * r, cy + math.sin(w) * r, rgb('#b2452f'))
        ix = cx + 4 + look
        full.ball(ix, cy, 5.8, 6.6, ramp('#3b0d08 #8c2408 #d8590f #ff9a1f #ffd76a'), dither=0.6)
        for k in range(10):
            t = math.tau * k / 10
            full.line(ix + math.cos(t) * 3, cy + math.sin(t) * 3.6, ix + math.cos(t) * 5, cy + math.sin(t) * 5.6, rgb('#7a1d08'))
        full.put(np.hypot((a.xx - ix - 0.5) / 1.9, (a.yy - cy) / 5.2) <= 1, rgb('#0a0203'))
        full.rect(ix - 3, cy - 4, 2, 2, rgb('#fffbe8'))
        a.px[ball] = full.px[ball]
        a.seam(ball, LID[0])
    else:
        for k in range(-11, 12):
            a.dot(cx + k, cy + 2 - (k * k) / 60, LID[0])
            a.dot(cx + k, cy + 3 - (k * k) / 60, LID[4])
    a.outline(rgb('#0d0308'))
    return a


def lens():
    """The camera housing the eye grows out of."""
    a = Art(40, 40)
    m = ramp('#0a1015 #1b262d #2f4048 #4d646a #7e9695')
    for x, y in ((8, 8), (28, 8), (8, 28), (28, 28)):
        a.limb(x + 2, y + 2, 20, 20, 3, 3, m)
        a.ball(x + 2, y + 2, 2.6, 2.6, m)
    a.ball(20, 20, 13.5, 13.5, m, dither=0.3)
    a.ball(20, 20, 10, 10, ramp('#05080b #10181d #1a252b #26353c #3a4d54'))
    a.ball(22, 20, 7, 7, ramp('#030507 #060c11 #0b1a22 #143640 #2f6d78'), dither=0.5)
    a.rect(18, 15, 3, 2, rgb('#8fd0cf'))
    a.dot(26, 24, rgb('#46a9b8'))
    a.rect(29, 12, 2, 2, rgb('#7a2a20'))
    a.outline(rgb('#05080b'))
    return a


def add(atlas):
    for w, p in SUIT.items():
        for name, frames in salvager_sheets(p).items():
            atlas.add(f'{name}_{w}', frames, FX, FY)
    atlas.add('crew_r', [chorister(i) for i in range(8)], 20, 56)
    atlas.add('crew_s', husk(), 20, 56)
    # Mostly staring; now and then a blink.
    looks = [(1, 0), (1, 0.6), (1, 1.2), (1, 0.4), (1, -0.8), (0.55, 0), (0.05, 0), (0.6, 0)]
    atlas.add('eye_r', [eye(o, l, i / 8) for i, (o, l) in enumerate(looks)], 20, 20)
    atlas.add('eye_s', lens(), 20, 20)
