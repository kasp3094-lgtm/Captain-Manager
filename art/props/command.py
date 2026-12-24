"""The bridge, combat centre, comms and control rooms: chairs, consoles, tables and displays."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, soft, sphere, srgb, sweep, torus
from kit.parts import (bar_handle, cable, coat, front, gauge, grid, keyboard, knob, led, loft, monitor, oval, rng, screwhead, stack, switches, upright_handle, valve, wobble)
from kit.scene import Lamp, prop


def lamp(c, u, v, colour, strength, group=2, two=False):
    return Lamp(np.array(c, float), np.array(u, float), np.array(v, float), srgb(colour) * strength, group, two)


def cheek(outline, t, bevel=0.008):
    """A side panel: an outline in (y, z) given `t` thickness in x, centred on x = 0."""
    q = extrude(outline, t, bevel)
    p, n = q.p.copy(), q.n.copy()
    q.p = np.stack([p[:, 2] - t / 2, p[:, 0], p[:, 1]], 1)
    q.n = np.stack([n[:, 2], n[:, 0], n[:, 1]], 1)
    return q


def screen(pic, w, h=None, strength=1.4, tint='#17191b', bezel=0.016):
    """A display panel standing on Z = 0, facing -Y, centred."""
    h = h or w * 0.625
    m = extrude(rrect(w + 2 * bezel, h + 2 * bezel, 0.012, 3), 0.024, 0.004).rx(90).at(0, 0.012, h / 2 + bezel).mat('plastic', tint)
    return m + display(pic, w, h, strength).at(0, -0.0135, bezel)


@prop('captains_chair', solid=[[-0.45, -0.45, 0, 0.45, 0.45, 1.3]], spots=[{'x': 0.0, 'y': -0.06, 'pose': 'sit', 'seat': 0.56}])
def captains_chair(pad='#5a3a28', shell='#3c444a', accent='#d9a13b'):
    """The captain's chair: walnut leather on a steel shell, a screen on one arm, a worn grip on the
    other, on a low turning base."""
    m = lathe([(0, 0), (0.43, 0), (0.43, 0.02), (0.40, 0.045), (0.17, 0.065), (0.13, 0.09), (0.12, 0.34), (0.20, 0.38), (0, 0.38)], 32, 40).mat('steel')
    m += torus(0.385, 0.006, 36, 5).at(0, 0, 0.049).glow(accent, 1.2, 'always')
    m += slab(-0.30, -0.27, 0.37, 0.30, 0.26, 0.42, 0.02).mat('paint', shell).worn(0.7)
    # Seat: a broad cushion with side bolsters and stitched channels.
    m += cushion(0.52, 0.54, 0.13, 0.26, 10, 0.25).at(0, -0.01, 0.415).mat('leather', pad)
    for s in (-1, 1):
        m += cushion(0.10, 0.52, 0.17, 0.5, 8, 0.3).at(s * 0.265, -0.01, 0.42).mat('leather', pad)
    # Back shell, wrapped, with a tall padded back, lumbar roll and headrest.
    back = Mesh()

    def shell_f(u, v):
        a = (u - 0.5) * 2.0
        w = 0.33 + 0.02 * np.sin(v * np.pi) - 0.10 * np.clip(v - 0.72, 0, 1) / 0.28
        return w * np.sin(a) / math.sin(1.0), 0.10 - 0.16 * (1 - np.cos(a)) + 0.02 * np.sin(v * 3), 0.92 * v

    back += grid(shell_f, 14, 8, thick=0.022).mat('paint', shell).worn(0.7)
    def quilt(u, v):  # the back of the back: a quilted panel, channel under channel
        x, y, z = shell_f(0.82 - 0.64 * u, 0.10 + 0.66 * v)
        edge = np.minimum(1, 7 * np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)))
        return x, y + 0.012 + (0.016 + 0.011 * np.sqrt(np.abs(np.sin(np.pi * 6 * v)))) * edge, z

    back += grid(quilt, 14, 36, both=False).mat('leather', pad)
    back += cyl(0.066, 0.012, 28, 0.003).rx(-90).at(0, 0.154, 0.52).mat('brass')
    back += decal('sign:crest', h=0.118).rz(180).at(0, 0.1672, 0.461)
    back += cushion(0.46, 0.26, 0.11, 0.35, 9, 0.2).rx(90).at(0, 0.075, 0.13).mat('leather', pad)
    back += cushion(0.46, 0.40, 0.09, 0.3, 9, 0.12).rx(90).at(0, 0.075, 0.46).mat('leather', pad)
    for z in (0.31, 0.40, 0.49, 0.58):
        back += slab(-0.19, -0.0185, z - 0.002, 0.19, -0.013, z + 0.002, 0).mat('leather', '#2c1b12').thin()
    back += cushion(0.30, 0.17, 0.09, 0.5, 8, 0.3).rx(90).at(0, 0.08, 0.80).mat('leather', pad)
    for s in (-1, 1):
        back += pipe([(s * 0.07, 0.07, 0.70), (s * 0.07, 0.07, 0.80)], 0.008, 0, 6).mat('steel')
    m += back.rx(-9).at(0, 0.23, 0.47)
    # Arms: padded, one with a screen and thumb rest, one with switches under a flip guard.
    for s in (-1, 1):
        m += slab(s * 0.375 - 0.055, -0.30, 0.655, s * 0.375 + 0.055, 0.24, 0.70, 0.018, 2).mat('paint', shell).worn(0.9)
        m += cushion(0.10, 0.27, 0.035, 0.4, 7, 0.3).at(s * 0.375, 0.10, 0.697).mat('leather', pad)
        m += bar([(s * 0.29, 0.10, 0.40), (s * 0.375, 0.10, 0.42), (s * 0.375, 0.12, 0.66)], 0.10, 0.03, 0.05).mat('paint', shell).worn(0.5)
    q = screen('nav', 0.19, 0.12, 1.4).rx(-52).at(0.375, -0.225, 0.705)
    m += q
    m += pipe([(0.375, -0.16, 0.69), (0.375, -0.13, 0.75)], 0.01, 0, 6).mat('steel_dark')
    for i in range(6):
        x, y = -0.40 + 0.05 * (i % 2), -0.26 + 0.045 * (i // 2)
        m += slab(x - 0.014, y - 0.014, 0.70, x + 0.014, y + 0.014, 0.707, 0.002).mat('plastic', ['#d9d6cc', accent, '#5f666b'][i % 3]) if i != 3 else slab(x - 0.014, y - 0.014, 0.70, x + 0.014, y + 0.014, 0.706, 0).glow('#ff5a3c', 1.6, 'always')
    # Foot rest.
    m += bar([(-0.17, -0.24, 0.36), (-0.17, -0.44, 0.14)], 0.03, 0.012).mat('steel') + bar([(0.17, -0.24, 0.36), (0.17, -0.44, 0.14)], 0.03, 0.012).mat('steel')
    m += slab(-0.21, -0.54, 0.115, 0.21, -0.36, 0.135, 0.006).mat('plate')
    return m


@prop('helm', solid=[[-1.35, -0.75, 0, 1.35, 0.45, 1.1]], lit='atlas', density=22, spots=[{'x': -0.62, 'y': -0.92, 'turn': 180, 'pose': 'type', 'seat': 0.48}, {'x': 0.62, 'y': -0.92, 'turn': 180, 'pose': 'type', 'seat': 0.48}])
def helm(body='#66727a', accent='#d9a13b'):
    """The two-place helm and navigation console, curved round its crew, low enough to see over."""
    m = Mesh()
    n = 14
    R = 2.1
    # Everything follows an arc; f(t) gives a frame along it.
    ang = lambda t: math.radians(-36 + 72 * t)

    def ring(r, z):
        return [np.array([r * math.sin(ang(i / n)), r * math.cos(ang(i / n)) - R + 0.15, z]) for i in range(n + 1)]

    def band(a, b, mat, tint, wear=0.0):
        """A strip between two arcs given as (radius, height), facing whichever way a->b turns left."""
        A, B = ring(*a), ring(*b)
        p = np.array(A + B)
        L = np.r_[0, np.cumsum([np.linalg.norm(A[i + 1] - A[i]) for i in range(n)])]
        w = math.hypot(a[0] - b[0], a[1] - b[1])
        uv = np.r_[np.c_[L, np.zeros(n + 1)], np.c_[L, np.full(n + 1, w)]]
        t = [q for i in range(n) for q in ((i, i + 1, n + 2 + i), (i, n + 2 + i, n + 1 + i))]
        return Mesh(p, None, uv, np.array(t)).smooth(30).mat(mat, tint)

    # Section, from the crew's side round to the back: desk, sloped panel, hood, back, kick.
    pts = [(R - 0.62, 0.70), (R - 0.62, 0.745), (R - 0.60, 0.758), (R - 0.16, 0.80), (R + 0.02, 1.02), (R + 0.05, 1.035), (R + 0.25, 1.01), (R + 0.27, 0.99), (R + 0.30, 0.06)]
    mats = [('steel', '#ffffff'), ('steel', '#ffffff'), ('laminate', '#3b4145'), ('paint', '#3b4145'), ('steel', '#ffffff'), ('paint', body), ('paint', body), ('paint', body)]
    for a, b, (mm, tt) in zip(pts, pts[1:], mats):
        m += band(a, b, mm, tt)
    m += band((R - 0.10, 0.06), (R - 0.62 + 0.3, 0.70), 'steel_dark', '#ffffff')
    m += band((R - 0.32, 0.70), (R - 0.62, 0.70), 'steel_dark', '#ffffff')
    m += band((R + 0.301, 0.20), (R + 0.301, 0.215), 'glow', '#ffffff').glow(accent, 1.4, 'always')
    # End cheeks.
    side = [(-0.63, 0.69), (-0.63, 0.77), (-0.15, 0.82), (0.03, 1.05), (0.26, 1.03), (0.31, 0.98), (0.31, 0.0), (-0.12, 0.0), (-0.30, 0.66)]
    for t, s in ((0, -1), (1, 1)):
        a = ang(t)
        q = cheek([(y, z) for y, z in side], 0.05).mat('paint', body).worn(0.8)
        m += q.at(s * 0.02, R, 0).rz(-math.degrees(a)).at(0, -R + 0.15, 0)

    def on(t, r, z, mesh, tilt=0):
        """Sets something on the console: t along it, facing the crew."""
        return mesh.rx(tilt).at(0, r, z).rz(-math.degrees(ang(t))).at(0, -R + 0.15, 0)

    slope = -math.degrees(math.atan2(0.18, 0.22))
    for t, pic in ((0.10, 'status'), (0.27, 'nav'), (0.44, 'tactical'), (0.59, 'engines'), (0.76, 'nav2'), (0.92, 'scope')):
        q = screen(pic, 0.36, 0.225, 1.5)
        m += on(t, R - 0.150, 0.806, q, slope)
    for t in (0.22, 0.78):
        m += on(t, R - 0.44, 0.776, keyboard(0.40, 0.13).rx(0), 5)
        q = cyl(0.045, 0.012, 18, 0.004).mat('plastic', '#25282a') + sphere(0.022, 12).at(0, 0, 0.012).mat('plastic', accent)
        m += on(t + 0.105, R - 0.44, 0.774, q, 5)
    # The helm's hand controls: a yoke and two throttles.
    yoke = stack([(0, 0.05, 0.05), (0.02, 0.045, 0.045), (0.05, 0.02, 0.02), (0.16, 0.017, 0.017)], 12).mat('plastic', '#1d1f21')
    yoke += pipe([(-0.10, -0.02, 0.23), (-0.09, 0, 0.17), (0.09, 0, 0.17), (0.10, -0.02, 0.23)], 0.014, 0.03, 8).mat('rubber_flat')
    yoke += sphere(0.012, 8).at(-0.10, -0.022, 0.24).mat('plastic', '#b3261e') + sphere(0.012, 8).at(0.10, -0.022, 0.24).mat('plastic', '#d9d6cc')
    m += on(0.36, R - 0.42, 0.775, yoke, 14)
    q = slab(-0.09, -0.11, 0, 0.09, 0.11, 0.03, 0.008).mat('steel_dark')
    for x, a in ((-0.045, 24), (0.045, 10)):
        q += slab(x - 0.006, -0.085, 0.03, x + 0.006, 0.085, 0.032, 0).mat('plastic', '#0f1011')
        q += (pipe([(0, 0, 0), (0, 0, 0.11)], 0.006, 0, 6).mat('steel') + box(0.055, 0.03, 0.035, 0.008).at(0, 0, 0.10).mat('plastic', accent if x < 0 else '#d9d6cc')).rx(a).at(x, 0, 0.02)
    m += on(0.50, R - 0.42, 0.778, q, 5)
    for t, seed in ((0.02, 3), (0.62, 5), (0.985, 7)):
        m += on(t, R - 0.42, 0.782, switches(4, 5, 0.12, 0.16, seed, 0.3).rx(-90).at(0, -0.08, 0), 5)
    # A mug's place, a grab rail along the top, and a brass plate.
    rail = [p + [0, 0, 0] for p in ring(R + 0.10, 1.095)]
    m += pipe([tuple(p) for p in rail], 0.013, 0, 8).mat('brass')
    for i in range(0, n + 1, 2):
        a, b = ring(R + 0.10, 1.03)[i], rail[i]
        m += pipe([tuple(a), tuple(b)], 0.008, 0, 6).mat('brass')
    spots = []
    for t in (0.22, 0.78):
        a = ang(t)
        r = R - 0.98
        spots.append({'x': r * math.sin(a), 'y': r * math.cos(a) - R + 0.15, 'turn': 180 - math.degrees(a), 'pose': 'type', 'seat': 0.48})
    return m, {'spots': spots, 'solid': [[-1.55, -0.55, 0, -0.75, 0.30, 1.1], [0.75, -0.55, 0, 1.55, 0.30, 1.1], [-0.9, -0.42, 0, 0.9, 0.46, 1.1]]}


@prop('holotable', solid=[[-1.05, -1.05, 0, 1.05, 1.05, 0.95]], lit='atlas', density=22,
      spots=[{'x': x, 'y': y, 'turn': t, 'pose': 'lean'} for x, y, t in ((0, -1.32, 180), (0, 1.32, 0), (-1.32, 0, 90), (1.32, 0, -90))])
def holotable(R=0.95, body='#59646c', colour='#6fd0ff', model=1):
    """The combat centre's round plotting table with a world of light above it."""
    m = lathe([(0, 0), (R * 0.62, 0), (R * 0.62, 0.05), (R * 0.50, 0.12), (R * 0.46, 0.55), (R * 0.72, 0.74), (R * 0.95, 0.78), (R, 0.80), (R + 0.03, 0.83), (R + 0.03, 0.885), (R, 0.905), (R * 0.90, 0.905), (R * 0.885, 0.885), (0, 0.885)], 40, 30).mat('paint', body).worn(0.6)
    m += lathe([(0.02, 0.887), (R * 0.88, 0.887)], 40).mat('plastic', '#0c1418')
    m += torus(R * 0.885, 0.006, 48, 5).at(0, 0, 0.890).glow(colour, 3.0, 'always')
    m += torus(R + 0.055, 0.014, 40, 6).at(0, 0, 0.86).mat('steel')
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        m += pipe([(R * math.cos(a), R * math.sin(a), 0.84), ((R + 0.055) * math.cos(a), (R + 0.055) * math.sin(a), 0.86)], 0.008, 0, 5).mat('steel')
    for i in range(4):
        q = slab(-0.20, -0.012, 0, 0.20, 0.0, 0.10, 0.004).mat('plastic', '#25282a') + switches(8, 2, 0.34, 0.075, i + 3, 0.35).at(0, -0.012, 0.012)
        m += q.rx(-62).at(0, -R - 0.012, 0.852).rz(45 + 90 * i)
        m += slab(-0.16, -R * 0.62, 0.02, 0.16, -R * 0.60, 0.05, 0).rz(90 * i).glow(colour, 0.8, 'always')
    # Grid lines printed in the glass.
    for r in (0.25, 0.5, 0.75):
        m += torus(R * r, 0.0014, 40, 3).at(0, 0, 0.8885).glow(colour, 1.6, 'always')
    for i in range(12):
        a = math.pi * i / 6
        m += slab(R * 0.10, -0.0009, 0.8882, R * 0.87, 0.0009, 0.8890, 0).rz(math.degrees(a)).glow(colour, 0.9, 'always')
    if model:
        # A planet with rings of track, our ship and two contacts.
        g = rng(4)
        c = np.array([0.12, 0.10, 1.32])
        for i in range(7):
            th = math.pi * (i + 1) / 8
            m += torus(0.21 * math.sin(th), 0.0022, 28, 3).at(c[0], c[1], c[2] + 0.21 * math.cos(th)).glow(colour, 1.5, 'always')
        for i in range(6):
            m += torus(0.21, 0.0022, 32, 3).rx(90).rz(30 * i).at(*c).glow(colour, 1.5, 'always')
        for r, tilt, col in ((0.40, 14, colour), (0.52, -9, '#ffc46a')):
            m += torus(r, 0.0026, 48, 3).rx(tilt).at(*c).glow(col, 2.2, 'always')
        ship = loft([np.c_[np.full(8, x), oval(0.020 * k, 0.016 * k, 8)[:, :2]] for x, k in ((-0.075, 0.2), (-0.05, 0.8), (0.055, 1), (0.065, 0.7))], True).glow('#ffe6b0', 3.0, 'always')
        m += ship.rz(28).at(c[0] - 0.36, c[1] - 0.20, c[2] - 0.02)
        for dx, dy, dz in ((0.30, 0.34, 0.12), (-0.05, -0.47, -0.10)):
            m += lathe([(0, -0.02), (0.014, 0), (0, 0.02)], 4, 10).at(c[0] + dx, c[1] + dy, c[2] + dz).glow('#ff6a4a', 3.5, 'always')
            m += pipe([(c[0] + dx, c[1] + dy, c[2] + dz - 0.02), (c[0] + dx, c[1] + dy, 0.892)], 0.0012, 0, 3, False).glow('#ff6a4a', 1.2, 'always')
    return m, {'lamps': [lamp((0, 0, 0.93), (R * 0.6, 0, 0), (0, -R * 0.6, 0), colour, 3.6, 2), lamp((0.1, 0.1, 1.30), (0.18, 0, 0), (0, 0.18, 0), colour, 3.0, 2)]}


