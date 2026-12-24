"""Kitchen, laundry, washroom and sickbay equipment."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, sweep, torus
from kit.parts import (bar_handle, bottle, cable, coat, collar, crate, flange, folded, front, gauge, grid, heap, hung, jar, knob, led, loft, monitor, oval, over_rail, rng, stack, switches, tin, upright_handle, valve, wobble)
from kit.scene import lamp, prop
from props.clutter import bowl, dishes, food, fork, glaze, plate


STEEL = '#eef0f0'

# ---- Galley --------------------------------------------------------------------------------------


def pan(r=0.13, h=0.06, tint=None, fill=None, handle=0.18, angle=0):
    m = lathe([(0, 0), (r * 0.9, 0), (r, 0.012), (r * 1.02, h), (r * 0.985, h), (r * 0.96, 0.014), (0, 0.008)], 20, 50).mat('steel_dark' if tint is None else 'steel', tint)
    if handle:
        m += bar([(r, 0, h * 0.8), (r + handle * 0.5, 0, h * 0.95), (r + handle, 0, h * 1.05)], 0.022, 0.008, 0.05).mat('steel_dark').rz(angle)
    if fill:
        m += lathe([(0, h * 0.62), (r * 0.98, h * 0.62)], 18).mat('leather', fill)
    return m


def pot(r=0.14, h=0.2, tint=STEEL, lid=True, fill=None):
    m = lathe([(0, 0), (r - 0.008, 0), (r, 0.008), (r, h), (r + 0.006, h + 0.004), (r - 0.004, h + 0.004), (r - 0.006, 0.01), (0, 0.01)], 22, 50).mat('steel', tint)
    for s in (-1, 1):
        m += pipe([(s * r, -0.035, h * 0.8), (s * (r + 0.04), -0.035, h * 0.82), (s * (r + 0.04), 0.035, h * 0.82), (s * r, 0.035, h * 0.8)], 0.006, 0.015, 6).mat('steel')
    if lid:
        m += lathe([(r + 0.004, 0), (r + 0.006, 0.005), (r * 0.6, 0.022), (0, 0.028)], 22, 50).at(0, 0, h + 0.003).mat('steel', tint)
        m += pipe([(-0.03, 0, h + 0.03), (-0.03, 0, h + 0.055), (0.03, 0, h + 0.055), (0.03, 0, h + 0.03)], 0.006, 0.015, 6).mat('steel_dark')
    elif fill:
        m += lathe([(0, h * 0.8), (r - 0.006, h * 0.8)], 20).mat('leather', fill)
    return m


@prop('range', lit='atlas', density=22, spots=[{'x': 0.0, 'y': -0.62, 'turn': 180, 'pose': 'cook'}])
def range_(w=1.5, seed=1):
    """A six-burner range with ovens under it and dinner on top."""
    g = rng(seed)
    d = 0.8
    m = slab(-w / 2, -d / 2, 0.12, w / 2, d / 2, 0.90, 0.008).mat('steel', STEEL)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.06, 0, w / 2 - 0.03, d / 2, 0.12, 0).mat('steel_dark')
    m += slab(-w / 2 - 0.005, -d / 2 - 0.02, 0.90, w / 2 + 0.005, d / 2, 0.925, 0.006).mat('steel_dark')
    n = 2
    for i in range(n):
        x = -w / 2 + w * (i + 0.5) / n
        ww = w / n - 0.05
        m += slab(x - ww / 2, -d / 2 - 0.03, 0.17, x + ww / 2, -d / 2, 0.70, 0.010).mat('steel', STEEL)
        m += slab(x - ww * 0.33, -d / 2 - 0.033, 0.30, x + ww * 0.33, -d / 2 - 0.028, 0.56, 0.003).mat('plastic', '#141516')
        m += slab(x - ww * 0.30, -d / 2 - 0.0345, 0.32, x + ww * 0.30, -d / 2 - 0.0325, 0.54, 0).glow('#ff9a3c', 0.30 if i == 0 else 0.02, 'always')
        m += bar_handle(ww * 0.86, 0.045, 0.011).at(x, -d / 2 - 0.03, 0.645)
    for i in range(7):
        m += knob(0.024, 0.032).at(-w / 2 + w * (i + 0.5) / 7, -d / 2 - 0.002, 0.80)
        m += led(-w / 2 + w * (i + 0.5) / 7, -d / 2 - 0.001, 0.85, '#ff9a3c' if i in (1, 2, 5) else '#4a4f52', 0.004, 2 if i in (1, 2, 5) else 0.1)
    cols = 3
    for i in range(cols):
        for j in range(2):
            x, y = -w / 2 + w * (i + 0.5) / cols, -d * 0.24 + j * d * 0.42
            hot = (i + j) % 2 == 0
            for r in (0.055, 0.09):
                m += torus(r, 0.006, 18, 5).at(x, y, 0.930).mat('steel_dark')
            if hot:
                m += torus(0.07, 0.004, 18, 5).at(x, y, 0.928).glow('#ff5a20', 2.0, 'always')
            for k in range(4):
                a = math.radians(45 + 90 * k)
                m += bar([(x + 0.035 * math.cos(a), y + 0.035 * math.sin(a), 0.941), (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), 0.941)], 0.010, 0.012, 0, 0.002).mat('steel_dark')
    tops = [(0, 1, pot(0.16, 0.26)), (1, 0, pan(0.14, 0.055, None, '#8a4a20', angle=-60)), (2, 1, pot(0.13, 0.17, '#c98a5a', False, '#a8371f')), (0, 0, pot(0.10, 0.12, STEEL, False, '#d9b45a'))]
    for i, j, q in tops:
        m += q.at(-w / 2 + w * (i + 0.5) / cols, -d * 0.24 + j * d * 0.42, 0.947)
    m += pipe([(-w / 2 + 0.03, -d / 2 - 0.02, 0.955), (-w / 2 + 0.03, -d / 2 - 0.05, 0.955), (w / 2 - 0.03, -d / 2 - 0.05, 0.955), (w / 2 - 0.03, -d / 2 - 0.02, 0.955)], 0.009, 0.02, 7).mat('steel')
    return m


@prop('hood', solid=None, lit='atlas', density=18)
def hood(w=1.7, h=0.55, ceil=0.85):
    """An extractor hood; put it at z = 1.95 with its back to the wall."""
    d = 0.95
    m = extrude([(0, 0), (-d, 0), (-d, 0.12), (-0.35, h), (0, h)], w, 0.004)
    p, n = m.p.copy(), m.n.copy()
    m.p = np.stack([p[:, 2] - w / 2, p[:, 0], p[:, 1]], 1)
    m.n = np.stack([n[:, 2], n[:, 0], n[:, 1]], 1)
    m.mat('steel', STEEL)
    for i in range(6):
        m += slab(-w / 2 + 0.06 + i * (w - 0.1) / 6, -d + 0.08, -0.012, -w / 2 + 0.02 + (i + 1) * (w - 0.1) / 6, -0.10, 0.004, 0.003).mat('perf', '#8d9396')
    m += slab(-w * 0.35, -d + 0.03, -0.010, w * 0.35, -d + 0.07, 0.0, 0).glow('#fff2dc', 5, 'always')
    m += slab(-0.16, -0.32, h, 0.16, 0, ceil, 0.006).mat('galv') + slab(-0.185, -0.345, ceil - 0.03, 0.185, 0, ceil, 0.003).mat('galv')
    m += slab(-w / 2, -d - 0.004, 0.035, w / 2, -d + 0.001, 0.075, 0).mat('steel_dark')
    return m, {'lamps': [lamp((0, -d + 0.05, -0.012), (w * 0.35, 0, 0), (0, 0.02, 0), '#fff2dc', 26, way='down')]}


@prop('prep_table', lit='atlas', density=22, spots=[{'x': 0.0, 'y': -0.58, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def prep_table(w=1.8, d=0.75, h=0.90, shelf=1, stuff=1, seed=1):
    g = rng(seed)
    m = slab(-w / 2, -d / 2, h - 0.035, w / 2, d / 2, h, 0.007).mat('steel', STEEL)
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        for y in (-d / 2 + 0.05, d / 2 - 0.05):
            m += cyl(0.020, h - 0.035, 12, 0.003).at(x, y, 0).mat('steel')
    if shelf:
        m += slab(-w / 2 + 0.03, -d / 2 + 0.03, 0.22, w / 2 - 0.03, d / 2 - 0.03, 0.245, 0.004).mat('steel', STEEL)
        x = -w / 2 + 0.22
        while x < w / 2 - 0.15:
            q = [lambda: pot(0.13, 0.2), lambda: crate(0.36, 0.42, 0.22, '#6d6f6a', False), lambda: bowl(0.16, 0.11, '#d8dcdc'), lambda: pot(0.10, 0.14, '#c98a5a')][int(g.integers(4))]()
            m += q.at(x, 0, 0.245)
            x += 0.38
    if stuff:
        m += slab(-0.24, -0.20, h, 0.20, 0.10, h + 0.022, 0.005).mat('wood', '#e0bb95')
        for i in range(8):
            m += cyl(0.016, 0.005, 10, 0).rx(g.uniform(-50, 50)).at(-0.16 + 0.035 * i, g.uniform(-0.12, -0.02), h + 0.026).mat('leather', '#d2702a')
        for i in range(3):
            m += wobble(stack([(0, 0.008, 0.008), (0.03, 0.020, 0.020), (0.16, 0.010, 0.010), (0.18, 0.002, 0.002)], 10), i, 0.001, 50).rx(90).rz(g.uniform(-30, 30)).at(0.05 + 0.04 * i, 0.05, h + 0.044).mat('leather', '#d2702a')
        m += slab(-0.11, -0.165, h + 0.022, 0.06, -0.125, h + 0.026, 0.001).rz(4).mat('steel') + slab(0.06, -0.16, h + 0.022, 0.17, -0.132, h + 0.044, 0.006).rz(4).mat('plastic', '#1d1f21')
        m += bowl(0.13, 0.09, '#d8dcdc').at(-w / 2 + 0.30, 0.05, h)
        m += lathe([(0, 0.05), (0.09, 0.06), (0.115, 0.065)], 14).at(-w / 2 + 0.30, 0.05, h).mat('leather', '#5d7a3c')
        for i in range(4):
            a = 1.6 * i
            m += wobble(sphere(0.036, 12), i, 0.002, 30).at(w / 2 - 0.35 + 0.06 * math.cos(a), 0.05 + 0.06 * math.sin(a), h + 0.036).mat('leather', '#b3392a' if i % 2 else '#c9a24a')
    return m


@prop('sink_unit', lit='atlas', density=22, spots=[{'x': 0.0, 'y': -0.55, 'turn': 180, 'pose': 'wash'}])
def sink_unit(w=1.4, d=0.65, bowls=2, dirty=1, h=0.90):
    m = Mesh()
    n = int(bowls)
    bw = min(0.5, w / n - 0.12)
    holes = [[(x, y) for x, y in rrect(bw, d - 0.22, 0.05, 3)] for _ in range(n)]
    cx = [-w / 2 + w * (i + 0.5) / n for i in range(n)]
    holes = [[(a + c, b - 0.02) for a, b in q] for q, c in zip(holes, cx)]
    m += extrude(rrect(w, d, 0.02, 2), 0.03, 0.005, holes).at(0, 0, h - 0.03).mat('steel', STEEL)
    for c in cx:
        ring = [np.c_[np.array(rrect(bw * k, (d - 0.22) * k, 0.05, 3)) + [c, -0.02], np.full(16, z)] for k, z in ((1.0, h - 0.002), (0.97, h - 0.20), (0.90, h - 0.22))]
        q = loft(ring[::-1], False, 50)
        q.t = q.t[:, ::-1]
        q.n = -q.n
        m += q.mat('steel', STEEL)
        m += plane(bw * 0.9, (d - 0.22) * 0.9).at(c, -0.02, h - 0.2195).mat('steel', STEEL)
        m += cyl(0.03, 0.004, 14, 0).at(c, -0.02, h - 0.219).mat('steel_dark')
        m += pipe([(c, d / 2 - 0.05, h), (c, d / 2 - 0.05, h + 0.30), (c, 0.02, h + 0.30), (c, 0.02, h + 0.22)], 0.012, 0.09, 10).mat('steel')
        for s in (-1, 1):
            m += cyl(0.016, 0.035, 12, 0.003).at(c + s * 0.09, d / 2 - 0.05, h).mat('steel')
            m += bar([(c + s * 0.09, d / 2 - 0.05, h + 0.038), (c + s * 0.09, d / 2 - 0.11, h + 0.045)], 0.012, 0.007).mat('steel')
    m += slab(-w / 2 + 0.02, -d / 2 + 0.03, 0.10, w / 2 - 0.02, d / 2, h - 0.23, 0.004).mat('steel', STEEL)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.03, h - 0.23, w / 2 - 0.02, -d / 2 + 0.045, h - 0.03, 0.002).mat('steel', STEEL)
    for i in range(2 * n):
        m += front(w / (2 * n) - 0.035, h - 0.40, STEEL, 'steel', handle='right' if i % 2 == 0 else 'left').at(-w / 2 + 0.03 + i * (w - 0.04) / (2 * n), -d / 2 + 0.03, 0.14)
    m += slab(-w / 2 + 0.04, -d / 2 + 0.08, 0, w / 2 - 0.04, d / 2, 0.10, 0).mat('steel_dark')
    m += slab(-w / 2, d / 2 - 0.012, h, w / 2, d / 2, h + 0.12, 0.003).mat('steel', STEEL)
    if dirty:
        m += dishes(3, 5).at(cx[0], -0.04, h - 0.21)
        m += bottle(0.2, 0.03, '#3f9a6a', '#e6e6e6').at(w / 2 - 0.08, d / 2 - 0.08, h)
        m += box(0.10, 0.07, 0.03, 0.006).at(-w / 2 + 0.07, -d / 2 + 0.08, h).mat('foam', '#d9c23a')
    return m


@prop('fridge', lit='atlas', density=18)
def fridge(w=1.3, h=2.05, d=0.8, doors=2, seed=1):
    g = rng(seed)
    m = slab(-w / 2, -d / 2 + 0.05, 0.12, w / 2, d / 2, h, 0.008).mat('steel', STEEL)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.08, 0, w / 2 - 0.02, d / 2, 0.12, 0).mat('steel_dark')
    n = int(doors)
    for i in range(n):
        x = -w / 2 + 0.005 + i * (w - 0.01) / n
        ww = (w - 0.01) / n - 0.008
        m += box(ww, 0.055, h - 0.36, 0.012).at(x + ww / 2, -d / 2 + 0.028, 0.14).mat('steel', STEEL)
        m += upright_handle(0.5, 0.05, 0.011).at(x + (ww - 0.06 if i % 2 == 0 else 0.06), -d / 2, 0.85)
        for _ in range(int(g.integers(1, 4))):
            name = [f'paper:{int(g.integers(1, 25))}', f'photo:{int(g.integers(1, 17))}', f'sticker:{int(g.integers(1, 17))}'][int(g.integers(3))]
            k = decal(name)
            if len(k.p):
                s = min(1, 0.2 / k.size[2])
                m += k.scale(s).ry(g.uniform(-6, 6)).at(x + ww * g.uniform(0.35, 0.65), -d / 2 - 0.001, g.uniform(1.0, 1.5))
    m += slab(-w / 2, -d / 2 + 0.01, h - 0.20, w / 2, -d / 2 + 0.05, h, 0.005).mat('steel', STEEL)
    m += display('temp', 0.16, 0.08, 1.4).at(w * 0.3, -d / 2 + 0.008, h - 0.14)
    for i in range(9):
        m += slab(-w * 0.42, -d / 2 + 0.008, h - 0.17 + i * 0.016, w * 0.1, -d / 2 + 0.0105, h - 0.162 + i * 0.016, 0).mat('steel_dark').thin()
    return m


@prop('pot_rack', solid=None)
def pot_rack(w=1.6, seed=1, ceil=0.7):
    """Pots and pans on hooks, hanging from the ceiling: put it at z = 2.1."""
    g = rng(seed)
    m = Mesh()
    for y in (-0.18, 0.18):
        m += pipe([(-w / 2, y, 0), (w / 2, y, 0)], 0.012, 0, 8).mat('steel')
    for x in (-w / 2, 0, w / 2):
        m += pipe([(x, -0.18, 0), (x, 0.18, 0)], 0.010, 0, 7).mat('steel')
    for x in (-w * 0.42, w * 0.42):
        m += pipe([(x, 0, 0), (x, 0, ceil)], 0.008, 0, 6).mat('steel') + collar(0.012).at(x, 0, ceil)
    n = int(w / 0.23)
    for i in range(n):
        x, y = -w / 2 + w * (i + 0.5) / n, -0.18 if i % 2 else 0.18
        m += pipe([(x, y, 0.012), (x + 0.012, y, 0.03), (x + 0.02, y, 0.0), (x, y, -0.03), (x - 0.01, y, -0.05), (x, y, -0.06)], 0.003, 0.012, 5).mat('steel')
        k = g.integers(3)
        if k < 2:
            r = g.uniform(0.09, 0.14)
            q = pan(r, 0.06, None if k else '#d79a68', None, 0.17).ry(90).at(0, 0, -(r + 0.23) + 0.0)
            m += q.rz(g.uniform(-30, 30)).at(x, y, -0.02)
        else:  # a ladle or whisk
            q = pipe([(0, 0, -0.06), (0, 0, -0.32)], 0.005, 0, 6).mat('steel') + lathe([(0, 0), (0.035, 0.012), (0.042, 0.035), (0.039, 0.035), (0, 0.004)], 14).at(0, -0.03, -0.36).mat('steel')
            m += q.rz(g.uniform(0, 90)).at(x, y, 0)
    return m


@prop('utensils', solid=None)
def utensils(w=0.9, seed=1):
    """A wall rail of knives and tools. Put it at z = 1.45."""
    g = rng(seed)
    m = slab(-w / 2, -0.018, -0.02, w / 2, 0, 0.02, 0.003).mat('steel_dark')
    x = -w / 2 + 0.05
    while x < w / 2 - 0.03:
        k = g.random()
        if k < 0.55:
            L = g.uniform(0.12, 0.24)
            m += extrude([(-0.014, 0), (0.016, 0), (0.014, -L * 0.8), (-0.014, -L)], 0.002, 0.0004).rx(90).at(x, -0.018, 0.012).mat('steel')
            m += slab(x - 0.012, -0.030, 0.012, x + 0.012, -0.012, 0.13, 0.005).mat('plastic' if k < 0.4 else 'wood', '#1d1f21' if k < 0.4 else '#8a5a3a')
        else:
            m += pipe([(x, -0.024, 0.03), (x, -0.024, -0.2)], 0.0045, 0, 6).mat('steel')
            m += slab(x - 0.032, -0.027, -0.29, x + 0.032, -0.022, -0.19, 0.002).mat('steel')
        x += g.uniform(0.055, 0.085)
    return m


@prop('mixer', solid='box')
def mixer(tint='#b9bfc0'):
    """A floor-standing dough mixer."""
    m = slab(-0.24, -0.30, 0, 0.24, 0.24, 0.07, 0.015).mat('paint_worn', tint)
    m += stack([(0.07, 0.11, 0.09, 0, 0.14, 4), (0.8, 0.10, 0.085, 0, 0.14, 4), (0.95, 0.115, 0.12, 0, 0.10, 4)], 18).mat('paint_worn', tint)
    m += box(0.25, 0.58, 0.25, 0.05, 2).at(0, -0.06, 0.92).mat('paint_worn', tint)
    m += lathe([(0, 0), (0.12, 0), (0.17, 0.05), (0.205, 0.30), (0.215, 0.305), (0.198, 0.300), (0.16, 0.06), (0, 0.01)], 24, 50).at(0, -0.16, 0.42).mat('steel', STEEL)
    for s in (-1, 1):
        m += bar([(s * 0.10, 0.08, 0.60), (s * 0.23, 0.0, 0.60), (s * 0.23, -0.16, 0.60)], 0.03, 0.03, 0.05).mat('paint_worn', tint)
    m += cyl(0.018, 0.22, 10).at(0, -0.16, 0.72).mat('steel')
    m += torus(0.09, 0.008, 18, 6).ry(90).scale(0.6, 1, 1.25).at(0, -0.16, 0.63).mat('steel')
    m += knob(0.022, 0.02).rz(90).at(0.125, -0.1, 1.05) + led(0.05, -0.352, 1.06)
    return m


@prop('coffee_machine', solid=None)
def coffee_machine(tint='#8a2f26'):
    """The most important machine aboard: twin-group espresso, brass and red enamel."""
    m = slab(-0.36, -0.24, 0.06, 0.36, 0.24, 0.14, 0.014).mat('steel', STEEL)
    for x in (-0.31, 0.31):
        for y in (-0.19, 0.19):
            m += cyl(0.022, 0.06, 10, 0.004).at(x, y, 0).mat('rubber_flat')
    m += slab(-0.34, -0.235, 0.14, 0.34, -0.03, 0.146, 0).mat('perf', '#6d7376')
    m += slab(-0.35, 0.0, 0.14, 0.35, 0.24, 0.50, 0.02, 2).mat('paint', tint)
    m += slab(-0.37, -0.17, 0.36, 0.37, 0.25, 0.52, 0.035, 3).mat('paint', tint)
    m += slab(-0.36, -0.172, 0.425, 0.36, -0.166, 0.44, 0).mat('brass')
    m += slab(-0.30, -0.06, 0.52, 0.30, 0.20, 0.535, 0.004).mat('steel', STEEL)
    for x in (-0.17, 0.17):
        m += cyl(0.042, 0.06, 18, 0.006).at(x, -0.115, 0.30).mat('steel')
        m += cyl(0.036, 0.03, 18, 0.004).at(x, -0.115, 0.275).mat('steel_dark')
        m += pipe([(x, -0.15, 0.288), (x, -0.27, 0.275)], 0.013, 0, 8).mat('plastic', '#17181a')
        m += gauge(0.026).at(x, -0.171, 0.475)
    for s in (-1, 1):
        m += pipe([(s * 0.31, -0.14, 0.38), (s * 0.31, -0.20, 0.36), (s * 0.29, -0.21, 0.20)], 0.006, 0.05, 7).mat('steel')
        m += knob(0.018, 0.028, 'plastic', '#17181a').at(s * 0.31, -0.168, 0.47)
    for i in range(3):
        m += led(-0.03 + 0.03 * i, -0.170, 0.475, ['#59e38a', '#ffb040', '#59e38a'][i], 0.006)
    # Cups warming on top, one filling under the spout.
    for i in range(5):
        for k in range(2):
            if (i, k) != (4, 1):
                m += bowl(0.036, 0.055, '#ece7da').rx(180).at(-0.22 + 0.095 * i, 0.02 + 0.10 * k, 0.590)
    m += bowl(0.036, 0.055, '#ece7da').at(-0.17, -0.12, 0.146) + lathe([(0, 0), (0.030, 0)], 12).at(-0.17, -0.12, 0.185).mat('leather', '#3a1d0e')
    return m


@prop('urn', solid=None)
def urn(tint='#c9ccc8', label='label:tea'):
    m = lathe([(0, 0.0), (0.13, 0), (0.135, 0.03), (0.125, 0.05), (0.13, 0.06), (0.13, 0.36), (0.125, 0.372), (0.10, 0.395), (0.02, 0.41), (0, 0.41)], 24, 40).mat('steel', tint)
    m += cyl(0.018, 0.028, 10, 0.006).at(0, 0, 0.41).mat('plastic', '#17181a')
    m += pipe([(0, -0.125, 0.10), (0, -0.17, 0.10), (0, -0.17, 0.075)], 0.010, 0.01, 8).mat('steel') + bar([(0, -0.165, 0.112), (0, -0.165, 0.15)], 0.014, 0.008).mat('plastic', '#17181a')
    m += decal(label, h=0.05).at(0, -0.1315, 0.22)
    return m


@prop('mug_rack', solid=None)
def mug_rack(n=10, seed=1, w=0.8):
    """Everyone's own mug on a wooden rail with names under them. Put it at z = 1.35."""
    g = rng(seed)
    cs = ['#e8e4d8', '#2f5f86', '#a8332a', '#d2a83a', '#3f7a4a', '#5a3a55', '#1d1f21', '#c9772a', '#8fa39b']
    from props.reference import mug

    m = Mesh()
    rows = 2
    per = int(n) // rows
    for r in range(rows):
        z = r * 0.17
        m += slab(-w / 2, -0.02, z + 0.06, w / 2, 0, z + 0.115, 0.004).mat('wood', '#c9a27c')
        for i in range(per):
            x = -w / 2 + w * (i + 0.5) / per
            m += pipe([(x, -0.02, z + 0.085), (x, -0.06, z + 0.082), (x, -0.066, z + 0.098)], 0.004, 0.01, 6).mat('brass')
            if g.random() < 0.8:
                q = mug(cs[int(g.integers(len(cs)))], 0)
                q.p = q.p * 0.92
                m += q.rz(90).ry(0).rx(0).at(0, -0.062 + 0.066, 0).rz(g.uniform(-25, 25)).at(x, -0.064, z + 0.012 - 0.022)
            m += slab(x - 0.028, -0.0212, z + 0.064, x + 0.028, -0.0195, z + 0.078, 0).mat('paper', '#efe9d8').thin()
    return m


