"""The things people leave about: tableware, papers, bags, boots, games, tools, cleaning gear."""
import math

import numpy as np

from kit.graphics import decal, display, flat_decal
from kit.mesh import Mesh, bar, box, circle, cyl, extrude, lathe, pipe, plane, rrect, slab, sphere, sweep, torus
from kit.parts import CLOTHES, CRATES, bar_handle, boots, bottle, carton, coil, crate, crt, folded, grid, keyboard, loft, monitor, oval, over_rail, pile, rng, stack, wobble
from kit.scene import lamp, prop


def glaze(m, tint):
    m.mat('tile', tint)
    m.uv = m.uv * 0.001 + 0.31
    return m


def plate(r=0.115, tint='#c9cac0'):
    return glaze(lathe([(0, 0), (r * 0.6, 0), (r * 0.72, 0.004), (r, 0.018), (r, 0.021), (r * 0.70, 0.008), (0, 0.006)], 22, 60), tint)


def bowl(r=0.07, h=0.05, tint='#c9cac0'):
    return glaze(lathe([(0, 0), (r * 0.5, 0), (r * 0.55, 0.005), (r * 0.9, h * 0.6), (r, h), (r * 0.96, h), (r * 0.84, h * 0.6), (r * 0.5, 0.009), (0, 0.009)], 20, 60), tint)


def fork(kind='fork'):
    m = bar([(0, -0.09, 0.004), (0, 0.0, 0.007), (0, 0.045, 0.004)], 0.012 if kind == 'knife' else 0.009, 0.0016, 0.02, 0.0004)
    if kind == 'fork':
        for x in (-0.007, 0, 0.007):
            m += bar([(x, 0.045, 0.004), (x, 0.095, 0.008)], 0.0035, 0.0014, 0, 0.0003)
        m += slab(-0.010, 0.040, 0.0035, 0.010, 0.052, 0.0052, 0)
    elif kind == 'knife':
        m += slab(-0.007, 0.03, 0.0035, 0.007, 0.105, 0.0050, 0)
    else:
        m += lathe([(0, 0.0), (0.012, 0.002), (0.018, 0.006), (0.017, 0.006), (0, 0.003)], 12).scale(1, 1.35, 1).at(0, 0.07, 0.002)
    return m.mat('steel')


FOOD = {'stew': ('#6b3d1e', '#c2703a', '#697042'), 'rice': ('#d9d0b8', '#b98a3e', '#737a45'), 'curry': ('#b8772a', '#d9d0b8', '#646b38'), 'pasta': ('#d6b05a', '#a8371f', '#646b3d')}


def food(kind='stew', r=0.075, seed=1):
    g = rng(seed)
    a, b, c = FOOD[kind]
    m = wobble(lathe([(0, 0.018), (r * 0.5, 0.016), (r * 0.9, 0.007), (r, 0.0)][::-1], 16, 80), seed, 0.002, 60).mat('leather', a)
    for _ in range(9):
        t, q = g.uniform(0, 6.28), g.uniform(0, r * 0.75)
        m += box(g.uniform(0.012, 0.022), 0.012, 0.009, 0.004).rz(g.uniform(0, 90)).at(q * math.cos(t), q * math.sin(t), 0.010).mat('leather', b if g.random() < 0.6 else c)
    return m


@prop('meal', solid=None)
def meal(kind='stew', seed=1, eaten=0.3, tray='#8f9696'):
    """Somebody's dinner on a tray (`tray=''`: straight on the table); the eater sits at -Y."""
    g = rng(seed)
    m = Mesh()
    if tray:
        m += extrude(rrect(0.42, 0.30, 0.03, 4), 0.006, 0.002).mat('steel', tray)
        m += sweep([(x, y, 0.010) for x, y in rrect(0.41, 0.29, 0.03, 4)] + [(0.205, 0.115, 0.010)], circle(0.005, 5), caps=False, angle=100).mat('steel', tray)
    m += plate().at(-0.05, 0.0, 0.006)
    if g.random() > eaten * 0.3:
        m += food(kind, 0.075 * (1 - 0.5 * eaten), seed).at(-0.05, 0.0, 0.014)
    m += bowl(0.055, 0.04, '#b9bdb4').at(0.135, 0.075, 0.006)
    m += lathe([(0, 0), (0.044, 0)], 14).at(0.135, 0.075, 0.034).mat('leather', '#737a45')
    m += fork('fork').rz(g.uniform(-12, 12)).at(0.10 if eaten > 0.2 else -0.18, -0.04, 0.006)
    m += fork('knife').rz(g.uniform(-9, 9)).at(0.13, -0.05, 0.006)
    m += box(0.09, 0.09, 0.006, 0.002).rz(g.uniform(-20, 20)).at(0.155, -0.02, 0.006).mat('paper', '#ece7d8') if g.random() < 0.6 else Mesh()
    if g.random() < 0.7:
        m += wobble(sphere(0.042, 12).scale(1.25, 0.95, 0.62), seed, 0.0025, 45).rz(30).at(-0.165, 0.09, 0.030).mat('leather', '#d9a45c')
    return m


