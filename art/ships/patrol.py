"""Our own ship, a patrol vessel that is all armour: a dagger whose point is split in two. The railgun is
built into the starboard prong and the long lens into the port one, and between them, out of reach of most
of what comes at her, sits the sensor array. Nothing stands on her: sensors, missile lids, turrets and
the comms emitter lie in the plating. Two drive pods stand off her stern on swept wings.

She is the armour round the decks of content/ship/, and what shows outside is where it is inside: the
gun forward of the railgun room, the missile cells above their magazine, the bay door on the hangar, lit
windows where there are windows, the pods to either side of the drive room.

In plan coordinates y runs from starboard (0) to port (17); here 0 is the ship's middle and + is to
starboard, so y = 8.5 - plan y. Deck floors are at z 0, 3.5, 7 and 10.5.
"""
from __future__ import annotations

import math

import numpy as np

from kit.mesh import Mesh, bar, extrude, lathe, pipe, rrect, slab
from kit.parts import mouth, rng
from ships.hull import (
    BAND, COLD, DARK, DEEP, GUTS, MARK, PALE, STEEL, Hull, Shell, Side, collar, emitter, facing, finish, flat_array, gallery, hatch, jets, lens, mark, on, plate, plates, quilt, shade, trench, turret, vent,
)

HALF = ('belly', 'low', 'band', 'shelf', 'wall', 'roof')
FACETS = (*(f'stbd_{q}' for q in HALF), 'deck', *(f'port_{q}' for q in reversed(HALF)), 'belly')
MID = 4.9  # how high the edge along her sides runs, and the gun


def station(s, keel, low, edge, foot, shoulder, ridge):
    """A cross-section: (how far aft of the station, to the side, up) of the starboard corners. `edge` is
    (aft, to the side, half its height), the band where her two shells meet; from there a shelf rises
    to the `foot` of the citadel, whose wall ends at the `shoulder` and whose roof at the `ridge`."""
    d, w, h = edge
    half = [keel, low, (d, w - 0.35, MID - h), (d, w, MID + h), foot, shoulder, ridge]
    return s, [*half, *((a, -y, z) for a, y, z in reversed(half))]


BODY = Shell(FACETS, [
    # The prongs: from their tips to where they meet. What lies between them is left out.
    station(-26, (4.6, 3.8, 2.9), (3.8, 6.4, 2.8), (2.0, 7.7, 0.45), (2.9, 7.3, 6.1), (3.8, 6.4, 7.0), (4.8, 4.0, 7.3)),
    station(-5, (0, 3.2, 0.2), (0, 8.0, 0.4), (0, 11.2, 0.60), (0, 8.9, 7.0), (0, 6.8, 9.3), (0, 3.2, 9.9)),
    station(8, (0, 3.0, -1.7), (0, 9.4, -1.5), (3, 13.8, 0.65), (0, 9.9, 7.9), (-1.5, 7.9, 14.1), (-3.6, 2.9, 15.3)),
    station(30, (0, 3.0, -2.3), (0, 10.0, -2.0), (3, 16.0, 0.65), (0, 10.5, 8.0), (-1.5, 8.0, 14.6), (-3.6, 2.8, 16.1)),
    station(44, (0, 3.0, -2.3), (0, 10.1, -2.0), (3, 17.6, 0.65), (0, 10.7, 8.0), (-1.5, 8.0, 14.4), (-3.6, 2.8, 15.7)),
    # From here the hull runs out into the wings that carry the pods.
    station(63, (0, 3.0, -2.2), (0, 10.2, -1.9), (3, 22.0, 0.65), (0, 10.8, 8.0), (-1.5, 8.0, 13.9), (-3.6, 2.7, 15.0)),
    station(84, (0, 3.0, -1.5), (0, 9.6, -1.2), (5, 22.0, 0.65), (0, 10.0, 7.5), (0, 7.6, 11.0), (0, 2.5, 11.7)),
    station(96, (0, 2.6, 1.0), (0, 6.8, 1.2), (0, 10.6, 0.60), (0, 8.4, 6.7), (0, 5.8, 8.2), (0, 2.2, 8.7)),
])
TIP, FORK, END = -25.9, -5.0, 95.9  # her stations: the prongs' tips, where they meet, the stern
GAPS = (23.2, 24.8), (66.4, 68.0)  # rings round her where the armour is parted
GUN = 5.35  # how far to starboard the gun lies, and the long lens to port
POD = 23.4  # how far to the side the drive pods stand


