"""Furniture: tables, seats, beds, storage, lamps, and what hangs on walls."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, soft, sphere, srgb, sweep, torus
from kit.parts import (BOOKS, CLOTHES, bar_handle, books, bottle, cable, carton, coat, crate, draped, folded, front, grid, heap, hung, jar, knob, leaves, led, loft, monitor, oval, over_rail, pile, pot, rng, stack, tin,
                       upright_handle, wobble)
from kit.scene import lamp, prop

SIT = 0.46


# ---- Tables --------------------------------------------------------------------------------------


@prop('mess_table', lit='atlas', density=22)
def mess_table(w=1.8, d=0.8, top='#c9b594', edge='#8a8f90'):
    m = extrude(rrect(w, d, 0.09, 4), 0.032, 0.006).at(0, 0, 0.71).mat('laminate', top)
    m += extrude(rrect(w + 0.012, d + 0.012, 0.095, 4), 0.022, 0.004).at(0, 0, 0.700).mat('steel', edge)
    for s in (-1, 1):
        x = s * (w / 2 - 0.36)
        m += slab(x - 0.03, -0.05, 0.05, x + 0.03, 0.05, 0.70, 0.008).mat('paint_worn', '#6f7679').worn(0.6)
        m += slab(x - 0.035, -d * 0.40, 0.0, x + 0.035, d * 0.40, 0.05, 0.012).mat('paint_worn', '#6f7679').worn(0.9)
        m += slab(x - 0.03, -d * 0.36, 0.66, x + 0.03, d * 0.36, 0.70, 0.008).mat('paint_worn', '#6f7679')
    m += slab(-w / 2 + 0.36, -0.015, 0.30, w / 2 - 0.36, 0.015, 0.35, 0.006).mat('steel').worn(0.8)
    return m


@prop('bench', lit='atlas', density=22, spots=[{'x': -0.55, 'y': 0, 'pose': 'sit', 'seat': 0.45}, {'x': 0.0, 'y': 0, 'pose': 'sit', 'seat': 0.45}, {'x': 0.55, 'y': 0, 'pose': 'sit', 'seat': 0.45}])
def bench(w=1.7, d=0.32, pad='#5a6b62'):
    m = slab(-w / 2, -d / 2, 0.40, w / 2, d / 2, 0.42, 0.006).mat('paint_worn', '#6f7679')
    k = 3
    for i in range(k):
        a = -w / 2 + 0.01 + (w - 0.02) * i / k
        m += cushion((w - 0.02) / k - 0.006, d - 0.01, 0.045, 0.22, 6, 0.05).at(a + (w - 0.02) / k / 2, 0, 0.415).mat('leather', pad)
    for s in (-1, 1):
        x = s * (w / 2 - 0.22)
        m += pipe([(x, -d / 2 + 0.03, 0), (x, -d / 2 + 0.05, 0.40), (x, d / 2 - 0.05, 0.40), (x, d / 2 - 0.03, 0)], 0.015, 0.03, 8).mat('steel')
    m += pipe([(-w / 2 + 0.22, 0, 0.36), (w / 2 - 0.22, 0, 0.36)], 0.012, 0, 6).mat('steel')
    return m


@prop('coffee_table', lit='atlas', density=22)
def coffee_table(w=1.1, d=0.55, h=0.40, top='#7a5638'):
    m = extrude(rrect(w, d, 0.05, 3), 0.028, 0.005).at(0, 0, h - 0.028).mat('wood', '#c9a27c')
    m.c[:] = srgb('#d7b08a')
    m += extrude(rrect(w - 0.16, d - 0.14, 0.03, 3), 0.014, 0.003).at(0, 0, 0.13).mat('wood', '#c9a27c')
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        for y in (-d / 2 + 0.06, d / 2 - 0.06):
            m += cyl(0.018, h - 0.028, 10, 0.003, 0.022).at(x, y, 0).mat('steel_dark')
    return m


@prop('side_table')
def side_table(r=0.24, h=0.50):
    m = lathe([(0, 0), (0.15, 0), (0.15, 0.008), (0.03, 0.022), (0.018, 0.04), (0.018, h - 0.03), (0.06, h - 0.02), (0, h - 0.02)], 18).mat('steel_dark')
    m += lathe([(0, 0), (r - 0.004, 0), (r, 0.006), (r, 0.020), (r - 0.004, 0.024), (0, 0.024)], 26).at(0, 0, h - 0.024).mat('wood', '#e0bb95')
    return m


@prop('conference_table', lit='atlas', density=20)
def conference_table(w=3.6, d=1.2, wood='#a8794f', inlay=1):
    m = extrude(rrect(w, d, min(0.42, d * 0.4), 7), 0.035, 0.008).at(0, 0, 0.715).mat('wood', wood)
    m += extrude(rrect(w - 0.10, d - 0.10, min(0.38, d * 0.36), 7), 0.03, 0.004).at(0, 0, 0.685).mat('steel_dark')
    if inlay:
        m += extrude(rrect(w * 0.62, 0.20, 0.03, 3), 0.004, 0.001).at(0, 0, 0.7485).mat('leather', '#23282c')
    for s in (-1, 1):
        x = s * w * 0.29
        m += stack([(0, 0.09, d * 0.34, 0, 0, 4), (0.05, 0.085, d * 0.33, 0, 0, 4), (0.10, 0.05, d * 0.20, 0, 0, 3), (0.60, 0.045, d * 0.18, 0, 0, 3), (0.69, 0.10, d * 0.30, 0, 0, 4)], 20).at(x, 0, 0).mat('paint', '#3a4046')
    return m


@prop('desk', lit='atlas', density=22, solid=[[-0.7, -0.33, 0, 0.7, 0.33, 0.76]], spots=[{'x': -0.12, 'y': -0.52, 'turn': 180, 'pose': 'type', 'seat': SIT}])
def desk(w=1.4, d=0.66, top='#c39a6e', body='#7b858a', mat='wood', seed=1):
    """Pedestal desk: drawers on the right (as you sit), modesty panel, cable tray. Knees go at -Y."""
    g = rng(seed)
    m = slab(-w / 2, -d / 2, 0.725, w / 2, d / 2, 0.755, 0.007).mat(mat, top)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.03, 0.70, w / 2 - 0.02, d / 2 - 0.02, 0.726, 0.003).mat('steel_dark')
    m += slab(-w / 2 + 0.03, d / 2 - 0.05, 0.22, w / 2 - 0.03, d / 2 - 0.03, 0.71, 0.003).mat('paint', body)
    px = w / 2 - 0.23
    m += slab(px - 0.19, -d / 2 + 0.05, 0.07, px + 0.19, d / 2 - 0.05, 0.70, 0.006).mat('paint', body)
    z = 0.09
    for i, h in enumerate((0.27, 0.15, 0.15)):
        out = 0.10 if g.random() < 0.18 else 0.0
        m += front(0.37, h - 0.008, body, handle='bar').at(px - 0.185, -d / 2 + 0.05 - out, z)
        if out:
            m += slab(px - 0.17, -d / 2 + 0.05 - out, z + 0.01, px + 0.17, -d / 2 + 0.05, z + h - 0.03, 0).mat('paint', '#2b2e30')
        z += h
    m += slab(-w / 2 + 0.03, -d / 2 + 0.05, 0, -w / 2 + 0.07, d / 2 - 0.05, 0.70, 0.006).mat('paint', body)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.05, 0, -w / 2 + 0.07, d / 2 - 0.05, 0.03, 0.004).mat('rubber_flat')
    m += slab(px - 0.18, -d / 2 + 0.07, 0, px + 0.18, d / 2 - 0.07, 0.07, 0).mat('steel_dark')
    return m


# ---- Seats ---------------------------------------------------------------------------------------


@prop('stool', spots=[{'x': 0, 'y': 0, 'pose': 'sit', 'seat': 0.47}])
def stool(seat='#7a4b38', h=0.47):
    m = lathe([(0, 0.0), (0.15, 0.0), (0.168, 0.012), (0.172, 0.03), (0.160, 0.052), (0.10, 0.060), (0, 0.062)], 20, 60).at(0, 0, h - 0.055).mat('leather', seat)
    m += cyl(0.150, 0.014, 18, 0.002).at(0, 0, h - 0.066).mat('steel_dark')
    for i in range(4):
        a = math.radians(45 + 90 * i)
        m += pipe([(0.10 * math.cos(a), 0.10 * math.sin(a), h - 0.06), (0.19 * math.cos(a), 0.19 * math.sin(a), 0.0)], 0.011, 0, 7).mat('steel')
    m += torus(0.152, 0.007, 20, 6).at(0, 0, 0.18).mat('steel')
    return m


@prop('office_chair', spots=[{'x': 0, 'y': 0.0, 'pose': 'sit', 'seat': SIT}], solid=[[-0.27, -0.26, 0, 0.27, 0.27, 0.9]])
def office_chair(tint='#33383d', trim='#17181a'):
    m = Mesh()
    for i in range(5):
        a = math.radians(72 * i + 18)
        c, s = math.cos(a), math.sin(a)
        m += pipe([(0.02 * c, 0.02 * s, 0.10), (0.28 * c, 0.28 * s, 0.075)], 0.017, 0, 6).mat('plastic', trim)
        m += cyl(0.027, 0.036, 10, 0.006).rx(90).rz(math.degrees(a)).at(0.29 * c, 0.29 * s, 0.028).mat('rubber_flat')
    m += cyl(0.028, 0.16, 12).at(0, 0, 0.08).mat('plastic', trim)
    m += cyl(0.016, 0.20, 10).at(0, 0, 0.22).mat('steel')
    m += slab(-0.12, -0.10, 0.375, 0.12, 0.12, 0.40, 0.01).mat('plastic', trim)
    m += cushion(0.49, 0.47, 0.075, 0.28, 9, 0.02).at(0, 0, 0.392).mat('canvas', tint)
    # Back: a curved pad on a spine.
    m += bar([(0, 0.16, 0.385), (0, 0.285, 0.42), (0, 0.29, 0.62)], 0.05, 0.016, 0.06).mat('plastic', trim)

    def f(u, v):
        x = (u - 0.5) * 0.45
        w = np.clip(1 - np.abs(2 * v - 1) ** 7, 0, 1) ** 0.3
        x = x * (0.90 + 0.10 * w)
        return x, 0.235 - 0.55 * (x * x) - 0.05 * np.exp(-(((v - 0.22) / 0.2) ** 2)) + 0.05 * v, 0.54 + 0.42 * v

    m += grid(f, 8, 8, thick=0.035).mat('canvas', tint)
    ring = [f(np.array(u), np.array(v)) for u, v in [(i / 6, 0) for i in range(7)] + [(1, i / 6) for i in range(1, 7)] + [(1 - i / 6, 1) for i in range(1, 7)] + [(0, 1 - i / 6) for i in range(1, 7)]]
    m += sweep([(float(a), float(b) + 0.017, float(c)) for a, b, c in ring], circle(0.019, 6), caps=False, up=(0, 1, 0), angle=100).mat('plastic', trim)
    for s in (-1, 1):
        m += pipe([(s * 0.13, 0.05, 0.39), (s * 0.275, 0.05, 0.40), (s * 0.275, 0.03, 0.64)], 0.012, 0.04, 6).mat('plastic', trim)
        m += slab(s * 0.275 - 0.035, -0.14, 0.64, s * 0.275 + 0.035, 0.12, 0.668, 0.010).mat('plastic', trim)
    return m


@prop('crew_seat', spots=[{'x': 0, 'y': 0.0, 'pose': 'type', 'seat': 0.48}], solid=[[-0.30, -0.30, 0, 0.30, 0.34, 1.2]])
def crew_seat(pad='#5f7d92', shell='#5d6a73', accent='#d9a13b', seed=1):
    """A watch-stander's seat: high back, bolsters, harness, on a floor rail."""
    m = Mesh()
    for s in (-1, 1):
        m += slab(s * 0.17 - 0.02, -0.34, 0, s * 0.17 + 0.02, 0.34, 0.028, 0.005).mat('steel').worn(0.8)
    m += slab(-0.22, -0.16, 0.028, 0.22, 0.18, 0.06, 0.010).mat('steel_dark')
    m += stack([(0.06, 0.12, 0.10, 0, 0.01, 4), (0.12, 0.075, 0.075, 0, 0.01, 3), (0.34, 0.07, 0.07, 0, 0.01, 3), (0.39, 0.15, 0.14, 0, 0, 4)], 16).mat('paint_worn', shell).worn(0.6)
    m += slab(-0.245, -0.24, 0.385, 0.245, 0.22, 0.415, 0.014).mat('paint_worn', shell).worn(0.7)
    m += cushion(0.40, 0.45, 0.085, 0.25, 8, 0.0).at(0, -0.02, 0.40).mat('leather', pad)
    for s in (-1, 1):
        m += cushion(0.10, 0.44, 0.11, 0.4, 6, 0.1).at(s * 0.205, -0.02, 0.395).mat('leather', pad)
    back = Mesh()
    # From behind it is what you see most of: a shaped shell, padded, with a pocket for the watch's papers.
    out = [(-0.215, -0.01), (0.215, -0.01), (0.262, 0.16), (0.262, 0.44), (0.205, 0.70), (0.150, 0.80), (-0.150, 0.80), (-0.205, 0.70), (-0.262, 0.44), (-0.262, 0.16)]
    behind = lambda q, t, y, b: extrude(soft(q, 0.05), t, b).rx(-90).at(0, y, 0)  # noqa: E731  (its bevel looks aft)
    flip = lambda q, k=1.0, cz=0.40: [(x * k, -(cz + (z - cz) * k)) for x, z in q]  # noqa: E731
    back += behind(flip(out), 0.036, 0.0, 0.010).mat('paint_worn', shell).worn(0.6)
    inner = [(-0.165, 0.30), (0.165, 0.30), (0.190, 0.40), (0.150, 0.66), (0.105, 0.735), (-0.105, 0.735), (-0.150, 0.66), (-0.190, 0.40)]
    back += behind(flip(inner), 0.016, 0.034, 0.008).mat('leather', pad)
    for z, w in ((0.42, 0.172), (0.53, 0.160), (0.64, 0.138)):
        back += slab(-w, 0.0498, z - 0.002, w, 0.0512, z + 0.002, 0).mat('leather', '#241a14').thin()
    back += slab(-0.150, 0.034, 0.055, 0.150, 0.056, 0.235, 0.010).mat('canvas', '#3b4145')
    back += slab(-0.153, 0.036, 0.220, 0.153, 0.060, 0.242, 0.005).mat('canvas', '#2b2f32')
    g = rng(seed)
    if g.random() < 0.7:
        back += slab(-0.09, 0.041, 0.10, 0.10, 0.045, 0.30, 0.001).rz(0).mat('paper', '#e8e4d6')
        back += slab(-0.07, 0.0455, 0.10, 0.12, 0.0475, 0.285, 0.001).mat('paper', '#d8b45a')
    back += decal(f'plate:{int(g.integers(1, 13))}', w=0.10).rz(180).at(0, 0.0375, 0.262)
    for x, z in ((-0.225, 0.43), (0.225, 0.43), (-0.222, 0.17), (0.222, 0.17)):
        back += cyl(0.009, 0.005, 8, 0.0015).rx(-90).at(x, 0.0355, z).mat('steel')
    for z, h, w in ((0.03, 0.30, 0.34), (0.335, 0.26, 0.34)):
        back += cushion(w, h, 0.075, 0.25, 7, 0.05).rx(90).at(0, 0.0, z + h / 2).mat('leather', pad)
    for s in (-1, 1):
        back += cushion(0.10, 0.56, 0.12, 0.4, 6, 0.1).rx(90).at(s * 0.205, 0.0, 0.32).mat('leather', pad)
    back += cushion(0.27, 0.15, 0.08, 0.3, 6, 0.05).rx(90).at(0, 0.0, 0.70).mat('leather', pad)
    # Harness straps.
    for s in (-1, 1):
        back += bar([(s * 0.085, -0.062, 0.655), (s * 0.095, -0.085, 0.45), (s * 0.06, -0.09, 0.20), (s * 0.02, -0.10, 0.06)], 0.038, 0.0025, 0.05, 0.0005).mat('canvas', accent)
    back += slab(-0.035, -0.115, 0.03, 0.035, -0.095, 0.085, 0.006).mat('steel')
    m += back.rx(-10).at(0, 0.215, 0.43)
    for s in (-1, 1):
        m += pipe([(s * 0.24, 0.16, 0.42), (s * 0.29, 0.14, 0.60), (s * 0.29, -0.16, 0.645)], 0.014, 0.05, 6).mat('steel_dark')
        m += slab(s * 0.29 - 0.035, -0.19, 0.645, s * 0.29 + 0.035, 0.11, 0.675, 0.012).mat('leather', '#1f2225')
    return m


