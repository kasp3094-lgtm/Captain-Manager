"""Our own ship: the armour round the decks of content/ship/. What shows outside is where it is inside:
the gun forward of the railgun room, the missile cells beside their magazine, the bay door on the
hangar, lit windows where there are windows, the drives behind the drive room.

In plan coordinates y runs from starboard (0) to port (17); here 0 is the ship's middle and + is to
starboard, so y = 8.5 - plan y. Deck floors are at z 0, 3.5, 7 and 10.5.
"""
from __future__ import annotations

import math

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, bar, circle, cyl, extrude, lathe, pipe, rrect, slab, sphere, sweep
from kit.parts import rng
from ships.hull import (
    HULL, HULL_DARK, HULL_LIGHT, MARK, PRIMER, Hull, bell, dish, finish, flood, frame, handrail, hatch, lens, mark, mix, nav_light, on, plate, plates, radiator, rungs, shade, tank, thruster, trench, vent, windows,
)

MAIN = Hull([(-4, 1.8, 1.6, 7.6, 0.7, 0.8), (10, 9.6, -1.6, 10.8, 1.9, 1.2), (80, 9.6, -1.6, 10.8, 1.9, 1.2), (86, 8.7, -1.0, 10.2, 2.0, 1.6)])
HOUSE = Hull([(6.4, 6.8, 9.4, 11.5, 0.05, 0.5), (8.7, 7.8, 9.4, 15.0, 0.05, 1.1), (23.0, 8.1, 9.4, 15.0, 0.05, 1.1), (24.4, 8.1, 9.4, 14.2, 0.05, 0.9), (64.0, 8.1, 9.4, 14.2, 0.05, 0.9), (65.6, 7.6, 9.4, 13.0, 0.05, 0.9)])
BLOCK = Hull([(85.4, 7.5, 0.0, 9.4, 1.7, 1.7), (95.0, 7.0, 0.3, 9.1, 1.7, 1.7)])
GUN = (5.35, 4.85)  # y, z of the barrel: as the gun stands in its room


def up(z, low=0.3, high=9.6):
    """How far up the main hull's side a height is."""
    return (z - low) / (high - low)


def gun() -> Mesh:
    """The main battery outside: a casemate on the starboard bow, two rails in their clamps, a muzzle."""
    y, z = GUN
    m = Mesh()
    house = Hull([(-1.4, 1.35, z - 1.35, z + 1.35, 0.6, 0.6), (1.2, 1.9, z - 1.9, z + 1.9, 0.7, 0.7), (11.0, 1.9, z - 1.9, z + 1.9, 0.7, 0.7)], y)
    m += house.core(0.35)
    for s, name in enumerate(('stbd', 'stbd_up', 'deck', 'port_up', 'port', 'port_low', 'belly', 'stbd_low')):
        for p in plates(house.side(name), -1.35, 10.9, 0, 1, 1, (2.6, 4.2), 40 + s, 0.35, 0.08, shade(HULL, -0.06), rough=0.03, bevel=0.06):
            m += p
    # The face of it, and the opening the rails come out of.
    face = extrude(rrect(2.5, 2.5, 0.5), 0.25, 0.08, holes=[rrect(1.25, 1.55, 0.2)]).mat('paint_worn', MARK).worn(1.3)
    m += face.ry(-90).at(-1.45, y, z)
    end = -9.2
    for s in (-1, 1):
        m += slab(end, y - 0.24, z + s * 0.44 - 0.22, 3.0, y + 0.24, z + s * 0.44 + 0.22, 0.05).mat('steel')
        m += pipe([(3.0, y + s * 0.44, z), (end + 1.0, y + s * 0.44, z)], 0.11, 0, 8).mat('steel_dark')
        m += pipe([(3.0, y + s * 0.40, z + 0.46), (end + 1.6, y + s * 0.40, z + 0.46)], 0.07, 0, 6).mat('galv')
    for i, x in enumerate(np.arange(end + 0.9, -1.8, 1.05)):
        clamp = extrude(rrect(1.44, 1.78, 0.26), 0.34, 0.05, holes=[rrect(0.62, 1.34, 0.1)]).mat('paint_worn', HULL_DARK if i % 2 else shade(HULL_DARK, -0.15)).worn(1.3)
        m += clamp.ry(-90).at(x + 0.17, y, z)
    muzzle = extrude(rrect(1.7, 2.1, 0.32), 0.9, 0.14, holes=[rrect(0.62, 1.34, 0.1)]).mat('paint_worn', '#474d4f').worn(1.4)
    m += muzzle.ry(-90).at(end + 0.95, y, z)
    # A strut to the stem carries the far end.
    m += bar([(-3.4, y - 0.7, z - 0.2), (-3.0, 1.4, z - 0.6)], 0.34, 0.5, r=0.05).mat('paint_worn', HULL_DARK)
    m += bar([(-3.4, y - 0.7, z + 0.2), (-3.0, 1.4, z + 1.0)], 0.34, 0.5, r=0.05).mat('paint_worn', HULL_DARK)
    return m


