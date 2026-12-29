"""Everyone else out here: a hauler that has been mended too often, a smuggler's runner, our own
boarding cutter under way, and the rocks of the Belt. The big things are in frontier.py. Which of them
the game needs, and the names painted on them, are in content/vessels.yaml.
"""
from __future__ import annotations

import math

import numpy as np

from kit.mesh import Mesh, bar, cyl, extrude, slab
from kit.parts import mouth, rng
from props.hangar import cutter as boat
from ships.frontier import HULLS as FRONTIER
from ships.hull import (
    DEEP, GUTS, HULL_DARK, WARM, Hull, Shell, collar, emitter, ends, finish, gallery, hatch, jets, lens, mark, mix, nav_light, on, plates, shade, trench, vent,
)

FACETS = ('stbd', 'stbd_up', 'deck', 'port_up', 'port', 'port_low', 'belly', 'stbd_low')
BIG = ('stbd', 'port', 'deck', 'belly')

# Freight goes in pods with six sides, which lock round a spine and against each other like a honeycomb:
# from a pod's middle to its flats, and from the middle of one to the next.
SIX = ('stbd_low', 'stbd_up', 'top', 'port_up', 'port_low', 'bottom')
POD, STEP = 1.72, 3.62


def hexagon(a, y=0.0, z=0.0) -> list:
    """Six corners round a point, `a` from there to each flat; one flat is on top."""
    r = a / math.cos(math.pi / 6)
    return [(y + r * math.cos(math.pi / 3 * i), z + r * math.sin(math.pi / 3 * i)) for i in range(-1, 5)]


def six(x0, x1, a, z=0.0) -> Shell:
    return Shell(SIX, [(x, [(0, *c) for c in hexagon(a, 0, z)]) for x in (x0, x1)])


def across(outline, x, thick, holes=(), bevel=0.06) -> Mesh:
    """A plate that stands across a ship from `x` aft; its outline is (to starboard, up)."""
    return extrude(outline, thick, bevel, holes=holes).rx(90).rz(90).at(x, 0, 0)


def cargo(tint, seed, long=11.9, a=POD) -> Mesh:
    """A cargo pod along X, its middle at the origin: a dented skin, steel along its edges, a lock at either end."""
    k, hull = long / 2, six(-long / 2, long / 2, a)
    p = [hull.core(0.14, '#23282a')]
    for i, f in enumerate(SIX):
        p += plates(hull.side(f), 0.62 - k, k - 0.62, 0.05, 0.95, 1, (2.4, 4.4), seed + i, 0.13, 0.05, tint, rough=0.03, odd=0.10, bevel=0.03)
    for c in hexagon(a):
        p.append(bar([(0.6 - k, *c), (k - 0.6, *c)], 0.17, 0.17, r=0.02).mat('paint_worn', shade(tint, -0.2)).worn(1.5))
    for x in (-k, k - 0.62):
        p.append(across(hexagon(a + 0.05), x, 0.62, [hexagon(a * 0.74)], 0.07).mat('paint_worn', shade(tint, -0.12)).worn(1.4))
        p.append(across(hexagon(a * 0.72), x + 0.26, 0.10).mat('paint_worn', HULL_DARK))
    for i, f in enumerate(('stbd_low', 'stbd_up', 'port_up', 'port_low')):
        if a > 1:
            p.append(mark(f'number:{seed % 8 + 1}', hull.side(f), k * (0.55 if i % 2 else -0.55), 0.5, h=0.95, out=0.03, tint='#c9c7ba'))
        p.append(on(slab(-0.14, -0.05, 0, 0.14, 0.05, 0.05, 0).glow('#7dffb0', 2.5, 'night'), hull.side(f), k - 1.0, 0.5, 0.02))
    return Mesh.join(p)


