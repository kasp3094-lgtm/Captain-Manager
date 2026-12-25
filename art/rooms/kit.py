"""The ship's own architecture: hull plate, frames, overheads, decks, door frames, pipes.

Everything is bare structure under many coats of paint: nothing is panelled over. Wall pieces are
built along +X with the room side facing -Y and handed to Room.wall(). A `Style` sets the colours
and surfaces of a zone, so every deck has its own character from the same parts.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from kit.mesh import Mesh, bar, box, circle, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, sweep, torus
from kit.parts import rivets, wire
from kit.scene import Flat, Room
from props.structure import LEG, P_HALF, P_TOP, RED, WHITE

WALL = 0.14  # half the thickness between two rooms: each builds its own side
DOOR_W, DOOR_H = 1.1, 2.08
PLATE = 0.014  # where the wall's plate lies: this far behind the line of the wall
BAND, STRIPE = 1.05, 0.04  # the darker paint reaches this high, with the deck's colour on top of it


@dataclass(frozen=True)
class Style:
    low: str = '#585f60'  # wall, below the stripe
    high: str = '#848a89'  # wall, above it
    rib: str = '#656d6e'  # frames and beams
    ceiling: str = '#495051'  # the deckhead, up behind everything
    frame: str = '#343a3c'  # door frames, coamings
    accent: str = '#3e5445'  # the deck's own colour: a stripe along the wall
    backing: str = '#2a2c2d'
    light: str = WHITE
    # At night the ship is lit red, so that eyes stay used to the dark; white only where people work.
    night: str = RED
    strip: str = RED
    floor: str = 'nonskid'
    floor_tint: str | None = '#4d5253'
    side: str = 'plate'
    wall_mat: str = 'hull'


HAB = Style()
COMMAND = Style(low='#434c54', high='#6c767e', rib='#545e66', ceiling='#3b4349', frame='#2b3137', accent='#36536b', floor_tint='#43494d')
WEAPONS = Style(low='#50534b', high='#7a7d74', rib='#5f635b', ceiling='#42453f', frame='#31332e', accent='#6b352b', floor_tint='#4a4b48')
ENGINE = Style(low='#474945', high='#6f6f66', rib='#6d6447', ceiling='#393b39', frame='#2c2e2c', accent='#8a6b2c', light='#f1eee2', floor='plate', floor_tint=None, side='plate')
MEDICAL = Style(low='#6d827f', high='#a7b2ad', rib='#869490', ceiling='#717d7a', frame='#475656', accent='#4b8480', light='#eef6f4', floor='vinyl', floor_tint='#83908c')


def plating(x0, x1, z0, z1, tint, mat='hull', y=PLATE, seed=0) -> Mesh:
    """Plate from x0 to x1 and z0 to z1, flush with its neighbours. Its paint is shifted by `seed`,
    so that no two plates are chipped alike."""
    m = sheet(x1 - x0, z1 - z0, max(1, round((x1 - x0) / 1.5)), 1).at((x0 + x1) / 2, y, z0)
    m.uv = m.p[:, [0, 2]] + np.random.default_rng(seed).uniform(0, 2, 2)
    return m.mat(mat, tint)


def two_tone(x0, x1, z0, z1, style: Style, seed=0, low_mat=None, high_mat=None, stripe=True) -> Mesh:
    """Plate in the two colours of its zone, with the deck's stripe between them."""
    m = Mesh()
    if z0 < BAND:
        m += plating(x0, x1, z0, min(z1, BAND), style.low, low_mat or style.wall_mat, seed=seed)
    if z1 > BAND:
        m += plating(x0, x1, max(z0, BAND), z1, style.high, high_mat or style.wall_mat, seed=seed + 1)
    if stripe and z0 < BAND < z1:
        m += plating(x0, x1, BAND - STRIPE / 2, BAND + STRIPE / 2, style.accent, 'paint_worn', PLATE - 0.0012, seed)
    return m


def strap(x, z0, z1, tint, w=0.095, pitch=0.13) -> Mesh:
    """The upright flat bar over the joint between two plates, riveted down both edges."""
    y = PLATE - 0.0095
    m = slab(x - w / 2, y, z0, x + w / 2, PLATE + 0.002, z1, 0.003).mat('paint_worn', tint).worn(0.9)
    n = max(1, int((z1 - z0 - 0.05) / pitch))
    zs = z0 + (z1 - z0) * (np.arange(n) + 0.5) / n
    return m + rivets([(x + s * w * 0.29, z) for s in (-1, 1) for z in zs], 0.0105, 0.0075, tint).at(0, y, 0)


