"""What stands and hangs in the passages: the lit signs by the doors, boots outside the bunk rooms,
laundry waiting to be collected, and somebody's repair job."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, cushion, cyl, extrude, lathe, pipe, plane, rrect, sheet, slab, sphere, torus
from kit.parts import CLOTHES, boots, bottle, cable, grid, led, loft, oval, rng, switches, wobble
from kit.scene import prop


@prop('place_sign', solid=None)
def place_sign(place='bridge', w=0.50, wall=-1):
    """A lit sign with a room's symbol, seen from both sides, on an arm from the wall at its left
    (-1) or right (1) hand. Its bottom is at Z = 0."""
    h = w * 0.625
    m = slab(-w / 2 - 0.014, -0.026, -0.014, w / 2 + 0.014, 0.026, h + 0.014, 0.010, 2).mat('steel_dark')
    for a in (0, 180):
        m += display(f'place:{place}', w, h, 1.15).at(0, -0.0295, 0).rz(a)  # clear of the case, or the two flicker from afar
    m += slab(-w / 2 - 0.05, -0.012, h + 0.014, w / 2 - 0.02, 0.012, h + 0.034, 0.003).mat('steel') if wall < 0 else slab(-w / 2 + 0.02, -0.012, h + 0.014, w / 2 + 0.05, 0.012, h + 0.034, 0.003).mat('steel')
    return m


@prop('boot_rack', lit='atlas', density=20)
def boot_rack(n=5, seed=1, mixed=0.3):
    """Boots off, in a row: a low rack outside a bunk room."""
    g = rng(seed)
    n = int(n)
    w = 0.30 * n + 0.06
    m = Mesh()
    for s in (-1, 1):
        x = s * (w / 2 - 0.012)
        m += slab(x - 0.012, -0.16, 0, x + 0.012, 0.16, 0.40, 0.003).mat('paint_worn', '#6f7679')
    for z, tilt in ((0.09, 7), (0.34, 7)):
        for y in (-0.10, 0.0, 0.10):
            m += pipe([(-w / 2 + 0.02, y, z + (y + 0.1) * 0.12), (w / 2 - 0.02, y, z + (y + 0.1) * 0.12)], 0.008, 0, 6).mat('steel')
        for i in range(n):
            r = g.random()
            if r < 0.14:
                continue
            tint = '#1f1d1b' if g.random() > mixed else ['#8a8f92', '#c9c3b4', '#4c5b6b', '#8f3b32'][int(g.integers(4))]
            q = boots(tint, 0.24, int(g.integers(99)))
            if tint != '#1f1d1b':  # shoes
                q.t = q.t[q.p[q.t][:, :, 2].max(1) < 0.128]
            m += q.scale(0.92).rx(-6).rz(g.uniform(-7, 7)).at(-w / 2 + 0.18 + 0.30 * i, 0.03, z + 0.012)
    return m


@prop('sack', solid='box')
def sack(tint='#d8d4c8', seed=1, h=0.62, mark='stencil:cns'):
    """A stuffed laundry bag, tied at the neck and slumped a little."""
    g = rng(seed)
    lean = g.uniform(-0.05, 0.05, 2)
    rings = []
    for f, r in ((0.0, 0.17), (0.04, 0.215), (0.22, 0.245), (0.45, 0.235), (0.66, 0.19), (0.78, 0.11), (0.84, 0.045), (0.90, 0.060), (1.0, 0.085)):
        q = oval(r, r * 0.92, 20, 2.2)
        q[:, 2] = f * h
        q[:, 0] += lean[0] * f * 1.6
        q[:, 1] += lean[1] * f * 1.6
        rings.append(q)
    m = wobble(loft(rings, True, 80), seed, 0.013, 11).mat('canvas', tint)
    x, y = lean * 0.84 * 1.6
    m += torus(0.047, 0.006, 16, 5).at(x, y, h * 0.84).mat('canvas', '#6d6048')
    m += pipe([(x + 0.047, y - 0.01, h * 0.84), (x + 0.12, y - 0.05, h * 0.70), (x + 0.13, y - 0.08, h * 0.55)], 0.005, 0.05, 5).mat('canvas', '#6d6048')
    if mark:
        m += decal(mark, w=0.20, tint='#4a5560').at(lean[0] * 0.5, -0.243 + lean[1] * 0.5, h * 0.27)
    m.p[:, 2] = np.maximum(m.p[:, 2], 0.0)
    return m


@prop('barrier', solid='box')
def barrier(w=1.1, note='label:handsoff'):
    """A folding work barrier: striped boards on two feet."""
    m = Mesh()
    for s in (-1, 1):
        x = s * (w / 2 - 0.10)
        for k in (-1, 1):
            m += slab(x - 0.016, -0.012, 0, x + 0.016, 0.012, 0.95, 0.003).rx(k * 11).at(0, k * -0.185, 0).mat('steel').worn(0.6)
    for z in (0.46, 0.72):
        for k in (-1, 1):
            y = -k * (0.185 - z * math.tan(math.radians(11)) + 0.012)
            b = slab(-w / 2, -0.010, 0, w / 2, 0.010, 0.17, 0.003).mat('paint_worn', '#e9e4d6').worn(0.6)
            n = round(w / 0.2)
            for i in range(n):
                a = -w / 2 + w * (i + 0.25) / n
                f = extrude([(a, 0.0), (a + 0.09, 0.0), (a + 0.05, 0.17), (a - 0.04, 0.17)], 0.0012, 0).rx(90).at(0, -0.0102 + 0.0006, 0).mat('paint', '#d9662a')
                b += f
            m += b.rz(0 if k > 0 else 180).at(0, y, z)
    m += decal(note, h=0.13).at(0, -0.143, 0.485) if note else Mesh()
    m += cyl(0.045, 0.055, 14, 0.006).at(w / 2 - 0.10, 0, 0.955).mat('steel_dark') + sphere(0.040, 12).at(w / 2 - 0.10, 0, 1.02).glow('#ffae3a', 2.6, 'always')
    return m


@prop('open_hatch', solid=None, lit='atlas', density=22, spots=[{'x': 0.0, 'y': -0.62, 'z': -0.95, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def open_hatch(w=0.86, h=0.78, seed=1):
    """A wall hatch with its cover off: what is behind the panels. Its bottom is at Z = 0; the cover
    leans on the wall beside it (at Z = -0.95, the deck)."""
    g = rng(seed)
    d = 0.085
    m = slab(-w / 2, -0.012, 0, w / 2, -0.008, h, 0).mat('steel_dark', '#5a6063')
    for a in (slab(-w / 2 - 0.05, -d, -0.05, w / 2 + 0.05, 0, 0.0, 0.006), slab(-w / 2 - 0.05, -d, h, w / 2 + 0.05, 0, h + 0.05, 0.006), slab(-w / 2 - 0.05, -d, 0, -w / 2, 0, h, 0.006), slab(w / 2, -d, 0, w / 2 + 0.05, 0, h, 0.006)):
        m += a.mat('paint_worn', '#c08a2c').worn(0.9)
    # Pipes across the back, junctions, breakers and a good deal of cable.
    for z, r, c in ((h * 0.18, 0.026, '#c4c8c4'), (h * 0.30, 0.018, '#3f8794')):
        m += pipe([(-w / 2, -0.040, z), (w / 2, -0.040, z)], r, 0, 10).mat('paint', c)
        for x in (-w * 0.28, w * 0.31):
            m += cyl(r + 0.008, 0.03, 12, 0.002).ry(90).at(x, -0.040, z).mat('steel')
    m += slab(-w * 0.44, -0.062, h * 0.46, -w * 0.12, -0.012, h * 0.90, 0.005).mat('paint', '#3a3f42')
    m += switches(4, 3, w * 0.26, h * 0.26, seed, 0.6).at(-w * 0.28, -0.0635, h * 0.58)
    m += slab(w * 0.02, -0.050, h * 0.52, w * 0.22, -0.012, h * 0.86, 0.005).mat('plastic', '#d8d4c8')
    for i in range(4):
        m += led(w * 0.05 + i * 0.045, -0.0508, h * 0.80, ['#59e38a', '#ffb040', '#ff5a3c', '#59e38a'][i])
    for i in range(11):
        a, b = g.uniform(-w * 0.40, w * 0.42), g.uniform(-w * 0.35, w * 0.44)
        z0, z1 = (h - 0.01, 0.01) if g.random() < 0.55 else (g.uniform(0.5, 0.85) * h, g.uniform(0.0, 0.25) * h)
        y = -g.uniform(0.045, 0.072)
        m += cable([(a, y, z0), (a + g.uniform(-0.05, 0.05), y - 0.008, h * 0.6), (b, y - 0.004, h * 0.35), (b, y, z1)], g.uniform(0.004, 0.0075), ['#1c1e20', '#8f2f26', '#c9a23a', '#2f5f86', '#d8d4c8'][int(g.integers(5))], 0.08)
    # Two that hang out, with bare ends.
    for x, l in ((w * 0.30, 0.30), (w * 0.36, 0.22)):
        m += cable([(x, -0.05, h * 0.62), (x + 0.02, -0.13, h * 0.55), (x + 0.01, -0.15, h * 0.55 - l)], 0.0055, '#8f2f26' if l > 0.25 else '#1c1e20', 0.08)
        m += cyl(0.002, 0.02, 5, 0).at(x + 0.01, -0.15, h * 0.55 - l - 0.018).mat('brass')
    m += slab(-w / 2 + 0.03, -0.060, h - 0.035, -w / 2 + 0.33, -0.030, h - 0.012, 0.004).glow('#fff0d0', 2.6, 'always')
    # The cover, leaning on the wall, and its screws in a tin lid.
    c = slab(-w / 2, -0.012, 0, w / 2, 0.012, h, 0.010).mat('paint_worn', '#a8a488').worn(0.6)
    for x in (-1, 1):
        for z in (0.05, h - 0.05):
            c += cyl(0.010, 0.002, 10, 0).rx(90).at(x * (w / 2 - 0.05), -0.012, z).mat('steel_dark')
    c += decal('stripe:hazard', w=w * 0.8, h=0.05).at(0, -0.0135, h * 0.82)
    m += c.rx(-8).at(-w - 0.10, -0.125, -0.95)
    m += lathe([(0, 0), (0.05, 0), (0.055, 0.012), (0.052, 0.012), (0.048, 0.003), (0, 0.003)], 18).mat('steel').at(-0.36, -0.20, -0.95)
    for i in range(6):
        m += cyl(0.005, 0.007, 6, 0).at(-0.36 + g.uniform(-0.03, 0.03), -0.20 + g.uniform(-0.03, 0.03), -0.947).mat('brass')
    return m, {'lamps': [_lamp((-w / 2 + 0.18, -0.045, h - 0.04), (0.14, 0, 0), (0, 0.012, 0), '#fff0d0', 6.0)]}


def _lamp(c, u, v, colour, strength, group=2):
    from kit.mesh import srgb
    from kit.scene import Lamp

    return Lamp(np.array(c, float), np.array(u, float), np.array(v, float), srgb(colour) * strength, group)


@prop('wet_floor', solid='box')
def wet_floor():
    """A yellow A-board that says to mind the floor."""
    m = Mesh()
    for k in (-1, 1):
        q = extrude([(-0.145, 0), (0.145, 0), (0.105, 0.60), (-0.105, 0.60)], 0.010, 0.003).rx(90).at(0, 0.005, 0).mat('plastic', '#e0b32a')
        q += extrude([(0, 0.24), (0.075, 0.37), (-0.075, 0.37)][::-1], 0.001, 0).rx(90).at(0, -0.0052, 0.0).mat('plastic', '#1d1f21')
        q += slab(-0.075, -0.0060, 0.17, 0.075, -0.0050, 0.19, 0).mat('plastic', '#1d1f21') + slab(-0.055, -0.0060, 0.135, 0.055, -0.0050, 0.15, 0).mat('plastic', '#1d1f21')
        m += q.rx(-13).at(0, -0.145, 0).rz(0 if k < 0 else 180)
    m += slab(-0.08, -0.016, 0.578, 0.08, 0.016, 0.60, 0.006).mat('plastic', '#1d1f21')
    return m


@prop('banner', solid=None)
def banner(pic='flag', w=1.3, rod='#8a6a3a'):
    """Cloth hung from a rod on the wall: a flag, the ship's pennant. Its bottom is at Z = 0."""
    d = decal(pic, w=w)
    if not len(d.p):
        return Mesh()
    h = float(np.ptp(d.p[:, 2]))
    u0, u1, v0, v1 = d.uv[:, 0].min(), d.uv[:, 0].max(), d.uv[:, 1].min(), d.uv[:, 1].max()
    fold = lambda u, v: -0.022 - 0.010 * np.sin(u * 17 + 0.8) * (1 - 0.7 * v)
    m = grid(lambda u, v: ((u - 0.5) * w, fold(u, v), v * h), 34, 6, both=False)
    a, b = m.p[:, 0] / w + 0.5, m.p[:, 2] / h
    flip = d.uv[np.argmax(d.p[:, 2]), 1] < d.uv[np.argmin(d.p[:, 2]), 1]
    m = m.mat('decal')
    m.uv = np.stack([u0 + (u1 - u0) * a, (v1 - (v1 - v0) * b) if flip else (v0 + (v1 - v0) * b)], 1)
    m += cyl(0.013, w + 0.12, 12, 0.003).ry(90).at(-w / 2 - 0.06, -0.026, h + 0.006).mat('wood', rod)
    for s in (-1, 1):
        m += sphere(0.021, 10).at(s * (w / 2 + 0.065), -0.026, h + 0.006).mat('brass')
        m += slab(s * w * 0.42 - 0.012, -0.040, h - 0.012, s * w * 0.42 + 0.012, 0, h + 0.024, 0.003).mat('brass')
    return m


@prop('helmets', solid=None)
def helmets(n=4, tint='#d9d4c2', seed=1, lamp=1):
    """Hard hats on a rail, each on its own peg. Put it at z = 1.55."""
    from kit.scene import build_prop

    g = rng(seed)
    n = int(n)
    w = 0.32 * n
    m = slab(-w / 2, -0.02, -0.04, w / 2, 0, 0.04, 0.005).mat('steel').worn(0.6)
    cs = tint.split('|')
    for i in range(n):
        x = -w / 2 + 0.16 + 0.32 * i
        m += pipe([(x, -0.018, 0.0), (x, -0.13, 0.02), (x, -0.14, 0.05)], 0.007, 0.02, 6).mat('steel')
        if g.random() < 0.85:
            q = build_prop('helmet', tint=cs[i % len(cs)]).mesh.copy()
            if lamp:
                q += slab(-0.028, -0.158, 0.075, 0.028, -0.125, 0.115, 0.006).mat('plastic', '#1d1f21') + cyl(0.016, 0.004, 12, 0).rx(90).at(0, -0.158, 0.095).mat('glass')
            m += q.rx(24).at(x, -0.150, -0.02)
    return m
