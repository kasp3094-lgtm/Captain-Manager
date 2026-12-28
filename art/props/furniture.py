"""Furniture: tables, seats, beds, storage, lamps, and what hangs on walls."""
import math

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, bar, box, cushion, cyl, extrude, lathe, pipe, rrect, slab, soft, sphere, sweep, torus
from kit.parts import (CLOTHES, CRATES, DARK, GREY, books, bottle, carton, coat, crate, crt, draped, folded, front, grid, heap, jar, knob, loft, oval, pile, rng, stack, tin, wire, wobble)
from kit.scene import lamp, prop

SIT = 0.46


# ---- Tables --------------------------------------------------------------------------------------


@prop('mess_table', lit='atlas', density=22)
def mess_table(w=1.8, d=0.8, top='steel', tint='#a4abab'):
    """A mess table bolted to the deck: a steel top with a raised edge, so trays stay on it when the ship
    moves, on two gusseted posts."""
    m = extrude(rrect(w, d, 0.05, 4), 0.022, 0.004).at(0, 0, 0.716).mat(top, tint)
    m += sweep([(x, y, 0.736) for x, y in rrect(w - 0.012, d - 0.012, 0.05, 4)] + [(w / 2 - 0.006, d / 2 - 0.056, 0.736)], rrect(0.012, 0.022, 0.004, 1), caps=False, angle=100).mat('steel').worn(0.9)
    m += extrude(rrect(w - 0.05, d - 0.05, 0.04, 3), 0.020, 0.002).at(0, 0, 0.697).mat('steel_dark')
    for s in (-1, 1):
        x = s * (w / 2 - 0.36)
        m += slab(x - 0.04, -0.055, 0.012, x + 0.04, 0.055, 0.70, 0.010).mat('paint_worn', DARK).worn(0.9)
        m += slab(x - 0.12, -0.15, 0.0, x + 0.12, 0.15, 0.012, 0.004).mat('paint_worn', DARK).worn(0.9)
        for bx in (-0.09, 0.09):
            for by in (-0.12, 0.12):
                m += cyl(0.011, 0.010, 6, 0.002).at(x + bx, by, 0.012).mat('steel')
        for k in (-1, 1):  # gussets under the top, fore and aft
            q = extrude([(0, 0), (d * 0.36 - 0.055, 0), (d * 0.36 - 0.055, -0.03), (0.03, -0.20), (0, -0.20)], 0.008, 0.001).rx(90).at(0, 0.004, 0)
            m += q.rz(90 * k).at(x, k * 0.055, 0.698).mat('paint_worn', DARK).worn(0.9)
    m += slab(-w / 2 + 0.36, -0.018, 0.27, w / 2 - 0.36, 0.018, 0.32, 0.006).mat('paint_worn', DARK).worn(1.0)
    return m


@prop('bench', lit='atlas', density=22, spots=[{'x': -0.55, 'y': 0, 'pose': 'sit', 'seat': 0.45}, {'x': 0.0, 'y': 0, 'pose': 'sit', 'seat': 0.45}, {'x': 0.55, 'y': 0, 'pose': 'sit', 'seat': 0.45}])
def bench(w=1.7, d=0.32, pad=''):
    """A steel bench, its plate worn bright where people sit; `pad`: the colour of a thin vinyl cushion."""
    top = 0.435 if pad else 0.45
    m = slab(-w / 2, -d / 2, top - 0.028, w / 2, d / 2, top, 0.007).mat('paint_worn', GREY).worn(1.0)
    for s in (-1, 1):
        m += slab(-w / 2 + 0.01, s * (d / 2 - 0.010) - 0.006, top - 0.075, w / 2 - 0.01, s * (d / 2 - 0.010) + 0.006, top - 0.02, 0.002).mat('paint_worn', GREY).worn(0.8)
    if pad:
        for i in range(3):
            a = (w - 0.04) / 3
            m += cushion(a - 0.008, d - 0.03, 0.034, 0.2, 6, 0.05).at(-w / 2 + 0.02 + a * (i + 0.5), 0, top - 0.006).mat('leather', pad)
    else:
        for i in range(int(w / 0.12)):  # drain slots
            x = -w / 2 + 0.06 + (w - 0.12) * (i + 0.5) / int(w / 0.12)
            m += slab(x - 0.005, -d * 0.30, top - 0.001, x + 0.005, d * 0.30, top + 0.0006, 0).mat('steel_dark').thin()
    for s in (-1, 1):
        x = s * (w / 2 - 0.22)
        m += pipe([(x, -d / 2 + 0.03, 0.01), (x, -d / 2 + 0.05, top - 0.03), (x, d / 2 - 0.05, top - 0.03), (x, d / 2 - 0.03, 0.01)], 0.016, 0.03, 8).mat('paint_worn', DARK).worn(0.8)
        m += slab(x - 0.035, -d / 2, 0, x + 0.035, d / 2, 0.010, 0.003).mat('steel_dark')
    m += pipe([(-w / 2 + 0.22, 0, top - 0.09), (w / 2 - 0.22, 0, top - 0.09)], 0.012, 0, 6).mat('paint_worn', DARK)
    return m


@prop('coffee_table', lit='atlas', density=22)
def coffee_table(w=1.1, d=0.55, h=0.40, top='steel', tint='#9da4a4'):
    """A low table of angle iron and plate."""
    m = slab(-w / 2, -d / 2, h - 0.022, w / 2, d / 2, h, 0.005).mat(top, tint)
    for s in (-1, 1):
        m += slab(-w / 2 + 0.004, s * (d / 2 - 0.006) - 0.004, h - 0.055, w / 2 - 0.004, s * (d / 2 - 0.006) + 0.004, h - 0.02, 0.001).mat('paint_worn', DARK)
        m += slab(s * (w / 2 - 0.006) - 0.004, -d / 2 + 0.004, h - 0.055, s * (w / 2 - 0.006) + 0.004, d / 2 - 0.004, h - 0.02, 0.001).mat('paint_worn', DARK)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.03, 0.12, w / 2 - 0.03, d / 2 - 0.03, 0.128, 0.001).mat('perf', GREY)
    for x in (-w / 2 + 0.03, w / 2 - 0.03):
        for y in (-d / 2 + 0.03, d / 2 - 0.03):
            m += slab(x - 0.018, y - 0.018, 0, x + 0.018, y + 0.018, h - 0.02, 0.003).mat('paint_worn', DARK).worn(0.9)
    return m