def cells() -> Mesh:
    """Eight missile cells in an armoured box on the starboard side, each under its own lid."""
    side = MAIN.side('stbd')
    x0, x1, z0, z1 = 40.8, 50.4, 3.5, 7.1
    m = Mesh()
    w, h = x1 - x0, z1 - z0
    base = extrude(rrect(w, h, 0.25), 0.55, 0.12).mat('paint_worn', shade(HULL, -0.12)).worn(1.2)
    for i in range(4):
        for j in range(2):
            cx, cy = (i - 1.5) * 2.28, (j - 0.5) * 1.66
            base += extrude(rrect(2.0, 1.42, 0.16), 0.12, 0.03).at(cx, cy, 0.53).mat('paint_worn', '#3b4143')
            base += extrude(rrect(1.80, 1.22, 0.14), 0.16, 0.06).at(cx, cy, 0.62).mat('paint_worn', HULL_LIGHT if (i + j) % 3 else HULL).worn(1.2)
            for s in (-0.5, 0.5):
                base += slab(cx + s - 0.12, cy + 0.50, 0.62, cx + s + 0.12, cy + 0.78, 0.86, 0.02).mat('steel_dark')
            base += slab(cx - 0.62, cy - 0.44, 0.775, cx + 0.62, cy - 0.34, 0.785, 0).mat('paint_worn', MARK)
            d = decal(f'number:{j * 4 + i + 1}', h=0.62)
            base += d.at(0, 0, -0.31).rx(-90).at(cx, cy + 0.06, 0.79)
    m += on(base, side, (x0 + x1) / 2, up((z0 + z1) / 2), -0.1, (0, 0, 1))
    return m


def bay_door() -> list:
    """The hangar's door on the port side, shut: heavy slats in a marked frame."""
    side = MAIN.side('port')
    x0, x1, z0, z1 = 28.9, 40.3, 0.1, 4.9
    at = lambda x, z: 1 - up(z)  # the port facet runs downwards
    w, h = x1 - x0, z1 - z0
    m = Mesh()
    for i in range(8):
        y = -h / 2 + h * (i + 0.5) / 8
        m += slab(-w / 2, y - h / 16 + 0.03, 0, w / 2, y + h / 16 - 0.03, 0.22, 0.05).mat('hull', shade(HULL, -0.10 + 0.05 * (i % 3))).worn(1.2)
    for s in (-1, 1):
        m += slab(s * (w / 2 + 0.35) - 0.4, -h / 2 - 0.7, 0, s * (w / 2 + 0.35) + 0.4, h / 2 + 0.7, 0.62, 0.08).mat('paint_worn', MARK).worn(1.4)
        m += slab(-w / 2 - 0.7, s * (h / 2 + 0.35) - 0.35, 0, w / 2 + 0.7, s * (h / 2 + 0.35) + 0.35, 0.55, 0.08).mat('paint_worn', HULL_DARK).worn(1.3)
    mid = (x0 + x1) / 2
    out = [on(m, side, mid, at(0, (z0 + z1) / 2), -0.25, (0, 0, 1))]
    out.append(mark('number:1', side, mid - 4.0, at(0, 2.6), h=2.4, out=0.03))
    out.append(on(flood().rx(0), side, x0 + 1.5, at(0, 6.0), 0.0, (0, 0, -1)))
    out.append(on(flood(), side, x1 - 1.5, at(0, 6.0), 0.0, (0, 0, -1)))
    return out


