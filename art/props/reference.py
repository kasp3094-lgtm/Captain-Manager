"""Reference props: the standard every other prop is held to. Read these before making your own.

What makes them work:
  * real sizes, taken from real furniture;
  * every edge bevelled, bigger bevels on softer things;
  * parts are separate pieces with small gaps and overlaps, as things are really assembled;
  * two to four materials each, muted colours, one accent at most;
  * small human details: a worn arm rest, a coffee stain, a label, a cable that goes somewhere;
  * `spots` say how people use it, `solid` what the captain bumps into.
"""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, sweep, torus
from kit.scene import lamp, prop

SIT = 0.46  # seat height


@prop('chair', spots=[{'x': 0, 'y': 0.02, 'pose': 'sit', 'seat': SIT}], solid=[[-0.23, -0.24, 0, 0.23, 0.25, 0.8]])
def chair(shell='#b9532f', frame='steel'):
    """Stackable mess chair: bent tube frame, moulded shell."""
    m = Mesh()
    r = 0.011
    for s in (-1, 1):
        x = s * 0.205
        m += pipe([(x * 1.06, -0.23, 0.012), (x, -0.19, SIT - 0.03), (x, 0.16, SIT - 0.035), (x * 1.08, 0.25, 0.012)], r, 0.05, 8).mat(frame)
        m += pipe([(x, 0.10, SIT - 0.03), (x, 0.185, SIT + 0.02), (x * 0.94, 0.245, 0.74)], r, 0.05, 8).mat(frame)
        for y in (-0.23, 0.25):
            m += cyl(0.016, 0.022, 10, 0.004).at(x * (1.06 if y < 0 else 1.08), y, 0).mat('rubber_flat')
    m += pipe([(-0.205, 0.05, SIT - 0.036), (0.205, 0.05, SIT - 0.036)], 0.009, 0, 6).mat(frame)
    # Seat: a shallow dish; back: a curved plate with a hand hole.
    n = 8
    u = np.linspace(-1, 1, n + 1)
    a, b = np.meshgrid(u, u)
    ex = np.sign(a) * (1 - (1 - np.abs(a)) ** 1.3)
    ey = np.sign(b) * (1 - (1 - np.abs(b)) ** 1.3)
    z = SIT - 0.012 + 0.018 * a**2 - 0.030 * np.clip(-ey - 0.55, 0, 1) ** 1.5 * 2 + 0.020 * np.clip(ey, 0, 1) ** 2
    top = np.stack([ex.ravel() * 0.222, ey.ravel() * 0.21 - 0.01, z.ravel()], 1)
    low = top - [0, 0, 0.007]
    t = np.array([q for j in range(n) for i in range(n) for k in [j * (n + 1) + i] for q in ((k, k + 1, k + n + 2), (k, k + n + 2, k + n + 1))])
    rim = [i for i in range(n + 1)] + [i * (n + 1) + n for i in range(1, n + 1)] + [n * (n + 1) + i for i in range(n - 1, -1, -1)] + [i * (n + 1) for i in range(n - 1, 0, -1)]
    k = len(top)
    side = [q for p, w in zip(rim, rim[1:] + rim[:1]) for q in ((p, p + k, w + k), (p, w + k, w))]
    seat = Mesh(np.vstack([top, low]), None, np.vstack([top[:, :2], low[:, :2]]), np.vstack([t, t[:, ::-1] + k, side])).smooth(50)
    m += seat.mat('plastic', shell)
    back = sheet(0.40, 0.25, 10, 5)
    p = back.p
    edge = np.clip((np.abs(p[:, 0]) - 0.14) / 0.06, 0, 1) * np.clip((np.abs(p[:, 2] - 0.125) - 0.065) / 0.06, 0, 1)
    p[:, 0] *= 1 - 0.05 * edge
    p[:, 1] = -1.1 * p[:, 0] ** 2 + 0.04
    front = back.copy().smooth(80)
    rear = back.copy()
    rear.p[:, 1] += 0.008
    rear.t = rear.t[:, ::-1]
    rear.smooth(80)
    shell_back = front + rear
    ring = np.array([(x, -1.1 * x * x + 0.044, z) for x, z in [(-0.2 + 0.4 * i / 10, 0.0) for i in range(11)] + [(0.2, 0.25 * i / 5) for i in range(1, 6)] + [(0.2 - 0.4 * i / 10, 0.25) for i in range(1, 11)] + [(-0.2, 0.25 - 0.25 * i / 5) for i in range(1, 6)]])
    shell_back += sweep(ring, circle(0.0052, 6), caps=False, up=(0, 1, 0), angle=100)
    m += shell_back.rx(-13).at(0, 0.165, SIT + 0.085).mat('plastic', shell)
    return m.worn(0.4)