@prop('dishes', solid=None)
def dishes(seed=1, n=3):
    """Used plates and bowls stacked up."""
    g = rng(seed)
    m = Mesh()
    z = 0
    for _ in range(int(n)):
        m += plate(0.115).at(g.uniform(-0.005, 0.005), g.uniform(-0.005, 0.005), z)
        z += 0.012
    m += bowl(0.065, 0.045).at(0.0, 0.0, z)
    m += fork('spoon').rx(14).rz(g.uniform(0, 360)).at(0.02, 0, z + 0.03)
    return m


@prop('glass_tumbler', solid=None)
def glass_tumbler(full=1):
    m = lathe([(0, 0.0), (0.030, 0), (0.035, 0.10), (0.033, 0.10), (0.028, 0.008), (0, 0.008)], 16, 60).mat('glass', '#dfeef0')
    if full:
        m += lathe([(0, 0.055), (0.0305, 0.055)], 14).mat('leather', '#8a5a1c')
    return m


@prop('condiments', solid=None)
def condiments(seed=1):
    """Sauce, salt, pepper and napkins, corralled in a rack so they don't fly off."""
    m = extrude(rrect(0.24, 0.12, 0.02, 3), 0.008, 0.002).mat('steel')
    m += sweep([(x, y, 0.055) for x, y in rrect(0.235, 0.115, 0.02, 4)] + [(0.1175, 0.0375, 0.055)], circle(0.003, 5), caps=False, angle=100).mat('steel')
    for x in (-0.11, 0.11):
        for y in (-0.045, 0.045):
            m += cyl(0.003, 0.05, 6, 0).at(x, y, 0.005).mat('steel')
    m += bottle(0.17, 0.026, '#4a2a20', '#c9c9c0', neck=0.3).at(-0.08, 0.018, 0.008)
    m += bottle(0.16, 0.024, '#8a7432', '#2b2b2b', neck=0.3).at(-0.03, 0.022, 0.008)
    m += bottle(0.13, 0.020, '#2c1d14', '#3f4a40', neck=0.4).at(-0.055, -0.028, 0.008)
    for x, c in ((0.015, '#e8e4d8'), (0.05, '#3a3d40')):
        m += lathe([(0, 0), (0.017, 0), (0.015, 0.05), (0.012, 0.066), (0, 0.07)], 12, 50).at(x, -0.025, 0.008).mat('steel', c)
    m += slab(0.03, 0.0, 0.008, 0.105, 0.045, 0.085, 0.004).mat('paper', '#ece7d8')
    return m


@prop('papers', solid=None)
def papers(n=5, seed=1):
    """Loose papers on a table."""
    g = rng(seed)
    m = Mesh()
    for i in range(int(n)):
        x, y, a = g.uniform(-0.12, 0.12), g.uniform(-0.09, 0.09), g.uniform(-25, 25)
        d = flat_decal(f'paper:{int(g.integers(1, 25))}', w=0.2)
        m += plane(0.21, 0.297, 2, 2).rz(a).at(x, y, 0.0008 + 0.0011 * i).mat('paper', '#efece0')
        if len(d.p):
            m += d.rz(a).at(x, y, 0.0015 + 0.0011 * i)
    m += cyl(0.004, 0.14, 7, 0.001).rx(90).rz(g.uniform(0, 180)).at(0.05, 0.03, 0.006 + 0.0011 * n).mat('plastic', ['#1d1f21', '#2f3a46', '#3a3d34'][int(g.integers(3))])
    return m


@prop('clipboard', solid=None)
def clipboard(seed=1):
    m = extrude(rrect(0.23, 0.32, 0.01, 2), 0.004, 0.001).mat('leather', '#4a3a2a')
    m += plane(0.21, 0.29).at(0, -0.008, 0.0048).mat('paper', '#efece0') + flat_decal(f'paper:{int(seed)}', w=0.20).at(0, -0.008, 0.0056)
    m += slab(-0.05, 0.13, 0.004, 0.05, 0.158, 0.014, 0.003).mat('steel')
    return m


@prop('tablet', solid=None)
def tablet(pic='status', strength=0.9):
    """A field slate: a small tube in a cast case with a handle."""
    m = extrude(rrect(0.28, 0.19, 0.020, 3), 0.030, 0.006, holes=[rrect(0.205, 0.130, 0.014, 3)]).mat('paint_worn', '#3d4446').worn(1.0)
    m += slab(-0.12, -0.08, 0.002, 0.12, 0.08, 0.012, 0).mat('steel_dark')
    m += display(pic, 0.209, 0.134, strength, bulge=0.004).rx(-90).at(0, -0.067, 0.018)
    m += pipe([(-0.06, 0.092, 0.015), (-0.06, 0.122, 0.015), (0.06, 0.122, 0.015), (0.06, 0.092, 0.015)], 0.006, 0.015, 6).mat('steel')
    return m


