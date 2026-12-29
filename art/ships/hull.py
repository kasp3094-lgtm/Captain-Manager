"""What ships are made of from outside: a faceted hull, armour plates with dark structure showing
between them, and the fittings that say how big it all is.

    h = Hull([(0, 4, 0, 8, 1, 1), (10, 9, -1, 10, 2, 2), …])   # stations: x, half width, bottom, top, chamfers
    parts += plates(h.side('port'), 12, 60, 0.0, 0.5, seed=3)
    parts.append(on(hatch(), h.side('deck'), 30, 0.4))

Ships are modelled at full size in metres: x from the bow aft as on the deck plan, y to starboard,
z up. finish() scales them down to a model (SCALE), so that one light sheet does for a whole ship
and the surfaces' wear reads as weather on big plates rather than as scratches on small ones.

Only the light of the planet and the stars, of windows and of the engines is baked. The sun is added
in the game, with its shadows (src/render/outside.ts), so that a ship can lie any way in it.
"""
from __future__ import annotations

import math

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, bar, cyl, extrude, lathe, pipe, rrect, slab, sphere
from kit.parts import loft, rng
from kit.scene import Lamp, Room, srgb

SCALE = 1 / 8

# Weathered naval greys, and what shows where a plate was swapped in a hurry.
HULL, HULL_DARK, HULL_LIGHT, PRIMER = '#565e60', '#3d4446', '#687070', '#6b5641'
MARK = '#b08a34'


def unit(v):
    v = np.asarray(v, float)
    return v / max(1e-9, float(np.linalg.norm(v)))


def mix(a: str, b: str, k: float) -> str:
    p, q = (np.array([int(c[i : i + 2], 16) for i in (1, 3, 5)]) for c in (a, b))
    return '#' + ''.join(f'{int(round(x)):02x}' for x in p + (q - p) * min(1, max(0, k)))


def shade(c: str, k: float) -> str:
    return mix(c, '#ffffff' if k > 0 else '#000000', abs(k))


class Side:
    """One facet of a hull: `at(x, t, out)` is the point `t` (0 to 1) of the way across it. Its two edges are
    lines through a point for each of the stations `xs`: (y, z) there, or (x, y, z), which may lie ahead
    or astern of the station. Then everything on the facet is swept with them, joints and all."""

    def __init__(self, xs, low, high):
        self.xs = np.asarray(xs, float)
        self.low, self.high = (q if q.shape[1] == 3 else np.c_[self.xs, q] for q in (np.asarray(low, float), np.asarray(high, float)))

    def _edge(self, pts, x):
        return np.array([np.interp(x, self.xs, pts[:, i]) for i in range(3)])

    def normal(self, x):
        i = int(np.clip(np.searchsorted(self.xs, x) - 1, 0, len(self.xs) - 2))
        return unit(np.cross(self.high[i] - self.low[i], self.low[i + 1] - self.low[i]))

    def at(self, x, t, out=0.0):
        a, b = self._edge(self.low, x), self._edge(self.high, x)
        p = a + (b - a) * t
        return p + self.normal(x) * out if out else p

    def width(self, x):
        return float(np.linalg.norm(self._edge(self.high, x) - self._edge(self.low, x)))

    def find(self, x, v, axis=2):
        """Where on the facet the point is that is really at `x` and as high as `v` (or, with axis 1, as far
        to starboard): (x, t) for at()."""
        s, t = x, 0.5
        for _ in range(24):
            a, b = self._edge(self.low, s), self._edge(self.high, s)
            t = (v - a[axis]) / (b[axis] - a[axis])
            s += x - (a[0] + (b[0] - a[0]) * t)
        return float(s), float(t)


# The corners of a cross-section, seen from the stern: starboard low, starboard high, over the deck,
# down the port side and under the belly.
SIDES = {'stbd': 0, 'stbd_up': 1, 'deck': 2, 'port_up': 3, 'port': 4, 'port_low': 5, 'belly': 6, 'stbd_low': 7}