def _sofa(w, seats, tint, frame, seed, d=0.86):
    g = rng(seed)
    m = Mesh()
    a = 0.13
    m += slab(-w / 2 + 0.04, -d / 2 + 0.05, 0.10, w / 2 - 0.04, d / 2, 0.27, 0.02).mat('canvas', tint)
    for s in (-1, 1):
        m += box(a, d - 0.03, 0.46, 0.045, 3).at(s * (w / 2 - a / 2), 0.0, 0.12).mat('canvas', tint)
        for y in (-d / 2 + 0.08, d / 2 - 0.08):
            m += cyl(0.022, 0.12, 10, 0.003, 0.030).at(s * (w / 2 - 0.08), y, 0).mat('wood', frame)
    m += box(w - 2 * a + 0.02, 0.19, 0.60, 0.05, 3).rx(-7).at(0, d / 2 - 0.12, 0.17).mat('canvas', tint)
    k = (w - 2 * a) / seats
    for i in range(seats):
        x = -w / 2 + a + k * (i + 0.5)
        m += wobble(cushion(k - 0.008, d - 0.24, 0.17, 0.24, 9, 0.10), seed + i, 0.004, 9).at(x, -0.08, 0.265).mat('canvas', tint)
        m += wobble(cushion(k - 0.015, 0.44, 0.17, 0.3, 9, 0.16), seed + 9 + i, 0.005, 9).rx(90 - 14).at(x, d / 2 - 0.255, 0.60).mat('canvas', tint)
    return m, a, k