@prop('mug', solid=None)
def mug(color='#e8e4d8', full=1):
    """Navy mug with a crest, half drunk."""
    r, h = 0.041, 0.095
    m = lathe([(0, 0.004), (r - 0.007, 0.0), (r - 0.002, 0.004), (r, 0.012), (r, h - 0.003), (r - 0.0015, h), (r - 0.004, h - 0.002), (r - 0.0045, 0.010), (0, 0.009)], 20, 60).mat('tile', color)
    m += pipe([(r - 0.002, 0, h * 0.80), (r + 0.026, 0, h * 0.78), (r + 0.026, 0, h * 0.28), (r - 0.003, 0, h * 0.24)], 0.0052, 0.018, 7).mat('tile', color)
    if full:
        m += cyl(r - 0.005, 0.001, 18, 0).at(0, 0, h * 0.68).mat('leather', '#2a160c')
    m.uv *= 0.001  # plain glaze: one spot of the tile texture
    m.uv += 0.31
    return m


@prop('console', lit='atlas', density=26, spots=[{'x': 0, 'y': -0.62, 'pose': 'type', 'seat': SIT, 'turn': 180}], solid=[[-0.75, -0.40, 0, 0.75, 0.42, 1.25]])
def console(left='nav', middle='tactical', right='status', body='#6a757c', accent='#d9a13b'):
    """Watch-stander's console: angled desk, three displays, hooded top, knee room."""
    m = Mesh()
    W = 1.5
    # Cheeks: one outline, extruded, either side.
    side = [(-0.40, 0.0), (0.40, 0.0), (0.42, 0.62), (0.36, 1.22), (0.24, 1.25), (0.10, 0.90), (-0.36, 0.80), (-0.42, 0.72), (-0.30, 0.50), (-0.05, 0.12), (-0.40, 0.08)]
    for s in (-1, 1):
        q = extrude(side, 0.045, 0.008)
        p, n = q.p.copy(), q.n.copy()
        q.p = np.stack([p[:, 2] - 0.0225, p[:, 0], p[:, 1]], 1)
        q.n = np.stack([n[:, 2], n[:, 0], n[:, 1]], 1)
        m += q.at(s * (W / 2 - 0.0225), 0, 0).mat('paint_worn', body).worn(0.7)
    # Desk, sloping face, hood, back, kick panel.
    m += slab(-W / 2 + 0.045, -0.37, 0.735, W / 2 - 0.045, 0.02, 0.765, 0.008).rx(5).at(0, 0, 0.012).mat('laminate', '#3d4246')
    face = slab(-W / 2 + 0.045, 0, 0, W / 2 - 0.045, 0.03, 0.40, 0.006).mat('paint', body)
    tilt = -22
    m += face.rx(tilt).at(0, 0.06, 0.79)
    m += slab(-W / 2 + 0.045, 0.16, 1.17, W / 2 - 0.045, 0.37, 1.205, 0.012).mat('paint_worn', body).worn(0.6)
    m += slab(-W / 2 + 0.045, 0.375, 0.05, W / 2 - 0.045, 0.40, 1.19, 0.004).mat('paint', body)
    m += slab(-W / 2 + 0.045, 0.02, 0.05, W / 2 - 0.045, 0.05, 0.74, 0.004).mat('steel_dark')
    m += slab(-W / 2 + 0.05, -0.30, 0.055, W / 2 - 0.05, -0.06, 0.075, 0.006).mat('steel').worn(0.5)
    for i, (x, w, pic) in enumerate(((-0.46, 0.40, left), (0.0, 0.48, middle), (0.46, 0.40, right))):
        h = w * 0.625
        q = extrude(rrect(w + 0.035, h + 0.035, 0.014, 3), 0.022, 0.004).rx(90).mat('plastic', '#17191b')
        q += display(pic, w, h, 1.5).at(0, -0.0225, -h / 2)
        m += q.at(0, 0, 0.20).rx(tilt).at(x, 0.055, 0.79)
    # Keyboard, trackball, a row of switches with one lit.
    m += slab(-0.21, -0.27, 0.0, 0.21, -0.13, 0.014, 0.004).rx(5).at(0, 0, 0.797).mat('plastic', '#25282a')
    for row in range(4):
        for k in range(14):
            m += box(0.0235, 0.024, 0.006, 0.002).at(-0.182 + 0.028 * k, -0.245 + 0.030 * row, 0.014).rx(5).at(0, 0, 0.797).mat('plastic', '#4a4f52')
    m += lathe([(0.0, 0.0), (0.036, 0.0), (0.034, 0.010), (0.024, 0.012), (0.0, 0.012)], 18).at(0.30, -0.20, 0.787).mat('plastic', '#25282a')
    m += sphere(0.021, 14).at(0.30, -0.20, 0.799).mat('plastic', accent)
    for k in range(8):
        x = -0.60 + 0.045 * k
        m += slab(x - 0.012, -0.002, 0.0, x + 0.012, 0.006, 0.022, 0.003).rx(tilt).at(0, 0.066, 0.80).mat('plastic', accent if k == 2 else '#565c60')
    for k in range(5):
        m += slab(0.40 + 0.04 * k, -0.003, 0.008, 0.425 + 0.04 * k, 0.004, 0.018, 0).rx(tilt).at(0, 0.066, 0.80).glow(['#59e38a', '#59e38a', '#ffb040', '#59e38a', '#ff5a3c'][k], 2.0, 'always')
    # Grab rail along the hood; cables out of the back to the deck.
    m += pipe([(-0.62, 0.20, 1.20), (-0.62, 0.17, 1.245), (0.62, 0.17, 1.245), (0.62, 0.20, 1.20)], 0.012, 0.03, 8).mat('steel')
    for k in range(3):
        m += pipe([(-0.3 + 0.05 * k, 0.40, 0.45), (-0.3 + 0.05 * k, 0.455, 0.40), (-0.3 + 0.05 * k, 0.46, 0.0)], 0.009, 0.04, 6).mat('rubber_flat')
    return m