@prop('serving_counter', lit='atlas', density=20, spots=[{'x': 0.6, 'y': 0.62, 'turn': 0, 'pose': 'cook'}])
def serving_counter(w=3.0, d=0.8, seed=1):
    """Hot counter: food in wells under heat lamps, a sneeze guard, a tray rail in front."""
    g = rng(seed)
    m = slab(-w / 2, -d / 2 + 0.05, 0.12, w / 2, d / 2, 0.80, 0.006).mat('steel', STEEL)
    m += slab(-w / 2 + 0.01, -d / 2 + 0.055, 0.79, w / 2 - 0.01, -d / 2 + 0.07, 0.89, 0.002).mat('steel', STEEL) + slab(-w / 2 + 0.01, d / 2 - 0.02, 0.79, w / 2 - 0.01, d / 2 - 0.005, 0.89, 0.002).mat('steel', STEEL)
    for s in (-1, 1):
        m += slab(s * (w / 2 - 0.0125) - 0.0075, -d / 2 + 0.055, 0.79, s * (w / 2 - 0.0125) + 0.0075, d / 2 - 0.005, 0.89, 0.002).mat('steel', STEEL)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.10, 0, w / 2 - 0.03, d / 2 - 0.05, 0.12, 0).mat('steel_dark')
    k = max(2, round(w / 0.9))
    for i in range(k):
        m += box(w / k - 0.03, 0.02, 0.66, 0.006).at(-w / 2 + w * (i + 0.5) / k, -d / 2 + 0.045, 0.17).mat('planks')
    n = max(3, int(w / 0.46))
    wells = [(-w / 2 + w * (i + 0.5) / n) for i in range(n)]
    holes = [[(a + x, b + 0.05) for a, b in rrect(w / n - 0.08, 0.40, 0.02, 2)] for x in wells]
    m += extrude(rrect(w + 0.02, d, 0.02, 2), 0.035, 0.006, holes).at(0, 0, 0.88).mat('steel', STEEL)
    foods = [('#7a4322', '#c2703a'), ('#d9d0b8', '#c9b98a'), ('#5d7a3c', '#7d9a4a'), ('#c98a3a', '#e0b45a'), ('#a8371f', '#d2702a'), ('#8a6a3a', '#b98a4a'), ('#d6b05a', '#e6cf8a')]
    for i, x in enumerate(wells):
        a, b = foods[int(g.integers(len(foods)))]
        gw = w / n - 0.09

        def f(u, v, g=rng(seed * 31 + i)):
            z = 0.868 + 0.02 * np.sin(u * 9 + i) * np.sin(v * 7 + i * 2) + 0.012 * np.sin(u * 31 + v * 27)
            return x + (u - 0.5) * gw, 0.05 + (v - 0.5) * 0.39, z

        m += grid(f, 9, 9, both=False).mat('leather', a)
        for _ in range(12):
            m += box(0.03, 0.022, 0.018, 0.007).rz(g.uniform(0, 180)).rx(g.uniform(-20, 20)).at(x + g.uniform(-0.4, 0.4) * gw, 0.05 + g.uniform(-0.15, 0.15), 0.882).mat('leather', b)
        if g.random() < 0.7:
            m += pipe([(x + 0.02, 0.0, 0.875), (x + 0.10, 0.18, 1.02)], 0.005, 0, 6).mat('steel')
    # Tray rail.
    for y in (-d / 2 - 0.10, -d / 2 - 0.18, -d / 2 - 0.26):
        m += pipe([(-w / 2 + 0.05, y, 0.84), (w / 2 - 0.05, y, 0.84)], 0.011, 0, 8).mat('steel')
    for x in np.linspace(-w / 2 + 0.15, w / 2 - 0.15, k + 1):
        m += bar([(x, -d / 2 + 0.05, 0.80), (x, -d / 2 - 0.28, 0.815)], 0.02, 0.012).mat('steel')
        m += pipe([(x, -d / 2 + 0.10, 0.91), (x, -d / 2 + 0.10, 1.35)], 0.012, 0, 8).mat('steel')
    m += slab(-w / 2 + 0.05, -d / 2 + 0.03, 1.35, w / 2 - 0.05, -d / 2 + 0.36, 1.37, 0.004).mat('steel', STEEL)
    m += sheet(w - 0.2, 0.32).rx(18).at(0, -d / 2 + 0.03, 1.03).mat('glass', '#e6f2f0')
    ls = []
    for i, x in enumerate(wells):
        m += lathe([(0.02, 0.09), (0.03, 0.06), (0.075, 0.0), (0.072, 0.0), (0.02, 0.055)], 16, 40).at(x, -d / 2 + 0.24, 1.255).mat('brass')
        m += sphere(0.03, 10).at(x, -d / 2 + 0.24, 1.268).glow('#ffb46a', 8, 'always')
    ls.append(lamp((0, -d / 2 + 0.24, 1.25), (w / 2 - 0.15, 0, 0), (0, 0.06, 0), '#ffb46a', 7, way='down'))
    return m, {'lamps': ls, 'solid': [[-w / 2, -d / 2 - 0.28, 0, w / 2, d / 2, 1.0]]}