class Hull:
    """A box with its long edges cut off, its shape given at stations along the ship: x, half its
    width, bottom, top, and how much is cut off its lower and its upper edges. `y` moves it sideways."""

    def __init__(self, stations, y=0.0):
        self.st = [tuple(map(float, s)) for s in stations]
        self.y = y

    def ring(self, s, inset=0.0):
        _, w, b, t, cl, cu = s
        w, b, t = w - inset, b + inset, t - inset
        cl, cu = max(0.01, cl - inset * 0.59), max(0.01, cu - inset * 0.59)
        q = [(w, b + cl), (w, t - cu), (w - cu, t), (-w + cu, t), (-w, t - cu), (-w, b + cl), (-w + cl, b), (w - cl, b)]
        return np.array(q) + (self.y, 0)

    def side(self, name) -> Side:
        i = SIDES[name]
        rings = [self.ring(s) for s in self.st]
        return Side([s[0] for s in self.st], [r[i] for r in rings], [r[(i + 1) % 8] for r in rings])

    def core(self, inset=0.55, tint='#3a4042', mat='hull') -> Mesh:
        """The dark structure the armour stands on."""
        rings = []
        for k, s in enumerate(self.st):
            x = s[0] + (inset if k == 0 else -inset if k == len(self.st) - 1 else 0)
            q = self.ring(s, inset)
            rings.append(np.c_[np.full(8, x), q])
        # loft() wants its rings the other way round when they run along +X.
        return loft(rings[::-1], True, 20).mat(mat, tint).uvs(0.5)


def shrunk(ring, by):
    """A ring of corners, `by` further in."""
    q = np.asarray(ring, float)
    e = [unit(np.r_[0, d]) for d in (np.roll(q, -1, 0) - q)[:, 1:]]
    out = np.array([[0, d[2], -d[1]] for d in e])  # each edge's way out
    r = q.copy()
    for i in range(len(q)):
        a, b = out[i - 1], out[i]
        r[i] -= (a + b) / max(0.35, 1 + a @ b) * by
    return r


class Shell:
    """A hull with any corners, for shapes that a Hull can't take. Each station is its place and the ring of
    its corners in Hull's order, seen from the stern: up the starboard side, over the deck and down the
    port side; a corner is (how far astern of the station it is, y, z). `names` are the facets between
    one corner and the next."""

    def __init__(self, names, stations):
        self.names = list(names)
        self.xs = [float(s) for s, _ in stations]
        self.rings = [np.array([(s + d, y, z) for d, y, z in ring], float) for s, ring in stations]

    def side(self, name) -> Side:
        i = self.names.index(name)
        j = (i + 1) % len(self.names)
        return Side(self.xs, [r[i] for r in self.rings], [r[j] for r in self.rings])

    def ring(self, x) -> np.ndarray:
        """Its corners at a station that need not be one of its own."""
        k = np.array(self.rings)
        return np.array([[np.interp(x, self.xs, k[:, i, a]) for a in range(3)] for i in range(k.shape[1])])

    def core(self, inset=0.55, tint='#3a4042', mat='hull', x0=None, x1=None, corners=None) -> Mesh:
        """The dark structure the armour stands on, from station x0 to x1; `corners`: only those."""
        x0, x1 = self.xs[0] if x0 is None else x0, self.xs[-1] if x1 is None else x1
        at = sorted({x0, x1, *(x for x in self.xs if x0 < x < x1), *np.arange(x0 + 3, x1 - 1, 3.0)})
        rings = []
        for k, x in enumerate(at):
            r = self.ring(x)
            r = shrunk(r if corners is None else r[list(corners)], inset)
            r[:, 0] += inset if k == 0 else -inset if k == len(at) - 1 else 0
            rings.append(r)
        return loft(rings[::-1], True, 20).mat(mat, tint).uvs(0.5)


# ---- Putting things on a hull ----------------------------------------------------------------------


def frame(side: Side, x, t, out=0.0, up=None):
    """Where something on a facet stands: its place, and the matrix that turns X to the stern (or to
    the right as seen from outside), Y across the facet, Z straight out."""
    n = side.normal(x)
    c = side.at(x, t, out)
    if up is None:
        y = unit(side.at(x, 1.0) - side.at(x, 0.0))
    else:
        y = unit(np.asarray(up, float) - n * (np.asarray(up, float) @ n))
    return c, np.stack([np.cross(y, n), y, n], 1)


