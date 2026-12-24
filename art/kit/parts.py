"""Ready-made details that most props share: handles, drawers, books, cloth, gauges, bottles…

Everything follows the kit's rules: metres, front faces -Y, stands on Z = 0 unless said otherwise.
"""
from __future__ import annotations

import math

import numpy as np

from .graphics import decal, display, flat_decal
from .mesh import Mesh, box, circle, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, sweep, torus

BOOKS = ('#6b2f2a', '#2f4a3c', '#33415a', '#8a7443', '#403a36', '#7d3f2b', '#4d5b61', '#a89572', '#5a3a55', '#c9bfa6')
CLOTHES = ('#39434d', '#5d6b52', '#7a5140', '#8d8674', '#2d2f33', '#6d3a36', '#a9a191', '#46586a')


def rng(seed) -> np.random.Generator:
    return np.random.default_rng(int(seed))


# ---- Surfaces from functions ---------------------------------------------------------------------


def grid(fn, nu, nv, both=True, thick=0.003, angle=80) -> Mesh:
    """A sheet from a function of (u, v) in 0..1 returning x, y, z arrays. Two-sided by default."""
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    q = np.stack([np.broadcast_to(a, u.shape) for a in fn(u, v)], -1).astype(float)
    du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[nv // 2], axis=0), axis=1))]
    dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, nu // 2], axis=0), axis=1))]
    a, b = np.meshgrid(du, dv)
    p = q.reshape(-1, 3)
    t = np.array([z for j in range(nv) for i in range(nu) for k in [j * (nu + 1) + i] for z in ((k, k + 1, k + nu + 2), (k, k + nu + 2, k + nu + 1))])
    m = Mesh(p, None, np.stack([a.ravel(), b.ravel()], 1), t).smooth(angle)
    if both:
        o = m.copy()
        o.p = o.p - o.n * thick
        o.t = o.t[:, ::-1]
        o.n = -o.n
        m += o
    return m


def loft(rings, cap=True, angle=60.0) -> Mesh:
    """Skins a stack of closed rings (each the same number of points, counter-clockwise from above)."""
    r = [np.asarray(q, float) for q in rings]
    n = len(r[0])
    along = np.r_[0, np.cumsum([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(r[:-1], r[1:])])]
    big = max(r, key=lambda q: np.ptp(q, axis=0).sum())
    around = np.r_[0, np.cumsum(np.linalg.norm(np.roll(big, -1, 0) - big, axis=1))]
    p = np.concatenate([np.vstack([q, q[:1]]) for q in r])
    uv = np.concatenate([np.stack([around, np.full(n + 1, a)], 1) for a in along])
    t = []
    for j in range(len(r) - 1):
        for i in range(n):
            a, b = j * (n + 1) + i, (j + 1) * (n + 1) + i
            t += [(a, a + 1, b + 1), (a, b + 1, b)]
    m = Mesh(p, None, uv, np.array(t))
    if cap:
        for q, flip in ((r[0], True), (r[-1], False)):
            c = q.mean(0)
            f = np.array([(i, (i + 1) % n, n) for i in range(n)])
            m += Mesh(np.vstack([q, c]), None, np.vstack([q, c])[:, :2], f[:, ::-1] if flip else f)
    return m.smooth(angle)


def oval(rx, ry, seg=16, power=2.0, cx=0.0, cy=0.0, z=0.0) -> np.ndarray:
    """A ring: an ellipse, squarer as `power` grows."""
    a = 2 * np.pi * np.arange(seg) / seg
    c, s = np.cos(a), np.sin(a)
    e = 2 / power
    return np.stack([cx + rx * np.sign(c) * np.abs(c) ** e, cy + ry * np.sign(s) * np.abs(s) ** e, np.full(seg, z)], 1)


def stack(sections, seg=16, cap=True, angle=60.0) -> Mesh:
    """Lofts ovals up the Z axis: [(z, rx, ry, cx, cy, power), …]; the last three can be left out."""
    out = []
    for s in sections:
        z, rx, ry, cx, cy, pw = (*s, *(0.0, 0.0, 2.0)[len(s) - 3 :]) if len(s) < 6 else s
        out.append(oval(rx, ry, seg, pw, cx, cy, z))
    return loft(out, cap, angle)


def wobble(m: Mesh, seed=0, amp=0.01, freq=6.0) -> Mesh:
    """Pushes points about gently, so soft things don't look machined."""
    g = rng(seed)
    d = np.zeros(len(m.p))
    for _ in range(5):
        k = g.normal(0, freq, 3)
        d += np.sin(m.p @ k + g.uniform(0, 6.28)) / 5
    m.p = m.p + m.n * (d * amp * 2)[:, None]
    return m.smooth(75)


# ---- Fittings ------------------------------------------------------------------------------------


def bar_handle(w=0.12, out=0.028, r=0.005, mat='steel') -> Mesh:
    """A bar handle, centred, sticking out from Y = 0."""
    return pipe([(-w / 2, 0, 0), (-w / 2, -out, 0), (w / 2, -out, 0), (w / 2, 0, 0)], r, 0.012, 6).mat(mat)


def upright_handle(h=0.16, out=0.03, r=0.006, mat='steel') -> Mesh:
    return pipe([(0, 0, 0), (0, -out, 0), (0, -out, h), (0, 0, h)], r, 0.012, 6).mat(mat)


def knob(r=0.016, out=0.022, mat='plastic', tint='#1d1f21') -> Mesh:
    m = cyl(r, out, 14, 0.003, r * 0.85).rx(90).mat(mat, tint)
    m += slab(-0.0012, -out - 0.0006, 0, 0.0012, -out + 0.001, r * 0.8, 0).mat('plastic', '#e8e8e8')
    return m


def front(w, h, tint, mat='paint', t=0.018, handle='bar', r=0.004, label=None) -> Mesh:
    """A drawer or door front: bottom-left corner at the origin, face at Y = -t."""
    m = box(w, t, h, r).at(w / 2, -t / 2, 0).mat(mat, tint).worn(0.5)
    if handle == 'bar':
        m += bar_handle(min(0.16, w * 0.4)).at(w / 2, -t, h * 0.5 if h < 0.35 else h - 0.09)
    elif handle == 'right':
        m += upright_handle().at(w - 0.05, -t, h / 2 - 0.08)
    elif handle == 'left':
        m += upright_handle().at(0.05, -t, h / 2 - 0.08)
    elif handle == 'cup':
        m += lathe([(0.0, 0), (0.03, 0.0), (0.028, 0.012), (0.0, 0.016)], 12, arc=180).ry(0).rx(90).at(w / 2, -t, h * 0.55).mat('steel')
    if label:
        m += decal(label, h=0.022).at(w / 2, -t - 0.001, h * 0.72)
    return m


def gauge(r=0.045, pic='dial:1') -> Mesh:
    """A round dial facing -Y, centred on its middle."""
    m = lathe([(r, 0), (r * 1.12, 0.0), (r * 1.12, 0.028), (r * 1.02, 0.034), (r * 0.96, 0.022)], 20).rx(90).mat('steel')
    m += cyl(r, 0.004, 20, 0).rx(90).at(0, -0.014, 0).mat('paint', '#e9e6db')
    d = decal(pic, h=2 * r * 0.94)
    if len(d.p):
        m += d.at(0, -0.0195, -r * 0.94)
    else:
        m += slab(-0.0015, -0.0205, -r * 0.2, 0.0015, -0.0185, r * 0.75, 0).ry(-38).mat('plastic', '#b3261e')
    return m


def valve(R=0.09, spokes=5, tint='#b3352a', stem=0.08) -> Mesh:
    """A handwheel on a stem, facing -Y, its base at Y = 0."""
    m = torus(R, R * 0.11, 20, 7).rx(90).at(0, -stem, 0).mat('paint_worn', tint)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        m += pipe([(0, -stem, 0), (R * math.cos(a), -stem, R * math.sin(a))], R * 0.07, 0, 5, caps=False).mat('paint_worn', tint)
    m += cyl(R * 0.2, 0.02, 10, 0.003).rx(90).at(0, -stem + 0.01, 0).mat('steel')
    m += cyl(R * 0.1, stem, 8, 0).rx(90).mat('steel')
    return m


def flange(r, t=0.014, bolts=6) -> Mesh:
    """A pipe flange round the Z axis, centred on Z = 0."""
    m = cyl(r * 1.55, t, 18, 0.002).at(0, 0, -t / 2).mat('steel')
    for i in range(bolts):
        a = 2 * math.pi * i / bolts
        m += cyl(r * 0.12, t * 1.9, 6, 0).at(r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), -t * 0.95).mat('steel_dark')
    return m


