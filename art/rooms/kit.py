"""The ship's own architecture: panelled walls, ribs, ceilings, decks, door frames, pipes.

Wall pieces are built along +X with the room side facing -Y and handed to Room.wall(). A `Style`
sets the colours and surfaces of a zone, so every deck has its own character from the same parts.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from kit.mesh import Mesh, bar, box, circle, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, sweep, torus
from kit.scene import Room

WALL = 0.14  # half the thickness between two rooms: each builds its own side
DOOR_W, DOOR_H = 1.1, 2.08


@dataclass(frozen=True)
class Style:
    low: str = '#7f8d83'  # wall, below the rail
    high: str = '#e6e2d8'  # wall, above it
    rib: str = '#b9bab2'
    ceiling: str = '#e2e2dc'
    frame: str = '#50575a'
    accent: str = '#cf6f2a'
    backing: str = '#2a2c2d'
    light: str = '#fff0de'
    # At night the ceiling gives only a little cool light, like the moon's; what is warm is the
    # lamps people leave on, and in the passages a strip along the walls.
    night: str = '#a9b9e2'
    strip: str = '#ffab66'
    floor: str = 'rubber'
    floor_tint: str | None = '#b4b7b2'
    side: str = 'plate'
    wall_mat: str = 'paint'


HAB = Style()
COMMAND = Style(low='#51616e', high='#aeb9c0', rib='#8794a0', ceiling='#b4bcc0', frame='#39424a', accent='#d9a13b', light='#eaf1ff', night='#8fa8ff')
WEAPONS = Style(low='#5c6063', high='#a9aba8', rib='#888b8b', ceiling='#a9acaa', frame='#3d4043', accent='#c0392b', light='#f4f2ea', night='#ff9478')
ENGINE = Style(low='#5a5f58', high='#a8a488', rib='#c08a2c', ceiling='#8f9187', frame='#3a3d3b', accent='#e2a21f', light='#ffe2b8', night='#ffc07a', floor='plate', side='plate')
MEDICAL = Style(low='#7fa9a6', high='#e6ebe8', rib='#c3cfcc', ceiling='#dfe4e1', frame='#5c7577', accent='#2f9c95', light='#f3f8ff', night='#cfe8ff', floor='vinyl', floor_tint='#c4cbc6')


def screw(x, z, r=0.0055) -> Mesh:
    return cyl(r, 0.002, 6, 0).rx(90).at(x, 0.0, z).mat('steel').thin()


def panel(w, h, tint, mat='paint', t=0.018, r=0.005, screws=True, worn=0.35) -> Mesh:
    """A wall panel, its bottom left at the origin, standing 0 to `t` proud of the backing."""
    m = box(w, t, h, r).at(w / 2, t / 2, 0).mat(mat, tint).worn(worn)
    if screws and w > 0.25 and h > 0.25:
        for x in (0.035, w - 0.035):
            for z in (0.035, h - 0.035):
                m += screw(x, z).at(0, -0.0015, 0)
    return m


def vent(w, h, tint, slats=None) -> Mesh:
    """A louvred grille."""
    m = Mesh()
    f = 0.03
    for a in (slab(0, -0.012, 0, w, 0.02, f, 0.004), slab(0, -0.012, h - f, w, 0.02, h, 0.004), slab(0, -0.012, f, f, 0.02, h - f, 0.004), slab(w - f, -0.012, f, w, 0.02, h - f, 0.004)):
        m += a.mat('paint', tint).worn(0.5)
    n = slats or max(4, int((h - 2 * f) / 0.032))
    for i in range(n):
        z = f + (h - 2 * f) * (i + 0.5) / n
        m += box(w - 2 * f, 0.026, 0.003, 0).rx(-35).at(w / 2, 0.006, z).mat('paint', tint).thin()
    m += slab(f, 0.019, f, w - f, 0.021, h - f, 0).mat('steel_dark').thin()
    return m


def hatch(w, h, tint, accent) -> Mesh:
    """An access hatch: rounded door with hinges and two quarter-turn locks."""
    m = extrude(rrect(w, h, 0.05, 4), 0.014, 0.004).rx(90).at(w / 2, 0.0, h / 2).mat('paint_worn', tint)
    for z in (0.18, h - 0.18):
        m += cyl(0.009, 0.09, 8).at(0.012, -0.012, z - 0.045).mat('steel')
    for z in (h * 0.35, h * 0.65):
        m += cyl(0.022, 0.008, 14, 0.002).rx(90).at(w - 0.06, -0.012, z).mat('steel')
        m += box(0.03, 0.005, 0.006, 0.001).at(w - 0.06, -0.022, z - 0.003).mat('steel_dark')
    return m


def handrail(x0, x1, z=1.0, out=0.075, every=1.2) -> Mesh:
    m = pipe([(x0 + 0.03, 0.0, z), (x0 + 0.03, -out, z), (x1 - 0.03, -out, z), (x1 - 0.03, 0.0, z)], 0.018, 0.045, 10).mat('steel')
    n = int((x1 - x0) / every)
    for i in range(1, n + 1):
        x = x0 + (x1 - x0) * i / (n + 1)
        m += pipe([(x, 0.0, z - 0.03), (x, -out + 0.012, z - 0.012)], 0.008, 0, 6).mat('steel')
        m += cyl(0.022, 0.006, 10, 0.001).rx(90).at(x, 0.0, z - 0.03).mat('steel')
    return m


def cables(path, n=5, seed=0, spread=0.16, colours=('#22262a', '#1f2a33', '#5a2a22', '#2c3a2a', '#c9a23a')) -> Mesh:
    """A loose bundle of cables along a path, wandering a little."""
    g = np.random.default_rng(seed)
    p = np.array(path, float)
    d = np.linalg.norm(p[-1] - p[0])
    k = max(3, int(d / 0.45))
    base = np.array([p[0] + (p[-1] - p[0]) * i / k for i in range(k + 1)])
    side = np.cross((p[-1] - p[0]) / d, [0, 0, 1])
    m = Mesh()
    for i in range(n):
        r = g.uniform(0.008, 0.015)
        off = (i + 0.5) / n * spread - spread / 2
        w = np.cumsum(g.normal(0, 0.006, k + 1))
        w -= np.linspace(w[0], w[-1], k + 1)
        q = base + side * (off + w)[:, None] + np.array([0, 0, 1.0]) * (r + np.abs(g.normal(0, 0.004, k + 1)))[:, None]
        m += sweep(q, circle(r, 6), caps=False, angle=100).mat('plastic', colours[i % len(colours)] if i % 2 else '#1b1d1f')
    return m


def tray(x0, x1, y, z, seed=0, w=0.2) -> Mesh:
    """A ladder tray with cables in it, along X."""
    m = Mesh()
    k = max(1, int((x1 - x0) / 0.9))
    for s in (-1, 1):
        for i in range(k):
            a, b = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k
            m += slab(a, y + s * w / 2 - 0.003, z, b, y + s * w / 2 + 0.003, z + 0.045, 0).mat('galv')
    n = int((x1 - x0) / 0.3)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * (i + 0.5) / (n + 1)
        m += slab(x - 0.012, y - w / 2, z, x + 0.012, y + w / 2, z + 0.006, 0).mat('galv')
    m += cables([(x0, y, z + 0.008), (x1, y, z + 0.008)], 5, seed, w - 0.05)
    return m


def pipes(x0, x1, y, z, radii=(0.03, 0.022), tints=('#b04a36', '#8f9a9c'), clamps=2.0) -> Mesh:
    """Pipes side by side along X, clamped at intervals, with a flange here and there."""
    m = Mesh()
    yy = y
    n = max(2, int((x1 - x0) / 0.5) + 1)
    for i, (r, t) in enumerate(zip(radii, tints)):
        yy += r
        a = sweep([(x, yy, z) for x in np.linspace(x0, x1, n)], circle(r, 10), angle=100)
        m += a.mat('paint', t) if t else a.mat('steel')
        for j in range(int((x1 - x0) / clamps) + 1):
            x = x0 + 0.4 + j * clamps
            if x > x1 - 0.1:
                break
            m += torus(r + 0.002, 0.004, 12, 6).ry(90).at(x, yy, z).mat('steel')
        if x1 - x0 > 3:
            x = x0 + (x1 - x0) * (0.37 + 0.21 * i)
            for s in (-0.008, 0.008):
                m += cyl(r + 0.022, 0.012, 14, 0.002).ry(90).at(x + s - 0.006, yy, z).mat('steel')
        yy += r + 0.03
    return m


def glow_strip(x0, y0, x1, y1, z, color, strength, group='day', down=True) -> Mesh:
    p = plane(x1 - x0, y1 - y0).at((x0 + x1) / 2, (y0 + y1) / 2, 0)
    if down:
        p.rx(180)
        p.p[:, 1] += y0 + y1
    return p.at(0, 0, z).glow(color, strength, group)


# ---- Passages ------------------------------------------------------------------------------------

P_HALF = 1.5  # half the passage's width
P_WALL = 2.22  # straight part of the wall
P_TOP = 2.72  # ceiling
P_IN = 0.45  # how far the slanted part comes in


def rib_wall(style: Style, depth=0.085, w=0.13) -> Mesh:
    """A structural rib up one wall and along the slope, centred on X = 0."""
    prof = [(0.03, 0.0), (0.03, P_WALL - 0.02), (0.03 - P_IN, P_TOP), ]
    out = [(-depth, 0.0), (-depth, P_WALL - 0.055), (-depth - P_IN + 0.03, P_TOP - depth * 0.35)]
    poly = [(-y, z) for y, z in prof] + [(-y, z) for y, z in reversed(out)]
    m = extrude([(a, b) for a, b in poly], w, 0.008)
    # Extruded in XY then stood up: X was "into the room", Y was height.
    q = m.p.copy()
    n = m.n.copy()
    m.p = np.stack([q[:, 2] - w / 2, -q[:, 0], q[:, 1]], 1)
    m.n = np.stack([n[:, 2], -n[:, 0], n[:, 1]], 1)
    fc = np.cross(m.p[m.t[:, 1]] - m.p[m.t[:, 0]], m.p[m.t[:, 2]] - m.p[m.t[:, 0]])
    if np.einsum('ij,ij->i', fc, m.n[m.t[:, 0]]).mean() < 0:
        m.t = m.t[:, ::-1]
    m.uv = m.p[:, [1, 2]] + m.p[:, [0, 0]] * [1, 0]
    m.mat('paint_worn', style.rib)
    # Lightening holes and a footing.
    for z in (0.5, 0.86, 1.5, 1.86):
        m += torus(0.033, 0.006, 16, 6).rx(90).at(0, -depth - 0.001, z).mat('steel')
        m += cyl(0.030, 0.002, 14, 0).rx(90).at(0, -depth + 0.0012, z).mat('steel_dark')
    m += slab(-w / 2 - 0.012, -depth - 0.012, 0, w / 2 + 0.012, 0.03, 0.09, 0.006).mat('steel_dark')
    return m


def passage_bay(x0, x1, style: Style, seed, kind='plain') -> Mesh:
    """One stretch of passage wall between two ribs. `kind`: plain, vent, hatch, box, open."""
    g = np.random.default_rng(seed)
    m = Mesh()
    L = x1 - x0
    gap = 0.007
    m += slab(x0, 0.034, 0, x1, 0.045, P_WALL + 0.02, 0).mat('steel_dark').behind()
    m += slab(x0, 0.02, 0.0, x1, 0.045, 0.115, 0.004).mat('steel').worn(0.4)
    n = max(1, round(L / 1.15))
    w = L / n
    for i in range(n):
        a = x0 + i * w + gap / 2
        k = kind if i == int(g.integers(n)) else 'plain'
        lw = w - gap
        if k == 'hatch' and lw > 0.6:
            m += panel(lw, 0.84, style.low, 'paint_worn', screws=False).at(a, 0.014, 0.125)
            m += hatch(0.5, 0.62, style.low, style.accent).at(a + lw / 2 - 0.25, 0.012, 0.23)
        else:
            m += panel(lw, 0.84, style.low, 'paint_worn' if g.random() < 0.6 else 'paint').at(a, 0.014, 0.125)
        if k == 'vent' and lw > 0.6:
            m += panel(lw, 0.72, style.high).at(a, 0.014, 1.045)
            m += panel(lw, P_WALL - 1.045 - 0.72 - 2 * gap, style.high, screws=False).at(a, 0.014, 1.045 + 0.72 + gap)
            m += vent(min(0.62, lw - 0.2), 0.32, style.high).at(a + lw / 2 - min(0.62, lw - 0.2) / 2, 0.004, 1.30)
        else:
            m += panel(lw, P_WALL - 1.045 - gap, style.high, 'paint').at(a, 0.014, 1.045)
        # The slope up to the ceiling.
        s = math.hypot(P_IN, P_TOP - P_WALL)
        q = panel(lw, s - gap, style.high, 'paint', screws=False)
        q.rx(math.degrees(math.atan2(P_IN, P_TOP - P_WALL))).at(a, 0.014, P_WALL)
        m += q
    b = slab(x0, 0.034, 0, x1, 0.045, math.hypot(P_IN, P_TOP - P_WALL) + 0.03, 0).mat('steel_dark').behind()
    m += b.at(0, 0, 0).rx(math.degrees(math.atan2(P_IN, P_TOP - P_WALL))).at(0, 0.0, P_WALL - 0.01)
    # Rubbing strake between the two colours.
    m += slab(x0, -0.004, 0.972, x1, 0.03, 1.038, 0.006).mat('steel_dark')
    if kind == 'box':
        bx = x0 + L * g.uniform(0.3, 0.6)
        m += box(0.26, 0.10, 0.34, 0.012).at(bx, -0.045, 1.32).mat('paint_worn', style.rib).worn(0.7)
        m += box(0.20, 0.006, 0.24, 0.004).at(bx, -0.098, 1.39).mat('paint', style.high)
        m += pipe([(bx - 0.06, -0.03, 1.65), (bx - 0.06, -0.03, P_WALL - 0.02), (bx - 0.06, -0.03 - P_IN + 0.05, P_TOP - 0.05)], 0.011, 0.06, 8).mat('steel')
        m += pipe([(bx + 0.05, -0.03, 1.65), (bx + 0.05, -0.03, P_WALL - 0.02), (bx + 0.05, -0.03 - P_IN + 0.05, P_TOP - 0.05)], 0.011, 0.06, 8).mat('steel')
        for k, c in enumerate(('#58e07c', '#58e07c', '#ffb13b')):
            m += cyl(0.006, 0.004, 10, 0).rx(90).at(bx - 0.05 + 0.03 * k, -0.101, 1.59).glow(c, 3, 'always')
    return m


def door_frame(style: Style, w=DOOR_W, h=DOOR_H, deep=WALL, outer=0.17) -> Mesh:
    """The portal round a door, seen from one side; X = 0 is its middle. Reaches `deep` back
    into the wall, as far as the leaves: the other side builds its own half."""
    f = 0.055  # how far it stands into the room
    a, b = w / 2, w / 2 + outer
    c = 0.10  # cut corners
    outline = [(-b, 0), (-a, 0), (-a, h - c), (-a + c, h), (a - c, h), (a, h - c), (a, 0), (b, 0), (b, h + 0.02), (b - 0.12, h + 0.14), (-b + 0.12, h + 0.14), (-b, h + 0.02)]
    m = extrude(outline, f + deep, 0.014).rx(90).at(0, deep, 0).mat('paint_worn', style.frame).worn(0.8)
    # A bright inner lip and a rubber seal.
    lip = [(-a, 0.0), (-a, h - c), (-a + c, h), (a - c, h), (a, h - c), (a, 0.0)]
    m += sweep([(x, -f - 0.001, z) for x, z in lip], rrect(0.012, 0.03, 0.003, 1), caps=False, up=(0, 1, 0)).mat('steel')
    m += slab(-a, -f, 0, a, deep, 0.022, 0.006).mat('steel').worn(0.5)
    for x in np.linspace(-a + 0.08, a - 0.08, 9):
        m += slab(x - 0.022, -f + 0.02, 0.021, x + 0.022, deep - 0.01, 0.025, 0.001).mat('steel_dark')
    # Bolts down both posts.
    for s in (-1, 1):
        for z in (0.12, 0.5, 0.95, 1.4, 1.85):
            m += cyl(0.013, 0.007, 6, 0.002).rx(90).at(s * (a + outer * 0.62), -f, z).mat('steel')
    return m


def frame_corners(a, b, top, colour) -> Mesh:
    """The bits of wall beside the cut top corners of a door's frame that reaches from a to b."""
    e = 0.14
    m = extrude([(a, top - e), (a + e, top), (a, top)], 0.03, 0) + extrude([(b, top - e), (b, top), (b - e, top)], 0.03, 0)
    return m.rx(90).at(0, 0.045, 0).mat('paint', colour)