@prop('side_table')
def side_table(r=0.24, h=0.50):
    m = lathe([(0, 0), (0.15, 0), (0.15, 0.008), (0.03, 0.022), (0.018, 0.04), (0.018, h - 0.03), (0.06, h - 0.02), (0, h - 0.02)], 18).mat('paint_worn', DARK)
    m += lathe([(0, 0), (r - 0.004, 0), (r, 0.004), (r, 0.030), (r - 0.006, 0.030), (r - 0.006, 0.022), (0, 0.022)], 26).at(0, 0, h - 0.024).mat('steel', '#a4abab')
    return m


@prop('conference_table', lit='atlas', density=20)
def conference_table(w=3.6, d=1.2, top='wood', tint='#4a3122', inlay=1):
    """A long table: old dark wood with a brass-bound edge for the wardroom, plate steel elsewhere."""
    wood = top == 'wood'
    m = extrude(rrect(w, d, min(0.30, d * 0.28) if wood else 0.06, 7), 0.035, 0.008).at(0, 0, 0.715).mat(top, tint)
    m += extrude(rrect(w + 0.010, d + 0.010, min(0.305, d * 0.285) if wood else 0.063, 7), 0.018, 0.003).at(0, 0, 0.708).mat('brass' if wood else 'steel_dark', '#8a7446' if wood else None)
    m += extrude(rrect(w - 0.10, d - 0.10, min(0.26, d * 0.24) if wood else 0.04, 7), 0.03, 0.004).at(0, 0, 0.685).mat('steel_dark')
    if inlay:
        m += extrude(rrect(w * 0.72, 0.34, 0.02, 3), 0.004, 0.001).at(0, 0, 0.7485).mat('leather', '#262a29')
    for s in (-1, 1):
        x = s * w * 0.29
        m += slab(x - 0.06, -d * 0.16, 0.014, x + 0.06, d * 0.16, 0.69, 0.012).mat('paint_worn', DARK).worn(0.9)
        m += slab(x - 0.16, -d * 0.30, 0.0, x + 0.16, d * 0.30, 0.014, 0.004).mat('paint_worn', DARK).worn(0.9)
        m += slab(x - 0.10, -d * 0.32, 0.655, x + 0.10, d * 0.32, 0.69, 0.006).mat('paint_worn', DARK)
        for bx in (-0.13, 0.13):
            for by in (-d * 0.26, d * 0.26):
                m += cyl(0.012, 0.011, 6, 0.002).at(x + bx, by, 0.014).mat('steel')
    return m


@prop('desk', lit='atlas', density=22, solid=[[-0.7, -0.33, 0, 0.7, 0.33, 0.76]], spots=[{'x': -0.12, 'y': -0.52, 'turn': 180, 'pose': 'type', 'seat': SIT}])
def desk(w=1.4, d=0.66, top='#38423f', body='#646d6d', mat='vinyl', seed=1):
    """A steel desk built like a safe: green lino on top in a metal edge, drawers on the right (as you sit),
    dents, a number on its side. Knees go at -Y."""
    g = rng(seed)
    m = slab(-w / 2 + 0.012, -d / 2 + 0.012, 0.727, w / 2 - 0.012, d / 2 - 0.012, 0.7565, 0.001).mat(mat, top)
    m += slab(-w / 2, -d / 2, 0.722, w / 2, d / 2, 0.755, 0.010, 2).mat('steel').worn(1.0)
    m += slab(-w / 2 + 0.015, -d / 2 + 0.02, 0.695, w / 2 - 0.015, d / 2 - 0.02, 0.724, 0.003).mat('paint_worn', body)
    m += slab(-w / 2 + 0.03, d / 2 - 0.05, 0.16, w / 2 - 0.03, d / 2 - 0.03, 0.71, 0.003).mat('paint_worn', body)
    px = w / 2 - 0.23
    m += slab(px - 0.20, -d / 2 + 0.045, 0.05, px + 0.20, d / 2 - 0.045, 0.70, 0.010).mat('paint_worn', body).worn(0.9)
    z = 0.075
    for h in (0.29, 0.155, 0.155):
        out = 0.10 if g.random() < 0.14 else 0.0
        m += front(0.38, h - 0.010, body, 'paint_worn', handle='bar').at(px - 0.19, -d / 2 + 0.045 - out, z)
        if out:
            m += slab(px - 0.17, -d / 2 + 0.05 - out, z + 0.01, px + 0.17, -d / 2 + 0.05, z + h - 0.03, 0).mat('paint', '#2b2e30')
        z += h
    m += slab(-w / 2 + 0.03, -d / 2 + 0.05, 0.02, -w / 2 + 0.075, d / 2 - 0.05, 0.70, 0.010).mat('paint_worn', body).worn(0.9)
    for x, a in ((-w / 2 + 0.052, 0.030), (px, 0.17)):
        m += slab(x - a, -d / 2 + 0.07, 0, x + a, d / 2 - 0.07, 0.05, 0).mat('steel_dark')
    return m


# ---- Seats ---------------------------------------------------------------------------------------


