"""The big things on the frontier, for the opening film and for whoever meets them later: a Hegemony
warship, what is left of a cruiser from the war, and the fort our ship is based at. content/vessels.yaml
says which there are and what they are called.

They are modelled smaller than they are and grown at the end (grown()), so that a pipe along a big ship
costs no more than one along a small one. Sizes in the comments are the real ones.
"""
from __future__ import annotations

import copy
import math
import os

import numpy as np
import yaml

from kit.graphics import decal
from kit.materials import MATERIALS
from kit.mesh import Mesh, bar, cyl, extrude, lathe, pipe, rrect, slab, srgb
from kit.parts import loft, mouth, rng
from kit.paths import CONTENT
from ships.hull import (
    BAND, DARK, DEEP, GUTS, MARK, PALE, STEEL, WARM, Hull, Shell, collar, emitter, ends, finish, flat_array, gallery, lens, mark, nav_light, on, plates, shade, shrunk, trench, turret, unit,
)

FACETS = ('stbd', 'stbd_up', 'deck', 'port_up', 'port', 'port_low', 'belly', 'stbd_low')


def grown(parts, k: float) -> Mesh:
    """All of it, `k` times as big, its surfaces' wear and dents somewhat finer than that."""
    m = Mesh.join([q for q in parts if q is not None and len(q.p)])
    pictures = decal('number:1').m[0]
    m.uv = np.where((m.m == pictures)[:, None], m.uv, m.uv * k * 0.7)
    return m.scale(k)


def grown_lamps(lamps, k: float) -> list:
    return [(*(np.asarray(q, float) * k for q in one[:3]), *one[3:]) for one in lamps]


# ---- A Hegemony warship ----------------------------------------------------------------------------


# Half of her outline at each station, from the keel's edge up to the crest's: (x, half width, z).
_JAWS = [
    [(9.0, 0.30, -11.0), (17.0, 0.45, -6.6), (25.5, 0.60, 0.4), (31.0, 0.70, 6.4), (31.0, 0.70, 9.6), (26.0, 0.60, 16.4), (14.5, 0.45, 24.6), (0.0, 0.30, 31.5)],
    [(20.0, 1.2, -11.2), (27.0, 3.1, -5.8), (34.0, 4.7, 0.8), (39.0, 5.5, 6.3), (39.0, 5.5, 9.7), (35.0, 4.6, 17.0), (25.0, 2.9, 25.6), (13.0, 1.0, 32.6)],
    [(44.0, 1.9, -9.4), (48.0, 5.2, -4.8), (51.0, 7.2, 1.2), (53.0, 7.9, 6.2), (53.0, 7.9, 9.8), (51.0, 7.1, 16.2), (47.0, 5.0, 23.2), (41.0, 1.7, 28.6)],
    [(82.0, 1.9, -4.6), (80.0, 4.7, -1.8), (79.0, 6.3, 2.8), (78.0, 6.9, 6.4), (78.0, 6.9, 9.6), (79.0, 6.2, 13.8), (80.0, 4.6, 18.2), (82.0, 1.8, 21.2)],
    [(112.0, 1.7, -0.6), (112.0, 3.9, 0.9), (112.0, 5.1, 3.8), (112.0, 5.5, 6.6), (112.0, 5.5, 9.4), (112.0, 5.0, 12.2), (112.0, 3.8, 15.1), (112.0, 1.7, 16.6)],
]
_AT = (0.0, 20.0, 45.0, 80.0, 112.0)
_RED = '#ff4a26'