def door_light(style: Style, w=DOOR_W, h=DOOR_H) -> Mesh:
    """The status light over a door."""
    return slab(-0.16, -0.066, h + 0.045, 0.16, -0.05, h + 0.085, 0.004).mat('steel_dark') + slab(-0.145, -0.069, h + 0.054, 0.145, -0.06, h + 0.076, 0).glow('#7ff0a4', 2.2, 'always')


def passage(room: Room, style: Style, doors, y0, y1, seed=1, ribs=None, lights=True, furnished=(), bare=()) -> None:
    """A straight passage along X from room.x0 to room.x1 between y0 (starboard) and y1 (port).

    `doors`: [(x, side, width, kind)], side 'stbd' or 'port'; kind 'door' or 'open'.
    `furnished`: stretches of wall that things will hang on, [(side, from x, to x)]: plain panels,
    no vents or boxes. `bare`: the same, and without a handrail, for things that stand there.
    """
    g = np.random.default_rng(seed)
    X0, X1 = room.x0, room.x1
    yc = (y0 + y1) / 2
    if ribs is None:
        ribs = place_ribs(X0, X1, [(x, w) for x, _, w, _ in doors])
    room.ribs = ribs
    edges = [X0] + ribs + [X1]
    for side in ('stbd', 'port'):
        # Each wall is built left to right as seen from inside.
        face = 'port' if side == 'stbd' else 'stbd'
        flip = side == 'port'
        y = y0 if side == 'stbd' else y1
        run = Mesh()
        # Seen facing starboard, left is the bow... in wall space X runs with the plan on the
        # starboard side and against it on the port side.
        tox = (lambda x: x - X0) if not flip else (lambda x: X1 - x)
        plain = [sorted((tox(a), tox(b))) for s, a, b in (*furnished, *bare) if s == side]
        gone = [sorted((tox(a), tox(b))) for s, a, b in bare if s == side]

        def rail(a, b):
            for c, d in sorted(gone):
                if c < b and d > a:
                    if c - a > 0.4:
                        yield a, c - 0.05
                    a = max(a, d + 0.05)
            if b - a > 0.4:
                yield a, b

        for a, b in zip(edges[:-1], edges[1:]):
            here = [d for d in doors if d[1] == side and a < d[0] < b]
            p, q = sorted((tox(a), tox(b)))
            if not here:
                kind = g.choice(['plain', 'plain', 'vent', 'hatch', 'box'])
                if any(c < q and d > p for c, d in plain):
                    kind = 'plain'
                run += passage_bay(p, q, style, int(g.integers(1 << 30)), kind)
                for c, d in rail(p + 0.1, q - 0.1):
                    run += handrail(c, d)
                continue
            x, _, w, kind = here[0]
            c = tox(x)
            o = w / 2 + 0.17
            for s, e in ((p, c - o + 0.02), (c + o - 0.02, q)):
                if 0.02 < e - s <= 0.12:  # too narrow for panels
                    slope = math.degrees(math.atan2(P_IN, P_TOP - P_WALL))
                    strip = slab(s, 0, -0.01, e, 0.03, math.hypot(P_IN, P_TOP - P_WALL) + 0.03, 0).rx(slope).at(0, 0.014, P_WALL)
                    run += (slab(s, 0.014, 0, e, 0.045, P_WALL + 0.004, 0) + strip).mat('paint', style.high)
                if e - s > 0.12:
                    run += passage_bay(s, e, style, int(g.integers(1 << 30)))
                    if e - s > 0.7:
                        for c1, d1 in rail(s + 0.1, e - 0.12):
                            run += handrail(c1, d1)
            over = passage_over_door(c - o, c + o, style)
            run += over
            run += door_frame(style, w, deep=WALL / 2).at(c, 0, 0)
            if kind == 'door':
                run += door_light(style, w).at(c, 0, 0)
        for r in ribs:
            run += rib_wall(style).at(tox(r), 0, 0)
        # A strip of light along the foot of the slope washes the slope, the signs and the ceiling.
        for a, b in zip(edges[:-1], edges[1:]):
            p, q = sorted((tox(a), tox(b)))
            p, q = p + 0.07, q - 0.07
            run += slab(p, -0.034, P_WALL - 0.030, q, 0.012, P_WALL - 0.004, 0.004).mat('paint', style.rib)
            g1 = plane(q - p - 0.03, 0.016).at((p + q) / 2, -0.016, P_WALL - 0.002).glow(style.light, 5.0, 'day')
            g2 = plane(q - p - 0.03, 0.006).at((p + q) / 2, -0.003, P_WALL - 0.002).glow(style.strip, 1.6, 'night')
            run += g1 + g2
            if lights:
                s = 1 if side == 'stbd' else -1
                c = (a + b) / 2
                room.lamp((c, y + s * 0.024, P_WALL + 0.003), ((q - p) / 2, 0, 0), (0, -0.012, 0), style.light, 15)
                room.lamp((c, y + s * 0.024, P_WALL + 0.003), ((q - p) / 2, 0, 0), (0, -0.012, 0), style.strip, 2.4, group=1)
        # Long walls are lit in pieces, so each piece's light sheet stays small.
        cut_wall(room, run, X0, X1, y, face, flip)
    passage_ceiling(room, style, edges, yc, seed, lights)
    passage_floor(room, style, y0, y1, edges)