def screwhead(r=0.006) -> Mesh:
    return cyl(r, 0.0025, 6, 0).rx(90).mat('steel').thin()


def led(x, y, z, color='#59e38a', r=0.004, strength=2.5) -> Mesh:
    return cyl(r, 0.003, 8, 0).rx(90).at(x, y, z).glow(color, strength, 'always')


def switches(nx, ny, w, h, seed=0, lit=0.25, colours=('#59e38a', '#ffb040', '#ff5a3c', '#7fc8ff')) -> Mesh:
    """A field of small switches, buttons and lamps on a panel facing -Y, centred on X, from Z = 0."""
    g = rng(seed)
    m = Mesh()
    for j in range(ny):
        kind = g.integers(3)
        for i in range(nx):
            x, z = (i + 0.5) / nx * w - w / 2, (j + 0.5) / ny * h
            s = min(w / nx, h / ny)
            if g.random() < 0.06:
                continue
            if g.random() < lit:
                m += slab(x - s * 0.26, -0.004, z - s * 0.18, x + s * 0.26, 0, z + s * 0.18, 0).glow(colours[int(g.integers(len(colours)))], 1.8, 'always')
            elif kind == 0:
                m += slab(x - s * 0.27, -0.006, z - s * 0.27, x + s * 0.27, 0, z + s * 0.27, 0.0015).mat('plastic', ['#2a2d30', '#d9d6cc', '#5f666b'][int(g.integers(3))])
            elif kind == 1:
                m += cyl(s * 0.16, 0.004, 8, 0).rx(90).at(x, 0, z).mat('steel')
                m += pipe([(x, 0, z), (x, -0.018, z + (0.006 if g.random() < 0.6 else -0.006))], s * 0.06, 0, 5).mat('steel')
            else:
                m += cyl(s * 0.28, 0.012, 10, 0.002, s * 0.22).rx(90).at(x, 0, z).mat('plastic', '#1d1f21')
    return m