def blade(name, painted=False):
    """A Hegemony cruiser, 230 m: a pair of jaws, tall and black, the upper one hanging over the lower. The
    Republic's ships come to a point ahead, hers taper to the stern. A yard with money built her in one
    go: nothing on her is patched and hardly anything shows. Where she is open she glows red."""
    dark, seam = '#1d2226', '#0e1012'
    half = 8
    ring = lambda k: [(x - _AT[k], y, z) for x, y, z in _JAWS[k]] + [(x - _AT[k], -y, z) for x, y, z in reversed(_JAWS[k])]
    names = [f'stbd_{i}' for i in range(half - 1)] + ['crest'] + [f'port_{i}' for i in reversed(range(half - 1))] + ['keel']
    body = Shell(names, [(_AT[k], ring(k)) for k in range(len(_AT))])
    p = [body.core(0.42, seam, x0=12.0)]
    lamps = []
    sides = lambda i: ((body.side(f'stbd_{i}'), 1, lambda q: q), (body.side(f'port_{i}'), -1, lambda q: 1 - q))
    gills = (58.0, 75.0)
    shades = (0.10, -0.10, 0.04, 0, 0.04, -0.10, 0.10)
    for i in range(half - 1):
        for s, way, t in sides(i):
            if i == 3:  # the open seam along her middle, and what burns in it
                p += trench(s, 2.0, 111.5, 0.06, 0.94, 520 + way, 0.55, 2.6, 0.9, ('#2c3236', '#21262a', '#343b3f', '#2a2f33'), '#1b2024')
                xs = [2.0, *(q for q in s.xs if 2 < q < 111), 111.0]
                p.append(bar([s.at(x, 0.5, -0.62) for x in xs], 0.5, 0.10, r=0).glow(_RED, 1.5, 'night'))
                for rim in (0, 1):
                    xs = [0.2, *(q for q in s.xs if 0.2 < q < 111.9), 111.9]
                    p.append(bar([s.at(x, rim, 0.0) for x in xs], 0.42, 0.42, r=0.08).mat('paint_worn', shade(dark, 0.14)).worn(0.6))
                continue
            # Gills behind her shoulders: slats swept back, the heat of a reactor twice the size of ours between them.
            open_ = i in (1, 2, 4, 5)
            for k, (a, b) in enumerate(((0.05, gills[0]), (gills[1], 111.95)) if open_ else ((0.05, 111.95),)):
                p += clean(plates(s, a, b, 0, 1, 1, (8, 16), 500 + 10 * i + k, 0.42, 0.07, shade(dark, shades[i]), rough=0.02, odd=0, mat='paint', bevel=0.05), shade(dark, shades[i]))
            n = 13
            for j in range(n if open_ else 0):
                x = gills[0] + (gills[1] - gills[0]) * (j + 0.5) / n
                lean = 0.8 if i > 3 else -0.8
                p.append(bar([s.at(x - lean * way, 0.02, -0.10), s.at(x + lean * way, 0.98, -0.10)], 0.62, 0.55, r=0.10).mat('paint_worn', shade(dark, 0.02)).worn(0.4))
                if j:
                    x -= (gills[1] - gills[0]) / n / 2
                    p.append(bar([s.at(x - lean * way, 0.04, -0.36), s.at(x + lean * way, 0.96, -0.36)], 0.34, 0.06, r=0).glow(_RED, 1.0, 'day'))
    for f in ('crest', 'keel'):
        p += clean(plates(body.side(f), 0.05, 111.95, 0, 1, 1, (8, 14), 560 + len(f), 0.4, 0.07, shade(dark, 0.14), rough=0.02, odd=0, mat='paint', bevel=0.05), shade(dark, 0.14))
    # The edge she shows you: bare steel, from each tip down into the throat.
    for line in (_JAWS[0][3::-1], _JAWS[0][4:]):
        path = [np.array([x, 0, z]) for x, _, z in line]
        path[0] = path[0] + (2.0, 0, 0)
        p.append(edge(path, [0.95, 0.9, 0.75, 0.22]).mat('paint_worn', '#565f66').worn(0.9))
    # In her throat the lance, and three eyes over it.
    for k, (x0, x1, w, h) in enumerate(((13.0, 33.0, 1.8, 2.0), (16.0, 17.6, 2.5, 2.7), (20.4, 22.0, 2.5, 2.7), (24.8, 34.0, 2.9, 3.1))):
        p.append(extrude(rrect(h, w, 0.35), x1 - x0, 0.12, holes=[rrect(1.0, 0.8, 0.15)] if k == 0 else [rrect(1.6, 1.4, 0.2)]).ry(-90).at(x1, 0, 8.0).mat('paint_worn', shade(dark, 0.06 + 0.08 * (k in (1, 2)))).worn(0.7))
    p.append(slab(18.0, -0.45, 7.4, 18.1, 0.45, 8.6, 0).glow(_RED, 6, 'night'))
    for y in (-0.72, 0, 0.72):
        p.append(lens(0.28, 0.5).ry(-90).at(26.0, y, 10.7 + 0.3 * (y == 0)))
    # Guns behind shutters, the missiles behind theirs.
    for i, xs in ((2, (24.0, 33.0, 42.0, 51.0, 83.0, 93.0, 103.0)), (4, (24.0, 33.0, 42.0, 51.0, 83.0, 93.0, 103.0))):
        for x in xs:
            for s, way, t in sides(i):
                p.append(on(shutter(), s, x, t(0.5), 0.02))
    lid = extrude(rrect(1.7, 1.7, 0.2), 0.12, 0.04).mat('paint_worn', shade(dark, -0.3)) + extrude(rrect(1.4, 1.4, 0.16), 0.10, 0.05).at(0, 0, 0.11).mat('paint_worn', shade(dark, 0.10)).worn(0.4)
    for j in range(8):
        for s, way, t in sides(5):
            for q in (0.30, 0.66):
                p.append(on(lid, s, 81.0 + 2.6 * j, t(q), 0.02))
    for s, way, t in sides(5):  # three pale bars: whose she is
        for j in range(3):
            p.append(on(slab(-0.42, -2.4, 0, 0.42, 2.4, 0.02, 0).mat('paint_worn', '#98a09f'), s, 49.0 + 1.9 * j, t(0.5), 0.12, (0, 0, 1)))
    # Cold little lights, all alike.
    for i, q in ((1, 0.94), (5, 0.06)):
        for s, way, t in sides(i):
            for x in np.arange(6, 110, 6.1):
                if not gills[0] - 1 < x < gills[1] + 1:
                    p.append(on(slab(-0.20, -0.06, 0, 0.20, 0.06, 0.04, 0).glow('#ffd8c8', 5, 'night'), s, x, t(q), 0.03))
    # Three drives, one over the other.
    p.append(slab(111.0, -4.6, 0.2, 111.5, 4.6, 15.8, 0).mat('paint', seam))
    for z, w in ((3.2, 7.0), (8.0, 8.6), (12.8, 6.8)):
        p.append(mouth(4.4, w, '#ff9d78', 10, (shade(dark, 0.10), seam, '#0b0c0d')).ry(90).at(112.5, 0, z))
        lamps.append(((111.1, 0, z), (0, w * 0.35, 0), (0, 0, 1.4), '#ff9a70', 42, 0))
    lamps.append(((29.5, 0, 8.0), (0, 1.2, 0), (0, 0, 1.4), _RED, 9, 1))
    return finish(name, 'A Hegemony warship', [grown(p, 2.05)], grown_lamps(lamps, 2.05))


def edge(path, sizes) -> Mesh:
    """An edge of bare metal along a line of points in the ship's middle plane: six-sided, `sizes` how thick."""
    rings = []
    for i, (c, r) in enumerate(zip(path, sizes)):
        d = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        n = np.cross(d, (0, 1, 0))
        rings.append(np.array([c + n * r * math.cos(q) + np.array((0, 0.72, 0)) * r * math.sin(q) for q in np.arange(6) * math.pi / 3]))
    m = loft(rings, True, 30)
    return m if _outward(m) else loft(rings[::-1], True, 30)


def _outward(m: Mesh) -> bool:
    """Whether a closed shape's faces look out of it."""
    a, b, c = (m.p[m.t[:, i]] - m.p.mean(0) for i in range(3))
    return float((np.cross(a, b) * c).sum()) > 0


def shutter() -> Mesh:
    """What a gun looks out from: a slot in the armour, two short barrels just inside it."""
    m = extrude([(-2.2, -0.62), (1.7, -0.62), (2.5, 0), (1.7, 0.62), (-2.2, 0.62), (-2.8, 0)], 0.22, 0.08, holes=[[(-1.8, -0.34), (1.45, -0.34), (1.95, 0), (1.45, 0.34), (-1.8, 0.34), (-2.2, 0)]]).mat('paint_worn', '#33393d').worn(0.7)
    m += slab(-2.1, -0.36, 0.01, 1.9, 0.36, 0.03, 0).mat('paint', '#0c0e0f')
    for y in (-0.16, 0.16):
        m += slab(-1.5, y - 0.07, 0.05, 1.2, y + 0.07, 0.17, 0.02).mat('steel_dark')
    return m


def clean(parts, tint) -> list:
    """Armour that somebody looks after: all of one colour, hardly worn."""
    for q in parts:
        q.worn(0.25).c[:] = 0.3 * q.c + 0.7 * srgb(tint)
    return parts


# ---- What is left of a cruiser ---------------------------------------------------------------------


def turned(m: Mesh, about, axis, deg) -> Mesh:
    """Turned round an axis through a point."""
    k, a = unit(axis), math.radians(deg)
    x = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    r = np.eye(3) + math.sin(a) * x + (1 - math.cos(a)) * (x @ x)
    about = np.asarray(about, float)
    return m.at(*-about)._rot(r).at(*about)


def beam(points, w, h, tint) -> Mesh:
    """Girders end to end, plain ones: there are thousands."""
    m = Mesh()
    for a, b in zip(points[:-1], points[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = unit(b - a)
        side = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (0, 1, 0)))
        q = slab(-0.03, -w / 2, -h / 2, float(np.linalg.norm(b - a)) + 0.03, w / 2, h / 2, 0)
        m += q._rot(np.stack([d, side, np.cross(d, side)], 1)).at(*a)
    return m.mat('paint_worn', tint)