@prop('laptop', solid=None)
def laptop(pic='mail', tint='#454d4a'):
    """A field terminal in a cast case, open: small tube, deep keys. You sit at -Y."""
    m = slab(-0.18, -0.13, 0, 0.18, 0.12, 0.050, 0.010).mat('paint_worn', tint).worn(1.0)
    m += keyboard(0.30, 0.115, '#23282a', '#5a5e5a').at(-0.01, -0.03, 0.050)
    m += crt(pic, 0.35, 0.24, 1.2, tint, 0.055).rx(-12).at(0, 0.080, 0.050)
    for s in (-1, 1):
        m += slab(s * 0.184 - 0.006, -0.05, 0.012, s * 0.184 + 0.006, 0.05, 0.038, 0.003).mat('steel')
    return m


@prop('monitor', solid=None)
def monitor_prop(w=0.55, pic='status', strength=1.3, tint='#17191b'):
    return monitor(w, pic, strength, True, tint)


@prop('keyboard', solid=None)
def keyboard_prop():
    m = keyboard(0.42, 0.13)
    m += stack([(0, 0.030, 0.050, 0, 0, 3), (0.018, 0.029, 0.048, 0, 0, 3), (0.032, 0.018, 0.032, 0, 0, 2.5)], 14).at(0.29, 0, 0).mat('plastic', '#25282a')
    return m


@prop('books', solid=None)
def books_prop(n=4, seed=1):
    return pile(int(n), int(seed), 0.2, 0.14)


@prop('book_open', solid=None)
def book_open(tint='#333a36'):
    m = Mesh()
    for s in (-1, 1):
        q = grid(lambda u, v: (s * u * 0.15, (v - 0.5) * 0.21, 0.010 + 0.014 * np.sin(np.pi * np.clip(u * 0.9 + 0.08, 0, 1))), 6, 2, thick=0.006).mat('paper', '#e9e2cf')
        m += q if s > 0 else q
        m += slab(min(0, s * 0.155), -0.11, 0, max(0, s * 0.155), 0.11, 0.004, 0.001).mat('leather', tint)
        for i in range(9):
            m += slab(s * 0.075 - 0.055, 0.075 - i * 0.018, 0.0255, s * 0.075 + 0.055 - (0.03 if i % 4 == 3 else 0), 0.078 - i * 0.018, 0.0257, 0).mat('paint', '#6b6455').thin()
    return m


@prop('cards', solid=None)
def cards(seed=1, hands=4, r=0.34):
    """A card game under way: hands face down, a pot of matchsticks, the deck."""
    g = rng(seed)
    m = Mesh()
    for h in range(int(hands)):
        a = 2 * math.pi * h / hands
        for k in range(4):
            q = extrude(rrect(0.058, 0.088, 0.005, 2), 0.0008, 0).mat('paper', '#2f3f52')
            q += extrude(rrect(0.048, 0.078, 0.004, 2), 0.0004, 0).at(0, 0, 0.0008).mat('paper', '#d9c9a8')
            m += q.at(-0.03 + 0.02 * k, 0, 0.0009 * k).rz(math.degrees(a) + 90 + g.uniform(-10, 10)).at(r * math.cos(a), r * math.sin(a), 0)
    m += box(0.058, 0.088, 0.016, 0.002).rz(12).at(0.04, 0.05, 0).mat('paper', '#2f3f52')
    for i in range(5):
        q = extrude(rrect(0.058, 0.088, 0.005, 2), 0.0008, 0).mat('paper', '#f2eee0')
        q += slab(-0.012, -0.016, 0.0008, 0.012, 0.016, 0.0010, 0).rz(45 if i % 2 else 0).mat('paint', '#b3261e' if i % 2 else '#1d1f21')
        m += q.rz(g.uniform(-8, 8)).at(-0.16 + 0.065 * i - 0.05, -0.06, 0)
    for _ in range(16):
        m += slab(-0.022, -0.0012, 0, 0.022, 0.0012, 0.0024, 0).rz(g.uniform(0, 180)).at(g.normal(0.0, 0.03), g.normal(0.02, 0.02) + 0.10, g.uniform(0, 0.006)).mat('wood', '#e8cfa0')
    return m