ABOVE = ('shelf', 'wall', 'roof')


def both(name):
    """A facet on either side: (side, which way, t measured from the band outwards)."""
    for way, pre in ((1, 'stbd_'), (-1, 'port_')):
        yield BODY.side(pre + name), way, (lambda q, f=(way > 0) == (name in ABOVE): q if f else 1 - q)


def area(name, way, x0, x1, v0, v1, by=0.0, axis=2):
    """The part of a facet that covers a stretch of the ship and a height (or with axis 1 how far to the side),
    `by` metres wider: as holes are given."""
    side = BODY.side(('stbd_' if way > 0 else 'port_') + name)
    k = way if axis == 1 else 1
    at = [side.find(x, v * k, axis) for x in (x0 - by, x1 + by) for v in (v0 - by * 0.7, v1 + by * 0.7)]
    t = [q if (way > 0) == (name in ABOVE) else 1 - q for _, q in at]
    return min(s for s, _ in at), max(s for s, _ in at), min(t), max(t), way


def armour(name, s0, s1, a=0.0, b=1.0, rows=1, long=(6, 12), seed=1, holes=(), **how) -> list:
    """Plates on both sides, `a` to `b` of the way across the facet from the band. A hole is (from, to,
    from, to) and, if it is on one side only, which: 1 is starboard."""
    p = []
    for side, way, t in both(name):
        q0, q1 = sorted((t(a), t(b)))
        cut = [(h[0], h[1], *sorted((t(h[2]), t(h[3])))) for h in holes if len(h) < 5 or h[4] == way]
        p += plates(side, s0, s1, q0, q1, rows, long, seed, holes=cut, **{'mat': 'paint', 'odd': 0.04, 'rough': 0.05, 'gap': 0.09, 'bevel': 0.08, 'close': True, **how})
    return p


def lip(side, edge, s0, s1, w, h, tint, out=0.0) -> Mesh:
    """A strip of steel along an edge of a facet: 0 or 1."""
    xs = [s0, *(x for x in side.xs if s0 < x < s1), s1]
    return bar([side.at(x, edge, out) for x in xs], w, h, r=0.07).mat('paint_worn', tint)


# ---- The bow -------------------------------------------------------------------------------------