def keyboard(w=0.40, d=0.13, tint='#25282a', keys='#4a4f52') -> Mesh:
    """Lies flat, its front edge towards -Y, centred."""
    m = slab(-w / 2, -d / 2, 0, w / 2, d / 2, 0.012, 0.004).mat('plastic', tint)
    n = max(8, int(w / 0.028))
    for j in range(4):
        m += slab(-w / 2 + 0.012, -d / 2 + 0.012 + j * (d - 0.02) / 4, 0.012, w / 2 - 0.012, -d / 2 + 0.010 + (j + 0.86) * (d - 0.02) / 4, 0.0165, 0.0015).mat('plastic', keys)
        for i in range(1, n):
            x = -w / 2 + 0.012 + (w - 0.024) * (i + 0.25 * j % 1) / n
            m += slab(x - 0.0012, -d / 2 + 0.012 + j * (d - 0.02) / 4, 0.0166, x + 0.0012, -d / 2 + 0.010 + (j + 0.86) * (d - 0.02) / 4, 0.0168, 0).mat('plastic', tint).thin()
    return m


def monitor(w=0.5, pic='status', strength=1.3, stand=True, tint='#17191b', ratio=0.625, group='always') -> Mesh:
    """A desk display on a foot; without the stand its bottom edge is at Z = 0."""
    h = w * ratio
    up = 0.13 if stand else 0.0
    m = extrude(rrect(w + 0.024, h + 0.024, 0.010, 2), 0.026, 0.004).rx(90).at(0, 0.013, up + h / 2 + 0.012).mat('plastic', tint)
    m += display(pic, w, h, strength, group).at(0, -0.0145, up + 0.012)
    m += slab(-w * 0.28, 0.012, up + h * 0.25, w * 0.28, 0.035, up + h * 0.75, 0.008).mat('plastic', tint)
    if stand:
        m += slab(-0.025, 0.02, 0.008, 0.025, 0.038, up + h * 0.4, 0.004).mat('steel_dark')
        m += extrude(rrect(0.22, 0.16, 0.03, 3), 0.009, 0.003).at(0, 0.03, 0).mat('steel_dark')
    return m


