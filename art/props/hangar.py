"""The hangar: the boarding cutter, the airlock, suits, and what keeps them working."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cyl, extrude, lathe, pipe, rounded, rrect, slab, sphere, sweep, torus
from kit.parts import boots, cable, coil, crate, gauge, grid, knob, led, loft, oval, rivets, rng, stack, valve
from kit.scene import lamp, prop


# The boat's frames, nose to stern: x, half width, bottom, top, half width of the top and of the
# bottom, and where the flat sides begin and end.
FRAMES = ((-4.08, 0.66, 0.93, 2.17, 0.42, 0.42, 1.25, 1.85), (-3.75, 0.84, 0.80, 2.34, 0.50, 0.50, 1.16, 1.95),
          (-2.90, 1.10, 0.64, 2.60, 0.66, 0.70, 1.02, 2.12), (-0.60, 1.20, 0.60, 2.76, 0.74, 0.80, 0.98, 2.22),
          (2.10, 1.20, 0.62, 2.76, 0.74, 0.80, 1.00, 2.22), (3.30, 1.02, 0.86, 2.62, 0.64, 0.66, 1.16, 2.14),
          (3.72, 0.84, 1.04, 2.46, 0.52, 0.52, 1.28, 2.06))


def _frame(x):
    """The boat's cross-section at `x`, as FRAMES has it."""
    f = np.array(FRAMES)
    return [np.interp(x, f[:, 0], f[:, k]) for k in range(1, 8)]


def _ring(x, k=1.0):
    w, zb, zt, tw, bw, lo, hi = _frame(x)
    q = np.array([(x, bw, zb), (x, w, lo), (x, w, hi), (x, tw, zt), (x, -tw, zt), (x, -w, hi), (x, -w, lo), (x, -bw, zb)])
    c = q.mean(0)
    return (q - c) * [1, k, k] + c


# The middle of the hatch in the flat of each side, and how far along the cabin its lamps are.
HATCH = np.array([0.62, 1.60])
CABIN_LIGHTS = (-0.55, 1.05)


def _open_side(m, y, x0=-0.60, x1=2.10):
    """A hull without the flat of its side at `y`, between two frames."""
    q = m.p[m.t]
    m.t = m.t[~((np.abs(q[..., 1] - y) < 1e-3) & (q[..., 0] > x0 - 1e-3) & (q[..., 0] < x1 + 1e-3)).all(1)]
    return m


def _cabin(tint, x0=-1.15, x1=1.72):
    """Inside the boat, seen through the hatch: a lined tube with seats for the boarding party."""
    y = lambda x: np.array([(x, 0.94, 0.84), (x, 1.10, 1.02), (x, 1.10, 2.18), (x, 0.69, 2.67), (x, -0.69, 2.67), (x, -1.10, 2.18), (x, -1.10, 1.02), (x, -0.94, 0.84)])
    m = _open_side(loft([y(x0), y(-0.60), y(x1)], True, 12), 1.10, -0.60, x1)
    m.t, m.n = m.t[:, ::-1], -m.n
    m.mat('paint_worn', '#7f877f').worn(0.8)
    m += slab(x0 + 0.02, -0.93, 0.842, x1 - 0.02, 0.93, 0.856, 0.002).mat('nonskid', '#3b403f')
    for x in (-0.70, -0.02, 1.30):  # her ribs
        m += bar([tuple(q) for q in y(x)[1:7] * [1, 0.985, 0.99] + [0, 0, 0.01]], 0.05, 0.035).mat('paint_worn', '#6b736c').worn(1)
    # Seats along both sides, each with its harness: four to port, one either side of the hatch.
    for x, s in ((-0.82, -1), (-0.20, -1), (0.42, -1), (1.04, -1), (-0.86, 1), (1.45, 1)):
        q = slab(-0.25, -0.44, 0.42, 0.25, 0.0, 0.47, 0.012).mat('leather', '#3a4038') + slab(-0.23, -0.05, 0.52, 0.23, 0.0, 1.16, 0.014).mat('leather', '#3a4038')
        q += bar([(-0.22, -0.40, 0.42), (-0.22, -0.02, 0.05)], 0.03, 0.03).mat('steel_dark') + bar([(0.22, -0.40, 0.42), (0.22, -0.02, 0.05)], 0.03, 0.03).mat('steel_dark')
        for k in (-1, 1):
            q += slab(k * 0.11 - 0.022, -0.062, 0.55, k * 0.11 + 0.022, -0.052, 1.14, 0.002).mat('cloth', '#1d2021')
        q += slab(-0.05, -0.075, 0.60, 0.05, -0.055, 0.68, 0.004).mat('steel')
        m += (q if s > 0 else q.rz(180)).at(x, s * 1.08, 0.856)
    for s in (-1, 1):  # something to hold on to
        m += pipe([(x0 + 0.12, s * 0.42, 2.66), (x0 + 0.16, s * 0.42, 2.54), (x1 - 0.16, s * 0.42, 2.54), (x1 - 0.12, s * 0.42, 2.66)], 0.015, 0.05, 7).mat('steel')
    # Forward, the way to the cab; aft, what the party takes along.
    q = extrude(rrect(0.66, 1.42, 0.14, 4), 0.05, 0.01).rx(90).mat('paint_worn', tint).worn(1.2) + valve(0.11, 4, '#6a5f34', 0.05).at(0.12, -0.06, 0)
    m += q.rz(90).at(x0 + 0.01, 0, 1.60)
    m += display('airlock', 0.34, 0.26, 1.2).rz(90).at(x0 + 0.03, -0.62, 1.72) + display('status', 0.34, 0.26, 1.2).rz(90).at(x0 + 0.03, 0.62, 1.72)
    for k, (yy, zz) in enumerate(((-0.45, 0.856), (0.12, 0.856), (-0.20, 1.17))):
        m += crate(0.50, 0.34, 0.30, ('#4f5a4a', '#5b5f52', '#4a5357')[k], label=f'box:{k + 3}').rz(-90).at(x1 - 0.20, yy, zz)
    for x in CABIN_LIGHTS:
        m += slab(x - 0.30, -0.05, 2.652, x + 0.30, 0.05, 2.668, 0.003).mat('paint_worn', '#6b736c') + slab(x - 0.28, -0.035, 2.648, x + 0.28, 0.035, 2.652, 0).glow('#e4ece6', 5, 'always')
    return m