def prongs() -> list:
    """The two halves of the bow, with slots along the top of them: under the starboard ones lie the gun's rails."""
    p = []
    slots = [(a, a + 4.1, 0.30, 0.72) for a in (-21.4, -16.3, -11.2)]
    p += armour('shelf', TIP, FORK, 0, 1, 1, (6, 10), 101, tint=STEEL)
    p += armour('wall', TIP, FORK, 0, 1, 1, (6, 10), 102, tint=shade(STEEL, -0.1))
    p += armour('roof', TIP, FORK, 0, 1, 1, (5, 5.2), 103, tint=PALE, holes=slots)
    p += armour('low', TIP, FORK, 0, 1, 1, (6, 10), 104, tint=DARK)
    p += armour('belly', TIP, FORK, 0, 1, 1, (6, 10), 105, tint=shade(DARK, -0.1))
    for side, way, t in both('roof'):
        for a, b, q0, q1 in slots:
            for s in np.arange(a + 0.35, b - 0.1, 0.62):
                p.append(on(slab(-0.17, -0.72, -0.5, 0.17, 0.72, 0.04, 0.05).mat('paint_worn', '#454f55'), side, s, 0.51, 0.0))
            if way > 0:
                for q in (0.42, 0.60):
                    p.append(pipe([side.at(a + 0.1, q, -0.34), side.at(b - 0.1, q, -0.34)], 0.13, 0, 8).mat('steel'))
                p.append(on(slab(-1.85, -0.20, 0, 1.85, 0.20, 0.02, 0).glow(COLD, 1.6, 'night'), side, (a + b) / 2, 0.51, -0.5))
    for k, corners in enumerate(((6, 0), (13, 7))):  # their inner walls
        wall = Side(BODY.xs[:2], [r[corners[0]] for r in BODY.rings[:2]], [r[corners[1]] for r in BODY.rings[:2]])
        for a, b in ((0, 0.34), (0.66, 1)):
            p += plates(wall, TIP, FORK, a, b, 1, (4, 7), 110 + k, 0.4, tint=DARK, mat='paint', odd=0)
        p += trench(wall, TIP + 1.2, FORK - 0.4, 0.36, 0.64, 114 + k, 0.5, 1.5, 1.0, GUTS)
    # Their tips are cut off aslant, round what looks out of them.
    ring = BODY.ring(TIP)[:7]
    hole = [(4.15, 3.45), (6.55, 3.45), (6.75, 4.4), (6.75, 5.4), (6.7, 5.9), (6.4, 6.35), (4.15, 6.35)]
    for way in (1, -1):
        for i in range(7):
            j = (i + 1) % 7
            q = [ring[i], ring[j], (-23.0, *hole[j]), (-23.0, *hole[i])]
            p.append(plate(facing([np.multiply(k, (1, way, 1)) for k in q], (-1, 0, 0)), 0.3, 0.06, (STEEL, DARK, DARK, PALE, PALE, STEEL, STEEL)[i], 'paint'))
    # The gun's muzzle, and the light far back between its rails.
    block = extrude(rrect(2.9, 2.35, 0.4), 3.9, 0.22, holes=[rrect(1.9, 1.0, 0.18)]).mat('paint_worn', DARK).worn(1.2)
    p.append(block.ry(-90).at(-23.0, GUN, MID))
    for x in (-24.2, -25.3):
        p.append(extrude(rrect(3.25, 2.7, 0.45), 0.55, 0.14, holes=[rrect(2.8, 2.25, 0.35)]).mat('paint_worn', '#454f55').worn(1.3).ry(-90).at(x, GUN, MID))
    for s in (-1, 1):
        p.append(slab(-26.7, GUN - 0.36, MID + s * 0.72 - 0.2, -21.5, GUN + 0.36, MID + s * 0.72 + 0.2, 0.05).mat('steel'))
    p.append(slab(-22.6, GUN - 0.45, MID - 0.9, -22.5, GUN + 0.45, MID + 0.9, 0).glow(COLD, 3.0, 'night'))
    # The long lens in its barrel, two smaller ones beside it.
    p.append(lens(1.02, 2.6).ry(-90).at(-23.0, -GUN, MID))
    p.append(lathe([(1.44, 0), (1.44, 0.5), (1.30, 0.62), (1.22, 0.62), (1.22, 0)], 32, 35).mat('paint_worn', '#454f55').worn(1.2).ry(-90).at(-24.4, -GUN, MID))
    for y, z in ((6.35, 6.05), (6.35, 3.75)):
        p.append(lens(0.22, 0.5).ry(-90).at(-23.1, -y, z))
    return p


def array() -> list:
    """The sensor array between the prongs: a funnel of armour, and at the bottom of it the cells that send
    and listen, like a honeycomb with a light behind it."""
    p = []
    x0, x1 = FORK - 0.25, -1.3
    outer, inner = (3.15, 0.35, 9.75), (1.95, 2.3, 7.5)
    p.append(extrude(rrect(9.5, 6.35, 0.5), 0.7, 0.14, holes=[rrect(8.1, 5.3, 0.4)]).mat('paint_worn', PALE).worn(1.2).ry(-90).at(FORK + 0.3, 0, 5.05))
    corner = lambda q, sy, up: (q[0], sy * q[1][0], q[1][2] if up else q[1][1])
    o, i = (x0 + 0.4, (2.62, 1.05, 9.05)), (x1, inner)
    for a, b, look in (((1, 0), (1, 1), (0, -1, 0)), ((-1, 0), (-1, 1), (0, 1, 0)), ((-1, 1), (1, 1), (0, 0, -1)), ((-1, 0), (1, 0), (0, 0, 1))):
        q = facing([corner(o, *a), corner(o, *b), corner(i, *b), corner(i, *a)], look)
        p += quilt(q, 3, 2, DARK, 0.3, seed=120 + a[1] * 2 + b[0], bevel=0.05)
    p.append(slab(x1, -2.2, 2.0, x1 + 0.2, 2.2, 7.8, 0).mat('paint', DEEP))
    g = rng(121)
    r = 0.335
    for k in range(-7, 8):
        for n in range(-6, 7):
            y, z = (n + 0.5 * (k % 2)) * r * 1.86, k * r * 1.61
            if abs(y) > 1.75 or abs(z) > 2.4:
                continue
            near = math.exp(-((y / 1.5) ** 2 + (z / 2.0) ** 2) * 1.3)
            cell = extrude([(r * 0.88 * math.cos(q), r * 0.88 * math.sin(q)) for q in np.arange(6) * math.pi / 3], 0.14, 0.03)
            p.append(cell.glow('#7fc6ff', 0.5 + 3.4 * near * float(g.uniform(0.55, 1.15)), 'night').ry(-90).at(x1, y, MID + z))
    return p


