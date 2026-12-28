"""Everyone else out here: a hauler that has been mended too often, a smuggler's runner, our own
boarding cutter under way, and the rocks of the Belt. The big things are in frontier.py. Which of them
the game needs, and the names painted on them, are in content/vessels.yaml.
"""
from __future__ import annotations

import math

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, bar, circle, cyl, extrude, lathe, pipe, rrect, slab, sphere, sweep
from kit.parts import rng
from props.hangar import cutter as boat
from ships.frontier import HULLS as FRONTIER
from ships.hull import (
    HULL_DARK, Hull, bell, finish, flood, dish, hatch, lens, mark, mix, nav_light, on, plate, plates, radiator, rungs, shade, thruster, trench, vent, windows,
)

FACETS = ('stbd', 'stbd_up', 'deck', 'port_up', 'port', 'port_low', 'belly', 'stbd_low')
BIG = ('stbd', 'port', 'deck', 'belly')


def container(tint, seed=0) -> Mesh:
    """A freight container lying along X, its middle at the origin: corrugated sides, corner posts,
    doors with bars at the after end."""
    L, a = 12.2, 1.65
    m = slab(-L / 2, -a + 0.13, -a + 0.13, L / 2, a - 0.13, a - 0.13, 0.03).mat('paint_worn', shade(tint, -0.18))
    n = 20
    for i in range(n):
        x = -L / 2 + 0.5 + (L - 1.0) * (i + 0.5) / n
        m += extrude(rrect(2 * a - 0.10, 2 * a - 0.10, 0.05, 1), 0.26, 0.03, holes=[rrect(2 * a - 0.34, 2 * a - 0.34, 0.03, 1)]).ry(90).at(x - 0.13, 0, 0).mat('paint_worn', tint).worn(1.2)
    for s in (-1, 1):
        x = s * (L / 2 - 0.17)
        m += extrude(rrect(2 * a, 2 * a, 0.08, 1), 0.34, 0.04, holes=[rrect(2 * a - 0.5, 2 * a - 0.5, 0.05, 1)]).ry(90).at(x - 0.17, 0, 0).mat('paint_worn', shade(tint, -0.1)).worn(1.5)
        m += slab(L / 2 - 0.12, s * 0.78 - 0.68, -a + 0.3, L / 2 - 0.02, s * 0.78 + 0.68, a - 0.3, 0.02).mat('paint_worn', shade(tint, 0.05)).worn(1.2)
        m += pipe([(L / 2 + 0.04, s * 0.42, -a + 0.3), (L / 2 + 0.04, s * 0.42, a - 0.3)], 0.04, 0, 6).mat('galv')
    d = decal(f'number:{seed % 8 + 1}', h=1.1, tint='#c9c7ba')
    d.at(0, 0, -0.55)
    for s in (-1, 1):
        q = d.copy()
        m += (q if s < 0 else q.rz(180)).at(s * 3.6, s * (a - 0.035), 0.3)
    return m


def truss(x0, x1, z, a=1.35, bay=3.2, tint='#6f736c') -> Mesh:
    """A square lattice girder along X."""
    m = Mesh()
    n = max(1, round((x1 - x0) / bay))
    for s in (-1, 1):
        for r in (-1, 1):
            m += bar([(x0, s * a, z + r * a), (x1, s * a, z + r * a)], 0.36, 0.36, r=0.04).mat('paint_worn', tint).worn(1.3)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        for s in (-1, 1):
            m += bar([(x, s * a, z - a), (x, s * a, z + a)], 0.2, 0.2, r=0.02).mat('paint_worn', tint)
            m += bar([(x, -a, z + s * a), (x, a, z + s * a)], 0.2, 0.2, r=0.02).mat('paint_worn', tint)
        if i < n:
            q, f = x + (x1 - x0) / n, 1 if i % 2 else -1
            for s in (-1, 1):
                m += bar([(x, s * a, z - f * a), (q, s * a, z + f * a)], 0.16, 0.16, r=0.02).mat('paint_worn', tint)
                m += bar([(x, -f * a, z + s * a), (q, f * a, z + s * a)], 0.16, 0.16, r=0.02).mat('paint_worn', tint)
    m += pipe([(x0, 0.5, z), (x1, 0.5, z)], 0.24, 0, 8).mat('galv') + pipe([(x0, -0.5, z + 0.3), (x1, -0.5, z + 0.3)], 0.16, 0, 7).mat('paint_worn', '#7a6b4a')
    return m