@prop('cutter', lit='atlas', density=15, solid=[[-4.6, -1.25, 0, 4.0, 1.25, 3.0]])
def cutter(tint='#565d5b', dark='#33393c', accent='#7d6f3a', shut=False):
    """The boarding cutter, nose to -X: a slab-sided armoured boat with a docking collar in its nose, a
    gun under its chin, slits to steer by, two engines, and legs that have landed too hard too often.
    `shut`: as she flies, the starboard hatch closed and no cable to the deck."""
    m = _open_side(loft([_ring(f[0]) for f in FRAMES], True, 12), 1.20).mat('paint_worn', tint).worn(1.3)
    # The flat of her side with the hatch cut out of it, as thick as the hull and its lining together.
    doorway = [(x + HATCH[0], z + HATCH[1]) for x, z in rrect(0.92, 1.14, 0.12, 4)]
    m += extrude([(-0.60, 0.98), (2.10, 1.00), (2.10, 2.22), (-0.60, 2.22)], 0.10, 0.004, [doorway]).rx(90).at(0, 1.20, 0).mat('paint_worn', tint).worn(1.3)
    m += _cabin(tint)
    for x in (-2.90, -0.60, 1.18, 2.10):  # where the plates of the hull meet
        m += loft([_ring(x - 0.012, 1.006), _ring(x + 0.012, 1.006)], False, 12).mat('steel_dark')
    m += loft([_ring(2.32, 1.005), _ring(2.44, 1.005)], False, 12).mat('paint_worn', accent).worn(1.6)

    def side(q, x, z, s, out=0.0):
        """Something that faces -Y, put on the boat's flat side."""
        e = 0.05
        w, slope = _frame(x)[0], math.degrees(math.atan((_frame(x + e)[0] - _frame(x - e)[0]) / (2 * e)))
        return q.rz(-slope).at(x, -w - out, z) if s < 0 else q.rz(180 + slope).at(x, w + out, z)

    def armour(x0, x1, z0, z1, s, bare=1.4):
        """A plate of extra armour, bolted on."""
        L, H = (x1 - x0) / 2, (z1 - z0) / 2
        q = slab(-L, -0.030, -H, L, 0.01, H, 0.008).mat('paint_worn', tint).worn(bare)
        n = max(2, round(L * 2 / 0.24))
        q += rivets([(-L + 0.05 + (2 * L - 0.10) * i / n, z) for i in range(n + 1) for z in (-H + 0.05, H - 0.05)] + [(x, 0) for x in (-L + 0.05, L - 0.05)], 0.016, 0.012, '#4a5154', 'steel_dark').at(0, -0.030, 0)
        return side(q, (x0 + x1) / 2, (z0 + z1) / 2, s)

    # Docking collar.
    m += lathe([(0.46, 0), (0.60, 0), (0.62, 0.03), (0.62, 0.30), (0.46, 0.30), (0.46, 0)], 32, 35).ry(-90).at(-4.06, 0, 1.55).mat('steel')
    m += torus(0.53, 0.035, 32, 8).ry(90).at(-4.37, 0, 1.55).mat('rubber_flat') + cyl(0.46, 0.05, 32, 0).ry(-90).at(-4.08, 0, 1.55).mat('paint_worn', dark).worn(1.4)
    m += valve(0.13, 4, '#6a5f34', 0.05).rz(-90).at(-4.13, 0, 1.55)
    for k in range(8):
        m += box(0.10, 0.09, 0.16, 0.012).at(0, 0, 0.54).rx(45 * k + 22.5).at(-4.28, 0, 1.55).mat('steel_dark')
    # The cab: armour with slits in it.
    def cab(x, w, top):
        return np.array([(x, w, 2.30), (x, w * 0.97, top - 0.14), (x, w * 0.76, top), (x, -w * 0.76, top), (x, -w * 0.97, top - 0.14), (x, -w, 2.30)])
    m += loft([cab(-3.35, 0.56, 2.50), cab(-2.75, 0.63, 2.96), cab(-1.55, 0.63, 3.00), cab(-1.02, 0.56, 2.74)], True, 12).mat('paint_worn', tint).worn(1.3)
    for y in (-0.23, 0.23):  # windscreen
        q = slab(-0.21, y - 0.185, 0, 0.20, y + 0.185, 0.010, 0.002).mat('plastic', '#101517')
        q += pipe([(-0.22, y - 0.195, 0.012), (0.21, y - 0.195, 0.012), (0.21, y + 0.195, 0.012), (-0.22, y + 0.195, 0.012), (-0.22, y - 0.195, 0.012)], 0.017, 0.02, 5).mat('steel_dark')
        m += q.ry(-37.5).at(-3.055, 0, 2.735)
    for s in (-1, 1):
        for x0, x1 in ((-2.66, -2.20), (-2.12, -1.66)):
            q = slab(x0, -0.010, 2.64, x1, 0, 2.80, 0.002).mat('plastic', '#101517')
            q += pipe([(x0, -0.012, 2.64), (x1, -0.012, 2.64), (x1, -0.012, 2.80), (x0, -0.012, 2.80), (x0, -0.012, 2.64)], 0.013, 0.02, 5).mat('steel_dark')
            m += (q if s < 0 else q.mirror('y')).at(0, s * 0.622, 0)
        # Armour, and the hatch the boarding party goes out of.
        m += armour(-2.82, -1.76, 1.08, 2.06, s) + armour(-1.70, -0.68, 1.06, 2.12, s, 1.0) + armour(1.30, 2.02, 1.08, 2.12, s, 1.7)
        q = extrude(rrect(0.92, 1.14, 0.12, 4), 0.05, 0.012).rx(90).mat('paint_worn', '#4b5250').worn(1.5)
        q += sweep([(x, -0.010, z) for x, z in rrect(1.02, 1.22, 0.14, 4)] + [(0.51, -0.010, 0.47)], circle(0.020, 6), caps=False, angle=100).mat('rubber_flat')
        q += valve(0.12, 4, '#6a5f34', 0.06).at(0.12, -0.05, 0.02) + slab(-0.33, -0.058, 0.16, -0.07, -0.048, 0.38, 0.004).mat('plastic', '#101517')
        for z in (-0.36, 0.36):
            q += slab(-0.60, -0.075, z - 0.035, -0.22, -0.045, z + 0.035, 0.006).mat('steel_dark') + cyl(0.026, 0.13, 10, 0.004).at(-0.56, -0.062, z - 0.065).mat('steel')
        # To port it is shut. To starboard, where people board her, it has slid forward along its rails.
        open_ = s > 0 and not shut
        m += side(q, HATCH[0] - (1.02 if open_ else 0), HATCH[1], s, 0.075 if open_ else 0)
        if s > 0:
            m += sweep([(x, 1.205, z) for x, z in rrect(1.00, 1.22, 0.14, 4) + HATCH] + [(HATCH[0] + 0.50, 1.205, HATCH[1] + 0.47)], circle(0.022, 6), caps=False, angle=100).mat('rubber_flat')
            for z in (HATCH[1] - 0.66, HATCH[1] + 0.63):
                m += slab(-0.96, 1.195, z - 0.022, 1.16, 1.262, z + 0.022, 0.004).mat('steel_dark')
        else:
            for z in (0.72, 0.42):  # rungs, for getting in from the deck
                m += pipe([(0.40, s * 0.86, z + 0.10), (0.40, s * 1.16, z), (0.84, s * 1.16, z), (0.84, s * 0.86, z + 0.10)], 0.014, 0.05, 7).mat('steel')
        x = 1.22 if s > 0 else -0.02
        m += pipe([(x, s * 1.21, 1.2), (x, s * 1.29, 1.25), (x, s * 1.29, 2.0), (x, s * 1.21, 2.05)], 0.016, 0.04, 7).mat('steel')
        # Rails to hold on to, along the edge of the roof.
        m += pipe([(-0.75, s * 0.86, 2.62), (-0.70, s * 0.90, 2.74), (2.0, s * 0.90, 2.74), (2.05, s * 0.86, 2.62)], 0.016, 0.05, 7).mat('steel')
        for x in (0.2, 1.1):
            m += pipe([(x, s * 0.86, 2.62), (x, s * 0.90, 2.74)], 0.012, 0, 6).mat('steel')
        # Thrusters that turn her, fore and aft.
        for x, z in ((-3.25, 2.18), (2.72, 2.30)):
            y = s * (_frame(x)[0] - 0.02)
            m += box(0.26, 0.16, 0.22, 0.02).at(x, y, z).mat('paint_worn', dark).worn(1.2)
            for dx, dz, r_ in ((0, 0, -s * -90), (0, 0.10, 0), (0, -0.10, 180)):
                bell = lathe([(0.020, 0), (0.030, 0.02), (0.048, 0.07), (0.043, 0.07), (0.012, 0.01)], 12, 40).mat('steel_dark')
                m += (bell.rx(90 * s * -1) if not dz else bell.rx(r_)).at(x, y + (s * 0.07 if not dz else 0), z + dz)
        # Engines: an intake with bars, a pod, a nozzle that has been hot.
        def pod(x, r):
            a = np.pi / 8 + np.pi / 4 * np.arange(8)
            return np.stack([np.full(8, x), s * 1.38 + r * np.cos(a), 2.20 + r * np.sin(a)], 1)
        m += loft([pod(1.72, 0.30), pod(1.86, 0.36), pod(2.95, 0.38), pod(3.22, 0.31)], True, 12).mat('paint_worn', dark).worn(1.3)
        m += loft([pod(2.10, 0.375), pod(2.16, 0.377)], False, 12).mat('steel_dark') + loft([pod(2.74, 0.388), pod(2.80, 0.389)], False, 12).mat('steel_dark')
        m += cyl(0.25, 0.01, 20, 0).ry(-90).at(1.722, s * 1.38, 2.20).mat('plastic', '#0c0f10')
        for k in range(-3, 4):
            h = math.sqrt(max(0.25 ** 2 - (0.07 * k) ** 2, 0.001))
            m += slab(1.70, s * 1.38 + 0.07 * k - 0.006, 2.20 - h, 1.715, s * 1.38 + 0.07 * k + 0.006, 2.20 + h, 0.002).mat('steel_dark')
        m += lathe([(0.20, 0), (0.24, 0.05), (0.29, 0.42), (0.275, 0.42), (0.20, 0.06), (0.04, 0.02)], 24, 40).ry(90).at(3.20, s * 1.38, 2.20).mat('steel', '#9a8f86')
        m += slab(2.05, min(s * 0.92, s * 1.16), 2.08, 3.0, max(s * 0.92, s * 1.16), 2.32, 0.03, 2).mat('paint_worn', tint).worn(1)
        # Legs.
        for x in (-2.30, 2.10):
            m += bar([(x, s * 0.60, 0.78), (x, s * 0.80, 0.30)], 0.17, 0.15).mat('paint_worn', dark).worn(1.4) + cyl(0.045, 0.30, 14).at(x, s * 0.80, 0.05).mat('steel')
            m += cyl(0.19, 0.05, 20, 0.012).at(x, s * 0.80, 0).mat('steel_dark') + pipe([(x + 0.62, s * 0.62, 0.72), (x + 0.06, s * 0.80, 0.16)], 0.030, 0, 8).mat('steel')
        # Lights by the nose, in cages.
        q = cyl(0.085, 0.10, 18, 0.006).ry(-90).mat('paint_worn', dark) + cyl(0.066, 0.004, 16, 0).ry(-90).at(-0.101, 0, 0).glow('#fff0d0', 5, 'day')
        for k in (-1, 0, 1):
            q += pipe([(-0.09, 0.03 * k, -0.075), (-0.125, 0.03 * k, 0), (-0.09, 0.03 * k, 0.075)], 0.0035, 0.02, 4).mat('steel_dark')
        m += q.at(-3.80, s * 0.60, 2.24)
        m += side(decal('stencil:clear', w=0.42), 2.72, 1.55, s, 0.004)
        m += decal('stencil:nostep', w=0.26).rx(-90).rz(180).at(2.45, s * 1.38, 2.556)
    m += side(decal('stencil:cutter', w=0.98), -1.19, 1.62, -1, 0.036) + side(decal('stencil:cutter', w=0.98), -1.19, 1.62, 1, 0.036)
    # The gun under the chin, stowed fore and aft.
    m += cyl(0.27, 0.10, 24, 0.012).at(-3.05, 0, 0.60).mat('steel_dark') + sphere(0.215, 20).scale(1, 1, 0.8).at(-3.05, 0, 0.56).mat('paint_worn', dark).worn(1.3)
    for y in (-0.075, 0.075):
        m += pipe([(-3.15, y, 0.50), (-3.98, y, 0.50)], 0.024, 0, 10).mat('steel_dark') + pipe([(-3.86, y, 0.50), (-4.05, y, 0.50)], 0.034, 0, 10).mat('steel') + pipe([(-3.18, y, 0.50), (-3.50, y, 0.50)], 0.040, 0, 10).mat('steel_dark')
    # Belly: tanks behind a skid plate.
    m += slab(-1.9, -0.40, 0.48, 1.7, 0.40, 0.66, 0.05, 2).mat('paint_worn', dark).worn(1.5)
    for x in (-1.3, -0.1, 1.1):
        m += slab(x - 0.03, -0.41, 0.47, x + 0.03, 0.41, 0.66, 0.006).mat('steel_dark')
    # Stern, roof: main nozzle, hatch, aerials, a box of cable, a dome.
    m += lathe([(0.26, 0), (0.30, 0.05), (0.38, 0.30), (0.36, 0.30), (0.05, 0.02)], 24).ry(90).at(3.70, 0, 1.72).mat('steel_dark')
    m += cyl(0.34, 0.06, 24, 0.012).at(0.7, 0, 2.76).mat('paint_worn', dark).worn(1.2) + valve(0.11, 4, '#6a5f34', 0.05).rx(-90).at(0.7, 0, 2.81)
    m += pipe([(1.8, 0.4, 2.76), (1.9, 0.4, 3.30)], 0.008, 0, 5).mat('steel') + pipe([(1.55, 0.5, 2.76), (1.6, 0.5, 3.12)], 0.006, 0, 5).mat('steel')
    m += lathe([(0.15, 0), (0.15, 0.05), (0.12, 0.11), (0.06, 0.145), (0, 0.15)], 20, 40).at(1.5, -0.35, 2.76).mat('paint_worn', '#6f7672') + slab(-0.62, -0.42, 2.76, -0.10, 0.10, 2.88, 0.012).mat('paint_worn', dark).worn(1.4)
    m += slab(2.25, -0.40, 2.70, 3.10, 0.40, 2.78, 0.010).mat('paint_worn', dark).worn(1)
    for k in range(9):
        m += slab(2.30 + 0.088 * k, -0.37, 2.775, 2.33 + 0.088 * k, 0.37, 2.80, 0.002).mat('steel_dark')
    # Umbilical at the port side to a point on the deck.
    if not shut:
        m += pipe([(2.9, 0.85, 1.35), (3.3, 1.5, 1.0), (3.5, 1.9, 0.12), (3.7, 1.95, 0.05)], 0.045, 0.3, 8).mat('rubber_flat')
    return m, {'lamps': [lamp((x, 0, 2.645), (0.28, 0, 0), (0, 0.035, 0), '#e4ece6', 26, way='down') for x in CABIN_LIGHTS]}


