"""The hatches between the ship's compartments and the leaves of the lift's doors. The game moves these
itself (src/render/doors.ts), so they aren't part of any room: art/tools/moving.py packs them on their own.

Pure white takes the deck's paint in the game, `SHADE` the same paint in the shadow between the ribs,
and `ACCENT` the deck's own colour (PAINT, by way of art/tools/plan.py)."""
import math

import numpy as np

from kit.mesh import Mesh, cyl, extrude, pipe, rrect, slab, torus
from kit.parts import rivets
from kit.scene import prop

WHITE, ACCENT, SHADE = '#ffffff', '#fefefe', '#fdfdfd'
STEEL = '#f0f0ee'  # as good as white, without being it
TALL, THICK = 2.10, 0.046  # it slides into the wall: nothing may stand out further than this
# Deck by deck: what the hatches are painted, and the ring round the wheel (art/tools/plan.py tells the game).
PAINT = {1: ('#5d6870', '#36536b'), 2: ('#6f7675', '#3e5445'), 3: ('#666960', '#6b352b'), 4: ('#605f54', '#8a6b2c'), 'lift': ('#6b7372', '#85763c')}

# ---- The hatch ---------------------------------------------------------------------------------

HALF = 0.57
WEB = 0.012  # the plate itself, in the middle of the leaf's thickness
HUB = 1.06  # height of the wheel's axle
DISH, RING = 0.228, 0.272  # the hollow the wheel turns in, and the ring round it


def _bar(x0, z0, x1, z1, tint=WHITE, y=THICK / 2, mat='paint_worn', worn=0.9, bevel=0.003):
    return slab(x0, -y, z0, x1, -WEB / 2 + 0.001, z1, bevel).mat(mat, tint).worn(worn)


def _rib(a, b, w, tint=WHITE, y=THICK / 2 - 0.004):
    """A stiffener at any slope, from a to b."""
    (x0, z0), (x1, z1) = a, b
    L, t = math.hypot(x1 - x0, z1 - z0), math.degrees(math.atan2(z1 - z0, x1 - x0))
    return slab(0, -y, -w / 2, L, -WEB / 2 + 0.001, w / 2, 0.003).mat('paint_worn', tint).worn(0.8).ry(-t).at(x0, 0, z0)


def _hatch_face():
    """One side of the leaf, facing -Y; X = 0 is its middle."""
    top, foot, side = TALL - 0.10, 0.17, HALF - 0.085
    m = Mesh()
    # The frame round it, its inner corners cut across, and two rails.
    m += _bar(-HALF + 0.012, 0.004, -side, TALL) + _bar(side, 0.004, HALF - 0.012, TALL)
    m += _bar(-side, top, side, TALL) + _bar(-side, 0.004, side, foot)
    for s in (-1, 1):
        for z, u in ((top, -1), (foot, 1)):
            c = 0.10
            q = [(s * side, z), (s * (side - c), z), (s * side, z + u * c)]
            q = q if (s > 0) != (u > 0) else q[::-1]
            m += extrude(q, THICK / 2 - WEB / 2, 0.003).rx(90).at(0, -WEB / 2, 0).mat('paint_worn', WHITE).worn(0.9)
    for z in (0.60, 1.52):
        m += _bar(-side, z - 0.03, side, z + 0.03, y=THICK / 2 - 0.004)
    for x in (-0.24, 0.24):
        m += _bar(x - 0.022, foot, x + 0.022, 0.57, y=THICK / 2 - 0.004) + _bar(x - 0.022, 1.55, x + 0.022, top, y=THICK / 2 - 0.004)
    # The ring the wheel sits in, and four ribs from it to the corners of the belt.
    a = np.linspace(0, 2 * math.pi, 41)[:-1]
    ring = [(RING * math.cos(t), RING * math.sin(t)) for t in a]
    hole = [(DISH * math.cos(t), DISH * math.sin(t)) for t in a]
    m += extrude(ring, THICK / 2 - WEB / 2, 0.003, [hole]).rx(90).at(0, -WEB / 2, HUB).mat('paint_worn', ACCENT).worn(1.0)
    for s in (-1, 1):
        for u in (-1, 1):
            t = math.atan2(0.43, side)
            m += _rib((s * math.cos(t) * (RING - 0.01), HUB + u * math.sin(t) * (RING - 0.01)), (s * (side + 0.01), HUB + u * 0.435), 0.034)
    # What the wheel drives: flat bars out to a dog on every side, through guides.
    rods = [(0, u, L) for u, L in ((1, top - HUB), (-1, HUB - foot))] + [(s, 0, side) for s in (-1, 1)]
    y0 = WEB / 2 + 0.009
    for dx, dz, L in rods:
        r = (RING - 0.02, L + 0.05)
        q = slab(r[0], -y0, -0.016, r[1], -WEB / 2, 0.016, 0.002).mat('steel', STEEL).worn(1.0)
        for k in (0.35, 0.80):
            c = r[0] + (r[1] - r[0] - 0.05) * k
            q += slab(c - 0.017, -y0 - 0.007, -0.032, c + 0.017, -WEB / 2, 0.032, 0.002).mat('steel_dark', STEEL)
            for z in (-0.024, 0.024):
                q += cyl(0.005, 0.003, 6, 0.001).rx(90).at(c, -y0 - 0.006, z).mat('steel', STEEL)
        # The dog itself, set into the frame.
        q += slab(L + 0.012, -THICK / 2 - 0.0005, -0.050, L + 0.070, -WEB / 2, 0.050, 0.003).mat('steel_dark', STEEL)
        q += slab(L + 0.020, -THICK / 2 - 0.0008, -0.026, L + 0.066, -WEB / 2, 0.026, 0.004).mat('steel', STEEL).worn(1.0)
        m += q.ry(0 if dx > 0 else 180 if dx < 0 else -90 * dz).at(0, 0, HUB)
    # Rivets along the frame, and a kick plate that has seen boots.
    at = [(s * (HALF - 0.032), z) for s in (-1, 1) for z in np.linspace(0.24, TALL - 0.05, 17) if abs(z - HUB) > 0.07]
    at += [(x, TALL - 0.028) for x in np.linspace(-0.42, 0.42, 9) if abs(x) > 0.08]
    m += rivets(at, 0.0075, 0.0035, '#a5a8a6', 'steel').at(0, -THICK / 2 + 0.0005, 0)
    m += slab(-HALF + 0.03, -THICK / 2 - 0.002, 0.02, HALF - 0.03, -THICK / 2 + 0.001, 0.148, 0.0015).mat('steel', STEEL).worn(1.0)
    for x in np.linspace(-0.51, 0.51, 7):
        for z in (0.035, 0.133):
            m += cyl(0.0055, 0.003, 6, 0.001).rx(90).at(x, -THICK / 2 - 0.001, z).mat('steel_dark', STEEL)
    return m