def reach(ring, z) -> float:
    """How far to each side there is room inside a ring of corners, at a height; 0 for none."""
    y, h = ring[:, 1], ring[:, 2]
    if not h.min() < z < h.max():
        return 0.0
    n = len(ring)
    cuts = [y[i] + (y[j] - y[i]) * (z - h[i]) / (h[j] - h[i]) for i, j in ((i, (i + 1) % n) for i in range(n)) if (h[i] - z) * (h[j] - z) < 0]
    return max(cuts, default=0.0)


def blasted(parts, harm, seed) -> list:
    """What a hit left of the things that sat on a hull: `harm(point)` is how badly it was hit there, from
    0 (whole) to 1 (gone). Plates were torn off or peeled back, long things end where it broke."""
    g = rng(seed)
    slope = lambda c: np.array([harm(c + d) - harm(c - d) for d in np.eye(3) * 0.4])
    p = []
    for q in parts:
        c = q.p.mean(0)
        if np.ptp(q.p[:, 0]) > 7:
            k = np.array([harm(v) for v in q.p[q.t].mean(1)]) < 0.30 + 0.25 * float(g.random())
            if k.any():
                used, t = np.unique(q.t[k], return_inverse=True)
                p.append(Mesh(q.p[used], q.n[used], q.uv[used], t.reshape(-1, 3), q.m[used], q.c[used], q.e[used], q.g[used]))
            continue
        h = harm(c) + float(g.uniform(-0.20, 0.20))
        if h > 0.42:
            continue
        if h > 0.08:  # held by the edge that is furthest from where it was hit
            n = unit(np.cross(q.p[1] - q.p[0], q.p[3 % len(q.p)] - q.p[0]))
            way = slope(c)
            way -= n * (way @ n)
            if np.linalg.norm(way) > 1e-3 and np.linalg.norm(n) > 0.5:
                way = unit(way)
                turned(q, c + way * ((q.p - c) @ way).min(), np.cross(way, n), float(g.uniform(20, 150)) * (h + 0.05))
        p.append(q)
    return p


def bones(hull: Shell, x0, x1, harm, seed, decks, fork=-1e9) -> list:
    """What shows of a hull where its armour is gone: bare ribs, stringers, ragged decks and the rooms between
    them. Ahead of `fork` she is two prongs, with nothing between them."""
    g = rng(seed)
    p = []
    n = len(hull.names)
    half = n // 2
    whole = [(i, (i + 1) % n) for i in range(n)]
    split = [(i, i + 1) for i in range(half - 1)] + [(half - 1, 0)] + [(i, i + 1) for i in range(half, n - 1)] + [(n - 1, half)]
    # Ribs, whole where the hull is, broken where it is not.
    for x in np.arange(x0 + 1.3, x1 - 0.6, 1.9):
        ring = shrunk(hull.ring(x), 0.50)
        for i, j in split if x < fork else whole:
            a, b = ring[i], ring[j]
            h = harm((a + b) / 2) + float(g.uniform(-0.3, 0.3))
            if h > 0.95 or np.linalg.norm(b - a) < 0.3:
                continue
            if h > 0.5:
                c = a + (b - a) * float(g.uniform(0.3, 0.7))
                p.append(beam([a, c, c + (b - a) * 0.15 + g.normal(size=3) * 0.55], 0.24, 0.36, '#3b4146'))
            else:
                p.append(beam([a, b], 0.24, 0.36, '#3b4146'))
    # Stringers between them, their ends peeled.
    for i, j in whole:
        for off in (0.0, 0.33, 0.66):
            line = []
            for x in np.arange(max(x0, fork) + 1.0, x1, 1.2):
                r = shrunk(hull.ring(x), 0.38)
                at = r[i] + (r[j] - r[i]) * off
                if harm(at) > 0.66 + 0.28 * math.sin(i * 7 + off * 5):
                    if len(line) > 1:
                        break
                    line = []
                    continue
                line.append(at)
            if len(line) > 2:
                end = np.array(line[-1])
                away = unit((end - hull.ring(end[0]).mean(0)) * (0, 1, 1))
                curl = [end]
                for k in range(3):
                    curl.append(curl[-1] + np.r_[float(g.uniform(0.3, 1.0)), 0, 0] + away * float(g.uniform(-0.1, 0.45)) * (k + 1) + g.normal(size=3) * 0.12)
                p.append(beam([*line[:1], *line[3:-1:4], *curl], 0.15, 0.20, '#454c51'))
    # The decks, in strips that end where they were torn, and walls across the rooms.
    x0 = max(x0, fork)
    wide = max(float(r[:, 1].max()) for r in hull.rings)
    rings = {}

    def room(x, z):
        k = round(x, 1)
        if k not in rings:
            rings[k] = shrunk(hull.ring(k), 0.5)
        return reach(rings[k], z)

    for z in decks:
        for y in np.arange(-math.ceil(wide / 0.9) * 0.9, wide, 0.9):
            x = x0 + 0.8
            while x < x1 - 1:
                e = min(x + float(g.uniform(1.4, 3.0)), x1 - 0.5)
                h = harm(np.array([(x + e) / 2, y, z])) + float(g.uniform(-0.18, 0.18))
                if h < 0.7 and min(room(x, z), room(e, z)) > max(abs(y), abs(y + 0.88)):
                    q = slab(x, y, z - 0.09, e, y + 0.88, z, 0).mat('paint_worn', '#434947')
                    if h > 0.38:
                        turned(q, (x, y, z), (g.uniform(-0.4, 0.4), 1, 0), float(g.uniform(-15, 60)) * h)
                    p.append(q)
                x = e + 0.02
        for x in np.arange(x0 + 3.5, x1 - 1, 3.7):
            for y in np.arange(-9.5, 9.5, 1.9):
                h = harm(np.array([x, y, z + 1.0])) + float(g.uniform(-0.25, 0.25))
                if h > 0.7 or min(room(x, z), room(x, z + 1.9)) < max(abs(y), abs(y + 1.9)):
                    continue
                door = [[(0.55, 0.04), (1.05, 0.04), (1.05, 1.04), (0.55, 1.04)]] if g.random() < 0.5 else []
                q = extrude([(0, 0), (1.88, 0), (1.88, 1.95), (0, 1.95)], 0.07, 0, holes=door).rx(90).rz(90).at(x, y, z).mat('paint_worn', ['#717a6d', '#656d65', '#7c7c70'][int(g.integers(3))])
                if h > 0.4:
                    turned(q, (x, y + 0.9, z), (0, 1, float(g.uniform(-0.3, 0.3))), float(g.uniform(-50, 50)) * h)
                p.append(q)
    return p