@prop('airlock', lit='atlas', density=18, solid='box', spots=[{'x': 0.0, 'y': -0.8, 'turn': 180, 'pose': 'stand', 'item': 'tablet'}])
def airlock(w=2.4, h=2.55, tint='#8d9599'):
    """The boarding airlock's inner door: a round-cornered pressure door in a deep frame."""
    d = 0.42
    out = rrect(w, h, 0.10, 3)
    hole = [(x, z - 0.08) for x, z in rrect(1.35, 2.05, 0.30, 6)]
    m = extrude(out, d, 0.02, [hole]).rx(90).at(0, d / 2, h / 2).mat('paint_worn', tint).worn(0.8)
    zc = h / 2 - 0.08
    m += sweep([(x, -d / 2 - 0.004, z + zc) for x, z in rrect(1.52, 2.22, 0.36, 7)] + [(0.76, -d / 2 - 0.004, zc + 0.75)], rrect(0.06, 0.03, 0.006, 1), caps=False, angle=100).mat('steel')
    # Door leaf, set back, with ribs, a window, dogs and a wheel.
    q = extrude(rrect(1.36, 2.06, 0.30, 6), 0.09, 0.012).rx(90).mat('paint_worn', '#c2c5c1').worn(1)
    for z in (-0.72, -0.36, 0.72):
        q += slab(-0.56, -0.115, z - 0.03, 0.56, -0.08, z + 0.03, 0.008).mat('paint_worn', '#b3b8b4')
    q += torus(0.19, 0.03, 28, 8).rx(90).at(0, -0.09, 0.38).mat('steel') + cyl(0.18, 0.004, 26, 0).rx(90).at(0, -0.088, 0.38).mat('plastic', '#131618') + valve(0.24, 6, '#5c4035', 0.14).at(0, -0.09, -0.08)
    for s in (-1, 1):
        for z in (-0.75, -0.25, 0.25, 0.75):
            q += slab(s * 0.60 - 0.07, -0.14, z - 0.035, s * 0.60 + 0.07, -0.08, z + 0.035, 0.012).mat('steel')
    m += q.at(0, 0.10, zc)
    # Hazard edging, status lamps, control box.
    for k in range(10):
        for s in (-1, 1):
            m += slab(s * 0.93 - 0.05, -d / 2 - 0.002, 0.25 + 0.20 * k, s * 0.93 + 0.05, -d / 2 + 0.002, 0.35 + 0.20 * k, 0).mat('paint', '#7d6f3a' if k % 2 else '#25282a')
    m += slab(-0.42, -d / 2 - 0.05, h - 0.21, 0.42, -d / 2, h - 0.07, 0.012).mat('plastic', '#1d1f21') + decal('sign:airlock', h=0.085).at(0, -d / 2 - 0.0515, h - 0.183)
    m += slab(0.82, -d / 2 - 0.10, 1.05, 1.08, -d / 2, 1.50, 0.012).mat('paint_worn', '#7d6f3a').worn(1) + display('airlock', 0.20, 0.125, 1.5).at(0.95, -d / 2 - 0.1015, 1.34)
    for i, c in enumerate(('#839e8d', '#5c4035')):
        m += cyl(0.026, 0.02, 14, 0.004).rx(90).at(0.90 + 0.10 * i, -d / 2 - 0.10, 1.25).glow(c, 2.2 if i == 0 else 0.4, 'always')
    m += slab(0.86, -d / 2 - 0.14, 1.09, 1.04, -d / 2 - 0.10, 1.17, 0.008).mat('plastic', '#5c4035')
    m += slab(-0.36, -d / 2 - 0.002, h - 0.055, 0.36, -d / 2 + 0.01, h - 0.04, 0).glow('#59e38a', 3.5, 'always')
    return m, {'lamps': [lamp((0, -d / 2 - 0.03, h - 0.05), (0.36, 0, 0), (0, 0, 0.012), '#59e38a', 12, way='front')]}


