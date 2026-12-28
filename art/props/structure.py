"""The steel the ship is built of, where it stands out from her walls: the portal frames across the
passages, the lamps on them, and the technical things found on bulkheads between them.
"""
from __future__ import annotations

import math

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, box, circle, cyl, extrude, pipe, rrect, slab, sweep, torus
from kit.parts import gauge, led, rivets, rng, tubes, valve, wire
from kit.scene import lamp, prop

# A passage's cross-section: half its width, its height, and how the frames stand in it.
P_HALF, P_TOP = 1.5, 2.72
LEG = 0.13  # how far a frame's leg stands out from the wall
KNEE_Z, KNEE_IN = 1.70, 0.66  # where the knee leaves the leg, and how far in it meets the beam
BEAM = 0.27  # how deep the beam hangs

WHITE, RED = '#ecf2f0', '#ff6040'


def web(outline, holes=(), t=0.014) -> Mesh:
    """A plate cut to an outline in the XZ plane, centred on Y = 0."""
    return extrude(outline, t, 0.002, holes).rx(90).at(0, t / 2, 0)


def flange(points, w=0.13, t=0.013) -> Mesh:
    """The flat bar welded across a frame's free edge, standing out `w / 2` on either side of the plate:
    `points` (x, z) follow the edge with the open side on their left; its face is just proud of them."""
    return sweep([(x, 0, z) for x, z in points], [(0.002 - t, -w / 2), (0.002, -w / 2), (0.002, w / 2), (0.002 - t, w / 2)], caps=True, up=(0, 1, 0), angle=25)


@prop('portal', lit='atlas', density=18, solid=[[-P_HALF, -0.07, 0, -P_HALF + LEG + 0.02, 0.07, 2.0], [P_HALF - LEG - 0.02, -0.07, 0, P_HALF, 0.07, 2.0]])
def portal(tint='#6b7573', foot='#33383a'):
    """A frame right round a passage: legs, knees with a hole for the cables, and the beam overhead."""
    e = 0.04  # on into the wall
    a, b, c = P_HALF - LEG, P_HALF - KNEE_IN, P_TOP - BEAM
    inner = [(a, 0), (a, KNEE_Z), (b, c), (-b, c), (-a, KNEE_Z), (-a, 0)]
    outline = [(-P_HALF - e, 0), (-P_HALF - e, P_TOP + 0.02), (P_HALF + e, P_TOP + 0.02), (P_HALF + e, 0), *inner]
    ring = lambda x, z, r, n=14: [(x + p, z + q) for p, q in circle(r, n)]
    slot = lambda x, z, w, h: [(x + p, z + q) for p, q in rrect(w, h, w * 0.48, 4)]
    holes = []
    for s in (-1, 1):
        holes.append(ring(s * (P_HALF - 0.235), 2.435, 0.135, 20))
        holes.append(ring(s * (P_HALF - 0.145), 2.055, 0.058))
        holes += [slot(s * (P_HALF - 0.062), z, 0.062, 0.17) for z in (0.42, 0.82, 1.22, 1.60)]
        holes += [slot(s * x, P_TOP - 0.132, 0.17, 0.10) for x in (0.24, 0.62)]
    m = web(outline, holes).mat('hull', tint).worn(0.8)
    # The flat bar along the free edge, and a stiffening ring round each big hole.
    m += flange(inner).mat('paint_worn', tint).worn(0.9)
    for s in (-1, 1):
        r = torus(0.138, 0.009, 20, 6).rx(90).at(s * (P_HALF - 0.235), 0, 2.435)
        m += r.mat('paint_worn', tint).worn(0.6)
        # Foot: a doubling plate bolted to the deck.
        m += slab(s * (P_HALF - LEG - 0.05), -0.10, 0, s * P_HALF, 0.10, 0.014, 0.004).mat('steel_dark')
        for x in (0.035, 0.105):
            for y in (-0.082, 0.082):
                m += cyl(0.011, 0.012, 6, 0.002).at(s * (P_HALF - LEG - 0.05 + x), y, 0.014).mat('steel')
        # A bracket under the knee.
        m += extrude([(0, 0), (0.12, 0), (0, 0.12)], 0.010, 0.002).rx(90).at(0, 0.005, 0).rz(0 if s < 0 else 180).at(s * (P_HALF - 0.002), 0, 1.80).mat('hull', tint)
    return m


