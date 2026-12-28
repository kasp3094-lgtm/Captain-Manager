"""The railgun's automatic loader: a drum of slugs behind the breech, a rammer that pushes one home, and
a picker that takes fresh ones out of the racks to the hoist. Nobody touches a slug.

What stands still is part of the room (`autoloader`, `picker_track`). What moves is packed on its own
by art/tools/moving.py (MOVING). A room says where such a machine is with `r.machine(...)`;
src/ship/loader.ts says what it does when, and src/render/machines.ts draws it there."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, cyl, extrude, lathe, pipe, slab, torus
from kit.parts import cable, led
from kit.scene import lamp, prop

FRAME, STEEL, EDGE, DRIVE, DARK = '#5a6163', '#767d7e', '#85763c', '#6d767a', '#0b0c0d'
BORE = 1.35  # height of the gun's bore above the deck
# Along the bore, from the face of the breech (X = 0) aft: the drum, and the slug that lies ready in it.
DRUM0, DRUM1, READY = 0.66, 1.56, 1.50
AXLE = 0.62  # the drum's axle is this far to the side of the bore, so its nearest slot lies on it
SLOTS = 14
STROKE = 1.62  # how far the rammer pushes a slug
LIFT = 0.53  # how far the breech block rises to let it in
PORT = (2.32, 1.71, 1.05)  # where the nose of a slug is that the picker has put in the feed port
SHUTTER = 1.66  # the shutter before it, this far to the side of the bore
# What the game has to know to move them (`Room.machine`).
LOADER = {'bore': BORE, 'drum': DRUM0, 'axle': AXLE, 'slots': SLOTS, 'ready': READY, 'stroke': STROKE, 'lift': LIFT}
MOVING = ('loader_drum', 'loader_slug', 'loader_ram', 'loader_breech', 'picker_mast', 'picker_carriage', 'picker_arm', 'picker_grip', 'feed_shutter')


def slug() -> Mesh:
    """A railgun slug, 78 cm long, lying along X: its base at X = 0, its nose forward (-X)."""
    m = lathe([(0, 0), (0.086, 0), (0.092, 0.02), (0.092, 0.42), (0.058, 0.63), (0.012, 0.77), (0, 0.78)], 18, 30).ry(-90).mat('steel_dark')
    return m + lathe([(0.0935, 0.05), (0.0935, 0.12)], 18).ry(-90).mat('brass') + lathe([(0.0935, 0.36), (0.0935, 0.385)], 18).ry(-90).mat('brass')


def _slice(outline, t, bevel=0.005, holes=()):
    """A plate across the bore: an outline in (Y, Z), `t` thick from X = 0 aft."""
    q = extrude(outline, t, bevel, holes)
    q.p, q.n = q.p[:, [2, 0, 1]], q.n[:, [2, 0, 1]]
    return q


def _circle(r, n, y=0.0, z=0.0):
    return [(y + r * math.cos(a), z + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]]


def _around(k):
    """The middle of a slot of the drum, seen from its axle: across and up. Slot 0 is on the bore."""
    a = math.pi + 2 * math.pi * k / SLOTS
    return AXLE * math.cos(a), AXLE * math.sin(a)


@prop('loader_drum', solid=None)
def loader_drum():
    """What turns: an axle, two plates, a sleeve for every slug, and all the slugs but the one on the
    bore. Its axle is the X axis, its forward plate at X = 0. Turned by one slot it looks the same."""
    L = DRUM1 - DRUM0
    m = cyl(0.13, L + 0.10, 28, 0.01).ry(90).at(-0.05, 0, 0).mat('steel')
    holes = [_circle(0.050, 10, 0.33 * math.cos(b), 0.33 * math.sin(b)) for b in 2 * math.pi * (np.arange(SLOTS) + 0.5) / SLOTS]
    for x in (0.02, L - 0.05):
        m += _slice(_circle(0.51, SLOTS * 3), 0.03, 0.004, holes).at(x, 0, 0).mat('paint_worn', STEEL).worn(1.1)
    for k in range(SLOTS):
        y, z = _around(k)
        for x in (0.05, L - 0.12):
            m += lathe([(0.097, 0), (0.113, 0), (0.113, 0.07), (0.097, 0.07), (0.097, 0)], 14, 35).ry(90).at(x, y, z).mat('steel')
        if k:
            m += slug().at(READY - DRUM0, y, z)
    return m


@prop('loader_slug', solid=None)
def loader_slug():
    """One slug by itself: the one on the bore, or the one the picker carries."""
    return slug()


@prop('loader_ram', solid=None)
def loader_ram():
    """The rammer's rod: its head at X = 0, the rod running aft from it to its slide."""
    m = lathe([(0, 0), (0.070, 0), (0.078, 0.012), (0.078, 0.045), (0.050, 0.075), (0, 0.075)], 20, 30).ry(90).mat('steel')
    m += cyl(0.032, 1.76, 14, 0.003).ry(90).at(0.06, 0, 0).mat('steel', '#ffffff')
    return m + box(0.12, 0.14, 0.10, 0.012).at(1.74, 0, -0.05).mat('paint_worn', EDGE).worn(1)