@prop('spacesuit', solid='box')
def spacesuit(tint='#77766a', accent='#7d6f3a', visor='#8d763f', seed=1, stand=1):
    """A vacuum suit hanging in its frame: ribbed joints, chest pack, gold visor, years of grease."""
    m = Mesh()
    if stand:
        m += slab(-0.36, -0.20, 0, 0.36, 0.24, 0.04, 0.008).mat('steel_dark')
        for s in (-1, 1):
            m += pipe([(s * 0.33, 0.20, 0.04), (s * 0.33, 0.20, 1.98), (0, 0.20, 1.98)], 0.02, 0.1, 8).mat('paint_worn', '#7d6f3a')
    body = [(0.78, 0.16, 0.125, 0, 0, 2.6), (0.92, 0.185, 0.14, 0, 0, 2.6), (1.02, 0.175, 0.135, 0, 0, 2.6), (1.20, 0.215, 0.15, 0, 0, 2.8), (1.38, 0.235, 0.15, 0, 0, 2.8), (1.47, 0.19, 0.13, 0, 0, 2.4), (1.52, 0.135, 0.125, 0, 0)]
    m += stack(body, 22).mat('canvas', tint)
    for z in (0.93, 0.965, 1.0):
        m += torus(0.18, 0.010, 24, 5).scale(1, 0.77, 1).at(0, 0, z).mat('canvas', tint)
    m += torus(0.145, 0.022, 26, 8).scale(1, 0.95, 1).at(0, 0, 1.525).mat('steel')
    # Helmet.
    m += sphere(0.165, 24).scale(1, 1.08, 1.06).at(0, 0, 1.68).mat('paint_worn', '#868a83').worn(1.2)
    m += grid(lambda u, v: (0.173 * np.sin((u - 0.5) * 2.7) * np.cos((v - 0.45) * 1.25), -0.188 * np.cos((u - 0.5) * 2.7) * np.cos((v - 0.45) * 1.25), 1.68 + 0.18 * np.sin((v - 0.45) * 1.25)), 14, 8, both=False).mat('brass', visor)
    for s in (-1, 1):
        m += box(0.035, 0.09, 0.05, 0.01).at(s * 0.172, -0.03, 1.70).mat('plastic', '#25282a') + cyl(0.014, 0.004, 10, 0).rx(90).at(s * 0.172, -0.076, 1.725).glow('#fff0d0', 1.2, 'always')

        def limb(pts, r0, r1, ribs):
            path = rounded(pts, 0.10, 4)
            n = len(path)
            q = Mesh()
            rings = []
            for i, p in enumerate(path):
                f = i / (n - 1)
                r = r0 + (r1 - r0) * f
                o = oval(r, r, 12)
                o[:, 2] = 0
                rings.append(o + p)
            return loft(rings[::-1], True, 70)

        m += limb([(s * 0.235, 0, 1.40), (s * 0.31, -0.01, 1.16), (s * 0.30, -0.05, 0.90)], 0.085, 0.060, 3).mat('canvas', tint)
        for k in range(4):
            m += torus(0.078, 0.010, 14, 5).at(s * 0.305, -0.015, 1.10 + 0.03 * k).mat('canvas', tint)
        m += cyl(0.064, 0.05, 16, 0.006).at(s * 0.30, -0.05, 0.86).mat('steel') + stack([(0.66, 0.02, 0.018, 0, -0.01), (0.70, 0.05, 0.03, 0, -0.005), (0.78, 0.055, 0.036), (0.86, 0.045, 0.042)], 12).at(s * 0.30, -0.055, 0).mat('rubber_flat')
        m += limb([(s * 0.10, 0, 0.86), (s * 0.115, -0.015, 0.50), (s * 0.115, 0.0, 0.16)], 0.105, 0.078, 3).mat('canvas', tint)
        for k in range(4):
            m += torus(0.092, 0.011, 14, 5).at(s * 0.115, -0.013, 0.45 + 0.033 * k).mat('canvas', tint)
        m += lathe([(0.095, 0), (0.10, 0.02), (0.10, 0.06), (0.095, 0.08)], 16, 60).at(s * 0.225, 0.0, 1.30).ry(0).mat('canvas', accent)
        m += torus(0.082, 0.014, 16, 6).at(s * 0.115, 0, 0.20).mat('steel')
    m += boots('#3c3f40', 0.20, 2).at(0, 0, 0.04)
    # Chest pack and hoses, backpack.
    m += box(0.24, 0.10, 0.19, 0.02, 2).at(0, -0.17, 1.12).mat('paint_worn', '#6b7268').worn(1) + display('suit', 0.10, 0.0625, 1.4).at(-0.045, -0.2215, 1.21) + knob(0.016, 0.02).at(0.06, -0.22, 1.24) + knob(0.016, 0.02, 'plastic', '#5c4035').at(0.06, -0.22, 1.17) + led(-0.07, -0.2215, 1.16) + led(-0.05, -0.2215, 1.16)
    for s in (-1, 1):
        m += pipe([(s * 0.09, -0.19, 1.13), (s * 0.18, -0.20, 1.02), (s * 0.24, -0.05, 1.02), (s * 0.18, 0.15, 1.15)], 0.014, 0.05, 8).mat('rubber_flat')
    m += box(0.36, 0.17, 0.58, 0.04, 2).at(0, 0.20, 0.96).mat('paint_worn', '#626960').worn(1.2)
    m += slab(-0.09, -0.158, 1.36, 0.09, -0.150, 1.41, 0).mat('canvas', '#a9a792')
    return m


