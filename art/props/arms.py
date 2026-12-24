"""Weapons and what goes with them: racks, ammunition, missiles, the railgun, the brig."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, srgb, sweep, torus
from kit.parts import (bar_handle, boots, cable, coat, crate, flange, front, gauge, grid, hung, knob, led, loft, oval, rng, screwhead, stack, switches, upright_handle, valve, wobble)
from kit.scene import Lamp, prop
from props.command import cheek, screen


def lamp(c, u, v, colour, strength, group=2, two=False):
    return Lamp(np.array(c, float), np.array(u, float), np.array(v, float), srgb(colour) * strength, group, two)


def rifle(tint='#2c2f31', furniture='#4b5240'):
    """A service carbine standing on its butt, muzzle up, its left side towards -Y. 0.86 m."""
    m = slab(-0.032, -0.022, 0.02, 0.030, 0.022, 0.24, 0.008).mat('plastic', furniture)  # stock
    m += slab(-0.036, -0.024, 0.0, 0.040, 0.024, 0.024, 0.004).mat('rubber_flat')
    m += slab(-0.028, -0.020, 0.24, 0.026, 0.020, 0.50, 0.005).mat('steel_dark', tint)  # receiver
    m += slab(0.024, -0.013, 0.355, 0.090, 0.013, 0.395, 0.005).ry(14).mat('steel_dark', tint)  # magazine
    m += slab(0.022, -0.015, 0.255, 0.085, 0.015, 0.295, 0.008).ry(-18).at(0, 0, 0.0).mat('plastic', furniture)  # grip
    m += pipe([(0.026, 0, 0.300), (0.058, 0, 0.300), (0.058, 0, 0.345), (0.026, 0, 0.345)], 0.0035, 0.01, 5).mat('steel_dark')
    m += slab(-0.026, -0.024, 0.50, 0.024, 0.024, 0.70, 0.009).mat('plastic', furniture)  # handguard
    for i in range(6):
        m += slab(-0.012, -0.0255, 0.52 + i * 0.028, 0.012, 0.0255, 0.533 + i * 0.028, 0).mat('steel_dark').thin()
    m += cyl(0.010, 0.13, 10, 0).at(0, 0, 0.70).mat('steel_dark') + cyl(0.0135, 0.045, 10, 0.003).at(0, 0, 0.815).mat('steel_dark')
    m += slab(-0.040, -0.012, 0.28, -0.028, 0.012, 0.66, 0).mat('steel_dark')  # rail
    m += cyl(0.020, 0.10, 12, 0.003).at(-0.062, 0, 0.36).mat('steel_dark') + cyl(0.016, 0.002, 12, 0).at(-0.062, 0, 0.4605).mat('plastic', '#4a2f5a')
    return m


@prop('rifle', solid=None)
def rifle_prop(lying=0):
    """Standing on its butt, or lying on its left side, muzzle to +X."""
    return rifle().ry(90).rx(90).at(-0.43, 0, 0.026) if lying else rifle()


@prop('rifle_rack', lit='atlas', density=20)
def rifle_rack(n=8, seed=1, tint='#4d5a4c', gaps=1):
    """An open rack of rifles, chained, a couple signed out."""
    g = rng(seed)
    n = int(n)
    w = n * 0.125 + 0.10
    m = slab(-w / 2, -0.20, 0, w / 2, 0.20, 0.10, 0.006).mat('paint_worn', tint).worn(1)
    m += slab(-w / 2, 0.17, 0.10, w / 2, 0.20, 1.55, 0.004).mat('paint', tint)
    for s in (-1, 1):
        m += cheek([(-0.20, 0), (0.20, 0), (0.20, 1.55), (0.06, 1.55), (-0.20, 0.45)], 0.03, 0.005).mat('paint_worn', tint).worn(1).at(s * (w / 2), 0, 0)
    m += slab(-w / 2, -0.02, 0.76, w / 2, 0.04, 0.80, 0.004).mat('paint_worn', tint)
    m += slab(-w / 2, -0.02, 0.10, w / 2, 0.17, 0.115, 0).mat('rubber', '#5a6062')
    out = set(g.choice(n, min(int(gaps), n), replace=False).tolist())
    for i in range(n):
        x = -w / 2 + 0.05 + 0.125 * (i + 0.5)
        for s in (-1, 1):
            m += slab(x + s * 0.042 - 0.006, -0.075, 0.755, x + s * 0.042 + 0.006, 0.0, 0.805, 0.003).mat('steel')
        if i in out:
            m += cyl(0.018, 0.003, 12, 0).rx(90).at(x, 0.166, 1.05).mat('brass')
        else:
            m += rifle().rz(90).at(x, -0.022, 0.115)
        m += slab(x - 0.025, 0.166, 1.28, x + 0.025, 0.169, 1.31, 0).mat('paper', '#efe9d8').thin()
    m += pipe([(-w / 2, -0.09, 0.62), (0, -0.095, 0.605), (w / 2, -0.09, 0.62)], 0.006, 0.3, 6).mat('steel')
    m += slab(w / 2 - 0.02, -0.115, 0.57, w / 2 + 0.03, -0.085, 0.64, 0.006).mat('brass')
    # Lower drawer for magazines.
    m += slab(-w / 2 + 0.03, 0.02, 1.38, w / 2 - 0.03, 0.17, 1.40, 0.003).mat('paint', tint)
    x = -w / 2 + 0.08
    while x < w / 2 - 0.08:
        m += slab(x, 0.05, 1.40, x + 0.022, 0.12, 1.53, 0.004).mat('steel_dark')
        x += g.uniform(0.03, 0.06)
    return m


@prop('weapon_locker', lit='atlas', density=20)
def weapon_locker(tint='#4d5a4c', open=0, seed=1):
    m = slab(-0.45, -0.25, 0.03, 0.45, 0.27, 1.95, 0.007).mat('paint_worn', tint).worn(1)
    m += slab(-0.43, -0.22, 0, 0.43, 0.25, 0.03, 0).mat('steel_dark')
    for s in (-1, 1):
        q = slab(0, -0.022, 0.06, 0.435, 0, 1.92, 0.005).mat('paint_worn', tint).worn(1)
        q += slab(0.05, -0.0235, 1.50, 0.385, -0.021, 1.75, 0).mat('steel_dark')
        for i in range(8):
            q += slab(0.06, -0.026, 1.515 + 0.029 * i, 0.375, -0.022, 1.527 + 0.029 * i, 0.001).mat('paint', tint)
        if s > 0:
            m += q.at(0.005, -0.25, 0)
        else:
            q = q.mirror() if hasattr(q, 'mirror') else q
            m += q.at(-0.005, -0.25, 0)
    m += cyl(0.045, 0.02, 16, 0.004).rx(90).at(0.07, -0.272, 1.05).mat('steel') + bar_handle(0.13, 0.04, 0.009).ry(35).at(0.07, -0.285, 1.05)
    m += display('keypad', 0.075, 0.12, 1.2).at(0.18, -0.2745, 0.99)
    m += decal('label:weapons', w=0.26).at(-0.22, -0.2735, 1.12)
    return m


@prop('ammo_crate', solid='box')
def ammo_crate(tint='#4b5a3e', seed=1, open=0):
    m = slab(-0.30, -0.18, 0.02, 0.30, 0.18, 0.24, 0.008).mat('paint_worn', tint).worn(1)
    for x in (-0.22, 0.22):
        m += slab(x - 0.03, -0.185, 0, x + 0.03, 0.185, 0.02, 0.002).mat('wood', '#c9a27c')
        m += slab(x - 0.012, -0.186, 0.02, x + 0.012, 0.186, 0.245, 0.002).mat('steel_dark')
    m += decal('stencil:ammo', w=0.26).at(0, -0.1815, 0.07)
    for s in (-1, 1):
        m += bar_handle(0.15, 0.035, 0.007).rz(90 if s > 0 else -90).at(s * 0.30, 0, 0.15)
    if open:
        g = rng(seed)
        m += slab(-0.28, -0.16, 0.238, 0.28, 0.16, 0.241, 0).mat('steel_dark')
        for i in range(16):
            for j in range(5):
                if g.random() < 0.9:
                    m += lathe([(0, 0), (0.0085, 0), (0.0085, 0.012), (0, 0.032)], 8, 60).at(-0.26 + 0.0345 * i, -0.12 + 0.06 * j, 0.241).mat('brass')
        m += slab(-0.30, 0, 0, 0.30, 0.02, 0.36, 0.006).rx(-22).at(0, 0.18, 0.235).mat('paint_worn', tint).worn(1)
    else:
        m += slab(-0.305, -0.185, 0.24, 0.305, 0.185, 0.265, 0.007).mat('paint_worn', tint).worn(1)
        for x in (-0.16, 0.16):
            m += slab(x - 0.02, -0.195, 0.19, x + 0.02, -0.180, 0.262, 0.003).mat('steel')
    return m


def missile_mesh(L=3.2, r=0.15, tint='#d7d9d4', band='#a8332a'):
    """Lies along +X, nose at +X, centred on the axis."""
    m = lathe([(0, 0), (r * 0.72, 0), (r * 0.80, 0.05), (r, 0.10), (r, L * 0.80), (r * 0.92, L * 0.86), (r * 0.62, L * 0.94), (r * 0.2, L * 0.99), (0, L)], 22, 30).ry(90).mat('paint', tint).worn(0.4)
    for a, w, c in ((L * 0.76, 0.05, band), (L * 0.30, 0.03, '#2a2d30'), (L * 0.62, 0.02, '#d2a83a')):
        m += lathe([(r + 0.0012, 0), (r + 0.0012, w)], 22).ry(90).at(a, 0, 0).mat('paint', c)
    for k in range(4):
        for x, s, h in ((0.10, 0.36, 0.13), (L * 0.55, 0.22, 0.07)):
            fin = extrude([(0, 0), (s, 0), (s * 0.55, h), (s * 0.05, h)], 0.008, 0.003).rx(90).at(x, 0.004, r - 0.003).mat('steel')
            m += fin.rx(45 + 90 * k)
    m += lathe([(r * 0.62, -0.02), (r * 0.70, 0.02), (r * 0.40, 0.03), (0, 0.03)], 18).ry(90).mat('steel_dark')
    return m


@prop('missile', solid='box')
def missile(L=3.2, stand=1):
    """One missile on its handling trolley."""
    m = missile_mesh(L).at(-L / 2, 0, 0.72)
    if stand:
        for x in (-L * 0.28, L * 0.26):
            m += cheek([(-0.26, 0.14), (0.26, 0.14), (0.20, 0.60), (0.12, 0.60), (0.0, 0.565), (-0.12, 0.60), (-0.20, 0.60)], 0.06, 0.005).mat('paint_worn', '#c99a2e').worn(1).at(x, 0, 0)
            for s in (-1, 1):
                m += cyl(0.07, 0.045, 14, 0.008).rx(90).at(x, s * 0.24 + 0.022, 0.07).mat('rubber_flat')
            m += bar([(x, -0.155, 0.62), (x, -0.15, 0.80), (x, 0, 0.885), (x, 0.15, 0.80), (x, 0.155, 0.62)], 0.045, 0.004, 0.06, 0.001).mat('canvas', '#3a3d34')
        m += slab(-L * 0.30, -0.05, 0.12, L * 0.28, 0.05, 0.17, 0.006).mat('paint_worn', '#c99a2e').worn(1)
        m += pipe([(-L * 0.30, 0, 0.15), (-L * 0.42, 0, 0.20), (-L * 0.45, 0, 0.75)], 0.014, 0.08, 8).mat('steel') + pipe([(-L * 0.45, -0.12, 0.75), (-L * 0.45, 0.12, 0.75)], 0.014, 0, 8).mat('rubber_flat')
    return m


@prop('missile_rack', lit='vertex', solid='box')
def missile_rack(L=3.2, levels=3, seed=1, cols=2):
    """A cradle of missiles, noses to +X."""
    g = rng(seed)
    m = Mesh()
    levels, cols = int(levels), int(cols)
    pitch = 0.52
    D = cols * 0.50
    for x in (-L * 0.36, L * 0.0, L * 0.34):
        for y in np.linspace(-D / 2, D / 2, cols + 1):
            m += slab(x - 0.03, y - 0.025, 0, x + 0.03, y + 0.025, 0.25 + pitch * levels, 0.005).mat('paint_worn', '#7d8488').worn(1)
        for k in range(levels):
            z = 0.12 + pitch * k
            m += slab(x - 0.03, -D / 2, z, x + 0.03, D / 2, z + 0.05, 0.004).mat('paint_worn', '#7d8488').worn(1)
            for c in range(cols):
                y = -D / 2 + D * (c + 0.5) / cols
                for s in (-1, 1):
                    m += slab(x - 0.028, -0.012, 0, x + 0.028, 0.012, 0.12, 0.004).rx(-s * 32).at(0, y + s * 0.13, z + 0.045).mat('rubber_flat')
    for k in range(levels):
        for c in range(cols):
            if g.random() < 0.12:
                continue
            m += missile_mesh(L, 0.145, '#d7d9d4', ['#a8332a', '#a8332a', '#2f5f86'][int(g.integers(3))]).rx(g.uniform(0, 90)).at(-L / 2, -D / 2 + D * (c + 0.5) / cols, 0.12 + pitch * k + 0.05 + 0.19)
    m += slab(-L * 0.39, -D / 2 - 0.03, 0.25 + pitch * levels, L * 0.37, D / 2 + 0.03, 0.29 + pitch * levels, 0.006).mat('paint_worn', '#c99a2e').worn(1)
    return m


@prop('launch_cell', lit='atlas', density=18, solid='box')
def launch_cell(n=4, seed=1, h=2.55, tint='#aab0ae'):
    """Vertical launch tubes with breech doors, one open and loading."""
    g = rng(seed)
    n = int(n)
    pitch = 0.92
    w = n * pitch
    m = slab(-w / 2, 0.22, 0, w / 2, 0.55, h, 0.01).mat('paint', tint)
    opened = int(g.integers(n))
    lamps = []
    for i in range(n):
        x = -w / 2 + pitch * (i + 0.5)
        m += lathe([(0.40, 0), (0.40, h)], 28, arc=180).rz(180).at(x, 0.24, 0).mat('paint_worn', tint).worn(0.4)
        for z in (0.0, 0.30, h * 0.52, h - 0.35, h - 0.08):
            m += lathe([(0.40, 0), (0.43, 0), (0.43, 0.08), (0.40, 0.08)], 28, 40, arc=180).rz(180).at(x, 0.24, z).mat('steel').worn(0.3)
        num = decal(f'number:{i + 1}', h=0.24)
        if i == opened:
            # A dark opening with a nose cone inside, its door swung aside.
            m += sheet(0.50, 1.15).at(x, -0.168, 0.62).mat('plastic', '#0b0d0e')
            m += missile_mesh(2.2, 0.145).ry(-90).at(x, -0.02, 0.35)
            for a, b in ((-0.27, -0.25), (0.25, 0.27)):
                m += slab(x + a, -0.18, 0.60, x + b, -0.10, 1.79, 0.004).mat('steel')
            m += slab(x - 0.27, -0.18, 1.77, x + 0.27, -0.10, 1.79, 0.004).mat('steel') + slab(x - 0.27, -0.18, 0.60, x + 0.27, -0.10, 0.62, 0.004).mat('steel')
            m += slab(0, -0.05, 0.62, 0.50, 0, 1.77, 0.010).rz(-112).at(x + 0.27, -0.17, 0).mat('paint_worn', '#c9ccc8').worn(1)
            m += slab(x - 0.22, -0.166, 1.72, x + 0.22, -0.160, 1.75, 0).glow('#ff5a3c', 4, 'always')
            lamps.append(lamp((x, -0.20, 1.70), (0.2, 0, 0), (0, 0.03, 0), '#ff6a48', 9, 2))
        else:
            m += slab(x - 0.25, -0.20, 0.62, x + 0.25, -0.13, 1.77, 0.018, 2).mat('paint_worn', '#c9ccc8').worn(1)
            for z in (0.80, 1.55):
                m += cyl(0.025, 0.16, 10).at(x - 0.265, -0.175, z).mat('steel')
            m += valve(0.10, 4, '#b3352a', 0.07).at(x + 0.05, -0.20, 1.20)
            if len(num.p):
                m += num.at(x - 0.05, -0.2015, 1.40)
        m += slab(x - 0.10, -0.205, 1.86, x + 0.10, -0.15, 1.98, 0.006).mat('plastic', '#1d1f21')
        for k in range(3):
            m += slab(x - 0.085 + 0.06 * k, -0.2065, 1.895, x - 0.04 + 0.06 * k, -0.204, 1.945, 0).glow(['#59e38a', '#59e38a', '#ffb040'][k] if i != opened else '#ff5a3c', 2.4, 'always')
        m += pipe([(x + 0.33, -0.02, h - 0.4), (x + 0.42, -0.10, h - 0.5), (x + 0.42, -0.10, 0.35), (x + 0.42, 0.1, 0.25)], 0.022, 0.06, 9).mat('galv')
    m += slab(-w / 2 - 0.02, -0.21, 0, w / 2 + 0.02, 0.25, 0.10, 0.008).mat('paint_worn', '#c99a2e').worn(1)
    return m, {'lamps': lamps, 'solid': [[-w / 2, -0.22, 0, w / 2, 0.55, h]]}


@prop('railgun', lit='atlas', density=17, solid=[[-4.6, -1.0, 0, 1.6, 1.0, 2.4]], spots=[{'x': 1.1, 'y': -1.45, 'turn': 180, 'pose': 'work', 'item': 'tool'}, {'x': -1.6, 'y': -1.5, 'turn': 180, 'pose': 'work'}])
def railgun(tint='#8d9599', accent='#c99a2e', L=6.0):
    """The big gun. Breech at +X, barrel running forward (-X) into the bulkhead at x = 1.6 - L."""
    m = Mesh()
    x1 = 1.6
    x0 = x1 - L
    zc = 1.35
    # Cradle: two heavy frames on a slide bed.
    m += slab(x0 + 0.2, -0.75, 0, x1 - 0.1, 0.75, 0.16, 0.015).mat('paint_worn', '#5a6266').worn(1)
    for s in (-1, 1):
        m += slab(x0 + 0.3, s * 0.52 - 0.06, 0.16, x1 - 0.3, s * 0.52 + 0.06, 0.30, 0.01).mat('steel')
    for x in (x0 + 0.9, x0 + 2.6, x1 - 1.3):
        out = [(-0.72, 0.28), (0.72, 0.28), (0.72, 0.50), (0.60, 0.95), (0.50, 0.95), (0.40, 0.86), (-0.40, 0.86), (-0.50, 0.95), (-0.60, 0.95), (-0.72, 0.50)]
        m += cheek(out, 0.20, 0.012).mat('paint_worn', tint).worn(1).at(x, 0, 0)
        for s in (-1, 1):
            m += cyl(0.07, 0.24, 14, 0.008).rx(0).at(x, s * 0.60, 0.72).mat('steel')
    # Barrel: twin rails in a square coil jacket, ribbed every hand's breadth.
    m += slab(x0, -0.36, zc - 0.36, x1 - 1.35, 0.36, zc + 0.36, 0.05, 2).mat('paint', tint)
    n = int((L - 1.7) / 0.26)
    for i in range(n):
        x = x0 + 0.18 + i * 0.26
        o = rrect(0.98, 0.98, 0.10, 3)
        h = rrect(0.70, 0.70, 0.05, 3)
        q = cheek([(a, b) for a, b in o], 0.13, 0.012)
        m += q.at(x, 0, zc).mat('paint_worn', tint if i % 4 else accent).worn(1)
        if i % 4 == 0:
            m += slab(x - 0.02, -0.4935, zc - 0.20, x + 0.02, -0.4905, zc + 0.20, 0).glow('#7fc8ff', 1.7, 'always')
            m += slab(x - 0.02, 0.4905, zc - 0.20, x + 0.02, 0.4935, zc + 0.20, 0).glow('#7fc8ff', 1.7, 'always')
    # Bus bars along the top, copper, with clamps.
    for s in (-1, 1):
        m += slab(x0 + 0.05, s * 0.20 - 0.055, zc + 0.52, x1 - 0.8, s * 0.20 + 0.055, zc + 0.57, 0.006).mat('brass', '#d9895a')
        for i in range(6):
            x = x0 + 0.45 + i * (L - 2.2) / 5
            m += slab(x - 0.05, s * 0.20 - 0.08, zc + 0.49, x + 0.05, s * 0.20 + 0.08, zc + 0.60, 0.008).mat('plastic', '#2a2320')
    # Breech: a massive block with a round screw door.
    m += slab(x1 - 1.38, -0.62, zc - 0.60, x1 - 0.42, 0.62, zc + 0.62, 0.07, 3).mat('paint_worn', '#6d767a').worn(1)
    for s in (-1, 1):
        m += slab(x1 - 1.25, s * 0.63 - 0.02, zc - 0.42, x1 - 0.55, s * 0.63 + 0.02, zc + 0.42, 0.012).mat('steel')
        for i in range(4):
            for z in (-0.34, 0.34):
                m += cyl(0.028, 0.022, 6, 0.003).rx(90 * s).at(x1 - 1.17 + i * 0.18, s * 0.665, zc + z).mat('steel_dark')
    q = lathe([(0, 0.20), (0.18, 0.20), (0.20, 0.17), (0.34, 0.15), (0.38, 0.11), (0.44, 0.10), (0.46, 0.0), (0, 0)], 32, 35).ry(90).at(x1 - 0.42, 0, zc).mat('steel')
    for i in range(8):
        a = 2 * math.pi * i / 8
        q += cyl(0.035, 0.05, 6, 0.004).ry(90).at(x1 - 0.32, 0.40 * math.cos(a), zc + 0.40 * math.sin(a)).mat('steel_dark')
    q += valve(0.24, 6, '#b3352a', 0.12).rz(90).at(x1 - 0.23, 0, zc)
    m += q
    m += decal('stencil:railgun', w=0.62).at(x1 - 0.9, -0.6515 - 0.0, zc - 0.10)
    m += decal('label:danger-hv', w=0.30).at(x1 - 0.9, -0.6515, zc - 0.36)
    # Recoil cylinders each side, hoses, slug tray behind the breech.
    for s in (-1, 1):
        m += cyl(0.085, 1.5, 16, 0.01).ry(90).at(x1 - 2.75, s * 0.66, zc - 0.55).mat('steel') + cyl(0.045, 1.0, 12, 0.004).ry(90).at(x1 - 1.4, s * 0.66, zc - 0.55).mat('steel', '#ffffff')
        for k in range(3):
            m += pipe([(x1 - 1.0 + 0.12 * k, s * 0.60, zc + 0.35), (x1 - 1.0 + 0.12 * k, s * 0.80, zc + 0.30), (x1 - 1.05 + 0.12 * k, s * 0.82, 0.45), (x1 - 1.1 + 0.12 * k, s * 0.70, 0.14)], 0.026, 0.10, 8).mat('rubber_flat')
    m += slab(x1 - 0.25, -0.28, 0.86, x1 + 1.15, 0.28, 0.92, 0.01).mat('steel')
    for s in (-1, 1):
        m += slab(x1 - 0.25, s * 0.28 - 0.015, 0.92, x1 + 1.15, s * 0.28 + 0.015, 1.0, 0.004).mat('steel')
    for x in (x1 - 0.1, x1 + 1.0):
        for s in (-1, 1):
            m += pipe([(x, s * 0.22, 0.86), (x, s * 0.30, 0)], 0.025, 0, 8).mat('paint_worn', accent)
    for i in range(7):
        m += cyl(0.028, 0.46, 10, 0).rx(90).at(x1 - 0.12 + 0.19 * i, 0.23, 0.945).mat('steel')
    slug = lathe([(0, 0), (0.09, 0), (0.095, 0.02), (0.095, 0.40), (0.06, 0.62), (0, 0.78)], 18, 30).ry(-90).mat('steel_dark') + lathe([(0.0965, 0.05), (0.0965, 0.12)], 18).ry(-90).mat('brass')
    m += slug.at(x1 + 1.0, 0, 1.07)
    return m, {'solid': [[x0, -0.95, 0, x1 + 0.1, 0.95, 2.1], [x1, -0.35, 0, x1 + 1.2, 0.35, 1.1]]}


@prop('slug_rack', lit='vertex', solid='box')
def slug_rack(cols=8, rows=5, seed=1, tint='#5a6266'):
    """Railgun slugs lying in a honeycomb, points outwards."""
    g = rng(seed)
    p = 0.24
    w, h = cols * p + 0.08, rows * p + 0.08
    m = Mesh()
    for s in (-1, 1):
        m += slab(s * w / 2 - 0.02, -0.42, 0, s * w / 2 + 0.02, 0.42, h + 0.12, 0.006).mat('paint_worn', tint).worn(1)
    for j in range(rows + 1):
        m += slab(-w / 2, -0.40, 0.08 + j * p, w / 2, 0.42, 0.10 + j * p, 0.003).mat('paint', tint)
    m += slab(-w / 2, 0.40, 0, w / 2, 0.42, h + 0.1, 0).mat('paint', tint)
    for j in range(rows):
        for i in range(cols):
            x, z = -w / 2 + 0.04 + p * (i + 0.5), 0.10 + p * j + 0.098
            for s in (-1, 1):
                m += slab(x + s * 0.09 - 0.02, -0.38, z - 0.098, x + s * 0.09 + 0.02, -0.34, z - 0.045, 0.003).mat('rubber_flat')
            if g.random() < 0.9:
                m += lathe([(0, 0), (0.03, 0.02), (0.093, 0.26), (0.093, 0.5)], 14, 40).rx(-90).at(x, -0.44, z).mat('steel_dark') + lathe([(0.0945, 0.30), (0.0945, 0.36)], 14).rx(-90).at(x, -0.44, z).mat('brass')
    m += decal('stencil:slugs', w=0.5).at(0, -0.421, 0.012)
    return m


@prop('capacitors', lit='atlas', density=18, solid='box')
def capacitors(n=4, rows=2, seed=1, tint='#b9bfbd'):
    """The gun's capacitor bank: ribbed cans on a frame, thick cables, a mimic panel."""
    n, rows = int(n), int(rows)
    w = n * 0.42 + 0.12
    m = slab(-w / 2, -0.30, 0, w / 2, 0.30, 0.12, 0.008).mat('paint_worn', '#5a6266').worn(1)
    for s in (-1, 1):
        for y in (-0.27, 0.27):
            m += slab(s * w / 2 - 0.03, y - 0.03, 0.1, s * w / 2 + 0.03, y + 0.03, 0.15 + rows * 0.98, 0.006).mat('paint_worn', '#c99a2e').worn(1)
    for r in range(rows):
        z = 0.12 + 0.98 * r
        m += slab(-w / 2, -0.30, z + 0.93, w / 2, 0.30, z + 0.97, 0.005).mat('paint_worn', '#5a6266').worn(1)
        for i in range(n):
            x = -w / 2 + 0.06 + 0.42 * (i + 0.5)
            prof = [(0, 0), (0.17, 0)]
            for k in range(7):
                a = 0.05 + k * 0.095
                prof += [(0.17, a), (0.185, a + 0.02), (0.185, a + 0.055), (0.17, a + 0.075)]
            prof += [(0.17, 0.72), (0.13, 0.76), (0, 0.76)]
            m += lathe(prof, 20, 30).at(x, 0, z).mat('paint', tint)
            for s in (-1, 1):
                m += lathe([(0, 0), (0.035, 0), (0.028, 0.02), (0.035, 0.04), (0.022, 0.07), (0.014, 0.09), (0, 0.09)], 10, 40).at(x + s * 0.07, 0, z + 0.755).mat('tile', '#7a4632')
            m += slab(x - 0.055, -0.187, z + 0.32, x + 0.055, -0.183, z + 0.46, 0).mat('paint', '#d2a83a') + slab(x - 0.02, -0.189, z + 0.35, x + 0.02, -0.186, z + 0.43, 0).glow('#7fc8ff', 1.8, 'always')
        m += slab(-w / 2 + 0.1, -0.10, z + 0.85, w / 2 - 0.1, -0.05, z + 0.87, 0.003).mat('brass', '#d9895a')
    return m