@prop('loader_breech', solid=None)
def loader_breech():
    """The breech block, shut: it slides up in its guides. Its middle is at the origin, its back at +X."""
    m = slab(-0.075, -0.28, -0.28, 0.075, 0.28, 0.28, 0.016, 2).mat('steel')
    m += slab(0.070, -0.20, -0.20, 0.084, 0.20, 0.20, 0.006).mat('paint_worn', FRAME).worn(1.2)
    for y in (-0.24, 0.24):
        for z in (-0.24, 0.0, 0.24):
            m += cyl(0.018, 0.016, 6, 0.003).ry(90).at(0.073, y, z).mat('steel_dark')
    for s in (-1, 1):
        m += slab(0.060, s * 0.10 - 0.03, 0.18, 0.100, s * 0.10 + 0.03, 0.29, 0.008).mat('paint_worn', EDGE).worn(1)
    return m


def _stand(x, y, w, top, tint=FRAME):
    """A bearing stand: broad on its bed, narrow at the axle."""
    out = [(-w, 0), (w, 0), (0.17, top - 0.10), (0.12, top + 0.13), (-0.12, top + 0.13), (-0.17, top - 0.10)]
    hole = [(-w * 0.55, 0.14), (w * 0.55, 0.14), (0.13, top * 0.62), (-0.13, top * 0.62)]
    return _slice(out, 0.06, 0.008, [hole]).mat('paint_worn', tint).worn(1).at(x - 0.03, y, 0)