def stiffener(x, z0, z1, tint, deep=0.045) -> Mesh:
    """An upright flat bar welded on edge to the plate."""
    m = slab(x - 0.005, PLATE - deep, z0, x + 0.005, PLATE + 0.002, z1, 0.002).mat('paint_worn', tint).worn(0.9)
    m += slab(x - 0.012, PLATE - 0.004, z0, x + 0.012, PLATE + 0.002, z1, 0.0035).mat('paint_worn', tint)  # the weld
    return m


def manhole(w, h, tint, seed=0) -> Mesh:
    """An oval inspection cover on a ring of studs, its middle at the origin."""
    m = extrude(rrect(w, h, min(w, h) / 2, 9), 0.012, 0.003).rx(90).at(0, PLATE, 0).mat('paint_worn', tint).worn(0.8)
    n = max(10, round((w + h) * math.pi / 2 / 0.085))
    k = min(w, h) / 2
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        x = c * (k - 0.030) + (math.copysign(w / 2 - k, c) if w > h else 0)
        z = s * (k - 0.030) + (math.copysign(h / 2 - k, s) if h > w else 0)
        m += cyl(0.0085, 0.010, 6, 0.0015).rx(90).at(x, 0.003, z).mat('steel')
    g = np.random.default_rng(seed)
    z = -h * 0.10 + g.uniform(-0.02, 0.02)
    m += pipe([(-0.055, 0.002, z), (-0.055, -0.030, z), (0.055, -0.030, z), (0.055, 0.002, z)], 0.006, 0.015, 6).mat('steel')
    return m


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
    """An access hatch: a rounded lid with hinges and two quarter-turn locks."""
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


def cables(path, n=5, seed=0, spread=0.16, colours=('#22262a', '#1f2a33', '#3a2622', '#2c332a', '#7d6a34')) -> Mesh:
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


def pipes(x0, x1, y, z, radii=(0.03, 0.022), tints=('#5f6a68', '#7d8583'), clamps=2.0) -> Mesh:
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


def trunk(points, n=7, seed=0, r=0.052, sag=0.035) -> Mesh:
    """A round bundle of cables hung from point to point, sagging a little between them and tied in
    the middle."""
    g = np.random.default_rng(seed)
    p = np.array(points, float)
    m = Mesh()
    # Where each cable runs in the bundle: one in the middle, the rest round it.
    at = [(0.0, 0.0)] + [(math.cos(a) * r, math.sin(a) * r) for a in np.linspace(0, 2 * math.pi, n, endpoint=False) + g.uniform(0, 1)][: n - 1]
    tints = ('#17191b', '#1d2226', '#17191b', '#2b2320', '#20261f', '#17191b', '#5d5230', '#23282b')
    for i, (a, b) in enumerate(at):
        rad = g.uniform(0.012, 0.022) if i else 0.026
        path = []
        for j, (u, v) in enumerate(zip(p[:-1], p[1:])):
            low = sag * g.uniform(0.6, 1.3)
            for k in range(0 if j == 0 else 1, 5):
                q = u + (v - u) * k / 4
                w = 1 + 0.35 * math.sin(math.pi * k / 4) * g.uniform(0.4, 1)
                path.append(q + [0, a * w, b * w - low * 4 * (k / 4) * (1 - k / 4)])
        m += sweep(path, circle(rad, 6), caps=False, angle=100).mat('plastic', tints[i % len(tints)])
    for u, v in zip(p[:-1], p[1:]):
        c = (u + v) / 2 - [0, 0, sag]
        m += torus(r + 0.022, 0.006, 12, 5).ry(90).at(*c).mat('steel_dark')
    return m


def duct(x0, x1, y0, y1, z0, z1, tint, seam=1.2) -> Mesh:
    """A square sheet-metal air duct along X, flanged where its lengths meet."""
    n = max(1, round((x1 - x0) / seam))
    m = Mesh()
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        m += slab(a, y0, z0, b, y1, z1, 0.004).mat('paint_worn', tint).worn(0.4)
        if i:
            m += slab(a - 0.016, y0 - 0.018, z0 - 0.018, a + 0.016, y1 + 0.018, z1 + 0.018, 0.002).mat('paint_worn', tint).worn(0.9)
    return m