@prop('armour', solid='box')
def armour(tint='#5d6b52', seed=1, visor=1):
    """Boarding armour on its stand: helmet, chest plate, pads, belt."""
    from props.clutter import helmet

    m = slab(-0.24, -0.22, 0, 0.24, 0.22, 0.03, 0.006).mat('steel_dark')
    m += pipe([(0, 0.05, 0.03), (0, 0.05, 1.62)], 0.02, 0, 8).mat('steel_dark')
    m += pipe([(-0.21, 0.05, 1.40), (0.21, 0.05, 1.40)], 0.016, 0, 7).mat('steel_dark')
    # Torso: soft suit under hard plates.
    m += stack([(0.86, 0.165, 0.115, 0, 0, 2.6), (1.0, 0.155, 0.11, 0, 0, 2.6), (1.18, 0.19, 0.13, 0, 0, 2.6), (1.36, 0.215, 0.125, 0, 0.01, 2.6), (1.45, 0.17, 0.095, 0, 0.02, 2.4), (1.50, 0.075, 0.07, 0, 0.02)], 20).mat('canvas', '#34392f')

    def plate_f(z0, z1, w, bulge, y0, s=1):
        return lambda u, v: ((u - 0.5) * 2 * w * (1 - 0.18 * (1 - v)), s * (y0 - bulge * np.cos((u - 0.5) * 2.6) - 0.012 * np.sin(v * 3.1)), z0 + (z1 - z0) * v)

    m += grid(plate_f(1.10, 1.43, 0.19, 0.10, -0.045), 10, 6, thick=0.022).mat('paint_worn', tint).worn(0.6)
    m += grid(plate_f(0.92, 1.09, 0.155, 0.09, -0.04), 10, 3, thick=0.020).mat('paint_worn', tint).worn(0.6)
    for s in (-1, 1):
        q = stack([(0, 0.075, 0.075), (0.05, 0.085, 0.09), (0.12, 0.075, 0.085), (0.16, 0.04, 0.05), (0.165, 0.004, 0.004)], 14).mat('paint_worn', tint)
        m += q.ry(s * 18).at(s * 0.245, 0.02, 1.30)
        arm = [oval(0.055 * (1 - 0.2 * f), 0.055 * (1 - 0.2 * f), 12) * [1, 1, 0] + [s * (0.25 + 0.03 * f), 0.01 - 0.02 * f, 1.36 - 0.56 * f] for f in np.linspace(0, 1, 6)]
        m += loft(arm[::-1], True, 70).mat('canvas', '#34392f')
        m += slab(s * 0.275 - 0.05, -0.075, 0.90, s * 0.275 + 0.05, -0.03, 1.06, 0.018, 2).mat('paint_worn', tint)
        leg = [oval(0.085 * (1 - 0.25 * f), 0.09 * (1 - 0.25 * f), 12) * [1, 1, 0] + [s * 0.095, 0.0, 0.90 - 0.78 * f] for f in np.linspace(0, 1, 6)]
        m += loft(leg[::-1], True, 70).mat('canvas', '#34392f')
        m += box(0.12, 0.05, 0.16, 0.02, 2).at(s * 0.095, -0.085, 0.42).mat('paint_worn', tint) + box(0.11, 0.045, 0.24, 0.018, 2).at(s * 0.095, -0.075, 0.13).mat('paint_worn', tint)
        m += box(0.15, 0.055, 0.12, 0.012).at(s * 0.10, -0.135, 0.86).mat('canvas', '#454b3c')
    m += torus(0.165, 0.018, 24, 6).scale(1, 0.74, 1.5).at(0, 0, 0.90).mat('canvas', '#2a2d28')
    m += slab(-0.055, -0.162, 1.30, 0.055, -0.158, 1.35, 0).at(0, 0.0, 0).mat('paper', '#cfc9b8')
    m += stack([(1.44, 0.10, 0.085, 0, 0.02), (1.50, 0.075, 0.075, 0, 0.02), (1.56, 0.070, 0.078, 0, 0.012), (1.66, 0.085, 0.10, 0, 0.0), (1.74, 0.08, 0.095, 0, 0.0)], 16).mat('canvas', '#25282a')
    m += slab(-0.055, -0.105, 1.615, 0.055, -0.07, 1.665, 0.014).mat('plastic', '#101214')
    m += helmet(tint, visor).at(0, 0.0, 1.645)
    return m


