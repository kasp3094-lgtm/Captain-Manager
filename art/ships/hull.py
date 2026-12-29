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

# The fleet's colours: blue-grey steel, a navy band, ochre where it matters.
STEEL, DARK, PALE, DEEP, BAND, MARK = '#434d55', '#2a333a', '#59646c', '#1a2025', '#1f3147', '#94702c'
GUTS = ('#434c51', '#333c42', '#525c61', '#57503a')  # what lies in the gaps
COLD, WARM = '#9fd6ff', '#ffd9a0'  # the light of the array and the drives; that of the rooms


def unit(v):
    v = np.asarray(v, float)
    return v / max(1e-9, float(np.linalg.norm(v)))


def mix(a: str, b: str, k: float) -> str:
    p, q = (np.array([int(c[i : i + 2], 16) for i in (1, 3, 5)]) for c in (a, b))
    return '#' + ''.join(f'{int(round(x)):02x}' for x in p + (q - p) * min(1, max(0, k)))


def shade(c: str, k: float) -> str:
    return mix(c, '#ffffff' if k > 0 else '#000000', abs(k))


def facing(q, way) -> list:
    """Four corners, turned so that their face looks `way`."""
    q = [np.asarray(k, float) for k in q]
    return q if np.cross(q[1] - q[0], q[3] - q[0]) @ np.asarray(way, float) > 0 else q[::-1]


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
        """The dark structure the armour stands on. Its skin looks inwards: from outside you see past the near
        side of it, so that trenches and vents may lie deeper than it does."""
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
        """The dark structure the armour stands on (see Hull.core), from station x0 to x1; `corners`: only those."""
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


def ends(ring, way, tint=HULL, **how) -> list:
    """Closes the end of a hull: plates one above the other across a ring of its corners. `way`: -1 for the
    end that looks forward, 1 for the stern."""
    ring = np.asarray(ring, float)
    s, p = (sorted((c for c in ring if side * (c[1] - ring[:, 1].mean()) > 0), key=lambda c: c[2]) for side in (1, -1))
    return [plate(facing([s[i], s[i + 1], p[i + 1], p[i]], (way, 0, 0)), tint=tint, seed=900 + i, **how) for i in range(min(len(s), len(p)) - 1)]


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


def trench(side: Side, x0, x1, t0, t1, seed=1, depth=0.5, pitch=1.6, busy=1.0, tints=None, ribs='#5b6466') -> list:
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
        parts.append(bar([a, b], 0.16, depth * 1.5, r=0.02).mat('paint_worn', ribs))
    for k in range(max(2, int(4 * busy))):
        t = t0 + (t1 - t0) * (0.12 + 0.76 * (k + g.uniform(0.1, 0.9)) / max(2, int(4 * busy)))
        r = float(g.choice([0.06, 0.09, 0.13]))
        run = [side.at(x, t, -depth + r + 0.12 + 0.05 * float(g.random())) for x in np.linspace(x0, x1, max(2, int((x1 - x0) / 7)))]
        parts.append(pipe(run, r, seg=7).mat(*[('paint_worn', pipes[0]), ('galv', None), ('paint_worn', pipes[1]), ('steel_dark', None)][int(g.integers(4))]))
    w = side.width((x0 + x1) / 2) * (t1 - t0)
    for i in range(int((x1 - x0) / pitch * 1.4 * busy)):
        edge = min(0.5, (x1 - x0) * 0.45)
        x = float(g.uniform(x0 + edge, x1 - edge))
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


def nav_light(colour='#ffffff', strength=6.0, r=0.16) -> Mesh:
    m = cyl(r * 1.5, 0.10, 10, 0.02).mat('steel_dark')
    m += cyl(r * 0.5, 0.22, 8, 0.02).at(0, 0, 0.1).mat('steel_dark')
    return m + sphere(r, 10, 8).at(0, 0, 0.36).glow(colour, strength, 'night')


def gallery(n, pitch=1.45, w=1.15, h=0.95, dark=(), strength=1.7, colour=None) -> Mesh:
    """Windows set deep in the armour, along X: a frame, posts between them, light from the room."""
    long = n * pitch
    m = extrude(rrect(long + 0.9, h + 0.95, 0.3), 0.62, 0.14, holes=[rrect(long + 0.1, h + 0.1, 0.16)]).mat('paint_worn', DARK).worn(1.1)
    for i in range(n):
        x = (i - (n - 1) / 2) * pitch
        pane = slab(x - w / 2, -h / 2, 0.10, x + w / 2, h / 2, 0.12, 0)
        m += pane.mat('mirror') if i in dark else pane.glow(colour or WARM, strength, 'night')
        if i:
            m += slab(x - pitch / 2 - 0.13, -h / 2 - 0.05, 0.05, x - pitch / 2 + 0.13, h / 2 + 0.05, 0.40, 0.04).mat('paint_worn', DEEP)
    return m