def hauler(name, painted=False):
    """An independent freighter: a cabin, a girder with containers round it, tanks, one engine. Every
    owner has mended her with what there was."""
    Z, paint = 7.4, '#746b4c'
    cab = Hull([(0, 2.5, 5.0, 9.2, 0.7, 1.0), (3.4, 4.3, 3.2, 11.3, 1.3, 1.5), (13.0, 4.5, 3.0, 11.5, 1.3, 1.5), (14.8, 3.3, 4.3, 10.3, 1.0, 1.2)])
    top = Hull([(2.6, 1.7, 10.9, 12.0, 0.05, 0.4), (4.0, 2.5, 10.9, 13.5, 0.05, 0.6), (8.2, 2.6, 10.9, 13.5, 0.05, 0.6), (9.6, 2.2, 10.9, 12.4, 0.05, 0.5)])
    aft = Hull([(57.6, 2.4, 5.0, 9.8, 0.8, 0.8), (59.2, 4.4, 3.0, 11.8, 1.4, 1.4), (65.4, 4.4, 3.0, 11.8, 1.4, 1.4), (67.0, 3.3, 4.1, 10.7, 1.1, 1.1)])
    p = [cab.core(0.4), top.core(0.3), aft.core(0.4)]
    # The cabin, patched; windows on both sides, half of them dark.
    wins = (6.2, 11.8, 0.17, 0.42)
    for k, f in enumerate(FACETS):
        holes = [wins] if f == 'port' else [(wins[0], wins[1], 1 - wins[3], 1 - wins[2])] if f == 'stbd' else []
        p += plates(cab.side(f), 0.05, 14.75, 0, 1, 3 if f in BIG else 1, (2.6, 5.2), 210 + k, 0.35, 0.07, paint if f != 'belly' else HULL_DARK, holes, rough=0.07, odd=0.30)
        p += plates(top.side(f), 2.65, 9.55, 0, 1, 1, (3, 6), 230 + k, 0.25, 0.05, shade(paint, 0.08), rough=0.02, odd=0.15)
        p += plates(aft.side(f), 57.65, 66.95, 0, 1, 2 if f in BIG else 1, (2.6, 5.0), 250 + k, 0.35, 0.07, mix(paint, '#5a5f5c', 0.6), rough=0.07, odd=0.34)
    p.append(on(windows(4, 1.3, 0.8, 0.8, dark=(1, 3)), cab.side('port'), 9.0, 0.295, -0.06, (0, 0, 1)))
    p.append(on(windows(4, 1.3, 0.8, 0.8, dark=(0, 1, 3)), cab.side('stbd'), 9.0, 0.705, -0.06, (0, 0, 1)))
    p.append(on(windows(3, 1.15, 0.92, 0.9, strength=1.2), top.side('deck'), 3.3, 0.5, 0.02, (0, 0, 1)))
    for f in ('stbd', 'port'):
        p.append(on(windows(2, 1.2, 0.85, 0.8, strength=1.2, dark=(1,)), top.side(f), 5.4, 0.6 if f == 'stbd' else 0.4, -0.02, (0, 0, 1)))
    # A band of better paint round her, her name, where she is from.
    if painted:
        for f, t in (('port', lambda q: 1 - q), ('stbd', lambda q: q)):
            p.append(mark(f'name:{name}', cab.side(f), 8.5, t(0.40), h=1.30, out=0.05, tint='#d8d4c4'))
            p.append(mark(f'port:{name}', cab.side(f), 8.5, t(0.21), h=0.62, out=0.05, tint='#d8d4c4'))
    # The way in on the port side, where a boat docks, and what one holds on to.
    dock = lathe([(1.0, 0), (1.45, 0), (1.45, 0.75), (1.0, 0.75), (1.0, 0)], 28, 35).mat('steel') + cyl(1.0, 0.16, 28, 0.03).at(0, 0, 0.1).mat('paint_worn', '#4b5250')
    dock += lathe([(1.45, 0.40), (1.60, 0.42), (1.60, 0.60), (1.45, 0.62)], 28, 35).mat('paint_worn', '#b08a34')
    p.append(on(dock, cab.side('port'), 2.75, 0.45, 0.0, (0, 0, 1)))
    p.append(on(rungs(5.0), cab.side('port'), 13.4, 0.5, 0.04, (0, 0, 1)))
    p.append(on(flood(8), cab.side('port'), 2.6, 0.06, 0.0, (0, 0, -1)))
    p.append(on(hatch(1.0, 1.7), cab.side('stbd'), 3.9, 0.5, 0.05, (0, 0, 1)))
    # Roof: a small dish, whips, a vent, a crate somebody lashed on.
    p.append((dish(1.15, 0.35).at(0, 0, 0.5).ry(-55).rz(35) + cyl(0.14, 1.0, 10, 0.02).at(0, 0, -0.6).mat('paint_worn', HULL_DARK)).at(11.4, 1.8, 12.6))
    for x, y, h in ((10.6, -1.9, 4.6), (11.2, -2.2, 3.2), (12.4, -1.8, 5.6)):
        p.append(pipe([(x, y, 11.5), (x + 0.5, y, 11.5 + h)], 0.035, 0, 5).mat('steel_dark'))
    p.append(vent(1.6, 1.2).at(12.6, 0.2, 11.5))
    p.append(slab(10.0, -0.9, 11.5, 11.6, 0.3, 12.3, 0.05).mat('paint_worn', '#5d6a55').worn(1.4))
    p.append(lens(0.34, 0.45).ry(-90).at(-0.05, 0.9, 7.2) + lens(0.34, 0.45).ry(-90).at(-0.05, -0.9, 7.2) + slab(-0.35, -1.9, 5.6, 0.1, 1.9, 6.1, 0.06).mat('paint_worn', HULL_DARK).worn(1.4))
    # The girder and its cargo: three bays of eight, some sold, some lost.
    p.append(truss(14.0, 58.6, Z))
    g = rng(31)
    colours = ['#7a673c', '#4c5a4c', '#48555f', '#665648', '#83827a', '#565c5e', '#5f5a38']
    gone = {(0, 1, 1), (1, -1, 1), (1, 0, 1), (2, -1, 0), (2, 1, -1), (2, 0, -1)}
    for k in range(3):
        x = 22.0 + k * 13.0
        for q in (x - 6.45, x + 6.45):
            for s in (-1, 1):
                p.append(bar([(q, s * 1.3, Z - 1.3), (q, s * 5.3, Z - 5.3)], 0.3, 0.3, r=0.03).mat('paint_worn', '#6f736c').worn(1.3))
                p.append(bar([(q, s * 1.3, Z + 1.3), (q, s * 5.3, Z + 5.3)], 0.3, 0.3, r=0.03).mat('paint_worn', '#6f736c').worn(1.3))
                p.append(bar([(q, -5.3, Z + s * 5.3), (q, 5.3, Z + s * 5.3)], 0.24, 0.3, r=0.03).mat('paint_worn', '#6f736c').worn(1.3))
                p.append(bar([(q, s * 5.3, Z - 5.3), (q, s * 5.3, Z + 5.3)], 0.24, 0.3, r=0.03).mat('paint_worn', '#6f736c').worn(1.3))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if (i or j) and (k, i, j) not in gone:
                    c = shade(colours[int(g.integers(len(colours)))], float(g.uniform(-0.08, 0.05)))
                    p.append(container(c, int(g.integers(99))).at(x, i * 3.42, Z + j * 3.42))
    # Tanks round the girder's end, frost on the one that leaks, the pipes to the engine.
    for s in (-1, 1):
        for r in (-1, 1):
            if (s, r) == (1, 1):
                continue  # this one went for scrap
            p.append(sphere(2.05, 28, 18).at(56.0, s * 2.95, Z + r * 2.95).mat('paint_worn', '#83867c').worn(0.9))
            p.append(lathe([(2.03, -0.16), (2.13, -0.14), (2.13, 0.14), (2.03, 0.16)], 28, 35).ry(90).at(56.0, s * 2.95, Z + r * 2.95).mat('steel_dark'))
            p.append(pipe([(57.4, s * 3.0, Z + r * 3.0), (59.6, s * 3.6, Z + r * 3.4), (62.0, s * 4.3, Z + r * 2.2)], 0.2, 0.6, 8).mat('galv'))
    ice = rng(5)
    for i in range(60):
        a, h = float(ice.uniform(0, 2 * math.pi)), float(ice.uniform(0, 1))
        r = 0.55 * (1.1 - h)
        q = sphere(float(ice.uniform(0.16, 0.5)) * (1.25 - h), 8, 6).scale(1.3, 1, 0.8)
        p.append(q.at(59.4 + 3.4 * h + r * math.cos(a), -4.35 - 0.35 * h + r * 0.5 * math.sin(a), Z + 3.2 - 0.9 * h + r * math.sin(a)).mat('paint', '#dfe9ee'))
    for i in range(14):  # icicles where it blew out
        a, h = float(ice.uniform(-0.8, 0.8)), float(ice.uniform(0.8, 2.6))
        p.append(cyl(0.11, h, 6, 0, r2=0.01).rx(90 + 25 * a).rz(12 * a).at(61.6 + 1.1 * a, -4.7, Z + 2.6 + 0.6 * a).mat('paint', '#dfe9ee'))
    # Radiators: one still up, one half folded with panels gone.
    p.append(radiator(8.4, 5.0, 5, '#4a4f4e').rx(-28).at(58.0, 2.6, 11.4))
    p.append(radiator(5.0, 3.6, 3, '#4a4f4e').rx(64).rz(4).at(58.4, -2.7, 11.6))
    # One main engine, long cold, and the verniers that keep her from tumbling.
    p.append(extrude(rrect(7.4, 7.4, 1.4), 0.6, 0.12).ry(90).at(66.7, 0, Z).mat('paint_worn', HULL_DARK).worn(1.4))
    p.append(bell(2.7, 6.0, '#ffd2a0', 7).ry(90).at(68.0, 0, Z))
    for s in (-1, 1):
        for r in (-1, 1):
            p.append(bell(0.42, 1.1, '#ffd2a0', 5).ry(90).at(67.2, s * 2.9, Z + r * 2.9))
    for x, h in ((3.9, cab), (62.0, aft)):
        for f in ('stbd_up', 'port_up', 'stbd_low', 'port_low'):
            p.append(on(thruster(0.3), h.side(f), x if h is aft else 12.2, 0.5, 0.0, None, 45))
    p.append(nav_light('#4dff86', 6).rx(-90).at(9.0, 4.55, 9.6))
    p.append(nav_light('#ff3a2e', 6).rx(90).at(9.0, -4.55, 9.6))
    p.append(nav_light('#ffffff', 8).at(9.0, 0, 13.5))
    lamps = [((2.6, -5.1, 9.9), (0.5, 0, 0), (0, -0.4, 0.12), '#fff1d8', 12, 1)]
    lamps.append(((68.4, 0, Z), (0, 0.9, 0), (0, 0, 0.9), '#ffd2a0', 40, 0))
    return finish(name, 'A freighter', p, lamps, [(0, -4.5, 3.0, 14.8, 4.5, 13.5), (15.5, -5.1, 2.3, 54.5, 5.1, 12.5), (57.6, -4.4, 3.0, 67, 4.4, 11.8)])