@prop('tool_cart', lit='atlas', density=22, solid='box')
def tool_cart(tint='#4a565a', seed=1):
    """A roll-around tool chest."""
    from props.clutter import tool

    g = rng(seed)
    m = slab(-0.36, -0.23, 0.14, 0.36, 0.23, 0.92, 0.010).mat('paint_worn', tint).worn(1)
    for x in (-0.29, 0.29):
        for y in (-0.17, 0.17):
            m += cyl(0.05, 0.03, 14, 0.006).rx(90).at(x, y + 0.015, 0.05).mat('rubber_flat') + slab(x - 0.03, y - 0.03, 0.09, x + 0.03, y + 0.03, 0.14, 0.004).mat('steel')
    z = 0.17
    for h in (0.24, 0.16, 0.12, 0.10, 0.09):
        q = slab(-0.33, -0.245, z, 0.33, -0.225, z + h - 0.008, 0.004).mat('paint_worn', tint).worn(1) + slab(-0.33, -0.262, z + h - 0.034, 0.33, -0.240, z + h - 0.018, 0.004).mat('steel')
        m += q
        z += h
    m += slab(-0.37, -0.24, 0.92, 0.37, 0.24, 0.935, 0.004).mat('rubber', '#5f6a6c')
    for i in range(5):
        m += tool(['spanner', 'driver', 'pliers', 'hammer'][int(g.integers(4))], i).rz(g.uniform(-30, 30)).at(-0.24 + 0.11 * i, g.uniform(-0.05, 0.05), 0.936)
    m += pipe([(0.36, -0.17, 0.80), (0.42, -0.17, 0.82), (0.42, 0.17, 0.82), (0.36, 0.17, 0.80)], 0.012, 0.03, 8).mat('steel')
    return m