def flat_array(side, s0, s1, t0, t1) -> list:
    """A flat sensor array in the plating: rows of dark tiles in a steel frame, a faint light in the seams."""
    p = []
    wide, high = s1 - s0, side.width((s0 + s1) / 2) * (t1 - t0)
    n, k = max(3, round(wide / 0.8)), max(2, round(high / 0.8))
    at = lambda i, j, out: side.at(s0 + (s1 - s0) * i / n, t0 + (t1 - t0) * j / k, out)
    p.append(plate(facing([at(0, 0, -0.16), at(n, 0, -0.16), at(n, k, -0.16), at(0, k, -0.16)], side.normal(s0)), 0.2, 0, '#6fb4e0', 'paint').glow('#5f9fd0', 0.10, 'night'))
    for i in range(n):
        for j in range(k):
            e = 0.055
            q = [at(i + a, j + b, 0.0) for a, b in ((e, e), (1 - e, e), (1 - e, 1 - e), (e, 1 - e))]
            p.append(plate(facing(q, side.normal(s0)), 0.15, 0.05, '#10181f' if (i + j) % 2 else '#141e26', 'paint'))
    rim = [at(0, 0, 0.02), at(n, 0, 0.02), at(n, k, 0.02), at(0, k, 0.02)]
    for q, r in zip(rim, rim[1:] + rim[:1]):
        p.append(bar([q, r], 0.34, 0.30, r=0.06).mat('paint_worn', STEEL))
    return p


def turret() -> Mesh:
    """Point defence: two short barrels in a low house that turns all the way round, its eye between them."""
    m = lathe([(2.55, 0), (2.55, 0.35), (2.25, 0.6), (0, 0.6)], 40, 30).mat('paint_worn', DARK).worn(1.1)
    house = Hull([(-2.0, 1.05, 0.55, 1.35, 0.1, 0.35), (-0.7, 1.75, 0.55, 2.25, 0.1, 0.75), (1.0, 1.75, 0.55, 2.25, 0.1, 0.75), (2.0, 1.25, 0.55, 1.55, 0.1, 0.5)])
    m += house.core(0.0, PALE, 'paint')
    for s in (-1, 1):
        m += slab(-3.0, s * 0.72 - 0.27, 1.02, -0.6, s * 0.72 + 0.27, 1.60, 0.10).mat('paint_worn', DARK).worn(1.2)
        m += slab(-5.1, s * 0.72 - 0.13, 1.16, -2.9, s * 0.72 + 0.13, 1.46, 0.05).mat('steel_dark')
        m += slab(-5.3, s * 0.72 - 0.19, 1.10, -4.7, s * 0.72 + 0.19, 1.52, 0.06).mat('paint_worn', '#454f55')
        for x in (0.1, 0.45, 0.8):
            m += slab(x - 0.09, s * 1.45 - 0.22, 1.80, x + 0.09, s * 1.45 + 0.22, 2.02, 0.03).rx(-s * 0).mat('steel_dark')
    m += slab(-1.0, -0.42, 2.18, 0.9, 0.42, 2.34, 0.05).mat('paint_worn', BAND)
    return m + lens(0.24, 0.35).ry(-90).at(-1.72, 0, 1.52)


def emitter() -> Mesh:
    """The comms emitter: a round plate that steers its beam by itself, flush in her back."""
    m = lathe([(2.35, 0), (2.35, 0.42), (2.15, 0.6), (1.95, 0.6), (1.85, 0.40), (0, 0.40)], 44, 30).mat('paint_worn', DARK).worn(1.1)
    for r in (0.42, 0.84, 1.26, 1.68):
        n = max(6, round(2 * math.pi * r / 0.44))
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (r > 1)) / n
            m += slab(-0.17, -0.18, 0.40, 0.17, 0.18, 0.47, 0.03).mat('plate').rz(math.degrees(a)).at(r * math.cos(a), r * math.sin(a), 0)
    m += lathe([(1.93, 0.55), (1.93, 0.615), (1.88, 0.615), (1.88, 0.55)], 44, 30).glow(COLD, 1.8, 'night')
    return m


def collar() -> Mesh:
    """Where another ship or a station takes hold of her: a ring round a hatch."""
    m = lathe([(1.30, 0), (1.75, 0), (1.75, 0.30), (1.60, 0.42), (1.38, 0.42), (1.30, 0.30), (1.30, 0)], 32, 35).mat('paint_worn', '#454f55').worn(1.3)
    m += cyl(1.30, 0.10, 32, 0.03).mat('paint_worn', DARK) + cyl(0.95, 0.10, 28, 0.03).at(0, 0, 0.1).mat('paint_worn', STEEL)
    for i in range(4):
        m += slab(1.30, -0.22, 0.30, 1.72, 0.22, 0.50, 0.04).mat('paint_worn', MARK).worn(1.3).rz(45 + 90 * i)
    return m


def jets() -> Mesh:
    """What turns her: four slots in a block that lies flush."""
    m = extrude(rrect(2.7, 1.7, 0.3), 0.16, 0.06).mat('paint_worn', '#3a454c').worn(1.2)
    for x in (-0.84, -0.28, 0.28, 0.84):
        m += slab(x - 0.17, -0.55, 0.13, x + 0.17, 0.55, 0.17, 0).mat('paint', '#0c1013')
    return m


def lens(r=0.5, deep=0.5) -> Mesh:
    """An optical head: a barrel, a hood, and glass that mirrors the sky."""
    m = lathe([(r * 1.25, 0), (r * 1.25, deep * 0.5), (r * 1.05, deep * 0.62), (r * 1.05, deep), (r * 0.88, deep), (r * 0.84, deep * 0.72), (0, deep * 0.72)], 22, 35).mat('paint_worn', '#3c4345')
    return m + lathe([(r * 0.84, 0.0), (r * 0.6, 0.05), (r * 0.3, 0.075), (0, 0.08)], 22, 60).at(0, 0, deep * 0.70).mat('mirror')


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