def debris(n, middle, spread, seed, tint) -> list:
    """Pieces that never went far."""
    g = rng(seed)
    p = []
    for i in range(n):
        k = i % 5
        if k in (0, 1):
            a, b = g.uniform(0.6, 2.6), g.uniform(0.5, 1.6)
            q = extrude([(-a, -b), (a * g.uniform(0.2, 1), -b), (a, b * g.uniform(-0.5, 1)), (-a * g.uniform(0.1, 1), b)], 0.16, 0.03).mat('hull', shade(tint, float(g.uniform(-0.35, 0.0)))).worn(1.3)
        elif k == 2:
            a = g.uniform(1.2, 3.4)
            q = beam([(-a, 0, 0), (0, float(g.uniform(-0.6, 0.6)), 0), (a, 0, 0)], 0.2, 0.2, '#454b49')
        elif k == 3:
            q = slab(-0.5, -0.3, -0.25, 0.5, 0.3, 0.25, 0.04).mat('paint_worn', ['#4a5545', '#474e56', '#565040'][int(g.integers(3))]).worn(1.3)
        else:
            q = pipe([(-1.4, 0, 0), (0, 0.3, 0.2), (0.7, 1.1, 0.2)], 0.09, 0.5, 6).mat('galv')
        q.rx(float(g.uniform(0, 360))).ry(float(g.uniform(0, 360))).rz(float(g.uniform(0, 360)))
        p.append(q.at(*(np.asarray(middle) + g.normal(size=3) * spread)))
    return p


# She was our own ship's bigger sister (patrol.py), longer and lower: what a metre of ours is on her, along,
# across and up, in the size she is modelled at. Her bow is at 0.
_SISTER = np.array([0.76, 0.66, 0.62])


def hulk(name, painted=False):
    """The forward two thirds of an old Republic cruiser, 140 m, with the forked bow that our own ship has, and
    what has stayed with her for thirty-eight years: her stern, a drive pod. One hit took half of her port
    prong, the other went in behind it and broke her back."""
    from ships import patrol as ours

    here = lambda q: (np.asarray(q, float) + (27, 0, 0)) * _SISTER
    moved = lambda parts: [q.at(27, 0, 0).scale(*_SISTER) for q in parts]
    hull = copy.copy(ours.BODY)
    hull.xs, hull.rings = [float(here((x, 0, 0))[0]) for x in hull.xs], [here(r) for r in hull.rings]
    fork = float(here((ours.FORK, 0, 0))[0])
    decks = [z * _SISTER[2] for z in (0.4, 3.5, 7.0, 10.5)]
    # Ahead of the break, and behind it.
    end = lambda c: (c[0] - 50.0) / 15.0 + 0.12 * math.sin(c[1] * 1.7) + 0.10 * math.cos(c[2] * 1.3)
    hit = lambda c: 1.40 - float(np.linalg.norm((np.asarray(c) - (31.0, -8.0, 3.4)) / (7.4, 5.6, 4.4)))
    prong = lambda c: (11.0 - c[0]) / 5.0 + 0.15 * math.sin(c[2] * 2.1) if c[1] < 0 and c[0] < fork else 0.0
    harm = lambda c: max(0.0, end(c), hit(c), prong(c))
    aft_harm = lambda c: max(0.0, (81.0 - c[0]) / 9.0 + 0.12 * math.sin(c[1] * 1.9 + c[2]))
    armour = moved(ours.hull()[3:])  # without what is under the plates: that is what bones() is for
    where = [q.p[:, 0].mean() for q in armour]
    bow = armour + moved(ours.prongs() + ours.array() + ours.brow() + ours.windows() + ours.cells() + ours.bay_door())
    p = blasted([q.copy() for q in bow], harm, 600) + bones(hull, 0.4, 64, harm, 610, decks, fork)
    p.append(turned(turret().scale(0.7), (0, 0, 0), (0.6, 0.4, 0), 17).rz(130).at(*here((44.1, 0, 15.4))))
    stbd, port = hull.side('stbd_wall'), hull.side('port_wall')
    for side in (stbd, port):
        x, _, z = here((28.4, 0, 11.2))
        p.append(on(letters('209', 2.0, 0.015, '#aeada0'), side, *side.find(x, z), 0.09, (0, 0, 1)))
    # Pipes and cables out of the break.
    g = rng(640)
    for i in range(38):
        y, z = float(g.uniform(-6.6, 6.6)), float(g.uniform(-0.6, 7.4))
        a = np.array([float(g.uniform(49, 54)), y, z])
        b = a + (float(g.uniform(2, 6)), float(g.normal()) * 0.7, float(g.normal()) * 0.7)
        c = b + (float(g.uniform(0.5, 4)), float(g.normal()) * 1.8, float(g.normal()) * 1.8)
        p.append(pipe([a, b, c], float(g.choice([0.05, 0.08, 0.13])), 1.2, 6).mat(*[('galv', None), ('rubber_flat', '#1c1e20'), ('paint_worn', '#7a6b4a')][i % 3]))
    # The stern, turned away, with one of its pods; the other drifts by itself.
    x1 = float(here((ours.END, 0, 0))[0])
    tail = [q for q, x in zip(armour, where) if x > 70 and np.ptp(q.p[:, 0]) < 30] + moved(ours.stern() + ours.fins())
    q = blasted(tail, aft_harm, 660) + bones(hull, 71, x1 - 1, aft_harm, 670, decks) + moved(ours.pod(1))
    p.append(turned(Mesh.join(q).at(-84, 0, -3), (0, 0, 0), (0.25, 0.35, 1), 31).at(84, 8.0, -7.5))
    lost = Mesh.join(moved(ours.pod(-1)))
    p.append(turned(lost.at(*-lost.p.mean(0)), (0, 0, 0), (0.5, 1, 0.3), 74).at(44, -27, -10))
    p += debris(70, (64, 1.5, 1.5), (6.5, 7, 5), 670, '#3f474e')
    p += debris(34, (31, -15.0, 3), (4.6, 3.4, 3.6), 680, '#3f474e')
    p += debris(16, (5, -7.5, 3), (3.4, 2.2, 2.2), 690, '#3f474e')
    m = Mesh.join(p)
    # Soot where it burned, for as long as there was air to burn. No light has burned in her since.
    k = np.array([max(0.0, min(1.0, 1.25 * harm(c))) if c[0] < 66 and c[1] > -18 else 0.4 for c in m.p])
    m.c *= (0.88 - 0.58 * k * (0.75 + 0.25 * np.sin(m.p[:, 0] * 2.1 + m.p[:, 2] * 1.7)))[:, None]
    m.c = 0.62 * m.c + 0.38 * m.c.mean(1, keepdims=True) * np.array([1.06, 1.0, 0.92])
    m.m[m.m == MATERIALS['paint']['index']] = MATERIALS['hull']['index']
    m.g[:, 1] = 0
    return finish(name, 'A wreck', [grown([m], 2.1)])


# ---- The fort --------------------------------------------------------------------------------------