@prop('wall_screen', solid=None, lit='atlas', density=18)
def wall_screen(pic='tactical', w=1.6, strength=1.3, tint='#1a1d1f', ratio=0.625):
    """A big display on a wall bracket. Its bottom edge is at z = 0."""
    h = w * ratio
    m = slab(-w / 2 - 0.035, -0.075, 0, w / 2 + 0.035, -0.02, h + 0.07, 0.012).mat('plastic', tint)
    m += slab(-w * 0.3, -0.02, h * 0.2, w * 0.3, 0, h * 0.8, 0.004).mat('steel_dark')
    m += display(pic, w, h, strength).at(0, -0.0765, 0.035)
    m += led(w / 2 - 0.02, -0.0755, 0.016)
    return m, {'lamps': [lamp((0, -0.10, h / 2), (w * 0.42, 0, 0), (0, 0, -h * 0.4), '#9fd0e8', 0.55 * strength, 2)]}


@prop('rack', lit='atlas', density=20)
def rack(seed=1, w=0.62, d=0.80, h=2.05, tint='#2f3437', door=0, lights=1.0):
    """An equipment rack full of modules, lamps and patch leads."""
    g = rng(seed)
    m = Mesh()
    for s in (-1, 1):
        m += slab(s * w / 2 - 0.022, -d / 2, 0, s * w / 2 + 0.022, d / 2, h, 0.006).mat('paint', tint).worn(0.8)
    m += slab(-w / 2, -d / 2, h - 0.05, w / 2, d / 2, h, 0.006).mat('paint', tint)
    m += slab(-w / 2, -d / 2, 0, w / 2, d / 2, 0.08, 0.006).mat('paint', tint)
    m += slab(-w / 2, d / 2 - 0.02, 0.05, w / 2, d / 2, h - 0.04, 0).mat('paint', tint)
    ww = w - 0.05
    z = 0.09
    sockets = []
    while z < h - 0.10:
        k = g.choice(['blank', 'drives', 'switch', 'meter', 'patch', 'fan', 'amp'], p=[0.12, 0.22, 0.2, 0.12, 0.14, 0.1, 0.1])
        u = {'blank': 1, 'drives': 2, 'switch': 1, 'meter': 3, 'patch': 1, 'fan': 2, 'amp': 3}[k] * 0.0445
        if z + u > h - 0.06:
            k, u = 'blank', h - 0.055 - z
        y = -d / 2 + 0.03
        m += slab(-ww / 2, y, z + 0.0015, ww / 2, y + (0.02 if k == 'blank' else 0.35), z + u - 0.0015, 0.0025).mat('paint', ['#3f464b', '#50585c', '#2a2e31', '#7d8488'][int(g.integers(4))])
        if k == 'drives':
            n = 8
            for i in range(n):
                x = -ww / 2 + 0.03 + (ww - 0.06) * i / n
                m += slab(x + 0.003, y - 0.006, z + 0.008, x + (ww - 0.06) / n - 0.003, y, z + u - 0.008, 0.002).mat('plastic', '#1d2022')
                if g.random() < 0.8 * lights:
                    m += slab(x + 0.010, y - 0.0075, z + u - 0.022, x + 0.020, y - 0.005, z + u - 0.016, 0).glow(['#59e38a', '#7fc8ff', '#ffb040'][int(g.choice(3, p=[0.6, 0.3, 0.1]))], 2.4, 'always')
        elif k == 'switch':
            for i in range(16):
                x = -ww / 2 + 0.05 + (ww - 0.1) * i / 15
                m += slab(x - 0.010, y - 0.002, z + 0.010, x + 0.010, y + 0.001, z + 0.026, 0).mat('plastic', '#0f1011')
                if g.random() < 0.6 * lights:
                    m += slab(x - 0.006, y - 0.0025, z + 0.031, x + 0.002, y, z + 0.035, 0).glow('#59e38a' if g.random() < 0.8 else '#ffb040', 2.4, 'always')
                if g.random() < 0.3:
                    sockets.append((x, y, z + 0.018))
        elif k == 'patch':
            for i in range(12):
                x = -ww / 2 + 0.05 + (ww - 0.1) * i / 11
                m += cyl(0.009, 0.006, 8, 0).rx(90).at(x, y, z + u / 2).mat('steel')
                if g.random() < 0.55:
                    sockets.append((x, y, z + u / 2))
        elif k == 'meter':
            m += gauge(0.034, 'dial:2').at(-ww * 0.32, y, z + u / 2) + gauge(0.034, 'dial:3').at(-ww * 0.15, y, z + u / 2)
            m += display('trace', 0.15, 0.085, 1.5 * lights).at(ww * 0.09, y - 0.002, z + 0.024)
            for i in range(3):
                m += knob(0.011, 0.016).at(ww * 0.30 + 0.035 * i, y, z + u * 0.6)
        elif k == 'fan':
            for x in (-ww * 0.25, ww * 0.25):
                m += torus(0.032, 0.004, 16, 5).rx(90).at(x, y - 0.001, z + u / 2).mat('steel_dark')
                for i in range(4):
                    m += torus(0.007 + 0.007 * i, 0.0011, 12, 3).rx(90).at(x, y - 0.002, z + u / 2).mat('steel').thin()
        elif k == 'amp':
            m += slab(-ww / 2 + 0.04, y - 0.004, z + 0.014, ww / 2 - 0.16, y, z + u - 0.014, 0).mat('perf', '#4a5055')
            m += knob(0.022, 0.025).at(ww / 2 - 0.08, y, z + u * 0.45) + led(ww / 2 - 0.08, y - 0.002, z + u * 0.82, '#ffb040')
        for x in (-ww / 2 + 0.012, ww / 2 - 0.012):
            m += screwhead(0.0045).at(x, y, z + min(u / 2, 0.022))
        z += u
    g.shuffle(sockets)
    for a, b in zip(sockets[::2], sockets[1::2]):
        c = ['#d2a83a', '#2f5f86', '#a8332a', '#1c1e20', '#8f979a'][int(g.integers(5))]
        sag = min(a[2], b[2]) - 0.05 - 0.2 * abs(a[0] - b[0])
        m += pipe([(a[0], a[1] - 0.004, a[2]), (a[0], a[1] - 0.035, a[2] - 0.01), ((a[0] + b[0]) / 2, a[1] - 0.05, sag), (b[0], b[1] - 0.035, b[2] - 0.01), (b[0], b[1] - 0.004, b[2])], 0.0032, 0.05, 5, False).mat('plastic', c)
    if door:
        q = slab(0, -0.012, 0.06, w - 0.01, 0, h - 0.03, 0.004).mat('glass', '#9fb0b4')
        m += q.rz(-78).at(-w / 2, -d / 2, 0)
    return m