@prop('work_lamp', solid='box')
def work_lamp(h=1.7):
    """A pair of floodlights on a tripod."""
    m = Mesh()
    for i in range(3):
        a = math.radians(120 * i + 90)
        m += pipe([(0.02 * math.cos(a), 0.02 * math.sin(a), 0.75), (0.42 * math.cos(a), 0.42 * math.sin(a), 0.01)], 0.012, 0, 7).mat('paint_worn', '#7d6f3a')
    m += pipe([(0, 0, 0.35), (0, 0, h)], 0.015, 0, 8).mat('steel') + pipe([(-0.24, 0, h), (0.24, 0, h)], 0.012, 0, 7).mat('steel')
    ls = []
    for s in (-1, 1):
        q = box(0.24, 0.10, 0.18, 0.012).at(0, 0.05, -0.09).mat('paint_worn', '#7d6f3a').worn(1) + slab(-0.10, -0.002, -0.075, 0.10, 0.002, 0.075, 0).glow('#fff3dc', 9, 'always')
        m += q.rx(18).at(s * 0.17, -0.02, h + 0.09)
        ls.append(lamp((s * 0.17, -0.04, h + 0.09), (0.10, 0, 0), (0, -0.023, 0.07), '#fff3dc', 24, way='front'))
    m += cable([(0, 0.03, h), (0.05, 0.06, 0.6), (0.2, 0.3, 0.01), (0.7, 0.45, 0.008)], 0.007, '#26292b')
    return m, {'lamps': ls}


