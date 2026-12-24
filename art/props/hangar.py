"""The hangar: the boarding cutter, the airlock, suits, and what keeps them working."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, srgb, sweep, torus
from kit.parts import bar_handle, boots, cable, coil, crate, flange, front, gauge, grid, knob, led, loft, oval, rng, screwhead, stack, switches, valve
from kit.scene import Lamp, prop
from props.command import cheek, screen


def lamp(c, u, v, colour, strength, group=2, two=False):
    return Lamp(np.array(c, float), np.array(u, float), np.array(v, float), srgb(colour) * strength, group, two)


@prop('cutter', lit='atlas', density=15, solid=[[-4.6, -1.25, 0, 4.0, 1.25, 3.0]])
def cutter(tint='#c9ccc6', dark='#4a5358', accent='#c9642a', L=8.6):
    """The boarding cutter, nose to -X: a blunt armoured boat with a docking collar in its nose, a
    cockpit up top, two engine pods, and landing skids."""
    m = Mesh()
    z0 = 0.62

    def ring(x, w, h, zc, pw=4.0, chin=0.0):
        a = 2 * np.pi * np.arange(28) / 28
        c, s = np.cos(a), np.sin(a)
        e = 2 / pw
        y = w * np.sign(c) * np.abs(c) ** e
        z = h * np.sign(s) * np.abs(s) ** e
        z = np.where(z < 0, z * (1 - chin), z)
        return np.stack([np.full(28, x), y, zc + z], 1)

    hull = [ring(-4.1, 0.62, 0.62, 1.55, 5), ring(-3.95, 0.80, 0.80, 1.55, 5), ring(-3.2, 1.05, 0.98, 1.60, 4.5, 0.05), ring(-2.0, 1.18, 1.05, 1.66, 4.5, 0.05), ring(0.0, 1.20, 1.08, 1.70, 5, 0.05), ring(2.0, 1.18, 1.05, 1.70, 5, 0.05), ring(3.2, 1.02, 0.92, 1.72, 4.5), ring(3.7, 0.80, 0.72, 1.74, 4)]
    m += loft(hull, True, 38).mat('paint_worn', tint).worn(0.8)
    # Panel lines and a coloured band.
    for x, k in ((-2.6, 1.004), (-1.2, 1.004), (0.4, 1.004), (1.6, 1.004), (2.7, 1.004)):
        i = np.interp(x, [r[0, 0] for r in hull], range(len(hull)))
        a, b = int(i), min(int(i) + 1, len(hull) - 1)
        r = hull[a] * (1 - (i - a)) + hull[b] * (i - a)
        c = r.mean(0)
        q = [(r + [d, 0, 0] - c) * [1, k, k] + c for d in (-0.008, 0.008)]
        m += loft(q, False, 60).mat('steel_dark')
    i = 3
    for x0, x1 in ((-1.10, -0.55),):
        r0 = hull[3] * 0.55 + hull[4] * 0.45
        r1 = hull[3] * 0.275 + hull[4] * 0.725
        c0, c1 = r0.mean(0), r1.mean(0)
        m += loft([(r0 - c0) * [1, 1.005, 1.005] + c0, (r1 - c1) * [1, 1.005, 1.005] + c1], False, 40).mat('paint_worn', accent).worn(0.8)
    # Docking collar.
    m += lathe([(0.46, 0), (0.60, 0), (0.62, 0.03), (0.62, 0.30), (0.46, 0.30), (0.46, 0)], 32, 35).ry(-90).at(-4.08, 0, 1.55).mat('steel')
    m += torus(0.53, 0.035, 32, 8).ry(90).at(-4.39, 0, 1.55).mat('rubber_flat') + cyl(0.46, 0.05, 32, 0).ry(-90).at(-4.10, 0, 1.55).mat('paint_worn', dark)
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        m += box(0.10, 0.09, 0.16, 0.012).ry(0).rx(0).at(0, 0, 0.54).rx(math.degrees(a)).at(-4.30, 0, 1.55).mat('steel_dark')
    m += slab(-4.16, -0.14, 1.50, -4.14, 0.14, 1.60, 0).glow('#ff9a3c', 2.2, 'always')
    # Cockpit: a framed canopy.
    base = [ring(-3.05, 0.50, 0.10, 2.42, 4), ring(-2.75, 0.62, 0.34, 2.52, 4), ring(-2.0, 0.66, 0.50, 2.58, 4), ring(-1.0, 0.64, 0.46, 2.58, 4), ring(-0.35, 0.48, 0.18, 2.56, 4)]
    m += loft(base, True, 35).mat('paint_worn', tint).worn(0.8)
    for s in (-1, 1):
        for x0, x1, h0, h1 in ((-2.66, -2.08, 0.30, 0.40), (-2.00, -1.42, 0.40, 0.40), (-1.34, -0.90, 0.40, 0.34)):
            p = np.array([[x0, s * 0.690, 2.55], [x1, s * 0.690, 2.55], [x1, s * 0.650, 2.55 + h1], [x0, s * 0.650, 2.55 + h0]])
            q = Mesh(p, np.tile([0, s, 0.1], (4, 1)), p[:, [0, 2]], np.array([[0, 1, 2], [0, 2, 3]] if s < 0 else [[0, 2, 1], [0, 3, 2]]))
            m += q.mat('plastic', '#0e1a20')
            m += pipe([tuple(p[0]), tuple(p[1]), tuple(p[2]), tuple(p[3]), tuple(p[0])], 0.014, 0.02, 5).mat('steel_dark')
    p = np.array([[-3.02, -0.40, 2.52], [-3.02, 0.40, 2.52], [-2.72, 0.44, 2.88], [-2.72, -0.44, 2.88]])
    m += Mesh(p, np.tile([-0.8, 0, 0.6], (4, 1)), p[:, [1, 2]], np.array([[0, 2, 1], [0, 3, 2]])).at(-0.015, 0, 0.012).mat('plastic', '#0e1a20')
    # Side door with a step, handholds, warning stripes.
    for s in (-1, 1):
        q = extrude(rrect(0.92, 1.62, 0.12, 4), 0.05, 0.012).rx(90).mat('paint_worn', '#b9bdb7').worn(1) + slab(-0.30, -0.055, 0.25, 0.10, -0.045, 0.52, 0.004).mat('plastic', '#0e1a20') + bar_handle(0.22, 0.05, 0.012).at(0.25, -0.05, 0.0)
        q += sweep([(x, -0.012, z) for x, z in rrect(1.02, 1.72, 0.14, 4)] + [(0.51, -0.012, 0.72)], circle(0.018, 6), caps=False, angle=100).mat('rubber_flat')
        q = q.at(0.65, 0, 1.68)
        m += (q if s < 0 else q.rz(180).at(1.3, 0, 0)).at(0, s * 1.195, 0)
        m += slab(0.25, s * 1.32 - 0.14, 0.60, 1.05, s * 1.32 + 0.14, 0.63, 0.006).mat('plate')
        m += pipe([(0.02, s * 1.21, 1.2), (0.02, s * 1.30, 1.25), (0.02, s * 1.30, 2.0), (0.02, s * 1.21, 2.05)], 0.016, 0.04, 7).mat('steel')
        # Engine pods.
        pod = lathe([(0.0, 0), (0.26, 0.05), (0.36, 0.18), (0.40, 0.40), (0.40, 1.25), (0.34, 1.50), (0.27, 1.62), (0.25, 1.60), (0.0, 1.35)], 26, 35).ry(90)
        m += pod.at(2.05, s * 1.35, 2.25).mat('paint_worn', dark).worn(1) + lathe([(0.24, 0), (0.02, -0.12)], 22).ry(90).at(3.64, s * 1.35, 2.25).mat('steel_dark')
        m += torus(0.365, 0.02, 28, 6).ry(90).at(2.28, s * 1.35, 2.25).mat('paint_worn', accent) + slab(2.3, min(s * 0.95, s * 1.25), 2.10, 3.2, max(s * 0.95, s * 1.25), 2.36, 0.03, 2).mat('paint_worn', tint)
        for k in range(6):
            m += slab(2.60 + 0.12 * k, s * 1.752 - 0.004, 2.12, 2.66 + 0.12 * k, s * 1.752 + 0.004, 2.38, 0).mat('steel_dark')
        # Skids.
        m += pipe([(-2.9, s * 0.85, 0.16), (-2.65, s * 0.85, 0.05), (2.6, s * 0.85, 0.05), (2.8, s * 0.85, 0.12)], 0.055, 0.15, 10).mat('steel_dark')
        for x in (-2.0, 1.9):
            m += bar([(x, s * 0.85, 0.05), (x, s * 0.72, 0.80)], 0.14, 0.07).mat('paint_worn', dark).worn(1) + cyl(0.03, 0.60, 10).rx(-s * 12).at(x + 0.12, s * 0.80, 0.10).mat('steel')
        m += slab(-3.35, s * 1.0 - 0.02, 1.35, -3.15, s * 1.0 + 0.05, 1.50, 0.01).glow('#fff0d0', 5, 'day')
    m += decal('stencil:cutter', w=1.5).at(-2.1, -1.2235, 1.55)
    # Stern: nozzles and a hazard stripe.
    m += lathe([(0.30, 0), (0.38, 0.25), (0.34, 0.25), (0.05, 0.02)], 24).ry(90).at(3.68, 0, 1.72).mat('steel_dark')
    # Roof: hatch, antenna, tie-down eyes.
    m += cyl(0.34, 0.06, 24, 0.012).at(0.7, 0, 2.76).mat('paint_worn', dark) + valve(0.11, 4, '#b3352a', 0.05).rx(-90).at(0.7, 0, 2.81)
    m += pipe([(1.8, 0.4, 2.70), (1.9, 0.4, 3.25)], 0.008, 0, 5).mat('steel') + cyl(0.14, 0.05, 18, 0.015).at(1.5, -0.35, 2.76).mat('plastic', '#d9dcd4')
    # Umbilical at the port side to a point on the deck.
    m += pipe([(2.9, 0.85, 1.35), (3.3, 1.5, 1.0), (3.5, 1.9, 0.12), (3.7, 1.95, 0.05)], 0.045, 0.3, 8).mat('rubber_flat')
    return m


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
    q = extrude(rrect(1.36, 2.06, 0.30, 6), 0.09, 0.012).rx(90).mat('paint_worn', '#c9ccc8').worn(1)
    for z in (-0.72, -0.36, 0.72):
        q += slab(-0.56, -0.115, z - 0.03, 0.56, -0.08, z + 0.03, 0.008).mat('paint_worn', '#b3b8b4')
    q += torus(0.19, 0.03, 28, 8).rx(90).at(0, -0.09, 0.38).mat('steel') + cyl(0.18, 0.004, 26, 0).rx(90).at(0, -0.088, 0.38).mat('plastic', '#0b1418') + valve(0.24, 6, '#b3352a', 0.14).at(0, -0.09, -0.08)
    for s in (-1, 1):
        for z in (-0.75, -0.25, 0.25, 0.75):
            q += slab(s * 0.60 - 0.07, -0.14, z - 0.035, s * 0.60 + 0.07, -0.08, z + 0.035, 0.012).mat('steel')
    m += q.at(0, 0.10, zc)
    # Hazard edging, status lamps, control box.
    for k in range(10):
        for s in (-1, 1):
            m += slab(s * 0.93 - 0.05, -d / 2 - 0.002, 0.25 + 0.20 * k, s * 0.93 + 0.05, -d / 2 + 0.002, 0.35 + 0.20 * k, 0).mat('paint', '#d2a12a' if k % 2 else '#25282a')
    m += slab(-0.42, -d / 2 - 0.05, h - 0.21, 0.42, -d / 2, h - 0.07, 0.012).mat('plastic', '#1d1f21') + decal('sign:airlock', h=0.085).at(0, -d / 2 - 0.0515, h - 0.183)
    m += slab(0.82, -d / 2 - 0.10, 1.05, 1.08, -d / 2, 1.50, 0.012).mat('paint_worn', '#c99a2e').worn(1) + display('airlock', 0.20, 0.125, 1.5).at(0.95, -d / 2 - 0.1015, 1.34)
    for i, c in enumerate(('#59e38a', '#ff5a3c')):
        m += cyl(0.026, 0.02, 14, 0.004).rx(90).at(0.90 + 0.10 * i, -d / 2 - 0.10, 1.25).glow(c, 2.2 if i == 0 else 0.4, 'always')
    m += slab(0.86, -d / 2 - 0.14, 1.09, 1.04, -d / 2 - 0.10, 1.17, 0.008).mat('plastic', '#b3261e')
    m += slab(-0.36, -d / 2 - 0.002, h - 0.055, 0.36, -d / 2 + 0.01, h - 0.04, 0).glow('#59e38a', 3.5, 'always')
    return m, {'lamps': [lamp((0, -d / 2 - 0.03, h - 0.05), (0.36, 0, 0), (0, 0.0, -0.012), '#59e38a', 12, 2)]}


@prop('spacesuit', solid='box')
def spacesuit(tint='#d8d6cc', accent='#c9642a', visor='#c9a24a', seed=1, stand=1):
    """A vacuum suit hanging in its frame: ribbed joints, chest pack, gold visor."""
    m = Mesh()
    if stand:
        m += slab(-0.36, -0.20, 0, 0.36, 0.24, 0.04, 0.008).mat('steel_dark')
        for s in (-1, 1):
            m += pipe([(s * 0.33, 0.20, 0.04), (s * 0.33, 0.20, 1.98), (0, 0.20, 1.98)], 0.02, 0.1, 8).mat('paint_worn', '#c99a2e')
    body = [(0.78, 0.16, 0.125, 0, 0, 2.6), (0.92, 0.185, 0.14, 0, 0, 2.6), (1.02, 0.175, 0.135, 0, 0, 2.6), (1.20, 0.215, 0.15, 0, 0, 2.8), (1.38, 0.235, 0.15, 0, 0, 2.8), (1.47, 0.19, 0.13, 0, 0, 2.4), (1.52, 0.135, 0.125, 0, 0)]
    m += stack(body, 22).mat('canvas', tint)
    for z in (0.93, 0.965, 1.0):
        m += torus(0.18, 0.010, 24, 5).scale(1, 0.77, 1).at(0, 0, z).mat('canvas', tint)
    m += torus(0.145, 0.022, 26, 8).scale(1, 0.95, 1).at(0, 0, 1.525).mat('steel')
    # Helmet.
    m += sphere(0.165, 24).scale(1, 1.08, 1.06).at(0, 0, 1.68).mat('plastic', '#e9e8e0')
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
    m += boots('#8f9290', 0.20, 2).at(0, 0, 0.04)
    # Chest pack and hoses, backpack.
    m += box(0.24, 0.10, 0.19, 0.02, 2).at(0, -0.17, 1.12).mat('plastic', '#b9bdb7') + display('suit', 0.10, 0.0625, 1.4).at(-0.045, -0.2215, 1.21) + knob(0.016, 0.02).at(0.06, -0.22, 1.24) + knob(0.016, 0.02, 'plastic', '#b3261e').at(0.06, -0.22, 1.17) + led(-0.07, -0.2215, 1.16) + led(-0.05, -0.2215, 1.16)
    for s in (-1, 1):
        m += pipe([(s * 0.09, -0.19, 1.13), (s * 0.18, -0.20, 1.02), (s * 0.24, -0.05, 1.02), (s * 0.18, 0.15, 1.15)], 0.014, 0.05, 8).mat('rubber_flat')
    m += box(0.36, 0.17, 0.58, 0.04, 2).at(0, 0.20, 0.96).mat('plastic', '#cfd2cb')
    m += slab(-0.09, -0.158, 1.36, 0.09, -0.150, 1.41, 0).mat('paper', '#d8d6cc')
    return m


@prop('tool_cart', lit='atlas', density=22, solid='box')
def tool_cart(tint='#a8332a', seed=1):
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
        m += pipe([(0.02 * math.cos(a), 0.02 * math.sin(a), 0.75), (0.42 * math.cos(a), 0.42 * math.sin(a), 0.01)], 0.012, 0, 7).mat('paint_worn', '#c99a2e')
    m += pipe([(0, 0, 0.35), (0, 0, h)], 0.015, 0, 8).mat('steel') + pipe([(-0.24, 0, h), (0.24, 0, h)], 0.012, 0, 7).mat('steel')
    ls = []
    for s in (-1, 1):
        q = box(0.24, 0.10, 0.18, 0.012).at(0, 0.05, -0.09).mat('paint_worn', '#c99a2e').worn(1) + slab(-0.10, -0.002, -0.075, 0.10, 0.002, 0.075, 0).glow('#fff3dc', 9, 'always')
        m += q.rx(18).at(s * 0.17, -0.02, h + 0.09)
        ls.append(lamp((s * 0.17, -0.04, h + 0.09), (0.10, 0, 0), (0, -0.023, -0.07), '#fff3dc', 24, 2))
    m += cable([(0, 0.03, h), (0.05, 0.06, 0.6), (0.2, 0.3, 0.01), (0.7, 0.45, 0.008)], 0.007, '#c9772a')
    return m, {'lamps': ls}


@prop('crane_hook', solid=None)
def crane_hook(drop=1.6, w=4.0, z_top=0.0):
    """A travelling crane beam with a trolley and hook: z = the ceiling's height."""
    m = slab(-w / 2, -0.09, -0.30, w / 2, 0.09, -0.27, 0.004).mat('paint_worn', '#c99a2e').worn(1) + slab(-w / 2, -0.09, -0.06, w / 2, 0.09, -0.03, 0.004).mat('paint_worn', '#c99a2e').worn(1) + slab(-w / 2, -0.012, -0.28, w / 2, 0.012, -0.05, 0.002).mat('paint_worn', '#c99a2e').worn(1)
    x = w * 0.18
    m += box(0.42, 0.34, 0.24, 0.03, 2).at(x, 0, -0.56).mat('paint_worn', '#5a6266').worn(1)
    for s in (-1, 1):
        for k in (-1, 1):
            m += cyl(0.045, 0.03, 14, 0.005).rx(90).at(x + k * 0.14, s * 0.07 + 0.015, -0.225).mat('steel')
        m += pipe([(x + s * 0.04, 0, -0.55), (x + s * 0.04, 0, -0.60 - drop)], 0.006, 0, 5).mat('steel')
    z = -0.62 - drop
    m += box(0.16, 0.08, 0.16, 0.02).at(x, 0, z - 0.10).mat('paint_worn', '#c99a2e').worn(1)
    m += pipe([(x, 0, z - 0.09), (x, 0, z - 0.18), (x + 0.075, 0, z - 0.25), (x, 0, z - 0.33), (x - 0.075, 0, z - 0.25), (x - 0.065, 0, z - 0.20)], 0.019, 0.05, 9).mat('steel')
    return m