def door_frame(style: Style, w=DOOR_W, h=DOOR_H, deep=WALL, outer=0.17) -> Mesh:
    """The coaming round a hatch, seen from one side; X = 0 is its middle. Reaches `deep` back
    into the wall, as far as the hatch: the other side builds its own half."""
    f = 0.055  # how far it stands into the room
    a, b = w / 2, w / 2 + outer
    c = 0.10  # cut corners
    outline = [(-b, 0), (-a, 0), (-a, h - c), (-a + c, h), (a - c, h), (a, h - c), (a, 0), (b, 0), (b, h + 0.02), (b - 0.12, h + 0.14), (-b + 0.12, h + 0.14), (-b, h + 0.02)]
    m = extrude(outline, f + deep, 0.016).rx(90).at(0, deep, 0).mat('hull', style.frame).worn(0.9)
    # A steel knife-edge that the hatch's gasket closes on, worn bright.
    lip = [(-a, 0.0), (-a, h - c), (-a + c, h), (a - c, h), (a, h - c), (a, 0.0)]
    m += sweep([(x, -f - 0.001, z) for x, z in lip], rrect(0.014, 0.034, 0.003, 1), caps=False, up=(0, 1, 0)).mat('steel')
    # The sill: treads, and paint that says mind your step.
    m += slab(-a, -f, 0, a, deep, 0.022, 0.006).mat('steel').worn(0.5)
    for x in np.linspace(-a + 0.08, a - 0.08, 9):
        m += slab(x - 0.022, -f + 0.02, 0.021, x + 0.022, deep - 0.01, 0.025, 0.001).mat('steel_dark')
    # A doubling plate welded round it, bolted all the way.
    k = 0.05
    ring = [(b - k, 0.16), (b - k, h - 0.012), (b - 0.12 - k * 0.42, h + 0.14 - k), (-b + 0.12 + k * 0.42, h + 0.14 - k), (-b + k, h - 0.012), (-b + k, 0.16)]
    m += sweep([(x, -f - 0.001, z) for x, z in ring], rrect(0.060, 0.010, 0.002, 1), caps=True, up=(0, 1, 0)).mat('paint_worn', style.frame).worn(0.9)
    pts = np.array(ring)
    for p, q in zip(pts[:-1], pts[1:]):
        n = max(1, round(np.linalg.norm(q - p) / 0.21))
        for i in range(n):
            x, z = p + (q - p) * (i + 0.5) / n
            m += cyl(0.0125, 0.012, 6, 0.002).rx(90).at(x, -f - 0.004, z).mat('steel')
    return m


def frame_corners(a, b, top, colour, mat='hull') -> Mesh:
    """The bits of wall beside the cut top corners of a door's frame that reaches from a to b."""
    e = 0.14
    m = extrude([(a, top - e), (a + e, top), (a, top)], 0.031, 0) + extrude([(b, top - e), (b, top), (b - e, top)], 0.031, 0)
    return m.rx(90).at(0, 0.045, 0).mat(mat, colour)


def door_light(style: Style, w=DOOR_W, h=DOOR_H) -> Mesh:
    """Over a hatch: the ram that drives it, and two lamps that say whether it may be opened."""
    f = 0.055
    m = slab(-0.36, -f - 0.040, h + 0.020, 0.36, -f + 0.002, h + 0.082, 0.006).mat('paint_worn', style.frame).worn(0.9)
    m += cyl(0.017, 0.40, 10, 0.003).ry(90).at(-0.30, -f - 0.052, h + 0.051).mat('steel')
    m += cyl(0.023, 0.14, 10, 0.004).ry(90).at(-0.32, -f - 0.052, h + 0.051).mat('steel_dark')
    for x, c, on in ((0.20, '#ff4a30', 0.10), (0.275, '#58e08a', 3.2)):
        m += cyl(0.018, 0.010, 14, 0.002).rx(90).at(x, -f - 0.039, h + 0.051).mat('steel')
        m += cyl(0.0125, 0.008, 12, 0.002).rx(90).at(x, -f - 0.046, h + 0.051).glow(c, on, 'always')
    return m