@prop('cell', lit='atlas', density=18, solid=None)
def cell(w=2.3, h=2.4, closed=1):
    """The front of a brig cell: bars, a sliding door, a food slot and a lock."""
    m = Mesh()
    for z0, z1 in ((0, 0.08), (h - 0.10, h)):
        m += slab(-w / 2, -0.03, z0, w / 2, 0.03, z1, 0.006).mat('paint_worn', '#8d9599').worn(1)
    dw = 0.85
    dx = -w / 2 + 0.55 if closed else -w / 2 + 0.55 + 0.75
    n = int(w / 0.105)
    for i in range(n + 1):
        x = -w / 2 + 0.02 + (w - 0.04) * i / n
        if -w / 2 + 0.52 < x < -w / 2 + 0.58 + dw:
            continue
        m += cyl(0.013, h - 0.15, 10, 0).at(x, 0, 0.07).mat('steel')
    for z in (0.75, 1.50):
        m += slab(-w / 2 + 0.6 + dw, -0.018, z, w / 2, 0.018, z + 0.05, 0.003).mat('paint_worn', '#8d9599')
    q = Mesh()
    for z in (0.02, 0.92, 1.12, 2.02):
        q += slab(0, -0.02, z, dw, 0.02, z + 0.05, 0.004).mat('paint_worn', '#a9b0ae').worn(1)
    for x in (0.0, dw - 0.05):
        q += slab(x, -0.02, 0.02, x + 0.05, 0.02, 2.07, 0.004).mat('paint_worn', '#a9b0ae').worn(1)
    for i in range(1, 8):
        q += cyl(0.013, 2.0, 10, 0).at(dw * i / 8, 0, 0.05).mat('steel')
    q += slab(dw - 0.20, -0.045, 0.94, dw + 0.0, 0.045, 1.15, 0.010).mat('steel_dark') + display('keypad', 0.07, 0.11, 1.2).at(dw - 0.13, -0.0465, 0.99) + led(dw - 0.05, -0.0465, 1.05, '#ff5a3c' if closed else '#59e38a', 0.009)
    q += slab(0.15, -0.03, 0.94, dw - 0.25, 0.03, 1.15, 0.004).mat('paint_worn', '#a9b0ae')
    m += q.at(dx, -0.045, 0.06)
    m += slab(-w / 2 + 0.4, -0.07, 2.14, w / 2, -0.03, 2.20, 0.006).mat('steel')
    solid = [[-w / 2, -0.05, 0, dx, 0.05, h], [dx, -0.07, 0, dx + dw, 0.0, h], [-w / 2 + 0.55 + dw, -0.05, 0, w / 2, 0.05, h]]
    return m, {'solid': solid if closed else [solid[0], solid[2]]}