def brow() -> list:
    """Over the bridge: no glass, only five optical heads in a slit that armour hangs over."""
    p = []
    for side, y in ((BODY.side('port_roof'), -5.3), (BODY.side('deck'), -2.0), (BODY.side('deck'), 0.0), (BODY.side('deck'), 2.0), (BODY.side('stbd_roof'), 5.3)):
        x = 0.9 if abs(y) < 3 else 1.6
        s, t = side.find(x, y, 1)
        eye = extrude(rrect(1.35, 1.0, 0.2), 0.35, 0.10).mat('paint_worn', '#3c464c').worn(1.2) + lens(0.36 if abs(y) > 1 else 0.44, 0.35).at(0, 0, 0.25)
        p.append(on(eye, side, s, t, -0.55))
    return p


# ---- Her sides -----------------------------------------------------------------------------------


# Where the rooms have windows: which side, from and to, how high, how many panes and which are dark.
WINDOWS = [
    (1, 34.4, 38.4, 12.0, 3, ()), (1, 50.2, 57.4, 12.0, 5, (1,)), (1, 60.4, 63.6, 12.0, 2, ()),
    (1, 32.0, 36.5, 8.5, 3, (2,)), (1, 38.5, 43.0, 8.5, 3, ()), (-1, 73.0, 78.0, 8.5, 3, (0,)),
]
CELLS = (43.4, 53.8, 0.14, 0.80, 1)  # on her starboard shelf
EARS = (43.4, 53.8, 0.14, 0.80, -1), (9.6, 15.6, 0.30, 0.80)  # flat arrays: on the port shelf, on the citadel's walls
FINS = (70.0, 92.5, 0.14, 0.92)  # what sheds the reactor's heat, on the roof aft


def windows() -> list:
    p = []
    for way, a, b, z, n, dark in WINDOWS:
        side = BODY.side('stbd_wall' if way > 0 else 'port_wall')
        p.append(on(gallery(n, (b - a) / n, (b - a) / n - 0.3, dark=dark), side, *side.find((a + b) / 2, z), -0.42, (0, 0, 1)))
    return p


def cells() -> list:
    """Eight missile cells in the starboard side, each under a lid that lies flush."""
    side = BODY.side('stbd_shelf')
    s0, s1, t0, t1, _ = CELLS
    p = []
    at = lambda i, j, out: (side.at(s0 + (s1 - s0) * i / 4, t0 + (t1 - t0) * j / 2, out))
    for i in range(4):
        for j in range(2):
            e = 0.045
            corners = [at(i + a, j + b, 0.10) for a, b in ((e, 2 * e), (1 - e, 2 * e), (1 - e, 1 - 2 * e), (e, 1 - 2 * e))]
            p.append(plate(facing(corners, side.normal(s0)), 0.6, 0.12, PALE if (i + j) % 2 else shade(PALE, -0.08), 'paint'))
            s, t = s0 + (s1 - s0) * (i + 0.5) / 4, t0 + (t1 - t0) * (j + 0.5) / 2
            p.append(mark(f'number:{j * 4 + i + 1}', side, s, t, h=1.1, out=0.13, up=(0, 0, 1)))
            edge = [at(i + a, j + b, 0.115) for a, b in ((0.10, 0.80), (0.90, 0.80), (0.90, 0.87), (0.10, 0.87))]
            p.append(plate(facing(edge, side.normal(s0)), 0.02, 0.0, MARK, 'paint'))
    return p