def passage(room: Room, style: Style, doors, y0, y1, seed=1, ribs=None, lights=True, bare=()) -> None:
    """A straight passage along X from room.x0 to room.x1 between y0 (starboard) and y1 (port).

    `doors`: [(x, side, width, kind)], side 'stbd' or 'port'; kind 'door' or 'open'. `bare`:
    stretches of wall without a handrail, for things that stand there, [(side, from x, to x)].
    What fills the plain steel between the frames comes last, round what hangs there (Dress.steel).
    """
    g = np.random.default_rng(seed)
    X0, X1 = room.x0, room.x1
    L = X1 - X0
    yc = (y0 + y1) / 2
    if ribs is None:
        ribs = place_ribs(X0, X1, [(x, w) for x, _, w, _ in doors])
    room.ribs = ribs
    edges = [X0] + ribs + [X1]
    top = P_TOP + 0.02
    for side in ('stbd', 'port'):
        # Each wall is built left to right as seen from inside: with the plan's X on the starboard
        # side, against it on the port side.
        face = 'port' if side == 'stbd' else 'stbd'
        flip = side == 'port'
        y = y0 if side == 'stbd' else y1
        tox = (lambda x: x - X0) if not flip else (lambda x: X1 - x)
        gone = sorted(sorted((tox(a), tox(b))) for s, a, b in bare if s == side)
        ops = sorted((tox(x) - w / 2 - 0.17, tox(x) + w / 2 + 0.17, tox(x), w, kind) for x, s, w, kind in doors if s == side)

        def rail(a, b):
            for c, d in gone:
                if c < b and d > a:
                    if c - a > 0.4:
                        yield a, c - 0.05
                    a = max(a, d + 0.05)
            if b - a > 0.4:
                yield a, b

        run = Mesh()
        for a, b in zip(edges[:-1], edges[1:]):
            p, q = sorted((tox(a), tox(b)))
            at = p
            for s, e in [(o[0], o[1]) for o in ops if p < o[2] < q] + [(q, None)]:
                if s - at > 0.012:
                    run += slab(at, 0.034, 0, s, 0.045, top, 0).mat('steel_dark').behind()
                    run += slab(at, -0.006, 0, s, 0.034, 0.11, 0.005).mat('paint_worn', style.frame).worn(0.7)
                    run += two_tone(at, s, 0.10, top, style, int(g.integers(1 << 30)))
                    for c, d in rail(at + (0.17 if at == p and p > 0.01 else 0.05), s - (0.17 if e is None and q < L - 0.01 else 0.05)):
                        run += handrail(c, d)
                at = e
        for a, b, c, w, kind in ops:
            t = DOOR_H + 0.14
            run += slab(a, 0.034, t - 0.03, b, 0.045, top, 0).mat('steel_dark').behind()
            run += plating(a, b, t, top, style.high, seed=int(g.integers(1 << 30))) + frame_corners(a, b, t, style.high)
            run += door_frame(style, w, deep=WALL / 2).at(c, 0, 0)
            if kind == 'door':
                run += door_light(style, w).at(c, 0, 0)
        # Long walls are lit in pieces, so each piece's light sheet stays small.
        cut_wall(room, run, X0, X1, y, face, flip)
    for x in ribs:
        room.put('portal', x, yc, 'aft', tint=style.rib, foot=style.frame)
    if lights:
        frame_lights(room, style, doors, y0, y1)
    overhead(room, style, edges, yc, seed, lights)
    passage_floor(room, style, y0, y1, edges)