def runner(name, painted=False):
    """A smuggler's boat: small, dark, all engine, whatever was painted on her ground off."""
    dark = '#252b2d'
    body = Hull([(0, 0.55, 2.5, 3.1, 0.15, 0.2), (6.5, 1.9, 1.7, 4.2, 0.6, 0.9), (13.0, 3.0, 1.2, 5.0, 1.0, 1.4), (21.0, 3.1, 1.2, 5.1, 1.0, 1.4), (23.0, 2.6, 1.5, 4.7, 0.9, 1.2)])
    p = [body.core(0.25, '#22282a')]
    for k, f in enumerate(FACETS):
        p += plates(body.side(f), 0.05, 22.95, 0, 1, 2 if f in BIG else 1, (1.8, 4.0), 310 + k, 0.2, 0.05, dark, rough=0.05, odd=0.22, bevel=0.04)
    p += trench(body.side('deck'), 13.6, 20.8, 0.30, 0.70, 330, 0.3, 1.1, 1.6)
    # Slits to see by, a pale patch where a number was.
    slit = lambda w: extrude(rrect(w + 0.3, 0.62, 0.12), 0.10, 0.03).mat('paint_worn', HULL_DARK) + slab(-w / 2, -0.15, 0.09, w / 2, 0.15, 0.115, 0).glow('#ffcf8a', 0.7, 'night')
    p.append(on(slit(1.5), body.side('deck'), 7.4, 0.5, 0.02, (0, 0, 1)))
    for f, t in (('stbd', 0.72), ('port', 0.28)):
        p.append(on(slit(0.9), body.side(f), 8.2, t, 0.02, (0, 0, 1)))
        q = slab(-1.7, -0.42, 0, 1.7, 0.42, 0.012, 0).mat('steel') + slab(-1.0, -0.52, 0, 0.7, -0.35, 0.012, 0).mat('steel')
        p.append(on(q, body.side(f), 15.0, 0.5, 0.055, (0, 0, 1)))
        p.append(on(hatch(0.9, 1.5), body.side(f), 11.4, 0.5, 0.04, (0, 0, 1)))
    # Two engines meant for something three times her size, on short pylons.
    for s in (-1, 1):
        pod = Hull([(9.6, 0.7, 2.5, 3.9, 0.3, 0.3), (11.4, 1.5, 1.7, 4.7, 0.7, 0.7), (23.6, 1.65, 1.55, 4.85, 0.8, 0.8), (25.0, 1.3, 1.9, 4.5, 0.6, 0.6)], s * 5.6)
        p.append(pod.core(0.2, '#22282a'))
        for k, f in enumerate(FACETS):
            p += plates(pod.side(f), 9.65, 24.95, 0, 1, 1, (2.2, 4.6), 340 + 10 * s + k, 0.18, 0.05, shade(dark, 0.06), rough=0.04, odd=0.25, bevel=0.04)
        for x in (12.6, 19.4):
            p.append(slab(x, min(s * 2.7, s * 4.4), 2.7, x + 2.4, max(s * 2.7, s * 4.4), 3.6, 0.12).mat('paint_worn', HULL_DARK).worn(1.3))
        p.append(bell(1.5, 3.4, '#ffb877', 9).ry(90).at(25.2, s * 5.6, 3.2))
        p.append(cyl(0.62, 0.08, 22, 0.02).ry(-90).at(9.62, s * 5.6, 3.2).mat('steel_dark'))
        for z in (1.2, 5.2):
            p.append(pipe([(12.0, s * 5.6, z), (23.0, s * 5.6, z)], 0.12, 0, 7).mat('steel_dark'))
        p.append(bell(0.55, 1.4, '#ffb877', 6).ry(90).at(23.0, s * 1.2, 3.2))
        # Fins that shed heat, folded back.
        p.append(plate([(20.6, s * 7.1, 3.6), (25.6, s * 9.3, 5.4), (27.4, s * 9.3, 5.4), (24.6, s * 7.1, 3.6)][:: 1 if s < 0 else -1], 0.12, 0.02, HULL_DARK, 'paint_worn', 1.2))
    # What she carries hangs beneath, in clamps: two crates nobody declared.
    for x, c in ((13.4, '#4e5a48'), (18.0, '#5a5442')):
        p.append(slab(x, -1.4, -0.7, x + 3.8, 1.4, 0.9, 0.08).mat('paint_worn', c).worn(1.4))
        for q in (x + 0.7, x + 3.1):
            p.append(sweep([(q, -1.5, 1.4), (q, -1.5, -0.8), (q, 1.5, -0.8), (q, 1.5, 1.4)], circle(0.11, 6), caps=True, angle=100).mat('steel_dark'))
    p.append(vent(1.2, 0.8).at(10.6, 0, 4.75))
    for x, y, h in ((16.2, 1.9, 2.2), (17.0, -1.9, 1.5)):
        p.append(pipe([(x, y, 5.0), (x + 0.7, y, 5.0 + h)], 0.03, 0, 5).mat('steel_dark'))
    lamps = [((25.8, s * 5.6, 3.2), (0, 0.5, 0), (0, 0, 0.5), '#ffb877', 50, 0) for s in (-1, 1)]
    return finish(name, 'A fast boat', p, lamps, [(0.5, -2.6, 1.6, 23, 2.6, 4.6), (9.8, -7.2, 1.6, 25, -4.0, 4.8), (9.8, 4.0, 1.6, 25, 7.2, 4.8)])