@prop('frame_light', solid=None)
def frame_light(L=1.15, on=1, light=WHITE, night=RED, power=46, dim=24):
    """Tubes in a guard, upright on a frame's flank; the guard's back is at Y = 0. By day white,
    at night red."""
    m = tubes(L, light, night, on=on)
    m += pipe([(0, -0.012, L), (0, -0.012, L + 0.10), (0, 0.004, L + 0.16)], 0.008, 0.03, 6).mat('steel_dark')
    way = lambda c, k, g: lamp((0, -0.088, L / 2), (0.030, 0, 0), (0, 0, L / 2 - 0.05), c, k, g, way='front')
    return m, {'lamps': ([way(light, power, 0)] if on else []) + [way(night, dim, 1)]}


@prop('junction', solid=None)
def junction(w=0.26, h=0.34, d=0.10, up=1.0, n=3, seed=1, tint='#7b8482', kind='box'):
    """A steel box on the bulkhead with conduits running up to the trunk: `up` metres of them. Kinds:
    box (screwed lid), breaker (a throw lever), panel (lamps and switches), meter (dials)."""
    g = rng(seed)
    m = box(w, d, h, 0.008).at(0, -d / 2, 0).mat('paint_worn', tint).worn(0.8)
    f = -d - 0.004
    m += slab(-w / 2 + 0.014, f, 0.014, w / 2 - 0.014, -d + 0.004, h - 0.014, 0.003).mat('paint_worn', tint).worn(0.9)
    pts = [(x, z) for x in (-w / 2 + 0.03, w / 2 - 0.03) for z in (0.03, h / 2, h - 0.03)]
    m += rivets(pts, 0.007, 0.004, '#9a9d9c', 'steel').at(0, f, 0)
    if kind == 'breaker':
        m += slab(-0.035, f - 0.016, h * 0.30, 0.035, f, h * 0.72, 0.004).mat('steel_dark')
        m += slab(-0.009, f - 0.075, h * 0.54, 0.009, f - 0.01, h * 0.60, 0.003).mat('steel')
        m += cyl(0.013, 0.05, 10, 0.004).ry(90).at(-0.025, f - 0.075, h * 0.57).mat('plastic', '#1b1d1e')
    elif kind == 'panel':
        for i in range(3):
            for j in range(2):
                x, z = (i - 1) * w * 0.24, h * (0.34 + 0.26 * j)
                m += cyl(0.013, 0.006, 10, 0.001).rx(90).at(x, f, z).mat('steel')
                if j:
                    m += led(x, f - 0.004, z, ['#ffb040', '#6fe08a', '#6fe08a'][int(g.integers(3))], 0.008, 2.2 if g.random() < 0.7 else 0.05)
                else:
                    m += pipe([(x, f, z), (x, f - 0.024, z + (0.010 if g.random() < 0.7 else -0.010))], 0.004, 0, 5).mat('steel')
    elif kind == 'meter':
        for s in (-1, 1):
            m += gauge(min(w * 0.19, 0.05), f'dial:{int(g.integers(1, 4))}').at(s * w * 0.23, f, h * 0.62)
    if up:
        for i in range(n):
            x = (i - (n - 1) / 2) * w * 0.62 / max(1, n - 1)
            r = [0.011, 0.014, 0.009][int(g.integers(3))]
            m += cyl(r + 0.006, 0.022, 8, 0.002).at(x, -0.035, h).mat('steel')
            m += pipe([(x, -0.035, h), (x, -0.035, h + up)], r, 0, 7).mat('paint_worn' if g.random() < 0.5 else 'steel', tint)
        for z in np.arange(h + 0.16, h + up - 0.05, 0.42):
            m += slab(-w * 0.42, -0.028, z, w * 0.42, -0.004, z + 0.022, 0.003).mat('steel_dark')
    return m