def on(m: Mesh, side: Side, x, t, out=0.0, up=None, turn=0.0) -> Mesh:
    """A thing modelled lying on the XY plane, its outside towards +Z, on a facet."""
    c, r = frame(side, x, t, out, up)
    q = m.copy()
    if turn:
        q.rz(turn)
    q._rot(r)
    return q.at(*c)


def mark(name, side: Side, x, t, h=None, w=None, out=0.03, tint='#ffffff', up=(0, 0, 1)) -> Mesh:
    """A stencil on a facet, upright, its middle at (x, t)."""
    m = decal(name, w=w, h=h, tint=tint)
    if not len(m.p):
        return m
    m.at(0, 0, -(m.p[:, 2].min() + m.p[:, 2].max()) / 2).rx(-90)  # lying down, its face to +Z
    return on(m, side, x, t, out, up)


def plate(q, thick=0.5, bevel=0.07, tint=HULL, mat='hull', wear=1.0, seed=0) -> Mesh:
    """An armour plate with any four corners, given in order round its outer face; it reaches
    `thick` into the hull."""
    q = np.asarray(q, float)
    n = unit(np.cross(q[1] - q[0], q[3] - q[0]))
    c = q.mean(0)
    rings = []
    for d, h in ((bevel, 0.0), (0.0, -bevel), (0.0, -thick)):
        e = []
        for i in range(4):
            a, b = unit(q[i] - q[i - 1]), unit(q[i] - q[(i + 1) % 4])
            s = max(0.3, float(np.linalg.norm(np.cross(a, b))))
            e.append(q[i] - (a + b) * d / s + n * h)
        rings.append(np.array(e))
    g = rng(seed)
    ex = unit(q[1] - q[0])
    ey = np.cross(n, ex)
    shift = g.uniform(0, 12, 2)
    uv = lambda p: np.stack([(p - c) @ ex, (p - c) @ ey], 1) + shift
    p, t, u, e, k = [rings[0]], [(0, 1, 2), (0, 2, 3)], [uv(rings[0])], [np.zeros(4)], 4
    for (a, b), worn in zip(((rings[0], rings[1]), (rings[1], rings[2])), (1.0, 0.0)):
        for i in range(4):
            j = (i + 1) % 4
            v = np.array([a[i], b[i], b[j], a[j]])
            p.append(v), u.append(uv(v) + [[0, 0], [0, worn * 0.1 + (1 - worn) * thick], [0, worn * 0.1 + (1 - worn) * thick], [0, 0]]), e.append(np.full(4, worn))
            t += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
            k += 4
    m = Mesh(np.concatenate(p), None, np.concatenate(u), np.array(t), e=np.concatenate(e)).smooth(12).mat(mat, tint)
    m.e *= wear
    return m


def spans(a, b, holes, least=0.25):
    """What is left of a..b between the holes."""
    out, x = [], a
    for p, q in sorted(holes):
        if p - x > least:
            out.append((x, min(p, b)))
        x = max(x, q)
    if b - x > least:
        out.append((x, b))
    return out


def around(a, b, c, d, holes) -> list:
    """What is left of a stretch a..b, c..d between holes that needn't go all the way across it."""
    xs = sorted({a, b, *(min(b, max(a, x)) for h in holes for x in h[:2])})
    out = []
    for p, q in zip(xs[:-1], xs[1:]):
        if q - p < 0.05:
            continue
        free = spans(c, d, [h[2:4] for h in holes if h[0] < (p + q) / 2 < h[1] and h[2] < d and h[3] > c], 0.02)
        if out and out[-1][2] == free and abs(out[-1][1] - p) < 0.06:
            out[-1][1] = q
        else:
            out.append([p, q, free])
    return [(p, q, u, v) for p, q, free in out for u, v in free]