def hauler(name, painted=False):
    """An independent freighter, 74 m: a blunt cabin with a slit to see by, a spine with cargo pods locked
    round it, a big drive to starboard and, since she lost the other one, two small ones to port."""
    Z, paint, stripe, grey = 7.4, '#5d5643', '#26474a', '#4a5153'
    ring = lambda a, b, c, d: [a, b, c, *((q[0], -q[1], q[2]) for q in (c, b, a, d)), d]
    cab = Shell(FACETS, [
        (0.0, ring((0.2, 2.9, 5.9), (0.3, 2.7, 7.1), (0.9, 1.9, 7.9), (0.7, 2.0, 5.1))),
        (4.8, ring((0, 5.0, 5.3), (0, 4.8, 8.6), (0, 3.0, 10.9), (0, 3.3, 3.5))),
        (13.6, ring((0, 5.2, 5.2), (0, 5.0, 8.8), (0, 3.1, 11.3), (0, 3.4, 3.2))),
        (15.6, ring((0, 4.2, 5.7), (0, 4.0, 8.4), (0, 2.6, 10.4), (0, 2.7, 4.1))),
    ])
    aft = Hull([(55.0, 3.2, 4.4, 10.4, 0.9, 0.9), (57.0, 4.3, 3.3, 11.5, 1.4, 1.5), (65.0, 4.3, 3.3, 11.5, 1.4, 1.5), (68.0, 3.1, 4.4, 10.4, 1.0, 1.1)])
    patched = dict(thick=0.3, gap=0.07, rough=0.05, bevel=0.05, close=True)
    # The same height on both sides, though facets are counted up to starboard and down to port.
    t = lambda f, q: q if f.startswith('stbd') else 1 - q
    p = [cab.core(0.4, DEEP), aft.core(0.4, DEEP), *ends(cab.ring(0), -1, shade(paint, -0.1), thick=0.3, bevel=0.05), *ends(cab.ring(15.6), 1, grey, thick=0.3, bevel=0.05)]
    slit, side = (2.35, 3.75, 0, 1), (7.0, 11.6)
    for k, f in enumerate(FACETS):
        holes = [slit] if f == 'deck' or 'up' in f else []
        if 'up' in f:
            holes.append((*side, *sorted((t(f, 0.24), t(f, 0.66)))))
        for i, (x0, x1, tint) in enumerate(((0.05, 12.2, paint), (12.2, 13.6, stripe), (13.6, 15.55, grey))):
            p += plates(cab.side(f), x0, x1, 0, 1, 2 if f in BIG and i == 0 else 1, (2.6, 5.2), 210 + 10 * i + k, tint=tint if f != 'belly' else HULL_DARK, holes=holes, odd=0.24 if i == 0 else 0, **patched)
        p += plates(aft.side(f), 55.05, 67.95, 0, 1, 2 if f in BIG and f != 'deck' else 1, (2.6, 5.0), 250 + k, tint=mix(paint, grey, 0.75), holes=[(57.6, 64.4, 0.10, 0.90)] if f == 'deck' else (), odd=0.30, **patched)
        if 'up' in f:
            p.append(on(gallery(4, 1.05, 0.74, 0.55, dark=(1, 3) if f == 'port_up' else (0, 1, 3), strength=1.6).scale(1, 1, 0.5), cab.side(f), 9.3, t(f, 0.45), -0.12, (0, 0, 1)))
    for i, y in enumerate(np.arange(-3.44, 3.5, 0.86)):  # what the pilot sees by
        f = 'deck' if abs(y) < 2.4 else 'stbd_up' if y > 0 else 'port_up'
        q = slab(-0.44, -0.35, 0, 0.44, 0.35, 0.05, 0)
        p.append(on(q.mat('mirror') if i in (1, 6) else q.glow(WARM, 1.5, 'night'), cab.side(f), *cab.side(f).find(3.05, y, 1), -0.24))
    if painted:
        for f in ('port', 'stbd'):
            p.append(mark(f'name:{name}', cab.side(f), 9.7, t(f, 0.62), h=1.10, out=0.05, tint='#d8d4c4'))
            p.append(mark(f'port:{name}', cab.side(f), 9.7, t(f, 0.26), h=0.55, out=0.05, tint='#d8d4c4'))
    # The way in on the port side, where a boat docks, with a lamp over it; what she sees and hears with.
    p.append(on(collar().scale(0.82), cab.side('port'), 4.6, 0.5, 0.0, (0, 0, 1)) + on(hatch(1.0, 1.8), cab.side('stbd'), 4.8, 0.5, 0.05, (0, 0, 1)))
    p.append(on(slab(-0.7, -0.10, 0, 0.7, 0.10, 0.20, 0.04).mat('paint_worn', HULL_DARK) + slab(-0.6, -0.12, 0.05, 0.6, -0.10, 0.15, 0).glow('#fff1d8', 8, 'night'), cab.side('port_up'), 4.7, 0.86, 0.0, (0, 0, 1)))
    p += [on(lens(0.30, 0.35), cab.side('deck'), 1.55, q, 0.0) for q in (0.3, 0.7)]
    p += [on(emitter().scale(0.5), cab.side('deck'), 6.6, 0.5, 0.0), on(vent(1.6, 1.1), cab.side('deck'), 9.4, 0.32, 0.02), on(hatch(1.1, 1.1), cab.side('deck'), 9.4, 0.72, 0.02)]
    for h, x in ((cab, 14.5), (aft, 65.9)):
        p += [on(jets().scale(0.55), h.side(f), x, 0.5, 0.0) for f in ('stbd_up', 'port_up', 'stbd_low', 'port_low')]
    # The spine, and what holds the pods.
    spine = six(14.6, 56.4, 1.52, Z)
    p.append(spine.core(0.25, DEEP))
    for k, f in enumerate(SIX):
        p += trench(spine.side(f), 15.0, 56.0, 0.10, 0.90, 270 + k, 0.25, 1.4, 1.3, GUTS) if k % 2 == 0 else plates(spine.side(f), 14.65, 56.35, 0, 1, 1, (3, 6), 270 + k, 0.2, 0.06, '#3d4548', odd=0.15, rough=0.04)
    locks = [(STEP * math.cos(math.radians(30 + 60 * i)), Z + STEP * math.sin(math.radians(30 + 60 * i))) for i in range(6)]
    for x in (16.4, 29.0, 41.6, 54.2):
        p.append(across(hexagon(2.0, 0, Z), x - 0.5, 1.0, [hexagon(1.3, 0, Z)], 0.10).mat('paint_worn', '#5d6466').worn(1.4))
        for i, (y, z) in enumerate(locks):
            p.append(bar([(x, y * 0.45, Z + (z - Z) * 0.45), (x, y, z)], 0.62, 0.62, r=0.06).mat('paint_worn', '#5d6466').worn(1.4))
            p.append(bar([(x, y, z), (x, *locks[(i + 1) % 6])], 0.34, 0.34, r=0.04).mat('paint_worn', '#5d6466').worn(1.4))
            p.append(cyl(0.74, 1.3, 18, 0.10).ry(90).at(x - 0.65, y, z).mat('paint_worn', '#7d6a3c').worn(1.5))
    # Her cargo: three bays of six, some sold, some lost.
    g = rng(31)
    colours = ['#6b5a35', '#435145', '#3d4b5c', '#5a4739', '#74746c', '#4e5456', '#524f33']
    for k in range(3):
        for i, (y, z) in enumerate(locks):
            c = shade(colours[int(g.integers(len(colours)))], float(g.uniform(-0.08, 0.05)))
            if (k, i) not in {(0, 4), (0, 0), (1, 2), (2, 3), (2, 0), (2, 5)}:
                p.append(cargo(c, 280 + 10 * k + i).at(22.7 + 12.6 * k, y, z))
    # What sheds her heat: fins in the roof of the drive section, three of them gone.
    for i, x in enumerate(np.arange(57.9, 64.2, 0.46)):
        if i not in (8, 9, 11):
            p.append(bar([aft.side('deck').at(x, 0.12, 0.10), aft.side('deck').at(x, 0.88, 0.10)], 0.13, 0.6, r=0.03).mat('paint_worn', '#2b3335'))
    p += trench(aft.side('deck'), 57.65, 64.35, 0.11, 0.89, 300, 0.35, 1.0, 0.6, GUTS)
    p += ends(np.insert(aft.ring(aft.st[-1]), 0, 68.0, 1), 1, HULL_DARK, thick=0.3, bevel=0.05)
    p += [mouth(1.5, 1.8, '#ffd2a0', 5).ry(90).at(68.35, 0, Z + q) for q in (-1.4, 1.4)]
    # Her drives.
    lamps = [((4.7, -5.5, 9.0), (0.5, 0, 0), (0, -0.3, 0.12), '#fff1d8', 12, 1)]
    one = Hull([(55.6, 0.9, 6.4, 8.4, 0.35, 0.35), (59.4, 2.1, 5.2, 9.6, 0.8, 0.8), (71.6, 2.3, 5.0, 9.8, 0.9, 0.9), (73.2, 2.0, 5.3, 9.5, 0.8, 0.8)], 7.3)
    other = lambda z: Hull([(59.0, 0.7, z - 0.7, z + 0.7, 0.3, 0.3), (61.2, 1.55, z - 1.55, z + 1.55, 0.6, 0.6), (70.0, 1.65, z - 1.65, z + 1.65, 0.7, 0.7), (71.2, 1.4, z - 1.4, z + 1.4, 0.6, 0.6)], -6.5)
    for h, y, z, w, tint, r, seed in ((one, 7.3, Z, 3.9, paint, None, 310), (other(5.3), -6.5, 5.3, 2.7, '#46535c', 1.25, 320), (other(9.5), -6.5, 9.5, 2.7, '#46535c', 1.25, 330)):
        x0, x1 = h.st[0][0], h.st[-1][0]
        p += [h.core(0.25, DEEP), mouth(w, w, '#ffd2a0', 7, r=r).ry(90).at(x1 + (0.45 if h is one else 0.75), y, z)]
        for k, f in enumerate(FACETS):
            for a, b, c in ((x0 + 0.03, x0 + 9.4, tint), (x0 + 9.4, x0 + 10.4, stripe if h is one else tint), (x0 + 10.4, x1 - 0.03, tint)):
                p += plates(h.side(f), a, b, 0, 1, 1, (2.4, 5.0), seed + k, tint=c, odd=0.16, **{**patched, 'thick': 0.2})
        p.append(slab(61.5, min(y * 0.55, y * 0.78), z - 0.7, 67.0, max(y * 0.55, y * 0.78), z + 0.7, 0.2).mat('paint_worn', HULL_DARK).worn(1.3))
        lamps.append(((x1 + 1.0, y, z), (0, w * 0.35, 0), (0, 0, w * 0.35), '#ffd2a0', 30, 0))
    p += [on(nav_light(c, 6), cab.side(f), 12.9, t(f, 0.86)) for f, c in (('stbd', '#4dff86'), ('port', '#ff3a2e'))]
    return finish(name, 'A freighter', p, lamps)