def bay_door() -> list:
    """The hangar's door in the port side under the band, shut: four leaves in a marked frame, lit from above."""
    side = BODY.side('port_low')
    s0, s1, q0, q1, _ = DOOR
    p = []
    for i in range(4):
        for j in range(2):
            a, b = s0 + (s1 - s0) * j / 2, s0 + (s1 - s0) * (j + 1) / 2
            c, d = 1 - (q0 + (q1 - q0) * (i + 1) / 4), 1 - (q0 + (q1 - q0) * i / 4)
            q = [side.at(a + 0.05, 1 - c - 0.006, -0.35), side.at(b - 0.05, 1 - c - 0.006, -0.35), side.at(b - 0.05, 1 - d + 0.006, -0.35), side.at(a + 0.05, 1 - d + 0.006, -0.35)]
            p.append(plate(facing(q, side.normal(s0)), 0.3, 0.09, shade(STEEL, 0.05 - 0.06 * (i % 2)), 'paint'))
    for a, b, tint, w in ((q0, q0, DARK, 0.7), (q1, q1, DARK, 0.7)):
        p.append(bar([side.at(s0 - 0.5, a, 0.02), side.at(s1 + 0.5, a, 0.02)], w, 0.5, r=0.08).mat('paint_worn', tint))
    for s in (s0 - 0.25, s1 + 0.25):
        p.append(bar([side.at(s, q0 - 0.02, 0.04), side.at(s, q1 + 0.02, 0.04)], 0.55, 0.5, r=0.08).mat('paint_worn', MARK).worn(1.3))
    p.append(mark('number:1', side, (s0 + s1) / 2, (q0 + q1) / 2, h=2.2, out=-0.31))
    return p


DOOR = area('low', -1, 28.9, 40.3, -0.7, 3.5)


# ---- Wings, pods, stern --------------------------------------------------------------------------


def pod_hull(s) -> Hull:
    """The body of a drive pod: 1 is the starboard one."""
    return Hull([(56, 1.3, 3.4, 6.2, 0.5, 0.5), (65, 3.3, 1.4, 8.4, 1.5, 1.5), (95, 3.5, 1.2, 8.6, 1.6, 1.6), (104, 2.8, 1.9, 7.9, 1.3, 1.3)], s * POD)


def pod(s) -> list:
    """A drive pod: its field coils glow along its sides, its mouth is the drive itself."""
    h = pod_hull(s)
    p = [h.core(0.45, DEEP)]
    for k, f in enumerate(('stbd', 'stbd_up', 'deck', 'port_up', 'port', 'port_low', 'belly', 'stbd_low')):
        flat = f in ('stbd', 'port')
        tint = PALE if f == 'deck' else DARK if 'low' in f or f == 'belly' else STEEL
        for a, b, c in ((56.05, 65, tint), (65, 65.7, MARK), (65.7, 70, BAND), (70, 89.4, None if flat else tint), (89.4, 103.95, tint)):
            if c:
                p += plates(h.side(f), a, b, 0, 1, 1, (5, 9), 160 + k, 0.35, tint=c, mat='paint', odd=0.03, rough=0.03, gap=0.08)
        if flat:  # the coils
            side = h.side(f)
            for a, b in ((0.0, 0.20), (0.80, 1.0)):
                p += plates(side, 70, 89.4, a, b, 1, (6, 10), 170 + k, 0.35, tint=DARK, mat='paint', odd=0, rough=0)
            for x in np.arange(70.8, 89.2, 1.12):
                p.append(on(slab(-0.33, -1.24, 0, 0.33, 1.24, 0.46, 0.08).mat('paint_worn', '#3a454c'), side, x, 0.5, -0.45))
                p.append(on(slab(-0.17, -1.12, 0, 0.17, 1.12, 0.10, 0).glow(COLD, 5, 'day'), side, x + 0.56, 0.5, -0.30))
    p.append(mark('number:1' if s > 0 else 'number:2', h.side('stbd' if s > 0 else 'port'), 93.4, 0.5, h=2.2, out=0.08, up=(0, 0, 1)))
    # The nose: a slit that gathers the field.
    p.append(extrude(rrect(1.7, 2.0, 0.35), 0.5, 0.12, holes=[rrect(0.7, 1.5, 0.15)]).mat('paint_worn', DARK).ry(-90).at(56.2, s * POD, 4.8))
    p.append(slab(56.0, s * POD - 0.75, 4.45, 56.1, s * POD + 0.75, 5.15, 0).glow(COLD, 1.6, 'day'))
    p.append(mouth(5.9, 5.5).ry(90).at(104.0, s * POD, MID))
    return p