@prop('sofa', lit='atlas', density=18, solid=[[-1.0, -0.42, 0, 1.0, 0.43, 0.80]], spots=[{'x': -0.58, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}, {'x': 0.58, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}, {'x': 0.0, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}])
def sofa(w=2.0, tint='#5b6f70', seed=1, throw='#c08a4e', cushion_tint='#b9603f'):
    seed = int(seed)
    m, a, k = _sofa(w, 3 if w > 1.7 else 2, tint, '#8a6747', seed)
    g = rng(seed + 50)
    m += wobble(cushion(0.42, 0.42, 0.14, 0.42, 8, 0.45), seed, 0.006, 8).rx(66).rz(12).at(-w / 2 + a + 0.22, 0.05, 0.64).mat('wool', cushion_tint)
    if g.random() < 0.8:  # a knitted throw over one arm
        t = over_rail(0.5, 0.34, 0.30, 0.075, seed, throw, 'wool').rz(90).at(w / 2 - 0.066, -0.03, 0.525)
        m += t
    return m


@prop('armchair', lit='atlas', density=18, solid=[[-0.42, -0.42, 0, 0.42, 0.43, 0.80]], spots=[{'x': 0, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}])
def armchair(tint='#7a5140', seed=1):
    m, _, _ = _sofa(0.86, 1, tint, '#8a6747', int(seed), 0.84)
    return m


# ---- Beds ----------------------------------------------------------------------------------------


@prop('bed', lit='atlas', density=20, solid=[[-1.04, -0.62, 0, 1.04, 0.62, 0.6]], spots=[{'x': 0.0, 'y': 0.0, 'z': 0.56, 'pose': 'lie', 'turn': 90, 'reach': [0.0, -0.85]}])
def bed(w=1.2, cover='#46586a', wood='#9a6e48', seed=1):
    """A proper bed with drawers under it, head at -X."""
    g = rng(seed)
    L = 2.06
    m = slab(-L / 2, -w / 2, 0.06, L / 2, w / 2, 0.34, 0.012).mat('wood', wood)
    m += slab(-L / 2 + 0.03, -w / 2 + 0.03, 0, L / 2 - 0.03, w / 2 - 0.03, 0.06, 0).mat('steel_dark')
    for i in range(3):
        m += front(L / 3 - 0.05, 0.21, wood, 'wood', handle='cup').at(-L / 2 + 0.035 + i * (L - 0.02) / 3, -w / 2, 0.10)
    m += slab(-L / 2 - 0.05, -w / 2 - 0.01, 0.06, -L / 2, w / 2 + 0.01, 0.98, 0.014).mat('wood', wood)
    m += cushion(w - 0.12, 0.44, 0.07, 0.25, 8, 0.1).rx(90).rz(-90).at(-L / 2 - 0.0, 0, 0.70).mat('leather', '#5a4030')
    m += cushion(L - 0.05, w - 0.03, 0.17, 0.2, 10, 0.03).at(0, 0, 0.33).mat('cloth', '#e2e0d8')
    for s in (-1, 1):
        m += wobble(cushion(0.42, w * 0.44, 0.13, 0.4, 9, 0.4), seed + s, 0.006, 8).rz(g.uniform(-6, 6)).at(-L / 2 + 0.27, s * w * 0.235, 0.485).mat('cloth', '#eceae2')
    ks = [(g.normal(0, 4, 2), g.uniform(0, 6)) for _ in range(6)]

    def f(u, v):
        x = L / 2 + 0.01 - u * 1.42
        y = (v - 0.5) * 2 * (w / 2 + 0.03)
        fold = sum(np.abs(np.sin(k[0] * u * 2 + k[1] * v * 2 + p)) for k, p in ks) / 6
        side = np.clip((np.abs(v - 0.5) - 0.44) / 0.06, 0, 1)
        z = 0.525 + 0.030 * fold * (0.35 + u) + 0.05 * np.exp(-(((u - 0.97) / 0.05) ** 2)) - side**1.6 * 0.20
        end = np.clip((0.03 - u) / 0.03, 0, 1)
        return x, y, z - end * 0.18

    m += grid(f, 26, 20, thick=0.02).mat('wool', cover)

    def turned(u, v):
        x = L / 2 - 1.38 - u * 0.20
        y = (v - 0.5) * 2 * (w / 2 + 0.028)
        side = np.clip((np.abs(v - 0.5) - 0.44) / 0.06, 0, 1)
        return x, y, 0.575 + 0.012 * np.sin(u * 3.1) + 0.006 * np.sin(v * 21) - side**1.6 * 0.19

    m += grid(turned, 4, 20, thick=0.012).mat('cloth', '#dcdad2')
    return m