@prop('counter', lit='atlas', density=20)
def counter(w=2.0, d=0.65, h=0.92, tint='#8f6a58', top='#d8cfb8', seed=1, mat='paint', top_mat='laminate'):
    """Base cupboards with a worktop."""
    g = rng(seed)
    m = slab(-w / 2, -d / 2 + 0.025, 0.10, w / 2, d / 2, h - 0.035, 0.004).mat(mat, tint)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.08, 0, w / 2 - 0.02, d / 2, 0.10, 0).mat('steel_dark')
    m += slab(-w / 2 - 0.01, -d / 2 - 0.015, h - 0.035, w / 2 + 0.01, d / 2, h, 0.008).mat(top_mat, top)
    n = max(1, round(w / 0.5))
    ww = w / n
    for i in range(n):
        x = -w / 2 + i * ww + 0.003
        if g.random() < 0.3:
            z = 0.11
            for hh in (0.26, 0.24, 0.24):
                m += front(ww - 0.006, hh - 0.006, tint, mat).at(x, -d / 2 + 0.025, z)
                z += hh
        else:
            m += front(ww - 0.006, h - 0.155, tint, mat, handle='right' if i % 2 == 0 else 'left').at(x, -d / 2 + 0.025, 0.11)
    return m


@prop('wall_cupboard', solid=None, lit='atlas', density=20)
def wall_cupboard(w=1.2, h=0.6, d=0.34, tint='#8f6a58', mat='paint'):
    m = slab(-w / 2, -d + 0.02, 0, w / 2, 0, h, 0.004).mat(mat, tint)
    n = max(1, round(w / 0.45))
    for i in range(n):
        m += front(w / n - 0.006, h - 0.01, tint, mat, handle=None).at(-w / 2 + i * w / n + 0.003, -d + 0.02, 0.005)
        m += bar_handle(0.10).at(-w / 2 + (i + 0.5) * w / n, -d + 0.002, 0.05)
    return m