@prop('crane_hook', solid=None)
def crane_hook(drop=1.6, w=4.0, z_top=0.0):
    """A travelling crane beam with a trolley and hook: z = the ceiling's height."""
    m = slab(-w / 2, -0.09, -0.30, w / 2, 0.09, -0.27, 0.004).mat('paint_worn', '#7d6f3a').worn(1) + slab(-w / 2, -0.09, -0.06, w / 2, 0.09, -0.03, 0.004).mat('paint_worn', '#7d6f3a').worn(1) + slab(-w / 2, -0.012, -0.28, w / 2, 0.012, -0.05, 0.002).mat('paint_worn', '#7d6f3a').worn(1)
    x = w * 0.18
    m += box(0.42, 0.34, 0.24, 0.03, 2).at(x, 0, -0.56).mat('paint_worn', '#5a6266').worn(1)
    for s in (-1, 1):
        for k in (-1, 1):
            m += cyl(0.045, 0.03, 14, 0.005).rx(90).at(x + k * 0.14, s * 0.07 + 0.015, -0.225).mat('steel')
        m += pipe([(x + s * 0.04, 0, -0.55), (x + s * 0.04, 0, -0.60 - drop)], 0.006, 0, 5).mat('steel')
    z = -0.62 - drop
    m += box(0.16, 0.08, 0.16, 0.02).at(x, 0, z - 0.10).mat('paint_worn', '#7d6f3a').worn(1)
    m += pipe([(x, 0, z - 0.09), (x, 0, z - 0.18), (x + 0.075, 0, z - 0.25), (x, 0, z - 0.33), (x - 0.075, 0, z - 0.25), (x - 0.065, 0, z - 0.20)], 0.019, 0.05, 9).mat('steel')
    return m


