"""The big things on the frontier, for the opening film and for whoever meets them later: a Hegemony
warship, what is left of a cruiser from the war, and the fort our ship is based at. content/vessels.yaml
says which there are and what they are called.

They are modelled smaller than they are and grown at the end (grown()), so that a pipe along a big ship
costs no more than one along a small one. Sizes in the comments are the real ones.
"""
from __future__ import annotations

import math
import os

import numpy as np
import yaml

from kit.graphics import decal
from kit.mesh import Mesh, bar, cyl, extrude, lathe, pipe, rrect, slab, srgb
from kit.parts import rng
from kit.paths import CONTENT
from ships.hull import (
    HULL, HULL_DARK, HULL_LIGHT, MARK, Hull, bell, dish, finish, handrail, hatch, lens, nav_light, on, plates, shade, tank, thruster, trench, unit, vent, windows,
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


def blade(name, painted=False):
    """A Hegemony cruiser, 230 m: tall, narrow and dark, built in one go by a yard that had the money.
    Nothing on her is patched. She runs hot: her radiators glow."""
    dark, seam = '#262d31', '#161a1c'
    body = Hull([(0, 0.7, 6.0, 12.6, 0.3, 0.3), (18, 3.4, 1.6, 16.9, 1.3, 1.3), (49, 5.3, -2.0, 20.3, 2.1, 2.1), (89, 5.8, -2.5, 20.8, 2.3, 2.3), (108, 4.8, -0.5, 18.8, 2.0, 2.0), (112, 4.0, 1.2, 17.2, 1.7, 1.7)])
    p = [body.core(0.62, seam)]
    a, b = 0.475, 0.545  # the open band along her sides
    for f in ('stbd', 'port'):
        s, up = body.side(f), f == 'stbd'
        t = (lambda q: q) if up else (lambda q: 1 - q)
        for k, (lo, hi, rows, end) in enumerate(((0.0, a, 3, 111.95), (b, 1.0, 3, 111.95), (a, b, 1, 13.0))):
            p += clean(plates(s, 0.05, end, min(t(lo), t(hi)), max(t(lo), t(hi)), rows, (5, 12), 500 + 7 * k + up, 0.5, 0.06, dark, rough=0.04, odd=0, mat='paint', bevel=0.04))
        p += trench(s, 13, 110, min(t(a), t(b)), max(t(a), t(b)), 520 + up, 0.7, 2.6, 1.0)
        for x in np.arange(16, 108, 3.1):  # cold little lights, all alike
            p.append(on(slab(-0.24, -0.07, 0, 0.24, 0.07, 0.05, 0).glow('#cfe2ff', 5, 'night'), s, x, t(0.51), -0.28))
        # Broadsides: long barrels lying forward along her, above and below the band.
        for x, q in ((44, 0.72), (64, 0.76), (84, 0.72), (54, 0.24), (76, 0.24)):
            p.append(on(broadside(), s, x, t(q), 0.02))
        for i in range(3):  # three pale bars: whose she is
            p.append(on(slab(-0.28, -1.9, 0, 0.28, 1.9, 0.02, 0).mat('paint_worn', '#98a09f'), s, 24.5 + 1.25 * i, t(0.74), 0.055))
    for k, f in enumerate(('stbd_up', 'port_up', 'stbd_low', 'port_low')):
        p += clean(plates(body.side(f), 0.05, 111.95, 0, 1, 1, (6, 13), 530 + k, 0.45, 0.06, shade(dark, 0.05), rough=0.03, odd=0, mat='paint', bevel=0.04))
        # What makes her glow: fins that shed the heat of a reactor twice the size of ours.
        for t in (0.28, 0.72):
            p.append(on(gill(22, 3.9), body.side(f), 92.5, t, -0.2))
    for f in ('deck', 'belly'):
        p += clean(plates(body.side(f), 0.05, 111.95, 0, 1, 2, (5, 11), 540 + len(f), 0.45, 0.06, shade(dark, 0.02), rough=0.04, odd=0, mat='paint', bevel=0.04))
    # Missiles along her back, thirty-two of them.
    lid = extrude(rrect(2.1, 2.1, 0.2), 0.14, 0.04).mat('paint_worn', shade(dark, -0.25)) + extrude(rrect(1.75, 1.75, 0.16), 0.12, 0.05).at(0, 0, 0.13).mat('paint_worn', shade(dark, 0.10)).worn(0.7)
    lid += slab(-0.5, 0.80, 0.14, 0.5, 1.0, 0.36, 0.02).mat('steel_dark')
    for i in range(16):
        for t in (0.27, 0.73):
            p.append(on(lid, body.side('deck'), 30.5 + 2.7 * i, t, 0.02))
    # A fin above with flat arrays in it, and one below.
    for fin in (Hull([(76.5, 0.25, 20.2, 22.6, 0.05, 0.2), (80, 0.95, 20.2, 27.2, 0.05, 0.4), (86.5, 1.0, 20.2, 28.2, 0.05, 0.4), (89.5, 0.5, 20.2, 25.0, 0.05, 0.2)]),
                Hull([(70, 0.3, -5.2, -1.6, 0.2, 0.05), (76, 0.9, -9.6, -1.6, 0.4, 0.05), (82, 0.9, -9.6, -1.6, 0.4, 0.05), (86.5, 0.4, -6.0, -1.6, 0.2, 0.05)])):
        p.append(fin.core(0.2, seam))
        for k, f in enumerate(FACETS):
            p += clean(plates(fin.side(f), fin.st[0][0] + 0.02, fin.st[-1][0] - 0.02, 0, 1, 2 if f in ('stbd', 'port') else 1, (2.5, 4), 560 + k, 0.2, 0.05, shade(dark, -0.05), rough=0.02, odd=0, mat='paint', bevel=0.03))
    for s in (-1, 1):
        for z in (22.6, 25.2):
            p.append(slab(80.6, s * 1.02 - 0.05, z - 0.95, 85.6, s * 1.02 + 0.05, z + 0.95, 0.04).mat('plate'))
    p.append(nav_light('#dfe8ff', 8, 0.16).at(84, 0, 28.1))
    # The stem: an edge like an axe's, and the two big guns that look out of it.
    p.append(slab(-0.5, -0.62, 5.8, 0.4, 0.62, 12.8, 0.14).mat('paint_worn', shade(dark, 0.06)).worn(1.1))
    for z in (7.9, 10.7):
        p.append(extrude(rrect(1.5, 1.5, 0.25), 3.4, 0.10, holes=[rrect(0.85, 0.85, 0.15)]).ry(-90).at(1.2, 0, z).mat('paint_worn', shade(dark, -0.1)).worn(1.1))
    p.append(lens(0.32, 0.4).ry(-90).at(-0.5, 0, 9.3))
    # Six drives in a wall.
    p.append(extrude(rrect(16.4, 7.6, 1.2), 0.6, 0.12).ry(90).at(111.6, 0, 9.2).mat('paint_worn', seam).worn(1.1))
    lamps = []
    for y in (-1.95, 1.95):
        for z in (4.0, 9.2, 14.4):
            p.append(bell(1.72, 3.6, '#e3d6ff', 9).ry(90).at(112.6, y, z))
            lamps.append(((112.9, y, z), (0, 0.6, 0), (0, 0, 0.6), '#d9caff', 60, 0))
    for x in (12, 104):
        for f in ('stbd_up', 'port_up', 'stbd_low', 'port_low'):
            p.append(on(thruster(0.36), body.side(f), x, 0.5, 0.0, None, 45))
    m = grown(p, 2.05)
    return finish(name, 'A Hegemony warship', [m], grown_lamps(lamps, 2.05))


def clean(parts, tint='#262d31') -> list:
    """Armour that somebody looks after: all of one colour, hardly worn."""
    for q in parts:
        q.worn(0.35).c[:] = 0.3 * q.c + 0.7 * srgb(tint)
    return parts


def broadside() -> Mesh:
    """A gun house against her side and its two barrels, forward along X."""
    m = extrude([(-3.4, -1.25), (2.6, -1.25), (3.9, -0.7), (3.9, 0.7), (2.6, 1.25), (-3.4, 1.25), (-4.2, 0.6), (-4.2, -0.6)], 1.15, 0.30).mat('paint_worn', '#2c3337').worn(0.8)
    for y in (-0.48, 0.48):
        m += pipe([(3.4, y, 0.62), (11.2, y, 0.62)], 0.17, 0, 8).mat('steel_dark')
        m += cyl(0.27, 1.5, 12, 0.04).ry(90).at(3.7, y, 0.62).mat('paint_worn', '#31383b')
        m += cyl(0.24, 0.7, 12, 0.04).ry(90).at(10.8, y, 0.62).mat('steel_dark')
        for x in (6.4, 8.9):
            m += slab(x - 0.2, y - 0.26, 0.0, x + 0.2, y + 0.26, 0.92, 0.04).mat('paint_worn', '#2c3337')
    return m


def gill(long, high) -> Mesh:
    """A radiator standing on Z = 0 along X, its forward edge raked back: dark panels, and lines of dull heat."""
    m = extrude([(-long / 2, 0), (long / 2, 0), (long / 2 - high * 0.9, high), (-long / 2 - high * 0.35, high)], 0.16, 0.04).rx(90).at(0, 0.08, 0).mat('plate')
    for i in range(1, 10):
        x = -long / 2 + long * i / 10
        m += slab(x - 0.06, -0.13, 0, x + 0.06, 0.13, high * (0.97 if x < long / 2 - high * 0.9 else 0.5), 0.02).mat('paint_worn', '#20262a')
    for k in (0.42, 0.62, 0.82):
        for s in (-1, 1):
            m += slab(-long / 2 - high * 0.35 * k + 0.3, s * 0.10 - 0.012, high * k - 0.05, long / 2 - high * 0.9 * k - 0.4, s * 0.10 + 0.012, high * k + 0.05, 0).glow('#ff5a2c', 1.1, 'day')
    return m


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


def section(hull: Hull, x, inset=0.0) -> np.ndarray:
    """A hull's outline at x: eight corners, y and z."""
    st = np.array(hull.st)
    return hull.ring(tuple(np.interp(x, st[:, 0], st[:, i]) for i in range(6)), inset)


def reach(hull: Hull, x, z, inset=0.5) -> float:
    """How far to each side there is room inside a hull, at a height; 0 for none."""
    ring = section(hull, x, inset)[:, :]
    y, h = ring[:, 0], ring[:, 1]
    if not h.min() < z < h.max():
        return 0.0
    cuts = [y[i] + (y[j] - y[i]) * (z - h[i]) / (h[j] - h[i]) for i, j in ((i, (i + 1) % 8) for i in range(8)) if (h[i] - z) * (h[j] - z) < 0]
    return max(cuts, default=0.0)


def remains(hull: Hull, x0, x1, harm, seed, tint, decks) -> list:
    """What a hit left of a piece of hull: `harm(point)` is how badly it was hit there, from 0 (whole) to 1
    (gone). Plates torn off or peeled back, bare ribs, stringers, ragged decks and the rooms between them."""
    g = rng(seed)
    p = []
    slope = lambda c: np.array([harm(c + d) - harm(c - d) for d in np.eye(3) * 0.4])
    for k, f in enumerate(FACETS):
        s = hull.side(f)
        for q in plates(s, x0 + 0.05, x1 - 0.05, 0, 1, 4 if f in ('stbd', 'port') else 3 if f in ('deck', 'belly') else 1, (1.8, 4.2), seed + k, 0.22, 0.05, tint, rough=0.05, odd=0.05, bevel=0.03):
            c = q.p.mean(0)
            h = harm(c) + float(g.uniform(-0.20, 0.20))
            if h > 0.42:
                continue
            if h > 0.08:  # peeled back from where it was hit: held by the edge that is furthest from it
                n = s.normal(c[0])
                way = slope(c)
                way -= n * (way @ n)
                if np.linalg.norm(way) > 1e-3:
                    way = unit(way)
                    edge = c + way * ((q.p - c) @ way).min()
                    turned(q, edge, np.cross(way, n), float(g.uniform(20, 150)) * (h + 0.05))
            p.append(q)
    # Ribs, whole where the hull is, broken where it is not.
    for x in np.arange(x0 + 1.3, x1 - 0.6, 1.9):
        ring = section(hull, x, 0.42)
        for i in range(8):
            a, b = np.r_[x, ring[i]], np.r_[x, ring[(i + 1) % 8]]
            h = harm((a + b) / 2) + float(g.uniform(-0.3, 0.3))
            if h > 0.95:
                continue
            if h > 0.5:
                c = a + (b - a) * float(g.uniform(0.3, 0.7))
                p.append(beam([a, c, c + (b - a) * 0.15 + g.normal(size=3) * 0.55], 0.24, 0.36, '#3f4443'))
            else:
                p.append(beam([a, b], 0.24, 0.36, '#3f4443'))
    # Stringers between them, their ends peeled.
    for i in range(8):
        for off in (0.0, 0.33, 0.66):
            line = []
            for x in np.arange(x0 + 1.0, x1, 1.2):
                r = section(hull, x, 0.30)
                at = np.r_[x, r[i] + (r[(i + 1) % 8] - r[i]) * off]
                if harm(at) > 0.66 + 0.28 * math.sin(i * 7 + off * 5):
                    if len(line) > 1:
                        break
                    line = []
                    continue
                line.append(at)
            if len(line) > 2:
                end = np.array(line[-1])
                away = unit(np.r_[0.0, end[1:] - section(hull, end[0]).mean(0)])
                curl = [end]
                for k in range(3):
                    curl.append(curl[-1] + np.r_[float(g.uniform(0.3, 1.0)), 0, 0] + away * float(g.uniform(-0.1, 0.45)) * (k + 1) + g.normal(size=3) * 0.12)
                p.append(beam([*line[:1], *line[3:-1:4], *curl], 0.15, 0.20, '#4a504e'))
    # The decks, in strips that end where they were torn, and walls across the rooms.
    for z in decks:
        for y in np.arange(-6.3, 6.3, 0.9):
            x = x0 + 0.8
            while x < x1 - 1:
                e = min(x + float(g.uniform(1.4, 3.0)), x1 - 0.5)
                h = harm(np.array([(x + e) / 2, y, z])) + float(g.uniform(-0.18, 0.18))
                if h < 0.7 and min(reach(hull, x, z), reach(hull, e, z)) > max(abs(y), abs(y + 0.88)):
                    q = slab(x, y, z - 0.09, e, y + 0.88, z, 0).mat('paint_worn', '#434947')
                    if h > 0.38:
                        turned(q, (x, y, z), (g.uniform(-0.4, 0.4), 1, 0), float(g.uniform(-15, 60)) * h)
                    p.append(q)
                x = e + 0.02
        for x in np.arange(x0 + 3.5, x1 - 1, 3.7):
            for y in np.arange(-5.7, 5.7, 1.9):
                h = harm(np.array([x, y, z + 1.0])) + float(g.uniform(-0.25, 0.25))
                if h > 0.7 or min(reach(hull, x, z), reach(hull, x, z + 1.9)) < max(abs(y), abs(y + 1.9)):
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


def hulk(name, painted=False):
    """The forward two thirds of an old Republic cruiser, 140 m, and a piece of her stern that has stayed
    with her for thirty-eight years. What hit her went in on the port side and broke her back."""
    tint = '#4b514f'
    bow = Hull([(0, 1.5, 1.4, 5.4, 0.5, 0.7), (10, 5.6, -1.4, 8.2, 1.4, 1.4), (62, 6.0, -1.5, 8.6, 1.5, 1.5)])
    house = Hull([(15.5, 3.2, 8.0, 10.6, 0.05, 0.5), (17.4, 3.9, 8.0, 12.2, 0.05, 0.6), (41, 4.0, 8.0, 12.2, 0.05, 0.6)])
    end = lambda c: (c[0] - 44.5) / 15.0 + 0.12 * math.sin(c[1] * 1.7) + 0.10 * math.cos(c[2] * 1.3)
    hit = lambda c: 1.35 - float(np.linalg.norm((np.asarray(c) - (27.0, -6.2, 3.6)) / (6.8, 4.6, 4.4)))
    harm = lambda c: max(0.0, end(c), hit(c))
    p = remains(bow, 0, 62, harm, 600, tint, (0.4, 2.5, 4.6, 6.7))
    p += remains(house, 15.5, 41, lambda c: max(0.0, (c[0] - 32) / 8, 0.8 * hit(c)), 620, shade(tint, 0.08), (10.2,))
    p.append(slab(-0.3, -1.3, 1.7, 0.2, 1.3, 5.1, 0.12).mat('paint_worn', shade(tint, 0.05)).worn(1.4))
    # A mast that fell, a turret that looks at nothing, her number.
    legs = Mesh()
    for y in (-0.7, 0.7):
        for x in (-0.7, 0.7):
            legs += bar([(x, y, 0), (x * 0.4, y * 0.4, 7.4)], 0.16, 0.16, r=0.02).mat('paint_worn', '#6b7272').worn(1.2)
    for z in (1.4, 3.0, 4.6, 6.2):
        r = 0.7 - 0.42 * z / 7.4
        legs += bar([(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z), (-r, -r, z)], 0.10, 0.10, r=0.01).mat('paint_worn', '#6b7272')
    p.append(turned(legs, (0, 0, 0), (0.3, 1, 0), 58).at(23.5, 0.8, 12.1))
    from ships.patrol import turret

    p.append(turned(turret().scale(0.8), (0, 0, 0), (0.6, 0.4, 0), 17).rz(130).at(11.8, 0.4, 8.1))
    stbd, port = bow.side('stbd'), bow.side('port')
    for side, x, t in ((stbd, 13.4, 0.62), (port, 13.4, 0.38)):
        p.append(on(letters('209', 1.9, 0.015, '#aeada0'), side, x, t, 0.06, (0, 0, 1)))
    # Pipes and cables out of the break.
    g = rng(640)
    for i in range(34):
        y, z = float(g.uniform(-4.6, 4.6)), float(g.uniform(-0.6, 7.6))
        a = np.array([float(g.uniform(43, 48)), y, z])
        b = a + (float(g.uniform(2, 6)), float(g.normal()) * 0.7, float(g.normal()) * 0.7)
        c = b + (float(g.uniform(0.5, 4)), float(g.normal()) * 1.8, float(g.normal()) * 1.8)
        p.append(pipe([a, b, c], float(g.choice([0.05, 0.08, 0.13])), 1.2, 6).mat(*[('galv', None), ('rubber_flat', '#1c1e20'), ('paint_worn', '#7a6b4a')][i % 3]))
    # The stern, turned away, and its cold engines.
    aft = Hull([(0, 5.9, -1.5, 8.5, 1.5, 1.5), (18, 5.6, -1.2, 8.0, 1.4, 1.4), (24, 4.4, 0.0, 6.8, 1.1, 1.1)])
    q = remains(aft, 0, 24, lambda c: max(0.0, (9.5 - c[0]) / 10.0 + 0.12 * math.sin(c[1] * 1.9 + c[2])), 660, shade(tint, -0.05), (0.4, 2.5, 4.6, 6.7))
    q.append(extrude(rrect(7.4, 9.4, 1.1), 0.5, 0.10).ry(90).at(23.8, 0, 3.4).mat('paint_worn', HULL_DARK).worn(1.4))
    for y in (-2.3, 2.3):
        q.append(bell(1.9, 4.0, '#ffd2a0', 0.0).ry(90).at(24.6, y, 3.4))
    stern = Mesh.join(q)
    p.append(turned(stern, (12, 0, 3.4), (0.25, 0.35, 1), 34).at(66, 9.5, -7.5))
    p += debris(70, (59, 1.5, 1.5), (6.5, 6, 5), 670, tint)
    p += debris(26, (28, -11.5, 3), (4.6, 3.0, 3.6), 680, tint)
    m = Mesh.join(p)
    # Soot where it burned, for as long as there was air to burn.
    k = np.array([max(0.0, min(1.0, 1.25 * harm(c))) if c[0] < 60 else 0.55 for c in m.p])
    m.c *= (1 - 0.62 * k * (0.75 + 0.25 * np.sin(m.p[:, 0] * 2.1 + m.p[:, 2] * 1.7)))[:, None]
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
    """A naval station on the frontier, 300 m: a rock somebody levelled, a harbour cut into its side, a
    keep, a tower, and guns that date from the war."""
    from ships.others import boulder, truss
    from ships.patrol import mast, turret

    TOP = 13.0

    def level(q):
        z = q[:, 2]
        q[:, 2] = np.where(z > TOP - 1, TOP - 1 + (z - TOP + 1) * 0.10, z)
        return q

    p = [boulder(76, 17, 60, level)]
    g = rng(700)
    block = lambda hull, seed, tint, rows=2, long=(2.6, 6.0), holes={}: [hull.core(0.3)] + [
        q for k, f in enumerate(FACETS) for q in plates(hull.side(f), hull.st[0][0] + 0.03, hull.st[-1][0] - 0.03, 0, 1, rows if f in ('stbd', 'port', 'deck') else 1, long, seed + k, 0.24, 0.05, tint, holes.get(f, ()), rough=0.05, odd=0.07, bevel=0.03)]
    # What it all stands on.
    base = Hull([(-17, 8.4, 9.5, 14.0, 0.4, 0.5), (16, 8.4, 9.5, 14.0, 0.4, 0.5)])
    p += block(base, 710, HULL_DARK, 3)
    # The keep, its windows, the tower with the watch room on top.
    keep = Hull([(-8.0, 4.2, 13.6, 18.6, 0.1, 0.8), (-7.0, 5.0, 13.6, 19.4, 0.1, 0.9), (8.2, 5.0, 13.6, 19.4, 0.1, 0.9), (10.0, 4.0, 13.6, 17.2, 0.1, 0.8)])
    p += block(keep, 720, HULL, 3)
    for z, x, n, dark in ((15.0, -2.6, 5, (1, 2)), (15.0, 4.0, 5, (4,)), (16.6, -2.6, 5, (0, 3)), (16.6, 4.0, 5, (2,)), (18.0, 0.6, 7, (1, 5))):
        for f in ('stbd', 'port'):
            t = (z - 13.7) / (18.5 - 13.7)
            p.append(on(windows(n, 1.05, 0.5, 0.36, dark=dark), keep.side(f), x, t if f == 'stbd' else 1 - t, -0.05, (0, 0, 1)))
    tower = Hull([(-3.4, 1.8, 19.0, 27.2, 0.1, 0.4), (-2.6, 2.3, 19.0, 27.2, 0.1, 0.4), (2.4, 2.3, 19.0, 27.2, 0.1, 0.4), (3.2, 1.8, 19.0, 27.2, 0.1, 0.4)])
    p += block(tower, 730, HULL_LIGHT, 4, (2, 4))
    watch = Hull([(-4.6, 2.6, 26.2, 29.2, 0.6, 0.5), (-3.6, 3.5, 26.2, 29.2, 0.8, 0.5), (3.4, 3.5, 26.2, 29.2, 0.8, 0.5), (4.4, 2.6, 26.2, 29.2, 0.6, 0.5)])
    p += block(watch, 740, HULL, 1, (2.4, 4))
    for f in ('stbd', 'port'):
        p.append(on(windows(6, 1.0, 0.8, 0.5, strength=2.2), watch.side(f), 0, 0.55 if f == 'stbd' else 0.45, 0.0, (0, 0, 1)))
    p.append(windows(4, 1.0, 0.8, 0.5, strength=2.2).rx(90).rz(-90).at(-4.62, 0, 27.6))
    p.append(mast().scale(0.72).at(-1.2, 0, 29.2))
    p.append((dish(1.5, 0.45).ry(40).rz(150).at(0, 0, 1.0) + cyl(0.25, 1.0, 12, 0.03).mat('paint_worn', HULL_DARK)).at(2.2, 0.6, 29.2))
    # Dishes that listen across the line, guns that have not fired since the war.
    for x, y, r, ry, rz in ((13.0, 4.6, 2.6, 48, 20), (12.6, -4.4, 2.2, 56, -60)):
        p.append((dish(r, r * 0.3).ry(ry).rz(rz).at(0, 0, 2.4) + cyl(0.5, 2.0, 14, 0.05).mat('paint_worn', HULL_DARK) + cyl(1.0, 0.4, 18, 0.05).mat('paint_worn', HULL)).at(x, y, 14.0))
    for x, y, rz in ((-13.4, 4.4, 20), (-13.4, -4.6, -28)):
        p.append(cyl(2.5, 0.7, 24, 0.08).at(x, y, 13.9).mat('paint_worn', HULL_DARK).worn(1.2))
        p.append(turret().rz(rz).at(x, y, 14.5))
    # Barracks: half drums, a lit window at the end of each.
    for i, y in enumerate((10.6, 13.6, 16.6)):
        q = cyl(1.35, 7.6, 24, 0.05).ry(90).mat('paint_worn', shade(HULL, -0.06 * i))
        for x in np.arange(0.4, 7.4, 1.1):
            q += lathe([(1.34, -0.06), (1.42, -0.05), (1.42, 0.05), (1.34, 0.06)], 24, 30).ry(90).at(x, 0, 0).mat('paint_worn', HULL_DARK)
        q += slab(-0.06, -0.5, 0.2, 0.0, 0.5, 0.7, 0).glow('#ffd9a0', 1.6, 'night')
        p.append(q.at(-7.5 + 1.4 * i, y, 12.9))
    for i in range(4):
        p.append(tank(1.1, 5.4, '#777c74').at(5.0 + 0.4 * i, 10.4 + 2.6 * i, 13.4))
    for i in range(46):  # stores left standing about
        x, y = float(g.uniform(-16, 15)), float(g.uniform(-7.6, 17))
        if abs(y) < 5.6 and -8.6 < x < 10.6 or y > 8.6 and abs(x - 1) < 11 or x > 9 and abs(y) < 7 or x < -10 and abs(y) < 7.6:
            continue
        a, b, c = float(g.uniform(0.3, 1.0)), float(g.uniform(0.3, 0.7)), float(g.uniform(0.25, 0.7))
        p.append(slab(-a, -b, 0, a, b, c, 0.03).rz(float(g.choice([0, 90, 12]))).mat('paint_worn', [HULL_DARK, '#5f6a58', '#6a6350', HULL_LIGHT][int(g.integers(4))]).worn(1.3).at(x, y, 14.0 if y < 8.4 else 12.6))
    # The harbour: a block let into the rock's port side, three mouths with the lights on, the name above.
    FACE, FLOOR = -30.0, -3.4
    harbour = Hull([(-15, 5.6, -5.4, 8.4, 0.9, 1.0), (15, 5.6, -5.4, 8.4, 0.9, 1.0)], FACE + 5.6)
    tz = lambda z: 1 - (z - (-5.4 + 0.9)) / (8.4 - 1.0 - (-5.4 + 0.9))
    mouths = [(-13.2, -5.4), (-3.9, 3.9), (5.4, 13.2)]
    holes = {'port': [(a, b, tz(2.6), tz(FLOOR)) for a, b in mouths]}
    shell = block(harbour, 750, HULL, 4, (2.6, 5.4), holes)[1:]  # hollow
    p += shell
    wall = extrude([(-14.9, -5.0), (14.9, -5.0), (14.9, 8.0), (-14.9, 8.0)], 0.3, 0, holes=[_BAR(a, FLOOR, b, 2.6) for a, b in mouths]).rx(90).at(0, FACE + 0.55, 0).mat('paint_worn', '#33393b')
    p.append(wall)
    p.append(slab(-14.9, FACE + 0.6, 7.7, 14.9, FACE + 11, 8.0, 0).mat('hull', '#33393b'))
    ends = harbour.ring(harbour.st[0], 0.12)
    for x, way in ((-15.12, 1), (14.82, -1)):  # its ends, ribbed
        p.append(extrude([(y, z) for y, z in ends], 0.3, 0.05).rx(90).rz(90).at(x, 0, 0).mat('hull', shade(HULL, -0.08)))
        for y in np.linspace(FACE + 1.4, FACE + 9.8, 5):
            p.append(slab(x + (0.3 if way < 0 else 0), y - 0.16, -4.2, x + (0.55 if way < 0 else -0.25), y + 0.16, 7.2, 0.05).mat('paint_worn', HULL_DARK).worn(1.3))
    lamps = []
    for i, (a, b) in enumerate(mouths):
        back = FACE + 9.6
        inner = '#727b79'
        p.append(slab(a, FACE + 0.4, FLOOR - 0.3, b, back, FLOOR, 0).mat('paint_worn', '#5b6260').worn(1))
        p.append(slab(a, FACE + 0.4, 2.6, b, back, 2.9, 0).mat('paint_worn', shade(inner, -0.2)))
        p.append(slab(a - 0.3, FACE + 0.4, FLOOR, a, back, 2.6, 0).mat('paint_worn', inner))
        p.append(slab(b, FACE + 0.4, FLOOR, b + 0.3, back, 2.6, 0).mat('paint_worn', inner))
        p.append(slab(a, back, FLOOR, b, back + 0.3, 2.6, 0).mat('paint_worn', shade(inner, -0.1)))
        for y in np.arange(FACE + 1.8, back - 0.6, 2.2):  # ribs and lamps along the roof
            p.append(slab(a, y - 0.18, 2.1, b, y + 0.18, 2.6, 0.04).mat('paint_worn', HULL_DARK))
            for x in np.linspace(a + 1.3, b - 1.3, 3):
                p.append(slab(x - 0.5, y + 0.7, 2.50, x + 0.5, y + 1.0, 2.58, 0).glow('#ffeccc', 6, 'night'))
        for x in (a + 1.6, b - 1.6):
            p.append(slab(x - 0.08, FACE + 0.5, FLOOR + 0.002, x + 0.08, back - 1.2, FLOOR + 0.012, 0).mat('paint_worn', MARK))
        for k in range(4):
            c = float(g.uniform(0.4, 0.9))
            p.append(slab(-c, -c * 0.7, 0, c, c * 0.7, c, 0.03).mat('paint_worn', ['#5f6a58', '#6a6350', HULL_LIGHT][k % 3]).worn(1.3).at(float(g.uniform(a + 1.2, b - 1.2)), back - float(g.uniform(0.9, 2.4)), FLOOR))
        rim = extrude(rrect(b - a + 0.9, 6.9, 0.25), 0.34, 0.06, holes=[rrect(b - a, 6.0, 0.15)]).rx(90).at((a + b) / 2, FACE - 0.02, -0.4).mat('paint_worn', MARK if i == 1 else HULL_DARK).worn(1.4)
        p.append(rim)
        lamps.append((((a + b) / 2, FACE + 4.6, 2.45), (2.6, 0, 0), (0, -3.6, 0), '#ffeccc', 9, 1))
        for s in (a - 0.45, b + 0.45):
            p.append(nav_light('#ffb347', 5, 0.12).rx(90).at(s, FACE - 0.1, -0.4))
        d = decal(f'number:{i + 1}', h=1.5, tint='#d8d4c4')
        p.append(d.at((a + b) / 2, FACE - 0.03, 3.35))
    p.append(letters(called(name), 2.0, 0.22).rx(90).at(0, FACE - 0.04, 6.25))
    for x in (-11.4, -5.7, 0, 5.7, 11.4):  # lamps on the ledge under it
        p.append(slab(x - 0.45, FACE - 0.62, 4.62, x + 0.45, FACE - 0.05, 4.86, 0.03).mat('paint_worn', HULL_DARK) + slab(x - 0.36, FACE - 0.52, 4.865, x + 0.36, FACE - 0.2, 4.875, 0).glow('#fff1d8', 6, 'night'))
        lamps.append(((x, FACE - 0.62, 4.95), (0.5, 0, 0), (0, 0.2, -0.10), '#fff1d8', 26, 1))
    # A lift shaft up to the keep, and pipes down the rock.
    shaft = Hull([(-2.0, 1.6, 7.5, 14.5, 0.1, 0.4), (2.0, 1.6, 7.5, 14.5, 0.1, 0.4)], -15.0)
    p += block(shaft, 780, HULL_DARK, 3, (2, 4))
    p += [slab(-1.6, -24, 7.9, 1.6, -13.6, 9.4, 0.06).mat('paint_worn', HULL_DARK).worn(1.2)]
    for x in (-6.4, -5.6, 7.0):
        p.append(pipe([(x, -8.2, 13.2), (x, -14, 12.8), (x, -20, 9.6), (x, -24.6, 8.4)], 0.2, 2, 8).mat('galv'))
    # The pier: empty. The next ship of the line is nine days away.
    pier = truss(0, 26, 0, 1.15, 2.6, '#6a706d').rz(-90)
    p.append(pier.at(19.0, -20.0, 2.2))
    p.append(slab(14.0, -23.5, 0.6, 20.6, -18.0, 4.0, 0.12).mat('paint_worn', HULL_DARK).worn(1.3))
    head = Hull([(17.0, 1.6, 0.6, 5.0, 0.3, 0.4), (21.0, 1.6, 0.6, 5.0, 0.3, 0.4)], -46.6)
    p += block(head, 790, HULL, 2, (1.6, 3))
    p.append(on(windows(3, 1.0, 0.6, 0.42, strength=1.8), head.side('port'), 19.0, 0.35, 0.0, (0, 0, 1)))
    p.append(bar([(19.0, -46.6, 5.0), (19.0, -46.6, 9.0)], 0.2, 0.2, r=0.02).mat('paint_worn', HULL_LIGHT) + nav_light('#ff3a2e', 9, 0.16).at(19.0, -46.6, 9.0))
    for y in (-26, -32, -38):
        for s in (-1, 1):
            p.append(slab(19 + s * 1.1, y - 0.5, 1.6, 19 + s * 2.6, y + 0.5, 2.4, 0.08).mat('paint_worn', MARK if s > 0 else HULL_DARK).worn(1.3))
        p.append(slab(18.6, y - 0.2, 3.5, 19.4, y + 0.2, 3.7, 0).glow('#ffeccc', 5, 'night'))
        lamps.append(((19.0, y, 3.4), (0.4, 0, 0), (0, -0.2, 0), '#ffeccc', 10, 1))
    lamps += [((x, y, 23.5), (0.6, 0, 0), (0, 0.6, 0), '#fff1d8', 16, 1) for x, y in ((-10, 9.5), (11, 9.5), (-10, -8.5), (11, -8.5))]
    for x, y in ((-10, 9.5), (11, 9.5), (-10, -8.5), (11, -8.5)):  # light masts
        p.append(bar([(x, y, 12.6), (x, y, 23.8)], 0.16, 0.16, r=0.01).mat('steel_dark') + slab(x - 0.7, y - 0.3, 23.55, x + 0.7, y + 0.3, 23.8, 0.03).mat('paint_worn', HULL_DARK) + slab(x - 0.6, y - 0.2, 23.5, x + 0.6, y + 0.2, 23.54, 0).glow('#fff1d8', 7, 'night'))
    p.append(nav_light('#ff3a2e', 9, 0.18).at(-1.2, 0, 38.2))
    p.append(handrail(30).at(-15.5, -8.2, 14.0) + handrail(30).at(-15.5, 8.2, 14.0))
    p.append(vent(1.6, 1.0).at(5.2, 2.4, 19.4) + vent(1.2, 0.9).at(6.4, -2.0, 19.4) + hatch(1.0, 0.8).at(-5.4, 2.6, 19.4))
    return finish(name, 'A fort', [grown(p, 4.0)], grown_lamps(lamps, 4.0))


HULLS = {'blade': blade, 'hulk': hulk, 'fort': fort}