@prop('stool', spots=[{'x': 0, 'y': 0, 'pose': 'sit', 'seat': 0.47}])
def stool(seat='', h=0.47):
    """A steel stool: a dished seat with a slot to carry it by, on splayed legs."""
    m = lathe([(0, 0.020), (0.156, 0.024), (0.156, 0.0), (0.160, 0.0), (0.163, 0.024), (0.160, 0.034), (0.150, 0.036), (0.10, 0.028), (0, 0.026)], 24, 40).at(0, 0, h - 0.034).mat('paint_worn', seat or GREY).worn(1.0)
    m += slab(-0.040, -0.011, h - 0.0075, 0.040, 0.011, h - 0.0045, 0).mat('steel_dark').thin()
    for i in range(4):
        a = math.radians(45 + 90 * i)
        m += pipe([(0.118 * math.cos(a), 0.118 * math.sin(a), h - 0.016), (0.196 * math.cos(a), 0.196 * math.sin(a), 0.0)], 0.0115, 0, 7).mat('paint_worn', seat or GREY)
        m += cyl(0.016, 0.02, 9, 0.004).at(0.194 * math.cos(a), 0.194 * math.sin(a), 0).mat('rubber_flat')
    m += torus(0.166, 0.0075, 24, 6).at(0, 0, 0.17).mat('steel')
    return m


@prop('office_chair', spots=[{'x': 0, 'y': 0.0, 'pose': 'sit', 'seat': SIT}], solid=[[-0.27, -0.26, 0, 0.27, 0.27, 0.9]])
def office_chair(tint='#2e3432', trim='#50585a'):
    """A steel swivel chair with thick vinyl pads, squeaks included."""
    m = Mesh()
    for i in range(4):
        a = math.radians(90 * i + 45)
        c, s = math.cos(a), math.sin(a)
        m += pipe([(0.02 * c, 0.02 * s, 0.125), (0.20 * c, 0.20 * s, 0.105), (0.28 * c, 0.28 * s, 0.07)], 0.019, 0.06, 7).mat('paint_worn', trim).worn(1.0)
        m += cyl(0.026, 0.030, 10, 0.006).rx(90).rz(math.degrees(a)).at(0.285 * c, 0.285 * s, 0.027).mat('rubber_flat')
    m += cyl(0.032, 0.12, 12).at(0, 0, 0.10).mat('paint_worn', trim)
    m += cyl(0.017, 0.20, 10).at(0, 0, 0.21).mat('steel')
    m += slab(-0.21, -0.20, 0.378, 0.21, 0.20, 0.400, 0.012).mat('paint_worn', trim).worn(1.0)
    m += cushion(0.46, 0.45, 0.075, 0.22, 9, 0.02).at(0, 0, 0.392).mat('leather', tint)
    # Back: a pad in a steel shell, on a flat spring.
    m += bar([(0, 0.14, 0.385), (0, 0.262, 0.40), (0, 0.285, 0.66)], 0.055, 0.010, 0.06).mat('steel')

    def f(u, v):
        x = (u - 0.5) * 0.42
        return x, 0.268 - 0.62 * x * x + 0.05 * v, 0.60 + 0.27 * v

    m += grid(f, 8, 5, thick=-0.008).mat('paint_worn', trim).worn(1.0)
    pad = cushion(0.40, 0.25, 0.065, 0.25, 9, 0.02).rx(90)
    pad.p[:, 1] -= 0.62 * pad.p[:, 0] ** 2
    m += pad.smooth(70).rx(-10.5).at(0, 0.262, 0.735).mat('leather', tint)
    for s in (-1, 1):
        m += pipe([(s * 0.16, 0.08, 0.388), (s * 0.268, 0.08, 0.395), (s * 0.268, 0.09, 0.625), (s * 0.268, -0.13, 0.632), (s * 0.268, -0.14, 0.50)], 0.0105, 0.04, 7).mat('steel')
        m += slab(s * 0.268 - 0.024, -0.12, 0.638, s * 0.268 + 0.024, 0.075, 0.660, 0.009).mat('leather', tint)
    return m


@prop('crew_seat', spots=[{'x': 0, 'y': 0.0, 'pose': 'type', 'seat': 0.48}], solid=[[-0.30, -0.30, 0, 0.30, 0.34, 1.2]])
def crew_seat(pad='#26292a', shell='#464e51', accent='#6d6a4e', seed=1):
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


def _settee(w, seats, tint, seed, d=0.84):
    """A bench seat: bent tube, a steel tray and flat vinyl pads. Built for washing down, not for lounging."""
    m = Mesh()
    a = 0.055
    for s in (-1, 1):
        x = s * (w / 2 - a / 2)
        m += pipe([(x, -d / 2 + 0.05, 0.012), (x, -d / 2 + 0.04, 0.585), (x, d / 2 - 0.10, 0.605), (x, d / 2 - 0.05, 0.012)], 0.019, 0.08, 9).mat('paint_worn', DARK).worn(1.0)
        m += slab(x - 0.026, -d / 2 + 0.09, 0.602, x + 0.026, d / 2 - 0.16, 0.628, 0.010).mat('leather', '#1f2423')
        m += pipe([(x, -d / 2 + 0.045, 0.27), (x, d / 2 - 0.075, 0.25)], 0.015, 0, 8).mat('paint_worn', DARK).worn(0.8)
        for y in (-d / 2 + 0.05, d / 2 - 0.05):
            m += cyl(0.028, 0.012, 12, 0.003).at(x, y, 0).mat('steel_dark')
    iw = w - 2 * a
    m += slab(-iw / 2, -d / 2 + 0.055, 0.262, iw / 2, d / 2 - 0.12, 0.288, 0.005).rx(-1.2).mat('paint_worn', DARK).worn(0.8)
    m += slab(-iw / 2, 0, 0, iw / 2, 0.018, 0.42, 0.005).rx(-12).at(0, d / 2 - 0.155, 0.345).mat('paint_worn', DARK).worn(0.8)
    k = iw / seats
    for i in range(seats):
        x = -iw / 2 + k * (i + 0.5)
        m += wobble(cushion(k - 0.010, d - 0.215, 0.135, 0.20, 9, 0.05), seed + i, 0.003, 8).at(x, -0.055, 0.288).mat('leather', tint)
        m += wobble(cushion(k - 0.014, 0.40, 0.115, 0.22, 9, 0.08), seed + 9 + i, 0.003, 8).rx(90 - 12).at(x, d / 2 - 0.170, 0.590).mat('leather', tint)
    return m


