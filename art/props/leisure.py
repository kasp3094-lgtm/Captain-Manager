"""Gym, games and the things people do for fun or to remember."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, plane, rounded, rrect, sheet, slab, sphere, sweep, torus
from kit.parts import bar_handle, cable, front, grid, hung, knob, led, loft, oval, pot, rivets, rng, stack, switches, valve, wire, wobble
from kit.scene import lamp, prop
from props.command import cheek, screen


@prop('treadmill', solid=[[-0.42, -0.95, 0, 0.42, 1.0, 1.3]], spots=[{'x': 0.0, 'y': 0.25, 'z': 0.20, 'turn': 0, 'pose': 'run'}])
def treadmill(tint='#2f3437', accent='#b28768'):
    """You run towards -Y, where the display is."""
    m = Mesh()
    for s in (-1, 1):
        m += slab(s * 0.36 - 0.06, -0.80, 0.03, s * 0.36 + 0.06, 0.98, 0.17, 0.02, 2).mat('plastic', tint)
        m += slab(s * 0.36 - 0.045, -0.75, 0.168, s * 0.36 + 0.045, 0.95, 0.175, 0.002).mat('rubber', '#6b7274')
        m += bar([(s * 0.38, -0.72, 0.10), (s * 0.38, -0.86, 1.05)], 0.05, 0.08, 0).mat('paint_worn', tint)
        m += pipe([(s * 0.38, -0.86, 1.02), (s * 0.38, -0.60, 1.06), (s * 0.38, -0.25, 1.0)], 0.02, 0.06, 9).mat('rubber_flat')
        m += slab(s * 0.36 - 0.05, 0.90, 0, s * 0.36 + 0.05, 0.98, 0.03, 0.005).mat('rubber_flat')
    m += slab(-0.30, -0.80, 0.10, 0.30, 0.96, 0.165, 0.02).mat('rubber', '#3b4042')
    m += box(0.80, 0.24, 0.16, 0.04, 2).at(0, -0.78, 0.03).mat('plastic', tint)
    q = extrude(rrect(0.78, 0.34, 0.06, 4), 0.06, 0.015).rx(90).mat('plastic', tint) + screen('gym', 0.34, 0.2125, 1.5).at(0, -0.062, -0.09) + slab(-0.02, -0.066, -0.155, 0.02, -0.055, -0.125, 0.004).mat('plastic', '#5c4035')
    for s in (-1, 1):
        q += slab(s * 0.28 - 0.05, -0.064, -0.05, s * 0.28 + 0.05, -0.058, 0.07, 0.004).mat('plastic', accent if s > 0 else '#50585c')
    m += q.rz(180).rx(28).at(0, -0.92, 1.18)
    return m


@prop('exercise_bike', solid='box', spots=[{'x': 0.0, 'y': 0.17, 'turn': 0, 'pose': 'cycle', 'seat': 0.86}])
def exercise_bike(tint='#2f3437', accent='#708f8d'):
    m = Mesh()
    for y, w in ((-0.52, 0.50), (0.50, 0.46)):
        m += pipe([(-w / 2, y, 0.03), (w / 2, y, 0.03)], 0.028, 0, 9).mat('steel_dark')
    m += bar([(0, -0.52, 0.05), (0, 0.50, 0.05)], 0.07, 0.05).mat('paint_worn', tint)
    m += cyl(0.25, 0.05, 32, 0.012).ry(90).at(-0.025, -0.28, 0.33).mat('paint_worn', accent).worn(0.6) + cyl(0.19, 0.054, 28, 0.004).ry(90).at(-0.027, -0.28, 0.33).mat('steel_dark')
    m += bar([(0, -0.30, 0.10), (0, -0.40, 0.95)], 0.06, 0.05).mat('paint_worn', tint) + bar([(0, 0.02, 0.08), (0, 0.20, 0.80)], 0.055, 0.05).mat('paint_worn', tint)
    m += bar([(0, 0.0, 0.32), (0, -0.28, 0.36)], 0.09, 0.10, 0, 0.02).mat('paint_worn', tint)
    m += grid(lambda u, v: ((u - 0.5) * (0.07 + 0.17 * v**1.6), -0.02 + 0.25 * v + 0.07, 0.855 + 0.02 * np.cos((u - 0.5) * 3) - 0.02 * (1 - v) ** 3), 8, 8, thick=0.035).mat('leather', '#1f2224')
    m += pipe([(-0.23, -0.52, 1.08), (-0.23, -0.40, 1.05), (0, -0.40, 1.0), (0.23, -0.40, 1.05), (0.23, -0.52, 1.08)], 0.016, 0.05, 8).mat('rubber_flat')
    m += screen('gym', 0.18, 0.1125, 1.4).rz(180).rx(25).at(0, -0.44, 1.08)
    for s in (-1, 1):
        m += bar([(s * 0.06, 0.01, 0.34), (s * 0.075, 0.01 + s * 0.12, 0.34 - s * 0.10)], 0.018, 0.03).mat('steel') + box(0.09, 0.10, 0.022, 0.006).at(s * 0.13, 0.01 + s * 0.12, 0.33 - s * 0.10).mat('plastic', '#1f2224')
    m += cyl(0.045, 0.16, 14, 0.004).ry(90).at(-0.08, 0.01, 0.34).mat('steel')
    return m


@prop('bench_press', solid='box', spots=[{'x': 0.0, 'y': 0.0, 'z': 0.46, 'turn': 180, 'pose': 'lie'}])
def bench_press(plates=3, tint='#2f3437', pad='#5c4035'):
    """Head end at +Y under the bar."""
    m = cushion(0.30, 1.22, 0.07, 0.25, 9, 0.05).at(0, -0.05, 0.40).mat('leather', pad)
    m += bar([(0, -0.60, 0.38), (0, 0.55, 0.38)], 0.08, 0.05).mat('paint_worn', tint)
    m += bar([(0, -0.56, 0.36), (0, -0.56, 0.03)], 0.06, 0.06).mat('paint_worn', tint) + bar([(-0.25, -0.56, 0.03), (0.25, -0.56, 0.03)], 0.06, 0.05).mat('paint_worn', tint)
    for s in (-1, 1):
        m += bar([(s * 0.48, 0.55, 0.0), (s * 0.48, 0.55, 1.08)], 0.06, 0.06).mat('paint_worn', tint).worn(1) + bar([(s * 0.48, 0.20, 0.03), (s * 0.48, 0.78, 0.03)], 0.06, 0.05).mat('paint_worn', tint)
        m += bar([(s * 0.48, 0.52, 1.0), (s * 0.48, 0.44, 1.0), (s * 0.48, 0.42, 1.06)], 0.045, 0.012).mat('steel')
    m += bar([(-0.48, 0.55, 0.34), (0.48, 0.55, 0.34)], 0.06, 0.05).mat('paint_worn', tint)
    m += pipe([(-1.0, 0.47, 1.03), (1.0, 0.47, 1.03)], 0.014, 0, 10).mat('steel')
    for s in (-1, 1):
        x = 0.62
        for i in range(int(plates)):
            r = (0.21, 0.21, 0.15, 0.11)[min(i, 3)]
            m += lathe([(0.02, 0), (r * 0.80, 0), (r * 0.84, 0.006), (r, 0.006), (r, 0.034), (r * 0.84, 0.034), (r * 0.80, 0.040), (0.02, 0.040)], 26, 35).ry(90 * s).at(s * x, 0.47, 1.03).mat('rubber_flat' if i else 'paint_worn', None if i else '#5c4035')
            x += 0.045
        m += cyl(0.026, 0.04, 12, 0.004).ry(90 * s).at(s * x, 0.47, 1.03).mat('steel')
    return m


@prop('dumbbells', solid='box')
def dumbbells(w=1.6, seed=1):
    """A two-tier rack of dumbbells."""
    m = Mesh()
    for s in (-1, 1):
        m += cheek([(-0.28, 0), (0.24, 0), (0.24, 0.04), (0.10, 0.06), (0.20, 0.86), (0.12, 0.86), (-0.20, 0.06), (-0.28, 0.04)], 0.05, 0.005).mat('paint_worn', '#2f3437').worn(1).at(s * (w / 2 - 0.03), 0, 0)
    for z, y, r0 in ((0.34, -0.08, 0.075), (0.74, 0.06, 0.055)):
        q = slab(-w / 2, -0.13, 0, w / 2, -0.10, 0.03, 0.003).mat('paint_worn', '#2f3437') + slab(-w / 2, 0.08, 0, w / 2, 0.11, 0.03, 0.003).mat('paint_worn', '#2f3437')
        n = int(w / 0.20)
        for i in range(n):
            r = r0 * (0.75 + 0.4 * i / n)
            x = -w / 2 + w * (i + 0.5) / n
            q += cyl(0.014, 0.24, 8, 0).rx(90).at(x, 0.11, r + 0.03).mat('steel')
            for s in (-1, 1):
                q += cyl(r, 0.055, 6 if i % 2 else 14, 0.010).rx(90).at(x, s * 0.09 + 0.0275, r + 0.03).mat('rubber_flat')
        m += q.rx(14).at(0, y, z)
    return m


@prop('punchbag', solid=[[-0.2, -0.2, 0.4, 0.2, 0.2, 1.9]], spots=[{'x': 0.0, 'y': -0.62, 'turn': 180, 'pose': 'stretch'}])
def punchbag(tint='#4a382c', ceil=2.8):
    m = lathe([(0, 0), (0.14, 0), (0.165, 0.03), (0.17, 0.4), (0.165, 0.9), (0.155, 1.10), (0.13, 1.13), (0, 1.13)], 22, 45).at(0, 0, 0.72).mat('leather', tint)
    for z in (0.85, 1.15, 1.70):
        m += lathe([(0.171, 0), (0.174, 0.004), (0.174, 0.05), (0.171, 0.054)], 22).at(0, 0, z).mat('canvas', '#c4beaf')
    for i in range(4):
        a = math.radians(45 + 90 * i)
        m += pipe([(0.14 * math.cos(a), 0.14 * math.sin(a), 1.83), (0, 0, 2.10)], 0.005, 0, 5).mat('steel')
    m += pipe([(0, 0, 2.08), (0, 0, ceil)], 0.008, 0, 6).mat('steel') + cyl(0.06, 0.02, 12).at(0, 0, ceil - 0.02).mat('steel_dark')
    return m


@prop('mat', solid=None)
def mat_(w=1.8, d=0.65, tint='#5f7a7a', rolled=0):
    if rolled:
        r = 0.075
        m = lathe([(0, 0), (r, 0), (r, d), (0, d)], 18, 40).ry(90).at(-d / 2, 0, r).mat('foam', tint)
        return m
    return cushion(w, d, 0.018, 0.15, 6, 0.0).mat('foam', tint)


@prop('kettlebells', solid=None)
def kettlebells(n=3):
    m = Mesh()
    for i in range(int(n)):
        r = 0.075 + 0.018 * i
        q = stack([(0, r * 0.7, r * 0.7), (r * 0.25, r * 0.95, r * 0.95), (r, r, r), (r * 1.6, r * 0.75, r * 0.75), (r * 1.85, r * 0.3, r * 0.3)], 16).mat('paint_worn', ['#697986', '#5c4035', '#2f3437'][i % 3]).worn(0.8)
        q += pipe([(-r * 0.6, 0, r * 1.5), (-r * 0.75, 0, r * 2.5), (r * 0.75, 0, r * 2.5), (r * 0.6, 0, r * 1.5)], 0.015, 0.04, 8).mat('steel_dark')
        m += q.at(i * 0.27, 0, 0)
    return m


@prop('gym_ball', solid='box')
def gym_ball(r=0.32, tint='#778b99'):
    return sphere(r, 24).scale(1, 1, 0.94).at(0, 0, r * 0.94).mat('rubber', tint)


@prop('rower', solid='box', spots=[{'x': 0.0, 'y': 0.25, 'turn': 0, 'pose': 'sit', 'seat': 0.36}])
def rower(tint='#2f3437', accent='#b29f68'):
    m = bar([(0, -0.95, 0.22), (0, 1.0, 0.30)], 0.06, 0.09).mat('steel')
    m += cyl(0.27, 0.13, 28, 0.02).ry(90).at(-0.065, -0.92, 0.36).mat('perf', '#50585c') + cyl(0.10, 0.14, 18, 0.01).ry(90).at(-0.07, -0.92, 0.36).mat('plastic', accent)
    for y, w in ((-0.95, 0.55), (0.95, 0.42)):
        m += pipe([(-w / 2, y, 0.02), (0, y, 0.10), (w / 2, y, 0.02)], 0.022, 0.05, 8).mat('steel_dark')
    m += cushion(0.30, 0.24, 0.05, 0.4, 7, 0.2).at(0, 0.32, 0.33).mat('leather', '#1f2224') + box(0.12, 0.22, 0.05, 0.01).at(0, 0.32, 0.28).mat('plastic', tint)
    for s in (-1, 1):
        m += slab(-0.055, 0, -0.14, 0.055, 0.02, 0.14, 0.006).rx(38).at(s * 0.13, -0.42, 0.34).mat('plastic', tint)
    m += pipe([(-0.20, -0.55, 0.42), (0.20, -0.55, 0.42)], 0.015, 0, 8).mat('rubber_flat') + bar([(0, -0.80, 0.55), (0, -0.66, 0.82)], 0.03, 0.03).mat('steel_dark')
    m += screen('gym', 0.17, 0.106, 1.3).rz(180).rx(20).at(0, -0.66, 0.80)
    return m


@prop('foosball', lit='atlas', density=22, solid='box', spots=[{'x': 0.0, 'y': -0.65, 'turn': 180, 'pose': 'work'}, {'x': 0.0, 'y': 0.65, 'turn': 0, 'pose': 'work'}])
def foosball(wood='#8a5f42'):
    """Table football, made in the workshop, players painted by hand."""
    L, W = 1.36, 0.74
    m = slab(-L / 2, -W / 2, 0.60, L / 2, W / 2, 0.64, 0.004).mat('wood', wood)
    m += slab(-L / 2 + 0.05, -W / 2 + 0.03, 0.70, L / 2 - 0.05, W / 2 - 0.03, 0.735, 0).mat('laminate', '#657a69')
    for s in (-1, 1):
        m += slab(-L / 2, s * (W / 2 - 0.015) - 0.015, 0.60, L / 2, s * (W / 2 - 0.015) + 0.015, 0.90, 0.005).mat('wood', wood)
        m += slab(s * (L / 2 - 0.02) - 0.02, -W / 2, 0.60, s * (L / 2 - 0.02) + 0.02, W / 2, 0.90, 0.005).mat('wood', wood)
        m += slab(s * (L / 2 - 0.042) - 0.004, -0.10, 0.735, s * (L / 2 - 0.042) + 0.004, 0.10, 0.82, 0).mat('plastic', '#141516')
        for y in (-W / 2 + 0.06, W / 2 - 0.06):
            m += slab(s * (L / 2 - 0.08) - 0.04, y - 0.04, 0, s * (L / 2 - 0.08) + 0.04, y + 0.04, 0.60, 0.006).mat('wood', wood)
    for x in (0.0,):
        m += slab(x - 0.004, -W / 2 + 0.03, 0.7355, x + 0.004, W / 2 - 0.03, 0.7365, 0).mat('paint', '#d0d0ca').thin()
    m += torus(0.09, 0.004, 26, 4).scale(1, 1, 0.3).at(0, 0, 0.736).mat('paint', '#d0d0ca').thin()
    g = rng(3)
    for i in range(8):
        x = -L / 2 + 0.13 + i * (L - 0.26) / 7
        team = i in (0, 1, 3, 5)
        side = -1 if team else 1
        m += pipe([(x, -W / 2 - (0.20 if side < 0 else 0.06), 0.84), (x, W / 2 + (0.20 if side > 0 else 0.06), 0.84)], 0.008, 0, 7).mat('steel')
        m += cyl(0.017, 0.11, 10, 0.004).rx(90).at(x, side * (W / 2 + 0.20) + (0.0 if side < 0 else 0.11) - (0 if side < 0 else 0.0), 0.84).mat('rubber_flat')
        k = (1, 2, 3, 5, 5, 3, 2, 1)[i]
        a = g.uniform(-30, 30)
        for j in range(k):
            y = (j - (k - 1) / 2) * 0.115 + g.uniform(-0.01, 0.01)
            q = slab(-0.007, -0.014, -0.075, 0.007, 0.014, 0.02, 0.003).mat('plastic', '#5c4035' if team else '#697986') + sphere(0.012, 8).at(0, 0, 0.032).mat('plastic', '#b29476')
            m += q.ry(a).at(x, y, 0.84)
    m += sphere(0.017, 10).at(0.12, 0.05, 0.753).mat('plastic', '#d0d0ca')
    return m


@prop('arcade', lit='atlas', density=22, solid='box', spots=[{'x': 0.0, 'y': -0.62, 'turn': 180, 'pose': 'work'}])
def arcade(tint='#464b5a', accent='#b28768'):
    """Somebody carried this aboard in pieces eleven years ago."""
    side = [(-0.32, 0), (0.36, 0), (0.36, 1.78), (-0.10, 1.78), (-0.14, 1.60), (-0.02, 1.50), (-0.10, 1.05), (-0.34, 0.95), (-0.34, 0.84), (-0.28, 0.78)]
    m = Mesh()
    for s in (-1, 1):
        m += cheek(side, 0.024, 0.004).mat('laminate', tint).at(s * 0.31, 0, 0)
        m += decal('poster:arcade', h=0.9).rz(90 * s).at(s * 0.3235, 0.06, 0.30)
    w = 0.60
    m += slab(-w / 2, -0.27, 0.05, w / 2, -0.25, 0.80, 0.003).mat('laminate', '#1d2022') + slab(-w / 2, 0.33, 0.05, w / 2, 0.35, 1.76, 0).mat('laminate', '#1d2022')
    q = slab(-w / 2, -0.25, 0, w / 2, 0, 0.02, 0.003).mat('laminate', '#1d2022')
    for s in (-1, 1):
        q += cyl(0.006, 0.05, 8, 0).at(s * 0.15 - 0.05, -0.13, 0.02).mat('steel') + sphere(0.017, 10).at(s * 0.15 - 0.05, -0.13, 0.078).mat('plastic', '#5c4035')
        for i in range(3):
            q += cyl(0.013, 0.010, 12, 0.003).at(s * 0.15 + 0.02 + 0.035 * i, -0.13 + 0.012 * (i % 2), 0.02).mat('plastic', [accent, '#708f8d', '#b29e68'][i])
    m += q.rx(-14).at(0, -0.09, 1.02 - 0.05)
    m += slab(-w / 2, 0, 0, w / 2, 0.02, 0.48, 0).rx(-10).at(0, -0.075, 1.055).mat('plastic', '#0f1011')
    m += display('arcade', 0.50, 0.40, 1.9).rx(-10).at(0, -0.083, 1.085)
    m += slab(-w / 2, -0.14, 1.60, w / 2, -0.11, 1.76, 0.003).mat('plastic', '#17191b') + display('marquee', w - 0.03, 0.135, 2.2).at(0, -0.1415, 1.612)
    m += slab(-w / 2, -0.13, 1.76, w / 2, 0.35, 1.78, 0.003).mat('laminate', tint)
    m += slab(-0.10, -0.275, 0.35, 0.10, -0.268, 0.62, 0.003).mat('steel_dark')
    for s in (-1, 1):
        m += slab(s * 0.045 - 0.02, -0.279, 0.50, s * 0.045 + 0.02, -0.274, 0.55, 0.001).glow(accent, 1.8, 'always')
    return m, {'lamps': [lamp((0, -0.13, 1.28), (0.22, 0, 0), (0, 0, 0.17), '#8fb0ff', 1.6, way='front'), lamp((0, -0.155, 1.68), (0.27, 0, 0), (0, 0, 0.06), '#ffb27a', 2.6, way='front')]}


@prop('dartboard', solid=None, spots=[{'x': 0.0, 'y': -2.2, 'z': -1.45, 'turn': 180, 'pose': 'stand'}])
def dartboard():
    """In its cabinet with chalk scores. Put it at z = 1.45."""
    m = slab(-0.27, -0.05, 0, 0.27, 0, 0.55, 0.006).mat('wood', '#7a573b') + slab(-0.25, -0.052, 0.02, 0.25, -0.045, 0.53, 0).mat('foam', '#2a2d30')
    for s in (-1, 1):
        q = slab(0, -0.02, 0, 0.27, 0, 0.55, 0.005).mat('wood', '#7a573b') + slab(0.02, -0.0225, 0.03, 0.25, -0.019, 0.52, 0).mat('paint', '#29302e')
        for i in range(7):
            q += slab(0.05, -0.0232, 0.46 - 0.055 * i, 0.05 + 0.06 + 0.02 * (i * 7 % 3), -0.022, 0.468 - 0.055 * i, 0).mat('paint', '#cdcdc7').thin() + slab(0.16, -0.0232, 0.46 - 0.055 * i, 0.21, -0.022, 0.468 - 0.055 * i, 0).mat('paint', '#cdcdc7').thin()
        if s < 0:
            q.mirror()
        m += q.rz(s * -20).at(s * 0.27, -0.045, 0)
    c = (0, -0.075, 0.275)
    m += cyl(0.225, 0.03, 40, 0.004).rx(90).at(c[0], -0.047, c[2]).mat('rubber_flat')
    cols = ['#1f2123', '#b2ab95']
    for i in range(20):
        a0, a1 = math.radians(18 * i - 9), math.radians(18 * i + 9)
        for r0, r1, k in ((0.012, 0.100, 0), (0.100, 0.107, 1), (0.107, 0.162, 0), (0.162, 0.170, 1)):
            pts = [(r0 * math.sin(a), r0 * math.cos(a)) for a in (a0, a1)] + [(r1 * math.sin(a), r1 * math.cos(a)) for a in (a1, a0)]
            p = np.array([[x, -0.0779, z + c[2]] for x, z in pts])
            q = Mesh(p, np.tile([0, -1.0, 0], (4, 1)), p[:, [0, 2]], np.array([[0, 2, 1], [0, 3, 2]])[:, ::-1])
            m += q.mat('foam', (['#5c4035', '#657a6c'][i % 2]) if k else cols[i % 2])
    m += cyl(0.012, 0.002, 12, 0).rx(90).at(0, -0.0770, c[2]).mat('foam', '#5c4035')
    for x, z, k in ((0.03, 0.31, 0), (-0.04, 0.27, 0), (0.09, 0.36, 1)):
        q = cyl(0.003, 0.06, 6, 0).rx(90).mat('brass') + cyl(0.002, 0.06, 5, 0).rx(90).at(0, -0.06, 0).mat('plastic', '#25282a')
        for f in range(4):
            q += slab(0, -0.135, 0.0, 0.0006, -0.105, 0.016, 0).ry(90 * f).mat('plastic', ['#5c4035', '#697986'][k])
        m += q.at(x, -0.078, z)
    return m


@prop('memorial', solid=None, lit='atlas', density=24)
def memorial(w=2.0, names=24):
    """The ones who didn't come home: a plate of the old hull with a brass strip for each of them, and what
    their friends have hung there since: photographs, tags on a chain, a ribbon."""
    g = rng(7)
    h = 1.15
    m = slab(-w / 2, -0.022, 0, w / 2, 0, h, 0.004).mat('hull', '#3a4245').worn(0.9)
    for z0, z1 in ((-0.012, 0.030), (h - 0.030, h + 0.012)):
        m += slab(-w / 2 - 0.02, -0.034, z0, w / 2 + 0.02, 0, z1, 0.004).mat('paint_worn', '#565f61').worn(1.0)
    for x in (-w / 2, w / 2):
        m += slab(x - 0.021, -0.034, -0.012, x + 0.021, 0, h + 0.012, 0.004).mat('paint_worn', '#565f61').worn(1.0)
    n = round(w / 0.16)
    m += rivets([(-w / 2 + w * i / n, z) for i in range(n + 1) for z in (0.009, h - 0.009)] + [(x, h * i / 7) for i in range(1, 7) for x in (-w / 2, w / 2)], 0.009, 0.006, '#9a9d9c', 'steel').at(0, -0.034, 0)
    m += decal('sign:memorial', h=0.10).at(0, -0.0232, h - 0.17)
    cols = 6
    for i in range(int(names)):
        x = -w / 2 + 0.02 + (w - 0.04) * (i % cols + 0.5) / cols
        z = h - 0.32 - (i // cols) * 0.145
        m += slab(x - 0.125, -0.027, z, x + 0.125, -0.020, z + 0.050, 0.002).mat('brass').worn(0.6)
        q = decal(f'plate:{i % 12 + 1}', h=0.046)
        if len(q.p):
            m += q.at(x, -0.0280, z + 0.002)
        k = g.random()
        if k < 0.40:
            d = decal(f'photo:{int(g.integers(17, 41))}', w=0.068)
            if len(d.p):
                m += d.ry(g.uniform(-5, 5)).at(x + g.uniform(-0.06, 0.06), -0.0300, z + 0.030)
        elif k < 0.72:  # tags on a chain, over the end of the plate
            q = x + g.choice([-1, 1]) * 0.09
            m += wire([(q - 0.012, -0.030, z + 0.05), (q - 0.010, -0.034, z - 0.02), (q, -0.034, z - 0.075), (q + 0.010, -0.034, z - 0.02), (q + 0.012, -0.030, z + 0.05)], 0.0013).mat('steel')
            for s in (-1, 1):
                m += slab(-0.012, -0.001, -0.042, 0.012, 0.001, 0, 0.0008).mat('steel').ry(s * 9).at(q + s * 0.004, -0.0355 - 0.0015 * s, z - 0.074)
    return m


@prop('aquarium', lit='atlas', density=20, solid='box')
def aquarium(w=1.0):
    """A tank of real plants and one very old fish."""
    m = slab(-w / 2, -0.20, 0, w / 2, 0.20, 0.70, 0.006).mat('wood', '#7a573b')
    m += front(w / 2 - 0.01, 0.62, '#7a573b', 'wood', handle='right').at(-w / 2 + 0.005, -0.20, 0.04) + front(w / 2 - 0.01, 0.62, '#7a573b', 'wood', handle='left').at(0.005, -0.20, 0.04)
    z0, z1 = 0.72, 1.16
    m += slab(-w / 2, -0.20, 0.70, w / 2, 0.20, z0, 0.003).mat('steel_dark') + slab(-w / 2, -0.20, z1, w / 2, 0.20, z1 + 0.06, 0.006).mat('steel_dark')
    m += grid(lambda u, v: ((u - 0.5) * (w - 0.03), (v - 0.5) * 0.36, z0 + 0.03 + 0.015 * np.sin(u * 9) + 0.02 * v), 12, 6).mat('cardboard', '#b29d78')
    m += slab(-w / 2 + 0.01, 0.185, z0, w / 2 - 0.01, 0.19, z1, 0).mat('paint', '#425155')
    g = rng(5)
    for i in range(16):
        x, y, hh = g.uniform(-0.45, 0.45) * w, g.uniform(-0.05, 0.15), g.uniform(0.10, 0.34)
        m += grid(lambda u, v: (x + (u - 0.5) * 0.02 * (1 - v * 0.7) + 0.02 * np.sin(v * 6 + i), y + 0.01 * np.cos(v * 5 + i), z0 + 0.03 + hh * v), 1, 5).mat('leather', ['#748a72', '#949a75', '#5c4035'][int(g.integers(3))])
    for x, r in ((-0.2, 0.06), (0.22, 0.085)):
        m += wobble(sphere(r, 12), int(r * 100), 0.01, 20).at(x * w, 0.05, z0 + 0.04).mat('tile', '#5a5f5c')
    fish = loft([np.c_[np.full(8, x), oval(0.012 * k, 0.024 * k, 8)[:, :2]] for x, k in ((-0.045, 0.15), (-0.03, 0.8), (0.0, 1.0), (0.03, 0.5), (0.05, 0.1))], True).mat('leather', '#b28768')
    m += fish.rz(20).at(0.08 * w, -0.05, z0 + 0.26)
    m += sheet(w, z1 - z0).at(0, -0.20, z0).mat('glass', '#7d9699')
    m += slab(-w / 2 + 0.05, -0.05, z1 - 0.004, w / 2 - 0.05, 0.02, z1 - 0.001, 0).glow('#d9f2ff', 5, 'always')
    return m, {'lamps': [lamp((0, -0.02, z1 - 0.01), (w / 2 - 0.05, 0, 0), (0, 0.035, 0), '#cfeeff', 11, way='down')]}


@prop('jukebox', solid='box', lit='vertex')
def record_player(wood='#7a573b'):
    """A turntable on a cabinet of records."""
    m = slab(-0.45, -0.22, 0.12, 0.45, 0.22, 0.66, 0.006).mat('wood', wood)
    for x in (-0.38, 0.38):
        for y in (-0.16, 0.16):
            m += cyl(0.016, 0.12, 10, 0, 0.012).at(x, y, 0).mat('wood', wood)
    m += slab(-0.42, -0.222, 0.15, 0.42, -0.10, 0.63, 0).mat('plastic', '#141210')
    g = rng(2)
    x = -0.41
    while x < 0.40:
        t = g.uniform(0.004, 0.012)
        m += slab(x, -0.228, 0.155, x + t, -0.12, 0.155 + g.uniform(0.305, 0.318), 0).mat('paper', ['#5c4035', '#b2a068', '#697986', '#cdc6b6', '#3a2f2a', '#657a68'][int(g.integers(6))])
        x += t + 0.001
    m += box(0.44, 0.35, 0.07, 0.01).at(-0.12, 0, 0.66).mat('wood', '#4a3024')
    m += cyl(0.150, 0.010, 36, 0.002).at(-0.17, 0.0, 0.732).mat('plastic', '#101112') + cyl(0.05, 0.0012, 24, 0).at(-0.17, 0.0, 0.742).mat('paper', '#5c4035')
    for k in range(6):
        m += torus(0.06 + 0.014 * k, 0.0008, 32, 3).at(-0.17, 0, 0.7425).mat('steel_dark').thin()
    m += pipe([(0.04, 0.12, 0.74), (0.04, 0.12, 0.765), (0.02, -0.04, 0.762), (-0.05, -0.08, 0.752)], 0.004, 0.02, 6).mat('steel')
    m += box(0.20, 0.17, 0.30, 0.008).at(0.32, 0.02, 0.66).mat('wood', wood) + slab(0.235, -0.068, 0.675, 0.405, -0.063, 0.945, 0).mat('wool', '#3a3530')
    return m


@prop('shrine', solid=None)
def shrine(seed=1):
    """A steel shelf for whoever you pray to, or miss: two candles, a photograph, a cap. Put it at z = 1.2."""
    from props.clutter import cap, candles

    m = slab(-0.34, -0.20, 0, 0.34, 0, 0.006, 0.002).mat('paint_worn', '#4d5658').worn(1.0)
    m += slab(-0.34, -0.203, 0, 0.34, -0.197, 0.030, 0.002).mat('paint_worn', '#4d5658').worn(1.0)
    for x in (-0.28, 0.28):
        m += bar([(x, -0.17, -0.002), (x, -0.008, -0.13), (x, -0.004, 0.0)], 0.02, 0.005).mat('steel_dark')
    q, extra = candles(2, seed)
    m += q.at(0.20, -0.10, 0.006)
    for l in extra['lamps']:
        l.c = l.c + [0.20, -0.10, 0.006]
    d = decal('photo:3', w=0.115)
    m += slab(-0.075, -0.070, 0.006, 0.065, -0.062, 0.18, 0.002).rx(-8).mat('steel_dark')
    if len(d.p):
        m += d.rx(-8).at(-0.005, -0.076, 0.016)
    q = cap()
    m += (q[0] if isinstance(q, tuple) else q).rz(24).at(-0.21, -0.10, 0.006)
    return m, extra


@prop('kids_drawing', solid=None)
def kids_drawing(n=1, w=0.22):
    m = decal(f'drawing:{int(n)}', w=w)
    return m.at(0, -0.002, 0) if len(m.p) else slab(-w / 2, -0.001, 0, w / 2, 0, w * 0.7, 0).mat('paper', '#cfcdc2')