# Letters and numbers: strokes on a grid six high and four wide.
_BAR = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
_UP, _RIGHT, _TOP, _MID, _LOW = _BAR(0, 0, 1, 6), _BAR(3, 0, 4, 6), _BAR(0.9, 5, 3.6, 6), _BAR(0.9, 2.6, 3.2, 3.5), _BAR(0.9, 0, 3.6, 1)
STROKES = {
    'A': [_BAR(0, 0, 1, 5.4), _BAR(3, 0, 4, 5.4), _BAR(0.5, 5, 3.5, 6), _BAR(0.9, 2, 3.1, 2.9)],
    'B': [_UP, _TOP, _MID, _LOW, _BAR(3, 3.4, 3.9, 5.5), _BAR(3, 0.5, 4, 2.8)],
    'C': [_BAR(0, 0.5, 1, 5.5), _BAR(0.5, 5, 4, 6), _BAR(0.5, 0, 4, 1)],
    'D': [_UP, _BAR(0.9, 5, 3.4, 6), _BAR(0.9, 0, 3.4, 1), _BAR(3, 0.6, 4, 5.4)],
    'E': [_UP, _BAR(0.9, 5, 4, 6), _MID, _BAR(0.9, 0, 4, 1)],
    'F': [_UP, _BAR(0.9, 5, 4, 6), _MID],
    'G': [_BAR(0, 0.5, 1, 5.5), _BAR(0.5, 5, 4, 6), _BAR(0.5, 0, 4, 1), _BAR(3, 0.9, 4, 3.2), _BAR(2, 2.4, 3.1, 3.2)],
    'H': [_UP, _RIGHT, _BAR(0.9, 2.5, 3.1, 3.5)],
    'I': [_BAR(1.5, 0, 2.5, 6)],
    'J': [_BAR(3, 0.6, 4, 6), _BAR(0.4, 0, 3.5, 1), _BAR(0, 0.6, 1, 2)],
    'K': [_UP, [(1, 2.6), (2.1, 2.6), (4, 6), (2.9, 6)], [(1.4, 3.2), (2.9, 0), (4, 0), (2.2, 3.8)]],
    'L': [_UP, _BAR(0.9, 0, 4, 1)],
    'M': [_UP, _RIGHT, [(0.9, 6), (0.9, 4.5), (2, 2.4), (2, 4.0)], [(3.1, 6), (2, 4.0), (2, 2.4), (3.1, 4.5)]],
    'N': [_UP, _RIGHT, [(0.9, 6), (0.9, 4.2), (3.1, 0), (3.1, 1.8)]],
    'O': [_BAR(0, 0.5, 1, 5.5), _BAR(3, 0.5, 4, 5.5), _BAR(0.5, 5, 3.5, 6), _BAR(0.5, 0, 3.5, 1)],
    'P': [_UP, _TOP, _BAR(0.9, 2.3, 3.6, 3.3), _BAR(3, 2.7, 4, 5.6)],
    'R': [_UP, _TOP, _BAR(0.9, 2.5, 3.6, 3.5), _BAR(3, 3, 4, 5.6), [(1.7, 2.6), (2.9, 0), (4, 0), (2.9, 2.6)]],
    'S': [_BAR(0.4, 5, 4, 6), _BAR(0, 3.1, 1, 5.5), _BAR(0.4, 2.6, 3.6, 3.5), _BAR(3, 0.5, 4, 3), _BAR(0, 0, 3.6, 1)],
    'T': [_BAR(1.5, 0, 2.5, 5.1), _BAR(0, 5, 4, 6)],
    'U': [_BAR(0, 0.5, 1, 6), _BAR(3, 0.5, 4, 6), _BAR(0.5, 0, 3.5, 1)],
    'V': [[(0, 6), (1.4, 0), (2.4, 0), (1.05, 6)], [(4, 6), (2.6, 0), (1.6, 0), (2.95, 6)]],
    'W': [_UP, _RIGHT, [(0.9, 0), (0.9, 1.5), (2, 3.6), (2, 2.0)], [(3.1, 0), (2, 2.0), (2, 3.6), (3.1, 1.5)]],
    'X': [[(0, 0), (1.1, 0), (4, 6), (2.9, 6)], [(2.9, 0), (4, 0), (1.1, 6), (0, 6)]],
    'Y': [_BAR(1.5, 0, 2.5, 3), [(0, 6), (1.5, 2.7), (2.4, 3.2), (1.1, 6)], [(4, 6), (2.5, 2.7), (1.6, 3.2), (2.9, 6)]],
    'Z': [_BAR(0, 5, 4, 6), _BAR(0, 0, 4, 1), [(0, 0.9), (1.2, 0.9), (4, 5.1), (2.8, 5.1)]],
}
STROKES |= {
    '0': STROKES['O'],
    '1': [_BAR(1.5, 0, 2.5, 6), [(0.4, 4.4), (1.6, 5.0), (1.6, 6), (0.4, 5.2)]],
    '2': [_BAR(0, 5, 3.6, 6), _BAR(3, 3.1, 4, 5.5), _BAR(0.4, 2.6, 3.6, 3.5), _BAR(0, 0.5, 1, 3), _BAR(0, 0, 4, 1)],
    '3': [_BAR(0, 5, 3.6, 6), _BAR(3, 0.5, 4, 5.5), _BAR(1, 2.6, 3.2, 3.5), _BAR(0, 0, 3.6, 1)],
    '4': [_BAR(0, 2.2, 1, 6), _BAR(0.9, 2.2, 3.2, 3.1), _RIGHT],
    '5': [_BAR(0, 5, 4, 6), _BAR(0, 3, 1, 5.2), _BAR(0, 2.6, 3.6, 3.5), _BAR(3, 0.5, 4, 3), _BAR(0, 0, 3.6, 1)],
    '6': [_BAR(0, 0.5, 1, 5.5), _BAR(0.4, 5, 4, 6), _BAR(0.9, 2.6, 3.6, 3.5), _BAR(3, 0.5, 4, 3), _BAR(0.4, 0, 3.6, 1)],
    '7': [_BAR(0, 5, 4, 6), [(1.0, 0), (2.1, 0), (4, 5.2), (2.9, 5.2)]],
    '8': [_BAR(0, 0.5, 1, 2.8), _BAR(0, 3.3, 1, 5.5), _BAR(3, 0.5, 4, 2.8), _BAR(3, 3.3, 4, 5.5), _BAR(0.4, 5, 3.6, 6), _BAR(0.4, 2.6, 3.6, 3.5), _BAR(0.4, 0, 3.6, 1)],
    '9': [_BAR(3, 0.5, 4, 5.5), _BAR(0.4, 5, 3.6, 6), _BAR(0.4, 2.6, 3.1, 3.5), _BAR(0, 3, 1, 5.5), _BAR(0, 0, 3.6, 1)],
}
STROKES['Q'] = [*STROKES['O'], [(2, 1.8), (3.4, -0.5), (4.4, -0.5), (3, 1.8)]]


def letters(text, high, deep=0.12, tint='#b9b8ab') -> Mesh:
    """Steel letters lying on Z = 0, their middle at the origin, X to the right and Y up; thin ones pass
    for paint."""
    m, x = Mesh(), 0.0
    for c in text.upper():
        for q in STROKES.get(c, []):
            m += extrude([(x + a, b) for a, b in q], deep * 6 / high, min(0.05, deep)).mat('paint_worn', tint).worn(1.3)
        x += 5.2 if c != ' ' else 3.4
    return m.at(-(x - 1.2) / 2, -3, 0).scale(high / 6)