@prop('sofa', lit='atlas', density=18, solid=[[-1.0, -0.42, 0, 1.0, 0.43, 0.80]], spots=[{'x': -0.58, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}, {'x': 0.58, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}, {'x': 0.0, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}])
def sofa(w=2.0, tint='#39413c', seed=1):
    return _settee(w, 3 if w > 1.7 else 2, tint, int(seed))


@prop('armchair', lit='atlas', density=18, solid=[[-0.42, -0.42, 0, 0.42, 0.43, 0.80]], spots=[{'x': 0, 'y': -0.05, 'pose': 'relax', 'seat': 0.44}])
def armchair(tint='#39413c', seed=1):
    return _settee(0.78, 1, tint, int(seed))


# ---- Beds ----------------------------------------------------------------------------------------


@prop('bed', lit='atlas', density=20, solid=[[-1.04, -0.62, 0, 1.04, 0.62, 0.6]], spots=[{'x': 0.0, 'y': 0.0, 'z': 0.56, 'pose': 'lie', 'turn': 90, 'reach': [0.0, -0.85]}])
def bed(w=1.2, cover='#3d434b', wood='#4a3122', mat='wood', seed=1):
    """An officer's bed: a box with drawers, head at -X. Old dark wood for the captain, steel for the rest."""
    g = rng(seed)
    L = 2.06
    m = slab(-L / 2, -w / 2, 0.06, L / 2, w / 2, 0.34, 0.012).mat(mat, wood)
    m += slab(-L / 2 + 0.03, -w / 2 + 0.03, 0, L / 2 - 0.03, w / 2 - 0.03, 0.06, 0).mat('steel_dark')
    for i in range(3):
        m += front(L / 3 - 0.05, 0.21, wood, mat, handle='cup').at(-L / 2 + 0.035 + i * (L - 0.02) / 3, -w / 2, 0.10)
    m += slab(-L / 2 - 0.05, -w / 2 - 0.01, 0.06, -L / 2, w / 2 + 0.01, 0.98, 0.014).mat(mat, wood)
    m += cushion(w - 0.12, 0.44, 0.07, 0.25, 8, 0.1).rx(90).rz(90).at(-L / 2, 0, 0.72).mat('leather', '#2b2520')
    m += cushion(L - 0.05, w - 0.03, 0.17, 0.2, 10, 0.03).at(0, 0, 0.33).mat('cloth', '#b9b9ae')
    for s in (-1, 1):
        m += wobble(cushion(0.42, w * 0.44, 0.13, 0.4, 9, 0.4), seed + s, 0.006, 8).rz(g.uniform(-6, 6)).at(-L / 2 + 0.27, s * w * 0.235, 0.485).mat('cloth', '#c3c3b9')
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

    m += grid(turned, 4, 20, thick=0.012).mat('cloth', '#b9b9ae')
    return m


@prop('cot', lit='atlas', density=20, solid=[[-0.98, -0.36, 0, 0.98, 0.36, 0.55]], spots=[{'x': 0, 'y': 0, 'z': 0.52, 'pose': 'lie', 'turn': 90, 'reach': [0.0, -0.6]}, {'x': 0.2, 'y': -0.12, 'pose': 'sit', 'seat': 0.5}])
def cot(blanket='#4e524c', seed=1):
    m = slab(-0.97, -0.35, 0.33, 0.97, 0.35, 0.37, 0.008).mat('paint_worn', GREY).worn(1.0)
    for x in (-0.9, 0.9):
        m += slab(x - 0.02, -0.33, 0, x + 0.02, 0.33, 0.33, 0.006).mat('paint_worn', GREY).worn(1.0)
    m += cushion(1.92, 0.68, 0.11, 0.22, 9, 0.04).at(0, 0, 0.37).mat('canvas', '#a3a395')
    m += cushion(0.32, 0.5, 0.09, 0.4, 7, 0.4).at(-0.74, 0, 0.47).mat('cloth', '#bfc0b6')
    m += folded(0.55, 0.40, 2, seed, blanket, 'wool', 0.05).at(0.62, 0, 0.485)
    return m


# ---- Storage -------------------------------------------------------------------------------------