@prop('chess', solid=None)
def chess(seed=1):
    """A game of chess, half played. White sits at -Y."""
    g = rng(seed)
    s = 0.044
    m = slab(-s * 4.4, -s * 4.4, 0, s * 4.4, s * 4.4, 0.016, 0.003).mat('wood', '#7a5638')
    for i in range(8):
        for j in range(8):
            m += plane(s, s).at((i - 3.5) * s, (j - 3.5) * s, 0.0164).mat('wood', '#e6cda0' if (i + j) % 2 else '#7a4a30')
    prof = {'p': [(0.014, 0), (0.014, 0.004), (0.007, 0.012), (0.006, 0.022), (0.0085, 0.024), (0.0075, 0.031), (0, 0.035)], 'r': [(0.016, 0), (0.016, 0.005), (0.009, 0.014), (0.009, 0.034), (0.013, 0.038), (0.013, 0.047), (0, 0.044)],
            'b': [(0.016, 0), (0.016, 0.005), (0.007, 0.016), (0.006, 0.036), (0.010, 0.042), (0.008, 0.053), (0, 0.060)], 'k': [(0.018, 0), (0.018, 0.006), (0.008, 0.018), (0.007, 0.046), (0.013, 0.056), (0.012, 0.066), (0.003, 0.068), (0.003, 0.078), (0, 0.078)]}
    placed = [(0, 0, 'r', 0), (6, 0, 'k', 0), (5, 0, 'r', 0), (3, 3, 'p', 0), (4, 3, 'p', 0), (5, 1, 'p', 0), (6, 1, 'p', 0), (7, 2, 'p', 0), (0, 1, 'p', 0), (1, 1, 'p', 0), (2, 3, 'b', 0), (5, 2, 'b', 0),
              (0, 7, 'r', 1), (6, 7, 'k', 1), (4, 7, 'r', 1), (3, 5, 'p', 1), (4, 4, 'p', 1), (5, 6, 'p', 1), (6, 6, 'p', 1), (7, 6, 'p', 1), (0, 6, 'p', 1), (1, 5, 'p', 1), (6, 5, 'b', 1), (2, 5, 'b', 1)]
    for i, j, k, dark in placed:
        m += lathe([(0, 0)] + prof[k], 10, 50).at((i - 3.5) * s, (j - 3.5) * s, 0.0165).mat('wood', '#3a2418' if dark else '#ecd9b0')
    for i in range(5):  # taken
        m += lathe([(0, 0)] + prof['p'], 10, 50).at(s * 5.2 + g.uniform(-0.01, 0.01), -0.1 + 0.03 * i, 0).mat('wood', '#3a2418' if i % 2 else '#ecd9b0')
    return m


@prop('duffel', solid='box')
def duffel(tint='#5a5c47', seed=1, w=0.72):
    m = Mesh()
    rings = []
    for i in range(9):
        f = i / 8
        k = (1 - abs(2 * f - 1) ** 5) ** 0.4 if 0 < f < 1 else 0.35
        q = oval(0.155 * max(k, 0.5), 0.135 * max(k, 0.5), 16, 2.5)
        rings.append(np.stack([np.full(16, (f - 0.5) * w), q[:, 0], 0.137 + q[:, 1]], 1))
    m += wobble(loft(rings, True, 80), seed, 0.008, 9).mat('canvas', tint)
    for s in (-1, 1):
        m += pipe([(s * 0.15, -0.10, 0.22), (s * 0.13, -0.03, 0.33), (0, 0.0, 0.36), (-s * 0.13, 0.03, 0.33), (-s * 0.15, 0.10, 0.22)] if s > 0 else [(0.17, -0.12, 0.20), (0.1, -0.17, 0.24), (-0.1, -0.17, 0.24), (-0.17, -0.12, 0.20)], 0.010, 0.05, 6).mat('canvas', '#3a3d34')
    m += slab(-w * 0.36, -0.004, 0.262, w * 0.36, 0.004, 0.279, 0).mat('steel_dark')
    m += decal('stencil:cns', w=0.2).rx(-12).at(0, -0.166, 0.09)
    return m


@prop('boots', solid=None)
def boots_prop(tint='#1f1d1b', seed=1):
    return boots(tint, 0.24, int(seed))


@prop('folded', solid=None)
def folded_prop(n=4, seed=1, tints=''):
    return folded(0.32, 0.26, n, seed, tints.split('|') if tints else CLOTHES)


@prop('towel_hung', solid=None)
def towel_hung(tint='#a9a894', w=0.45, seed=1, rail=1):
    """A towel over its own short rail. Put it at z = 1.2."""
    m = over_rail(w, 0.52, 0.42, 0.014, seed, tint).at(0, -0.07, 0)
    if rail:
        m += pipe([(-w / 2 - 0.06, 0, 0), (-w / 2 - 0.06, -0.07, 0), (w / 2 + 0.06, -0.07, 0), (w / 2 + 0.06, 0, 0)], 0.010, 0.02, 8).mat('steel')
    return m


@prop('jacket_on_chair', solid=None)
def jacket_on_chair(tint='#39434d', seed=1):
    """Draped over a chair's back: put it where the chair is, facing the same way."""
    m = over_rail(0.44, 0.46, 0.42, 0.028, seed, tint, 'cloth').at(0, 0.275, 0.80)
    for s in (-1, 1):
        rings = []
        for i in range(7):
            f = i / 6
            q = oval(0.052 * (1 - 0.3 * f), 0.045 * (1 - 0.3 * f), 10)
            q[:, 2] = 0
            rings.append(q + [s * (0.215 + 0.03 * math.sin(f * 2)), 0.32, 0.80 - 0.50 * f])
        m += loft(rings[::-1], True, 80).mat('cloth', tint)
    return m


