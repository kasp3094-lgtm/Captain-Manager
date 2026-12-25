"""Engineering: pumps, tanks, pipes, switchgear, machine tools, the reactor, the jump core, the drives."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, sweep, torus
from kit.parts import (bar_handle, bottle, cable, coil, collar, crate, flange, front, gauge, grid, heap, jar, knob, led, loft, oval, rng, screwhead, stack, switches, tin, upright_handle, valve, wobble)
from kit.scene import lamp, prop
from props.clutter import tool
from props.command import cheek, screen

GREEN, OCHRE, GREY = '#566057', '#8a7442', '#6c7576'


def bolts(n, r, x, y, z, axis='z', s=0.012, h=0.012):
    m = Mesh()
    for i in range(n):
        a = 2 * math.pi * i / n
        q = cyl(s, h, 6, 0.0015).mat('steel_dark')
        c, d = r * math.cos(a), r * math.sin(a)
        m += q.at(x + c, y + d, z) if axis == 'z' else (q.rx(90).at(x + c, y, z + d) if axis == 'y' else q.ry(90).at(x, y + c, z + d))
    return m


def motor(L=0.62, r=0.19, tint=GREEN):
    """An electric motor lying along X from x = 0, axis at the origin, with fins and a fan cowl."""
    m = cyl(r * 0.86, L * 0.72, 22, 0).ry(90).at(L * 0.10, 0, 0).mat('paint', tint)
    for i in range(16):
        a = 2 * math.pi * i / 16
        m += slab(L * 0.12, -0.004, r * 0.84, L * 0.80, 0.004, r * 1.0, 0.001).mat('paint', tint).rx(math.degrees(a))
    m += lathe([(0, 0), (r * 0.8, 0), (r, 0.02), (r, L * 0.10), (0, L * 0.10)], 22, 40).ry(90).mat('paint_worn', tint).worn(0.8)
    m += lathe([(0, 0), (r, 0), (r, L * 0.14), (r * 0.86, L * 0.20), (0, L * 0.20)], 22, 40).ry(90).at(L * 0.80, 0, 0).mat('paint_worn', tint).worn(0.8)
    for k in range(4):
        m += torus(r * (0.25 + 0.18 * k), 0.004, 20, 4).ry(90).at(L * 1.003, 0, 0).mat('steel_dark')
    m += slab(L * 0.32, -0.08, r * 0.86, L * 0.58, 0.08, r * 1.42, 0.008).mat('paint_worn', tint).worn(0.8)
    m += pipe([(L * 0.45, -0.07, r * 1.2), (L * 0.45, -r * 1.2, r * 1.2), (L * 0.45, -r * 1.35, -r)], 0.014, 0.05, 7).mat('rubber_flat')
    for x in (L * 0.18, L * 0.72):
        for s in (-1, 1):
            m += slab(x - 0.04, s * r * 0.75 - 0.05, -r * 1.12, x + 0.04, s * r * 0.75 + 0.05, -r * 0.55, 0.006).mat('paint', tint)
    m += slab(L * 0.36, -0.0815, r * 1.0, L * 0.54, -0.080, r * 1.3, 0).mat('steel').thin()
    return m


@prop('pump', solid='box')
def pump(tint=GREEN, seed=1, pipes=1, ceil=2.8):
    """A pump set: motor, coupling guard, volute, flanged pipes going up."""
    m = slab(-0.85, -0.32, 0, 0.75, 0.32, 0.14, 0.012).mat('paint_worn', '#4a4f4d').worn(1)
    for x in (-0.7, 0.6):
        for y in (-0.26, 0.26):
            m += cyl(0.018, 0.03, 6, 0.002).at(x, y, 0.14).mat('steel')
    z = 0.42
    m += motor(0.66, 0.21, tint).at(0.02, 0, z)
    m += slab(-0.16, -0.10, 0.14, 0.02, 0.10, z + 0.13, 0.03, 2).mat('paint_worn', OCHRE).worn(0.8)
    # Volute.
    m += lathe([(0, -0.09), (0.16, -0.09), (0.24, -0.06), (0.26, 0), (0.24, 0.06), (0.16, 0.09), (0, 0.09)], 26, 40).ry(90).at(-0.30, 0, z).mat('paint_worn', tint).worn(1)
    m += bolts(10, 0.20, -0.395, 0, z, 'x', 0.012, 0.012).ry(0)
    m += cyl(0.095, 0.24, 18, 0.004).ry(-90).at(-0.38, 0, z).mat('paint', tint)
    m += flange(0.095, 0.03, 8).ry(90).at(-0.60, 0, z)
    m += slab(-0.40, -0.12, 0.14, -0.20, 0.12, 0.28, 0.01).mat('paint', tint)
    m += cyl(0.075, 0.26, 16, 0.003).at(-0.30, 0.16, z + 0.05).mat('paint', tint) + flange(0.075, 0.028, 8).at(-0.30, 0.16, z + 0.32)
    if pipes:
        m += pipe([(-0.30, 0.16, z + 0.33), (-0.30, 0.16, ceil)], 0.075, 0, 14).mat('galv') + collar(0.075).at(-0.30, 0.16, ceil)
        m += pipe([(-0.61, 0, z), (-0.78, 0, z), (-0.78, 0.16, z + 0.2), (-0.78, 0.16, ceil)], 0.085, 0.14, 14).mat('paint_worn', '#697a86') + collar(0.085).at(-0.78, 0.16, ceil)
        m += flange(0.075, 0.03, 8).at(-0.30, 0.16, z + 0.95) + flange(0.085, 0.03, 8).at(-0.78, 0.16, z + 1.15)
        m += valve(0.13, 5, '#5c4035', 0.16).at(-0.30, 0.08, z + 0.70)
        m += box(0.17, 0.17, 0.17, 0.03, 2).at(-0.30, 0.16, z + 0.62).mat('paint_worn', tint).worn(1)
        m += pipe([(-0.30, 0.08, z + 0.45), (-0.30, 0.02, z + 0.45), (-0.30, 0.02, z + 0.50)], 0.008, 0.01, 6).mat('brass') + gauge(0.05).at(-0.30, 0.02, z + 0.545)
    m += decal('label:rotating', w=0.16).at(-0.07, -0.1012, 0.28)
    return m


@prop('tank', solid='box')
def tank(r=0.55, h=2.2, tint='#b9bfb4', seed=1, label='stencil:water', horizontal=0):
    """A pressure tank on legs with straps, a sight glass, a gauge and a ladder of bolts."""
    m = Mesh()
    body = lathe([(0, 0), (r * 0.45, 0.02), (r * 0.8, 0.09), (r * 0.97, 0.20), (r, 0.30), (r, h - 0.62), (r * 0.97, h - 0.52), (r * 0.8, h - 0.41), (r * 0.45, h - 0.34), (0, h - 0.32)], 30, 40).mat('paint_worn', tint).worn(0.4)
    for z in (0.34, (h - 0.32) / 2, h - 0.68):
        body += lathe([(r + 0.001, 0), (r + 0.008, 0.004), (r + 0.008, 0.046), (r + 0.001, 0.05)], 30).at(0, 0, z).mat('steel')
    m += body.at(0, 0, 0.28)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        m += slab(-0.04, -0.03, 0, 0.04, 0.03, 0.62, 0.005).rz(math.degrees(a)).at(r * 0.90 * math.cos(a), r * 0.90 * math.sin(a), 0).mat('paint_worn', '#4a4f4d')
        m += slab(-0.09, -0.09, 0, 0.09, 0.09, 0.015, 0.003).at(r * 0.90 * math.cos(a), r * 0.90 * math.sin(a), 0).mat('steel_dark')
    m += cyl(0.06, 0.14, 14, 0.003).at(0, 0, h - 0.06).mat('steel') + flange(0.06, 0.025, 6).at(0, 0, h + 0.08)
    m += pipe([(0, 0, h + 0.08), (0, 0, h + 0.30), (0.0, r + 0.02, h + 0.30)], 0.05, 0.12, 12).mat('galv')
    x = r * 0.62
    y = -math.sqrt(r * r - x * x)
    m += cyl(0.014, h * 0.42, 10, 0).at(x, y - 0.05, 0.72).mat('glass', '#b6cace') + cyl(0.010, h * 0.27, 8, 0).at(x, y - 0.05, 0.72).mat('plastic', '#778f99')
    for z in (0.71, 0.71 + h * 0.42):
        m += box(0.04, 0.09, 0.035, 0.006).at(x, y - 0.03, z).mat('brass')
    m += gauge(0.07).at(-r * 0.35, -r * 0.955 + 0.0, h * 0.70)
    m += decal(label, w=r * 0.75).at(0.0, -r - 0.002, h * 0.42)
    m += valve(0.08, 5, '#5c4035', 0.10).at(0, -r * 0.86, 0.36)
    return m


@prop('heat_exchanger', solid='box')
def heat_exchanger(L=2.2, r=0.30, tint='#a9886a', ceil=2.8):
    """A shell-and-tube heat exchanger on saddles, lagged in the middle."""
    z = 0.78
    m = cyl(r, L * 0.72, 26, 0.004).ry(90).at(-L * 0.36, 0, z).mat('quilt', '#c4beae')
    for x in (-L * 0.36, -L * 0.12, L * 0.12, L * 0.36):
        m += lathe([(r + 0.001, -0.02), (r + 0.006, -0.018), (r + 0.006, 0.018), (r + 0.001, 0.02)], 26).ry(90).at(x, 0, z).mat('steel')
    for s in (-1, 1):
        q = lathe([(r * 1.22, 0), (r * 1.22, 0.05), (r * 1.0, 0.055), (r * 1.0, 0.16), (r * 0.8, 0.24), (r * 0.4, 0.29), (0, 0.30)], 26, 40).mat('paint_worn', tint).worn(1)
        q += bolts(14, r * 1.12, 0, 0, 0.045, 'z', 0.014, 0.018)
        m += q.ry(90 * s).at(s * L * 0.36, 0, z)
        m += slab(s * L * 0.24 - 0.06, -r * 0.8, 0, s * L * 0.24 + 0.06, r * 0.8, z - r * 0.55, 0.01).mat('paint_worn', '#4a4f4d').worn(1)
        m += cyl(0.08, 0.30, 16, 0.003).at(s * L * 0.42, 0, z + r * 0.8).mat('paint', tint) + flange(0.08, 0.028, 8).at(s * L * 0.42, 0, z + r * 0.8 + 0.30)
        m += pipe([(s * L * 0.42, 0, z + r + 0.24), (s * L * 0.42, 0, ceil)], 0.08, 0, 14).mat('paint_worn', '#697a86' if s < 0 else '#5c4035') + collar(0.08).at(s * L * 0.42, 0, ceil)
    m += gauge(0.05).at(L * 0.42, -0.10, z + r + 0.12) + gauge(0.05).at(-L * 0.42, -0.10, z + r + 0.12)
    return m


@prop('manifold', solid='box')
def manifold(n=5, h=1.7, tint='#697a86', seed=1, ceil=2.8):
    """A wall of valves: pipes up from the deck into a header, each with a wheel and a tag."""
    g = rng(seed)
    n = int(n)
    p = 0.30
    w = n * p + 0.16
    m = Mesh()
    cs = [tint, '#5c4035', GREEN, '#b9bfb4', OCHRE]
    for i in range(n):
        x = -w / 2 + 0.08 + p * (i + 0.5)
        c = cs[int(g.integers(len(cs)))]
        zv = 0.95 + 0.22 * (i % 2)
        m += pipe([(x, 0, 0), (x, 0, h)], 0.045, 0, 12).mat('paint_worn', c)
        m += flange(0.045, 0.022, 6).at(x, 0, 0.35)
        m += box(0.13, 0.13, 0.15, 0.03, 2).at(x, 0, zv - 0.075).mat('paint_worn', c).worn(1)
        m += valve(0.095, 5, ['#5c4035', '#b29e68', '#697586'][int(g.integers(3))], 0.12).at(x, -0.055, zv)
        m += slab(x + 0.05, -0.075, zv - 0.24, x + 0.105, -0.072, zv - 0.14, 0.001).rz(0).mat('brass').thin()
    for z in (h,):
        m += cyl(0.075, w + 0.1, 16, 0.006).ry(90).at(-w / 2 - 0.05, 0, z).mat('paint_worn', '#8d9490').worn(0.6)
        m += flange(0.075, 0.03, 8).ry(90).at(w / 2 + 0.05, 0, z) + flange(0.075, 0.03, 8).ry(90).at(-w / 2 - 0.05, 0, z)
    m += pipe([(-w / 2, 0, h), (-w / 2, 0, h + 0.4), (-w / 2, 0.02, ceil)], 0.06, 0.1, 12).mat('paint_worn', '#8d9490') + collar(0.06).at(-w / 2, 0.02, ceil)
    for x in (-w * 0.3, w * 0.3):
        m += gauge(0.06).at(x, -0.075, h + 0.02)
    for x in (-w / 2 + 0.02, w / 2 - 0.02):
        m += slab(x - 0.025, 0.02, 0, x + 0.025, 0.08, h, 0.004).mat('steel_dark')
    return m


@prop('fan_unit', lit='atlas', density=18, solid='box')
def fan_unit(tint='#b9bfb4', seed=1, w=1.5, h=1.9, ceil=2.8):
    """An air handler: filter doors, a big fan behind a guard, ducts going up."""
    m = slab(-w / 2, -0.42, 0.12, w / 2, 0.42, h, 0.012).mat('paint_worn', tint).worn(0.5)
    m += slab(-w / 2 + 0.05, -0.38, 0, w / 2 - 0.05, 0.38, 0.12, 0).mat('steel_dark')
    x = -w * 0.22
    R = 0.30
    m += cyl(R, 0.004, 32, 0).rx(90).at(x, -0.4205, 1.25).mat('plastic', '#0f1112')
    for i in range(7):
        q = grid(lambda u, v: (0.05 + (R - 0.07) * u, -0.02 + 0.04 * v, (v - 0.5) * (0.10 + 0.05 * u)), 3, 2, thick=0.003).mat('steel')
        m += q.ry(360 * i / 7).at(x, -0.43, 1.25)
    m += cyl(0.06, 0.05, 16, 0.01).rx(90).at(x, -0.42, 1.25).mat('steel_dark')
    for k in range(6):
        m += torus(0.05 + 0.052 * k, 0.0032, 28, 4).rx(90).at(x, -0.475, 1.25).mat('steel')
    for i in range(4):
        m += slab(-0.004, 0, 0.03, 0.004, 0.004, 0.32, 0).ry(45 + 90 * i).at(x, -0.477, 1.25).mat('steel')
    m += torus(R + 0.02, 0.016, 32, 6).rx(90).at(x, -0.43, 1.25).mat('steel')
    for i in range(2):
        m += front(0.32, 0.72, tint, 'paint', 0.02, 'right').at(-w / 2 + 0.05 + 0.34 * i, -0.42, 0.18)
    for j in range(2):
        m += front(0.52, 0.78, tint, 'paint', 0.02, 'left').at(w / 2 - 0.58, -0.42, 0.20 + 0.84 * j)
        for k in range(9):
            m += slab(w / 2 - 0.44, -0.4435, 0.42 + 0.84 * j + 0.05 * k, w / 2 - 0.14, -0.440, 0.44 + 0.84 * j + 0.05 * k, 0).mat('steel_dark').thin()
    m += slab(-0.36, -0.25, h, 0.36, 0.25, ceil, 0.006).mat('galv') + slab(-0.39, -0.28, h, 0.39, 0.28, h + 0.05, 0.004).mat('galv') + slab(-0.39, -0.28, h + 0.42, 0.39, 0.28, h + 0.47, 0.004).mat('galv')
    m += gauge(0.04).at(w / 2 - 0.32, -0.441, 1.72 if h > 1.8 else 1.5)
    return m


@prop('scrubber', solid='box')
def scrubber(n=3, tint='#c8ccc5', ceil=2.8):
    """Life support: tall filter columns with green glass, humming away."""
    n = int(n)
    m = slab(-n * 0.33 - 0.06, -0.36, 0, n * 0.33 + 0.06, 0.36, 0.18, 0.012).mat('paint_worn', GREEN).worn(0.8)
    ls = []
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.66
        m += lathe([(0, 0), (0.26, 0), (0.28, 0.03), (0.28, 0.14), (0.24, 0.18), (0.24, 0.42), (0.27, 0.45), (0.27, 0.52), (0.235, 0.54)], 26, 40).at(x, 0, 0.18).mat('paint_worn', tint).worn(0.6)
        m += lathe([(0.225, 0), (0.225, 0.86)], 26).at(x, 0, 0.72).mat('glass', '#849e8c')
        m += cyl(0.10, 0.86, 16, 0).at(x, 0, 0.72).glow('#8fe6a4', 0.9, 'always')
        for k in range(8):
            m += torus(0.19, 0.012, 22, 5).at(x, 0, 0.77 + 0.108 * k).mat('steel')
        m += lathe([(0.235, 0), (0.27, 0.02), (0.27, 0.10), (0.24, 0.13), (0.20, 0.26), (0.08, 0.32), (0, 0.32)], 26, 40).at(x, 0, 1.58).mat('paint_worn', tint).worn(0.6)
        for a in (30, 150, 270):
            m += cyl(0.012, 0.92, 8, 0).at(x + 0.255 * math.cos(math.radians(a)), 0.255 * math.sin(math.radians(a)), 0.69).mat('steel')
        m += pipe([(x, 0, 1.88), (x, 0, 2.05), (x, 0.0, ceil)], 0.055, 0.05, 12).mat('galv') + collar(0.055).at(x, 0, ceil)
        m += display('air', 0.16, 0.10, 1.4).at(x, -0.285, 0.40) + slab(x - 0.095, -0.284, 0.385, x + 0.095, -0.24, 0.515, 0.006).mat('plastic', '#1d1f21')
        ls.append(lamp((x, -0.27, 1.15), (0.12, 0, 0), (0, 0, 0.4), '#9fe6b0', 0.7, way='front'))
    return m, {'lamps': ls}


@prop('switchboard', lit='atlas', density=18, solid='box', spots=[{'x': 0.0, 'y': -0.95, 'turn': 180, 'pose': 'work'}])
def switchboard(n=4, h=2.15, tint='#8b9a90', seed=1, ceil=2.8):
    """The main switchboard: cubicles of breakers, meters, a mimic diagram, a rubber mat."""
    g = rng(seed)
    n = int(n)
    p = 0.72
    w = n * p
    m = slab(-w / 2, -0.32, 0.08, w / 2, 0.36, h, 0.010).mat('paint_worn', tint).worn(0.6)
    m += slab(-w / 2 + 0.02, -0.28, 0, w / 2 - 0.02, 0.34, 0.08, 0).mat('steel_dark')
    for i in range(n):
        x = -w / 2 + p * (i + 0.5)
        m += slab(x - p / 2 + 0.012, -0.340, 1.52, x + p / 2 - 0.012, -0.318, h - 0.03, 0.005).mat('paint', tint)
        for k in range(3):
            m += gauge(0.055, f'dial:{1 + (k + i) % 4}').at(x - 0.21 + 0.21 * k, -0.340, h - 0.20)
        for k in range(4):
            m += led(x - 0.21 + 0.14 * k, -0.3405, h - 0.36, ['#59e38a', '#ffb040', '#ff5a3c', '#f2f2ea'][int(g.integers(4))], 0.011, 2.6)
            m += knob(0.018, 0.026).at(x - 0.21 + 0.14 * k, -0.340, h - 0.48)
        kind = (i + int(seed)) % 3
        if kind == 0:  # rows of breakers
            for r in range(3):
                z = 0.16 + 0.45 * r
                m += slab(x - p / 2 + 0.012, -0.336, z, x + p / 2 - 0.012, -0.318, z + 0.43, 0.004).mat('paint', tint)
                for c in range(6):
                    xx = x - 0.25 + 0.10 * c
                    m += slab(xx - 0.036, -0.348, z + 0.10, xx + 0.036, -0.334, z + 0.32, 0.004).mat('plastic', '#25282a')
                    on = g.random() < 0.85
                    m += slab(xx - 0.013, -0.368, z + (0.22 if on else 0.13), xx + 0.013, -0.346, z + (0.28 if on else 0.19), 0.004).mat('plastic', '#cdcdc7' if on else OCHRE)
                    m += slab(xx - 0.03, -0.3365, z + 0.045, xx + 0.03, -0.3355, z + 0.07, 0).mat('paper', '#cfcabb').thin()
        elif kind == 1:  # two big drawout breakers
            for r in range(2):
                z = 0.16 + 0.67 * r
                m += slab(x - p / 2 + 0.012, -0.345, z, x + p / 2 - 0.012, -0.318, z + 0.65, 0.008).mat('paint_worn', tint).worn(0.8)
                m += slab(x - 0.17, -0.352, z + 0.24, x + 0.17, -0.342, z + 0.52, 0.004).mat('plastic', '#25282a')
                m += slab(x - 0.12, -0.3535, z + 0.40, x + 0.0, -0.351, z + 0.47, 0).glow('#59e38a', 1.4, 'always') + knob(0.04, 0.04, 'plastic', '#5c4035').at(x + 0.09, -0.352, z + 0.36)
                for s in (-1, 1):
                    m += bar_handle(0.13, 0.05, 0.010).at(x + s * 0.18, -0.345, z + 0.12)
        else:  # a mimic of the ship's power
            m += slab(x - p / 2 + 0.012, -0.336, 0.16, x + p / 2 - 0.012, -0.318, 1.50, 0.005).mat('paint', '#c7cac2')
            m += slab(x - 0.28, -0.3385, 1.30, x + 0.28, -0.3365, 1.315, 0).mat('paint', '#5c4035').thin()
            for k in range(4):
                xx = x - 0.24 + 0.16 * k
                m += slab(xx - 0.004, -0.3385, 0.55, xx + 0.004, -0.3365, 1.30, 0).mat('paint', '#5c4035' if k % 2 == 0 else '#697986').thin()
                m += slab(xx - 0.03, -0.342, 1.05, xx + 0.03, -0.335, 1.15, 0.003).mat('plastic', '#25282a') + slab(xx - 0.012, -0.3435, 1.08, xx + 0.012, -0.341, 1.12, 0).glow('#59e38a' if g.random() < 0.8 else '#ffb040', 2.4, 'always')
                m += cyl(0.045, 0.008, 18, 0.002).rx(90).at(xx, -0.3365, 0.52).mat('paint', '#d0d0ca') + torus(0.045, 0.004, 18, 4).rx(90).at(xx, -0.343, 0.52).mat('steel_dark')
    m += slab(-w / 2, -0.41, 0.88, w / 2, -0.385, 0.905, 0.008).mat('steel')
    for i in range(n + 1):
        m += pipe([(-w / 2 + p * i * 0.998 + 0.002, -0.33, 0.89), (-w / 2 + p * i * 0.998 + 0.002, -0.40, 0.89)], 0.009, 0, 6).mat('steel')
    m += slab(-w / 2 + 0.05, -1.25, 0.0, w / 2 - 0.05, -0.42, 0.012, 0.004).mat('rubber', '#5f6a6c')
    m += decal('label:danger-hv', w=0.24).at(-w / 2 + 0.36, -0.3415, h - 0.62 + 0.0)
    for i in range(3):
        x = -w / 2 + 0.3 + i * (w - 0.6) / 2
        m += slab(x - 0.12, -0.08, h, x + 0.12, 0.16, ceil, 0.004).mat('galv')
        for z in (h, ceil - 0.03):
            m += slab(x - 0.145, -0.105, z, x + 0.145, 0.185, z + 0.03, 0.003).mat('galv')
    return m, {'solid': [[-w / 2, -0.42, 0, w / 2, 0.36, h]]}


@prop('transformer', solid='box')
def transformer(tint='#7d8488', seed=1, ceil=2.8):
    """A finned transformer in its cage base, humming."""
    m = slab(-0.55, -0.38, 0, 0.55, 0.38, 0.12, 0.01).mat('steel_dark')
    m += slab(-0.42, -0.24, 0.12, 0.42, 0.24, 1.25, 0.02).mat('paint_worn', tint).worn(0.7)
    for s in (-1, 1):
        for i in range(11):
            x = -0.40 + 0.08 * i
            m += slab(x - 0.006, s * 0.24 - 0.10, 0.22, x + 0.006, s * 0.24 + 0.10, 1.15, 0.002).mat('paint', tint)
    m += slab(-0.48, -0.30, 1.25, 0.48, 0.30, 1.31, 0.008).mat('paint_worn', tint).worn(1)
    for i in range(3):
        x = -0.26 + 0.26 * i
        prof = [(0, 0), (0.06, 0)]
        for k in range(5):
            prof += [(0.062, 0.02 + 0.045 * k), (0.045, 0.04 + 0.045 * k)]
        prof += [(0.03, 0.27), (0, 0.27)]
        m += lathe(prof, 14, 30).at(x, 0, 1.31).mat('tile', '#5c4035') + cyl(0.018, 0.08, 8).at(x, 0, 1.57).mat('brass')
        m += pipe([(x, 0, 1.64), (x, 0, 1.9), (x, 0.10, 2.2), (x, 0.10, ceil)], 0.022, 0.1, 8).mat('rubber_flat', '#ffffff') + collar(0.022).at(x, 0.10, ceil)
    m += decal('label:danger-hv', w=0.24).at(0, -0.3415, 0.62) + gauge(0.05).at(0.33, -0.345, 1.0)
    return m


@prop('breakers', solid=None, lit='atlas', density=20)
def breakers(tint='#8b9a90', seed=1, w=0.5, h=0.72, ceil=1.8):
    """A wall panel of breakers. Put it at z = 1.0."""
    m = slab(-w / 2, -0.11, 0, w / 2, 0, h, 0.008).mat('paint_worn', tint).worn(0.8)
    m += front(w - 0.03, h - 0.03, tint, 'paint', 0.012, 'right').at(-w / 2 + 0.015, -0.11, 0.015)
    m += decal('label:danger-hv', w=min(0.2, w * 0.5)).at(0, -0.1235, h * 0.42)
    for x in (-w * 0.3, 0, w * 0.3):
        m += pipe([(x, -0.05, h), (x, -0.05, ceil)], 0.012, 0, 7).mat('galv')
    return m


# ---- Workshop ------------------------------------------------------------------------------------


@prop('lathe', lit='atlas', density=20, solid='box', spots=[{'x': 0.0, 'y': -0.72, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def lathe_prop(tint=GREEN, L=2.0):
    """An engine lathe with a job in the chuck."""
    m = Mesh()
    for x, w in ((-L / 2 + 0.28, 0.52), (L / 2 - 0.22, 0.38)):
        m += slab(x - w / 2, -0.26, 0, x + w / 2, 0.30, 0.68, 0.015).mat('paint_worn', tint).worn(1)
    m += slab(-L / 2, -0.33, 0.66, L / 2, 0.34, 0.72, 0.012).mat('paint_worn', tint).worn(1)
    for y in (-0.11, 0.11):
        m += slab(-L / 2 + 0.5, y - 0.04, 0.72, L / 2 - 0.05, y + 0.04, 0.90, 0.008).mat('steel')
    z = 1.13
    m += slab(-L / 2 + 0.02, -0.24, 0.72, -L / 2 + 0.55, 0.26, 1.36, 0.03, 2).mat('paint_worn', tint).worn(0.9)
    for i in range(3):
        m += knob(0.032, 0.04).at(-L / 2 + 0.12 + 0.15 * i, -0.24, 1.25)
        m += pipe([(-L / 2 + 0.12 + 0.15 * i, -0.24, 1.02), (-L / 2 + 0.12 + 0.15 * i, -0.33, 1.00), (-L / 2 + 0.16 + 0.15 * i, -0.36, 0.90)], 0.010, 0.02, 7).mat('steel')
    m += lathe([(0, 0), (0.15, 0), (0.16, 0.01), (0.16, 0.08), (0.12, 0.10), (0, 0.10)], 24, 40).ry(90).at(-L / 2 + 0.55, 0, z).mat('steel')
    for i in range(3):
        a = 120 * i
        m += slab(0, -0.022, 0.05, 0.05, 0.022, 0.14, 0.004).rx(a).at(-L / 2 + 0.65, 0, z).mat('steel_dark')
    m += lathe([(0, 0), (0.05, 0), (0.05, 0.18), (0.034, 0.19), (0.034, 0.46), (0.022, 0.47), (0.022, 0.70), (0, 0.70)], 18, 30).ry(90).at(-L / 2 + 0.66, 0, z).mat('steel')
    m += slab(L / 2 - 0.42, -0.12, 0.90, L / 2 - 0.10, 0.12, 1.24, 0.03, 2).mat('paint_worn', tint).worn(0.9)
    m += lathe([(0.03, 0), (0.03, 0.14), (0, 0.19)], 14).ry(-90).at(L / 2 - 0.42, 0, z).mat('steel') + valve(0.07, 4, '#c4c4c0', 0.03).rz(90).at(L / 2 - 0.09, 0, z)
    # Saddle, tool post, wheels.
    x = 0.12
    m += slab(x - 0.16, -0.30, 0.89, x + 0.16, 0.22, 0.95, 0.008).mat('steel') + slab(x - 0.16, -0.32, 0.68, x + 0.16, -0.22, 0.95, 0.012).mat('paint_worn', tint).worn(1)
    m += box(0.12, 0.30, 0.05, 0.006).at(x, -0.10, 0.95).mat('steel_dark') + box(0.09, 0.09, 0.11, 0.008).at(x, -0.10, 1.0).mat('steel') + slab(x - 0.03, -0.10, 1.09, x - 0.015, 0.02, 1.105, 0.002).mat('steel_dark')
    m += valve(0.085, 3, '#c4c4c0', 0.05).at(x - 0.08, -0.32, 0.80) + valve(0.05, 3, '#c4c4c0', 0.06).at(x, -0.26, 0.99)
    # Splash back with a lamp, swarf in the tray.
    m += slab(-L / 2 + 0.55, 0.32, 0.72, L / 2, 0.34, 1.50, 0.004).mat('paint', tint)
    m += pipe([(-L / 2 + 0.3, 0.2, 1.36), (-L / 2 + 0.35, 0.2, 1.75), (0.0, -0.05, 1.70)], 0.012, 0.12, 8).mat('steel_dark')
    m += lathe([(0.02, 0.08), (0.05, 0.06), (0.075, 0.0), (0.07, 0.0), (0.02, 0.06)], 16, 40).at(0.0, -0.05, 1.60).mat('paint_worn', tint) + sphere(0.032, 10).at(0.0, -0.05, 1.615).glow('#ffe2b0', 9, 'always')
    g = rng(3)
    for i in range(30):
        m += torus(g.uniform(0.008, 0.02), 0.0012, 7, 3).rx(g.uniform(0, 90)).rz(g.uniform(0, 180)).at(g.uniform(-0.25, 0.6), g.uniform(-0.25, 0.05), 0.735).mat('steel')
    return m, {'lamps': [lamp((0.0, -0.05, 1.595), (0.05, 0, 0), (0, 0.05, 0), '#ffe2b0', 60, way='down')]}


@prop('drill_press', solid='box', spots=[{'x': 0.0, 'y': -0.62, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def drill_press(tint=GREEN):
    m = slab(-0.24, -0.30, 0, 0.24, 0.28, 0.07, 0.012).mat('paint_worn', tint).worn(1)
    m += cyl(0.045, 1.55, 16, 0.003).at(0, 0.16, 0.07).mat('steel')
    m += slab(-0.17, -0.22, 0.92, 0.17, 0.10, 0.96, 0.008).mat('steel') + box(0.12, 0.14, 0.13, 0.02).at(0, 0.16, 0.86).mat('paint_worn', tint)
    m += slab(-0.11, -0.20, 1.38, 0.11, 0.34, 1.66, 0.04, 3).mat('paint_worn', tint).worn(0.9) + slab(-0.13, -0.22, 1.66, 0.13, 0.36, 1.78, 0.03, 2).mat('paint_worn', tint)
    m += cyl(0.035, 0.14, 14, 0.003).at(0, -0.12, 1.25).mat('steel') + cyl(0.022, 0.05, 12, 0.004).at(0, -0.12, 1.20).mat('steel_dark') + cyl(0.005, 0.12, 8, 0).at(0, -0.12, 1.085).mat('steel')
    for i in range(3):
        a = math.radians(20 + 120 * i)
        m += pipe([(0.12, -0.10, 1.46), (0.13, -0.10 + 0.20 * math.cos(a), 1.46 + 0.20 * math.sin(a))], 0.007, 0, 6).mat('steel') + sphere(0.017, 8).at(0.13, -0.10 + 0.20 * math.cos(a), 1.46 + 0.20 * math.sin(a)).mat('plastic', '#1d1f21')
    m += box(0.10, 0.06, 0.05, 0.005).at(0, -0.12, 0.96).mat('steel_dark') + box(0.16, 0.12, 0.012, 0.002).at(0, -0.12, 1.01).mat('steel')
    m += slab(-0.05, -0.203, 1.48, 0.05, -0.199, 1.56, 0.002).mat('steel') + led(-0.02, -0.204, 1.52) + led(0.02, -0.204, 1.52, '#ff5a3c')
    return m


@prop('workbench', lit='atlas', density=22, solid='box', spots=[{'x': -0.3, 'y': -0.62, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def workbench(w=2.0, seed=1, tint=GREEN, stuff=1, vise=1):
    """A heavy bench with a scarred wooden top, drawers, a vise and a job in progress."""
    g = rng(seed)
    d, h = 0.75, 0.90
    m = slab(-w / 2, -d / 2, h - 0.06, w / 2, d / 2, h, 0.006).mat('wood', '#b28d68')
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        for y in (-d / 2 + 0.06, d / 2 - 0.06):
            m += slab(x - 0.035, y - 0.035, 0, x + 0.035, y + 0.035, h - 0.06, 0.005).mat('paint_worn', tint).worn(1)
    m += slab(-w / 2 + 0.05, -d / 2 + 0.05, 0.20, w / 2 - 0.05, d / 2 - 0.05, 0.225, 0.004).mat('paint_worn', tint)
    m += slab(w / 2 - 0.62, -d / 2 + 0.03, 0.30, w / 2 - 0.08, d / 2 - 0.05, h - 0.06, 0.006).mat('paint_worn', tint)
    for i in range(3):
        m += front(0.53, 0.165, tint, 'paint_worn', 0.018, 'bar').at(w / 2 - 0.615, -d / 2 + (0.03 if i != 1 else -0.06), 0.315 + 0.17 * i)
    if vise:
        q = slab(-0.09, -0.06, 0, 0.09, 0.14, 0.05, 0.008).mat('paint_worn', '#697586') + slab(-0.075, -0.02, 0.05, 0.075, 0.09, 0.17, 0.015).mat('paint_worn', '#697586').worn(1)
        q += slab(-0.075, -0.13, 0.04, 0.075, -0.06, 0.17, 0.015).mat('paint_worn', '#697586').worn(1) + slab(-0.075, -0.062, 0.13, 0.075, -0.048, 0.172, 0.002).mat('steel') + slab(-0.075, -0.032, 0.13, 0.075, -0.018, 0.172, 0.002).mat('steel')
        q += cyl(0.016, 0.16, 10).rx(90).at(0, -0.10, 0.075).mat('steel') + pipe([(-0.09, -0.24, 0.075), (0.09, -0.24, 0.075)], 0.007, 0, 6).mat('steel')
        m += q.at(-w / 2 + 0.28, -d / 2 + 0.10, h)
    x = -w / 2 + 0.25
    while x < w / 2 - 0.80:
        k = g.integers(4)
        q = [lambda: crate(0.34, 0.30, 0.2, '#6d6f6a', False), lambda: coil(0.13, 0.010, 4, '#b28c68', 'rubber_flat', 2), lambda: tin(0.22, 0.09, '#b29e68'), lambda: motor(0.36, 0.11, '#6d767a').at(-0.18, 0, 0.125)][int(k)]()
        m += q.at(x, 0.02, 0.225)
        x += 0.42
    if stuff:
        job = motor(0.34, 0.10, '#6d767a').at(-0.17, 0, 0.115)
        m += job.rz(-20).at(0.10, 0.10, h)
        for i in range(5):
            m += tool(['spanner', 'driver', 'pliers', 'hammer'][int(g.integers(4))], i).rz(g.uniform(-25, 25)).at(-0.16 + 0.085 * i, -0.20, h)
        m += jar(0.10, 0.04, '#8a8f92').at(w / 2 - 0.15, 0.22, h) + jar(0.10, 0.04, '#b29368').at(w / 2 - 0.25, 0.24, h) + tin(0.12, 0.045, '#6d7b8c').at(w / 2 - 0.36, 0.23, h)
        m += slab(w / 2 - 0.52, -0.16, h, w / 2 - 0.22, 0.05, h + 0.003, 0).rz(4).mat('paper', '#c4cace')
        m += heap(0.16, 0.13, 0.05, seed, '#5c4035').at(w / 2 - 0.15, -0.20, h)
    return m


@prop('tool_wall', solid=None, lit='vertex')
def tool_wall(w=1.8, h=0.95, seed=1, tint='#6f7f76'):
    """A pegboard of tools, each in its painted shadow. Put it at z = 1.1."""
    g = rng(seed)
    m = slab(-w / 2, -0.02, 0, w / 2, 0, h, 0.004).mat('paint', tint)
    for x in np.arange(-w / 2 + 0.06, w / 2, 0.12):
        for z in np.arange(0.06, h, 0.12):
            m += cyl(0.004, 0.0015, 6, 0).rx(90).at(x, -0.0195, z).mat('steel_dark').thin()
    for row, z in ((0, h - 0.18), (1, h * 0.36)):
        x = -w / 2 + 0.10
        while x < w / 2 - 0.08:
            k = ['spanner', 'driver', 'hammer', 'pliers', 'spanner'][int(g.integers(5))]
            q = tool(k, int(g.integers(9))).rx(90).at(0, -0.024, 0)
            s = 1.0 if k != 'spanner' else g.uniform(0.7, 1.35)
            shadow = slab(-0.022, -0.0212, -0.13 * s, 0.022, -0.0202, 0.14 * s, 0).mat('paint', '#cdc7b8').thin()
            m += shadow.at(x, 0, z)
            if g.random() < 0.9:
                m += q.scale(s).at(x, 0, z)
                m += pipe([(x, -0.02, z + 0.06 * s), (x, -0.045, z + 0.06 * s)], 0.003, 0, 5).mat('steel')
            x += g.uniform(0.09, 0.14)
    m += slab(-w / 2, -0.15, -0.02, w / 2, 0, 0, 0.003).mat('paint_worn', tint).worn(1)
    for i in range(int(w / 0.17)):
        m += crate(0.15, 0.12, 0.09, ['#5c4035', '#697986', '#b29e68', '#657a69'][int(g.integers(4))], False).at(-w / 2 + 0.09 + 0.17 * i, -0.07, 0)
    return m


@prop('fabricator', lit='atlas', density=20, solid='box', spots=[{'x': 0.0, 'y': -0.78, 'turn': 180, 'pose': 'work'}])
def fabricator(tint='#c8ccc9'):
    """The printer that makes spare parts: a lit chamber with a half-finished part inside."""
    w, d, h = 1.2, 0.85, 1.75
    m = slab(-w / 2, -d / 2, 0.06, w / 2, d / 2, 0.70, 0.015).mat('paint_worn', tint).worn(0.5) + slab(-w / 2, -d / 2, 1.42, w / 2, d / 2, h, 0.02).mat('paint_worn', tint).worn(0.5)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.03, 0, w / 2 - 0.03, d / 2 - 0.03, 0.06, 0).mat('steel_dark')
    for s in (-1, 1):
        m += slab(s * (w / 2 - 0.05) - 0.05, -d / 2, 0.70, s * (w / 2 - 0.05) + 0.05, d / 2, 1.42, 0.008).mat('paint', tint)
    m += slab(-w / 2 + 0.1, d / 2 - 0.04, 0.70, w / 2 - 0.1, d / 2, 1.42, 0).mat('steel_dark')
    m += slab(-w / 2 + 0.1, -d / 2 + 0.03, 0.70, w / 2 - 0.1, d / 2 - 0.05, 0.72, 0).mat('steel')
    q = lathe([(0, 0), (0.15, 0), (0.15, 0.03), (0.09, 0.05), (0.09, 0.14), (0.05, 0.15), (0.05, 0.19), (0, 0.19)], 24, 30).mat('steel')
    for i in range(12):
        q += slab(0.14, -0.018, 0, 0.18, 0.018, 0.03, 0.003).rz(30 * i).mat('steel')
    m += q.at(0.05, 0.02, 0.72)
    m += pipe([(-w / 2 + 0.1, 0.02, 1.25), (w / 2 - 0.1, 0.02, 1.25)], 0.014, 0, 8).mat('steel') + box(0.10, 0.10, 0.14, 0.012).at(0.05, 0.02, 1.16).mat('plastic', '#25282a') + cyl(0.012, 0.09, 8, 0, 0.004).rx(180).at(0.05, 0.02, 1.16).mat('brass')
    m += slab(0.047, 0.017, 0.915, 0.053, 0.023, 1.07, 0).glow('#9fdcff', 9, 'always')
    m += slab(-w / 2 + 0.12, -d / 2 + 0.06, 1.405, w / 2 - 0.12, -d / 2 + 0.09, 1.418, 0).glow('#eaf6ff', 5, 'always')
    m += sheet(w - 0.2, 0.72).at(0, -d / 2 + 0.01, 0.70).mat('glass', '#b8c7cd')
    m += display('print', 0.30, 0.1875, 1.5).at(0.32, -d / 2 - 0.002, 1.49) + switches(5, 2, 0.24, 0.09, 4, 0.3).at(-0.30, -d / 2, 1.54)
    m += front(w - 0.04, 0.55, tint, 'paint', 0.018, 'bar').at(-w / 2 + 0.02, -d / 2, 0.10)
    return m, {'lamps': [lamp((0, -d / 2 + 0.08, 1.40), (w / 2 - 0.15, 0, 0), (0, 0.015, 0), '#eaf6ff', 22, way='down')]}


@prop('welding_cart', solid='box')
def welding_cart():
    m = slab(-0.24, -0.20, 0.10, 0.24, 0.24, 0.14, 0.006).mat('paint_worn', '#3f4a50').worn(1)
    for s in (-1, 1):
        m += cyl(0.12, 0.05, 18, 0.012).ry(90).at(s * 0.27 - 0.025, 0.20, 0.12).mat('rubber_flat')
        m += lathe([(0, 0), (0.10, 0), (0.105, 0.02), (0.105, 1.05), (0.09, 1.15), (0.04, 1.21), (0.035, 1.27), (0, 1.27)], 20, 40).at(s * 0.115, 0.05, 0.14).mat('paint_worn', '#70828f' if s < 0 else '#b2a468').worn(0.7)
        m += cyl(0.03, 0.05, 6).at(s * 0.115, 0.05, 1.40).mat('brass') + gauge(0.028).at(s * 0.115 - 0.035, 0.0, 1.45) + gauge(0.028).at(s * 0.115 + 0.035, 0.0, 1.45)
        m += pipe([(s * 0.115, 0.0, 1.41), (s * 0.12, -0.16, 1.30), (s * 0.16, -0.20, 0.6), (0.0, -0.17, 0.35), (-s * 0.12, -0.16, 0.8)], 0.007, 0.12, 6).mat('plastic', '#697986' if s < 0 else '#b28c68')
    m += pipe([(-0.20, 0.20, 0.14), (-0.20, 0.24, 1.10), (0.20, 0.24, 1.10), (0.20, 0.20, 0.14)], 0.014, 0.06, 8).mat('steel')
    m += bar([(-0.23, -0.07, 0.78), (0.23, -0.07, 0.78)], 0.04, 0.004).mat('steel')
    q = lathe([(0, 0.0), (0.09, 0.02), (0.12, 0.10), (0.11, 0.20), (0, 0.24)], 14).scale(1, 0.75, 1).mat('plastic', '#25282a') + slab(-0.05, -0.095, 0.09, 0.05, -0.078, 0.15, 0.002).mat('plastic', '#303a35')
    m += q.rx(-10).at(0.12, -0.05, 0.14)
    return m


@prop('gas_bottles', solid='box')
def gas_bottles(n=3, seed=1):
    """Cylinders chained to the wall behind them."""
    g = rng(seed)
    n = int(n)
    m = Mesh()
    cs = ['#70828f', '#c7c1b2', '#586b5c', '#8d9490', '#b29f68']
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.26
        h = 1.38 * g.uniform(0.94, 1.0)
        m += lathe([(0, 0), (0.105, 0), (0.115, 0.02), (0.115, h * 0.84), (0.10, h * 0.91), (0.045, h * 0.96), (0.042, h), (0, h)], 20, 40).at(x, 0, 0).mat('paint_worn', cs[int(g.integers(len(cs)))]).worn(0.7)
        m += lathe([(0.040, 0), (0.046, 0.01), (0.046, 0.13), (0.0, 0.16)], 14, 40).at(x, 0, h - 0.01).mat('steel_dark')
        m += decal('label:gas', w=0.12).at(x, -0.1165, h * 0.62)
    w = n * 0.26
    for z in (0.45, 1.05):
        m += bar([(-w / 2, 0.13, z), (-w / 2, -0.125, z), (w / 2, -0.125, z), (w / 2, 0.13, z)], 0.035, 0.004, 0.08).mat('steel')
    return m


@prop('compressor', solid='box')
def compressor(tint='#5a7073'):
    m = lathe([(0, 0), (0.16, 0.02), (0.21, 0.08), (0.22, 0.14), (0.22, 1.02), (0.21, 1.08), (0.16, 1.14), (0, 1.16)], 24, 45).ry(90).at(-0.58, 0, 0.40).mat('paint_worn', tint).worn(0.7)
    for x in (-0.4, 0.4):
        for s in (-1, 1):
            m += slab(x - 0.03, s * 0.16 - 0.02, 0, x + 0.03, s * 0.16 + 0.02, 0.28, 0.004).mat('paint_worn', '#4a4f4d')
    m += slab(-0.42, -0.16, 0.61, 0.42, 0.16, 0.64, 0.005).mat('paint_worn', '#4a4f4d')
    m += motor(0.36, 0.12, '#6d767a').at(0.04, 0, 0.78)
    m += box(0.22, 0.20, 0.18, 0.02).at(-0.24, 0, 0.64).mat('steel_dark')
    for k in range(5):
        m += slab(-0.33, -0.10, 0.83 + 0.022 * k, -0.15, 0.10, 0.84 + 0.022 * k, 0.002).mat('steel')
    m += cyl(0.17, 0.03, 24, 0.004).ry(90).at(-0.10, 0, 0.80).mat('steel_dark')
    m += pipe([(-0.24, 0.10, 0.88), (-0.24, 0.24, 0.88), (-0.24, 0.22, 0.55)], 0.014, 0.05, 8).mat('brass') + gauge(0.045).at(0.30, -0.225, 0.62) + valve(0.04, 4, '#5c4035', 0.06).at(0.42, -0.19, 0.45)
    return m


@prop('cable_reel', solid='box')
def cable_reel(tint='#b28c68', r=0.42):
    m = Mesh()
    for s in (-1, 1):
        m += lathe([(0.05, 0), (r, 0), (r, 0.025), (0.05, 0.025), (0.05, 0)], 26, 40).rx(90).at(0, s * 0.20 + 0.0125, r).mat('wood', '#b2906e')
        for i in range(6):
            m += cyl(0.012, 0.035, 6).rx(90).at(0.18 * math.cos(i * 1.047), s * 0.20 + 0.0175, r + 0.18 * math.sin(i * 1.047)).mat('steel')
    for i in range(8):
        m += torus(r * 0.74, 0.022, 28, 6).rx(90).at(0, -0.165 + 0.047 * i, r).mat('rubber_flat' if tint == '' else 'plastic', tint)
    m += pipe([(r * 0.74, -0.16, r), (r * 0.80, -0.18, 0.3), (r * 0.95, -0.28, 0.025), (r * 1.3, -0.40, 0.022)], 0.02, 0.1, 7).mat('plastic', tint)
    return m


@prop('floor_drain', solid=None)
def floor_drain():
    return cyl(0.10, 0.006, 20, 0.002).mat('steel') + Mesh().__iadd__(slab(-0.07, -0.004, 0.006, 0.07, 0.004, 0.0066, 0).mat('steel_dark').thin()) + slab(-0.055, -0.034, 0.006, 0.055, -0.026, 0.0066, 0).mat('steel_dark').thin() + slab(-0.055, 0.026, 0.006, 0.055, 0.034, 0.0066, 0).mat('steel_dark').thin()


# ---- The big things ------------------------------------------------------------------------------


@prop('reactor', lit='atlas', density=15, solid=[[-1.75, -1.75, 0, 1.75, 1.75, 6.0]], spots=[{'x': 0.0, 'y': -2.45, 'turn': 180, 'pose': 'stand', 'item': 'tablet'}])
def reactor(ceil=6.3, colour='#8fd4ff'):
    """The fusion reactor, two decks tall: a ring-shaped vessel in a cage of magnets, light showing
    through its ports, coolant pipes wrapped round it."""
    m = lathe([(0, 0), (1.70, 0), (1.70, 0.22), (1.55, 0.30), (1.15, 0.42), (1.05, 0.55), (1.05, 1.05), (0, 1.05)], 40, 35).mat('paint_worn', '#5a6266').worn(0.8)
    # Lower column.
    m += lathe([(0.92, 1.05), (0.92, 1.45), (1.02, 1.52), (1.02, 1.62), (0.92, 1.70)], 40, 35).mat('steel')
    zc = 2.75
    # The glowing vessel: a torus seen between magnet coils.
    Rm, rm = 1.02, 0.62
    ves = torus(Rm, rm, 56, 22).at(0, 0, zc).mat('steel_dark')
    m += ves
    ncoil = 10
    for i in range(ncoil):
        a = 360 * (i + 0.5) / ncoil
        coil_ = Mesh()
        ring = [(rm + 0.16) * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 29)]
        inner = [(rm + 0.02) * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
        q = extrude([tuple(p) for p in ring[:-1]], 0.24, 0.02, [[tuple(p) for p in inner]]).rx(90).at(Rm, 0.12, 0)
        coil_ += q.mat('paint_worn', '#b28a68' if i % 2 else '#a9b0ae').worn(0.8)
        coil_ += slab(Rm + rm + 0.10, -0.10, -0.22, Rm + rm + 0.26, 0.10, 0.22, 0.02).mat('paint', '#3f464a')
        coil_ += slab(Rm + rm + 0.2605, -0.05, -0.12, Rm + rm + 0.262, 0.05, -0.08, 0).glow('#59e38a', 2.4, 'always')
        m += coil_.rz(a).at(0, 0, zc)
    # Ports between the coils: bright plasma behind thick glass.
    for i in range(ncoil):
        a = 360 * i / ncoil
        q = lathe([(0.115, 0), (0.17, 0), (0.17, 0.06), (0.125, 0.075), (0.115, 0.06)], 20, 40).ry(90).at(Rm + rm - 0.02, 0, 0).mat('steel')
        q += cyl(0.116, 0.004, 20, 0).ry(90).at(Rm + rm + 0.012, 0, 0).glow(colour, 7.0, 'always')
        q += bolts(8, 0.148, Rm + rm + 0.045, 0, 0, 'x', 0.010, 0.012)
        m += q.rz(a).at(0, 0, zc)
    # Upper column, header, and the crown that holds the feed lines.
    m += lathe([(0.0, 3.60), (0.70, 3.58), (0.86, 3.66), (0.86, 3.92), (0.62, 4.02), (0.62, 4.55), (0.80, 4.62), (0.80, 4.86), (0.50, 4.98), (0.42, 5.55), (0.42, ceil - 0.22), (0.66, ceil - 0.07), (0.66, ceil), (0, ceil)], 36, 35).mat('paint_worn', '#8d9599').worn(0.6)
    m += torus(0.71, 0.022, 40, 6).at(0, 0, 4.28).glow(colour, 3.4, 'always')
    m += torus(1.36, 0.055, 44, 10).at(0, 0, 3.98).mat('steel')
    for i in range(5):
        a = 72 * i + 18
        q = pipe([(1.36, 0, 3.98), (1.72, 0, 3.98), (1.90, 0, 3.7), (1.90, 0, 0.8), (1.02, 0, 0.8)], 0.075, 0.16, 12).mat('paint_worn', '#697a86' if i % 2 else '#5c4035')
        q += flange(0.075, 0.03, 8).at(1.90, 0, 2.0) + flange(0.075, 0.03, 8).at(1.90, 0, 3.4)
        q += flange(0.075, 0.03, 8).ry(90).at(1.055, 0, 0.8) + flange(0.075, 0.03, 8).ry(90).at(1.45, 0, 0.8)
        m += q.rz(a)
        q = pipe([(0.80, 0, 4.74), (1.36, 0, 4.74), (1.36, 0, 4.04)], 0.05, 0.12, 10).mat('steel')
        m += q.rz(a + 36)
    # Struts from base to coil cage.
    for i in range(5):
        a = 72 * i - 18
        m += cheek([(-1.62, 0.22), (-1.05, 0.40), (-1.02, 1.75), (-1.20, 2.0), (-1.45, 1.92), (-1.60, 1.2)], 0.12, 0.012).mat('paint_worn', OCHRE).worn(1).rz(a)
    m += decal('stencil:reactor', w=1.0).at(0, -1.706, 0.03)
    # Lamps: the ports' glow, on four sides.
    ls = []
    for i in range(6):
        a = math.radians(60 * i)
        d = np.array([math.cos(a), math.sin(a), 0])
        t = np.array([-math.sin(a), math.cos(a), 0])
        c = d * (Rm + rm + 0.08) + [0, 0, zc]
        u, v = t * 0.42, np.array([0, 0, 0.10])
        if np.cross(u, v) @ d < 0:
            v = -v
        ls.append(lamp(c, u, v, colour, 13, 2))
    for i in range(3):
        a = math.radians(120 * i)
        d = np.array([math.cos(a), math.sin(a), 0])
        t = np.array([-math.sin(a), math.cos(a), 0])
        u, v = t * 0.4, np.array([0, 0, 0.05])
        if np.cross(u, v) @ d < 0:
            v = -v
        ls.append(lamp(d * 0.78 + [0, 0, 4.28], u, v, colour, 9, 2))
    return m, {'lamps': ls}


@prop('jump_core', lit='atlas', density=17, solid=[[-1.25, -1.25, 0, 1.25, 1.25, 2.8]], spots=[{'x': 0.0, 'y': -1.75, 'turn': 180, 'pose': 'stand', 'item': 'tablet'}])
def jump_core(ceil=2.8, colour='#a9c4e0'):
    """The jump drive: a rotor of solid steel in two gimbal rings, in a cradle bolted to the frames.
    What light gets out of it comes from the gap round its middle."""
    m = lathe([(0, 0), (1.18, 0), (1.18, 0.12), (1.11, 0.18), (0.78, 0.18), (0.72, 0.25), (0.46, 0.28), (0.40, 0.36), (0, 0.36)], 40, 35).mat('paint_worn', '#4a5055').worn(1)
    m += bolts(20, 0.95, 0, 0, 0.18, 'z', 0.020, 0.018).mat('steel')
    # The crown it is fed from.
    m += lathe([(0, 0), (0.34, 0), (0.40, 0.10), (0.44, 0.22), (0.80, 0.30), (0.95, 0.36), (0.95, 0.46), (0, 0.46)], 40, 35).at(0, 0, ceil - 0.46).mat('paint_worn', '#4a5055').worn(0.8)
    m += bolts(16, 0.88, 0, 0, ceil - 0.146, 'z', 0.018, 0.016).mat('steel')
    zc = 1.40
    # The cradle: two frames with the bearings of the outer ring.
    for s in (-1, 1):
        plate = cheek([(-0.52, 0.14), (0.52, 0.14), (0.40, 0.46), (0.21, zc - 0.10), (0.21, zc + 0.16), (0.10, zc + 0.26), (-0.10, zc + 0.26), (-0.21, zc + 0.16), (-0.21, zc - 0.10), (-0.40, 0.46)], 0.10, 0.012)
        m += plate.at(s * 1.12, 0, 0).mat('paint_worn', OCHRE).worn(1.2)
        for y in (-0.24, 0.24):
            m += cheek([(0.0, 0.14), (0.26, 0.14), (0.05, 0.86), (0.0, 0.86)], 0.035, 0.006).rz(-90 * s).at(s * 1.165, y, 0).mat('paint_worn', OCHRE).worn(1.2)
        m += cyl(0.15, 0.16, 24, 0.012).ry(90 * s).at(s * 1.05, 0, zc).mat('steel_dark')
        m += cyl(0.105, 0.05, 20, 0.010).ry(90 * s).at(s * 1.21, 0, zc).mat('steel')
        m += bolts(8, 0.127, 1.21 if s > 0 else -1.222, 0, zc, 'x', 0.014, 0.012).mat('steel')
    # The rings. The outer one carries the windings.
    outer = lathe([(0.89, -0.10), (0.98, -0.10), (0.99, -0.07), (0.99, 0.07), (0.98, 0.10), (0.89, 0.10), (0.88, 0.07), (0.88, -0.07), (0.89, -0.10)], 56, 35).mat('steel_dark')
    for i in range(12):
        a = 30 * i + 15
        w = Mesh()
        for k in range(5):
            w += slab(0.862, -0.105 + 0.042 * k, -0.118, 1.012, -0.069 + 0.042 * k, 0.118, 0.010).mat('brass', '#8a5a3c').worn(0.8)
        w += slab(0.90, -0.122, -0.108, 0.985, -0.108, 0.108, 0.004).mat('paint', '#2f3437') + slab(0.90, 0.106, -0.108, 0.985, 0.120, 0.108, 0.004).mat('paint', '#2f3437')
        outer += w.rz(a)
    m += outer.rx(90).at(0, 0, zc)
    inner = lathe([(0.70, -0.07), (0.79, -0.07), (0.80, 0), (0.79, 0.07), (0.70, 0.07), (0.69, 0), (0.70, -0.07)], 56, 35).mat('steel')
    for i in range(16):
        inner += cyl(0.013, 0.150, 6, 0.002).at(0.745 * math.cos(i * math.pi / 8), 0.745 * math.sin(i * math.pi / 8), -0.075).mat('steel_dark')
    tilt = lambda q: q.rx(66).ry(13).at(0, 0, zc)
    m += tilt(inner)
    # The rotor: two halves with a gap between them, heavy, turned and drilled.
    half = lathe([(0.50, 0.022), (0.565, 0.024), (0.580, 0.040), (0.580, 0.105), (0.555, 0.135), (0.40, 0.165), (0.38, 0.150), (0.24, 0.165), (0.22, 0.215), (0.12, 0.225), (0.11, 0.30), (0, 0.30)], 48, 30).mat('steel')
    for i in range(12):
        a = i * math.pi / 6
        half += cyl(0.036, 0.004, 14, 0).at(0.475 * math.cos(a), 0.475 * math.sin(a), 0.150).mat('plastic', '#121416')
        half += cyl(0.012, 0.012, 6, 0.002).at(0.31 * math.cos(a + 0.26), 0.31 * math.sin(a + 0.26), 0.155).mat('steel_dark')
    rotor = half + half.rx(180)
    rotor += lathe([(0.545, -0.022), (0.545, 0.022)], 48).glow(colour, 5.0, 'always')
    for s in (-1, 1):
        rotor += cyl(0.055, 0.12, 16, 0.006).at(0, 0, 0.29 if s > 0 else -0.41).mat('steel_dark')
    rotor += slab(-0.70, -0.055, 0.355, 0.70, 0.055, 0.405, 0.012).mat('steel_dark') + slab(-0.70, -0.055, -0.405, 0.70, 0.055, -0.355, 0.012).mat('steel_dark')
    for s in (-1, 1):
        rotor += slab(s * 0.725 - 0.03, -0.055, -0.40, s * 0.725 + 0.03, 0.055, 0.40, 0.012).mat('steel_dark')
    m += tilt(rotor)
    # Feeds: thick cable from the crown to the bearings, coolant down to the base.
    for s in (-1, 1):
        for k, y in enumerate((-0.10, 0.0, 0.10)):
            m += pipe([(s * 0.62, y * 2.2, ceil - 0.20), (s * (0.92 + 0.04 * k), y * 2.0, ceil - 0.34), (s * 1.24, y * 1.4, zc + 0.52), (s * 1.18, y, zc + 0.22)], 0.032, 0.16, 9).mat('rubber_flat', '#1d1f20')
        m += slab(s * 1.12 - 0.11, -0.17, zc + 0.20, s * 1.12 + 0.11, 0.17, zc + 0.30, 0.012).mat('paint_worn', '#3f464a').worn(1)
    for i in range(4):
        q = pipe([(0.60, 0, 0.215), (0.98, 0, 0.255), (1.31, 0, 0.255), (1.31, 0, -0.01)], 0.045, 0.10, 10).mat('paint_worn', '#697a86' if i % 2 else '#5c4035')
        q += flange(0.045, 0.018, 6).ry(90).at(0.80, 0, 0.237) + flange(0.045, 0.018, 6).at(1.31, 0, 0.012)
        m += q.rz(90 * i + 45)
    # What it is doing, for whoever stands before it.
    box_ = slab(-0.17, -1.20, 0.16, 0.17, -1.06, 0.50, 0.012, 2).mat('paint_worn', '#5a6266').worn(0.8)
    for k, c in enumerate(('#e8a23c', '#59e38a', '#59e38a')):
        box_ += cyl(0.013, 0.006, 12, 0).rx(90).at(-0.09 + 0.09 * k, -1.2005, 0.44).glow(c, 2.2, 'always')
    box_ += decal('label:handsoff', w=0.24).at(0, -1.2035, 0.27)
    m += box_
    ls = []
    for i in range(6):
        a = math.radians(60 * i)
        # On the plane of the gap, just outside the rotor.
        c = _tilted((math.cos(a) * 0.60, math.sin(a) * 0.60, 0), 66, 13)
        t = _tilted((-math.sin(a), math.cos(a), 0), 66, 13)
        n = _tilted((math.cos(a), math.sin(a), 0), 66, 13)
        u, v = t * 0.22, _tilted((0, 0, 1), 66, 13) * 0.025
        if np.cross(u, v) @ n < 0:
            v = -v
        ls.append(lamp(c + [0, 0, zc], u, v, colour, 6.5, 2))
    return m, {'lamps': ls}


def _tilted(p, rx, ry):
    """A direction turned about X and then Y, in degrees, as Mesh.rx().ry() do."""
    a, b = math.radians(rx), math.radians(ry)
    x, y, z = p
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    return np.array([x * math.cos(b) + z * math.sin(b), y, -x * math.sin(b) + z * math.cos(b)])


@prop('main_drive', lit='atlas', density=14, solid=[[-3.6, -1.35, 0, 3.4, 1.35, 2.9]], spots=[{'x': -1.2, 'y': -1.8, 'turn': 180, 'pose': 'work', 'item': 'tool'}])
def main_drive(L=7.0, colour='#7fc8ff', tint='#8d9599', ceil=3.2):
    """One of the two main drives. Thrust chamber at +X (aft), injectors at -X."""
    x0 = -3.5
    zc = 1.62
    m = Mesh()
    prof = [(0, 0), (0.55, 0), (0.60, 0.04), (0.60, 0.55), (0.92, 0.75), (0.95, 0.85), (0.95, 2.3), (0.86, 2.42), (0.86, 3.1), (1.08, 3.35), (1.12, 3.5), (1.12, 5.2), (1.02, 5.4), (0.80, 5.9), (0.86, 6.3), (1.05, L)]
    m += lathe(prof, 40, 30).ry(90).at(x0, 0, zc).mat('paint_worn', tint).worn(0.6)
    # Field coils: fat copper-coloured rings with clamps.
    for i in range(5):
        x = x0 + 0.98 + 0.29 * i
        m += torus(1.02, 0.085, 44, 10).ry(90).at(x, 0, zc).mat('brass', '#b28368')
    for i in range(6):
        x = x0 + 3.62 + 0.30 * i
        m += lathe([(1.12, -0.05), (1.21, -0.045), (1.21, 0.045), (1.12, 0.05)], 44, 35).ry(90).at(x, 0, zc).mat('steel')
    for a in range(8):
        q = slab(x0 + 0.85, -0.05, 1.05, x0 + 2.35, 0.05, 1.15, 0.01).mat('paint_worn', '#3f464a').worn(1) + slab(x0 + 3.45, -0.045, 1.18, x0 + 5.25, 0.045, 1.26, 0.01).mat('paint_worn', '#3f464a').worn(1)
        m += q.rx(45 * a + 22.5).at(0, 0, zc)
    # A hot slit of light at the waist.
    m += lathe([(0.862, -0.10), (0.862, 0.10)], 44).ry(90).at(x0 + 2.76, 0, zc).glow(colour, 4.0, 'always')
    for a in range(12):
        m += slab(x0 + 2.62, -0.05, 0.862, x0 + 2.90, 0.05, 0.90, 0.006).rx(30 * a).at(0, 0, zc).mat('steel')
    # Injector head: ring main, feeds, instruments.
    m += torus(0.48, 0.045, 32, 9).ry(90).at(x0 - 0.10, 0, zc).mat('steel')
    for a in range(8):
        c, s = math.cos(a * math.pi / 4), math.sin(a * math.pi / 4)
        m += pipe([(x0 - 0.10, 0.48 * c, zc + 0.48 * s), (x0 - 0.10, 0.25 * c, zc + 0.25 * s), (x0 + 0.02, 0.25 * c, zc + 0.25 * s)], 0.022, 0.05, 7).mat('brass')
    m += pipe([(x0 - 0.10, 0, zc + 0.48), (x0 - 0.10, 0, ceil)], 0.07, 0, 12).mat('paint_worn', '#697a86') + collar(0.07).at(x0 - 0.10, 0, ceil) + pipe([(x0 - 0.10, 0.34, zc - 0.34), (x0 - 0.10, 0.34, 0)], 0.055, 0, 11).mat('paint_worn', '#697a86')
    # Where it comes out of the ring main.
    m += cyl(0.068, 0.20, 18, 0.008).at(0, 0, -0.10).rx(-45).at(x0 - 0.10, 0.34, zc - 0.34).mat('steel')
    for y, z in ((0, 2.96), (0.34, 1.14), (0.34, 0.03)):
        m += flange(0.07 if y == 0 else 0.055, 0.03, 8).at(x0 - 0.10, y, z)
    # Bearers down to the deck.
    for x in (x0 + 0.70, x0 + 2.55, x0 + 3.42, x0 + 5.45):
        out = [(-1.15, 0), (1.15, 0), (1.05, 0.55), (0.92, 1.05)] + [(0.93 * math.cos(t), zc + 0.93 * math.sin(t) - 0.02) for t in np.linspace(-0.6, -math.pi + 0.6, 13)] + [(-0.92, 1.05), (-1.05, 0.55)]
        m += cheek(out, 0.14, 0.012).mat('paint_worn', OCHRE).worn(1).at(x, 0, 0)
    m += slab(x0 + 0.4, -1.20, 0, x0 + 5.7, -1.0, 0.12, 0.01).mat('paint_worn', '#4a4f4d') + slab(x0 + 0.4, 1.0, 0, x0 + 5.7, 1.20, 0.12, 0.01).mat('paint_worn', '#4a4f4d')
    for k in range(5):
        x = x0 + 1.0 + k * 0.26
        m += pipe([(x, -1.05, zc - 0.3), (x, -1.28, zc - 0.5), (x, -1.28, 0.3), (x, -1.12, 0.12)], 0.035, 0.12, 9).mat('rubber_flat')
    ls = []
    for i in range(6):
        a = math.radians(60 * i + 30)
        d = np.array([0, math.cos(a), math.sin(a)])
        t = np.array([0, -math.sin(a), math.cos(a)])
        u, v = np.array([0.10, 0, 0]), t * 0.40
        if np.cross(u, v) @ d < 0:
            v = -v
        ls.append(lamp(np.array([x0 + 2.76, 0, zc]) + d * 0.93, u, v, colour, 9, 2))
    return m, {'lamps': ls, 'solid': [[x0 - 0.2, -1.3, 0, x0 + L, 1.3, 2.9]]}


@prop('shaft_run', lit='vertex', solid='box')
def shaft_run(L=4.0, r=0.16, tint='#8d9599'):
    """A length of spinning transfer shaft in its bearings, painted with a stripe."""
    m = cyl(r, L, 22, 0.002).ry(90).at(-L / 2, 0, 0.62).mat('steel')
    n = max(2, round(L / 1.6))
    for i in range(n):
        x = -L / 2 + L * (i + 0.5) / n
        m += slab(x - 0.16, -0.30, 0, x + 0.16, 0.30, 0.40, 0.012).mat('paint_worn', '#4a4f4d').worn(1)
        m += lathe([(r + 0.005, -0.12), (r + 0.10, -0.12), (r + 0.12, -0.10), (r + 0.12, 0.10), (r + 0.10, 0.12), (r + 0.005, 0.12)], 24, 40).ry(90).at(x, 0, 0.62).mat('paint_worn', tint).worn(1)
        m += cyl(0.02, 0.05, 6, 0.003).at(x, 0, 0.62 + r + 0.11).mat('brass')
        m += lathe([(r * 1.6, -0.03), (r * 1.6, 0.03)], 22).ry(90).at(x + 0.5, 0, 0.62).mat('steel') if i < n - 1 else Mesh()
    m += lathe([(r + 0.001, -0.05), (r + 0.001, 0.05)], 22).ry(90).at(-L / 2 + 0.25, 0, 0.62).mat('paint', OCHRE)
    return m


@prop('gantry_rail', solid=None)
def gantry_rail(w=2.0, tint=OCHRE, kick=1):
    """A guard rail 1.05 m high along X, its foot on Y = 0."""
    n = max(1, round(w / 1.2))
    m = Mesh()
    for i in range(n + 1):
        x = -w / 2 + 0.02 + (w - 0.04) * i / n
        m += pipe([(x, 0, 0), (x, 0, 1.05)], 0.019, 0, 8).mat('paint_worn', tint).worn(1) + slab(x - 0.05, -0.05, 0, x + 0.05, 0.05, 0.010, 0.002).mat('steel_dark')
    for z in (0.55, 1.05):
        m += pipe([(-w / 2, 0, z), (w / 2, 0, z)], 0.019, 0, 8).mat('paint_worn', tint).worn(1)
    if kick:
        m += slab(-w / 2, -0.004, 0.01, w / 2, 0.004, 0.11, 0.001).mat('paint_worn', tint)
    return m, {'solid': [[-w / 2, -0.04, 0, w / 2, 0.04, 1.1]]}