@prop('cot', lit='atlas', density=20, solid=[[-0.98, -0.36, 0, 0.98, 0.36, 0.55]], spots=[{'x': 0, 'y': 0, 'z': 0.52, 'pose': 'lie', 'turn': 90, 'reach': [0.0, -0.6]}, {'x': 0.2, 'y': -0.12, 'pose': 'sit', 'seat': 0.5}])
def cot(blanket='#5d6b52', seed=1):
    m = slab(-0.97, -0.35, 0.33, 0.97, 0.35, 0.37, 0.008).mat('paint_worn', '#8d948f').worn(0.8)
    for x in (-0.9, 0.9):
        m += slab(x - 0.02, -0.33, 0, x + 0.02, 0.33, 0.33, 0.006).mat('paint_worn', '#8d948f').worn(0.8)
    m += cushion(1.92, 0.68, 0.11, 0.22, 9, 0.04).at(0, 0, 0.37).mat('cloth', '#c9cbc6')
    m += cushion(0.32, 0.5, 0.09, 0.4, 7, 0.4).at(-0.74, 0, 0.47).mat('cloth', '#e6e6e0')
    m += folded(0.55, 0.40, 2, seed, blanket, 'wool', 0.05).at(0.62, 0, 0.485)
    return m


# ---- Storage -------------------------------------------------------------------------------------


@prop('lockers', lit='atlas', density=18)
def lockers(n=4, tint='#7f8d83', h=1.85, seed=1, w=0.32, d=0.48):
    """A row of personal lockers: names, stickers, padlocks, one left ajar."""
    g = rng(seed)
    n = int(n)
    W = n * w
    m = slab(-W / 2, -d / 2 + 0.02, 0.08, W / 2, d / 2, h, 0.006).mat('paint_worn', tint).worn(0.6)
    m += slab(-W / 2 + 0.02, -d / 2 + 0.06, 0, W / 2 - 0.02, d / 2, 0.08, 0).mat('steel_dark')
    ajar = int(g.integers(n)) if g.random() < 0.45 else -1
    for i in range(n):
        x = -W / 2 + i * w
        door = Mesh()
        door += box(w - 0.012, 0.020, h - 0.10, 0.004).at((w - 0.012) / 2, -0.010, 0).mat('paint_worn', tint).worn(0.8)
        for k in range(5):
            door += slab(w * 0.28, -0.024, h - 0.26 + 0.022 * k, w * 0.68, -0.019, h - 0.252 + 0.022 * k, 0).mat('steel_dark').thin()
        door += slab(w - 0.075, -0.034, h * 0.50, w - 0.045, -0.018, h * 0.50 + 0.11, 0.004).mat('steel')
        if g.random() < 0.6:
            door += box(0.03, 0.014, 0.028, 0.004).at(w - 0.06, -0.040, h * 0.50 - 0.02).mat('brass')
        door += decal(f'name:{int(g.integers(1, 25))}', w=0.13).at(w * 0.42, -0.0215, h - 0.36)
        for _ in range(int(g.integers(0, 4))):
            door += decal(f'sticker:{int(g.integers(1, 17))}', w=g.uniform(0.06, 0.11)).ry(g.uniform(-12, 12)).at(g.uniform(0.08, w - 0.12), -0.0216, g.uniform(0.65, h - 0.55))
        if i == ajar:
            m += slab(x + 0.02, -d / 2 + 0.018, 0.10, x + w - 0.03, -d / 2 + 0.021, h - 0.03, 0).mat('steel_dark')
            m += door.rz(-48).at(x + 0.006, -d / 2 + 0.02, 0.09)
        else:
            m += door.at(x + 0.006, -d / 2 + 0.02, 0.09)
    for _ in range(int(g.integers(1, 4))):  # things people throw on top
        x = g.uniform(-W / 2 + 0.2, W / 2 - 0.2)
        k = g.integers(3)
        m += (carton(0.36, 0.28, 0.2, seed) if k == 0 else folded(0.3, 0.26, 3, seed + 3) if k == 1 else heap(0.4, 0.3, 0.14, seed + 5, CLOTHES[int(g.integers(8))], 'canvas')).rz(g.uniform(-20, 20)).at(x, 0.03, h)
    return m


@prop('shelving', lit='atlas', density=16)
def shelving(w=1.6, d=0.48, h=2.0, levels=4, load='mixed', seed=1, tint='#7c8a92', full=0.85):
    """Steel shelving with goods. `load`: boxes, food, parts, linen, books, mixed."""
    g = rng(seed)
    m = Mesh()
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2):
            m += slab(x - 0.02, y - 0.02, 0, x + 0.02, y + 0.02, h, 0.003).mat('paint_worn', tint).worn(0.7)
        m += slab(x - 0.003, -d / 2, h * 0.3, x + 0.003, d / 2, h * 0.33, 0).mat('paint', tint)
        m += slab(x - 0.003, -d / 2, h * 0.72, x + 0.003, d / 2, h * 0.75, 0).mat('paint', tint)
    levels = int(levels)
    gap = (h - 0.16) / levels
    for k in range(levels + 1):
        z = 0.12 + gap * k if k < levels else h - 0.03
        m += slab(-w / 2, -d / 2, z, w / 2, d / 2, z + 0.025, 0.004).mat('galv')
        m += slab(-w / 2, -d / 2 - 0.004, z - 0.008, w / 2, -d / 2 + 0.006, z + 0.03, 0.002).mat('paint_worn', tint).worn(0.8)
        if k == levels:
            break
        room = gap - 0.05
        m += goods(w - 0.10, d - 0.06, room, load, g, full).at(-w / 2 + 0.05, 0, z + 0.025)
        # A retaining bar: things stay put when the ship manoeuvres.
        m += pipe([(-w / 2, -d / 2 - 0.006, z + 0.11), (w / 2, -d / 2 - 0.006, z + 0.11)], 0.005, 0, 5).mat('steel')
    return m