def turret() -> Mesh:
    """Point defence: two barrels and their own eyes on a drum that turns all the way round."""
    m = lathe([(2.05, 0), (2.05, 0.35), (1.85, 0.55), (1.85, 1.0), (0, 1.0)], 32, 35).mat('paint_worn', HULL_DARK).worn(1.2)
    body = extrude([(-1.25, -1.15), (1.35, -1.15), (1.7, -0.6), (1.7, 0.6), (1.35, 1.15), (-1.25, 1.15), (-1.55, 0.7), (-1.55, -0.7)], 1.55, 0.22).mat('paint_worn', HULL).worn(1.3)
    m += body.at(0, 0, 1.0)
    for s in (-1, 1):
        m += slab(-0.6, s * 1.45 - 0.32, 1.25, 1.0, s * 1.45 + 0.32, 2.15, 0.1).mat('paint_worn', HULL_DARK).worn(1.2)
    for s in (-1, 1):
        for i in range(5):  # two bundles of barrels
            a = 2 * math.pi * i / 5
            m += pipe([(-1.4, s * 0.46 + 0.13 * math.cos(a), 1.9 + 0.13 * math.sin(a)), (-4.4, s * 0.46 + 0.13 * math.cos(a), 1.9 + 0.13 * math.sin(a))], 0.05, 0, 6).mat('steel_dark')
        for x in (-2.2, -3.2, -4.2):
            m += cyl(0.24, 0.12, 14, 0.02).ry(90).at(x, s * 0.46, 1.9).mat('steel')
        m += cyl(0.30, 0.9, 16, 0.05).ry(90).at(-2.3, s * 0.46, 1.9).mat('paint_worn', '#454b4d')
    m += sphere(0.50, 16, 10).at(0.55, 0, 2.75).mat('paint', '#a8aca6')
    m += cyl(0.42, 0.35, 16, 0.04).at(0.55, 0, 2.4).mat('paint_worn', HULL_DARK)
    return m + lens(0.26, 0.4).ry(-90).at(-1.35, 0, 2.15)