def cut_wall(room, run, X0, X1, y, face, flip, piece=16.0, density=30):
    L = X1 - X0
    n = max(1, math.ceil(L / piece))
    mid = run.p[run.t][:, :, 0].mean(1)
    for i in range(n):
        a, b = L * i / n, L * (i + 1) / n
        keep = (mid >= (a if i else -9)) & (mid < (b if i < n - 1 else L + 9))
        if not keep.any():
            continue
        used, t = np.unique(run.t[keep], return_inverse=True)
        m = Mesh(run.p[used], run.n[used], run.uv[used], t.reshape(-1, 3), run.m[used], run.c[used], run.e[used], run.g[used])
        room.wall(m, X0 if not flip else X1, y, face, density=density)


def place_ribs(x0, x1, doors, pitch=2.4, clear=0.95):
    """Ribs at a steady pitch, nudged clear of doors."""
    n = round((x1 - x0) / pitch)
    out = []
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        for dx, w in doors:
            gap = w / 2 + clear - 0.55
            if abs(x - dx) < gap:
                x = dx + math.copysign(gap, x - dx if x != dx else 1)
        if all(abs(x - dx) >= w / 2 + 0.24 for dx, w in doors) and (not out or x - out[-1] > 0.9):
            out.append(x)
    return out


def passage_over_door(a, b, style: Style) -> Mesh:
    m = Mesh()
    s = math.hypot(P_IN, P_TOP - P_WALL)
    ang = math.degrees(math.atan2(P_IN, P_TOP - P_WALL))
    m += panel(b - a - 0.007, s - 0.007, style.high, 'paint', screws=False).rx(ang).at(a + 0.0035, 0.014, P_WALL)
    m += slab(a, 0.034, 0, b, 0.045, s + 0.03, 0).mat('steel_dark').behind().rx(ang).at(0, 0, P_WALL - 0.01)
    m += slab(a, 0.014, DOOR_H + 0.12, b, 0.045, P_WALL + 0.004, 0).mat('paint', style.high)
    return m + frame_corners(a, b, DOOR_H + 0.14, style.high)