@prop('vending', lit='atlas', density=20)
def vending(seed=1, tint='#3d5a6b', d=0.72):
    g = rng(seed)
    w, h = 0.86, 1.86
    m = slab(-w / 2, -d / 2 + 0.03, 0.08, w / 2, d / 2, h, 0.012).mat('paint', tint).worn(0.5)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.08, 0, w / 2 - 0.03, d / 2, 0.08, 0).mat('steel_dark')
    gw = 0.56
    m += slab(-w / 2 + 0.02, -d / 2, 0.10, -w / 2 + 0.05, -d / 2 + 0.03, h - 0.02, 0.004).mat('steel_dark')
    m += slab(-w / 2 + 0.05 + gw, -d / 2, 0.10, w / 2 - 0.02, -d / 2 + 0.03, h - 0.02, 0.008).mat('paint', '#25292c')
    m += slab(-w / 2 + 0.05, -d / 2, 0.10, -w / 2 + 0.05 + gw, -d / 2 + 0.03, 0.44, 0.006).mat('paint', '#25292c')
    m += slab(-w / 2 + 0.05, -d / 2 + 0.029, 0.44, -w / 2 + 0.05 + gw, -d / 2 + 0.0305, h - 0.05, 0).mat('paint', '#e6e6e0')
    for r in range(5):
        z = 0.50 + r * 0.255
        m += slab(-w / 2 + 0.05, -d / 2 + 0.002, z - 0.022, -w / 2 + 0.05 + gw, -d / 2 + 0.03, z - 0.004, 0).mat('steel')
        for c in range(5):
            col = ['#b3392a', '#2f5f86', '#d2a83a', '#3f7a4a', '#7a4a7a', '#d2702a'][int(g.integers(6))]
            x = -w / 2 + 0.105 + c * 0.108
            m += (box(0.075, 0.022, g.uniform(0.10, 0.16), 0.006) if r % 2 else cyl(0.030, 0.125, 12, 0.004).scale(1, 0.4, 1)).at(x, -d / 2 + 0.016, z).mat('plastic', col)
    m += sheet(gw, h - 0.49).at(-w / 2 + 0.05 + gw / 2, -d / 2 - 0.002, 0.44).mat('glass')
    m += display('vend', 0.17, 0.106, 1.5).at(w / 2 - 0.13, -d / 2 - 0.002, 1.42)
    m += switches(3, 4, 0.12, 0.16, 3, 0.0).at(w / 2 - 0.13, -d / 2 - 0.001, 1.18)
    m += slab(-w / 2 + 0.14, -d / 2 - 0.004, 0.18, -w / 2 + 0.52, -d / 2 + 0.002, 0.34, 0.004).mat('plastic', '#0f1011')
    m += slab(-w / 2 + 0.05, -d / 2 - 0.001, h - 0.05, -w / 2 + 0.05 + gw, -d / 2 + 0.02, h - 0.03, 0).glow('#eaf4ff', 4, 'always')
    return m, {'lamps': [lamp((-w / 2 + 0.05 + gw / 2, -d / 2 - 0.02, 1.1), (gw / 2, 0, 0), (0, 0, 0.6), '#e6f0ff', 0.9, way='front')]}


# ---- Laundry -------------------------------------------------------------------------------------


@prop('washer', lit='atlas', density=22, spots=[{'x': 0.0, 'y': -0.68, 'turn': 180, 'pose': 'work'}])
def washer(tint='#dfe3e2', seed=1, dryer=0, stacked=0):
    m = Mesh()
    g = rng(seed)
    for lv in range(1 + int(stacked)):
        z = lv * 0.93
        m += slab(-0.33, -0.33, z + 0.03, 0.33, 0.35, z + 0.92, 0.012).mat('paint', tint).worn(0.3)
        m += slab(-0.31, -0.30, z, 0.31, 0.33, z + 0.03, 0).mat('steel_dark')
        m += torus(0.205, 0.026, 28, 8).rx(90).at(0, -0.335, z + 0.44).mat('steel')
        load = heap(0.30, 0.22, 0.10, seed + lv, ['#5d6b52', '#39434d', '#d8d4c8'][int(g.integers(3))]).rx(35).at(0, -0.285, z + 0.35)
        m += cyl(0.185, 0.003, 26, 0).rx(90).at(0, -0.3315, z + 0.44).mat('steel_dark')
        m += load.scale(1, 0.25, 1).at(0, -0.262, 0)
        m += lathe([(0.185, 0.0), (0.16, 0.035), (0.08, 0.055), (0, 0.060)], 24, 80).rx(90).at(0, -0.340, z + 0.44).mat('glass', '#cfdde0')
        m += slab(0.215, -0.372, z + 0.40, 0.245, -0.335, z + 0.48, 0.006).mat('plastic', '#2a2d30')
        m += slab(-0.325, -0.338, z + 0.76, 0.325, -0.325, z + 0.905, 0.004).mat('plastic', '#cfd4d3' if not dryer else '#c4cdd0')
        m += knob(0.032, 0.025, 'plastic', '#4a4f52').at(-0.20 if not dryer else 0.2, -0.337, z + 0.832)
        m += display('washer', 0.14, 0.070, 1.3).at(0.02, -0.3395, z + 0.80)
        for i in range(4):
            m += slab(0.13 + 0.04 * i, -0.342, z + 0.822, 0.155 + 0.04 * i, -0.336, z + 0.842, 0.002).mat('plastic', '#8f979a')
    return m