def called(name) -> str:
    """What content/vessels.yaml calls it."""
    with open(os.path.join(CONTENT, 'vessels.yaml'), encoding='utf8') as f:
        return next(one['name'] for one in yaml.safe_load(f)['others'] if one['id'] == name)


def fort(name, painted=False):
    """A naval station on the frontier, 300 m: a citadel of the fleet's armour driven through a rock like a blade
    through a fist. Its low roof lies on top, the point with the reactor sticks out below, and a harbour with two
    docking arms hangs on the side. Its guns date from the war."""
    from ships.others import boulder

    TOP = 13.0

    def level(q):
        x, y, z = q.T
        q[:, 1] = np.where((y < -18.6) & (abs(x) < 18.4) & (z > -6.6) & (z < 10.2), -18.6, y)  # hewn out for the harbour
        q[:, 2] = np.where(z > TOP - 1, TOP - 1 + (z - TOP + 1) * 0.10, z)
        return q

    p = [boulder(76, 17, 60, level)]
    g = rng(700)
    how = dict(thick=0.4, gap=0.07, mat='paint', rough=0.04, odd=0.05, bevel=0.05, close=True)

    def block(hull, seed, tints, rows=1, long=(3.0, 7.0), holes={}, inset=0.35):
        """A hull and its armour: `tints` for its sides, its roof and what looks down."""
        tint = lambda f: tints[2] if 'low' in f or f == 'belly' else tints[1] if f == 'deck' or 'up' in f else tints[0]
        return [hull.core(inset, DEEP)] + [
            q for k, f in enumerate(FACETS) for q in plates(hull.side(f), hull.st[0][0] + 0.03, hull.st[-1][0] - 0.03, 0, 1, rows if f in ('stbd', 'port', 'deck') else 1, long, seed + k, tint=tint(f), holes=holes.get(f, ()), **how)]

    GREY = (STEEL, PALE, DARK)
    # ---- The citadel on top: walls that lean back, a roof that nothing stands on.
    half = lambda a, b, c: [a, b, c, *((q[0], -q[1], q[2]) for q in (c, b, a))]
    keep = Shell(('stbd', 'stbd_roof', 'deck', 'port_roof', 'port', 'floor'), [
        (-21, half((0, 5.6, 11.4), (1.2, 4.7, 13.7), (1.6, 2.4, 14.0))),
        (-12, half((0, 9.6, 11.4), (0.6, 7.4, 17.4), (1.0, 3.2, 18.4))),
        (-3, half((0, 10.8, 11.4), (0, 8.2, 19.4), (0, 3.4, 20.9))),
        (9, half((0, 10.8, 11.4), (0, 8.0, 19.2), (0, 3.4, 20.5))),
        (18, half((0, 8.8, 11.4), (-0.6, 6.6, 16.4), (-1.0, 3.0, 17.2))),
        (22, half((0, 6.4, 11.4), (-1.0, 5.2, 13.6), (-1.6, 2.6, 13.9))),
    ])
    p.append(keep.core(0.4, DEEP))
    p += ends(keep.ring(-21), -1, DARK, thick=0.4, bevel=0.05, mat='paint') + ends(keep.ring(22), 1, DARK, thick=0.4, bevel=0.05, mat='paint')
    wall = lambda f: (lambda q: q) if f.startswith('stbd') else (lambda q: 1 - q)
    lit = [(-5.6, 0.20, 9), (0.4, 0.20, 9), (6.4, 0.20, 9), (-4.6, 0.46, 9), (1.4, 0.46, 9), (7.0, 0.46, 7), (-2.6, 0.74, 9), (3.4, 0.74, 9)]
    slit = (-15.6, -13.4)
    for i, (a, b, tint, roof) in enumerate(((-20.95, -10.6, STEEL, PALE), (-10.6, -10.2, MARK, MARK), (-10.2, -7.6, BAND, BAND), (-7.6, 11.6, STEEL, PALE), (12.4, 21.95, STEEL, shade(PALE, -0.1)))):
        for f in ('stbd', 'port'):
            t = wall(f)
            p += plates(keep.side(f), a, b, 0, 1, 1 if i in (1, 2) else 3, (3.5, 8), 720 + i, tint=shade(tint, -0.08), holes=[(x - 2.35, x + 2.35, *sorted((t(q - 0.055), t(q + 0.055)))) for x, q, _ in lit] if i == 3 else (), **how)
            p += plates(keep.side(f + '_roof'), a, b, 0, 1, 1, (3.5, 8), 730 + i, tint=roof, holes=[(*slit, 0, 1)], **how)
        if i < 3:
            p += plates(keep.side('deck'), a, b, 0, 1, 1, (3.5, 8), 740 + i, tint=roof, holes=[(*slit, 0, 1)], **how)
    for x in np.arange(-3.6, 3.7, 0.9):  # the watch, under its brow
        f = 'deck' if abs(x) < 3 else 'stbd_roof' if x > 0 else 'port_roof'
        q, t = keep.side(f).find(-13.6, x, 1)
        p.append(on(slab(-0.32, -0.36, 0, 0.32, 0.36, 0.05, 0).glow(WARM, 2.0, 'night'), keep.side(f), q, t, -0.30))
    for x, q, n in lit:
        for f in ('stbd', 'port'):
            p.append(on(gallery(n, 0.46, 0.30, 0.26, dark=[k for k in range(n) if g.random() < 0.3], strength=1.9).scale(1, 1, 0.5), keep.side(f), x, wall(f)(q), -0.14, (0, 0, 1)))
    for f in ('stbd', 'stbd_roof', 'port_roof', 'port'):
        p += trench(keep.side(f), 11.65, 12.35, 0.02, 0.98, 745, 0.4, 0.4, 1.0, GUTS)
    p += trench(keep.side('deck'), -7.4, 21.6, 0.06, 0.94, 746, 0.5, 1.3, 1.3, GUTS)
    for e in (0, 1):
        p.append(bar([keep.side('deck').at(x, e, 0.04) for x in (-7.5, -3, 9, 18, 21.9)], 0.4, 0.4, r=0.06).mat('paint_worn', STEEL))
    p.append(emitter().scale(1.5).at(2.0, 0, 20.35))
    for f in ('stbd_roof', 'port_roof'):  # what sheds the reactor's heat
        side = keep.side(f)
        for x in np.arange(13.2, 20.4, 0.42):
            p.append(bar([side.at(x, 0.12, 0.12), side.at(x, 0.88, 0.12)], 0.12, 0.4, r=0.03).mat('paint_worn', '#2b343a'))
        p += flat_array(side, -2.4, 3.0, 0.2, 0.8)
    for s in (-1, 1):
        p.append(mark('sign:crest', keep.side('stbd' if s > 0 else 'port'), -12.6, 0.52, h=3.6, out=0.06))
    # ---- Four guns on bastions round it.
    for x, y, rz in ((-17, 12.4, 25), (-17, -12.4, -25), (17.5, 13.0, 160), (17.5, -12.6, 200)):
        base = Hull([(-3.4, 2.2, 0, 1.5, 0.1, 0.7), (-2.0, 3.4, 0, 1.9, 0.1, 0.8), (2.0, 3.4, 0, 1.9, 0.1, 0.8), (3.4, 2.2, 0, 1.5, 0.1, 0.7)])
        q = Mesh.join(block(base, 750, GREY, 1, (2.0, 3.5)))
        p.append((q + turret().at(0, 0, 1.75)).rz(rz).at(x, y, 11.9))
        p.append(bar([(x * 0.86, y * 0.86, 12.6), (x * 0.6, y * 0.72, 12.8)], 2.0, 1.1, r=0.15).mat('paint_worn', DARK))
    # ---- What people live and store in: low, half buried, lit.
    for x, y, long, turn in ((-4.0, 16.0, 4.6, 0), (6.5, 17.0, 4.0, 0), (1.0, 20.6, 4.4, 0), (27.0, 3.0, 3.2, 90), (-27.0, 2.0, 3.0, 90)):
        q = Hull([(-long - 0.7, 1.0, 0, 1.0, 0.1, 0.5), (-long, 1.6, 0, 1.7, 0.1, 0.8), (long, 1.6, 0, 1.7, 0.1, 0.8), (long + 0.7, 1.0, 0, 1.0, 0.1, 0.5)])
        m = Mesh.join(block(q, 760, GREY, 1, (2.4, 4.5)))
        for f in ('stbd', 'port'):
            for k in (-0.5, 0.5):
                m += on(gallery(5, 0.44, 0.28, 0.24, dark=(int(g.integers(5)),), strength=1.8).scale(1, 1, 0.4), q.side(f), k * long, 0.5, 0.0, (0, 0, 1))
        p.append(m.rz(turn).at(x, y, 12.0))
    pad = lathe([(0, 0.30), (3.0, 0.30), (3.25, 0.12), (3.25, 0)][::-1], 40, 30).mat('paint_worn', DARK) + lathe([(2.55, 0.302), (2.75, 0.302)][::-1], 40, 30).mat('paint', MARK)
    for i in range(10):
        a = 2 * math.pi * i / 10
        pad += slab(-0.10, -0.05, 0.30, 0.10, 0.05, 0.34, 0).glow('#e6f2ff', 6, 'night').at(3.0, 0, 0).rz(math.degrees(a))
    p.append(pad.at(-25.0, 13.5, 12.0) + mark_on('number:4', 2.0).at(-25.0, 13.5, 12.31))
    # ---- The harbour: let into the rock's port side, three mouths with the lights on, the name above.
    FACE, FLOOR = -30.0, -3.4
    harbour = Hull([(-17.6, 4.4, -4.6, 6.8, 1.4, 1.2), (-15.4, 5.6, -5.8, 9.4, 1.5, 1.9), (15.4, 5.6, -5.8, 9.4, 1.5, 1.9), (17.6, 4.4, -4.6, 6.8, 1.4, 1.2)], FACE + 5.6)
    low, high = -5.8 + 1.5, 9.4 - 1.9
    tz = lambda z: 1 - (z - low) / (high - low)
    mouths = [(-13.2, -5.4), (-3.9, 3.9), (5.4, 13.2)]
    p += block(harbour, 770, GREY, 3, (3.5, 8), {'port': [(a - 0.2, b + 0.2, tz(2.8), tz(FLOOR - 0.2)) for a, b in mouths]})[1:]  # hollow
    for way, st in ((-1, harbour.st[0]), (1, harbour.st[-1])):
        p += ends(np.insert(harbour.ring(st), 0, st[0], 1), way, DARK, thick=0.4, bevel=0.05, mat='paint')
    back_wall = extrude([(-15.3, -5.0), (15.3, -5.0), (15.3, 8.0), (-15.3, 8.0)], 0.3, 0, holes=[_BAR(a, FLOOR, b, 2.6) for a, b in mouths]).rx(90).at(0, FACE + 0.55, 0).mat('paint_worn', DEEP)
    p += [back_wall, slab(-17, FACE + 0.6, 7.9, 17, FACE + 11, 8.3, 0).mat('paint', DEEP), slab(-17, FACE + 0.6, -5.2, 17, FACE + 11, -4.9, 0).mat('paint', DEEP)]
    lamps = []
    for i, (a, b) in enumerate(mouths):
        back = FACE + 9.6
        inner = '#6d767c'
        p.append(slab(a, FACE + 0.4, FLOOR - 0.3, b, back, FLOOR, 0).mat('paint_worn', '#555d62').worn(1))
        p.append(slab(a, FACE + 0.4, 2.6, b, back, 2.9, 0).mat('paint_worn', shade(inner, -0.2)))
        p.append(slab(a - 0.3, FACE + 0.4, FLOOR, a, back, 2.6, 0).mat('paint_worn', inner))
        p.append(slab(b, FACE + 0.4, FLOOR, b + 0.3, back, 2.6, 0).mat('paint_worn', inner))
        p.append(slab(a, back, FLOOR, b, back + 0.3, 2.6, 0).mat('paint_worn', shade(inner, -0.1)))
        for y in np.arange(FACE + 1.8, back - 0.6, 2.2):  # ribs and lamps along the roof
            p.append(slab(a, y - 0.18, 2.1, b, y + 0.18, 2.6, 0.04).mat('paint_worn', DARK))
            for x in np.linspace(a + 1.3, b - 1.3, 3):
                p.append(slab(x - 0.5, y + 0.7, 2.50, x + 0.5, y + 1.0, 2.58, 0).glow('#eaf2ff', 6, 'night'))
        for x in (a + 1.6, b - 1.6):
            p.append(slab(x - 0.08, FACE + 0.5, FLOOR + 0.002, x + 0.08, back - 1.2, FLOOR + 0.012, 0).mat('paint_worn', MARK))
        for k in range(4):
            c = float(g.uniform(0.4, 0.9))
            p.append(slab(-c, -c * 0.7, 0, c, c * 0.7, c, 0.03).mat('paint_worn', ['#4f5a4c', '#57503a', PALE][k % 3]).worn(1.3).at(float(g.uniform(a + 1.2, b - 1.2)), back - float(g.uniform(0.9, 2.4)), FLOOR))
        middle = (a + b) / 2
        p.append(extrude(rrect(b - a + 1.3, 7.3, 0.7), 0.6, 0.12, holes=[rrect(b - a, 6.0, 0.4)]).rx(90).at(middle, FACE + 0.12, -0.4).mat('paint_worn', MARK if i == 1 else DARK).worn(1.2))
        # The field that keeps the air in: seen only where it starts, all round the mouth.
        for q in ((a, 0, FLOOR, a, 0, 2.6), (b, 0, FLOOR, b, 0, 2.6), (a, 0, FLOOR, b, 0, FLOOR), (a, 0, 2.6, b, 0, 2.6)):
            p.append(slab(q[0] - 0.05, FACE + 0.12, q[2] - 0.05, q[3] + 0.05, FACE + 0.26, q[5] + 0.05, 0).glow('#7fc6ff', 5, 'night'))
        lamps.append(((middle, FACE + 4.6, 2.45), (2.6, 0, 0), (0, -3.6, 0), '#eaf2ff', 4.5, 1))
        lamps.append(((middle, FACE - 0.05, -0.4), (3.4, 0, 0), (0, 0, 2.6), '#7fc6ff', 1.2, 1))
        p.append(decal(f'number:{i + 1}', h=1.3, tint='#d8d4c4').at(middle, FACE - 0.03, 3.45))
    p.append(letters(called(name), 2.0, 0.22, '#c4c8c8').rx(90).at(0, FACE - 0.04, 6.05))
    for x in (-11.4, -5.7, 0, 5.7, 11.4):  # lamps in the ledge under it
        p.append(slab(x - 0.8, FACE - 0.32, 4.66, x + 0.8, FACE - 0.02, 4.80, 0.03).mat('paint_worn', DARK) + slab(x - 0.7, FACE - 0.26, 4.805, x + 0.7, FACE - 0.10, 4.815, 0).glow('#fff1d8', 6, 'night'))
        lamps.append(((x, FACE - 0.62, 4.75), (0.5, 0, 0), (0, 0.2, -0.10), '#fff1d8', 26, 1))
    for x in (-14.4, -8.6, 8.6, 14.4):  # what holds it in the rock
        p.append(bar([(x * 0.62, -9.6, 14.2), (x * 0.9, -16.6, 13.6), (x, -22.0, 10.4), (x, -25.0, 8.6)], 2.2, 1.3, r=0.2).mat('paint_worn', STEEL).worn(1.1))
        for k in (0.2, 0.5, 0.8):
            p.append(slab(-0.4, -0.12, 0, 0.4, 0.12, 0.05, 0).glow('#e6f2ff', 5, 'night').at(x * (0.62 + 0.28 * k), -9.6 - 7 * k, 14.92 - 0.6 * k))
    # ---- Two arms, for ships too big for the mouths. The next one of the line is nine days away.
    for s in (-1, 1):
        parts = []
        for hull, x, y, turn in ((Hull([(0, 2.4, -1.9, 1.9, 0.9, 0.9), (17, 1.9, -1.5, 1.5, 0.7, 0.7)]), 18.6, -26.0, -72), (Hull([(0, 1.9, -1.5, 1.5, 0.7, 0.7), (12, 1.4, -1.1, 1.1, 0.5, 0.5), (15.5, 0.4, -0.5, 0.5, 0.2, 0.2)]), 23.8, -42.2, -104)):
            m = Mesh.join(block(hull, 790, GREY, 1, (3, 6)))
            for u in np.arange(1.6, hull.st[-1][0] - 3.4, 2.2):
                m += on(slab(-0.30, -0.08, 0, 0.30, 0.08, 0.06, 0).glow('#e6f2ff', 5, 'night'), hull.side('deck'), u, 0.5, 0.0)
                m += on(slab(-0.30, -0.08, 0, 0.30, 0.08, 0.06, 0).glow('#e6f2ff', 5, 'night'), hull.side('stbd_low'), u, 0.5, 0.0)
            m += on(collar().scale(0.72), hull.side('port'), hull.st[-1][0] * 0.62, 0.5, 0.0)
            m += Mesh.join(plates(hull.side('deck'), 0.6, 1.5, 0, 1, 1, (3, 6), 800, 0.42, 0.05, MARK, mat='paint', odd=0, out=0.05))
            parts.append(m.rz(turn).at(x, y, 1.2))
        joint = cyl(2.6, 4.2, 28, 0.3).mat('paint_worn', DARK).worn(1.2) + cyl(1.7, 4.7, 28, 0.2).at(0, 0, -0.25).mat('paint_worn', STEEL).worn(1.2)
        joint += lathe([(1.95, 4.202), (2.2, 4.202)][::-1], 28, 30).mat('paint', MARK)
        parts.append(joint.at(23.8, -42.0, -0.9))
        arm = Mesh.join(parts)
        p.append(arm if s > 0 else arm.mirror('x'))
        p.append(nav_light('#4dff86' if s > 0 else '#ff3a2e', 9, 0.2).at(s * 20.2, -56.6, 1.6))
    # ---- The point below: the reactor in the rock and what sheds its heat.
    down = Hull([(0, 7.4, -7.4, 7.4, 3.0, 3.0), (7, 6.8, -6.8, 6.8, 2.8, 2.8), (17, 4.6, -4.6, 4.6, 1.9, 1.9), (18.2, 4.0, -4.0, 4.0, 1.6, 1.6), (31, 0.7, -0.7, 0.7, 0.3, 0.3)])
    q = [down.core(0.5, DEEP)]
    for k, f in enumerate(FACETS):
        side = down.side(f)
        flat = f in ('stbd', 'deck', 'port', 'belly')
        q += plates(side, 0.03, 8.0, 0, 1, 1, (3, 5), 810 + k, tint=STEEL, **how) + plates(side, 8.0, 8.6, 0, 1, 1, (3, 5), 820 + k, tint=MARK, **how)
        q += plates(side, 8.6, 17, 0, 1, 1, (3, 5), 830 + k, tint=STEEL if not flat else DARK, holes=[(10.0, 16.2, 0.12, 0.88)] if flat else (), **how)
        q += plates(side, 18.2, 30.95, 0, 1, 1, (4, 7), 840 + k, tint=PALE if flat else STEEL, **how)
        q += trench(side, 17.05, 18.15, 0.02, 0.98, 850 + k, 0.4, 0.5, 1.0, GUTS)
        if flat:
            for x in np.arange(10.2, 16.1, 0.44):
                q.append(bar([side.at(x, 0.13, -0.05), side.at(x, 0.87, -0.05)], 0.14, 0.5, r=0.03).mat('paint_worn', '#2b343a'))
                q.append(bar([side.at(x + 0.22, 0.15, -0.24), side.at(x + 0.22, 0.85, -0.24)], 0.12, 0.04, r=0).glow('#ff6a35', 0.9, 'night'))
            q.append(on(gallery(7, 0.5, 0.32, 0.28, dark=(2, 5), strength=1.8).scale(1, 1, 0.5), side, 5.4, 0.5, 0.0, None, 90))
    p.append(Mesh.join(q).ry(90).at(1.0, 1.0, -15.0))
    lamps += [((x, y, 17.0), (1.6, 0, 0), (0, 0, 0.5 if y > 0 else -0.5), '#fff1d8', 9, 1) for x in (-6, 6) for y in (-11.6, 11.6)]
    return finish(name, 'A fort', [grown(p, 4.0)], grown_lamps(lamps, 4.0))


def mark_on(name, h) -> Mesh:
    """A stencil that lies flat, to be read from above."""
    m = decal(name, h=h, tint='#d8d4c4')
    return m.at(0, 0, -(m.p[:, 2].min() + m.p[:, 2].max()) / 2).rx(-90)


HULLS = {'blade': blade, 'hulk': hulk, 'fort': fort}