def plates(side: Side, x0, x1, t0=0.0, t1=1.0, rows=1, long=(6.0, 13.0), seed=1, thick=0.5, gap=0.07, tint=HULL, holes=(), rough=0.08, odd=0.07, mat='hull', out=0.0, bevel=0.06, close=False) -> list:
    """Covers part of a facet with armour, in rows, no two joints alike. `holes` are left open:
    (from x, to x, from t, to t): all the way across a row, or with `close` as they are.
    `rough`: how far plates stand out unevenly, metres."""
    g = rng(seed)
    parts = []
    joints = [x for x in side.xs if x0 + 0.3 < x < x1 - 0.3]
    cuts = np.linspace(t0, t1, rows + 1)
    if rows > 1:
        cuts[1:-1] += g.uniform(-0.12, 0.12, rows - 1) * (t1 - t0) / rows

    def lay(a, b, ta, tb):
        """One stretch of a row."""
        xs = [a]
        stops = [j for j in joints if a < j < b] + [b]
        for s in stops:
            while s - xs[-1] > long[1] * 1.2:
                xs.append(xs[-1] + float(g.uniform(*long)))
            if s - xs[-1] < long[0] * 0.35 and len(xs) > 1 and xs[-1] not in stops:
                xs[-1] = s
            else:
                xs.append(s)
        for p, q in zip(xs[:-1], xs[1:]):
            w = side.width((p + q) / 2)
            pieces = [(p, q, ta, tb)]
            k = g.random()
            if k < 0.12 and q - p > 5:
                c = p + (q - p) * g.uniform(0.35, 0.65)
                pieces = [(p, c, ta, tb), (c, q, ta, tb)]
            elif k < 0.30 and (tb - ta) * w > 2.4:
                c = ta + (tb - ta) * g.uniform(0.4, 0.6)
                pieces = [(p, q, ta, c), (p, q, c, tb)]
            for a1, b1, c1, d1 in pieces:
                h = out + float(g.uniform(-rough, rough * 0.4))
                gx, gt = gap / 2, gap / 2 / max(0.2, w)
                ends = [(a1 + gx, c1 + gt), (a1 + gx, d1 - gt), (b1 - gx, d1 - gt), (b1 - gx, c1 + gt)]
                mid = (a1 + b1) / 2
                n = side.normal(mid)
                quad = [side.at(np.clip(x, a1 + 1e-3, b1 - 1e-3), t) + n * h for x, t in ends]
                c = shade(tint, float(g.uniform(-0.10, 0.07)))
                if g.random() < odd:
                    c = [shade(tint, -0.22), shade(tint, 0.16), mix(tint, PRIMER, 0.6)][int(g.integers(3))]
                parts.append(plate(quad, thick, bevel, c, mat, 1.0, int(g.integers(1 << 30))))

    for ta, tb in zip(cuts[:-1], cuts[1:]):
        if close:
            for a, b, c, d in around(x0, x1, ta, tb, holes):
                if (d - c) * side.width((a + b) / 2) > 0.12 and b - a > 0.12:
                    lay(a, b, c, d)
        else:
            for a, b in spans(x0, x1, [(h[0], h[1]) for h in holes if h[2] < tb - 1e-3 and h[3] > ta + 1e-3]):
                lay(a, b, ta, tb)
    return parts