@prop('bench_console', lit='atlas', density=20, spots=[{'x': 0.0, 'y': -0.62, 'turn': 180, 'pose': 'type', 'seat': 0.46}])
def bench_console(w=2.0, seed=1, pics='comms|trace|status', body='#66727a', top='#3b4145'):
    """A desk with stacked equipment above it: radio, plotting, damage control."""
    g = rng(seed)
    names = pics.split('|')
    d = 0.78
    m = slab(-w / 2, -d / 2, 0.715, w / 2, d / 2, 0.75, 0.007).mat('laminate', top)
    for s in (-1, 1):
        m += cheek([(-d / 2 + 0.06, 0), (d / 2, 0), (d / 2, 1.50), (0.12, 1.50), (0.04, 0.75), (-d / 2 + 0.02, 0.715)], 0.04).mat('paint', body).worn(0.7).at(s * (w / 2 - 0.02), 0, 0)
    m += slab(-w / 2 + 0.04, d / 2 - 0.025, 0.05, w / 2 - 0.04, d / 2, 1.48, 0).mat('paint', body)
    m += slab(-w / 2 + 0.02, 0.10, 1.47, w / 2 - 0.02, d / 2, 1.50, 0.006).mat('paint', body)
    # Face of the equipment, leaning back a little.
    face = Mesh()
    ww = w - 0.09
    face += slab(-ww / 2, 0, 0, ww / 2, 0.02, 0.72, 0.003).mat('paint', '#4c555b')
    n = len(names)
    pw = min(0.46, ww / n - 0.10)
    for i, pic in enumerate(names):
        x = -ww / 2 + ww * (i + 0.5) / n
        face += screen(pic, pw, pw * 0.625, 1.5).at(x, -0.010, 0.34)
        face += slab(x - ww / n / 2 + 0.012, -0.012, 0.035, x + ww / n / 2 - 0.012, 0.002, 0.30, 0.004).mat('paint', ['#3f464b', '#5a6469'][i % 2])
        if i % 2 == 0:
            face += switches(9, 4, ww / n - 0.06, 0.19, seed * 5 + i, 0.3).at(x, -0.012, 0.08)
        else:
            for k in range(3):
                face += gauge(0.032, f'dial:{1 + k}').at(x - 0.10 + 0.10 * k, -0.012, 0.22)
                face += knob(0.018, 0.022).at(x - 0.10 + 0.10 * k, -0.012, 0.10)
        if i:
            face += slab(x - ww / n / 2 - 0.003, -0.004, 0.02, x - ww / n / 2 + 0.003, 0.0, 0.70, 0).mat('steel_dark')
    m += face.rx(-7).at(0, 0.055, 0.752)
    for i in range(max(1, int(w / 1.1))):
        x = (i - (max(1, int(w / 1.1)) - 1) / 2) * 1.05
        m += keyboard(0.42, 0.13).at(x, -0.20, 0.75)
    # A gooseneck lamp, a handset on its cradle, under-shelf light.
    m += pipe([(w / 2 - 0.10, 0.02, 0.75), (w / 2 - 0.10, 0.02, 0.95), (w / 2 - 0.16, -0.10, 1.06), (w / 2 - 0.22, -0.18, 1.0)], 0.007, 0.08, 7).mat('steel_dark')
    m += lathe([(0.012, 0.05), (0.03, 0.03), (0.042, 0.0), (0.038, 0.0), (0.012, 0.035)], 12, 40).rx(-24).ry(20).at(w / 2 - 0.235, -0.195, 0.965).mat('steel_dark')
    m += sphere(0.018, 8).at(w / 2 - 0.235, -0.195, 0.968).glow('#ffd9a0', 7, 'always')
    q = slab(-0.035, -0.10, 0, 0.035, 0.10, 0.03, 0.008).mat('plastic', '#25282a') + box(0.045, 0.06, 0.028, 0.012).at(0, -0.075, 0.03).mat('plastic', '#17181a') + box(0.045, 0.06, 0.028, 0.012).at(0, 0.075, 0.03).mat('plastic', '#17181a') + box(0.032, 0.17, 0.022, 0.010).at(0, 0, 0.046).mat('plastic', '#17181a')
    m += q.at(-w / 2 + 0.12, -0.15, 0.75)
    return m, {'lamps': [lamp((w / 2 - 0.235, -0.195, 0.955), (0.03, 0, 0), (0, 0.03, 0), '#ffd9a0', 26, 2)]}