@prop('hatch', solid=None)
def hatch():
    """A door that keeps the air in: one ribbed steel leaf, both sides alike, without its wheel."""
    m = slab(-HALF + 0.012, -WEB / 2, 0.004, HALF - 0.012, WEB / 2, TALL, 0).mat('paint_worn', SHADE).worn(0.4)
    for s in (-1, 1):  # the seal down each edge
        m += slab(min(s * (HALF - 0.014), s * HALF), -0.018, 0.004, max(s * (HALF - 0.014), s * HALF), 0.018, TALL, 0.004).mat('rubber_flat', '#202324')
    return m + _hatch_face() + _hatch_face().mirror('y')


@prop('hatch_wheel', solid=None)
def hatch_wheel():
    """The wheel on both sides of a hatch, on one axle through the leaf: its middle is the origin."""
    y = -(WEB / 2 + 0.0085)
    m = torus(0.192, 0.0080, 40, 8).rx(90).at(0, y, 0).mat('steel', STEEL).worn(1.0)
    for i in range(5):
        q = slab(0.022, y - 0.0045, -0.0105, 0.190, y + 0.0045, 0.0105, 0.003).mat('steel', STEEL).worn(1.0)
        m += q.ry(72 * i + 18)
    m += cyl(0.042, THICK / 2 - WEB / 2 - 0.001, 20, 0.004).rx(90).at(0, -WEB / 2, 0).mat('steel_dark', STEEL).worn(1.0)
    m += cyl(0.015, 0.003, 6, 0.001).rx(90).at(0, -THICK / 2 + 0.002, 0).mat('steel', STEEL)
    return m + m.copy().mirror('y')


# ---- The lift's leaves ---------------------------------------------------------------------------

WIDE = 0.57


def _leaf_face():
    """What one side of a lift door's leaf shows; X from the seam outwards, facing -Y."""
    y = -THICK / 2
    m = Mesh()
    # Pressed ribs from top to bottom, with a belt across them where hands and trolleys go.
    n = 5
    g = np.random.default_rng(3)
    for i in range(n):
        x = 0.052 + (WIDE - 0.085) * (i + 0.5) / n
        for z0, z1 in ((0.27, 0.98), (1.22, TALL - 0.07)):
            q = extrude(rrect(0.058, z1 - z0, 0.018, 3), 0.010, 0.006)
            q.uv = q.uv + g.uniform(0, 2, 2)  # so that no two are chipped alike
            m += q.rx(90).at(x, y + 0.001, (z0 + z1) / 2).mat('paint_worn', WHITE).worn(0.9)
    m += slab(0.022, y - 0.004, 1.03, WIDE, y, 1.17, 0.002).mat('paint_worn', ACCENT).worn(1.0)
    m += pipe([(0.10, y - 0.002, 1.055), (0.10, y - 0.040, 1.055), (0.10, y - 0.040, 1.145), (0.10, y - 0.002, 1.145)], 0.0085, 0.02, 9).mat('steel', STEEL)
    m += slab(0.022, y - 0.003, 0.02, WIDE, y, 0.225, 0.0015).mat('steel', STEEL).worn(1.0)
    for x in (0.05, WIDE / 2, WIDE - 0.04):
        for z in (0.05, 0.195):
            m += cyl(0.0055, 0.003, 6, 0.001).rx(90).at(x, y - 0.002, z).mat('steel_dark', STEEL)
    return m


@prop('door_leaf', solid=None)
def door_leaf():
    """One of the lift door's two leaves: the seam at X = 0, both sides alike. Turned round it is the other."""
    m = slab(0.012, -THICK / 2, 0.004, WIDE, THICK / 2, TALL, 0.003).mat('paint_worn', SHADE).worn(0.7)
    m += slab(0.0, -0.017, 0.004, 0.014, 0.017, TALL, 0.004).mat('rubber_flat', '#202324')
    for s in (-1, 1):
        m += slab(0.012, s * 0.021 - 0.0035, 0.004, 0.022, s * 0.021 + 0.0035, TALL, 0.002).mat('steel', STEEL)
    return m + _leaf_face() + _leaf_face().mirror('y')