def cutter(name, painted=False):
    """The boat from our hangar, under way: her hatch shut and nothing plugged in."""
    m, _ = boat(shut=True)
    m.at(4.4, 0, 0)
    lamps = [((7.7, s * 1.38, 2.2), (0, 0.18, 0), (0, 0, 0.18), '#bfe0ff', 60, 0) for s in (-1, 1)]
    # Her engines burn, which they never do in the hangar.
    for s in (-1, 1):
        m += cyl(0.20, 0.02, 20, 0).ry(90).at(4.4 + 3.26, s * 1.38, 2.20).glow('#a9d4ff', 9, 'day')
    m += cyl(0.24, 0.02, 20, 0).ry(90).at(4.4 + 3.74, 0, 1.72).glow('#a9d4ff', 9, 'day')
    m += nav_light('#ffffff', 8, 0.06).at(4.4 + 1.2, 0, 2.76)
    return finish(name, 'A boarding cutter', [m], lamps, [(0.3, -1.2, 0.6, 8.2, 1.2, 2.9)])


def noise(p, seed, size):
    """Smooth random values at points in space, one hump every `size` metres."""
    q = p / size
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)

    def corner(d):
        h = (i[:, 0] + d[0]) * 374761393 + (i[:, 1] + d[1]) * 668265263 + (i[:, 2] + d[2]) * 2147483647 + seed * 1274126177
        h = (h ^ (h >> 13)) * 1274126177
        return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                out = out + w * corner((a, b, c))
    return out * 2 - 1