def mast() -> Mesh:
    """The sensor mast: four legs and their bracing, flat arrays, the search bar, whips, a light."""
    m = Mesh()
    H, a, b = 8.6, 1.7, 0.62
    legs = lambda z: a + (b - a) * z / H
    m += extrude(rrect(4.6, 4.6, 0.5), 0.6, 0.12).mat('paint_worn', HULL_DARK).worn(1.2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m += bar([(sx * a, sy * a, 0.5), (sx * b, sy * b, H)], 0.22, 0.22, r=0.03).mat('paint_worn', '#6b7272').worn(1.1)
    zs = [0.6, 2.2, 3.7, 5.1, 6.4, 7.6]
    for k, (z0, z1) in enumerate(zip(zs[:-1], zs[1:])):
        r0, r1 = legs(z0), legs(z1)
        for s in (-1, 1):
            f = 1 if k % 2 else -1
            m += bar([(-f * r0, s * r0, z0), (f * r1, s * r1, z1)], 0.10, 0.10, r=0.01).mat('paint_worn', '#6b7272')
            m += bar([(s * r0, f * r0, z0), (s * r1, -f * r1, z1)], 0.10, 0.10, r=0.01).mat('paint_worn', '#6b7272')
            m += bar([(-r1, s * r1, z1), (r1, s * r1, z1)], 0.12, 0.12, r=0.01).mat('paint_worn', '#6b7272')
            m += bar([(s * r1, -r1, z1), (s * r1, r1, z1)], 0.12, 0.12, r=0.01).mat('paint_worn', '#6b7272')
    # Flat arrays on four sides, a platform with a rail, the search bar and its drum.
    for i in range(4):
        p = extrude(rrect(2.0, 1.7, 0.12), 0.22, 0.05).mat('paint_worn', HULL_LIGHT).worn(1)
        p += slab(-0.85, -0.70, 0.215, 0.85, 0.70, 0.23, 0).mat('plate')
        m += p.rx(90).at(0, -1.25, 3.0).rz(90 * i)
    m += cyl(1.7, 0.14, 24, 0.03).at(0, 0, 5.1).mat('paint_worn', HULL_DARK)
    for i in range(12):
        q, w = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
        for z in (5.7, 6.1):
            m += pipe([(1.62 * math.cos(q), 1.62 * math.sin(q), z), (1.62 * math.cos(w), 1.62 * math.sin(w), z)], 0.028, 0, 5).mat('paint_worn', '#8b9290')
        m += pipe([(1.62 * math.cos(q), 1.62 * math.sin(q), 5.2), (1.62 * math.cos(q), 1.62 * math.sin(q), 6.1)], 0.026, 0, 5).mat('paint_worn', '#8b9290')
    m += cyl(0.55, 0.9, 18, 0.06).at(0, 0, H).mat('paint_worn', HULL_DARK)
    sweep_bar = Mesh()
    sweep_bar += slab(-0.32, -3.1, 0, 0.05, 3.1, 1.05, 0.08).mat('paint_worn', HULL_LIGHT).worn(1.1)
    sweep_bar += slab(-0.36, -2.95, 0.12, -0.31, 2.95, 0.93, 0).mat('plate')
    for y in np.linspace(-2.6, 2.6, 7):
        sweep_bar += bar([(0.05, y, 0.1), (0.42, y * 0.8, 0.5), (0.05, y, 0.95)], 0.07, 0.07, r=0.01).mat('paint_worn', '#6b7272')
    m += sweep_bar.rz(24).at(0, 0, H + 0.95)
    m += cyl(0.13, 2.6, 8, 0.02).at(0, 0, H + 0.9).mat('steel_dark')
    m += sphere(0.42, 14, 10).at(0, 0, H + 3.4).mat('paint', '#a8aca6')
    m += nav_light('#ffffff', 9, 0.13).at(0, 0, H + 3.75)
    for x, y, h in ((1.0, 1.0, 5.2), (-1.0, 1.1, 4.1), (1.1, -1.0, 6.2), (-1.1, -1.0, 3.3)):
        m += pipe([(x, y, 5.2), (x * 1.25, y * 1.25, 6.6), (x * 1.3, y * 1.3, 6.6 + h)], 0.035, 0.2, 5).mat('steel_dark')
    m += rungs(7.4).rx(83).at(-legs(0.6) - 0.05, 0, 0.7).rz(0)
    return m


def comms() -> Mesh:
    """The comms array: the big dish on its yoke, a small one beside it, a rack of antennas."""
    m = extrude(rrect(5.4, 4.4, 0.4), 0.7, 0.14).mat('paint_worn', HULL_DARK).worn(1.2)
    m += cyl(1.0, 1.3, 24, 0.1).at(-0.4, 0, 0.6).mat('paint_worn', HULL)
    for s in (-1, 1):
        m += bar([(-0.4, s * 0.85, 1.6), (-0.1, s * 1.0, 3.6)], 0.5, 0.26, r=0.05).mat('paint_worn', HULL).worn(1.2)
    m += pipe([(-0.1, -1.1, 3.4), (-0.1, 1.1, 3.4)], 0.2, 0, 12).mat('steel')
    m += dish(2.7, 0.8).at(0, 0, 0.55).ry(52).rz(158).at(-0.1, 0, 3.4)
    m += dish(0.95, 0.3).at(0, 0, 0.3).ry(-38).rz(-40).at(2.0, 1.35, 1.7)
    m += cyl(0.16, 1.0, 10, 0.02).at(2.0, 1.35, 0.7).mat('paint_worn', HULL)
    for i, (y, h) in enumerate(((-1.8, 5.6), (-1.35, 4.2), (-0.9, 6.4), (-0.45, 3.6))):
        m += pipe([(2.2, y, 0.7), (2.2, y, 0.7 + h)], 0.04, 0, 5).mat('steel_dark')
        m += cyl(0.12, 0.35, 8, 0.02).at(2.2, y, 0.7).mat('paint_worn', '#8b9290')
    return m


def drives() -> list:
    """Behind the drive room: tanks and frames in the open, the thrust plate, two main drives, verniers."""
    parts = [BLOCK.core(0.5, '#33393b')]
    for i, x in enumerate(np.linspace(86.6, 94.2, 6)):
        parts.append(sweep([(x, *p) for p in [*BLOCK.ring(BLOCK.st[0]), BLOCK.ring(BLOCK.st[0])[0]]], rrect(0.5, 0.42, 0.06), caps=False, angle=30).mat('paint_worn', HULL if i % 2 else HULL_DARK).worn(1.2))
    g = rng(77)
    for name in ('stbd', 'port', 'deck', 'belly', 'stbd_up', 'port_up'):
        parts += trench(BLOCK.side(name), 86.8, 94.0, 0.04, 0.96, int(g.integers(1000)), 0.35, 7.0, 1.1)
    for s in (-1, 1):
        for z in (2.4, 7.0):
            parts.append(tank(1.25, 7.4).at(90.4, s * 8.0, z))
        parts.append(bar([(87.6, s * 8.3, 2.0), (87.6, s * 8.3, 7.4)], 0.3, 0.3, r=0.03).mat('paint_worn', HULL_DARK))
        parts.append(bar([(93.2, s * 8.3, 2.0), (93.2, s * 8.3, 7.4)], 0.3, 0.3, r=0.03).mat('paint_worn', HULL_DARK))
    wall = extrude(rrect(15.6, 10.2, 1.9), 0.8, 0.16).mat('paint_worn', shade(HULL, -0.08)).worn(1.3)  # long side across
    parts.append(wall.rz(90).ry(90).at(94.8, 0, 4.7))
    for s in (-1, 1):
        parts.append(bell(3.35, 7.0).ry(90).at(96.2, s * 3.95, 4.7))
        for z in (0.9, 8.5):
            parts.append(bell(0.62, 1.7, strength=6).ry(90).at(95.6, s * 6.6, z))
        parts.append(bell(0.62, 1.7, strength=6).ry(90).at(95.6, s * 0.0 + 0.0001, 4.7 + s * 3.9))
        for a in (35, 90, 145, 215, 270, 325):  # struts to the thrust plate
            c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
            parts.append(bar([(95.6, s * 3.95 + 3.4 * c, 4.7 + 3.4 * q), (98.4, s * 3.95 + 2.75 * c, 4.7 + 2.75 * q)], 0.16, 0.16, r=0.02).mat('steel_dark'))
    return parts


def patrol():
    """The patrol ship, whole."""
    p = [MAIN.core(), HOUSE.core()]
    g = rng(11)
    sb, pt = MAIN.side('stbd'), MAIN.side('port')
    # Starboard: a heavy belt low down, the pipe trench, armour round the windows and the cells.
    p += plates(sb, -3.95, 80, 0, up(3.2), 1, (9, 17), 1, 0.6, tint=shade(HULL, -0.05), rough=0.12)
    p += trench(sb, 12.5, 40.3, up(3.3), up(4.5), 2)
    p += trench(sb, 51.0, 79.8, up(3.3), up(4.5), 3)
    gunport = (-3.9, 9.2, up(2.7), up(7.0))
    p += plates(sb, -3.95, 12.3, up(3.3), up(4.5), 1, (3, 5), 4, 0.6, holes=[gunport])
    wins = [(31.4, 43.6, up(7.35), 1.0)]
    box_ = (40.6, 50.6, 0.3, up(7.25))
    p += plates(sb, -3.95, 80, up(4.6), 1.0, 2, (7, 15), 5, 0.55, holes=[*wins, box_, gunport])
    p += plates(sb, 31.4, 43.6, up(7.35), 1.0, 1, (6, 6.2), 6, 0.45, tint=HULL_DARK, rough=0.0, odd=0)
    p.append(cells())
    # Port: the same, round the hangar door.
    door = (28.0, 41.2, 1 - up(5.9), 1.0)
    rec = [(72.2, 78.8, 0.0, 1 - up(7.35))]
    p += plates(pt, -3.95, 80, 1 - up(3.2), 1.0, 1, (9, 17), 7, 0.6, tint=shade(HULL, -0.05), rough=0.12, holes=[door])
    p += trench(pt, 12.5, 27.8, 1 - up(4.5), 1 - up(3.3), 8)
    p += trench(pt, 41.4, 79.8, 1 - up(4.5), 1 - up(3.3), 9)
    p += plates(pt, -3.95, 12.3, 1 - up(4.5), 1 - up(3.3), 1, (3, 5), 10, 0.6)
    p += plates(pt, -3.95, 80, 0.0, 1 - up(4.6), 2, (7, 15), 12, 0.55, holes=[*rec, door])
    p += plates(pt, 72.2, 78.8, 0.0, 1 - up(7.35), 1, (6, 7), 13, 0.45, tint=HULL_DARK, rough=0.0, odd=0)
    p += bay_door()
    # Edges, deck and belly.
    for k, name in enumerate(('stbd_up', 'port_up', 'stbd_low', 'port_low')):
        p += plates(MAIN.side(name), -3.95, 80, 0, 1, 1, (8, 16), 20 + k, 0.5, tint=shade(HULL, 0.05 if 'up' in name else -0.08), rough=0.08)
    p += plates(MAIN.side('deck'), -3.95, 7.2, 0, 1, 2, (3, 5), 30, 0.5, tint=HULL)
    p += plates(MAIN.side('deck'), 65.0, 80, 0.02, 0.98, 4, (4, 7), 31, 0.4, tint=shade(HULL, -0.10))
    p += plates(MAIN.side('belly'), -3.95, 80, 0.0, 0.36, 2, (6, 10), 32, 0.5, tint=shade(HULL, -0.08))
    p += plates(MAIN.side('belly'), -3.95, 80, 0.64, 1.0, 2, (6, 10), 33, 0.5, tint=shade(HULL, -0.08))
    p += trench(MAIN.side('belly'), 10.5, 79.5, 0.38, 0.62, 34, 0.5, 2.2, 1.3)
    p += plates(MAIN.side('belly'), -3.95, 10.4, 0.36, 0.64, 1, (4, 6), 35, 0.5, tint=HULL_DARK)
    for name in ('stbd', 'port', 'stbd_up', 'port_up', 'deck', 'belly', 'stbd_low', 'port_low'):  # the taper aft
        p += plates(MAIN.side(name), 80.05, 85.9, 0, 1, 2 if name in ('stbd', 'port', 'deck', 'belly') else 1, (4, 7), 50 + len(name), 0.45, tint=shade(HULL, -0.12))
    # The stem: a blunt block of armour with a slit of lights and tow points.
    ends = [(-1.85, 1.9), (1.85, 1.9), (1.85, 7.3), (-1.85, 7.3)]
    p.append(plate([(-4.35, y, z) for y, z in ends[::-1]], 0.7, 0.16, shade(HULL, 0.04), wear=1.4))
    for z in (3.0, 6.2):
        p.append(slab(-4.75, -1.3, z - 0.2, -4.3, 1.3, z + 0.2, 0.08).mat('paint_worn', HULL_DARK).worn(1.4))
    for s in (-1, 1):
        p.append(lens(0.42, 0.5).ry(-90).at(-4.35, s * 0.85, 4.6))
    # The deckhouse: the bridge behind its brow, cabins aft of it.
    hs, hp = HOUSE.side('stbd'), HOUSE.side('port')
    t = lambda z: (z - 9.45) / (13.3 - 9.45)
    holes = [(33.6, 39.2, t(11.0), t(13.1)), (49.4, 58.2, t(11.0), t(13.1)), (59.6, 64.0, t(11.0), t(13.1))]
    p += plates(hs, 6.45, 65.5, 0.0, 1.0, 2, (7, 14), 60, 0.4, tint=HULL_LIGHT, holes=holes, rough=0.06)
    p += plates(hp, 6.45, 65.5, 0.0, 1.0, 2, (7, 14), 61, 0.4, tint=HULL_LIGHT, rough=0.06)
    for a, b, q, r in holes:
        p += plates(hs, a, b, q, r, 1, (9, 10), 62, 0.35, tint=HULL_DARK, rough=0, odd=0)
    p.append(on(windows(3, 1.35), hs, 36.4, t(12.0), 0.0, (0, 0, 1)))
    p.append(on(windows(5, 1.45, dark=(1,)), hs, 53.8, t(12.0), 0.0, (0, 0, 1)))
    p.append(on(windows(1, 3.0, 2.7, 1.1, strength=0.9), hs, 62.0, t(12.0), 0.0, (0, 0, 1)))
    for x, dark in ((34.25, (2,)), (40.75, ())):
        p.append(on(windows(3, 1.45, dark=dark), sb, x, up(8.45), -0.05, (0, 0, 1)))
    p.append(on(windows(3, 1.55, dark=(0,)), pt, 75.5, 1 - up(8.45), -0.05, (0, 0, 1)))
    for k, name in enumerate(('stbd_up', 'port_up')):
        p += plates(HOUSE.side(name), 6.45, 65.5, 0, 1, 1, (8, 14), 64 + k, 0.35, tint=HULL_LIGHT, rough=0.03)
    roof = HOUSE.side('deck')
    pads = [(25.6, 31.0, 0.32, 0.68), (41.8, 46.4, 0.32, 0.68), (55.2, 60.8, 0.33, 0.67)]
    p += plates(roof, 23.1, 65.5, 0.0, 1.0, 5, (4, 7), 66, 0.3, tint=shade(HULL, -0.03), holes=pads, rough=0.05)
    p += plates(roof, 8.7, 23.0, 0.0, 1.0, 3, (4, 7), 67, 0.4, tint=HULL_LIGHT, rough=0.05)
    for q in pads:
        p += plates(roof, *q, 1, (9, 9.5), 68, 0.35, tint=HULL_DARK, rough=0, odd=0)
    # The brow over the bridge: no glass, only optical heads behind armoured lips.
    front = plates(roof, 6.45, 8.65, 0.0, 1.0, 5, (3, 4), 69, 0.45, tint=shade(HULL_LIGHT, -0.05), rough=0.02, odd=0)
    p += front
    n = roof.normal(7.4)
    for i, y in enumerate((-4.6, -2.3, 0.0, 2.3, 4.6)):
        c, r = frame(roof, 7.5, 0.5, 0.0)
        eye = extrude(rrect(1.7, 1.3, 0.2), 0.5, 0.12).mat('paint_worn', HULL_DARK).worn(1.3) + lens(0.42 if i % 2 else 0.54, 0.45).at(0, 0, 0.42)
        eye += slab(-0.85, 0.52, 0.4, 0.85, 0.66, 1.25, 0.05).mat('paint_worn', HULL_LIGHT).worn(1.2)
        q = eye.copy()
        across = np.array([0, -1.0, 0])
        q._rot(np.stack([across, np.cross(n, across), n], 1))
        p.append(q.at(c[0], y, c[2]))
    p.append(slab(5.7, -5.9, 10.1, 6.7, 5.9, 11.1, 0.2).mat('paint_worn', HULL_DARK).worn(1.4))
    # On the roof.
    z = 14.2
    p.append(mast().at(28.3, 0, z))
    p.append(turret().at(44.1, 0, z))
    p.append(comms().at(58.0, 0, z))
    for s in (-1, 1):
        p.append(handrail(38.0).at(25.2, s * 6.75, z))
        p.append(pipe([(24.8, s * 4.6, z + 0.2), (41.0, s * 4.6, z + 0.2), (41.6, s * 3.4, z + 0.2), (54.0, s * 3.4, z + 0.2)], 0.17, 0.5, 8).mat('galv'))
        p.append(nav_light('#4dff86' if s > 0 else '#ff3a2e', 7).rx(-90 * s).at(20.0, s * 8.25, 13.0))
        p.append(nav_light('#4dff86' if s > 0 else '#ff3a2e', 7).rx(-90 * s).at(79.0, s * 9.75, 8.4))
    for x, y, m in ((34.0, 2.6, hatch(1.3, 0.9)), (36.8, -2.4, vent(2.4, 1.6, 8)), (39.6, 1.2, vent(1.6, 1.2)), (48.8, -1.6, hatch(1.6, 1.1)), (50.8, 1.9, vent(2.6, 1.8, 9)), (52.6, -2.4, vent(1.6, 1.2)), (62.6, 2.3, hatch(1.3, 0.9)), (63.2, -2.6, vent(1.8, 1.2)), (12.0, 3.6, hatch(1.3, 0.9)), (17.0, -3.0, vent(2.6, 1.6, 8)), (20.4, 2.6, vent(1.8, 1.2))):
        p.append(m.at(x, y, z if x > 24 else 15.0))
    for k in range(26):  # boxes and stubs between them
        x, y = float(g.uniform(32, 64)), float(g.uniform(-6, 6))
        if any(a - 0.6 < x < b + 0.6 and abs(y) < 3.1 for a, b, *_ in pads):
            continue
        a, b, c = g.uniform(0.3, 1.3), g.uniform(0.3, 0.9), g.uniform(0.2, 0.8)
        p.append(slab(x - a / 2, y - b / 2, z, x + a / 2, y + b / 2, z + c, 0.05).mat('paint_worn', [HULL_DARK, HULL_LIGHT, '#6a6350'][int(g.integers(3))]).worn(1.2))
    # Aft deck: the radiators, canted out, and the pipes that feed them.
    for s in (-1, 1):
        p.append(radiator(18.0, 5.0, 9).rx(-16 * s).at(66.6, s * 5.6, 10.75))
        p.append(radiator(13.2, 3.0, 7).rx(180 + 20 * s).at(70.0, s * 5.0, -1.55))
        p.append(pipe([(66.0, s * 5.6, 11.1), (65.4, s * 4.0, 11.4), (64.4, s * 3.4, 12.0)], 0.3, 0.6, 10).mat('galv'))
    for x, y in ((69.0, 0.0), (74.2, -1.2), (77.6, 1.6)):
        p.append(tank(0.9, 3.2, '#6d7470').rz(90).at(x, y, 11.7))
    for x, y, m in ((71.6, 2.4, hatch(1.6, 1.1)), (72.0, -2.6, vent(2.4, 1.6, 8)), (76.0, 0.6, vent(1.8, 1.4))):
        p.append(m.at(x, y, 10.8))
    # Beneath: the second turret, and the search radar's dome under the bow.
    p.append(turret().rx(180).at(57.0, 0, -1.35))
    dome = lathe([(2.3, 0), (2.3, 0.4), (2.05, 1.15), (1.35, 1.85), (0.6, 2.15), (0.0, 2.2)], 32, 60).mat('paint', '#9aa09b').worn(0.5)
    p.append((dome + lathe([(2.75, -0.3), (2.75, 0.25), (2.3, 0.42), (2.3, 0.1)], 32, 30).mat('paint_worn', HULL_DARK)).rx(180).at(13.2, 0, -1.5))
    # Thrusters at the four corners, way in and rungs, stencils.
    for x in (15.5, 77.0):
        for name, s in (('stbd_up', 1), ('port_up', -1), ('stbd_low', 1), ('port_low', -1)):
            p.append(on(thruster(), MAIN.side(name), x, 0.5, 0.05, None, 45))
    for side, tt, xs in ((sb, lambda q: up(q), (22.6, 60.8)), (pt, lambda q: 1 - up(q), (21.0, 47.4))):
        for x in xs:
            p.append(on(hatch(1.0, 1.7, HULL_LIGHT), side, x, tt(8.0), 0.05, (0, 0, 1)))
            p.append(on(rungs(4.6), side, x + 1.1, tt(5.0), 0.05, (0, 0, 1)))
            p.append(on(flood(5), side, x, tt(9.3), 0.0, (0, 0, -1)))
    p.append(gun())
    p.append(mark('stencil:hull', sb, 17.2, up(7.2), h=2.7, out=0.06))
    p.append(mark('stencil:hull', pt, 17.2, 1 - up(7.2), h=2.7, out=0.06))
    p.append(mark('stencil:ship', hs, 27.9, t(11.4), h=1.75, out=0.10, tint='#d9dcd6'))
    p.append(mark('stencil:ship', hp, 31.0, 1 - t(11.4), h=1.75, out=0.10, tint='#d9dcd6'))
    p.append(mark('sign:crest', hs, 14.4, t(11.6), h=2.3, out=0.10))
    p.append(mark('sign:crest', hp, 14.4, 1 - t(11.6), h=2.3, out=0.10))
    p += drives()
    lamps = []
    for s in (-1, 1):  # what the drives light up of themselves
        lamps.append(((96.6, s * 3.95, 4.7), (0, 1.1, 0), (0, 0, 1.1), '#a9d4ff', 60, 0))
        lamps.append(((101.5, s * 3.95, 4.7), (0, 0, 1.4), (0, 1.4, 0), '#a9d4ff', 3.0, 0))
    # Work lights: down the bay door, over the way in, on the hull number.
    for x, y, z0, k in ((30.4, -10.4, 6.0, 26), (38.8, -10.4, 6.0, 26), (47.4, -10.3, 9.2, 10), (21.0, -10.3, 9.2, 14), (22.6, 10.3, 9.2, 14), (60.8, 10.3, 9.2, 10)):
        lamps.append(((x, y, z0), (0.5, 0, 0), (0, 0.4 * np.sign(y), 0.12), '#fff1d8', k, 1))
    return finish('patrol', 'Our own ship', p, lamps, [(-4, -9.6, -1.6, 86, 9.6, 10.8), (6.4, -8.1, 9.4, 65.6, 8.1, 14.2), (86, -8.7, 0, 95, 8.7, 9.4)])