@prop('bunk_stack', lit='atlas', density=20, solid=[[-1.02, -0.42, 0, 1.02, 0.42, 2.12]])
def bunk_stack(levels=3, seed=1, tidy=0.5, blanket='#4c5b6b', curtain='#59677a'):
    """Racks, three high: mattress, slept-in bedding, curtain, reading light, and somebody's life."""
    g = np.random.default_rng(int(seed))
    L, D = 2.0, 0.80
    m = Mesh()
    pitch = 0.66
    for x in (-L / 2, L / 2):
        for y in (-D / 2 + 0.02, D / 2 - 0.02):
            m += box(0.045, 0.045, 0.30 + pitch * int(levels), 0.006).at(x, y, 0).mat('paint_worn', '#8d948f').worn(0.8)
        m += slab(x - 0.012, -D / 2 + 0.04, 0.05, x + 0.012, D / 2 - 0.04, 0.26 + pitch * int(levels), 0.004).mat('paint', '#a9aea7')
    # Drawer base.
    for k in (-1, 0, 1):
        m += slab(k * 0.655 - 0.32, -D / 2 - 0.002, 0.045, k * 0.655 + 0.32, -D / 2 + 0.03, 0.275, 0.006).mat('paint_worn', '#7d8780')
        m += pipe([(k * 0.655 - 0.06, -D / 2, 0.17), (k * 0.655 - 0.06, -D / 2 - 0.025, 0.17), (k * 0.655 + 0.06, -D / 2 - 0.025, 0.17), (k * 0.655 + 0.06, -D / 2, 0.17)], 0.006, 0.012, 6).mat('steel')
    spots, lamps = [], []
    for lv in range(int(levels)):
        z = 0.30 + pitch * lv
        m += slab(-L / 2, -D / 2, z, L / 2, D / 2, z + 0.035, 0.005).mat('paint', '#a9aea7')
        m += slab(-L / 2 + 0.02, -D / 2 - 0.004, z + 0.02, L / 2 - 0.02, -D / 2 + 0.016, z + 0.115, 0.008).mat('paint_worn', '#8d948f').worn(0.9)
        m += cushion(L - 0.08, D - 0.08, 0.11, 0.25, 10, 0.05).at(0, 0, z + 0.035).mat('cloth', '#cfd3d2')
        side = -1 if g.random() < 0.8 else 1  # which end the pillow is
        pil = cushion(0.32, 0.52, 0.10, 0.4, 8, 0.5).at(0, 0, 0)
        m += pil.rz(g.uniform(-8, 8)).at(side * (L / 2 - 0.24), g.uniform(-0.03, 0.03), z + 0.135).mat('cloth', '#e6e6e0')
        # Blanket: draped sheet with folds; made up neatly or thrown back.
        neat = g.random() < float(tidy)
        n1, n2 = 22, 12
        cover = 1.36 if neat else g.uniform(0.8, 1.15)
        u, v = np.meshgrid(np.linspace(0, 1, n1 + 1), np.linspace(-1, 1, n2 + 1))
        bx = -side * (L / 2 - 0.06 - cover * u)
        by = v * (D / 2 - 0.005)
        rng = g.normal(0, 1, (6, 4))
        bump = sum(a * np.sin(b * 3 + u * (3 + 2 * i) * 2 + c) * np.sin(d + v * (2 + i) * 1.7) for i, (a, b, c, d) in enumerate(rng))
        amp = 0.004 if neat else 0.022
        bz = z + 0.160 + np.minimum(amp * (np.abs(bump) * 0.9 + 0.35) * (0.4 + u), 0.030) + 0.012 * (1 - v**2)  # flat enough to lie under a sleeper's own
        fall = np.clip((np.abs(v) - 0.86) / 0.14, 0, 1)
        bz -= fall**1.5 * 0.085
        if not neat:
            bz += 0.018 * np.exp(-(((u - 1) / 0.12) ** 2))
        p = np.stack([bx.ravel(), by.ravel(), bz.ravel()], 1)
        t = np.array([q for j in range(n2) for i in range(n1) for k in [j * (n1 + 1) + i] for q in ((k, k + 1, k + n1 + 2), (k, k + n1 + 2, k + n1 + 1))])
        b = Mesh(p, None, p[:, :2], t if side < 0 else t[:, ::-1]).smooth(80)
        if b.n[:, 2].mean() < 0:
            b.t = b.t[:, ::-1]
            b.n = -b.n
        m += b.mat('wool', blanket)
        # Reading light, shelf with a few things, photo.
        lx = side * (L / 2 - 0.16)
        m += slab(lx - 0.09, D / 2 - 0.085, z + 0.50, lx + 0.09, D / 2 - 0.04, z + 0.53, 0.008).mat('plastic', '#d8d8d0')
        lit = g.random() < 0.4
        m += slab(lx - 0.075, D / 2 - 0.080, z + 0.497, lx + 0.075, D / 2 - 0.045, z + 0.501, 0).glow('#ffd9a0', 2.0 if lit else 0.15, 'always')
        if lit:
            lamps.append(lamp((lx, D / 2 - 0.0625, z + 0.494), (0.075, 0, 0), (0, 0.0175, 0), '#ffcf94', 14, way='down'))
        m += slab(-side * 0.1 - 0.35, D / 2 - 0.13, z + 0.40, -side * 0.1 + 0.35, D / 2 - 0.02, z + 0.412, 0.003).mat('paint', '#a9aea7')
        for k in range(int(g.integers(2, 6))):
            w = g.uniform(0.018, 0.04)
            m += box(w, 0.09, g.uniform(0.11, 0.17), 0.003).at(-side * 0.1 - 0.30 + 0.05 * k, D / 2 - 0.075, z + 0.412).mat('leather', ['#5a2f2a', '#2f4a3c', '#33415a', '#7a6a45', '#403a36'][int(g.integers(5))])
        for k in range(int(g.integers(1, 4))):
            m += decal(f'photo:{int(g.integers(1, 9))}', 0.09).rz(0).at(side * g.uniform(0.0, 0.6), D / 2 - 0.0145, z + g.uniform(0.27, 0.38))
        # Curtain on a rail, usually pushed to one end.
        m += pipe([(-L / 2 + 0.02, -D / 2 + 0.03, z + pitch - 0.045), (L / 2 - 0.02, -D / 2 + 0.03, z + pitch - 0.045)], 0.006, 0, 6).mat('steel')
        open_to = 0.22 if g.random() < 0.7 else 0.9
        n = 40
        s = np.linspace(0, 1, n)
        cx = side * (L / 2 - 0.03 - s * open_to)
        cy = -D / 2 + 0.03 + 0.022 * np.sin(s * (18 if open_to < 0.5 else 26) * math.pi) * (0.6 + 0.4 * np.sin(s * 5))
        rows = [np.stack([cx + 0.008 * np.sin(s * 9 + h * 4), cy * 1.0, np.full(n, z + 0.13 + h * (pitch - 0.18))], 1) for h in np.linspace(0, 1, 4)]
        p = np.concatenate(rows)
        t = np.array([q for j in range(3) for i in range(n - 1) for k in [j * n + i] for q in ((k, k + 1, k + n + 1), (k, k + n + 1, k + n))])
        c = Mesh(p, None, np.stack([np.tile(s * open_to * 2.2, 4), p[:, 2]], 1), t).smooth(80)
        back = c.copy()
        back.t = back.t[:, ::-1]
        back.n = -back.n
        back.p[:, 1] += 0.002
        m += (c + back).mat('canvas', curtain)
        spots.append({'x': 0.0, 'y': 0.0, 'z': z + 0.15, 'pose': 'lie', 'turn': 90 if side < 0 else -90, 'level': lv, 'reach': [0.0, -0.75]})
    # Ladder at the foot.
    for x in (0.80, 1.0):
        m += pipe([(x - 0.12, -D / 2 - 0.03, 0.02), (x - 0.12, -D / 2 - 0.03, 0.30 + pitch * (int(levels) - 1) + 0.42)], 0.011, 0, 8).mat('steel')
    for k in range(6):
        m += pipe([(0.68, -D / 2 - 0.03, 0.30 + 0.27 * k), (0.88, -D / 2 - 0.03, 0.30 + 0.27 * k)], 0.009, 0, 6).mat('steel')
    return m, {'spots': spots, 'lamps': lamps}