@prop('lockers', lit='atlas', density=18)
def lockers(n=4, tint='#646c6a', h=1.85, seed=1, w=0.32, d=0.48):
    """A row of lockers: a name on tape, a padlock, dents, one left ajar."""
    g = rng(seed)
    n = int(n)
    W = n * w
    m = slab(-W / 2, -d / 2 + 0.02, 0.08, W / 2, d / 2, h, 0.006).mat('paint_worn', tint).worn(0.6)
    m += slab(-W / 2 + 0.02, -d / 2 + 0.06, 0, W / 2 - 0.02, d / 2, 0.08, 0).mat('steel_dark')
    ajar = int(g.integers(n)) if g.random() < 0.45 else -1
    for i in range(n):
        x = -W / 2 + i * w
        door = Mesh()
        door += box(w - 0.012, 0.020, h - 0.10, 0.004).uvs(shift=tuple(g.uniform(0, 2, 2))).at((w - 0.012) / 2, -0.010, 0).mat('paint_worn', tint).worn(0.8)
        for k in range(5):
            door += slab(w * 0.28, -0.024, h - 0.26 + 0.022 * k, w * 0.68, -0.019, h - 0.252 + 0.022 * k, 0).mat('steel_dark').thin()
        door += slab(w - 0.075, -0.034, h * 0.50, w - 0.045, -0.018, h * 0.50 + 0.11, 0.004).mat('steel')
        if g.random() < 0.6:
            door += box(0.03, 0.014, 0.028, 0.004).at(w - 0.06, -0.040, h * 0.50 - 0.02).mat('brass')
        door += decal(f'name:{int(g.integers(1, 25))}', w=0.13).at(w * 0.42, -0.0215, h - 0.36)
        if i == ajar:
            m += slab(x + 0.02, -d / 2 + 0.018, 0.10, x + w - 0.03, -d / 2 + 0.021, h - 0.03, 0).mat('steel_dark')
            m += door.rz(-48).at(x + 0.006, -d / 2 + 0.02, 0.09)
        else:
            m += door.at(x + 0.006, -d / 2 + 0.02, 0.09)
    for _ in range(int(g.integers(1, 4))):  # things people throw on top
        x = g.uniform(-W / 2 + 0.2, W / 2 - 0.2)
        k = g.integers(3)
        m += (crate(0.36, 0.28, 0.2, CRATES[int(seed) % 4]) if k == 0 else folded(0.3, 0.26, 3, seed + 3) if k == 1 else heap(0.4, 0.3, 0.14, seed + 5, ['#5a5c47', '#4a5054', '#6a6b55'][int(g.integers(3))], 'canvas')).rz(g.uniform(-20, 20)).at(x, 0.03, h)
    return m


@prop('shelving', lit='atlas', density=16)
def shelving(w=1.6, d=0.48, h=2.0, levels=4, load='mixed', seed=1, tint='#565f61', full=0.85):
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
        m += pipe([(-w / 2, -d / 2 - 0.006, z + 0.11), (w / 2, -d / 2 - 0.006, z + 0.11)], 0.005, 0, 5).mat('steel_dark')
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
            q = box(a - 0.012, d * 0.7, b, 0.004).mat('paper', '#cfd1c8')
            q += slab(-a / 2 + 0.006, -d * 0.35 - 0.0006, b * 0.12, a / 2 - 0.006, -d * 0.35 + 0.001, b * 0.3, 0).mat('paper', ['#4d6a66', '#4a4f52', '#666a4e'][int(g.integers(3))]).thin()
            m += q.at(x + a / 2, 0, 0)
        elif k == 'crate':
            a = min(0.44, w - x)
            m += crate(a - 0.02, d * 0.92, min(h * 0.8, 0.30), CRATES[int(g.integers(4))], label=f'box:{int(g.integers(1, 13))}').at(x + a / 2, 0, 0)
        elif k == 'bins':
            a = 0.0
            for _ in range(int(g.integers(2, 5))):
                bw, bh = 0.115, min(0.13, h * 0.45)
                if x + a + bw > w:
                    break
                c = ['#8a743a', '#4b5658', '#5a5c47', '#6b7378'][int(g.integers(4))]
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
            c = ['#8d8f86', '#5a5c47', '#8a743a', '#5b6365', '#a5a293'][int(g.integers(5))]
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
                m += jar(g.uniform(0.10, 0.16), 0.042, ['#7a4a28', '#54301f', '#8a713f', '#54563a'][int(g.integers(4))]).at(x + a + 0.045, g.uniform(-0.08, 0.0) - d * 0.15, 0)
                a += 0.09
            a += 0.02
        elif k == 'bottles':
            a = 0.0
            for _ in range(int(g.integers(2, 6))):
                if x + a + 0.085 > w:
                    break
                m += bottle(min(h * 0.9, g.uniform(0.2, 0.3)), 0.036, ['#b9bcb5', '#505b52', '#6b4a2a', '#54626a'][int(g.integers(4))], ['#2b2b2b', '#5a5d5a', '#c9c9c2'][int(g.integers(3))]).at(x + a + 0.043, g.uniform(-0.1, 0.02) - d * 0.1, 0)
                a += 0.082
            a += 0.02
        elif k == 'sack':
            a = min(0.36, w - x)
            m += sack_mesh(a * 0.95, d * 0.8, min(h * 0.6, 0.2), s).at(x + a / 2, 0, 0)
        elif k == 'linen':
            a = min(g.uniform(0.28, 0.36), w - x)
            m += folded(a - 0.03, d * 0.8, max(2, min(6, int(h / 0.05) - 1)), s, ['#bdbdb2', '#8f9a9a', '#6a6b55', '#4a5054'] if load != 'medical' else ['#c9cdc8', '#8fa8a0'], 'cloth', 0.042).at(x + a / 2, 0, 0)
        elif k == 'books':
            a = min(g.uniform(0.35, 0.8), w - x)
            m += books(a, s, min(h * 0.92, 0.24), d * 0.75).at(x, d * 0.25, 0)
        elif k == 'reel':
            a = 0.24
            q = cyl(0.11, 0.012, 20, 0.002).mat('plastic', '#3a3d40') + cyl(0.075, 0.11, 18, 0).at(0, 0, 0.01).mat('plastic', ['#23282a', '#4d5559', '#8a743a'][int(g.integers(3))]) + cyl(0.11, 0.012, 20, 0.002).at(0, 0, 0.12).mat('plastic', '#3a3d40')
            m += q.at(x + a / 2, -0.03, 0)
        else:
            a = 0.17
            m += cyl(0.075, 0.18, 16, 0.004).at(x + a / 2, -0.04, 0).mat('paint_worn', ['#5a5c47', '#6a6450', '#4d5559'][int(g.integers(3))]).worn(0.8)
            m += torus(0.045, 0.004, 14, 5).rx(70).at(x + a / 2, -0.04, 0.19).mat('steel')
        x += a + g.uniform(0.004, 0.03)
    return m


