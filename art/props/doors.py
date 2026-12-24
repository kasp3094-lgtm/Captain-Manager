"""The sliding leaves of the ship's doors. The game moves these itself (src/render/doors.ts), so
they aren't part of any room: art/tools/moving.py packs them on their own."""
import numpy as np

from kit.mesh import Mesh, cyl, extrude, pipe, rrect, slab
from kit.scene import prop

WIDE, TALL, THICK = 0.57, 2.10, 0.046
# Deck by deck: what the doors are painted, and the stripe across them (art/tools/plan.py tells the game).
PAINT = {1: ('#5b6c7a', '#d9a13b'), 2: ('#8a9a8f', '#cf6f2a'), 3: ('#6c7174', '#c0392b'), 4: ('#a9792d', '#2f3335'), 'lift': ('#8f979b', '#c9a37a')}


def _pocket(x0, z0, x1, z1, y, tint, mat='paint', c=0.035):
    """A raised field with cut corners on one face, and a groove round it."""
    q = [(x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c)]
    m = extrude(q, 0.009, 0.004).rx(90).at(0, y, 0).mat(mat, tint).worn(0.45)
    g = 0.007
    r = [(x0 + c - g, z0 - g), (x1 - c + g, z0 - g), (x1 + g, z0 + c - g), (x1 + g, z1 - c + g), (x1 - c + g, z1 + g), (x0 + c - g, z1 + g), (x0 - g, z1 - c + g), (x0 - g, z0 + c - g)]
    return m + extrude(r, 0.002, 0).rx(90).at(0, y, 0).mat('steel_dark')


def _face(accent):
    """What one side shows; X from the seam outwards, facing -Y at y = -THICK / 2."""
    y = -THICK / 2
    white = '#ffffff'  # pure white takes the deck's own colour in the game
    m = _pocket(0.055, 1.30, WIDE - 0.05, TALL - 0.09, y, white)
    m += _pocket(0.055, 0.30, WIDE - 0.05, 1.02, y, white)
    # The belt between: a grab bar in a dark trough, and a stripe in the deck's accent colour.
    m += slab(0.022, y - 0.004, 1.075, WIDE, y, 1.245, 0.002).mat('paint_worn', '#3a4046').worn(0.8)
    m += slab(0.022, y - 0.0055, 1.215, WIDE, y - 0.003, 1.238, 0.001).mat('paint', accent)
    m += pipe([(0.10, y - 0.004, 1.10), (0.10, y - 0.042, 1.10), (0.10, y - 0.042, 1.195), (0.10, y - 0.004, 1.195)], 0.0085, 0.02, 9).mat('steel')
    m += extrude(rrect(0.055, 0.12, 0.012, 3), 0.003, 0.001).rx(90).at(0.10, y - 0.003, 1.147).mat('steel_dark')
    # Kick plate with its screws.
    m += slab(0.022, y - 0.003, 0.02, WIDE, y, 0.225, 0.0015).mat('steel').worn(0.7)
    for x in (0.05, WIDE / 2, WIDE - 0.04):
        for z in (0.05, 0.195):
            m += cyl(0.0055, 0.003, 6, 0.001).rx(90).at(x, y - 0.002, z).mat('steel_dark')
    # Rivets down the outer edge, a rubber lip along the seam.
    for z in np.linspace(0.36, 1.98, 9):
        if 1.03 < z < 1.28:
            continue
        m += cyl(0.005, 0.0025, 8, 0.001).rx(90).at(WIDE - 0.022, y - 0.0005, z).mat('steel')
    return m


@prop('door_leaf', solid=None)
def door_leaf(accent='#fefefe'):
    """One of a door's two leaves: the seam at X = 0, both sides alike. Turned round it is the other."""
    m = slab(0.012, -THICK / 2, 0.004, WIDE, THICK / 2, TALL, 0.003).mat('paint_worn', '#ffffff').worn(0.7)
    m += slab(0.0, -0.017, 0.004, 0.014, 0.017, TALL, 0.004).mat('rubber_flat', '#26292b')
    for s in (-1, 1):
        m += slab(0.012, s * 0.021 - 0.0035, 0.004, 0.022, s * 0.021 + 0.0035, TALL, 0.002).mat('steel')
    f = _face(accent)
    return m + f + _face(accent).mirror('y')