@prop('laundry_cart', solid='box')
def laundry_cart(seed=1, tint='#c9c3b0'):
    m = Mesh()
    for x in (-0.40, 0.40):
        for y in (-0.24, 0.24):
            m += pipe([(x, y, 0.10), (x, y, 0.86)], 0.013, 0, 7).mat('steel')
            m += cyl(0.045, 0.03, 12, 0.006).rx(90).at(x, y + 0.015, 0.045).mat('rubber_flat')
    for z in (0.12, 0.84):
        m += sweep([(-0.40, -0.24, z), (0.40, -0.24, z), (0.40, 0.24, z), (-0.40, 0.24, z), (-0.40, -0.24, z)], circle(0.012, 7), caps=False).mat('steel')
    rings = [np.c_[np.array(rrect(0.78 * k, 0.46 * k, 0.06, 4)), np.full(20, z)] for k, z in ((0.92, 0.14), (1.0, 0.30), (0.98, 0.84))]
    q = loft(rings, False, 60)
    i = q.copy()
    i.t = i.t[:, ::-1]
    i.n = -i.n
    i.p[:, :2] *= 0.985
    m += (q + i).mat('canvas', tint)
    g = rng(seed)
    for k in range(4):
        m += heap(0.42, 0.34, 0.22, seed * 7 + k, ['#d8d4c8', '#5d6b52', '#39434d', '#8fa39b', '#7a5140'][int(g.integers(5))]).at(g.uniform(-0.16, 0.16), g.uniform(-0.06, 0.06), 0.62 + 0.05 * k)
    return m