def goods(w, d, h, load, g, full=0.85) -> Mesh:
    """Things along a shelf of the given clear size, from X = 0, centred on Y."""
    m = Mesh()
    x = 0.0
    kinds = {'boxes': ['carton', 'carton', 'crate'], 'food': ['tins', 'tins', 'jars', 'carton', 'bottles', 'sack'], 'parts': ['bins', 'bins', 'crate', 'carton', 'reel', 'can'],
             'linen': ['linen', 'linen', 'linen', 'bottles'], 'books': ['books'], 'mixed': ['carton', 'crate', 'bins', 'tins', 'can', 'linen'], 'medical': ['white', 'bottles', 'white', 'linen']}[load]
    while x < w - 0.12:
        k = kinds[int(g.integers(len(kinds)))]
        s = int(g.integers(1 << 30))
        if g.random() > full:
            x += g.uniform(0.12, 0.3)
            continue
        if k == 'carton':
            a, b = min(g.uniform(0.24, 0.42), w - x), min(h * g.uniform(0.55, 0.95), 0.38)
            m += carton(a - 0.012, d * g.uniform(0.7, 0.95), b, s, f'box:{int(g.integers(1, 13))}').rz(g.uniform(-3, 3)).at(x + a / 2, 0, 0)
        elif k == 'white':
            a, b = min(g.uniform(0.14, 0.26), w - x), min(h * g.uniform(0.4, 0.8), 0.24)
            q = box(a - 0.012, d * 0.7, b, 0.004).mat('paper', '#eef0ee')
            q += slab(-a / 2 + 0.006, -d * 0.35 - 0.0006, b * 0.12, a / 2 - 0.006, -d * 0.35 + 0.001, b * 0.3, 0).mat('paper', ['#3b8f8a', '#c23b3b', '#3a6ea5'][int(g.integers(3))]).thin()
            m += q.at(x + a / 2, 0, 0)
        elif k == 'crate':
            a = min(0.44, w - x)
            m += crate(a - 0.02, d * 0.92, min(h * 0.8, 0.30), ['#4b6455', '#8a5b32', '#4a5a72', '#6d6f6a'][int(g.integers(4))], label=f'box:{int(g.integers(1, 13))}').at(x + a / 2, 0, 0)
        elif k == 'bins':
            a = 0.0
            for _ in range(int(g.integers(2, 5))):
                bw, bh = 0.115, min(0.13, h * 0.45)
                if x + a + bw > w:
                    break
                c = ['#b8862c', '#3f6f8f', '#8f3b32', '#6b7378'][int(g.integers(4))]
                for lv in range(max(1, min(2, int(h / 0.17)))):
                    q = extrude([(-d * 0.42, 0), (d * 0.42, 0), (d * 0.42, bh), (-d * 0.30, bh), (-d * 0.42, bh * 0.45)], bw - 0.008, 0.002)
                    p, n = q.p.copy(), q.n.copy()
                    q.p = np.stack([p[:, 2] - (bw - 0.008) / 2, p[:, 0], p[:, 1]], 1)
                    q.n = np.stack([n[:, 2], n[:, 0], n[:, 1]], 1)
                    m += q.at(x + a + bw / 2, 0, lv * (bh + 0.012)).mat('plastic', c)
                    m += slab(x + a + 0.02, -d * 0.42 - 0.001, lv * (bh + 0.012) + bh * 0.10, x + a + bw - 0.02, -d * 0.42 + 0.001, lv * (bh + 0.012) + bh * 0.36, 0).mat('paper', '#ece9dd').thin()
                a += bw
            a += 0.02
        elif k == 'tins':
            r, th = g.uniform(0.036, 0.052), g.uniform(0.09, 0.13)
            # No red ones: a stack of those looks like a fire extinguisher.
            c = ['#c98a4a', '#3f7a4a', '#d2a83a', '#3b5f8c', '#c9c3b4'][int(g.integers(5))]
            cols = int(g.integers(2, 5))
            a = cols * r * 2.06 + 0.03
            if x + a > w:
                break
            for i in range(cols):
                for lv in range(max(1, min(3, int(h / (th * 1.05))) - (1 if g.random() < 0.4 else 0))):
                    for j in range(max(1, int(d / (r * 2.1)) - 1) if lv == 0 else 1):
                        m += tin(th, r, c).rz(g.uniform(0, 360)).at(x + r * 1.03 * (2 * i + 1), -d / 2 + r + 0.02 + j * r * 2.06, lv * th)
        elif k == 'jars':
            a = 0.0
            for _ in range(int(g.integers(3, 6))):
                if x + a + 0.09 > w:
                    break
                m += jar(g.uniform(0.10, 0.16), 0.042, ['#a8622f', '#7d2f25', '#c9a25a', '#5d6b3a'][int(g.integers(4))]).at(x + a + 0.045, g.uniform(-0.08, 0.0) - d * 0.15, 0)
                a += 0.09
            a += 0.02
        elif k == 'bottles':
            a = 0.0
            for _ in range(int(g.integers(2, 6))):
                if x + a + 0.085 > w:
                    break
                m += bottle(min(h * 0.9, g.uniform(0.2, 0.3)), 0.036, ['#d9dcd8', '#4c6b52', '#8a5a2c', '#3b6b86'][int(g.integers(4))], ['#2b2b2b', '#c23b3b', '#e6e6e6'][int(g.integers(3))]).at(x + a + 0.043, g.uniform(-0.1, 0.02) - d * 0.1, 0)
                a += 0.082
            a += 0.02
        elif k == 'sack':
            a = min(0.36, w - x)
            m += sack_mesh(a * 0.95, d * 0.8, min(h * 0.6, 0.2), s).at(x + a / 2, 0, 0)
        elif k == 'linen':
            a = min(g.uniform(0.28, 0.36), w - x)
            m += folded(a - 0.03, d * 0.8, max(2, min(6, int(h / 0.05) - 1)), s, ['#e6e4dc', '#b9c6cc', '#8fa39b', '#d6cdb8'] if load != 'medical' else ['#e9eceb', '#a9cfcb'], 'cloth', 0.042).at(x + a / 2, 0, 0)
        elif k == 'books':
            a = min(g.uniform(0.35, 0.8), w - x)
            m += books(a, s, min(h * 0.92, 0.24), d * 0.75).at(x, d * 0.25, 0)
        elif k == 'reel':
            a = 0.24
            q = cyl(0.11, 0.012, 20, 0.002).mat('plastic', '#3a3d40') + cyl(0.075, 0.11, 18, 0).at(0, 0, 0.01).mat('plastic', ['#b04a36', '#2f5f86', '#c9a23a'][int(g.integers(3))]) + cyl(0.11, 0.012, 20, 0.002).at(0, 0, 0.12).mat('plastic', '#3a3d40')
            m += q.at(x + a / 2, -0.03, 0)
        else:
            a = 0.17
            m += cyl(0.075, 0.18, 16, 0.004).at(x + a / 2, -0.04, 0).mat('paint_worn', ['#8a8f38', '#8a6a4a', '#4a5a72'][int(g.integers(3))]).worn(0.8)
            m += torus(0.045, 0.004, 14, 5).rx(70).at(x + a / 2, -0.04, 0.19).mat('steel')
        x += a + g.uniform(0.004, 0.03)
    return m


def sack_mesh(w, d, h, seed=1, tint='#b7a27c') -> Mesh:
    return wobble(cushion(w, d, h, 0.42, 9, 0.12), seed, 0.010, 11).mat('canvas', tint)


@prop('bookcase', lit='atlas', density=18)
def bookcase(w=1.1, h=1.9, d=0.30, wood='#a07650', seed=1, levels=5):
    g = rng(seed)
    m = slab(-w / 2, d / 2 - 0.015, 0, w / 2, d / 2, h, 0.002).mat('wood', wood)
    for s in (-1, 1):
        m += slab(s * w / 2 - 0.014 - s * 0.012, -d / 2, 0, s * w / 2 + 0.014 - s * 0.012, d / 2, h, 0.004).mat('wood', wood)
    m += slab(-w / 2 + 0.01, -d / 2 + 0.03, 0, w / 2 - 0.01, d / 2, 0.08, 0.002).mat('wood', wood)
    gap = (h - 0.11) / levels
    for k in range(int(levels) + 1):
        z = 0.08 + gap * k
        m += slab(-w / 2 + 0.012, -d / 2 + 0.004, z, w / 2 - 0.012, d / 2, z + 0.024, 0.003).mat('wood', wood)
        if k == levels:
            break
        x = -w / 2 + 0.04
        while x < w / 2 - 0.1:
            r = g.random()
            if r < 0.72:
                b = min(g.uniform(0.25, 0.6), w / 2 - 0.04 - x)
                m += books(b, int(g.integers(1 << 30)), min(gap - 0.06, 0.25), d * 0.7).at(x, d / 2 - 0.03, z + 0.024)
                x += b + 0.02
            elif r < 0.86:
                m += pile(int(g.integers(2, 4)), int(g.integers(1 << 30))).at(x + 0.12, 0.0, z + 0.024)
                x += 0.26
            else:
                m += (pot(0.055, 0.08) + leaves(9, 0.13, 0.035, 0.7, int(g.integers(99))).at(0, 0, 0.07)).at(x + 0.09, 0, z + 0.024) if r < 0.93 else jar(0.12, 0.045, '#7a9aa8').at(x + 0.08, 0, z + 0.024)
                x += 0.2
    m += pipe([(-w / 2 + 0.03, -d / 2 + 0.01, 0.08 + gap * 2 + 0.10), (w / 2 - 0.03, -d / 2 + 0.01, 0.08 + gap * 2 + 0.10)], 0.004, 0, 5).mat('brass')
    return m


@prop('cabinet', lit='atlas', density=20)
def cabinet(w=0.9, d=0.45, h=0.9, tint='#7f8d83', mat='paint', doors=2, drawers=1, top='#c9b594', top_mat='laminate'):
    m = slab(-w / 2, -d / 2 + 0.02, 0.08, w / 2, d / 2, h - 0.03, 0.004).mat(mat, tint)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.07, 0, w / 2 - 0.02, d / 2, 0.08, 0).mat('steel_dark')
    m += slab(-w / 2 - 0.008, -d / 2 - 0.012, h - 0.03, w / 2 + 0.008, d / 2, h, 0.006).mat(top_mat, top)
    n = int(doors)
    dh = 0.15 if drawers else 0.0
    for i in range(n):
        x = -w / 2 + 0.004 + i * (w - 0.008) / n
        ww = (w - 0.008) / n - 0.005
        m += front(ww, h - 0.13 - dh, tint, mat, handle='right' if i % 2 == 0 else 'left').at(x, -d / 2 + 0.02, 0.09)
        if drawers:
            m += front(ww, dh - 0.01, tint, mat).at(x, -d / 2 + 0.02, h - 0.035 - dh)
    return m