@prop('status_board', solid=None, lit='atlas', density=18)
def status_board(w=2.6, h=1.35, seed=2):
    """The damage board: the ship in section, deck by deck, with a lamp in every compartment."""
    g = rng(seed)
    m = slab(-w / 2, -0.10, 0, w / 2, 0, h, 0.012).mat('paint', '#4c555b').worn(0.8)
    m += slab(-w / 2 + 0.04, -0.104, 0.04, w / 2 - 0.04, -0.098, h - 0.16, 0).mat('paint', '#16201f')
    m += decal('sign:board-damage', h=0.07).at(0, -0.1015, h - 0.115)
    x0, x1, z0, z1 = -w / 2 + 0.12, w / 2 - 0.12, 0.13, h - 0.24
    dh = (z1 - z0) / 4
    spans = [(0.10, 0.76), (0.12, 1.0), (0.12, 1.0), (0.12, 1.0)]

    def lit(a, b, c, d, col, s):
        return slab(a, -0.1062, b, c, -0.1045, d, 0).glow(col, s, 'always')

    # Every compartment a lit tile, green when all is well; a few are being looked at.
    for k, (a, b) in enumerate(spans):
        top = z1 - dh * k
        xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b
        n = int((b - a) * 13)
        cuts = np.sort(np.r_[0, np.cumsum(g.uniform(0.6, 1.5, n))])
        cuts = xa + (xb - xa) * cuts / cuts[-1]
        for c0, c1 in zip(cuts[:-1], cuts[1:]):
            r = g.random()
            col, s = ('#e08a2c', 0.55) if r < 0.06 else ('#1d3b36', 0.35) if r < 0.14 else ('#2c9a6e', g.uniform(0.16, 0.30))
            m += lit(c0 + 0.006, top - dh + 0.008, c1 - 0.006, top - 0.008, col, s)
            mid, wide = (c0 + c1) / 2, min(0.045, (c1 - c0) * 0.3)
            m += slab(mid - wide, -0.1072, top - dh * 0.40, mid + wide, -0.1061, top - dh * 0.28, 0).glow('#e9fff4', 0.85, 'always')
            m += slab(mid - wide * 0.6, -0.1072, top - dh * 0.62, mid + wide * 0.6, -0.1061, top - dh * 0.54, 0).glow('#e9fff4', 0.5, 'always')
    # The bow.
    nose = [(x0, z1 - dh * 2.4), (x0 + (x1 - x0) * 0.12 - 0.006, z0 + 0.008), (x0 + (x1 - x0) * 0.12 - 0.006, z1 - dh - 0.008)]
    m += extrude(soft(nose, 0.03), 0.0015, 0).rx(90).at(0, -0.1047, 0).glow('#2c9a6e', 0.22, 'always')
    # Phones and valves tags hung along the bottom.
    for i in range(6):
        x = -w / 2 + 0.35 + i * 0.09
        m += cyl(0.004, 0.02, 6, 0).rx(90).at(x, -0.10, 0.085).mat('steel') + slab(x - 0.016, -0.114, 0.035, x + 0.016, -0.111, 0.08, 0.001).mat('plastic', ['#d2a83a', '#b3352a', '#e6e6e0'][i % 3])
    return m, {'lamps': [lamp((0, -0.13, h * 0.45), (w * 0.4, 0, 0), (0, 0, -h * 0.3), '#8fe6c4', 0.7, 2)]}