def cable(points, r=0.004, tint='#1c1e20', bend=0.05) -> Mesh:
    return pipe(points, r, bend, 5).mat('plastic', tint)


def coil(R=0.14, r=0.012, turns=5, tint='#1c1e20', mat='rubber_flat', seed=0) -> Mesh:
    """Rope or hose coiled on the deck."""
    g = rng(seed)
    m = Mesh()
    for i in range(int(turns)):
        a = R * (1 - 0.06 * (i % 3))
        q = torus(a, r, 22, 6).rx(g.uniform(-2, 2)).at(g.uniform(-0.006, 0.006), g.uniform(-0.006, 0.006), r + 1.55 * r * i)
        m += q.mat(mat, tint)
    return m


# ---- Small things --------------------------------------------------------------------------------


def books(w=0.4, seed=1, h=0.2, d=0.14, lean=True) -> Mesh:
    """A row of books standing on Z = 0 along X, spines facing -Y, from X = 0."""
    g = rng(seed)
    m = Mesh()
    x = 0.0
    while x < w - 0.05:
        t = g.uniform(0.014, 0.042)
        hh, dd = h * g.uniform(0.72, 1.0), d * g.uniform(0.8, 1.0)
        c = BOOKS[int(g.integers(len(BOOKS)))]
        b = slab(0, -dd, 0, t, 0, hh, 0.002).mat('leather', c)
        b += slab(0.0025, -dd + 0.006, 0.003, t - 0.0025, 0.002, hh - 0.0, 0).mat('paper', '#e6dfcc').at(0, 0.0, 0.0015)
        if g.random() < 0.6:
            b += slab(0.001, -dd - 0.0006, hh * 0.74, t - 0.001, -dd + 0.001, hh * 0.80, 0).mat('paint', ['#d9c27a', '#e6e0d0'][int(g.integers(2))]).thin()
        if lean and x + t > w - 0.12 and g.random() < 0.7:
            b.ry(g.uniform(8, 16))
            m += b.at(x + 0.004, 0, 0.004)
            break
        m += b.at(x, 0, 0)
        x += t + 0.0008
    return m


def pile(n=3, seed=1, w=0.2, d=0.14) -> Mesh:
    """Books lying on each other."""
    g = rng(seed)
    m = Mesh()
    z = 0.0
    for _ in range(int(n)):
        t = g.uniform(0.016, 0.04)
        s = g.uniform(0.8, 1.05)
        b = slab(-w * s / 2, -d * s / 2, 0, w * s / 2, d * s / 2, t, 0.002).mat('leather', BOOKS[int(g.integers(len(BOOKS)))])
        b += slab(-w * s / 2 + 0.004, -d * s / 2 + 0.004, 0.003, w * s / 2 + 0.0008, d * s / 2 + 0.0008, t - 0.003, 0).mat('paper', '#e6dfcc')
        m += b.rz(g.uniform(-14, 14)).at(0, 0, z)
        z += t
    return m


def bottle(h=0.24, r=0.035, tint='#4c6b52', cap='#2b2b2b', mat='plastic', neck=0.35) -> Mesh:
    m = lathe([(0, 0), (r * 0.9, 0), (r, 0.006), (r, h * (1 - neck) - 0.01), (r * 0.8, h * (1 - neck * 0.7)), (r * neck, h * (1 - neck * 0.35)), (r * neck, h * 0.93), (0, h * 0.93)], 14, 45).mat(mat, tint)
    m += cyl(r * neck * 1.2, h * 0.09, 10, 0.002).at(0, 0, h * 0.915).mat('plastic', cap)
    return m