@prop('wardrobe', lit='atlas', density=18)
def wardrobe(w=1.0, d=0.55, h=2.1, tint='#a07650', mat='wood'):
    m = slab(-w / 2, -d / 2 + 0.02, 0.06, w / 2, d / 2, h, 0.006).mat(mat, tint)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.06, 0, w / 2 - 0.02, d / 2, 0.06, 0).mat('steel_dark')
    m += front(w / 2 - 0.006, h - 0.10, tint, mat, handle='right').at(-w / 2 + 0.003, -d / 2 + 0.02, 0.08)
    m += front(w / 2 - 0.006, h - 0.10, tint, mat, handle='left').at(0.003, -d / 2 + 0.02, 0.08)
    return m


@prop('filing_cabinet', lit='atlas', density=20)
def filing_cabinet(n=3, tint='#6f7a80', seed=1):
    g = rng(seed)
    n = int(n)
    h = 0.06 + 0.33 * n
    m = slab(-0.23, -0.28, 0.0, 0.23, 0.30, h, 0.006).mat('paint_worn', tint).worn(0.7)
    for i in range(n):
        out = 0.12 if g.random() < 0.15 else 0
        m += front(0.44, 0.315, tint, 'paint_worn', handle='bar', label=f'name:{int(g.integers(1, 25))}').at(-0.22, -0.28 - out, 0.035 + 0.33 * i)
        if out:
            m += slab(-0.20, -0.28 - out, 0.05 + 0.33 * i, 0.20, -0.28, 0.30 + 0.33 * i, 0).mat('steel_dark')
    return m


# ---- On walls ------------------------------------------------------------------------------------


@prop('coat_hooks', solid=None)
def coat_hooks(n=4, seed=1, tints=''):
    """A rail of hooks with what people left on them. Put it at z = 1.65."""
    g = rng(seed)
    n = int(n)
    w = 0.26 * n
    cs = tints.split('|') if tints else list(CLOTHES)
    m = slab(-w / 2, -0.02, -0.045, w / 2, 0, 0.045, 0.005).mat('wood', '#a07650')
    was = 0.0
    for i in range(n):
        x = -w / 2 + 0.13 + 0.26 * i
        m += pipe([(x, -0.018, 0.02), (x, -0.075, 0.015), (x, -0.085, 0.055)], 0.006, 0.02, 6).mat('steel')
        r = g.random()
        # Two jackets side by side would hang through each other.
        if was < 0.55 and i:
            r = 0.55 + r * 0.6
        was = r
        if r < 0.55:
            m += coat(cs[int(g.integers(len(cs)))], int(g.integers(999)), g.uniform(0.70, 0.86)).at(x, -0.0, 0.0)
        elif r < 0.75:
            m += draped(0.27, 0.60, int(g.integers(999)), ['#c9b08a', '#a9b7bd', '#b9603f'][int(g.integers(3))]).at(x, -0.055, 0.02)
        elif r < 0.88:  # a cap, hung by its strap
            q = stack([(-0.005, 0.080, 0.094), (0.0, 0.084, 0.098), (0.026, 0.086, 0.100), (0.056, 0.080, 0.093), (0.078, 0.060, 0.070), (0.090, 0.030, 0.036), (0.093, 0.0, 0.0)], 20).mat('cloth', '#2f3a45')
            q += grid(lambda u, v: ((u - 0.5) * 0.150 * (1 - 0.10 * v), -0.088 - 0.062 * v * np.sqrt(np.clip(1 - ((u - 0.5) * 1.9) ** 2, 0, 1)), 0.004 - 0.020 * v - 0.05 * (u - 0.5) ** 2), 8, 4).mat('cloth', '#273039')
            q += sphere(0.007, 8, 4).at(0, 0, 0.094).mat('cloth', '#273039')
            m += q.rx(74).at(x, -0.030, -0.075)
    return m


@prop('wall_shelf', solid=None)
def wall_shelf(w=0.8, seed=1, wood='#a07650', what='books'):
    g = rng(seed)
    d = 0.2
    m = slab(-w / 2, -d, 0, w / 2, 0, 0.022, 0.003).mat('wood', wood)
    for x in (-w * 0.36, w * 0.36):
        m += extrude([(0, 0), (d * 0.8, 0), (0, -0.10)], 0.012, 0.002).ry(0).rx(90).rz(-90).at(x + 0.006, 0, 0).mat('steel_dark')
    m += pipe([(-w / 2 + 0.01, -d + 0.008, 0.06), (w / 2 - 0.01, -d + 0.008, 0.06)], 0.0035, 0, 5).mat('steel')
    x = -w / 2 + 0.03
    while x < w / 2 - 0.12:
        r = g.random()
        if what == 'books' and r < 0.6:
            b = min(g.uniform(0.18, 0.4), w / 2 - 0.03 - x)
            m += books(b, int(g.integers(1 << 30)), 0.2, 0.13).at(x, -0.02, 0.022)
            x += b + 0.03
        elif r < 0.7:
            m += (pot(0.05, 0.075, ['#a7694c', '#5d7a78', '#c9b594'][int(g.integers(3))]) + leaves(10, 0.14, 0.03, 0.9, int(g.integers(99))).at(0, 0, 0.065)).at(x + 0.07, -d / 2, 0.022)
            x += 0.18
        elif r < 0.85:
            m += jar(g.uniform(0.08, 0.13), 0.036, ['#a8622f', '#7a9aa8', '#c9a25a'][int(g.integers(3))]).at(x + 0.05, -d / 2, 0.022)
            x += 0.12
        else:
            f = slab(-0.05, -0.006, 0, 0.05, 0.006, 0.14, 0.003).mat('wood', '#5a4030') + decal(f'photo:{int(g.integers(1, 17))}', w=0.08).at(0, -0.0075, 0.014)
            m += f.rx(-12).at(x + 0.07, -d / 2, 0.022)
            x += 0.15
    return m


@prop('picture', solid=None)
def picture(pic='art:1', w=0.6, frame='#5a4030'):
    d = decal(pic, w=w)
    h = float(np.ptp(d.p[:, 2])) if len(d.p) else w * 0.7
    b = 0.028
    m = slab(-w / 2 - b, -0.022, -b, w / 2 + b, 0, h + b, 0.005).mat('wood', frame)
    m += slab(-w / 2 - 0.004, -0.0235, -0.004, w / 2 + 0.004, -0.02, h + 0.004, 0).mat('paper', '#e9e4d6').thin()
    m += d.at(0, -0.0245, 0) if len(d.p) else Mesh()
    return m


@prop('noticeboard', solid=None, lit='atlas', density=24)
def noticeboard(w=1.2, h=0.8, seed=1, felt='#8a7a5a'):
    g = rng(seed)
    m = slab(-w / 2, -0.02, 0, w / 2, 0, h, 0.004).mat('wood', '#a07650')
    m += slab(-w / 2 + 0.025, -0.0215, 0.025, w / 2 - 0.025, -0.015, h - 0.025, 0).mat('foam', felt)
    placed = []
    for _ in range(60):
        name = f'paper:{int(g.integers(1, 25))}' if g.random() < 0.8 else f'photo:{int(g.integers(1, 17))}'
        d = decal(name)
        if not len(d.p):
            break
        pw, ph = float(np.ptp(d.p[:, 0])), float(np.ptp(d.p[:, 2]))
        k = min(1.0, 0.30 / max(pw, ph))
        pw, ph = pw * k, ph * k
        x, z = g.uniform(-w / 2 + 0.05 + pw / 2, w / 2 - 0.05 - pw / 2), g.uniform(0.05, h - 0.05 - ph)
        if any(abs(x - a) < (pw + c) / 2 * 0.86 and abs(z + ph / 2 - b) < (ph + e) / 2 * 0.86 for a, b, c, e in placed):
            continue
        placed.append((x, z + ph / 2, pw, ph))
        m += d.scale(k).ry(g.uniform(-4, 4)).at(x, -0.0225 - 0.0003 * len(placed), z)
        m += sphere(0.005, 7).at(x, -0.026, z + ph - 0.012).mat('plastic', ['#c23b3b', '#3a6ea5', '#d2a83a', '#3f7a4a'][int(g.integers(4))])
        if len(placed) > w * h * 11:
            break
    return m