def frame_lights(room, style: Style, doors, y0, y1) -> None:
    """Upright tubes on the flanks of every other frame, now to port and now to starboard, so that
    from either end they climb away from you in a zigzag."""
    for i, x in enumerate(room.ribs):
        if i % 2:
            continue
        for face, s in (('aft', 1), ('fwd', -1)):
            port = (i // 2 % 2 == 0) == (s > 0)
            for side in ('port', 'stbd') if port else ('stbd', 'port'):
                near = min([9.0, *((dx - x) * s - w / 2 - 0.19 for dx, ds, w, _ in doors if ds == side and (dx - x) * s > 0)])
                if near > 0.11:
                    y = y1 - 0.066 if side == 'port' else y0 + 0.066
                    room.put('frame_light', x + s * 0.009, y, face, z=0.52, light=style.light, night=style.night)
                    break


def cut_wall(room, run, X0, X1, y, face, flip, piece=16.0, density=30):
    L = X1 - X0
    n = max(1, math.ceil(L / piece))
    for i, m in pieces(run, 0, L, n):
        room.wall(m, X0 if not flip else X1, y, face, density=density)


def pieces(m: Mesh, a, b, n):
    """Cuts a long mesh across X into n stretches of the same length."""
    mid = m.p[m.t][:, :, 0].mean(1)
    for i in range(n):
        p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        keep = (mid >= (p if i else -1e9)) & (mid < (q if i < n - 1 else 1e9))
        if keep.any():
            used, t = np.unique(m.t[keep], return_inverse=True)
            yield i, Mesh(m.p[used], m.n[used], m.uv[used], t.reshape(-1, 3), m.m[used], m.c[used], m.e[used], m.g[used])


def place_ribs(x0, x1, doors, pitch=2.4, clear=0.95):
    """Frames at a steady pitch, nudged clear of doors."""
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


def overhead(room: Room, style: Style, edges, yc, seed, lights=True) -> None:
    """What is over your head in a passage: bare deck plate with its stiffeners, an air duct to port,
    pipes and a cable tray to starboard, a trunk of cables through each frame's knees, and tubes in
    every other bay."""
    g = np.random.default_rng(seed + 77)
    z = room.z0 + P_TOP
    X0, X1 = edges[0], edges[-1]
    m = Mesh()
    for a, b in zip(edges[:-1], edges[1:]):
        p = plane(b - a, 2 * P_HALF + 0.09, max(1, round((b - a) / 1.2)), 2).rx(180).at((a + b) / 2, -yc, z)
        p.uv = p.p[:, :2] - [X0, -yc] + g.uniform(0, 2, 2)
        m += p.mat('hull', style.ceiling)
    m += slab(X0 - 0.03, -yc - P_HALF - 0.05, z + 0.03, X1 + 0.03, -yc + P_HALF + 0.05, z + 0.04, 0).mat('steel_dark').behind()
    for y in (-1.28, -0.86, -0.30, 0.22, 0.80, 1.28):
        n = max(1, round((X1 - X0) / 2.0))
        for i in range(n):
            a, b = X0 + (X1 - X0) * i / n, X0 + (X1 - X0) * (i + 1) / n
            m += slab(a, -yc + y - 0.005, z - 0.055, b, -yc + y + 0.005, z + 0.002, 0.002).mat('paint_worn', style.ceiling).worn(0.6)
    # Pipes and cables light up corner by corner. Ship space: port is -Y.
    s = duct(X0, X1, -yc - 0.72, -yc - 0.36, z - 0.245, z - 0.075, style.rib)
    s += pipes(X0, X1, -yc + 0.26, z - 0.165, (0.036, 0.026, 0.017), (style.rib, '#7d6a34', style.high))
    s += tray(X0, X1, -yc + 0.70, z - 0.215, seed, 0.20)
    stations = [X0 - 0.02, *edges[1:-1], X1 + 0.02]
    for y in (P_HALF - 0.235, -P_HALF + 0.235):
        s += trunk([(x, -yc + y, z - (P_TOP - 2.435)) for x in stations], 7, seed + (y > 0))
    for y, r, tint in ((0.022, 0.012, None), (0.026, 0.016, style.high), (0.020, 0.010, None)):
        zz = z - 0.20 + 0.048 * (r * 1000 % 7 - 3)
        for sgn in (-1, 1):
            n = max(2, int((X1 - X0) / 0.8))
            w = sweep([(x, -yc + sgn * (P_HALF - y), zz) for x in np.linspace(X0, X1, n)], circle(r, 6), caps=False, angle=100)
            s += w.mat('paint_worn', tint) if tint else w.mat('steel')
    room.add(s)
    room.ceiling_z = z
    room.dusk = style.night
    if lights:
        for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
            if i % 2 and b - a > 1.7:
                batten(room, m, (a + b) / 2, yc, 1.2, style, z - 0.055, strength=34, night=11)
    for i, k in pieces(m, X0, X1, max(1, math.ceil((X1 - X0) / 16))):
        room.flats.append(Flat(k, np.array([0, 0, z]), np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, -1.0]), 24))