def jar(h=0.11, r=0.04, tint='#a8622f', lid='#c8c8c4') -> Mesh:
    m = lathe([(0, 0), (r * 0.94, 0), (r, 0.006), (r, h * 0.82), (r * 0.85, h * 0.88), (0, h * 0.88)], 14, 45).mat('tile', tint)
    m.uv = m.uv * 0.001 + 0.3
    m += cyl(r * 0.9, h * 0.13, 14, 0.002).at(0, 0, h * 0.88).mat('steel', lid)
    return m


def tin(h=0.11, r=0.04, tint='#b9452f') -> Mesh:
    m = cyl(r, h, 14, 0.002).mat('galv')
    m += lathe([(r + 0.0006, 0.008), (r + 0.0006, h - 0.008)], 14).mat('paper', tint)
    return m


def carton(w=0.4, d=0.3, h=0.28, seed=1, label=None) -> Mesh:
    """A taped cardboard box."""
    m = box(w, d, h, 0.004).mat('cardboard')
    m += slab(-0.025, -d / 2 - 0.0008, h * 0.7, 0.025, d / 2 + 0.0008, h + 0.0008, 0).mat('plastic', '#b89a63').thin()
    if label:
        m += decal(label, w=min(0.16, w * 0.45)).at(w * 0.18, -d / 2 - 0.0012, h * 0.25)
    return m


def crate(w=0.6, d=0.4, h=0.3, tint='#4b6455', lid=True, mat='plastic', label=None) -> Mesh:
    """A moulded transit crate with ribs, catches and handles."""
    m = box(w * 0.97, d * 0.97, h * 0.82, 0.012).mat(mat, tint)
    n = max(2, int(w / 0.17))
    for s in (-1, 1):
        for i in range(n):
            x = -w / 2 + w * (i + 0.5) / n
            m += slab(x - 0.012, s * (d / 2 - 0.012) - 0.012, 0.02, x + 0.012, s * (d / 2 - 0.012) + 0.012, h * 0.78, 0.003).mat(mat, tint)
        m += bar_handle(0.13, 0.03, 0.006).rz(90 if s > 0 else -90).at(s * w * 0.485, 0, h * 0.55)
    m += box(w, d, 0.03, 0.006).at(0, 0, h * 0.78).mat(mat, tint)
    if lid:
        m += box(w, d, h * 0.16, 0.012).at(0, 0, h * 0.84).mat(mat, tint)
        for x in (-w * 0.28, w * 0.28):
            m += slab(x - 0.02, -d / 2 - 0.010, h * 0.70, x + 0.02, -d / 2 + 0.004, h * 0.93, 0.003).mat('steel')
    if label:
        m += decal(label, h=min(0.12, h * 0.4)).at(0, -d / 2 - 0.0005 - 0.0, h * 0.24)
    return m


# ---- Cloth ---------------------------------------------------------------------------------------


def hung(w=0.5, h=0.9, seed=1, tint='#5d6b7a', mat='cloth', folds=4, depth=0.03) -> Mesh:
    """Cloth hanging from its top edge (Z = 0 downwards) in the XZ plane: a towel, flag, curtain."""
    g = rng(seed)
    a, b, c = g.uniform(0, 6.28, 3)

    def f(u, v):
        d = depth * (0.25 + 0.75 * v)
        x = (u - 0.5) * w * (1 - 0.05 * v)
        y = d * (np.sin(u * folds * 6.28 + a + 0.7 * np.sin(v * 3 + b)) * 0.6 + 0.4 * np.sin(u * folds * 11 + c))
        return x, y, -h * v

    return grid(f, max(10, int(folds * 7)), 7).mat(mat, tint)