@prop('fuel_cart', solid='box')
def fuel_cart(tint='#7d6f3a'):
    m = slab(-0.60, -0.34, 0.20, 0.60, 0.34, 0.28, 0.01).mat('paint_worn', '#4a4f4d').worn(1)
    m += lathe([(0, 0), (0.18, 0.02), (0.27, 0.10), (0.29, 0.18), (0.29, 0.80), (0.27, 0.88), (0.18, 0.96), (0, 0.98)], 24, 45).ry(90).at(-0.55, 0, 0.58).mat('paint_worn', tint).worn(0.8)
    for x in (-0.42, 0.42):
        for s in (-1, 1):
            m += cyl(0.13, 0.07, 18, 0.016).rx(90).at(x, s * 0.34 + 0.035, 0.13).mat('rubber_flat')
    m += pipe([(0.60, -0.26, 0.26), (0.72, -0.26, 1.0), (0.72, 0.26, 1.0), (0.60, 0.26, 0.26)], 0.017, 0.07, 8).mat('steel')
    m += decal('label:flammable', w=0.2).at(-0.1, -0.2915, 0.50) + coil(0.16, 0.018, 4, '#1c1e20', 'rubber_flat', 1).at(0.38, 0, 0.88).scale(1) + gauge(0.05).rz(90).at(0.44, 0, 0.62)
    return m


@prop('chocks', solid=None)
def chocks(tint='#7d6f3a'):
    m = Mesh()
    for y in (-0.16, 0.16):
        m += extrude([(-0.10, 0), (0.12, 0), (-0.06, 0.12), (-0.10, 0.12)], 0.18, 0.008).rx(90).at(0, y + 0.09, 0).mat('rubber', tint)
    return m + pipe([(0, -0.16, 0.06), (0.04, 0, 0.01), (0, 0.16, 0.06)], 0.006, 0.05, 5).mat('canvas', '#c8c5ba')