def batten(room: Room, m: Mesh, x, y, l, style: Style, z, along=True, strength=30.0, night=0.0, drop=0.05, on=1) -> None:
    """A pair of tubes under a steel channel, with a wire guard, hung `drop` below z (ship height)
    in the overhead `m`. `night`: how strongly its red tube shines after lights out."""
    from kit.parts import tubes

    q = tubes(l, style.light, style.night, on=on).rx(90).at(0, l / 2, 0)  # its back up, along Y
    if along:
        q.rz(90)
    q.at(x, -y, z - drop)
    m += q
    for s in (-1, 1):
        k = s * l * 0.34
        cx, cy = (x + k, -y) if along else (x, -y + k)
        m += slab(cx - 0.016, cy - 0.016, z - drop, cx + 0.016, cy + 0.016, z + 0.055, 0.002).mat('steel_dark')
    h = z - drop - 0.090 - room.z0
    u, v = ((l / 2 - 0.05, 0, 0), (0, 0.045, 0)) if along else ((0.045, 0, 0), (0, l / 2 - 0.05, 0))
    if on:
        room.lamp((x, y, h), u, v, style.light, strength)
    if night:
        room.lamp((x, y, h), u, v, style.night, night, group=1)


def light_trough(x, y, z, l, w, style: Style) -> Mesh:
    """A flat lamp let into a ceiling: steel rim, bright glass with cross blades (the lift has one)."""
    m = Mesh()
    r = 0.028
    for s in (-1, 1):
        m += slab(x - l / 2, y + s * w / 2 - (r if s > 0 else 0), z - 0.012, x + l / 2, y + s * w / 2 + (0 if s > 0 else r), z + 0.02, 0.004).mat('steel')
        m += slab(x + s * l / 2 - (r if s > 0 else 0), y - w / 2, z - 0.012, x + s * l / 2 + (0 if s > 0 else r), y + w / 2, z + 0.02, 0.004).mat('steel')
    p = plane(l - 2 * r, w - 2 * r).rx(180).at(x, y, z + 0.004)
    m += p.glow(style.light, 7.0, 'day')
    for i in range(1, 4):
        xx = x - l / 2 + l * i / 4
        m += slab(xx - 0.006, y - w / 2 + r, z - 0.008, xx + 0.006, y + w / 2 - r, z + 0.004, 0).mat('steel')
    return m


def passage_floor(room: Room, style: Style, y0, y1, edges) -> None:
    """The deck of a passage: a gritty walkway down the middle, tread plate along the sides, a line in
    the deck's colour, and a steel strap where each frame crosses it."""
    z = room.z0
    X0, X1 = edges[0], edges[-1]
    yc = (y0 + y1) / 2
    mw = 0.98  # half width of the walkway
    m = Mesh()
    g = np.random.default_rng(int(X1 * 10) + int(z * 7))
    for a, b in zip(edges[:-1], edges[1:]):
        p = plane(b - a, 2 * mw, max(1, round(b - a)), 2).at((a + b) / 2, -yc, z)
        p.uv = p.p[:, :2] - [X0, -yc] + g.uniform(0, 2, 2)
        m += p.mat(style.floor, style.floor_tint)
        for s in (-1, 1):
            c = -yc + s * (mw + 0.035 + (P_HALF - mw - 0.035) / 2)
            m += plane(b - a, P_HALF - mw - 0.035, 2, 1).at((a + b) / 2, c, z).mat(style.side)
            # It runs on under the wall's foot, a little lower, so no gap shows.
            m += plane(b - a, 0.07, 2, 1).at((a + b) / 2, -yc + s * (P_HALF + 0.025), z - 0.003).mat('steel_dark')
            m += plane(b - a, 0.040, 2, 1).at((a + b) / 2, -yc + s * (mw - 0.075), z + 0.0008).mat('paint_worn', style.accent)
    for x in edges[1:-1]:
        m += slab(x - 0.055, -yc - P_HALF, z - 0.01, x + 0.055, -yc + P_HALF, z + 0.0030, 0.0015).mat('steel_dark').worn(0.9)
    for s in (-1, 1):
        y = -yc + s * (mw + 0.0175)
        m += slab(X0, y - 0.019, z - 0.02, X1, y + 0.019, z + 0.003, 0.003).mat('steel_dark').worn(0.9)
    for i, k in pieces(m, X0, X1, max(1, math.ceil((X1 - X0) / 16))):
        room.flats.append(Flat(k, np.array([0, 0, z]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), 34))