@prop('toolbox', solid='box')
def toolbox(tint='#4b5658', seed=1, open=0):
    m = slab(-0.24, -0.11, 0, 0.24, 0.11, 0.17, 0.006).mat('paint_worn', tint).worn(1.0)
    if open:
        m += slab(-0.23, -0.10, 0.169, 0.23, 0.10, 0.171, 0).mat('steel_dark')
        lid = slab(-0.24, 0, 0, 0.24, 0.02, 0.2, 0.005).mat('paint_worn', tint).worn(1.0)
        m += lid.rx(-28).at(0, 0.11, 0.165)
        g = rng(seed)
        for i in range(7):
            m += pipe([(-0.2 + 0.06 * i, -0.08, 0.176), (-0.2 + 0.06 * i + g.uniform(-0.03, 0.03), 0.08, 0.180)], 0.007, 0, 6).mat('steel' if i % 2 else 'plastic', None if i % 2 else '#8a743a')
    else:
        m += extrude([(-0.11, 0), (0.11, 0), (0.05, 0.05), (-0.05, 0.05)], 0.48, 0.004).rx(90).rz(90).at(-0.24, 0, 0.17).mat('paint_worn', tint).worn(1.0)
        m += bar_handle(0.2, 0.045, 0.008).rx(-90).at(0, 0, 0.215)
    for x in (-0.15, 0.15):
        m += slab(x - 0.018, -0.118, 0.13, x + 0.018, -0.108, 0.175, 0.002).mat('steel')
    return m


TOOLS = ('spanner', 'driver', 'hammer', 'pliers')


def tool(kind, seed=1):
    """A hand tool lying flat along Y."""
    if kind == 'spanner':
        m = extrude([(-0.007, -0.10), (0.007, -0.10), (0.007, 0.08), (0.018, 0.095), (0.016, 0.115), (0.006, 0.105), (-0.006, 0.105), (-0.016, 0.115), (-0.018, 0.095), (-0.007, 0.08)], 0.006, 0.0015)
        m += lathe([(0.009, 0), (0.016, 0), (0.016, 0.007), (0.009, 0.007), (0.009, 0)], 12).at(0, -0.108, 0)
        return m.mat('steel')
    if kind == 'driver':
        return cyl(0.013, 0.095, 8, 0.004).rx(90).at(0, -0.02, 0.013).mat('plastic', ['#8a743a', '#23282a', '#5a5c47'][int(seed) % 3]) + cyl(0.0035, 0.12, 6, 0).rx(90).at(0, 0.09, 0.013).mat('steel')
    if kind == 'hammer':
        return cyl(0.013, 0.26, 8, 0.004).rx(90).at(0, 0.10, 0.014).mat('wood', '#d7b08a') + slab(-0.05, 0.10, 0.002, 0.045, 0.13, 0.028, 0.006).mat('steel_dark')
    m = Mesh()
    for s in (-1, 1):
        m += bar([(s * 0.022, -0.10, 0.007), (s * 0.018, -0.03, 0.007), (-s * 0.004, 0.02, 0.007), (-s * 0.006, 0.055, 0.007)], 0.012, 0.010, 0.04).mat('plastic', '#23282a')
    m += slab(-0.010, 0.015, 0.001, 0.010, 0.062, 0.013, 0.003).mat('steel')
    return m


@prop('tools', solid=None)
def tools(n=5, seed=1, cloth=1):
    """Tools laid out on an oily rag."""
    g = rng(seed)
    n = int(n)
    m = Mesh()
    if cloth:
        m += grid(lambda u, v: ((u - 0.5) * (0.07 * n + 0.08), (v - 0.5) * 0.36, 0.002 + 0.003 * np.abs(np.sin(u * 13 + v * 7))), 12, 8, both=False).rz(g.uniform(-6, 6)).mat('cloth', '#7a6a55')
    for i in range(n):
        m += tool(TOOLS[int(g.integers(4))], int(g.integers(9))).rz(g.uniform(-14, 14)).at((i - (n - 1) / 2) * 0.072, g.uniform(-0.02, 0.02), 0.005 if cloth else 0)
    return m


@prop('crate', lit='atlas', density=20)
def crate_prop(w=0.6, d=0.4, h=0.32, tint='#5a5c47', label='box:1', lid=1):
    return crate(w, d, h, tint, bool(lid), 'paint_worn', label)


@prop('carton', lit='atlas', density=20)
def carton_prop(w=0.4, d=0.32, h=0.3, seed=1, label='box:2'):
    return carton(w, d, h, seed, label)