def quilt(q, nu, nv, tint=HULL, thick=0.4, gap=0.07, seed=1, mat='paint', rough=0.03, odd=0.0, bevel=0.06) -> list:
    """A quadrangle covered with nu by nv plates; its corners are given in order round its outer face,
    nu goes along the first side."""
    a, b, c, d = (np.asarray(k, float) for k in q)
    g = rng(seed)
    at = lambda u, v: (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v
    n = unit(np.cross(b - a, d - a))
    cut = lambda k: np.r_[0, (np.arange(1, k) + g.uniform(-0.16, 0.16, k - 1)) / k, 1]
    long, high = float(np.linalg.norm(b - a) + np.linalg.norm(c - d)) / 2, float(np.linalg.norm(d - a) + np.linalg.norm(c - b)) / 2
    gu, gv = gap / 2 / max(0.3, long), gap / 2 / max(0.3, high)
    p = []
    vs = cut(nv)
    for v0, v1 in zip(vs[:-1], vs[1:]):
        us = cut(nu)
        for u0, u1 in zip(us[:-1], us[1:]):
            c0 = shade(tint, float(g.uniform(-0.08, 0.06)))
            if g.random() < odd:
                c0 = [shade(tint, -0.2), shade(tint, 0.14), mix(tint, PRIMER, 0.5)][int(g.integers(3))]
            h = n * float(g.uniform(-rough, rough * 0.4))
            quad = [at(u0 + gu, v0 + gv) + h, at(u1 - gu, v0 + gv) + h, at(u1 - gu, v1 - gv) + h, at(u0 + gu, v1 - gv) + h]
            p.append(plate(quad, thick, bevel, c0, mat, 1.0, int(g.integers(1 << 30))))
    return p


def trench(side: Side, x0, x1, t0, t1, seed=1, depth=0.5, pitch=1.6, busy=1.0, tints=None) -> list:
    """An open strip between plates: ribs across it, pipes along it, boxes, valves and vents. `tints`: four
    colours to use for them instead of the usual ones."""
    boxes = tints or ('#667072', '#4d5557', '#7b8280', '#59513c')
    pipes = (tints[2], tints[3]) if tints else ('#6d7672', '#7a6b4a')
    g = rng(seed)
    parts = []
    n = max(1, round((x1 - x0) / pitch))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        a, b = side.at(x, t0, -depth), side.at(x, t1, -depth)
        parts.append(bar([a, b], 0.16, depth * 1.5, r=0.02).mat('paint_worn', '#5b6466'))
    for k in range(max(2, int(4 * busy))):
        t = t0 + (t1 - t0) * (0.12 + 0.76 * (k + g.uniform(0.1, 0.9)) / max(2, int(4 * busy)))
        r = float(g.choice([0.06, 0.09, 0.13]))
        run = [side.at(x, t, -depth + r + 0.12 + 0.05 * float(g.random())) for x in np.linspace(x0, x1, max(2, int((x1 - x0) / 7)))]
        parts.append(pipe(run, r, seg=7).mat(*[('paint_worn', pipes[0]), ('galv', None), ('paint_worn', pipes[1]), ('steel_dark', None)][int(g.integers(4))]))
    w = side.width((x0 + x1) / 2) * (t1 - t0)
    for i in range(int((x1 - x0) / pitch * 1.4 * busy)):
        x = float(g.uniform(x0 + 0.5, x1 - 0.5))
        t = t0 + (t1 - t0) * float(g.uniform(0.15, 0.85))
        a, b, c = float(g.uniform(0.4, 1.3)), float(g.uniform(0.25, 0.55)) * w, float(g.uniform(0.18, 0.48))
        parts.append(on(slab(-a / 2, -b / 2, 0, a / 2, b / 2, c, 0.03).mat('paint_worn', boxes[int(g.integers(4))]), side, x, t, -depth))
    return parts


# ---- Fittings ------------------------------------------------------------------------------------


def hatch(w=1.0, h=0.7, tint=HULL_DARK) -> Mesh:
    """A way in from outside: a round-cornered lid in a frame, its hinges, a grip."""
    m = extrude(rrect(w + 0.24, h + 0.24, 0.16), 0.07, 0.02).mat('paint_worn', shade(tint, -0.15))
    m += extrude(rrect(w, h, 0.12), 0.06, 0.025).at(0, 0, 0.07).mat('paint_worn', tint)
    for y in (-h * 0.28, h * 0.28):
        m += slab(-w / 2 - 0.10, y - 0.06, 0.07, -w / 2 + 0.12, y + 0.06, 0.16, 0.01).mat('steel_dark')
    return m + pipe([(w * 0.28, -0.14, 0.13), (w * 0.28, -0.14, 0.21), (w * 0.28, 0.14, 0.21), (w * 0.28, 0.14, 0.13)], 0.02, 0.03, 6).mat('steel')


def vent(w=1.6, h=0.9, n=6, tint=HULL_DARK) -> Mesh:
    """Louvres in a frame."""
    m = extrude(rrect(w, h, 0.05), 0.16, 0.03, holes=[rrect(w - 0.2, h - 0.2, 0.03)]).mat('paint_worn', tint)
    m += slab(-w / 2 + 0.08, -h / 2 + 0.08, 0, w / 2 - 0.08, h / 2 - 0.08, 0.02, 0).mat('steel_dark')
    for i in range(n):
        y = -h / 2 + 0.1 + (h - 0.2) * (i + 0.5) / n
        m += slab(-w / 2 + 0.1, -0.05, -0.008, w / 2 - 0.1, 0.05, 0.008, 0).rx(38).at(0, y, 0.085).mat('steel_dark')
    return m


def rungs(length=3.0, w=0.45, pitch=0.35) -> Mesh:
    """Rungs to climb by, up the Y axis."""
    m = Mesh()
    for i in range(int(length / pitch)):
        y = (i + 0.5) * pitch
        m += pipe([(-w / 2, y, 0), (-w / 2, y, 0.16), (w / 2, y, 0.16), (w / 2, y, 0)], 0.022, 0.04, 5).mat('paint_worn', MARK)
    return m


def handrail(length, high=1.0, pitch=1.5, tint='#8b9290') -> Mesh:
    """A rail along the X axis, standing on Z = 0: how tall a person is out here."""
    n = max(1, round(length / pitch))
    m = Mesh()
    for z in (high, high * 0.55):
        m += pipe([(0, 0, z), (length, 0, z)], 0.028, 0, 5).mat('paint_worn', tint)
    for i in range(n + 1):
        m += pipe([(length * i / n, 0, 0), (length * i / n, 0, high)], 0.024, 0, 5).mat('paint_worn', tint)
    return m


def thruster(r=0.42, n=4) -> Mesh:
    """A block of manoeuvring thrusters: four nozzles, each its own way."""
    m = extrude(rrect(2.0, 2.0, 0.35), 0.55, 0.12).mat('paint_worn', HULL_DARK).worn(1.2)
    m += slab(-0.5, -0.5, 0.5, 0.5, 0.5, 0.9, 0.08).mat('paint_worn', '#4b5355')
    cone = lathe([(r * 0.45, 0), (r * 0.62, 0.22), (r, 0.72), (r * 0.94, 0.72), (r * 0.52, 0.18), (0.0, 0.10)], 14, 40).mat('steel_dark')
    for i in range(n):
        m += cone.copy().ry(68).at(0.42, 0, 0.62).rz(i * 360 / n)
    return m


def nav_light(colour='#ffffff', strength=6.0, r=0.16) -> Mesh:
    m = cyl(r * 1.5, 0.10, 10, 0.02).mat('steel_dark')
    m += cyl(r * 0.5, 0.22, 8, 0.02).at(0, 0, 0.1).mat('steel_dark')
    return m + sphere(r, 10, 8).at(0, 0, 0.36).glow(colour, strength, 'night')


def flood(strength=9.0) -> Mesh:
    """A work light on a bracket that shines along the hull, towards +Y."""
    m = slab(-0.06, -0.06, 0, 0.06, 0.06, 0.5, 0.01).mat('steel_dark')
    m += slab(-0.28, -0.14, 0.42, 0.28, 0.12, 0.74, 0.03).mat('paint_worn', HULL_DARK)
    return m + slab(-0.22, 0.121, 0.47, 0.22, 0.135, 0.69, 0).glow('#fff1d8', strength, 'night')


def windows(n, pitch=1.4, w=0.95, h=0.75, tint=HULL_DARK, colour='#ffd9a0', strength=1.6, dark=()) -> Mesh:
    """A row of lit scuttles along X in a stiffened frame."""
    long = n * pitch + 0.5
    at = [(i - (n - 1) / 2) * pitch for i in range(n)]
    m = extrude(rrect(long, h + 0.7, 0.2), 0.22, 0.05, holes=[[(x + a, b) for a, b in rrect(w, h, 0.18)] for x in at]).mat('paint_worn', tint).worn(1.1)
    for i, x in enumerate(at):
        pane = slab(x - w / 2 - 0.02, -h / 2 - 0.02, 0.03, x + w / 2 + 0.02, h / 2 + 0.02, 0.05, 0)
        m += pane.mat('steel_dark') if i in dark else pane.glow(colour, strength, 'night')
    return m


def lens(r=0.5, deep=0.5) -> Mesh:
    """An optical head: a barrel, a hood, and glass that mirrors the sky."""
    m = lathe([(r * 1.25, 0), (r * 1.25, deep * 0.5), (r * 1.05, deep * 0.62), (r * 1.05, deep), (r * 0.88, deep), (r * 0.84, deep * 0.72), (0, deep * 0.72)], 22, 35).mat('paint_worn', '#3c4345')
    return m + lathe([(r * 0.84, 0.0), (r * 0.6, 0.05), (r * 0.3, 0.075), (0, 0.08)], 22, 60).at(0, 0, deep * 0.70).mat('mirror')


def dish(R=2.6, deep=0.75) -> Mesh:
    """An antenna dish that looks along +Z: its bowl, its ribs, the horn on three legs."""
    curve = [(R * k, deep * k * k) for k in np.linspace(0, 1, 9)]
    m = lathe([(r, z) for r, z in reversed(curve)], 36, 60).mat('paint', '#a8aca6').worn(0.4)
    m += lathe([(r, z - 0.06) for r, z in curve], 36, 60).mat('paint_worn', '#7f8685')
    m += lathe([(R, deep - 0.08), (R + 0.07, deep - 0.05), (R + 0.07, deep + 0.03), (R - 0.02, deep + 0.03)], 36, 35).mat('paint_worn', '#7f8685')
    for i in range(8):
        a = 2 * math.pi * i / 8
        m += bar([(0.35 * math.cos(a), 0.35 * math.sin(a), -0.16), (R * 0.98 * math.cos(a), R * 0.98 * math.sin(a), deep - 0.14)], 0.07, 0.14, r=0.01).mat('paint_worn', '#666e6e')
    top = deep + R * 0.62
    for i in range(3):
        a = 2 * math.pi * (i + 0.25) / 3
        m += pipe([(R * 0.9 * math.cos(a), R * 0.9 * math.sin(a), deep * 0.85), (0.10 * math.cos(a), 0.10 * math.sin(a), top)], 0.045, 0, 6).mat('steel')
    m += cyl(0.24, 0.5, 12, 0.03).at(0, 0, top - 0.2).mat('paint_worn', '#565e60')
    return m + cyl(0.45, 0.6, 14, 0.05).at(0, 0, -0.62).mat('paint_worn', '#565e60')


def bell(r=3.0, long=7.0, glow='#a9d4ff', strength=9.0) -> Mesh:
    """A main drive's nozzle, opening towards +Z from its throat at Z = 0: cooling tubes outside,
    soot inside, and deep in it the light of the drive (in the day group: on while it burns)."""
    prof = [(r * 0.40 + r * 0.60 * (k ** 0.62), long * k) for k in np.linspace(0, 1, 12)]
    m = lathe(prof[::1], 44, 50).mat('steel_dark')
    inner = [(a - 0.12, z) for a, z in prof]
    m += lathe(inner[::-1], 44, 50).mat('plate')
    m += lathe([(r, long - 0.02), (r + 0.10, long - 0.10), (r + 0.10, long + 0.06), (r - 0.13, long + 0.06), (r - 0.13, long - 0.02)], 44, 30).mat('steel_dark')
    for k in (0.12, 0.27, 0.42, 0.58, 0.75, 0.90):
        a = r * 0.40 + r * 0.60 * k ** 0.62
        m += lathe([(a - 0.02, long * k - 0.12), (a + 0.13, long * k - 0.09), (a + 0.13, long * k + 0.09), (a + 0.02, long * k + 0.12)], 44, 30).mat('paint_worn', '#4a4f50')
    for i in range(22):  # pipes down the outside
        a = 2 * math.pi * i / 22
        m += pipe([((q + 0.07) * math.cos(a), (q + 0.07) * math.sin(a), z) for q, z in prof[::2]], 0.055, 0, 5).mat('galv')
    m += cyl(r * 0.40, 0.05, 30, 0).at(0, 0, 0.05).glow(glow, strength, 'day')
    m += lathe([(r * 0.40 - 0.02, 0.0), (r * 0.43, long * 0.035), (r * 0.53, long * 0.09)][::-1], 30, 50).at(0, 0, 0.06).glow(glow, strength * 0.35, 'day')
    m += cyl(r * 0.72, 1.1, 30, 0.12).at(0, 0, -1.1).mat('paint_worn', HULL_DARK)
    return m


def tank(r, long, tint='#7c8076') -> Mesh:
    """A pressure tank lying along X, its middle at the origin, with its straps."""
    k = [(r * math.sin(a), -long / 2 + r * 0.6 * (1 - math.cos(a))) for a in np.linspace(0.02, math.pi / 2, 6)]
    m = lathe(k + [(a, -b) for a, b in reversed(k)], 24, 40).ry(90).mat('paint_worn', tint)
    for x in (-long * 0.27, long * 0.27):
        m += lathe([(r - 0.02, -0.14), (r + 0.06, -0.12), (r + 0.06, 0.12), (r - 0.02, 0.14)], 24, 30).ry(90).at(x, 0, 0).mat('steel_dark')
    return m


def radiator(long=18.0, high=4.6, n=9, tint='#3b4143') -> Mesh:
    """A heat radiator standing up along X: a frame, dark panels, the pipes that feed it."""
    m = Mesh()
    w = long / n
    for i in range(n):
        for f in (-1, 1):
            p = slab(i * w + 0.10, 0.06, 0.45, (i + 1) * w - 0.10, 0.12, high - 0.25, 0.02).mat('plate' if (i * 7) % 5 else 'steel_dark')
            m += p if f > 0 else p.at(0, -0.18, 0)
        for z in np.arange(0.8, high - 0.4, 0.55):
            m += pipe([(i * w + 0.10, 0.15, z), ((i + 1) * w - 0.10, 0.15, z)], 0.035, 0, 5).mat('galv')
            m += pipe([(i * w + 0.10, -0.15, z), ((i + 1) * w - 0.10, -0.15, z)], 0.035, 0, 5).mat('galv')
    for i in range(n + 1):
        m += slab(i * w - 0.09, -0.16, 0, i * w + 0.09, 0.16, high, 0.03).mat('paint_worn', shade(HULL, -0.12)).worn(1.1)
    m += slab(-0.09, -0.17, high - 0.22, long + 0.09, 0.17, high, 0.04).mat('paint_worn', MARK).worn(1.2)
    m += pipe([(-0.4, 0, 0.32), (long + 0.4, 0, 0.32)], 0.22, 0, 10).mat('galv')
    return m


# ---- Light, and out of the workshop --------------------------------------------------------------

# Where the planet is, seen from the ship: ahead, to starboard and below (src/render/sky.ts).
PLANET = (-0.4, -1.0, -0.8)


def finish(name, title, parts, lamps=(), boxes=()) -> Room:
    """The parts as a model, ready to be lit and written like a room (tools/ships.py). `lamps` are
    (middle, half side, half side, colour, strength, group): group 0 burns with the engines, 1 always.
    `boxes` stand for the hull where the game asks what it hides: x, y, z low, then high."""
    m = Mesh.join([q for q in parts if q is not None and len(q.p)])
    lo, hi = m.bounds()
    m.p = m.p * SCALE
    m.uv = np.where((m.m == decal_index())[:, None], m.uv, m.uv * SCALE)
    a, b = m.bounds()
    r = Room(name, a[0] - 0.3, -b[1] - 0.3, b[0] + 0.3, -a[1] + 0.3, 0.0, float(b[2]) + 0.3, title)
    r.z0 = 0.0
    r.add(m, lit='vertex', solid=[])
    for c, u, v, colour, strength, group in lamps:
        c, u, v = (np.asarray(q, float) * SCALE for q in (c, u, v))
        r.lamps.append(Lamp(c, u, v, srgb(colour) * strength, group, False))
    # Group 1 holds what is always there: starlight, and the planet's day side, a third of the sky.
    r.env = [np.zeros(3), np.array([0.010, 0.012, 0.017])]
    r.discs = [(PLANET, 44, srgb('#9fc3e6') * 0.16, 1)]
    r.reflect_at = [((a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, float(b[2]) + 40.0)]
    zs = [float(b[2]) + 1.0, float(b[2]) + 3.0]
    r.grid = (2, 2, 2, zs)
    r.probes_at = [(x, y0, z) for z in zs for y0 in (r.y0, r.y1) for x in (r.x0, r.x1)]
    r.size = [round(float(v), 2) for v in (hi - lo)]
    # As the game counts: aft, up, to port.
    r.boxes = [[x0, z0, -y1, x1, z1, -y0] for x0, y0, z0, x1, y1, z1 in boxes]
    return r


def decal_index():
    from kit.materials import MATERIALS

    return MATERIALS['decal']['index']