def runner(name, painted=False):
    """A smuggler's boat: small, dark, all engine, whatever was painted on her ground off."""
    dark = '#272d30'
    body = Hull([(0, 0.55, 2.5, 3.1, 0.15, 0.2), (6.5, 1.9, 1.7, 4.2, 0.6, 0.9), (13.0, 3.0, 1.2, 5.0, 1.0, 1.4), (21.0, 3.1, 1.2, 5.1, 1.0, 1.4), (23.6, 2.4, 1.6, 4.6, 0.9, 1.2)])
    skin = dict(thick=0.2, gap=0.05, mat='paint', rough=0.05, bevel=0.04, close=True)
    p = [body.core(0.25, '#15191b'), *ends(np.insert(body.ring(body.st[-1]), 0, 23.6, 1), 1, dark, thick=0.2, bevel=0.04)]
    for k, f in enumerate(FACETS):
        holes = [(13.6, 20.8, 0.30, 0.70), (6.9, 7.9, 0, 1)] if f == 'deck' else [(6.9, 7.9, 0, 1)] if 'up' in f else []
        p += plates(body.side(f), 0.05, 23.55, 0, 1, 2 if f in BIG else 1, (1.8, 4.0), 310 + k, tint=dark, odd=0.07, holes=holes, **skin)
    p += trench(body.side('deck'), 13.65, 20.75, 0.31, 0.69, 330, 0.3, 1.1, 1.6, GUTS)
    # A slit to see by, all round; a pale patch where a number was.
    for f, n in (('port_up', 1), ('deck', 3), ('stbd_up', 1)):
        for i in range(n):
            p.append(on(slab(-0.16, -0.36, 0, 0.16, 0.36, 0.03, 0).glow('#ffcf8a', 0.9, 'night'), body.side(f), 7.4, (i + 0.5) / n, -0.15))
    for f in ('stbd', 'port'):
        q = slab(-1.7, -0.42, 0, 1.7, 0.42, 0.012, 0).mat('steel') + slab(-1.0, -0.52, 0, 0.7, -0.35, 0.012, 0).mat('steel')
        p += [on(q, body.side(f), 15.0, 0.5, 0.055, (0, 0, 1)), on(hatch(0.9, 1.5), body.side(f), 11.4, 0.5, 0.04, (0, 0, 1))]
    # Two drives meant for something three times her size, on short pylons.
    for s in (-1, 1):
        pod = Hull([(9.6, 0.7, 2.5, 3.9, 0.3, 0.3), (11.8, 1.5, 1.7, 4.7, 0.7, 0.7), (26.6, 1.7, 1.5, 4.9, 0.8, 0.8), (28.5, 1.4, 1.8, 4.6, 0.6, 0.6)], s * 5.6)
        p.append(pod.core(0.2, '#15191b'))
        out = 'stbd' if s > 0 else 'port'
        for k, f in enumerate(FACETS):
            p += plates(pod.side(f), 9.65, 28.45, 0, 1, 1, (2.2, 4.6), 340 + 10 * s + k, tint=shade(dark, 0.06), odd=0.08, holes=[(13.0, 23.0, 0.28, 0.72)] if f == out else (), **skin)
        p += trench(pod.side(out), 13.05, 22.95, 0.29, 0.71, 350, 0.18, 0.9, 1.2, GUTS)
        for x in (12.8, 20.0):
            p.append(slab(x, min(s * 2.7, s * 4.4), 2.7, x + 2.8, max(s * 2.7, s * 4.4), 3.6, 0.12).mat('paint_worn', HULL_DARK).worn(1.3))
        p += [mouth(2.8, 2.8, '#ffb877', 9).ry(90).at(28.8, s * 5.6, 3.2), mouth(1.0, 1.3, '#ffb877', 6).ry(90).at(23.95, s * 1.1, 3.1)]
    # What she carries hangs beneath, in clamps: two pods nobody declared.
    for x, c in ((13.6, '#4e5a48'), (18.6, '#5a5442')):
        p.append(cargo(c, 360 + int(x), 4.6, 0.86).at(x + 0.6, 0, 0.15))
        p += [slab(x + q, -0.5, 0.7, x + q + 0.5, 0.5, 1.5, 0.05).mat('paint_worn', HULL_DARK).worn(1.3) for q in (-0.9, 1.6)]
    p.append(vent(1.2, 0.8).at(10.6, 0, 4.75))
    lamps = [((29.3, s * 5.6, 3.2), (0, 0.8, 0), (0, 0, 0.8), '#ffb877', 22, 0) for s in (-1, 1)]
    return finish(name, 'A fast boat', [Mesh.join(p).worn(0.3)], lamps)


def cutter(name, painted=False):
    """The boat from our hangar, under way: her hatch shut, her legs in, her drives burning."""
    m, _ = boat(shut=True)
    lamps = [((3.75, s * 1.40, 2.12), (0, 0.16, 0), (0, 0, 0.16), '#bfe0ff', 60, 0) for s in (-1, 1)]
    return finish(name, 'A boarding cutter', [m.at(4.4, 0, 0)], [((x + 4.4, y, z), *rest) for (x, y, z), *rest in lamps])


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