def passage_ceiling(room: Room, style: Style, edges, yc, seed, lights=True) -> None:
    g = np.random.default_rng(seed + 77)
    z = room.z0 + P_TOP
    half = P_HALF - P_IN
    m = Mesh()
    X0, X1 = edges[0], edges[-1]
    lamps = []
    for a, b in zip(edges[:-1], edges[1:]):
        L = b - a
        w = 0.34
        for s in (-1, 1):
            y = -(yc + s * (w / 2 + (half - w / 2) / 2))
            mat = 'perf' if g.random() < 0.55 else 'paint'
            q = box(L - 0.012, half - w / 2 - 0.012, 0.02, 0.004).at((a + b) / 2, y, z).mat(mat, style.ceiling)
            m += q
        lit = lights and L > 1.0
        if lit:
            c, l = (a + b) / 2, min(L - 0.45, 1.9)
            m += light_trough(c, -yc, z, l, w, style)
            for e in (a, b):
                x = c - l / 2 if e == a else c + l / 2
                if abs(x - e) > 0.03:
                    m += slab(min(x, e) + 0.004, -yc - w / 2 + 0.004, z, max(x, e) - 0.004, -yc + w / 2 - 0.004, z + 0.02, 0.004).mat('paint', style.ceiling)
            lamps.append((c, l, w))
        else:
            m += slab(a + 0.006, -yc - w / 2, z, b - 0.006, -yc + w / 2, z + 0.02, 0.004).mat('paint', style.ceiling)
    m += slab(X0, -yc - half - 0.05, z + 0.03, X1, -yc + half + 0.05, z + 0.04, 0).mat('steel_dark').behind()
    for r in edges[1:-1]:
        m += slab(r - 0.065, -yc - half - 0.05, z - 0.075, r + 0.065, -yc + half + 0.05, z + 0.02, 0.008).mat('paint_worn', style.rib).worn(0.5)
    # Services hang below the ribs on both sides. They get their own light, corner by corner.
    services = pipes(X0, X1, -yc + half - 0.30, z - 0.125, (0.034, 0.024, 0.018), ('#b3482f', '#c4c8c4', '#3f8794'))
    services += tray(X0, X1, -yc - half + 0.22, z - 0.135, seed, 0.22)
    room.add(services)
    room.ceiling_z = z
    room.dusk = style.night
    from kit.scene import Flat

    n = max(1, math.ceil((X1 - X0) / 16))
    mid = m.p[m.t][:, :, 0].mean(1)
    for i in range(n):
        p, q = X0 + (X1 - X0) * i / n, X0 + (X1 - X0) * (i + 1) / n
        keep = (mid >= (p if i else -1e9)) & (mid < (q if i < n - 1 else 1e9))
        used, t = np.unique(m.t[keep], return_inverse=True)
        k = Mesh(m.p[used], m.n[used], m.uv[used], t.reshape(-1, 3), m.m[used], m.c[used], m.e[used], m.g[used])
        room.flats.append(Flat(k, np.array([0, 0, z]), np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, -1.0]), 24))
    for c, l, w in lamps:
        room.lamp((c, yc, P_TOP - 0.004), (l / 2 - 0.03, 0, 0), (0, w / 2 - 0.04, 0), style.light, 8.5)
        room.lamp((c, yc, P_TOP - 0.004), (l / 2 - 0.03, 0, 0), (0, w / 2 - 0.04, 0), style.night, 0.6, group=1)