def sack_mesh(w, d, h, seed=1, tint='#b7a27c') -> Mesh:
    return wobble(cushion(w, d, h, 0.42, 9, 0.12), seed, 0.010, 11).mat('canvas', tint)


@prop('bookcase', lit='atlas', density=18)
def bookcase(w=1.1, h=1.9, d=0.30, wood='#5d6666', mat='paint_worn', seed=1, levels=5):
    """Shelves of manuals with a bar across: steel, or dark wood in the captain's cabin."""
    g = rng(seed)
    m = slab(-w / 2, d / 2 - 0.015, 0, w / 2, d / 2, h, 0.002).mat(mat, wood)
    for s in (-1, 1):
        m += slab(s * w / 2 - 0.014 - s * 0.012, -d / 2, 0, s * w / 2 + 0.014 - s * 0.012, d / 2, h, 0.004).mat(mat, wood)
    m += slab(-w / 2 + 0.01, -d / 2 + 0.03, 0, w / 2 - 0.01, d / 2, 0.08, 0.002).mat(mat, wood)
    gap = (h - 0.11) / levels
    for k in range(int(levels) + 1):
        z = 0.08 + gap * k
        m += slab(-w / 2 + 0.012, -d / 2 + 0.004, z, w / 2 - 0.012, d / 2, z + 0.024, 0.003).mat(mat, wood)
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
                m += crate(0.15, d * 0.7, 0.11, CRATES[int(g.integers(4))], mat='paint_worn').at(x + 0.09, 0, z + 0.024)
                x += 0.2
    m += pipe([(-w / 2 + 0.03, -d / 2 + 0.01, 0.08 + gap * 2 + 0.10), (w / 2 - 0.03, -d / 2 + 0.01, 0.08 + gap * 2 + 0.10)], 0.004, 0, 5).mat('steel_dark')
    return m


@prop('cabinet', lit='atlas', density=20)
def cabinet(w=0.9, d=0.45, h=0.9, tint='#646c6a', mat='paint_worn', doors=2, drawers=1, top='#9da4a4', top_mat='steel'):
    m = slab(-w / 2, -d / 2 + 0.02, 0.08, w / 2, d / 2, h - 0.03, 0.004).mat(mat, tint)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.07, 0, w / 2 - 0.02, d / 2, 0.08, 0).mat('steel_dark')
    m += slab(-w / 2 - 0.008, -d / 2 - 0.012, h - 0.03, w / 2 + 0.008, d / 2, h, 0.006).mat(top_mat, top)
    n = int(doors)
    dh = 0.15 if drawers else 0.0
    for i in range(n):
        x = -w / 2 + 0.004 + i * (w - 0.008) / n
        ww = (w - 0.008) / n - 0.005
        m += front(ww, h - 0.13 - dh, tint, mat, handle='right' if i % 2 == 0 else 'left', n=i + 1).at(x, -d / 2 + 0.02, 0.09)
        if drawers:
            m += front(ww, dh - 0.01, tint, mat, n=i + 5).at(x, -d / 2 + 0.02, h - 0.035 - dh)
    return m


@prop('wardrobe', lit='atlas', density=18)
def wardrobe(w=1.0, d=0.55, h=2.1, tint='#5d6666', mat='paint_worn'):
    m = slab(-w / 2, -d / 2 + 0.02, 0.06, w / 2, d / 2, h, 0.006).mat(mat, tint)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.06, 0, w / 2 - 0.02, d / 2, 0.06, 0).mat('steel_dark')
    m += front(w / 2 - 0.006, h - 0.10, tint, mat, handle='right').at(-w / 2 + 0.003, -d / 2 + 0.02, 0.08)
    m += front(w / 2 - 0.006, h - 0.10, tint, mat, handle='left', n=3).at(0.003, -d / 2 + 0.02, 0.08)
    return m


@prop('filing_cabinet', lit='atlas', density=20)
def filing_cabinet(n=3, tint='#5d6666', seed=1):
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
    m = slab(-w / 2, -0.02, -0.045, w / 2, 0, 0.045, 0.005).mat('paint_worn', GREY).worn(1.0)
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
            m += draped(0.27, 0.60, int(g.integers(999)), ['#a9a894', '#8f9a9a', '#76766a'][int(g.integers(3))]).at(x, -0.055, 0.02)
        elif r < 0.88:  # a cap, hung by its strap
            q = stack([(-0.005, 0.080, 0.094), (0.0, 0.084, 0.098), (0.026, 0.086, 0.100), (0.056, 0.080, 0.093), (0.078, 0.060, 0.070), (0.090, 0.030, 0.036), (0.093, 0.0, 0.0)], 20).mat('cloth', '#353c42')
            q += grid(lambda u, v: ((u - 0.5) * 0.150 * (1 - 0.10 * v), -0.088 - 0.062 * v * np.sqrt(np.clip(1 - ((u - 0.5) * 1.9) ** 2, 0, 1)), 0.004 - 0.020 * v - 0.05 * (u - 0.5) ** 2), 8, 4).mat('cloth', '#273039')
            q += sphere(0.007, 8, 4).at(0, 0, 0.094).mat('cloth', '#273039')
            m += q.rx(74).at(x, -0.030, -0.075)
    return m


@prop('wall_shelf', solid=None)
def wall_shelf(w=0.8, seed=1, wood='#5d6666', mat='paint_worn', what='books'):
    g = rng(seed)
    d = 0.2
    m = slab(-w / 2, -d, 0, w / 2, 0, 0.022, 0.003).mat(mat, wood).worn(1.0)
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
            m += crate(0.15, d * 0.7, 0.10, CRATES[int(g.integers(4))], mat='paint_worn').at(x + 0.075, -d / 2, 0.022)
            x += 0.18
        elif r < 0.85:
            m += tin(g.uniform(0.08, 0.12), 0.036, ['#8d8f86', '#5a5c47', '#8a743a'][int(g.integers(3))]).at(x + 0.05, -d / 2, 0.022)
            x += 0.12
        else:
            f = slab(-0.05, -0.006, 0, 0.05, 0.006, 0.14, 0.003).mat('steel') + decal(f'photo:{int(g.integers(1, 17))}', w=0.08).at(0, -0.0075, 0.014)
            m += f.rx(-12).at(x + 0.07, -d / 2, 0.022)
            x += 0.15
    return m