def stern() -> list:
    """Her stern: the plate that takes the thrust of the four small drives she steers with."""
    p = []
    ring = BODY.ring(END)
    hole = [(1.6, 2.6), (5.0, 2.6), (6.6, 3.9), (6.6, 5.6), (4.8, 7.0), (1.6, 7.0)]
    hole += [(-y, z) for y, z in reversed(hole)]
    for i in range(12):
        j = (i + 1) % 12
        p.append(plate(facing([ring[i], ring[j], (94.6, *hole[j]), (94.6, *hole[i])], (1, 0, 0)), 0.3, 0.07, STEEL if 3 <= i <= 7 else DARK, 'paint'))
    p.append(slab(94.2, -6.8, 2.4, 94.5, 6.8, 7.2, 0).mat('paint', DEEP))
    for y in (-4.2, -1.45, 1.45, 4.2):
        p.append(extrude(rrect(2.7, 2.35, 0.45), 0.9, 0.12, holes=[rrect(2.0, 1.65, 0.3)]).mat('paint_worn', '#3a454c').ry(90).at(94.4, y, 4.8))
        p.append(slab(94.55, y - 0.8, 3.8, 94.6, y + 0.8, 5.8, 0).glow('#bfe0ff', 5, 'day'))
        for z in (4.3, 4.8, 5.3):
            p.append(slab(94.6, y - 0.85, z - 0.07, 95.15, y + 0.85, z + 0.07, 0.02).mat('steel_dark'))
    return p


def fins() -> list:
    """What sheds the reactor's heat: ribs lying in her roof aft, dull red between them while it runs."""
    p = []
    s0, s1, q0, q1 = FINS
    for side, way, t in both('roof'):
        n = 40
        for i in range(n):
            s = s0 + (s1 - s0) * (i + 0.5) / n
            a, b = side.at(s, t(q0 + 0.01), -0.12), side.at(s, t(q1 - 0.01), -0.12)
            p.append(bar([a, b], 0.17, 0.62, r=0.04).mat('paint_worn', '#2b343a'))
            if i:
                k = s - (s1 - s0) / n / 2
                c, d = side.at(k, t(q0 + 0.03), -0.42), side.at(k, t(q1 - 0.03), -0.42)
                p.append(bar([c, d], 0.10, 0.04, r=0).glow('#ff6a35', 0.5, 'day'))
    return p


# ---- What a shipyard adds last -------------------------------------------------------------------


def fitted() -> list:
    """Her number, her name and the fleet's crest; hatches, jets, lights, and thirty-eight years of streaks."""
    p = []
    g = rng(300)
    for side, way, t in both('wall'):
        p.append(mark('stencil:hull', side, *side.find(28.4, 11.2), h=3.5, out=0.09, tint='#cfd4d3'))
        p.append(mark('stencil:ship', side, *side.find(44.6, 12.0), h=1.55, out=0.09, tint='#cfd4d3'))
        for x, z in ((17.0, 9.4), (46.4, 9.1), (65.2, 9.2)):
            p.append(on(hatch(0.95, 1.75, STEEL), side, *side.find(x, z), 0.05, (0, 0, 1)))
            p.append(on(slab(-0.55, 0, 0, 0.55, 0.10, 0.16, 0.02).mat('paint_worn', DARK) + slab(-0.45, -0.02, 0.05, 0.45, 0.0, 0.14, 0).glow('#fff1d8', 4, 'night'), side, *side.find(x, z + 1.15), 0.05, (0, 0, 1)))
        for x, z, w, h in ((61.6, 9.2, 2.2, 1.3), (84.5, 9.0, 3.2, 1.2), (88.6, 8.6, 2.2, 1.0)):
            p.append(on(vent(w, h, 7, '#39444b'), side, *side.find(x, z), 0.04, (0, 0, 1)))
        for i in range(9):  # what ran down from joints and hatches
            x = float(g.choice([26, 47, 60, 66, 83, 88])) + float(g.uniform(-1.5, 1.5))
            p.append(mark(f'drip:{1 + i % 3}', side, *side.find(x, 9.6 + float(g.uniform(0, 0.8))), h=float(g.uniform(1.6, 2.6)), out=0.075, tint='#8a8a86'))
    for side, way, t in both('shelf'):
        p.append(mark('stencil:hull', side, 78.0, t(0.52), h=4.6, out=0.07, tint='#cfd4d3'))
        p.append(on(jets(), side, -1.6, t(0.45), 0.0, None))
        for s, q in ((13.0, 0.5), (36.0, 0.62), (60.0, 0.72), (70.6, 0.80)):
            p.append(on(hatch(1.4, 1.0, STEEL), side, s, t(q), 0.05, (0, 0, 1)))
        for s, q, w, h in ((33.0, 0.30, 2.6, 1.2), (57.0, 0.5, 2.4, 1.6), (88.0, 0.6, 3.0, 1.4)):
            p.append(on(vent(w, h, 8, '#39444b'), side, s, t(q), 0.04, (0, 0, 1)))
    for side, way, t in both('low'):
        p.append(on(jets(), side, -1.6, t(0.45), 0.0, None))
        p.append(on(collar(), side, 14.2, t(0.42), 0.02, (0, 0, 1)))
        p.append(on(jets(), side, 90.5, t(0.4), 0.0, None))
    for side, way, t in both('band'):  # small lights all along her edge
        for s in np.arange(-22, 94, 5.8):
            p.append(on(slab(-0.30, -0.10, 0, 0.30, 0.10, 0.06, 0).glow('#e6f2ff', 5, 'night'), side, s, 0.5, -0.12))
    p.append(mark('sign:crest', BODY.side('deck'), 13.6, 0.5, h=3.4, out=0.07, up=(1, 0, 0.1)))
    for s in (-1, 1):  # which side is which
        lamp = extrude(rrect(1.5, 0.5, 0.2), 0.16, 0.05).mat('paint_worn', DARK) + extrude(rrect(1.2, 0.26, 0.1), 0.03, 0).at(0, 0, 0.16).glow('#4dff86' if s > 0 else '#ff3a2e', 7, 'night')
        p.append(lamp.rx(-90 * s).at(97.5, s * (POD + 3.25), 7.1))
    return p