@prop('cargo', lit='atlas', density=18)
def cargo(seed=1, w=1.1, d=0.9, h=1.2, net=1):
    """A pallet of boxes strapped down."""
    g = rng(seed)
    m = Mesh()
    for y in (-d * 0.42, 0, d * 0.42):
        m += slab(-w / 2, y - 0.045, 0, w / 2, y + 0.045, 0.10, 0.004).mat('wood', '#c9a27c')
    for i in range(6):
        x = -w / 2 + w * (i + 0.5) / 6
        m += slab(x - w / 13, -d / 2, 0.10, x + w / 13, d / 2, 0.122, 0.003).mat('wood', '#d0ab85')
    z = 0.122
    while z < h - 0.15:
        hh = min(g.uniform(0.24, 0.42), h - z)
        cols = int(g.integers(2, 4))
        cw = w * 0.96 / cols
        for c in range(cols):
            for r in range(2):
                if z > 0.5 and g.random() < 0.15:
                    continue
                q = carton(cw - 0.012, d * 0.47, hh * g.uniform(0.92, 1.0), int(g.integers(99)), f'box:{int(g.integers(1, 13))}') if g.random() < 0.65 else crate(cw - 0.02, d * 0.46, hh * 0.98, CRATES[int(g.integers(4))], label=f'box:{int(g.integers(1, 13))}')
                m += q.rz(180 if r else 0).at(-w * 0.48 + cw * (c + 0.5), (r - 0.5) * d * 0.48, z)
        z += hh
    if net:
        for x in (-w * 0.25, w * 0.25):
            m += bar([(x, -d / 2 - 0.012, 0.06), (x, -d / 2 - 0.012, z + 0.006), (x, d / 2 + 0.012, z + 0.006), (x, d / 2 + 0.012, 0.06)], 0.045, 0.004, 0.03, 0.001).mat('canvas', '#6d6a4e')
            m += slab(x - 0.035, -d / 2 - 0.03, 0.55, x + 0.035, -d / 2 - 0.008, 0.64, 0.004).mat('steel')
    return m


@prop('drum', solid='box')
def drum(tint='#525443', h=0.88, r=0.29, label='box:5'):
    m = lathe([(0, 0.01), (r - 0.012, 0.01), (r, 0.0), (r, 0.02), (r - 0.006, 0.03), (r - 0.006, h * 0.32), (r + 0.006, h * 0.335), (r - 0.006, h * 0.35), (r - 0.006, h * 0.65), (r + 0.006, h * 0.665), (r - 0.006, h * 0.68), (r - 0.006, h - 0.03), (r, h - 0.02), (r, h), (r - 0.012, h - 0.004), (r - 0.014, h - 0.018),
               (0, h - 0.018)], 24, 40).mat('paint_worn', tint).worn(0.8)
    m += cyl(0.03, 0.014, 12).at(0.16, 0.0, h - 0.018).mat('steel')
    m += decal(label, h=0.17).at(0, -r - 0.001, h * 0.42)
    return m


@prop('jerrycan', solid='box')
def jerrycan(tint='#575b40'):
    m = box(0.34, 0.165, 0.42, 0.035, 2).mat('paint_worn', tint).worn(0.7)
    for s in (-1, 1):
        for k in (-1, 1):
            m += bar([(-0.11, s * 0.084, 0.21 - k * 0.13), (0.11, s * 0.084, 0.21 + k * 0.13)], 0.02, 0.008, 0).mat('paint_worn', tint)
    for y in (-0.045, 0, 0.045):
        m += pipe([(-0.08, y, 0.41), (-0.06, y, 0.465), (0.07, y, 0.465), (0.09, y, 0.41)], 0.010, 0.03, 6).mat('paint_worn', tint)
    m += cyl(0.028, 0.05, 12, 0.004).ry(20).at(-0.135, 0, 0.41).mat('steel_dark')
    return m


@prop('bucket', solid=None)
def bucket(tint='#8f9a9c', mop=1):
    m = lathe([(0, 0.0), (0.115, 0), (0.15, 0.27), (0.155, 0.28), (0.145, 0.275), (0.112, 0.008), (0, 0.008)], 20, 40).mat('galv')
    m += lathe([(0, 0.17), (0.133, 0.17)], 18).mat('glass', '#8a9a90')
    m += pipe([(-0.15, 0, 0.26), (-0.12, -0.10, 0.20), (0, -0.165, 0.17), (0.12, -0.10, 0.20), (0.15, 0, 0.26)], 0.004, 0.1, 6).mat('steel')
    if mop:
        m += pipe([(0.03, 0.02, 0.10), (0.10, 0.34, 1.35)], 0.012, 0, 7).mat('wood', '#d7b08a')
        g = rng(3)
        for i in range(26):
            a = g.uniform(0, 6.28)
            m += pipe([(0.03, 0.02, 0.22), (0.03 + 0.07 * math.cos(a), 0.02 + 0.07 * math.sin(a), 0.17), (0.03 + 0.10 * math.cos(a + 0.4), 0.02 + 0.09 * math.sin(a + 0.4), 0.05)], 0.0065, 0.04, 4, False).mat('wool', '#cfc9b8')
    return m


@prop('broom', solid=None)
def broom(tint='#3a3326'):
    """Leaning on a wall behind it."""
    m = slab(-0.16, -0.035, 0.09, 0.16, 0.035, 0.13, 0.008).mat('wood', '#c9a27c')
    for i in range(20):
        m += slab(-0.155 + 0.0155 * i, -0.032, 0.0, -0.143 + 0.0155 * i, 0.032, 0.09, 0).mat('plastic', tint)
    m += pipe([(0, 0, 0.13), (0, 0.0, 1.42)], 0.012, 0, 7).mat('wood', '#d7b08a')
    return m.rx(-9).at(0, -0.24, 0)