@prop('whiteboard', solid=None, lit='atlas', density=20)
def whiteboard(w=1.4, h=0.9, pic='board:1'):
    m = slab(-w / 2, -0.02, 0, w / 2, 0, h, 0.004).mat('steel')
    m += slab(-w / 2 + 0.02, -0.0212, 0.02, w / 2 - 0.02, -0.015, h - 0.02, 0).mat('laminate', '#f1f2f0')
    m += decal(pic, h=h - 0.10).at(0, -0.0225, 0.05)
    m += slab(-w * 0.3, -0.075, -0.012, w * 0.3, 0, 0.004, 0.003).mat('steel')
    for i, c in enumerate(('#c23b3b', '#2f5f86', '#1d1f21')):
        m += cyl(0.007, 0.12, 7, 0.001).ry(90).at(-0.2 + i * 0.15, -0.045, 0.012).mat('plastic', c)
    m += slab(0.25, -0.065, 0.004, 0.36, -0.02, 0.035, 0.006).mat('foam', '#3a3d40')
    return m


@prop('clock', solid=None)
def clock(r=0.15, rim='#3a3d40', ahead=0):
    """Goes round once in 24 hours, midnight on top. The game draws the hands, which show the ship's time
    (src/render/clocks.ts); `ahead`: by how many hours it differs, for one that shows a port's."""
    m = lathe([(0, 0), (r, 0), (r * 1.02, 0.01), (r * 1.02, 0.035), (r * 0.95, 0.04), (r * 0.93, 0.026), (0, 0.026)], 28, 30).rx(90).mat('plastic', rim)
    m += cyl(r * 0.93, 0.002, 28, 0).rx(90).at(0, -0.0268, 0).mat('paper', '#f0ede2')
    m += decal('dial:clock', h=r * 1.8).at(0, -0.0298, -r * 0.9)
    return m, {'clock': (0.0298, r, ahead)}


@prop('mirror', solid=None)
def mirror(w=0.5, h=0.7):
    m = extrude(rrect(w, h, 0.03, 3), 0.014, 0.003).rx(90).at(0, 0, h / 2).mat('steel')
    m += extrude(rrect(w - 0.03, h - 0.03, 0.02, 3), 0.002, 0).rx(90).at(0, -0.0135, h / 2).mat('mirror')
    return m


@prop('tv', solid=None)
def tv(w=1.3, pic='tv:1', strength=0.75, group='always'):
    h = w * 0.5625
    m = extrude(rrect(w + 0.03, h + 0.03, 0.012, 2), 0.035, 0.004).rx(90).at(0, -0.03, h / 2 + 0.015).mat('plastic', '#121314')
    m += slab(-w * 0.2, -0.035, h * 0.25, w * 0.2, 0, h * 0.75, 0.006).mat('steel_dark')
    m += display(pic, w, h, strength, group).at(0, -0.0662, 0.015)
    return m, {'lamps': [lamp((0, -0.075, 0.015 + h / 2), (w / 2, 0, 0), (0, 0, h / 2), '#a9c4e8', 0.8 * strength, way='front')]}


@prop('wall_light', solid=None)
def wall_light(tint='#ffd2a0', strength=5.0, w=0.26, group='always', power=1.6):
    """A caged lamp on a wall. `strength` is how bright its glass looks, `power` how much more light it gives than that."""
    m = slab(-w / 2, -0.03, -0.05, w / 2, 0, 0.05, 0.008).mat('steel')
    m += box(w - 0.03, 0.07, 0.085, 0.02, 2).at(0, -0.055, -0.0425).glow(tint, strength, group)
    for x in (-w / 2 + 0.01, 0, w / 2 - 0.01):
        m += pipe([(x, -0.02, 0.048), (x, -0.097, 0.044), (x, -0.097, -0.044), (x, -0.02, -0.048)], 0.004, 0.02, 5).mat('steel')
    return m, {'lamps': [lamp((0, -0.10, 0), (w / 2 - 0.02, 0, 0), (0, 0, 0.04), tint, strength * power, {'day': 0, 'night': 1, 'always': 2}[group], way='front')]}


# ---- Lamps, plants, odds and ends ----------------------------------------------------------------


@prop('desk_lamp', solid=None)
def desk_lamp(tint='#3f6f5a', on=1, light='#ffd9a0'):
    m = lathe([(0, 0), (0.075, 0), (0.078, 0.006), (0.07, 0.016), (0.015, 0.024), (0, 0.024)], 20).mat('paint', tint)
    m += pipe([(0, 0, 0.02), (0.0, 0.10, 0.22)], 0.006, 0, 6).mat('brass')
    m += pipe([(0, 0.10, 0.22), (0, -0.10, 0.40)], 0.006, 0, 6).mat('brass')
    m += sphere(0.012, 8).at(0, 0.10, 0.22).mat('brass')
    s = lathe([(0.022, 0.075), (0.028, 0.06), (0.075, 0.0), (0.072, 0.0), (0.024, 0.058)], 18, 40).mat('paint', tint)
    s += lathe([(0, 0.075), (0.022, 0.075)], 12).mat('paint', tint)
    s += sphere(0.026, 10).at(0, 0, 0.022).glow(light, 9 if on else 0.05, 'always')
    m += s.rx(24).at(0, -0.12, 0.345)
    lamps = [lamp((0, -0.125, 0.34), (0.05, 0, 0), (0, 0.046, 0.02), light, 26, way='down')] if on else []
    return m, {'lamps': lamps}


@prop('pendant', solid=None)
def pendant(drop=0.85, tint='#b9532f', light='#ffcf94', strength=30, r=0.17):
    """An enamel lamp on a flex over a table; its zero is on the ceiling."""
    shade = lathe([(r, 0.0), (r * 0.75, 0.065), (0.075, 0.105), (0.034, 0.12), (0.026, 0.14)], 26, 40).mat('paint', tint)
    shade += lathe([(0.03, 0.112), (0.072, 0.098), (r * 0.73, 0.060), (r - 0.004, 0.0)], 26, 40).glow(light, 1.5, 'always')
    shade += torus(r - 0.002, 0.004, 26, 6).mat('steel')
    shade += sphere(0.036, 12).at(0, 0, 0.045).glow(light, 11, 'always')
    shade += cyl(0.024, 0.05, 12, 0.004).at(0, 0, 0.13).mat('brass')
    m = shade.at(0, 0, -drop)
    m += cyl(0.045, 0.022, 14, 0.004).at(0, 0, -0.022).mat('paint', '#d9d5c8')
    m += pipe([(0, 0, -0.02), (0.004, 0, -drop * 0.5), (0, 0, 0.17 - drop)], 0.0035, 0, 5).mat('plastic', '#1d1f21')
    return m, {'lamps': [
        lamp((0, 0, 0.03 - drop), (r * 0.6, 0, 0), (0, r * 0.6, 0), light, strength, way='down'),
        lamp((0, 0, 0.16 - drop), (0.05, 0, 0), (0, 0.05, 0), light, strength * 0.35, way='up'),
    ]}