@prop('ironing_board', solid=[[-0.65, -0.2, 0, 0.65, 0.2, 0.95]], spots=[{'x': 0.0, 'y': -0.46, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def ironing_board(shirt='#8fa3b0'):
    m = extrude([(-0.62, -0.17), (0.35, -0.19), (0.55, -0.12), (0.66, 0), (0.55, 0.12), (0.35, 0.19), (-0.62, 0.17)], 0.035, 0.012).at(0, 0, 0.87).mat('canvas', '#a9b7bd')
    for s in (-1, 1):
        m += pipe([(s * 0.40, -0.20, 0.01), (s * 0.40, 0.20, 0.01)], 0.011, 0, 7).mat('steel')
        m += pipe([(s * 0.40, s * 0.05, 0.01), (-s * 0.36, s * 0.05, 0.865)], 0.011, 0, 7).mat('steel')
    m += grid(lambda u, v: ((u - 0.5) * 0.62, (v - 0.5) * 0.46, 0.912 - 0.28 * np.clip(np.abs(v - 0.5) * 2 - 0.78, 0, 1) * 2 + 0.003 * np.sin(u * 17 + v * 5)), 12, 12, thick=0.004).at(-0.05, 0, 0).mat('cloth', shirt)
    q = extrude([(-0.055, -0.05), (0.04, -0.05), (0.11, 0), (0.04, 0.05), (-0.055, 0.05)], 0.02, 0.004).mat('steel')
    q += extrude([(-0.05, -0.045), (0.035, -0.045), (0.09, 0), (0.035, 0.045), (-0.05, 0.045)], 0.04, 0.014).at(0, 0, 0.02).mat('plastic', '#2f5f86')
    q += pipe([(-0.04, 0, 0.055), (-0.045, 0, 0.11), (0.05, 0, 0.11), (0.055, 0, 0.055)], 0.012, 0.03, 7).mat('plastic', '#1d1f21')
    m += q.rz(-155).at(0.36, 0.02, 0.905)
    return m


@prop('clothes_line', solid=None)
def clothes_line(w=2.2, seed=1):
    """Washing pegged on a line. Hang it at z = 2.0, along the wall or across a corner."""
    g = rng(seed)
    m = pipe([(-w / 2, 0, 0), (0, 0, -0.04), (w / 2, 0, 0)], 0.003, 0.6, 5, False).mat('canvas', '#d8d4c8')
    x = -w / 2 + 0.12
    while x < w / 2 - 0.2:
        k = g.integers(4)
        c = ['#d8d4c8', '#5d6b52', '#39434d', '#8fa39b', '#b9603f', '#c9b08a'][int(g.integers(6))]
        if k == 0:  # socks
            for i in range(2):
                m += stack([(-0.34, 0.03, 0.05, 0, -0.05), (-0.30, 0.03, 0.055, 0, -0.03), (-0.26, 0.03, 0.035, 0, 0.0), (0, 0.034, 0.030, 0, 0)], 10).scale(1, 0.5, 1).at(x + 0.03 + 0.09 * i, 0, -0.035).mat('cloth', c)
            ww = 0.18
        elif k == 1:
            ww = 0.42
            m += hung(ww, 0.62, int(g.integers(999)), c, 'cloth', 2, 0.03).at(x + ww / 2, 0, -0.03)
        else:  # shirt
            ww = 0.50
            m += hung(0.42, 0.62, int(g.integers(999)), c, 'cloth', 2, 0.035).at(x + ww / 2, 0, -0.03)
            for s in (-1, 1):
                m += hung(0.15, 0.24, int(g.integers(999)), c, 'cloth', 1, 0.02).ry(s * -28).at(x + ww / 2 + s * 0.235, 0, -0.035)
        for q in (0.05, ww - 0.05):
            m += slab(x + q - 0.005, -0.008, -0.05, x + q + 0.005, 0.008, 0.025, 0.002).mat('wood', '#e0bb95')
        x += ww + g.uniform(0.06, 0.16)
    return m


# ---- Washroom ------------------------------------------------------------------------------------


@prop('washbasins', lit='atlas', density=22)
def washbasins(n=3, tint='#dfe4e1', seed=1, pitch=0.72):
    """Basins in a counter with a lit mirror over them, and everybody's toothbrush."""
    g = rng(seed)
    n = int(n)
    w, d = n * pitch, 0.52
    cx = [-w / 2 + pitch * (i + 0.5) for i in range(n)]
    holes = [[(a + c, b - 0.03) for a, b in [(0.205 * math.cos(t), 0.155 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]] for c in cx]
    m = extrude(rrect(w, d, 0.03, 3), 0.04, 0.008, holes).at(0, 0, 0.82).mat('laminate', '#c9ccc4')
    for i, c in enumerate(cx):
        q = lathe([(0.0, -0.11), (0.06, -0.108), (0.14, -0.08), (0.185, -0.03), (0.205, 0.006), (0.216, 0.012), (0.222, 0.006), (0.205, 0.0)], 24, 60).scale(1, 0.757, 1).at(c, -0.03, 0.857)
        if q.n[q.p[:, 2] < 0.80][:, 2].mean() < 0:
            q.t = q.t[:, ::-1]
            q.n = -q.n
        m += glaze(q, '#f2f4f2')
        m += cyl(0.018, 0.002, 12, 0).at(c, -0.03, 0.7505).mat('steel')
        m += pipe([(c, d / 2 - 0.08, 0.86), (c, d / 2 - 0.08, 1.0), (c, 0.02, 0.985)], 0.013, 0.05, 9).mat('steel')
        m += bar([(c, d / 2 - 0.08, 1.005), (c, d / 2 - 0.13, 1.035)], 0.018, 0.009).mat('steel')
        for k in range(int(g.integers(1, 4))):
            x, y = c + g.uniform(0.24, 0.33) * (1 if g.random() < 0.5 else -1), d / 2 - g.uniform(0.07, 0.17)
            r = g.random()
            if r < 0.4:
                m += bottle(g.uniform(0.12, 0.2), 0.024, ['#3f8f8a', '#e6e6e0', '#d2702a', '#7a5a9a'][int(g.integers(4))], '#e6e6e6', neck=0.3).at(x, y, 0.86)
            elif r < 0.75:
                m += lathe([(0, 0), (0.032, 0), (0.036, 0.09), (0.033, 0.09), (0.029, 0.006), (0, 0.006)], 12).at(x, y, 0.86).mat('plastic', '#9fc0c4')
                for j in range(2):
                    m += pipe([(x, y, 0.87), (x + g.uniform(-0.03, 0.03), y + g.uniform(-0.03, 0.03), 1.02)], 0.0035, 0, 5).mat('plastic', ['#b3392a', '#2f5f86', '#3f9a6a'][int(g.integers(3))])
            else:
                m += box(0.075, 0.05, 0.022, 0.009, 2).at(x, y, 0.86).mat('tile', '#e8d9c0')
    m += slab(-w / 2 + 0.01, -d / 2 + 0.05, 0.60, w / 2 - 0.01, -d / 2 + 0.07, 0.82, 0.003).mat('paint', tint)
    for x in (-w / 2 + 0.03, w / 2 - 0.03):
        m += slab(x - 0.02, -d / 2 + 0.04, 0, x + 0.02, d / 2, 0.82, 0.004).mat('paint', tint)
    m += pipe([(-w / 2 + 0.06, d / 2 - 0.08, 0.45), (w / 2 - 0.06, d / 2 - 0.08, 0.45)], 0.025, 0, 9).mat('galv')
    for c in cx:
        m += pipe([(c, -0.03, 0.75), (c, -0.03, 0.55), (c, d / 2 - 0.08, 0.50)], 0.018, 0.06, 8).mat('steel')
    # Mirror and the light over it.
    m += slab(-w / 2 + 0.04, d / 2 - 0.02, 1.08, w / 2 - 0.04, d / 2, 1.82, 0.004).mat('steel_dark')
    m += slab(-w / 2 + 0.055, d / 2 - 0.0225, 1.095, w / 2 - 0.055, d / 2 - 0.018, 1.805, 0).mat('mirror')
    m += slab(-w / 2 + 0.10, d / 2 - 0.10, 1.86, w / 2 - 0.10, d / 2, 1.93, 0.012).mat('steel')
    m += slab(-w / 2 + 0.12, d / 2 - 0.103, 1.868, w / 2 - 0.12, d / 2 - 0.03, 1.875, 0).at(0, 0, -0.009).glow('#fff4e4', 6, 'always')
    spots = [{'x': c, 'y': -0.50, 'turn': 180, 'pose': 'wash'} for c in cx]
    return m, {'spots': spots, 'lamps': [lamp((0, d / 2 - 0.07, 1.855), (w / 2 - 0.12, 0, 0), (0, 0.035, 0), '#fff4e4', 16, way='down')], 'solid': [[-w / 2, -d / 2, 0, w / 2, d / 2, 1.0]]}


@prop('stalls', lit='atlas', density=18)
def stalls(n=2, tint='#8fa39b', kind='toilet', seed=1, w=0.95, d=1.35):
    """A row of cubicles with doors, one ajar. `kind`: toilet or shower."""
    g = rng(seed)
    n = int(n)
    W = n * w
    m = Mesh()
    ajar = int(g.integers(n))
    solid = []
    for i in range(n + 1):
        x = -W / 2 + i * w
        m += slab(x - 0.014, -d / 2, 0.16, x + 0.014, d / 2, 2.02, 0.004).mat('laminate', tint)
        m += slab(x - 0.02, -d / 2 - 0.004, 0, x + 0.02, -d / 2 + 0.036, 2.08, 0.004).mat('steel')
        solid.append([x - 0.03, -d / 2, 0, x + 0.03, d / 2, 2.0])
    m += slab(-W / 2 - 0.02, -d / 2 - 0.004, 2.04, W / 2 + 0.02, -d / 2 + 0.036, 2.08, 0.004).mat('steel')
    for i in range(n):
        x0 = -W / 2 + i * w
        dw = 0.62
        m += slab(x0 + 0.02, -d / 2 + 0.006, 0.16, x0 + w - dw - 0.02, -d / 2 + 0.030, 2.02, 0.003).mat('laminate', tint)
        door = box(dw - 0.012, 0.024, 1.84, 0.004).at(-(dw - 0.012) / 2, 0, 0).mat('laminate', tint)
        door += cyl(0.018, 0.012, 14, 0.002).rx(90).at(-dw + 0.06, -0.012, 0.92).mat('steel')
        door += slab(-dw + 0.035, -0.0145, 0.99, -dw + 0.085, -0.0115, 1.005, 0).glow('#59e38a' if i == ajar else '#ff5a3c', 1.2, 'always')
        for z in (0.25, 1.55):
            door += cyl(0.009, 0.10, 8).at(0.002, -0.014, z).mat('steel')
        m += (door.rz(-62) if i == ajar else door).at(x0 + w - 0.02, -d / 2 + 0.018, 0.16)
        solid.append([x0 + 0.02, -d / 2 - 0.02, 0, x0 + w - (dw if i == ajar else 0) - 0.02, -d / 2 + 0.04, 2.0])
        c = x0 + w / 2
        if kind == 'toilet':
            q = stack([(0, 0.11, 0.20, 0, 0, 2.6), (0.10, 0.10, 0.18, 0, 0, 2.6), (0.25, 0.15, 0.22, 0, -0.03), (0.38, 0.185, 0.245, 0, -0.05), (0.40, 0.185, 0.245, 0, -0.05)], 22)
            m += glaze(q, '#f2f4f2').at(c, d / 2 - 0.32, 0)
            m += stack([(0.40, 0.19, 0.25, 0, -0.05), (0.425, 0.19, 0.25, 0, -0.05), (0.432, 0.175, 0.235, 0, -0.05)], 22).at(c, d / 2 - 0.32, 0).mat('plastic', '#2a2d30')
            m += slab(c - 0.20, d / 2 - 0.12, 0.45, c + 0.20, d / 2, 0.86, 0.02).mat('tile', '#f2f4f2')
            m += cyl(0.025, 0.012, 14, 0.003).rx(90).at(c, d / 2 - 0.12, 0.72).mat('steel')
            m += cyl(0.055, 0.10, 16, 0.004).ry(90).at(x0 + w - 0.13, d / 2 - 0.45, 0.72).mat('paper', '#f4f2ea')
        else:
            m += slab(x0 + 0.03, -d / 2 + 0.06, 0, x0 + w - 0.03, d / 2, 0.05, 0.01).mat('tile', '#dfe4e1')
            m += cyl(0.045, 0.003, 14, 0).at(c, 0.1, 0.05).mat('steel_dark')
            m += pipe([(c, d / 2, 1.05), (c, d / 2 - 0.05, 1.05), (c, d / 2 - 0.05, 2.0), (c, d / 2 - 0.22, 2.03)], 0.011, 0.05, 8).mat('steel')
            m += lathe([(0, 0.05), (0.02, 0.045), (0.07, 0.01), (0.072, 0.0), (0, 0.002)], 18, 40).rx(16).at(c, d / 2 - 0.23, 1.98).mat('steel')
            m += slab(c - 0.09, d / 2 - 0.06, 1.0, c + 0.09, d / 2, 1.06, 0.012).mat('steel') + knob(0.024, 0.03, 'steel', '#ffffff').at(c - 0.09, d / 2 - 0.05, 1.03) + knob(0.024, 0.03, 'steel', '#ffffff').at(c + 0.09, d / 2 - 0.05, 1.03)
            m += slab(x0 + 0.05, d / 2 - 0.12, 1.30, x0 + 0.30, d / 2, 1.312, 0.002).mat('steel')
            m += bottle(0.17, 0.026, '#3f8f8a', '#e6e6e6').at(x0 + 0.12, d / 2 - 0.06, 1.312) + bottle(0.14, 0.024, '#d2702a', '#e6e6e6').at(x0 + 0.20, d / 2 - 0.06, 1.312)
        if g.random() < 0.55:
            m += over_rail(0.4, 0.45, 0.4, 0.016, seed + i, ['#d8d4c8', '#8fa3b0', '#b9603f'][int(g.integers(3))]).at(x0 + w - 0.35, -d / 2 + 0.018, 2.0 if i != ajar else -9)
    keep = m.p[m.t][:, :, 2].max(1) > -1
    m.t = m.t[keep]
    return m, {'solid': solid}


@prop('towel_shelf', solid=None)
def towel_shelf(w=0.8, seed=1):
    m = slab(-w / 2, -0.28, 0, w / 2, 0, 0.018, 0.003).mat('steel')
    for i in range(int(w / 0.34)):
        m += folded(0.30, 0.24, 4, seed + i, ['#d8d4c8', '#8fa39b', '#b9c6cc'], 'cloth', 0.045).at(-w / 2 + 0.19 + 0.35 * i, -0.14, 0.018)
    m += pipe([(-w / 2 + 0.04, 0, -0.10), (-w / 2 + 0.04, -0.16, -0.10), (w / 2 - 0.04, -0.16, -0.10), (w / 2 - 0.04, 0, -0.10)], 0.009, 0.02, 7).mat('steel')
    m += over_rail(0.42, 0.45, 0.38, 0.012, seed + 5, '#b9603f').at(-w * 0.18, -0.16, -0.10)
    return m


# ---- Sickbay -------------------------------------------------------------------------------------


@prop('hospital_bed', lit='atlas', density=20, solid=[[-1.05, -0.47, 0, 1.05, 0.47, 0.9]], spots=[{'x': 0.0, 'y': 0.0, 'z': 0.70, 'pose': 'lie', 'turn': 90, 'reach': [0.0, -0.75]}])
def hospital_bed(blanket='#8fc0bb', raised=22, seed=1):
    """Head at -X, its back raised."""
    m = slab(-1.0, -0.40, 0.42, 1.0, 0.40, 0.47, 0.01).mat('paint', '#dfe4e1')
    for x in (-0.75, 0.75):
        m += slab(x - 0.05, -0.32, 0.10, x + 0.05, 0.32, 0.42, 0.008).mat('steel')
        for y in (-0.36, 0.36):
            m += cyl(0.05, 0.03, 14, 0.006).rx(90).at(x, y, 0.05).mat('rubber_flat')
    r = math.radians(raised)
    head = cushion(0.80, 0.80, 0.13, 0.2, 9, 0.02).at(0.40, 0, 0).mat('cloth', '#eef0ee')
    head += wobble(cushion(0.34, 0.5, 0.11, 0.4, 8, 0.4), seed, 0.004, 8).at(0.21, 0, 0.12).mat('cloth', '#f4f5f2')
    head += slab(0.0, -0.40, -0.03, 0.80, 0.40, 0.0, 0.008).mat('paint', '#dfe4e1')
    m += head.at(-0.80, 0, 0).ry(-0.0).at(0.0, 0, 0)._rot(np.array([[math.cos(r), 0, math.sin(r)], [0, 1, 0], [-math.sin(r), 0, math.cos(r)]])).at(-0.20 + 0.0, 0, 0.485)
    m += cushion(1.22, 0.80, 0.13, 0.2, 9, 0.02).at(0.39, 0, 0.475).mat('cloth', '#eef0ee')
    m += grid(lambda u, v: (1.0 - u * 1.08, (v - 0.5) * 0.86, 0.622 + 0.012 * np.sin(u * 8 + v * 5) + 0.010 * np.sin(u * 3 - v * 9) - np.clip((np.abs(v - 0.5) - 0.44) / 0.06, 0, 1) ** 1.6 * 0.10), 20, 16, thick=0.014).mat('wool', blanket)
    for s in (-1, 1):
        m += pipe([(-0.35, s * 0.44, 0.50), (-0.35, s * 0.44, 0.80), (0.45, s * 0.44, 0.80), (0.45, s * 0.44, 0.50)], 0.012, 0.05, 8).mat('steel')
        m += pipe([(0.05, s * 0.44, 0.50), (0.05, s * 0.44, 0.80)], 0.009, 0, 6).mat('steel')
    m += slab(-1.05, -0.42, 0.40, -1.0, 0.42, 1.02, 0.02).mat('plastic', '#c4cdc9')
    m += slab(1.0, -0.42, 0.40, 1.04, 0.42, 0.78, 0.02).mat('plastic', '#c4cdc9')
    return m


@prop('surgery_table', lit='atlas', density=20, solid=[[-1.0, -0.36, 0, 1.0, 0.36, 0.95]], spots=[{'x': 0.0, 'y': -0.68, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def surgery_table():
    m = stack([(0, 0.34, 0.24, 0, 0, 4), (0.08, 0.32, 0.22, 0, 0, 4), (0.12, 0.13, 0.11, 0, 0, 4), (0.74, 0.12, 0.10, 0, 0, 4), (0.80, 0.30, 0.18, 0, 0, 4)], 20).mat('steel', STEEL)
    for x0, x1, a in ((-0.95, -0.36, -8), (-0.34, 0.38, 0), (0.40, 0.98, 4)):
        q = slab(x0, -0.27, 0, x1, 0.27, 0.025, 0.006).mat('steel') + cushion(x1 - x0 - 0.02, 0.52, 0.07, 0.2, 7, 0.0).at((x0 + x1) / 2, 0, 0.022).mat('leather', '#2f5f5a')
        m += q.at(-(x0 + x1) / 2, 0, 0).ry(a).at((x0 + x1) / 2, 0, 0.805)
    for s in (-1, 1):
        m += pipe([(-0.9, s * 0.29, 0.83), (0.9, s * 0.29, 0.83)], 0.009, 0, 7).mat('steel')
    m += grid(lambda u, v: ((u - 0.5) * 0.9 + 0.35, (v - 0.5) * 0.74, 0.915 - np.clip((np.abs(v - 0.5) - 0.36) / 0.14, 0, 1) ** 1.4 * 0.25 + 0.004 * np.sin(u * 15 + v * 4)), 12, 12, thick=0.004).mat('cloth', '#7fb0ac')
    return m


@prop('surgical_light', solid=None)
def surgical_light(reach=0.9):
    """Hangs from the ceiling: place it with z at the ceiling height."""
    m = lathe([(0, 0), (0.14, 0), (0.13, -0.05), (0.04, -0.07), (0.035, -0.45), (0, -0.45)][::-1], 20).mat('paint', '#dfe4e1')
    m += pipe([(0, 0, -0.40), (reach * 0.55, 0, -0.42), (reach * 0.6, 0, -0.62), (reach, -0.0, -0.66)], 0.024, 0.08, 10).mat('paint', '#dfe4e1')
    q = lathe([(0.0, 0.10), (0.10, 0.10), (0.28, 0.05), (0.33, 0.0), (0.30, 0.0), (0.0, 0.012)], 28, 40).mat('paint', '#eef1ee')
    for i in range(7):
        a = 2 * math.pi * i / 6
        x, y = (0, 0) if i == 6 else (0.18 * math.cos(a), 0.18 * math.sin(a))
        q += cyl(0.062, 0.004, 18, 0).at(x, y, 0.002).glow('#f4faff', 9, 'always')
    q += pipe([(0, 0, 0.0), (0, 0, -0.13)], 0.012, 0, 8).mat('steel')
    m += q.at(reach, 0, -0.84)
    m += pipe([(reach, 0, -0.66), (reach, 0, -0.75)], 0.02, 0, 8).mat('paint', '#dfe4e1')
    return m, {'lamps': [lamp((reach, 0, -0.85), (0.22, 0, 0), (0, 0.22, 0), '#eef6ff', 26, 0, way='down'), lamp((reach, 0, -0.85), (0.22, 0, 0), (0, 0.22, 0), '#eef6ff', 3, 1, way='down')]}


@prop('vitals', solid='box')
def vitals(pic='vitals', bag=1):
    """A monitor on a stand with a drip."""
    m = Mesh()
    for i in range(5):
        a = math.radians(72 * i)
        m += pipe([(0, 0, 0.09), (0.24 * math.cos(a), 0.24 * math.sin(a), 0.05)], 0.012, 0, 6).mat('steel') + sphere(0.024, 8).at(0.25 * math.cos(a), 0.25 * math.sin(a), 0.024).mat('rubber_flat')
    m += pipe([(0, 0, 0.08), (0, 0, 1.95)], 0.013, 0, 8).mat('steel')
    m += box(0.36, 0.10, 0.27, 0.02).at(0, -0.06, 1.12).mat('plastic', '#dfe3e0') + display(pic, 0.30, 0.1875, 1.7).at(0, -0.1115, 1.165)
    m += slab(-0.16, -0.112, 1.128, 0.16, -0.108, 1.155, 0).mat('plastic', '#a9b7b5')
    m += slab(-0.12, -0.13, 0.80, 0.12, 0.06, 0.82, 0.004).mat('steel')
    m += folded(0.18, 0.14, 2, 4, ['#a9cfcb', '#eef0ee']).at(0, -0.04, 0.82)
    if bag:
        m += pipe([(-0.10, 0, 1.92), (0.10, 0, 1.92)], 0.006, 0, 6).mat('steel')
        m += box(0.09, 0.028, 0.15, 0.012).at(0.09, 0, 1.75).mat('plastic', '#d9e6e2')
        m += pipe([(0.09, 0, 1.75), (0.10, 0.03, 1.45), (0.16, 0.10, 1.0), (0.30, 0.15, 0.85)], 0.003, 0.1, 5).mat('plastic', '#d9e6e2')
    m += cable([(0.1, -0.02, 1.16), (0.18, 0.05, 0.9), (0.08, 0.05, 0.6), (0.0, 0.02, 0.4)], 0.0045)
    return m


@prop('med_cabinet', lit='atlas', density=20)
def med_cabinet(w=1.0, h=1.95, d=0.42, seed=1):
    """Glass-fronted medicine cabinet."""
    g = rng(seed)
    from props.furniture import goods

    m = slab(-w / 2, d / 2 - 0.02, 0.06, w / 2, d / 2, h, 0.003).mat('paint', '#e6ebe8')
    for s in (-1, 1):
        m += slab(s * (w / 2 - 0.01) - 0.012, -d / 2 + 0.02, 0.06, s * (w / 2 - 0.01) + 0.012, d / 2, h, 0.004).mat('paint', '#e6ebe8')
    m += slab(-w / 2, -d / 2 + 0.02, 0.06, w / 2, d / 2, 0.70, 0.004).mat('paint', '#e6ebe8')
    m += slab(-w / 2, -d / 2 + 0.02, h - 0.03, w / 2, d / 2, h, 0.004).mat('paint', '#e6ebe8')
    m += slab(-w / 2 + 0.03, -d / 2 + 0.06, 0, w / 2 - 0.03, d / 2, 0.06, 0).mat('steel_dark')
    for i in range(3):
        m += front(w - 0.012, 0.20, '#d3dedb', label='label:med').at(-w / 2 + 0.006, -d / 2 + 0.02, 0.075 + 0.207 * i)
    for k in range(4):
        z = 0.72 + k * (h - 0.76) / 4
        if k:
            m += slab(-w / 2 + 0.012, -d / 2 + 0.05, z - 0.012, w / 2 - 0.012, d / 2 - 0.01, z, 0.002).mat('steel')
        m += goods(w - 0.08, d - 0.12, (h - 0.76) / 4 - 0.03, 'medical', g, 0.92).at(-w / 2 + 0.04, 0.02, z)
    for i in range(2):
        x = -w / 2 + 0.006 + i * (w - 0.012) / 2
        ww = (w - 0.012) / 2 - 0.004
        for a in (slab(x, -d / 2, 0.72, x + 0.03, -d / 2 + 0.02, h - 0.03, 0.003), slab(x + ww - 0.03, -d / 2, 0.72, x + ww, -d / 2 + 0.02, h - 0.03, 0.003), slab(x, -d / 2, 0.72, x + ww, -d / 2 + 0.02, 0.75, 0.003), slab(x, -d / 2, h - 0.06, x + ww, -d / 2 + 0.02, h - 0.03, 0.003)):
            m += a.mat('steel')
        m += sheet(ww - 0.05, h - 0.80).at(x + ww / 2, -d / 2 + 0.01, 0.745).mat('glass')
    m += slab(-w / 2 + 0.05, -d / 2 + 0.03, h - 0.036, w / 2 - 0.05, -d / 2 + 0.05, h - 0.031, 0).glow('#eef6ff', 5, 'always')
    return m, {'lamps': [lamp((0, -d / 2 + 0.05, h - 0.045), (w / 2 - 0.05, 0, 0), (0, 0.012, 0), '#eef6ff', 14, way='down')]}


@prop('scanner', lit='atlas', density=20, solid=[[-0.75, -0.55, 0, 0.75, 1.15, 2.0]], spots=[{'x': 1.0, 'y': -0.2, 'turn': 90, 'pose': 'stand'}])
def scanner():
    """The ship's body scanner: a white ring you slide through, glowing softly."""
    m = Mesh()
    out = [(math.cos(t) * 0.92, math.sin(t) * 0.92 + 1.02) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
    out = [(x, max(z, 0.02)) for x, z in out]
    hole = [(math.cos(t) * 0.42, math.sin(t) * 0.42 + 1.05) for t in np.linspace(0, 2 * math.pi, 32, endpoint=False)]
    q = extrude(out, 0.52, 0.06, [hole]).rx(90).at(0, 0.60, 0).mat('plastic', '#e9ecea')
    m += q
    m += torus(0.44, 0.014, 40, 6).rx(90).at(0, 0.075, 1.05).glow('#8fe0ff', 3.5, 'always')
    m += lathe([(0.42, 0), (0.42, 0.50)], 32).rx(90).at(0, 0.59, 1.05).mat('plastic', '#c9d4d2')
    b = m.p[-33 * 2 :]
    m += torus(0.80, 0.007, 40, 5).rx(90).at(0, 0.078, 1.02).mat('steel')
    m += display('scan', 0.26, 0.1625, 1.6).at(0.0, 0.066, 1.60)
    # The sliding couch.
    m += slab(-0.28, -1.55, 0.10, 0.28, 0.30, 0.62, 0.03).at(0, 0.1, 0).mat('plastic', '#d8dedb')
    m += slab(-0.24, -1.50, 0.62, 0.24, 0.95, 0.66, 0.012).mat('steel')
    m += cushion(0.46, 2.3, 0.07, 0.2, 8, 0.0).at(0, -0.32, 0.655).mat('leather', '#2f5f5a')
    m += cushion(0.34, 0.26, 0.08, 0.4, 7, 0.2).at(0, 0.62, 0.72).mat('cloth', '#eef0ee')
    return m, {'lamps': [lamp((0, 0.05, 1.05), (0.42, 0, 0), (0, 0, 0.42), '#8fe0ff', 0.9, way='front')], 'solid': [[-0.92, 0.05, 0, 0.92, 0.65, 2.0], [-0.3, -1.45, 0, 0.3, 0.1, 0.8]]}


@prop('screen_curtain', solid=None)
def screen_curtain(w=1.9, h=1.95, tint='#a9cfcb', drawn=0.45, seed=1, ceil=2.8):
    """A privacy curtain on a ceiling rail, its rail at z = 2.2. Drawn by `drawn` of its width."""
    m = pipe([(-w / 2, 0, 2.2), (w / 2, 0, 2.2)], 0.012, 0, 8).mat('steel')
    for x in (-w / 2, w / 2):
        m += pipe([(x, 0, 2.2), (x, 0, ceil)], 0.008, 0, 6).mat('steel') + collar(0.012).at(x, 0, ceil)
    cw = max(0.3, w * drawn)
    q = hung(cw, h, seed, tint, 'cloth', max(4, cw * 7), 0.045).at(-w / 2 + cw / 2, 0, 2.17)
    m += q
    for i in range(int(cw / 0.12)):
        m += torus(0.018, 0.003, 10, 4).ry(90).at(-w / 2 + 0.06 + 0.12 * i, 0, 2.185).mat('steel')
    return m


@prop('defib', solid=None)
def defib():
    """Resuscitation kit in a wall case. Put it at z = 1.2."""
    m = slab(-0.21, -0.14, 0, 0.21, 0, 0.40, 0.014).mat('plastic', '#e9ecea')
    m += slab(-0.18, -0.144, 0.03, 0.18, -0.138, 0.37, 0.004).mat('plastic', '#3f9a6a')
    m += decal('label:heart', h=0.20).at(0, -0.146, 0.12)
    m += slab(-0.05, -0.155, 0.045, 0.05, -0.14, 0.07, 0.004).mat('plastic', '#17181a')
    return m


@prop('med_trolley', solid='box')
def med_trolley(seed=1):
    g = rng(seed)
    m = Mesh()
    for x in (-0.30, 0.30):
        for y in (-0.19, 0.19):
            m += pipe([(x, y, 0.08), (x, y, 0.92)], 0.011, 0, 7).mat('steel') + cyl(0.038, 0.024, 12, 0.005).rx(90).at(x, y + 0.012, 0.038).mat('rubber_flat')
    for z in (0.22, 0.86):
        m += slab(-0.31, -0.20, z, 0.31, 0.20, z + 0.018, 0.004).mat('steel', STEEL)
        m += sweep([(-0.31, -0.20, z + 0.05), (0.31, -0.20, z + 0.05), (0.31, 0.20, z + 0.05), (-0.31, 0.20, z + 0.05), (-0.31, -0.20, z + 0.05)], circle(0.004, 5), caps=False).mat('steel')
    m += plane(0.40, 0.28).at(-0.06, 0, 0.8795).mat('cloth', '#7fb0ac')
    for i in range(7):
        m += pipe([(-0.22 + 0.045 * i, -0.09, 0.883), (-0.22 + 0.045 * i + 0.01, 0.07, 0.883)], 0.003, 0, 5).mat('steel')
    m += bowl(0.06, 0.04, '#d8dcdc').at(0.22, 0.05, 0.878) + bottle(0.13, 0.024, '#8a5a2c', '#e6e6e6').at(0.22, -0.10, 0.878)
    from props.furniture import goods

    m += goods(0.56, 0.34, 0.24, 'medical', g, 0.95).at(-0.28, 0, 0.238)
    return m


@prop('tray_trolley', solid='box')
def tray_trolley(seed=1):
    """A rack on wheels for dirty trays, half full."""
    g = rng(seed)
    w, d, h = 0.50, 0.56, 1.45
    m = Mesh()
    for x in (-w / 2, w / 2):
        m += pipe([(x, -d / 2, 0.10), (x, -d / 2, h), (x, d / 2, h), (x, d / 2, 0.10)], 0.012, 0.05, 8).mat('steel')
        for i in range(9):
            m += slab(x - 0.014 if x > 0 else x, -d / 2 + 0.01, 0.22 + i * 0.13, x if x > 0 else x + 0.014, d / 2 - 0.01, 0.224 + i * 0.13, 0).mat('steel')
        for y in (-d / 2, d / 2):
            m += cyl(0.045, 0.028, 14, 0.006).ry(90).at(x - 0.014, y, 0.045).mat('rubber_flat')
            m += slab(x - 0.02, y - 0.02, 0.085, x + 0.02, y + 0.02, 0.105, 0.002).mat('steel_dark')
    for z in (0.12, h):
        m += pipe([(-w / 2, d / 2, z), (w / 2, d / 2, z)], 0.010, 0, 8).mat('steel')
        m += pipe([(-w / 2, -d / 2, z), (w / 2, -d / 2, z)], 0.010, 0, 8).mat('steel') if z > 1 else Mesh()
    tints = ('#7d8a86', '#8a7a5a', '#7d8a86', '#a8553a')
    for i in range(9):
        if g.random() < 0.68:
            z = 0.226 + i * 0.13
            t = extrude(rrect(0.46, 0.34, 0.03, 4), 0.006, 0.002).mat('plastic', tints[int(g.integers(4))])
            t += lathe([(0, 0), (0.07, 0), (0.11, 0.014), (0.107, 0.016), (0.07, 0.005), (0, 0.005)], 20).at(g.uniform(-0.09, 0.02), g.uniform(-0.03, 0.03), 0.006).mat('tile', '#e8e4d8')
            if g.random() < 0.7:
                t += cyl(0.036, 0.075, 14, 0.004).at(0.15, g.uniform(-0.09, 0.09), 0.006).mat('tile', ['#c9d4cf', '#a8473a', '#4a7a8c'][int(g.integers(3))])
            m += t.at(g.uniform(-0.01, 0.01), g.uniform(-0.06, 0.03), z)
    return m