@prop('rope', solid=None)
def rope(R=0.2, seed=1, tint='#b79a6a'):
    return coil(R, 0.013, 6, tint, 'canvas', int(seed))


@prop('hose_reel', solid=None)
def hose_reel(tint='#5b6365', hose='#2a2c2d'):
    """A hose wound on a wall bracket. Put it at z = 1.0."""
    m = slab(-0.08, -0.03, -0.12, 0.08, 0, 0.12, 0.006).mat('paint_worn', tint)
    m += cyl(0.055, 0.17, 14).rx(90).at(0, -0.02, 0).mat('paint_worn', tint)
    for y in (-0.04, -0.17):
        m += lathe([(0.05, 0), (0.24, 0), (0.245, 0.006), (0.24, 0.012), (0.05, 0.012)], 24).rx(90).at(0, y, 0).mat('paint_worn', tint).worn(0.8)
    for i in range(5):
        for k in range(3):
            m += torus(0.115 + 0.031 * k, 0.0155, 26, 6).rx(90).at(0, -0.063 - 0.0225 * i, 0).mat('rubber_flat', '#ffffff')
    m += pipe([(0.18, -0.10, 0.0), (0.20, -0.11, -0.3), (0.12, -0.10, -0.46)], 0.0155, 0.1, 7).mat('rubber_flat')
    m += cyl(0.018, 0.13, 10).ry(160).at(0.12, -0.10, -0.46).mat('brass')
    return m


@prop('helmet', solid=None)
def helmet(tint='#525443', visor=0):
    m = stack([(0.0, 0.118, 0.140, 0, 0, 2.2), (0.05, 0.122, 0.145, 0, 0, 2.2), (0.11, 0.108, 0.130, 0, 0.004, 2.1), (0.15, 0.080, 0.098, 0, 0.006), (0.172, 0.040, 0.05, 0, 0.006), (0.178, 0.002, 0.002, 0, 0.006)], 20, False, 80).mat('paint_worn', tint).worn(0.6)
    m += stack([(0.004, 0.112, 0.134, 0, 0, 2.2), (0.10, 0.098, 0.12, 0, 0.004, 2.1), (0.15, 0.02, 0.03, 0, 0.006)], 16, False, 80).mat('foam', '#3a3d34')
    m += torus(0.13, 0.006, 24, 5).scale(0.93, 1.10, 1).at(0, 0, 0.004).mat('rubber_flat')
    if visor:
        m += grid(lambda u, v: (0.125 * np.sin((u - 0.5) * 2.4), -0.152 * np.cos((u - 0.5) * 2.0), 0.02 + 0.09 * v), 10, 3, thick=0.004).mat('plastic', '#101214')
    return m


@prop('cap', solid=None)
def cap(tint='#353c42'):
    q = stack([(0, 0.085, 0.10), (0.03, 0.09, 0.105), (0.075, 0.078, 0.09), (0.095, 0.04, 0.05), (0.10, 0.002, 0.002)], 18).mat('cloth', tint)
    q += grid(lambda u, v: ((u - 0.5) * 0.16, -0.085 - 0.08 * v * (1 - (2 * u - 1) ** 2 * 0.5), 0.006 - 0.012 * v), 8, 3).mat('cloth', tint)
    return q


@prop('candles', solid=None)
def candles(n=3, seed=1):
    g = rng(seed)
    m = Mesh()
    ls = []
    for i in range(int(n)):
        x, y, h = (i - (n - 1) / 2) * 0.085, g.uniform(-0.03, 0.03), g.uniform(0.05, 0.13)
        m += lathe([(0, 0), (0.045, 0), (0.05, 0.008), (0.047, 0.010), (0, 0.006)], 14).at(x, y, 0).mat('brass')
        m += cyl(0.026, h, 14, 0.005).at(x, y, 0.006).mat('tile', '#efe6cf')
        m += lathe([(0, 0), (0.005, 0.006), (0.0055, 0.014), (0.003, 0.026), (0, 0.036)], 8, 100).at(x, y, h + 0.012).glow('#ffb45a', 7, 'always')
        ls.append(lamp((x, y - 0.01, h + 0.045), (0.012, 0, 0), (0, 0, 0.02), '#ffa64d', 34, two=True))
    return m, {'lamps': ls}