# ---- All of it -----------------------------------------------------------------------------------


def hull() -> list:
    """The armour itself, in three lengths with open rings between them."""
    p = [BODY.core(0.6, DEEP, x0=FORK), BODY.core(0.6, DEEP, x1=FORK + 1.5, corners=range(7)), BODY.core(0.6, DEEP, x1=FORK + 1.5, corners=range(7, 14))]
    grow = lambda h, k, q: (h[0] - k, h[1] + k, h[2] - q, h[3] + q, *h[4:])
    panes = [area('wall', w, a, b, z - 0.55, z + 0.55, 0.15) for w, a, b, z, *_ in WINDOWS] + [grow(EARS[1], 0.15, 0.015)]
    lids = [grow(CELLS, 0.15, 0.015), grow(EARS[0], 0.15, 0.015)]
    slit = [(1.6, 4.9, 0.10, 1.0)]
    for k, (a, b, tint, roof) in enumerate(((FORK, 8, STEEL, PALE), (8, 18.4, STEEL, PALE), (18.4, 19.0, MARK, MARK), (19.0, 23.2, BAND, BAND), (24.8, 66.4, STEEL, PALE), (68.0, END, STEEL, shade(PALE, -0.12)))):
        head = k < 4
        p += armour('shelf', a, b, 0, 1, 1 if head else 2, (7, 13), 200 + k, tint=shade(tint, 0.05), holes=lids)
        p += armour('wall', a, b, 0, 1, 1 if head else 2, (7, 13), 210 + k, tint=shade(tint, -0.10), holes=panes)
        p += armour('roof', a, b, 0, 1, 1, (7, 13), 220 + k, tint=roof, holes=slit if k == 0 else [grow(FINS, 0.2, 0.03)])
        p += armour('low', a, b, 0, 1, 1 if head else 2, (7, 13), 230 + k, tint=tint if k in (2, 3) else DARK, holes=[grow(DOOR, 0.4, 0.05)])
        p += armour('belly', a, b, 0, 1, 1, (7, 13), 240 + k, tint=shade(DARK, -0.12))
        if head:
            p += plates(BODY.side('deck'), a, b, 0, 1, 1, (6, 9), 260 + k, 0.5, tint=roof, mat='paint', odd=0, holes=[(1.6, 4.9, 0, 1)] if k == 0 else ())
    for a, b in GAPS:
        for f in ('shelf', 'wall', 'roof', 'low', 'belly'):
            for side, way, t in both(f):
                p += trench(side, a + 0.15, b - 0.15, 0.02, 0.98, 250 + len(f), 0.6, 0.65, 1.0, GUTS)
    back = BODY.side('deck')
    for a, b in ((23.4, 43.6), (51.6, 58.4), (64.8, END)):
        p += trench(back, a, b, 0.06, 0.94, 261 + int(a), 0.6, 1.7, 1.3, GUTS)
    for a, b in ((43.6, 51.6), (58.4, 64.8)):
        p += plates(back, a, b, 0, 1, 1, (9, 9.5), 264, 0.5, tint=DARK, mat='paint', odd=0)
    for edge in (0, 1):
        for a, b in ((24.8, 66.4), (68.0, END)):
            p.append(lip(back, edge, a, b, 0.6, 0.5, STEEL, 0.05))
    for a, b in ((FORK, 48), (68, END)):
        p += plates(BODY.side('belly'), a, b, 0, 1, 1, (6, 10), 262, 0.5, tint=DARK, mat='paint', odd=0)
    p += trench(BODY.side('belly'), 48.2, 67.8, 0.05, 0.95, 263, 0.5, 1.8, 1.2, GUTS)
    for side, way, t in both('band'):
        p += trench(side, TIP, END, 0.06, 0.94, 270 + way, 0.7, 2.6, 0.8, GUTS)
        p.append(lip(side, t(1), TIP, END, 0.34, 0.30, PALE))
        p.append(lip(side, t(0), TIP, END, 0.34, 0.30, DARK))
    return p