@prop('floor_lamp', solid=[[-0.16, -0.16, 0, 0.16, 0.16, 1.6]])
def floor_lamp(shade='#e8d3a8', light='#ffcf94', on=1):
    m = lathe([(0, 0), (0.14, 0), (0.145, 0.008), (0.12, 0.02), (0.014, 0.03), (0.012, 1.30), (0, 1.30)], 18).mat('steel_dark')
    m += lathe([(0.19, 1.22), (0.13, 1.56)], 24, 60).glow(shade, 1.5, 'always')
    m += lathe([(0.128, 1.56), (0.188, 1.22)], 24, 60).glow(shade, 2.2, 'always')
    m += sphere(0.035, 10).at(0, 0, 1.36).glow(light, 8, 'always')
    l = [lamp((0, 0, 1.24), (0.13, 0, 0), (0, 0.13, 0), light, 5, way='down'), lamp((0, 0, 1.55), (0.09, 0, 0), (0, 0.09, 0), light, 6, way='up')]
    l += [lamp((0.155 * math.cos(a), 0.155 * math.sin(a), 1.39), (-0.09 * math.sin(a), 0.09 * math.cos(a), 0), (0, 0, 0.16), light, 1.3, 2) for a in (0.0, 1.57, 3.14, 4.71)]
    return m, {'lamps': l if on else []}


@prop('plant', solid=[[-0.17, -0.17, 0, 0.17, 0.17, 0.9]])
def plant(size=1.0, seed=1, kind='broad', pot_tint='#a7694c'):
    s = float(size)
    m = pot(0.17 * s, 0.26 * s, pot_tint)
    g = rng(seed)
    z = 0.23 * s
    if kind == 'broad':
        for i in range(7):
            a, h = g.uniform(0, 360), g.uniform(0.35, 0.85) * s
            top = np.array([0.18 * s * math.cos(math.radians(a)), 0.18 * s * math.sin(math.radians(a)), z + h])
            m += pipe([(0.03 * math.cos(a), 0.03 * math.sin(a), z), (top[0] * 0.4, top[1] * 0.4, z + h * 0.6), tuple(top)], 0.005 * s, 0.1, 5).mat('plastic', '#4a6b38')
            m += leaves(3, 0.30 * s, 0.13 * s, 0.75, int(g.integers(999)), '#3f6f3a', 0.45).rz(a).at(*top)
    elif kind == 'tall':
        for k in range(3):
            x, y = g.uniform(-0.05, 0.05, 2) * s
            h = g.uniform(0.7, 1.25) * s
            m += pipe([(x, y, z), (x * 1.8, y * 1.8, z + h)], 0.011 * s, 0, 6).mat('wood', '#8a6747')
            m += leaves(16, 0.38 * s, 0.045 * s, 1.1, int(g.integers(999)), '#4c7a40', 0.75).at(x * 1.8, y * 1.8, z + h)
    else:  # fern
        m += leaves(26, 0.42 * s, 0.07 * s, 1.0, seed, '#5a8a48', 0.95).at(0, 0, z)
        m += leaves(16, 0.30 * s, 0.06 * s, 0.7, int(seed) + 7, '#6a9a54', 1.3).at(0, 0, z)
    return m


@prop('small_plant', solid=None)
def small_plant(seed=1, tint='#c9b594', kind=0):
    m = pot(0.055, 0.08, tint)
    if int(kind) == 1:  # cactus
        m += wobble(stack([(0.07, 0.022, 0.022), (0.10, 0.032, 0.032), (0.16, 0.030, 0.030), (0.19, 0.012, 0.012)], 12), seed, 0.002, 60).mat('plastic', '#4f7a55')
    else:
        m += leaves(15, 0.16, 0.035, 0.8, seed, '#5a8a48', 0.9).at(0, 0, 0.07)
    return m


@prop('rug', solid=None, lit='atlas', density=16)
def rug(w=2.0, d=1.4, pic='rug:1', tint='#7a4b3a', border='#c9b594'):
    m = plane(w, d, 4, 3).at(0, 0, 0.007).mat('carpet', tint)
    m += plane(w, 0.05, 6, 1).at(0, d / 2 - 0.10, 0.0078).mat('carpet', border)
    m += plane(w, 0.05, 6, 1).at(0, -d / 2 + 0.10, 0.0078).mat('carpet', border)
    m += plane(w * 0.7, 0.03, 6, 1).at(0, d / 2 - 0.19, 0.0078).mat('carpet', border)
    m += plane(w * 0.7, 0.03, 6, 1).at(0, -d / 2 + 0.19, 0.0078).mat('carpet', border)
    for i in range(5):
        q = plane(0.17, 0.17).rz(45).scale(1, 1.4, 1).at(-w * 0.32 + w * 0.16 * i, 0, 0.0079).mat('carpet', border)
        m += q
        m += plane(0.09, 0.09).rz(45).scale(1, 1.4, 1).at(-w * 0.32 + w * 0.16 * i, 0, 0.0084).mat('carpet', tint)
    for s in (-1, 1):
        for i in range(int(d / 0.05)):
            y = -d / 2 + 0.025 + 0.05 * i
            m += plane(0.05, 0.012).at(s * (w / 2 + 0.024), y, 0.003).mat('cloth', border).thin()
    m += slab(-w / 2, -d / 2, 0.0, w / 2, d / 2, 0.0068, 0.003).mat('carpet', tint)
    return m


@prop('bin', solid='box')
def bin_(tint='#5f6a6e', r=0.15, h=0.36, full=1):
    m = lathe([(0, 0), (r * 0.82, 0), (r, h), (r * 0.97, h), (r * 0.80, 0.01), (0, 0.01)], 18, 40).mat('paint', tint)
    if full:
        m += heap(r * 1.7, r * 1.7, 0.09, 3, '#e6e2d6', 'paper').at(0, 0, h * 0.72)
    return m


@prop('radio', solid=None)
def radio(tint='#8a5b3a'):
    m = box(0.30, 0.10, 0.17, 0.014, 2).mat('wood', tint)
    m += slab(-0.14, -0.053, 0.02, 0.03, -0.049, 0.15, 0.002).mat('perf', '#c9b594')
    m += slab(0.045, -0.053, 0.10, 0.14, -0.049, 0.145, 0.001).glow('#ffcf7a', 0.9, 'always')
    for x in (0.065, 0.118):
        m += knob(0.016, 0.018, 'brass').at(x, -0.05, 0.052)
    m += pipe([(0.12, 0.03, 0.17), (0.16, 0.05, 0.42)], 0.0022, 0, 5).mat('steel')
    return m


@prop('desk_fan', solid=None)
def desk_fan(tint='#5d7a78', r=0.13):
    m = lathe([(0, 0), (0.08, 0), (0.084, 0.008), (0.06, 0.022), (0.014, 0.03), (0.012, 0.14), (0, 0.14)], 18).mat('paint', tint)
    q = cyl(0.036, 0.09, 14, 0.008).rx(90).at(0, 0.09, 0).mat('paint', tint)
    for k in (0.4, 0.7, 1.0):
        for y in ((-0.045, 0.02) if k == 1.0 else (-0.055,)):
            q += torus(r * k, 0.0022, 24, 4).rx(90).at(0, y, 0).mat('steel')
    for i in range(12):
        a = math.radians(30 * i)
        q += pipe([(0, -0.062, 0), (r * 0.7 * math.cos(a), -0.055, r * 0.7 * math.sin(a)), (r * math.cos(a), -0.045, r * math.sin(a)), (r * math.cos(a), 0.02, r * math.sin(a)), (0.03 * math.cos(a), 0.03, 0.03 * math.sin(a))], 0.0014, 0.0, 4).mat('steel').thin()
    for i in range(4):
        q += grid(lambda u, v: ((0.03 + 0.085 * v), -0.018 + 0.03 * (u - 0.5), (u - 0.5) * (0.04 + 0.06 * v)), 3, 4, thick=0.002).ry(90 * i + 20).mat('plastic', '#c9ccc8')
    m += q.rx(-6).at(0, 0, 0.14 + r)
    return m