@prop('autoloader', lit='atlas', density=17)
def autoloader(ceil=2.9):
    """Everything of the loader that stands still. The face of the gun's breech is at X = 0, its bore
    on the X axis at 1.35 m, the loader behind it. To +Y are the drum in its armour and the hoist that
    feeds it, with the port in which the picker puts fresh slugs."""
    m = Mesh()
    # The breech's guides, and the pistons that lift the block.
    for s in (-1, 1):
        m += slab(0.0, s * 0.355 - 0.065, BORE - 0.42, 0.20, s * 0.355 + 0.065, BORE + 0.90, 0.012).mat('paint_worn', FRAME).worn(1)
        m += slab(0.19, s * 0.31 - 0.04, BORE - 0.42, 0.225, s * 0.31 + 0.04, BORE + 0.90, 0.006).mat('steel')
        m += cyl(0.040, 0.62, 14, 0.006).at(0.10, s * 0.50, BORE + 0.12).mat('steel_dark') + cyl(0.020, 0.55, 12, 0.002).at(0.10, s * 0.50, BORE + 0.40).mat('steel', '#ffffff')
    m += slab(-0.02, -0.56, BORE + 0.88, 0.24, 0.56, BORE + 1.02, 0.015, 2).mat('paint_worn', FRAME).worn(1)
    m += slab(0.0, -0.42, BORE - 0.52, 0.20, 0.42, BORE - 0.40, 0.012).mat('paint_worn', FRAME).worn(1)
    m += slab(0.241, -0.36, BORE + 0.905, 0.247, 0.36, BORE + 0.995, 0.001).mat('paint_worn', EDGE).worn(1)
    # The trough a slug crosses on its way from the drum to the breech.
    for s in (-1, 1):
        m += bar([(0.24, s * 0.065, BORE - 0.105), (DRUM0 - 0.03, s * 0.065, BORE - 0.105)], 0.03, 0.025).mat('steel', '#ffffff')
        m += bar([(0.24, s * 0.118, BORE - 0.02), (DRUM0 - 0.03, s * 0.118, BORE - 0.02)], 0.02, 0.05).mat('steel')
    m += slab(0.24, -0.15, BORE - 0.17, DRUM0 - 0.03, 0.15, BORE - 0.12, 0.008).mat('paint_worn', FRAME).worn(1)
    m += pipe([(0.45, 0, BORE - 0.16), (0.45, 0, 0.09)], 0.035, 0, 10).mat('paint_worn', EDGE)
    # The drum's bed, its stands, and the drive that turns it, on the gun's side.
    m += slab(0.22, -0.16, 0, 1.80, 1.36, 0.10, 0.015).mat('paint_worn', '#4b5254').worn(1)
    for x in (DRUM0 - 0.045, DRUM1 + 0.10):
        m += _stand(x, AXLE, 0.44, BORE - 0.09).at(0, 0, 0.09)
    m += cyl(0.17, 0.05, 24, 0.012).ry(90).at(DRUM1 + 0.13, AXLE, BORE).mat('steel_dark')
    m += box(0.24, 0.32, 0.34, 0.03, 2).at(0.44, AXLE + 0.02, BORE - 0.17).mat('paint_worn', DRIVE).worn(1) + cyl(0.095, 0.30, 20, 0.012).at(0.44, AXLE + 0.02, BORE + 0.17).mat('steel_dark')
    for k in range(7):
        m += torus(0.097, 0.006, 20, 5).at(0.44, AXLE + 0.02, BORE + 0.21 + 0.034 * k).mat('steel_dark')
    m += slab(0.34, AXLE - 0.12, 0.10, 0.54, AXLE + 0.16, BORE - 0.16, 0.01).mat('paint_worn', FRAME).worn(1)
    # Armour round the far side of the drum and over its top, in ribbed plates.
    a0, a1, n = math.radians(-62), math.radians(100), 7
    arc = lambda r: [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    m += _slice(arc(0.83) + arc(0.79)[::-1], DRUM1 - DRUM0 + 0.02, 0.006).at(DRUM0 - 0.01, AXLE, BORE).mat('paint_worn', STEEL).worn(1.2)
    for x in (DRUM0 - 0.02, (DRUM0 + DRUM1) / 2 - 0.02, DRUM1 - 0.02):
        m += _slice(arc(0.87) + arc(0.80)[::-1], 0.04).at(x, AXLE, BORE).mat('paint_worn', FRAME).worn(1.2)
    # The rammer: an open channel with a drive at its end, on two trestles, its hoses in a chain.
    a, b = DRUM1 + 0.20, 3.52
    m += slab(a, -0.125, BORE - 0.19, b, 0.125, BORE - 0.13, 0.008).mat('paint_worn', STEEL).worn(1)
    for s in (-1, 1):
        m += slab(a, s * 0.115 - 0.012, BORE - 0.14, b, s * 0.115 + 0.012, BORE - 0.02, 0.004).mat('paint_worn', STEEL).worn(1)
        m += slab(a, s * 0.115 - 0.02, BORE - 0.025, b, s * 0.115 + 0.02, BORE - 0.005, 0.004).mat('steel', '#ffffff')
    m += decal('stencil:loader', w=0.70).at((a + b) / 2, -0.1285, BORE - 0.122)
    m += box(0.42, 0.40, 0.46, 0.04, 2).at(b + 0.17, 0, BORE - 0.28).mat('paint_worn', DRIVE).worn(1)
    m += cyl(0.095, 0.26, 20, 0.012).rx(90).at(b + 0.17, -0.19, BORE - 0.04).mat('steel_dark')
    for x in (a + 0.22, b - 0.06):
        for s in (-1, 1):
            m += bar([(x, s * 0.09, BORE - 0.19), (x, s * 0.23, 0.02)], 0.06, 0.06).mat('paint_worn', EDGE).worn(1)
            m += slab(x - 0.07, s * 0.23 - 0.07, 0, x + 0.07, s * 0.23 + 0.07, 0.02, 0.004).mat('steel_dark')
        m += bar([(x, -0.17, 0.62), (x, 0.17, 0.62)], 0.04, 0.04).mat('paint_worn', EDGE).worn(1)
    for i in range(26):
        x = a + 0.12 + i * 0.058
        m += slab(x, 0.15, BORE - 0.16, x + 0.05, 0.21, BORE - 0.12, 0.004).mat('plastic', '#1d2021')
    m += cable([(b + 0.30, 0.12, BORE - 0.20), (b + 0.36, 0.20, 0.8), (b + 0.30, 0.30, 0.02), (2.5, 0.36, 0.015), (1.80, 0.45, 0.06)], 0.016)
    for i, c in enumerate(('#59e38a', '#59e38a', '#ffb040')):
        m += led(b + 0.06 + 0.05 * i, -0.2015, BORE + 0.13, c, 0.008)
    # The hoist: a trunk by the ship's side, and a covered chute from it to the drum.
    top = min(2.74, ceil - 0.06)
    m += slab(0.56, 1.98, 0, 1.76, 2.50, top, 0.02, 2).mat('paint_worn', STEEL).worn(1.1)
    for z in (0.10, 0.92, 1.80, top - 0.12):
        m += slab(0.54, 1.95, z, 1.78, 2.50, z + 0.07, 0.008).mat('paint_worn', FRAME).worn(1)
    m += slab(DRUM0 + 0.02, 1.38, 0.96, DRUM1 - 0.02, 2.00, 1.72, 0.03, 2).mat('paint_worn', DRIVE).worn(1)
    for y in (1.52, 1.76):
        m += slab(DRUM0, y, 0.94, DRUM1, y + 0.05, 1.74, 0.008).mat('paint_worn', FRAME).worn(1)
    # A slit in the trunk, lit from inside: slugs on the chain, on their way up.
    m += slab(0.70, 1.968, 1.98, 1.62, 1.985, 2.56, 0.004).mat('steel_dark') + slab(0.74, 1.960, 2.02, 1.58, 1.975, 2.52, 0).glow('#c8d6d0', 0.55, 'always')
    for z in (2.13, 2.40):
        m += slug().at(1.55, 1.95, z) + slab(0.74, 1.935, z - 0.115, 1.58, 1.965, z - 0.095, 0.002).mat('steel')
    m += decal('stencil:hoist', w=0.60).at(1.16, 1.978, 1.872)
    # The feed port: a box beside the trunk with a dark mouth a slug long, and guides for its shutter.
    x, _, z = PORT
    y0, high = SHUTTER + 0.03, z + 0.62
    m += slab(x - 0.24, y0 - 0.005, 0, x + 0.24, y0 + 0.02, z - 0.135, 0.004).mat('paint_worn', STEEL).worn(1.1) + slab(x - 0.24, y0 - 0.005, z + 0.135, x + 0.24, y0 + 0.02, high, 0.004).mat('paint_worn', STEEL).worn(1.1)
    for s in (-1, 1):
        m += slab(x + s * 0.1875 - 0.0525, y0 - 0.005, z - 0.135, x + s * 0.1875 + 0.0525, y0 + 0.02, z + 0.135, 0.002).mat('paint_worn', STEEL).worn(1.1)
        m += slab(x + s * 0.225 - 0.015, y0, 0, x + s * 0.225 + 0.015, 2.50, high, 0.004).mat('paint_worn', STEEL).worn(1.1)
        m += slab(x + s * 0.172 - 0.016, SHUTTER - 0.018, z - 0.16, x + s * 0.172 + 0.016, y0, z + 0.50, 0.004).mat('steel')
        m += slab(x + s * 0.140 - 0.005, y0, z - 0.135, x + s * 0.140 + 0.005, y0 + 0.80, z + 0.135, 0).mat('plastic', DARK)
        m += slab(x - 0.135, y0, z + s * 0.140 - 0.005, x + 0.135, y0 + 0.80, z + s * 0.140 + 0.005, 0).mat('plastic', DARK)
    m += slab(x - 0.14, y0 + 0.79, z - 0.14, x + 0.14, y0 + 0.80, z + 0.14, 0).mat('plastic', DARK)
    m += slab(x - 0.24, y0 - 0.02, high - 0.02, x + 0.24, 2.50, high + 0.01, 0.006).mat('paint_worn', STEEL).worn(1.1)
    m += slab(1.74, 1.99, z - 0.30, x - 0.23, 2.46, z + 0.34, 0.02, 2).mat('paint_worn', DRIVE).worn(1)
    m += decal('label:rotating', w=0.24).at(x, y0 - 0.0065, 0.42)
    m += led(x - 0.20, y0 - 0.0055, z + 0.54, '#59e38a', 0.010) + led(x + 0.20, y0 - 0.0055, z + 0.54, '#ffb040', 0.010)
    return m, {'solid': [[-0.02, -0.58, 0, 0.30, 0.58, 2.4], [0.22, -0.20, 0, 1.84, 1.50, 2.2], [1.7, -0.30, 0, 3.94, 0.30, 1.6], [0.52, 1.35, 0, 1.80, 2.5, 2.8], [1.74, 1.62, 0, 2.58, 2.5, 1.8]]}


@prop('feed_shutter', solid=None)
def feed_shutter():
    """The feed port's shutter, shut: its middle at the origin, its front -Y. It slides up."""
    m = slab(-0.152, -0.008, -0.140, 0.152, 0.008, 0.140, 0.004).mat('paint_worn', EDGE).worn(1.2)
    for z in (-0.08, 0.0, 0.08):
        m += slab(-0.14, -0.014, z - 0.010, 0.14, -0.006, z + 0.010, 0.003).mat('paint_worn', EDGE).worn(1.2)
    return m


@prop('picker_track', lit='vertex')
def picker_track(w=4.4, h=2.36):
    """What the picker runs on: a rail on the deck, one overhead, a drive at the aft end. Along X, the
    racks it serves on its +Y side."""
    m = slab(-w / 2, -0.07, 0, w / 2, 0.07, 0.03, 0.005).mat('steel_dark') + slab(-w / 2, -0.022, 0.03, w / 2, 0.022, 0.075, 0.005).mat('steel', '#ffffff')
    for y, z0, z1 in ((0.06, h, h + 0.02), (0.012, h + 0.02, h + 0.11), (0.06, h + 0.11, h + 0.13)):
        m += slab(-w / 2, -y, z0, w / 2, y, z1, 0.003).mat('paint_worn', FRAME).worn(1)
    for s in (-1, 1):
        x = s * (w / 2 - 0.05)
        m += slab(x - 0.045, -0.045, 0, x + 0.045, 0.045, h, 0.008).mat('paint_worn', EDGE).worn(1) + slab(x - 0.10, -0.10, 0, x + 0.10, 0.10, 0.018, 0.004).mat('steel_dark')
        m += box(0.07, 0.10, 0.10, 0.02).at(x - s * 0.085, 0, 0.09).mat('rubber_flat')
    # Under the rail a strip of light on the racks, so that its eye can read the marks.
    m += slab(-w / 2 + 0.25, 0.035, h - 0.035, w / 2 - 0.25, 0.085, h, 0.006).mat('paint_worn', FRAME) + slab(-w / 2 + 0.28, 0.045, h - 0.040, w / 2 - 0.28, 0.078, h - 0.034, 0).glow('#e6f0f2', 3.2, 'always')
    x = w / 2 + 0.09
    m += slab(x - 0.13, -0.13, 0.86, x + 0.13, 0.13, 1.42, 0.012).mat('paint_worn', STEEL).worn(1) + display('status', 0.20, 0.15, 1.2).at(x, -0.134, 1.20)
    for i, c in enumerate(('#59e38a', '#59e38a', '#59e38a', '#ffb040')):
        m += led(x - 0.07 + 0.045 * i, -0.134, 1.13, c, 0.007)
    m += decal('label:rotating', w=0.20).at(x, -0.1325, 0.92) + pipe([(x, 0, 0.86), (x, 0, 0.02)], 0.02, 0, 8).mat('rubber_flat')
    glow = lamp((0, 0.09, h - 0.05), (w / 2 - 0.28, 0, 0), (0, 0.02, 0.02), '#e6f0f2', 7.0, way='back')
    return m, {'lamps': [glow], 'solid': [[-w / 2 - 0.05, -0.16, 0, w / 2 + 0.24, 0.16, 2.4]]}


@prop('picker_mast', solid=None)
def picker_mast(h=2.36):
    """The mast, which runs along the track: origin on the deck."""
    m = slab(-0.20, -0.09, 0.075, 0.20, 0.09, 0.19, 0.015, 2).mat('paint_worn', DRIVE).worn(1)
    for s in (-1, 1):
        m += cyl(0.045, 0.03, 16, 0.004).rx(90).at(s * 0.13, 0.015, 0.115).mat('steel') + slab(s * 0.085 - 0.018, -0.04, 0.19, s * 0.085 + 0.018, 0.04, h - 0.02, 0.004).mat('steel', '#ffffff')
    m += slab(-0.13, -0.075, h - 0.09, 0.13, 0.075, h - 0.01, 0.01).mat('paint_worn', DRIVE).worn(1) + cyl(0.050, 0.17, 16, 0.006).at(-0.15, 0, 0.19).mat('steel_dark')
    for i in range(26):
        m += slab(0.112, -0.03, 0.22 + 0.055 * i, 0.142, 0.03, 0.265 + 0.055 * i, 0.003).mat('plastic', '#1d2021')
    return m


@prop('picker_carriage', solid=None)
def picker_carriage():
    """What goes up and down the mast, with a lamp and an eye to find a slug's nose. Its origin is the
    line of the arm; the racks are to +Y."""
    m = slab(-0.135, -0.10, -0.075, 0.135, -0.045, 0.075, 0.012, 2).mat('paint_worn', EDGE).worn(1.1)
    for s in (-1, 1):
        m += slab(s * 0.120 - 0.016, -0.10, -0.075, s * 0.120 + 0.016, 0.095, 0.075, 0.008).mat('paint_worn', EDGE).worn(1.1)
        m += bar([(s * 0.045, -0.10, -0.052), (s * 0.045, 0.20, -0.052)], 0.018, 0.030).mat('steel')
    m += slab(-0.135, 0.045, 0.075, 0.135, 0.095, 0.150, 0.008).mat('paint_worn', EDGE).worn(1.1)
    m += cyl(0.022, 0.014, 14, 0.002).rx(-90).at(0.055, 0.094, 0.113).glow('#a8d8ff', 4.0, 'always') + cyl(0.024, 0.030, 14, 0.003).rx(-90).at(-0.055, 0.090, 0.113).mat('plastic', '#15181a')
    m += cyl(0.045, 0.08, 16, 0.006).rx(90).at(0, -0.095, 0.0).mat('steel_dark')
    return m + led(-0.09, -0.1015, 0.055, '#59e38a', 0.007) + led(-0.06, -0.1015, 0.055, '#ffb040', 0.007)


@prop('picker_arm', solid=None)
def picker_arm():
    """The first stage of the arm: it slides out of the carriage half as far as the grip goes."""
    m = Mesh()
    for s in (-1, 1):
        m += bar([(s * 0.052, -0.26, -0.010), (s * 0.052, 0.26, -0.010)], 0.014, 0.040).mat('steel', '#ffffff')
    for y in (-0.243, 0.243):
        m += slab(-0.060, y - 0.017, -0.044, 0.060, y + 0.017, -0.028, 0.004).mat('paint_worn', EDGE).worn(1)
    return m


@prop('picker_grip', solid=None)
def picker_grip():
    """The last stage: a cup that closes round a slug's nose. Its origin is where the tip of the slug is."""
    m = lathe([(0.030, -0.03), (0.080, -0.02), (0.082, 0.15), (0.066, 0.17), (0.060, 0.15), (0.020, 0.0)], 18, 30).rx(-90).mat('steel_dark')
    for a in range(3):
        m += slab(-0.012, 0.02, 0.078, 0.012, 0.15, 0.092, 0.004).ry(120 * a).mat('paint_worn', EDGE).worn(1)
    return m + cyl(0.030, 0.34, 14, 0.004).rx(90).at(0, -0.01, 0.0).mat('steel', '#ffffff') + torus(0.036, 0.008, 16, 6).rx(90).at(0, -0.06, 0).mat('rubber_flat')