@prop('fuel_cart', solid='box')
def fuel_cart(tint='#c9a02a'):
    m = slab(-0.60, -0.34, 0.20, 0.60, 0.34, 0.28, 0.01).mat('paint_worn', '#4a4f4d').worn(1)
    m += lathe([(0, 0), (0.18, 0.02), (0.27, 0.10), (0.29, 0.18), (0.29, 0.80), (0.27, 0.88), (0.18, 0.96), (0, 0.98)], 24, 45).ry(90).at(-0.55, 0, 0.58).mat('paint_worn', tint).worn(0.8)
    for x in (-0.42, 0.42):
        for s in (-1, 1):
            m += cyl(0.13, 0.07, 18, 0.016).rx(90).at(x, s * 0.34 + 0.035, 0.13).mat('rubber_flat')
    m += pipe([(0.60, -0.26, 0.26), (0.72, -0.26, 1.0), (0.72, 0.26, 1.0), (0.60, 0.26, 0.26)], 0.017, 0.07, 8).mat('steel')
    m += decal('label:flammable', w=0.2).at(-0.1, -0.2915, 0.50) + coil(0.16, 0.018, 4, '#1c1e20', 'rubber_flat', 1).at(0.38, 0, 0.88).scale(1) + gauge(0.05).rz(90).at(0.44, 0, 0.62)
    return m


@prop('chocks', solid=None)
def chocks(tint='#c9a02a'):
    m = Mesh()
    for y in (-0.16, 0.16):
        m += extrude([(-0.10, 0), (0.12, 0), (-0.06, 0.12), (-0.10, 0.12)], 0.18, 0.008).rx(90).at(0, y + 0.09, 0).mat('rubber', tint)
    return m + pipe([(0, -0.16, 0.06), (0.04, 0, 0.01), (0, 0.16, 0.06)], 0.006, 0.05, 5).mat('canvas', '#d8d4c8')