@prop('handset', solid=None)
def handset(tint='#5b6466', seed=1):
    """A sound-powered telephone: a handset in its cradle on a steel box, its cord hanging down."""
    m = box(0.17, 0.07, 0.24, 0.010).at(0, -0.035, 0).mat('paint_worn', tint).worn(0.8)
    m += cyl(0.022, 0.018, 12, 0.003).rx(90).at(0.045, -0.07, 0.055).mat('steel_dark')
    m += slab(0.040, -0.098, 0.050, 0.050, -0.086, 0.078, 0.001).mat('steel')
    m += led(0.045, -0.071, 0.20, '#ffb040', 0.006, 2.0)
    # The handset hangs on the left half.
    x = -0.030
    m += pipe([(x, -0.092, 0.045), (x, -0.108, 0.075), (x, -0.108, 0.175), (x, -0.092, 0.205)], 0.014, 0.03, 8).mat('plastic', '#17191a')
    for z in (0.035, 0.215):
        m += cyl(0.027, 0.034, 12, 0.006).rx(90).at(x, -0.074, z).mat('plastic', '#17191a')
    m += slab(x - 0.02, -0.086, 0.10, x + 0.02, -0.066, 0.15, 0.004).mat('steel')
    # A coiled cord.
    k = np.linspace(0, 1, 97)
    drop = [(x + 0.006 * math.sin(p * 100) + 0.045 * p, -0.080 + 0.006 * math.cos(p * 100) + 0.03 * p, 0.03 - 0.22 * math.sin(p * math.pi) - 0.02 * p) for p in k]
    m += pipe(drop, 0.0026, 0, 4).mat('plastic', '#17191a')
    m += decal('label:phone', w=0.09).at(0.045, -0.0712, 0.115)
    return m


@prop('lantern', solid=None)
def lantern(tint='#b08a2c'):
    """A battle lantern in its bracket: a square battery lamp anyone can grab when the lights go."""
    m = slab(-0.075, -0.012, 0.02, 0.075, 0, 0.24, 0.003).mat('steel_dark')
    m += box(0.13, 0.10, 0.15, 0.012).at(0, -0.062, 0.04).mat('paint_worn', tint).worn(0.8)
    m += cyl(0.050, 0.030, 18, 0.006).rx(90).at(0, -0.110, 0.115).mat('steel_dark')
    m += cyl(0.042, 0.004, 18, 0).rx(90).at(0, -0.139, 0.115).mat('plastic', '#c9cfca')
    m += pipe([(-0.045, -0.062, 0.19), (-0.045, -0.062, 0.235), (0.045, -0.062, 0.235), (0.045, -0.062, 0.19)], 0.007, 0.02, 7).mat('steel')
    m += slab(-0.07, -0.118, 0.045, 0.07, -0.112, 0.060, 0.001).mat('steel')
    return m


@prop('valve_station', solid=None)
def valve_station(w=0.7, n=3, seed=1, tint='#7b8482', wheel='#8a7a3a', up=1.0):
    """Risers with handwheels and a dial or two, clamped to the bulkhead; `up`: how far they climb
    above the wheels."""
    g = rng(seed)
    m = Mesh()
    for i in range(n):
        x = (i - (n - 1) / 2) * w / max(1, n - 1) * 0.8 if n > 1 else 0
        r = g.uniform(0.022, 0.034)
        z = 0.42 + 0.16 * ((i * 2) % 3) + g.uniform(-0.03, 0.03)
        m += cyl(r, 0.42 + up + 0.30, 10, 0).at(x, -0.07, -0.42).mat('paint_worn', tint)
        for zz in (z - 0.10, z + 0.10):
            m += cyl(r * 1.7, 0.016, 12, 0.002).at(x, -0.07, zz - 0.42).mat('paint_worn', tint)
        m += cyl(r * 1.35, 0.17, 10, 0.004).at(x, -0.07, z - 0.505).mat('steel_dark')
        m += valve(0.068, 5, wheel if i % 2 == 0 else '#676b56', 0.07).at(x, -0.07 - r, z - 0.42)
        if g.random() < 0.6:
            zz = z - 0.42 + 0.30
            m += pipe([(x, -0.07, zz - 0.05), (x, -0.13, zz - 0.05), (x, -0.13, zz)], 0.006, 0.02, 6).mat('brass')
            m += gauge(0.036, f'dial:{int(g.integers(1, 4))}').at(x, -0.125, zz + 0.03)
    for z in (-0.30, 0.52, 0.52 + up * 0.5):
        m += slab(-w / 2, -0.045, z, w / 2, 0, z + 0.035, 0.003).mat('steel_dark')
    return m