@prop('hoist', solid=None)
def hoist(drop=1.0, tint='#c99a2e'):
    """A chain hoist hanging from the ceiling: z = the ceiling's height."""
    m = slab(-0.10, -0.06, -0.09, 0.10, 0.06, 0, 0.008).mat('steel_dark')
    m += box(0.30, 0.17, 0.20, 0.03, 2).at(0, 0, -0.34).mat('paint_worn', tint).worn(1) + cyl(0.09, 0.10, 16, 0.01).ry(90).at(0.14, 0, -0.24).mat('steel_dark')
    m += pipe([(0, 0, -0.14), (0, 0, -0.05)], 0.02, 0, 7).mat('steel')
    n = int(drop / 0.05)
    for i in range(n):
        m += torus(0.018, 0.005, 8, 4).scale(0.7, 1, 1.35).rx(90).rz(90 * (i % 2)).at(0, 0, -0.36 - 0.05 * i).mat('steel')
    z = -0.38 - drop
    m += box(0.08, 0.05, 0.11, 0.015).at(0, 0, z - 0.05).mat('paint_worn', tint)
    m += pipe([(0, 0, z - 0.05), (0, 0, z - 0.12), (0.05, 0, z - 0.17), (0.0, 0, z - 0.22), (-0.05, 0, z - 0.17), (-0.045, 0, z - 0.14)], 0.012, 0.03, 8).mat('steel')
    m += cable([(0.1, 0.05, -0.34), (0.14, 0.08, -0.9), (0.14, 0.08, -1.25)], 0.006) + box(0.06, 0.05, 0.17, 0.014).at(0.14, 0.08, -1.42).mat('plastic', '#c9a02a')
    return m


@prop('bomb_cart', solid='box')
def bomb_cart(tint='#c99a2e'):
    """A low cart for shells and stores."""
    m = slab(-0.55, -0.32, 0.20, 0.55, 0.32, 0.25, 0.006).mat('paint_worn', tint).worn(1)
    for x in (-0.42, 0.42):
        for s in (-1, 1):
            m += cyl(0.095, 0.05, 16, 0.01).rx(90).at(x, s * 0.27 + 0.025, 0.095).mat('rubber_flat') + cyl(0.05, 0.055, 12, 0.004).rx(90).at(x, s * 0.27 + 0.0275, 0.095).mat('steel')
    m += pipe([(-0.55, -0.24, 0.24), (-0.66, -0.24, 0.95), (-0.66, 0.24, 0.95), (-0.55, 0.24, 0.24)], 0.016, 0.06, 8).mat('steel')
    return m