@prop('overhead', solid=None, lit='vertex')
def overhead(w=1.6, seed=1, pics='status|trace'):
    """Displays and switches hung from the ceiling, tilted down. z = the ceiling's height."""
    m = Mesh()
    for s in (-1, 1):
        m += pipe([(s * w * 0.36, 0.05, 0), (s * w * 0.36, 0.05, -0.32)], 0.018, 0, 8).mat('steel')
    q = slab(-w / 2, -0.02, -0.46, w / 2, 0.16, 0, 0.02, 2).mat('paint', '#4c555b').worn(0.6)
    names = pics.split('|')
    n = len(names) + 1
    for i in range(n):
        x = -w / 2 + w * (i + 0.5) / n
        if i < len(names):
            q += screen(names[i], w / n - 0.09, None, 1.4).at(x, -0.030, -0.40)
        else:
            q += switches(8, 6, w / n - 0.08, 0.36, seed, 0.3).at(x, -0.022, -0.41)
    m += q.rx(-16).at(0, 0, -0.14)
    m += cable([(w * 0.2, 0.10, -0.2), (w * 0.22, 0.20, -0.1), (w * 0.22, 0.2, 0)], 0.008)
    return m


@prop('chart_table', lit='atlas', density=22, spots=[{'x': -0.35, 'y': -0.75, 'turn': 180, 'pose': 'lean'}, {'x': 0.35, 'y': 0.75, 'turn': 0, 'pose': 'lean'}])
def chart_table(w=1.7, d=1.0, pic='nav', body='#59646c'):
    """A lit plotting table with rails to lean on."""
    m = slab(-w / 2 + 0.12, -d / 2 + 0.12, 0, w / 2 - 0.12, d / 2 - 0.12, 0.10, 0.01).mat('steel_dark')
    m += slab(-w / 2 + 0.08, -d / 2 + 0.08, 0.10, w / 2 - 0.08, d / 2 - 0.08, 0.80, 0.02).mat('paint', body).worn(0.6)
    m += slab(-w / 2, -d / 2, 0.80, w / 2, d / 2, 0.90, 0.018, 2).mat('paint', body).worn(0.8)
    m += display(pic, w - 0.16, d - 0.16, 0.95).rx(-90).at(0, -(d - 0.16) / 2, 0.9015)
    for i in range(3):
        x = -w / 2 + 0.10 + (w - 0.2) * (i + 0.5) / 3
        m += front(w / 3 - 0.10, 0.22, body, 'paint').at(x - w / 6 + 0.05, -d / 2 + 0.08, 0.50)
        m += front(w / 3 - 0.10, 0.22, body, 'paint').at(x - w / 6 + 0.05, -d / 2 + 0.08, 0.24)
    m += sweep([(x, y, 0.93) for x, y in rrect(w + 0.08, d + 0.08, 0.08, 4)] + [(w / 2 + 0.04, d / 2 - 0.04, 0.93)], circle(0.013, 8), caps=False, angle=100).mat('brass')
    for x in (-w * 0.36, 0, w * 0.36):
        for s in (-1, 1):
            m += pipe([(x, s * d / 2, 0.86), (x, s * (d / 2 + 0.04), 0.93)], 0.008, 0, 6).mat('brass')
    # Dividers and a straight edge left on the chart.
    m += bar([(-0.2, -0.1, 0.905), (0.25, 0.05, 0.905)], 0.035, 0.003).mat('brass')
    for a in (-8, 8):
        m += pipe([(0.42, 0.18, 0.915), (0.42 + 0.13 * math.sin(math.radians(a)), 0.05, 0.905)], 0.003, 0, 5).mat('steel')
    return m, {'lamps': [lamp((0, 0, 0.92), (w * 0.4, 0, 0), (0, -d * 0.4, 0), '#a9d6ea', 0.6, 2)]}