@prop('ship_model', solid=None)
def ship_model(w=0.42):
    """The ship herself, in brass and wood, on a stand."""
    k = w / 82
    m = slab(-w * 0.28, -0.05, 0, w * 0.28, 0.05, 0.022, 0.005).mat('wood', '#5a3420')
    for x in (-w * 0.18, w * 0.18):
        m += pipe([(x, 0, 0.022), (x, 0, 0.075)], 0.004, 0, 6).mat('brass')
    rings = []
    for f, a, b in ((0, 0.02, 0.05), (0.06, 0.35, 0.5), (0.14, 0.85, 0.85), (0.3, 1, 1), (0.85, 1, 1), (0.95, 0.9, 0.92), (1, 0.7, 0.75)):
        q = oval(8.5 * k * a, 6.5 * k * b, 16, 3.2)
        rings.append(np.stack([np.full(16, (f - 0.5) * w), q[:, 0], q[:, 1] + 0.105], 1))
    m += loft(rings, True, 45).mat('paint_worn', '#7d858a').worn(0.4)
    m += slab(-w * 0.38, -6.5 * k, 0.105 + 5 * k, w * 0.27, 6.5 * k, 0.105 + 9.5 * k, 0.004).mat('paint', '#8d959a')
    for s in (-1, 1):
        m += cyl(2.4 * k, w * 0.09, 14, 0.002).ry(90).at(w * 0.46, s * 4.6 * k, 0.105).mat('steel_dark')
        m += cyl(1.8 * k, 0.002, 12, 0).ry(90).at(w * 0.55, s * 4.6 * k, 0.105).glow('#8fd0ff', 1.2, 'always')
    m += pipe([(-w * 0.45, 0, 0.105), (-w * 0.56, 0, 0.105)], 1.0 * k, 0, 8).mat('steel')
    m += slab(-0.05, -0.053, 0.006, 0.05, -0.0495, 0.017, 0).mat('brass')
    return m


@prop('telescope', solid=[[-0.3, -0.3, 0, 0.3, 0.3, 1.5]])
def telescope():
    m = Mesh()
    for i in range(3):
        a = math.radians(120 * i + 30)
        m += pipe([(0.03 * math.cos(a), 0.03 * math.sin(a), 1.10), (0.36 * math.cos(a), 0.36 * math.sin(a), 0)], 0.014, 0, 6).mat('wood', '#7a4a30')
    m += cyl(0.05, 0.06, 14).at(0, 0, 1.08).mat('brass')
    q = lathe([(0, -0.28), (0.032, -0.28), (0.034, 0.0), (0.043, 0.02), (0.045, 0.42), (0.055, 0.43), (0.055, 0.50), (0.046, 0.50), (0.044, 0.45), (0, 0.45)], 18).mat('brass')
    q += lathe([(0.0465, 0.06), (0.0465, 0.36)], 18).mat('leather', '#3a2418')
    m += q.rx(74).at(0, 0, 1.22)
    return m


@prop('football', solid=None)
def football(tint='#ded9cb', dark='#23272b', seed=3):
    """Twelve dark patches, twenty light ones, and the seams between."""
    R = 0.11
    a = (1 + math.sqrt(5)) / 2
    v = np.array([(s * p, t * q, 0) for s in (-1, 1) for t in (-1, 1) for p, q in ((1, a),)])
    v = np.concatenate([np.roll(v, k, 1) for k in range(3)])
    v /= np.linalg.norm(v[0])
    m = sphere(R, 26).mat('leather', tint)
    for c in v:
        near = v[np.argsort(-(v @ c))[1:6]]
        x = np.cross(c, near[0])
        x /= np.linalg.norm(x)
        y = np.cross(c, x)
        near = near[np.argsort(np.arctan2(near @ y, near @ x))]
        ring = c * 2 / 3 + near / 3
        for i in range(5):
            p, q = ring[i], ring[(i + 1) % 5]
            mid = c * 2 / 3 + (p + q) / 6
            for tri in ((c, p, mid), (c, mid, q)):
                w = np.array([k / np.linalg.norm(k) for k in tri])
                t = [[0, 1, 2]] if np.dot(np.cross(w[1] - w[0], w[2] - w[0]), c) > 0 else [[0, 2, 1]]
                m += Mesh(w * (R + 0.0009), w, w[:, :2] * 0.1, t).mat('leather', dark)
            if tuple(c) < tuple(near[i]):  # each seam once
                far = near[i] * 2 / 3 + c / 3
                k = [(ring[i] * (1 - f) + far * f) for f in (0, 0.33, 0.67, 1)]
                m += pipe([tuple(e / np.linalg.norm(e) * (R - 0.0002)) for e in k], 0.0014, 0, 4, False).mat('leather', '#3a3d3f')
    g = rng(seed)
    return m.rx(g.uniform(0, 360)).ry(g.uniform(0, 360)).at(0, 0, R)


@prop('oxygen_mask', solid=None)
def oxygen_mask(seed=1):
    """Emergency breathing sets in two drab steel cases with a yellow band. Put it at z = 1.3."""
    m = Mesh()
    for i in (-1, 1):
        x = i * 0.13
        m += slab(x - 0.115, -0.11, 0, x + 0.115, 0, 0.32, 0.016, 2).mat('paint_worn', '#565f61').worn(1.0)
        m += slab(x - 0.1155, -0.1112, 0.255, x + 0.1155, -0.02, 0.285, 0).mat('paint_worn', '#9a8437').thin()
        m += slab(x - 0.05, -0.118, 0.135, x + 0.05, -0.105, 0.175, 0.004).mat('plastic', '#1d1f21')
        m += decal('label:breathing', w=0.16).at(x, -0.1112, 0.20)
    return m