def over_rail(w=0.45, front_len=0.5, back_len=0.4, r=0.014, seed=1, tint='#d8d4c8', mat='cloth') -> Mesh:
    """A towel over a rail that runs along X at Z = 0."""
    g = rng(seed)
    a, b = g.uniform(0, 6.28, 2)
    L = front_len + math.pi * r + back_len

    def f(u, v):
        s = v * L
        th = np.clip((s - front_len) / r, 0, math.pi)
        y = np.where(s < front_len, -r, np.where(s > front_len + math.pi * r, r, -r * np.cos(th)))
        z = np.where(s < front_len, s - front_len, np.where(s > front_len + math.pi * r, -(s - front_len - math.pi * r), r * np.sin(th)))
        low = np.clip(-z / max(front_len, back_len), 0, 1)
        y = y + np.sign(y + 1e-9) * (0.004 + 0.010 * low * (1 + np.sin(u * 14 + a + low * 2)))
        x = (u - 0.5) * w * (1 - 0.03 * low) + 0.006 * np.sin(v * 9 + b)
        return x, y, z

    return grid(f, 12, 18).mat(mat, tint)


def heap(w=0.5, d=0.4, h=0.16, seed=1, tint='#6d6a60', mat='cloth') -> Mesh:
    """A crumpled heap of cloth on the floor or a bed."""
    g = rng(seed)
    ks = [(g.normal(0, 2.6, 2), g.uniform(0, 6.28), g.uniform(0.5, 1)) for _ in range(5)]
    fine = [(g.normal(0, 6.5, 2), g.uniform(0, 6.28)) for _ in range(4)]

    def f(u, v):
        x, y = u * 2 - 1, v * 2 - 1
        rr = np.sqrt(x * x + y * y)
        body = np.clip(1 - rr**2.2, 0, 1) ** 0.6
        n = sum(a * (0.5 + 0.5 * np.sin(k[0] * x + k[1] * y + p + 0.8 * np.sin(2.1 * x + p))) for k, p, a in ks) / 3
        n = n + 0.09 * sum(np.sin(k[0] * x + k[1] * y + p) for k, p in fine)
        s = np.clip(1 / np.maximum(rr, 1e-6), 0, 1)
        return x * w / 2 * np.where(rr > 1, s, 1), y * d / 2 * np.where(rr > 1, s, 1), h * body * (0.45 + 0.75 * n) + 0.002

    return grid(f, 22, 22, both=False).mat(mat, tint)


def folded(w=0.32, d=0.26, n=4, seed=1, tints=CLOTHES, mat='cloth', each=0.035) -> Mesh:
    """A neat pile of folded clothes or towels."""
    g = rng(seed)
    m = Mesh()
    z = 0.0
    for _ in range(int(n)):
        t = each * g.uniform(0.7, 1.2)
        c = tints if isinstance(tints, str) else tints[int(g.integers(len(tints)))]
        m += box(w * g.uniform(0.92, 1.03), d * g.uniform(0.92, 1.03), t, t * 0.45, 2).rz(g.uniform(-3, 3)).at(0, 0, z).mat(mat, c)
        z += t * 0.96
    return m


def coat(tint='#39434d', seed=1, h=0.78, mat='cloth') -> Mesh:
    """A jacket on a hook: the hook is at the origin, the coat hangs below it against Y = 0."""
    g = rng(seed)
    seg = 18
    rings = []
    for v, rx, ry in ((0.0, 0.035, 0.03), (0.05, 0.075, 0.045), (0.13, 0.18, 0.06), (0.24, 0.205, 0.075), (0.5, 0.20, 0.08), (0.8, 0.215, 0.09), (1.0, 0.225, 0.092)):
        q = oval(rx, ry, seg, 2.2, 0, -0.075, -0.01 - v * h)
        a = 2 * np.pi * np.arange(seg) / seg
        fold = 1 + 0.10 * v * np.sin(a * 5 + seed + v * 2)
        q[:, 0] *= fold
        q[:, 1] = -0.075 + (q[:, 1] + 0.075) * fold
        rings.append(q)
    m = loft(rings[::-1], True, 70)
    for s in (-1, 1):
        k = g.uniform(-0.02, 0.02)
        pts = [(s * 0.165, -0.075, -0.13 * h - 0.02), (s * 0.235, -0.085, -0.32 * h), (s * (0.25 + k), -0.09, -0.60 * h), (s * (0.235 + k), -0.10, -0.86 * h)]
        path = rounded(pts, 0.12, 4)
        n = len(path)
        arm = []
        for i, p in enumerate(path):
            f = i / (n - 1)
            r = 0.062 * (1 - 0.32 * f)
            q = oval(r, r * 0.85, 12, 2.2)
            q[:, 2] = 0
            arm.append(q + p)
        m += loft(arm[::-1], True, 70)
    m.mat(mat, tint)
    # Collar, zip.
    zipper = [min(q, key=lambda z: z[1] + abs(z[0]) * 0.2) * (0, 1, 1) + (0, 0.0005, 0) for q in rings[2:]]
    m += pipe([tuple(q) for q in zipper], 0.0035, 0, 5).mat('steel_dark')
    m += torus(0.052, 0.015, 14, 6).scale(1.15, 0.8, 1).at(0, -0.075, -0.045).mat(mat, tint)
    return m