@prop('picture', solid=None)
def picture(pic='art:1', w=0.6, frame='#3a2a1e', mat='wood'):
    d = decal(pic, w=w)
    h = float(np.ptp(d.p[:, 2])) if len(d.p) else w * 0.7
    b = 0.028
    m = slab(-w / 2 - b, -0.022, -b, w / 2 + b, 0, h + b, 0.005).mat(mat, frame)
    m += slab(-w / 2 - 0.004, -0.0235, -0.004, w / 2 + 0.004, -0.02, h + 0.004, 0).mat('paper', '#e9e4d6').thin()
    m += d.at(0, -0.0245, 0) if len(d.p) else Mesh()
    return m


@prop('noticeboard', solid=None, lit='atlas', density=24)
def noticeboard(w=1.2, h=0.8, seed=1, felt='#4f5548'):
    """Orders of the day, rosters, and what people have pinned over them."""
    g = rng(seed)
    m = slab(-w / 2, -0.02, 0, w / 2, 0, h, 0.004).mat('paint_worn', GREY).worn(1.0)
    m += slab(-w / 2 + 0.025, -0.0215, 0.025, w / 2 - 0.025, -0.015, h - 0.025, 0).mat('foam', felt)
    placed = []
    for _ in range(60):
        name = f'paper:{int(g.integers(1, 25))}' if g.random() < 0.92 else f'photo:{int(g.integers(1, 17))}'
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
        m += sphere(0.005, 7).at(x, -0.026, z + ph - 0.012).mat('steel', ['#c9ced0', '#6f7678'][int(g.integers(2))])
        if len(placed) > w * h * 11:
            break
    return m


@prop('whiteboard', solid=None, lit='atlas', density=20)
def whiteboard(w=1.4, h=0.9, pic='board:1'):
    """A sheet of steel painted black, for writing on in grease pencil: watch bills, defects, the menu."""
    m = slab(-w / 2, -0.018, 0, w / 2, 0, h, 0.003).mat('paint_worn', '#15191a')
    m += decal(pic, h=h - 0.03).at(0, -0.0205, 0.015)
    for x0, z0, x1, z1 in ((-w / 2, h - 0.022, w / 2, h + 0.004), (-w / 2, -0.004, w / 2, 0.022), (-w / 2, 0, -w / 2 + 0.024, h), (w / 2 - 0.024, 0, w / 2, h)):
        m += slab(x0, -0.026, z0, x1, 0, z1, 0.003).mat('paint_worn', '#6c7576').worn(0.8)
    m += slab(-w * 0.3, -0.075, -0.016, w * 0.3, 0, -0.004, 0.003).mat('paint_worn', '#6c7576')
    for i, c in enumerate(('#c9a84a', '#cfccbd', '#a8503a')):
        m += cyl(0.006, 0.12, 7, 0.001).ry(90).rz(9 * (i - 1)).at(-0.2 + i * 0.15, -0.045, 0.001).mat('plastic', c)
    m += grid(lambda u, v: (0.20 + 0.16 * u, -0.030 - 0.045 * v, 0.004 + 0.012 * np.sin(u * 6 + v * 3) ** 2), 8, 4).mat('cloth', '#7d7a6e')
    return m


@prop('clock', solid=None)
def clock(r=0.15, rim='#33383a', ahead=0):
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
def tv(w=0.62, pic='tv:1', strength=1.1, group='always'):
    """The one set a mess deck gets: a heavy tube on a bracket, tilted down."""
    w = min(w, 0.72)
    h = w * 0.76
    q = crt(pic, w, h, strength, '#3d4446', 0.10, group).at(0, -0.36, 0)
    q += loft([oval(w / 2 - 0.012, h / 2 - 0.012, 16, 6.0), oval(w / 2 - 0.05, h / 2 - 0.05, 16, 4.5, z=0.12), oval(w * 0.20, h * 0.22, 16, 3.5, z=0.24)], True, 40).rx(-90).at(0, -0.262, h / 2).mat('paint_worn', '#3d4446').worn(0.8)
    m = q.rx(7).at(0, -0.02, 0.03)
    m += slab(-w * 0.42, -0.36, -0.005, w * 0.42, -0.06, 0.010, 0.003).mat('paint_worn', DARK).worn(0.9)
    m += slab(-w * 0.30, -0.03, -0.12, w * 0.30, 0, h * 0.7, 0.006).mat('paint_worn', DARK).worn(0.9)
    for s in (-1, 1):
        m += bar([(s * w * 0.27, -0.32, 0.0), (s * w * 0.27, -0.02, -0.10)], 0.026, 0.008).mat('steel')
    return m, {'lamps': [lamp((0, -0.42, h / 2), (w * 0.4, 0, 0), (0, 0, h * 0.4), '#a9c4e8', 1.6 * strength, way='front')]}


@prop('wall_light', solid=None)
def wall_light(tint='#ffd2a0', strength=5.0, w=0.26, group='always', power=1.6):
    """A caged lamp on a wall. `strength` is how bright its glass looks, `power` how much more light it gives than that."""
    m = slab(-w / 2, -0.03, -0.05, w / 2, 0, 0.05, 0.008).mat('steel')
    m += box(w - 0.03, 0.07, 0.085, 0.02, 2).at(0, -0.055, -0.0425).glow(tint, strength, group)
    for x in (-w / 2 + 0.01, 0, w / 2 - 0.01):
        m += pipe([(x, -0.02, 0.048), (x, -0.097, 0.044), (x, -0.097, -0.044), (x, -0.02, -0.048)], 0.004, 0.02, 5).mat('steel')
    return m, {'lamps': [lamp((0, -0.10, 0), (w / 2 - 0.02, 0, 0), (0, 0, 0.04), tint, strength * power, {'day': 0, 'night': 1, 'always': 2}[group], way='front')]}