def light_trough(x, y, z, l, w, style: Style) -> Mesh:
    """A recessed ceiling light: steel rim, bright diffuser with cross blades."""
    m = Mesh()
    r = 0.028
    for s in (-1, 1):
        m += slab(x - l / 2, y + s * w / 2 - (r if s > 0 else 0), z - 0.012, x + l / 2, y + s * w / 2 + (0 if s > 0 else r), z + 0.02, 0.004).mat('steel')
        m += slab(x + s * l / 2 - (r if s > 0 else 0), y - w / 2, z - 0.012, x + s * l / 2 + (0 if s > 0 else r), y + w / 2, z + 0.02, 0.004).mat('steel')
    p = plane(l - 2 * r, w - 2 * r).rx(180).at(x, y, z + 0.004)
    m += p.glow(style.light, 7.0, 'day')
    for i in range(1, 4):
        xx = x - l / 2 + l * i / 4
        m += slab(xx - 0.006, y - w / 2 + r, z - 0.008, xx + 0.006, y + w / 2 - r, z + 0.004, 0).mat('paint', '#f4f4f0')
    return m


def passage_floor(room: Room, style: Style, y0, y1, edges) -> None:
    z = room.z0
    X0, X1 = edges[0], edges[-1]
    yc = (y0 + y1) / 2
    mw = 0.98  # half width of the mat
    m = Mesh()
    n = max(1, round((X1 - X0) / 2.0))
    for i in range(n):
        a, b = X0 + (X1 - X0) * i / n, X0 + (X1 - X0) * (i + 1) / n
        m += plane(b - a, 2 * mw, 2, 2).at((a + b) / 2, -yc, z).mat(style.floor, style.floor_tint)
        if i:
            m += slab(a - 0.004, -yc - mw, z - 0.01, a + 0.004, -yc + mw, z + 0.0008, 0).mat('rubber_flat')
        for s in (-1, 1):
            c = -yc + s * (mw + 0.035 + (P_HALF - mw - 0.035) / 2)
            m += plane(b - a, P_HALF - mw - 0.035, 2, 1).at((a + b) / 2, c, z).mat(style.side)
            if i:
                m += box(0.006, P_HALF - mw - 0.035, 0.01, 0).at(a, c, z - 0.0092).mat('rubber_flat')
            # It runs on under the wall's foot, a little lower, so no gap shows.
            m += plane(b - a, 0.07, 2, 1).at((a + b) / 2, -yc + s * (P_HALF + 0.025), z - 0.003).mat('steel_dark')
    for s in (-1, 1):
        y = -yc + s * (mw + 0.0175)
        m += slab(X0, y - 0.019, z - 0.02, X1, y + 0.019, z + 0.003, 0.003).mat('steel')
    from kit.scene import Flat

    k = max(1, math.ceil((X1 - X0) / 16))
    mid = m.p[m.t][:, :, 0].mean(1)
    for i in range(k):
        p, q = X0 + (X1 - X0) * i / k, X0 + (X1 - X0) * (i + 1) / k
        keep = (mid >= (p if i else -1e9)) & (mid < (q if i < k - 1 else 1e9))
        if not keep.any():
            continue
        used, t = np.unique(m.t[keep], return_inverse=True)
        w = Mesh(m.p[used], m.n[used], m.uv[used], t.reshape(-1, 3), m.m[used], m.c[used], m.e[used], m.g[used])
        room.flats.append(Flat(w, np.array([0, 0, z]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), 34))