@prop('bulkhead_lamp', solid=None)
def bulkhead_lamp(light='#ffd9a4', night='', strength=9.0, power=2.6, group='always'):
    """A round lamp under glass and a wire cage: a sailor's bulkhead light. `night`: another colour
    after lights out."""
    m = cyl(0.105, 0.030, 20, 0.006).rx(90).mat('paint_worn', '#6b7573').worn(0.8)
    k = [(0.070, 0.0), (0.068, 0.030), (0.052, 0.056), (0.022, 0.070), (0.0, 0.072)]
    from kit.mesh import lathe

    m += lathe(k, 16, 80).rx(90).at(0, -0.030, 0).glow(light, strength, group)
    m += torus(0.078, 0.007, 20, 6).rx(90).at(0, -0.034, 0).mat('steel')
    for a in (0, 60, 120):
        p = [(-0.080, -0.030, 0), (-0.074, -0.068, 0), (-0.036, -0.106, 0), (0.036, -0.106, 0), (0.074, -0.068, 0), (0.080, -0.030, 0)]
        m += wire(p, 0.003).ry(a)
    w = 0.055
    on = lamp((0, -0.112, 0), (w, 0, 0), (0, 0, w), light, strength * power, {'day': 0, 'night': 1, 'always': 2}[group], way='front')
    return m, {'lamps': [on]}


@prop('stanchion', lit='atlas', density=20, solid=[[-0.11, -0.11, 0, 0.11, 0.11, 2.0]])
def stanchion(h=2.8, tint='#6b7573', kit='panel|phone', seed=1):
    """A steel column from the deck up into the beams: two flanges with a pierced web between them, and
    what the watch has bolted to it. `kit`: for its front and its back, a kind of junction box, phone,
    lamp or nothing."""
    a, t = 0.088, 0.012
    slot = lambda z: [(p, q + z) for p, q in rrect(0.072, 0.20, 0.034, 4)]
    m = web([(-a, 0), (a, 0), (a, h), (-a, h)], [slot(z) for z in (0.45, 0.85, 1.25, 1.65, 2.05, 2.40) if z < h - 0.3]).rz(90).mat('hull', tint).worn(0.8)
    for s in (-1, 1):
        m += slab(-a, s * a - t / 2, 0.0, a, s * a + t / 2, h, 0.003).mat('paint_worn', tint).worn(1.0)
        # Gussets up into the beam, and at the foot.
        for b in (-1, 1):
            m += extrude([(0, 0), (0.17, 0), (0, 0.17)] if b > 0 else [(0, 0), (0, 0.17), (-0.17, 0)], 0.010, 0.002).rx(-90).at(b * 0.004, s * 0.0 - 0.005, h - 0.02).mat('hull', tint)
        m += extrude([(0, 0), (0.10, 0), (0, 0.10)], 0.010, 0.002).rx(90).rz(90 * s).at(0.005 * s, s * (a + t / 2), 0.014).mat('hull', tint)
    m += slab(-0.17, -0.19, 0, 0.17, 0.19, 0.014, 0.004).mat('steel_dark')
    for x in (-0.135, 0.135):
        for y in (-0.155, 0.155):
            m += cyl(0.012, 0.013, 6, 0.002).at(x, y, 0.014).mat('steel')
    m += slab(-0.17, -0.17, h - 0.016, 0.17, 0.17, h, 0.003).mat('paint_worn', tint).worn(0.8)
    # A band of the deck's paint at eye height, scuffed by everyone who has walked into it.
    for s in (-1, 1):
        m += slab(-a - 0.001, s * a - t / 2 - 0.001, 0.02, a + 0.001, s * a + t / 2 + 0.001, 0.62, 0.002).mat('paint_worn', '#3b4043').worn(1.0)
    for i, k in enumerate(str(kit).split('|')):
        if k == 'phone':
            q = handset(seed=seed).at(0, 0, 1.38)
        elif k == 'lamp':
            q = lantern().at(0, 0, 1.55)
        elif k:
            q = junction(0.22, 0.32, 0.09, h - 0.14 - 1.66, 3, seed + i, tint, k).at(0, 0, 1.34)
        else:
            continue
        m += q.at(0, -a - t / 2, 0).rz(180 * i)
    return m