def cut(z) -> list:
    """Her hull at a height, metres above the lowest deck: shapes of [aft, to starboard] to lay over each other. For
    the deck plans (tools/ships.py --decks), whose outline the map draws."""
    def edge(s0, s1):  # her starboard side, from the bow aft
        out = []
        for s in np.linspace(s0, s1, 80):
            half = BODY.ring(s)[:7]
            at = [a + (b - a) * (z - a[2]) / (b[2] - a[2]) for a, b in zip(half, half[1:]) if (a[2] > z) != (b[2] > z)]
            if at:
                out.append(max(at, key=lambda c: c[1])[:2])
        return np.array(out)

    half = [edge(FORK, END)]
    shapes = [np.vstack([half[0], half[0][::-1] * (1, -1)])]
    prong = edge(TIP, FORK)
    if len(prong) > 1:
        half.append(np.vstack([prong, (FORK + 0.2, prong[-1, 1]), (FORK + 0.2, 3.2), (prong[0, 0], 3.8)]))
    if 2 < z < 8:
        x, w = np.array([56, 65, 95, 104]), np.array([1.3, 3.3, 3.5, 2.8])
        half.append(np.vstack([np.c_[x, POD + w], np.c_[x, POD - w][::-1]]))
    return shapes + [q * (1, way) for q in half[1:] for way in (1, -1)]


def patrol():
    """The patrol ship, whole."""
    p = hull() + prongs() + array() + brow() + windows() + cells() + bay_door() + stern() + fins() + fitted()
    s0, s1, q0, q1, _ = EARS[0]
    p += flat_array(BODY.side('port_shelf'), s0, s1, 1 - q1, 1 - q0)
    for side, way, t in both('wall'):
        s0, s1, q0, q1 = EARS[1]
        p += flat_array(side, s0, s1, *sorted((t(q0), t(q1))))
    for s in (-1, 1):
        p += pod(s)
    p.append(turret().at(44.1, 0, 15.35))
    p.append(emitter().at(58.0, 0, 14.75))
    p.append(turret().rx(180).at(57.0, 0, -2.0))
    lamps = [((-1.9, 0, MID), (0, 0, 2.2), (0, 1.7, 0), COLD, 9, 1)]
    for s in (-1, 1):  # over her number, and along the bay door
        lamps.append(((28.4, s * 9.6, 14.9), (1.6, 0, 0), (0, 0.10 * s, 0.25), '#fff1d8', 14, 1))
    lamps.append(((34.6, -15.4, 3.4), (4.6, 0, 0), (0, 0.12, -0.12), '#fff1d8', 10, 1))
    for s in (-1, 1):  # what the drives light up of themselves
        lamps.append(((102.7, s * POD, MID), (0, 1.3, 0), (0, 0, 1.5), '#a9d4ff', 34, 0))
    boxes = [(-26, 3.6, 2.9, -5, 9, 8), (-26, -9, 2.9, -5, -3.6, 8), (-4.6, -9.6, 0, 8, 9.6, 9.4), (8, -9.4, -1.6, 80, 9.4, 12), (8, -7.6, 12, 64, 7.6, 14.6), (20, -14, 4, 90, 14, 6.2), (80, -7.4, 0, 95.5, 7.4, 9.2)]
    boxes += [(57, POD - 3.2, 1.6, 103.6, POD + 3.2, 8.2), (57, -POD - 3.2, 1.6, 103.6, -POD + 3.2, 8.2), (62, -21, 3.6, 93, 21, 6.2)]
    return finish('patrol', 'Our own ship', p, lamps, boxes)