def boots(tint='#1f1d1b', h=0.24, seed=1) -> Mesh:
    """A pair of boots, toes towards -Y."""
    g = rng(seed)
    m = Mesh()
    for s in (-1, 1):
        q = stack([(0.028, 0.047, 0.135, 0, -0.06, 2.6), (0.05, 0.049, 0.138, 0, -0.062, 2.5), (0.075, 0.047, 0.125, 0, -0.052, 2.4), (0.105, 0.044, 0.085, 0, -0.012, 2.2), (0.14, 0.045, 0.062, 0, 0.014), (0.20, 0.052, 0.060, 0, 0.018), (h, 0.055, 0.064, 0, 0.020)], 16, False)
        q.mat('leather', tint)
        q += stack([(h, 0.055, 0.064, 0, 0.020), (h - 0.004, 0.047, 0.056, 0, 0.020), (h - 0.09, 0.040, 0.050, 0, 0.020)], 16, False).mat('leather', '#0f0e0d')
        q += stack([(0, 0.049, 0.140, 0, -0.062, 2.7), (0.028, 0.050, 0.140, 0, -0.062, 2.7)], 16).mat('rubber_flat')
        for i in range(4):
            q += pipe([(-0.025, -0.055 + 0.018 * i, 0.112 + 0.026 * i), (0.025, -0.058 + 0.018 * i, 0.116 + 0.026 * i)], 0.0025, 0, 4).mat('cloth', '#2b2926')
        m += q.rz(g.uniform(-14, 14)).at(s * 0.062, g.uniform(-0.02, 0.02), 0)
    return m


def leaves(n=14, length=0.3, width=0.06, droop=0.6, seed=1, tint='#4f7a3f', up=0.6) -> Mesh:
    """A tuft of leaves from the origin."""
    g = rng(seed)
    m = Mesh()
    for i in range(int(n)):
        a = 360 * i / n * 2.4 + g.uniform(-14, 14)
        L, w = length * g.uniform(0.65, 1.1), width * g.uniform(0.75, 1.15)
        rise = up * g.uniform(0.6, 1.25)

        def f(u, v, L=L, w=w, rise=rise):
            s = v
            wid = w * np.sin(np.pi * np.clip(s * 0.96 + 0.04, 0, 1)) ** 0.8
            r = L * s * (1 - 0.18 * s)
            z = L * rise * (s - droop * s * s * 1.1)
            return (u - 0.5) * wid, r, z + np.abs(u - 0.5) * wid * 0.45

        q = grid(f, 2, 5, thick=0.0008).mat('plastic', tint)
        k = g.uniform(0.75, 1.2)
        q.c = np.clip(q.c * [k, g.uniform(0.9, 1.1) * k, k * 0.9], 0, 1)
        m += q.rz(a)
    return m


def pot(r=0.1, h=0.14, tint='#a7694c', mat='tile') -> Mesh:
    m = lathe([(0, 0), (r * 0.72, 0), (r * 0.95, h * 0.86), (r * 1.04, h * 0.88), (r * 1.04, h), (r * 0.92, h), (r * 0.9, h * 0.86), (0, h * 0.86)], 18, 40).mat(mat, tint)
    if mat == 'tile':
        m.uv = m.uv * 0.001 + 0.3
    soil = cyl(r * 0.9, 0.004, 16, 0).at(0, 0, h * 0.87).mat('leather', '#2a1d14')
    return m + soil


def on_top(m: Mesh, *things) -> Mesh:
    for t in things:
        m += t
    return m