def boulder(long, seed, n=72, shape=None) -> Mesh:
    """Lumps, dents and old craters, its middle at the origin. `shape` may still move its points."""
    g = rng(seed)
    u = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4)
    a, b = np.meshgrid(u, u, indexing='ij')
    pts, tris = [], []
    k = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    quads = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
    for axis in range(3):
        for s in (-1, 1):
            q = np.stack([np.full_like(a, s), a * s, b], -1).reshape(-1, 3)
            q = np.roll(q, axis, 1)
            tris.append(np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]) + len(pts) * len(q))
            pts.append(q / np.linalg.norm(q, axis=1, keepdims=True))
    d, t = np.concatenate(pts), np.concatenate(tris)
    r = 1 + 0.34 * noise(d, seed, 0.95) + 0.17 * noise(d, seed + 1, 0.42) + 0.075 * noise(d, seed + 2, 0.19) + 0.03 * noise(d, seed + 3, 0.085) + 0.014 * noise(d, seed + 4, 0.04)
    for _ in range(26):
        c = g.normal(size=3)
        c /= np.linalg.norm(c)
        w = float(g.uniform(0.08, 0.34)) ** 1.15
        x = np.linalg.norm(d - c, axis=1) / w
        r += w * 0.36 * np.where(x < 1, x * x - 1, 0) + w * 0.11 * np.exp(-((x - 1.08) / 0.20) ** 2)
    p = d * r[:, None] * [long / 2, long * 0.36, long * 0.30]
    if shape:
        p = shape(p)
    m = Mesh(p, None, None, t)
    fn = np.cross(m.p[t[:, 1]] - m.p[t[:, 0]], m.p[t[:, 2]] - m.p[t[:, 0]])
    if (fn * m.p[t].mean(1)).sum() < 0:
        m.t = t[:, ::-1]
    m = m.smooth(55).boxmap().mat('nonskid', '#5c554c')
    m.c = m.c * (0.80 + 0.34 * noise(m.p, seed + 9, long * 0.16) + 0.22 * noise(m.p, seed + 10, long * 0.04))[:, None].clip(0.3, 1.4)
    m.uv = m.uv * 0.5
    return m


def rock(name, painted=False, long=90.0, seed=3, n=72):
    """A rock of the Belt."""
    m = boulder(long, seed, n)
    lo, _ = m.bounds()
    m.at(-lo[0], 0, -lo[2])
    return finish(name, 'A rock', [m], (), [])


HULLS = {'hauler': hauler, 'runner': runner, 'cutter': cutter, 'rock': rock, **FRONTIER}