# ---- Lamps, odds and ends -------- ----------------------------------------------------------------


@prop('desk_lamp', solid=None)
def desk_lamp(tint='#38403c', on=1, light='#ffcf94'):
    m = lathe([(0, 0), (0.075, 0), (0.078, 0.006), (0.07, 0.016), (0.015, 0.024), (0, 0.024)], 20).mat('paint_worn', tint)
    m += pipe([(0, 0, 0.02), (0.0, 0.10, 0.22)], 0.006, 0, 6).mat('steel')
    m += pipe([(0, 0.10, 0.22), (0, -0.10, 0.40)], 0.006, 0, 6).mat('steel')
    m += sphere(0.012, 8).at(0, 0.10, 0.22).mat('steel')
    s = lathe([(0.022, 0.075), (0.028, 0.06), (0.075, 0.0), (0.072, 0.0), (0.024, 0.058)], 18, 40).mat('paint_worn', tint)
    s += lathe([(0, 0.075), (0.022, 0.075)], 12).mat('paint_worn', tint)
    s += sphere(0.026, 10).at(0, 0, 0.022).glow(light, 9 if on else 0.05, 'always')
    m += s.rx(24).at(0, -0.12, 0.345)
    lamps = [lamp((0, -0.125, 0.34), (0.05, 0, 0), (0, 0.046, 0.02), light, 26, way='down')] if on else []
    return m, {'lamps': lamps}


@prop('pendant', solid=None)
def pendant(drop=0.85, tint='#38423f', light='#ffd2a0', strength=30, r=0.17):
    """An enamel lamp in a wire guard, hung on its cable over a table; its zero is on the ceiling."""
    shade = lathe([(r, 0.0), (r * 0.75, 0.065), (0.075, 0.105), (0.034, 0.12), (0.026, 0.14)], 26, 40).mat('paint', tint)
    shade += lathe([(0.03, 0.112), (0.072, 0.098), (r * 0.73, 0.060), (r - 0.004, 0.0)], 26, 40).glow(light, 1.5, 'always')
    shade += torus(r - 0.002, 0.004, 26, 6).mat('steel')
    shade += sphere(0.036, 12).at(0, 0, 0.045).glow(light, 11, 'always')
    shade += cyl(0.024, 0.05, 12, 0.004).at(0, 0, 0.13).mat('steel_dark')
    for k in range(6):
        a = math.pi * k / 6
        shade += wire([(r * f * math.cos(a), r * f * math.sin(a), -0.042 * (1 - f * f)) for f in np.linspace(-1, 1, 9)], 0.0018)
    shade += torus(r * 0.55, 0.0018, 22, 4).at(0, 0, -0.030).mat('steel')
    m = shade.at(0, 0, -drop)
    m += cyl(0.045, 0.022, 14, 0.004).at(0, 0, -0.022).mat('paint_worn', DARK)
    m += pipe([(0, 0, -0.02), (0.004, 0, -drop * 0.5), (0, 0, 0.17 - drop)], 0.0035, 0, 5).mat('plastic', '#1d1f21')
    return m, {'lamps': [
        lamp((0, 0, 0.03 - drop), (r * 0.6, 0, 0), (0, r * 0.6, 0), light, strength, way='down'),
        lamp((0, 0, 0.16 - drop), (0.05, 0, 0), (0, 0.05, 0), light, strength * 0.35, way='up'),
    ]}


@prop('bin', solid='box')
def bin_(tint='#5f6a6e', r=0.15, h=0.36, full=1):
    m = lathe([(0, 0), (r * 0.82, 0), (r, h), (r * 0.97, h), (r * 0.80, 0.01), (0, 0.01)], 18, 40).mat('paint', tint)
    if full:
        m += heap(r * 1.7, r * 1.7, 0.09, 3, '#e6e2d6', 'paper').at(0, 0, h * 0.72)
    return m


@prop('radio', solid=None)
def radio(tint='#565849'):
    """A field receiver doing duty as the mess deck's wireless."""
    m = box(0.34, 0.16, 0.19, 0.010, 2).mat('paint_worn', tint).worn(1.0)
    m += slab(-0.150, -0.086, 0.030, -0.010, -0.079, 0.160, 0.003).mat('perf', '#3a4036')
    m += slab(0.010, -0.0855, 0.105, 0.150, -0.079, 0.160, 0.002).mat('steel_dark')
    m += slab(0.016, -0.0865, 0.112, 0.144, -0.085, 0.153, 0).glow('#ffbe6a', 0.9, 'always')
    for i in range(9):
        m += slab(0.024 + 0.0135 * i, -0.0872, 0.118, 0.0252 + 0.0135 * i, -0.0866, 0.134 if i % 4 else 0.146, 0).mat('plastic', '#17181a').thin()
    for x, r in ((0.040, 0.017), (0.085, 0.012), (0.125, 0.017)):
        m += knob(r, 0.022).at(x, -0.080, 0.062)
    m += pipe([(-0.13, 0, 0.185), (-0.13, 0, 0.235), (0.13, 0, 0.235), (0.13, 0, 0.185)], 0.006, 0.02, 6).mat('steel')
    m += pipe([(0.145, 0.05, 0.19), (0.150, 0.055, 0.62)], 0.0024, 0, 5).mat('steel')
    return m


@prop('desk_fan', solid=None)
def desk_fan(tint='#565f61', r=0.13):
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