@prop('podium', lit='atlas', density=20, spots=[{'x': 0.0, 'y': 0.45, 'turn': 0, 'pose': 'stand'}])
def podium(wood='#7a5638'):
    """A briefing lectern. The speaker stands behind it (+Y)."""
    m = slab(-0.30, -0.22, 0, 0.30, 0.22, 0.05, 0.008).mat('steel_dark')
    m += slab(-0.26, -0.18, 0.05, 0.26, -0.155, 1.05, 0.005).mat('wood', wood)
    for s in (-1, 1):
        m += cheek([(-0.18, 0.05), (0.18, 0.05), (0.18, 1.0), (-0.18, 1.12)], 0.022, 0.004).mat('wood', wood).at(s * 0.25, 0, 0)
    m += slab(-0.30, -0.24, 0, 0.30, 0.24, 0.025, 0.006).rx(-16).at(0, 0, 1.06).mat('wood', wood)
    m += pipe([(0.2, -0.1, 1.1), (0.2, -0.08, 1.28), (0.12, 0.06, 1.34)], 0.006, 0.08, 6).mat('steel_dark')
    m += decal('sign:crest', h=0.24).at(0, -0.1812, 0.55)
    return m


@prop('intercom', solid=None)
def intercom(tint='#59646c'):
    """A wall handset with a call lamp. Put it at z = 1.35."""
    m = slab(-0.09, -0.045, 0, 0.09, 0, 0.26, 0.010).mat('paint', tint).worn(0.6)
    m += slab(-0.07, -0.05, 0.14, 0.005, -0.043, 0.235, 0.002).mat('perf', '#2a2d30')
    m += box(0.05, 0.05, 0.06, 0.014).at(0.05, -0.065, 0.185).mat('plastic', '#17181a') + box(0.05, 0.05, 0.06, 0.014).at(0.05, -0.065, 0.02).mat('plastic', '#17181a') + box(0.036, 0.028, 0.20, 0.012).at(0.05, -0.080, 0.03).mat('plastic', '#17181a')
    for i in range(3):
        m += cyl(0.009, 0.008, 10, 0.002).rx(90).at(-0.055 + 0.028 * i, -0.045, 0.10).mat('plastic', ['#d9d6cc', '#d9a13b', '#5f666b'][i])
    m += led(-0.055, -0.045, 0.06, '#59e38a', 0.006)
    m += pipe([(0.05, -0.07, 0.015), (0.05, -0.08, -0.06), (-0.02, -0.05, -0.10), (-0.04, -0.02, 0.0)], 0.005, 0.04, 6).mat('plastic', '#17181a')
    return m


@prop('red_phone', solid=None)
def red_phone(tint='#a8261c'):
    m = slab(-0.10, -0.09, 0, 0.10, 0.09, 0.05, 0.014, 2).mat('plastic', tint)
    q = box(0.055, 0.055, 0.035, 0.014).at(-0.085, 0, 0).mat('plastic', tint) + box(0.055, 0.055, 0.035, 0.014).at(0.085, 0, 0).mat('plastic', tint) + box(0.19, 0.032, 0.026, 0.012).at(0, 0, 0.024).mat('plastic', tint)
    m += q.at(0, 0.045, 0.055)
    for i in range(12):
        m += slab(-0.036 + 0.026 * (i % 3), -0.07 + 0.024 * (i // 3), 0.050, -0.018 + 0.026 * (i % 3), -0.054 + 0.024 * (i // 3), 0.054, 0.0015).mat('plastic', '#e6e6e0')
    return m
