"""What people hold: a mug, a fork, tools, a tablet, a book, cards, a broom; the tray they eat from, and
the blankets they sleep under. Each is a part of its own that hangs on one hand (blankets: on the hips;
the tray stays where it stands), drawn with the person's own material; the game adds it when they pick
it up.

A thing in the hand is built in the hand's own directions: x towards the thumb, y along the fingers, z out
of the palm, with the wrist at the origin. The fist closes round (0, 0.10, 0.03). Things that must face a
certain way for a hold ("up" on a tablet) take the hold's numbers from src/render/crew/holds.ts.
"""
from __future__ import annotations

import os
import re

import numpy as np

from kit.mesh import Mesh, box, cyl, extrude, lathe, pipe, rrect, slab, sweep

from .human import base, order
from .motion import B, REST
from .parts import FELT, LEATHER, METAL, RUBBER, Part

HOLDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../src/render/crew/holds.ts')
FIST = np.array([0.0, 0.10, 0.031])


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(side):
    """The hand's directions at rest (rows: thumb, fingers, palm), and the wrist."""
    h, m, i, p = (REST[B[f'{n}_{side}']] for n in ('hand', 'middle_01', 'index_01', 'pinky_01'))
    f = unit(m - h)
    n = unit(np.cross(f, i - p)) * (1 if side == 'l' else -1)
    a = np.cross(n, f) if side == 'l' else np.cross(f, n)
    return np.stack([a, f, n]), h


def grip(hold, side):
    """The hand's directions and wrist in one of the game's holds, on the average body."""
    text = open(HOLDS).read()
    body = re.search(rf'\n  {hold}: (.*?)\n  (?:/\*\*|\w+:|\}})', text, re.S).group(1)
    vec = r'\[([-\d., ]+)\]'
    m = re.search(rf"both\(\s*'\w+',\s*{vec},\s*{vec},\s*{vec}", body)
    if m:
        at, f, n = (np.array([float(x) for x in g.split(',') if x.strip()]) for g in m.groups())
        if side == 'r':
            at, f, n = (v * [-1, 1, 1] for v in (at, f, n))
    else:
        name = {'l': 'left', 'r': 'right'}[side]
        m = re.search(rf'{name}: grip\(\s*{vec},\s*{vec},\s*{vec}', body)
        at, f, n = (np.array([float(x) for x in g.split(',') if x.strip()]) for g in m.groups())
    f = unit(f)
    n = unit(n - f * (n @ f))
    a = np.cross(n, f) if side == 'l' else np.cross(f, n)
    return np.stack([a, f, n]), at


def rod(p, q, r, seg=8, r2=None):
    """A round stick from p to q."""
    return pipe([tuple(p), tuple(q)], r, 0, seg) if r2 is None else _taper(p, q, r, r2, seg)


def _taper(p, q, r, r2, seg):
    p, q = np.asarray(p, float), np.asarray(q, float)
    m = lathe([(0, 0), (r, 0.0), (r2, 1.0), (0, 1.0)], seg)
    return m.scale(1, 1, np.linalg.norm(q - p))._rot(_towards(unit(q - p))).at(*p)


def _towards(d, up=(0.13, 0.31, 0.94)):
    """Turns z to direction d."""
    x = unit(np.cross(up, d))
    return np.stack([x, np.cross(d, x), d], 1)


def basis(x, y, z):
    return np.stack([x, y, z], 1).astype(float)


# ---- The things: lists of (mesh, material, colour) in the hand's directions ----------------------


def mug():
    r, h = 0.040, 0.094
    m = lathe([(0, 0.004), (r - 0.007, 0.0), (r - 0.002, 0.004), (r, 0.012), (r, h - 0.003), (r - 0.0015, h), (r - 0.004, h - 0.002), (r - 0.0045, 0.010), (0, 0.009)], 18, 60)
    m += pipe([(-(r - 0.002), 0, h * 0.84), (-(r + 0.030), 0, h * 0.82), (-(r + 0.030), 0, h * 0.18), (-(r - 0.003), 0, h * 0.16)], 0.0052, 0.018, 6)
    drink = cyl(r - 0.005, 0.001, 16, 0).at(0, 0, h * 0.70)
    # Upright when the thumb is up; the hand goes through the handle, the cup is beyond the fingers.
    turn = basis((0, 0.96, 0.28), (0, -0.28, 0.96), (1, 0, 0))
    at = FIST + np.array([-h * 0.5, 0.96 * (r + 0.026), 0.28 * (r + 0.026)])
    return 'r', [(m, LEATHER, 0), (drink, LEATHER, (34, 18, 10))], turn, at


def fork():
    d, side = unit((0.60, 0.79, 0.09)), unit((0.79, -0.60, 0.0))
    up = np.cross(d, side)
    m = slab(-0.0045, 0, -0.0012, 0.0045, 0.115, 0.0012, 0.0008) + slab(-0.0025, 0.11, -0.0011, 0.0025, 0.150, 0.0011, 0.0006) + slab(-0.0115, 0.148, -0.0011, 0.0115, 0.163, 0.0011, 0.0006)
    for k in range(4):
        m += slab(-0.0112 + k * 0.0067, 0.162, -0.0009, -0.0090 + k * 0.0067, 0.196, 0.0009, 0.0004)
    return 'r', [(m, METAL, (196, 198, 200))], basis(side, d, up), np.array([-0.02, 0.045, 0.036])


def _handled(blade, colour):
    """A tool in the fist, pointing out over the index finger."""
    d, side = unit((0.42, 0.90, 0.10)), unit((0.90, -0.42, 0.0))
    up = np.cross(d, side)
    grip_ = lathe([(0, 0), (0.0095, 0.001), (0.0135, 0.012), (0.0125, 0.045), (0.0145, 0.085), (0.0100, 0.102), (0, 0.103)], 12)
    return 'r', [(grip_, RUBBER, colour), *blade], basis(side, np.cross(d, side), d), np.array([-0.030, 0.045, 0.030])


def driver():
    return _handled([(cyl(0.0032, 0.115, 8, 0.001).at(0, 0, 0.10), METAL, (176, 178, 182))], (176, 58, 34))


def knife():
    blade = extrude([(-0.004, 0.0), (0.020, 0.0), (0.021, 0.10), (0.012, 0.155), (-0.003, 0.178)], 0.0016, 0.0005)
    return _handled([(blade.rx(90).at(0, 0.0008, 0.102), METAL, (206, 208, 210))], (40, 38, 36))


def spanner():
    head = extrude([(-0.018, 0.0), (0.018, 0.0), (0.024, 0.018), (0.016, 0.040), (0.007, 0.040), (0.008, 0.020), (-0.008, 0.020), (-0.007, 0.040), (-0.016, 0.040), (-0.024, 0.018)], 0.009, 0.0015)
    m = slab(-0.010, -0.0035, -0.075, 0.010, 0.0035, 0.115, 0.002) + head.rx(90).at(0, 0.0045, 0.112)
    return 'r', [(m, METAL, (150, 152, 156))], basis((0, 0, 1), (0, 1, 0), (1, 0, 0)) @ np.diag([1, 1, 1]), FIST


def ladle():
    m = rod((0, 0, 0.09), (0, 0, -0.20), 0.0045, 7)
    bowl = lathe([(0, 0.0), (0.020, 0.003), (0.032, 0.014), (0.035, 0.026), (0.033, 0.026), (0.030, 0.015), (0.018, 0.005), (0, 0.002)], 14)
    return 'r', [(m, METAL, (190, 192, 194)), (bowl.at(0.02, 0, -0.222), METAL, (190, 192, 194))], basis((0, 1, 0), (0, 0, 1), (1, 0, 0)), FIST


def iron():
    sole = extrude([(-0.055, -0.10), (0.055, -0.10), (0.055, 0.02), (0.030, 0.085), (0.0, 0.115), (-0.030, 0.085), (-0.055, 0.02)], 0.012, 0.002)
    body = extrude([(-0.045, -0.09), (0.045, -0.09), (0.043, 0.02), (0.020, 0.070), (0.0, 0.085), (-0.020, 0.070), (-0.043, 0.02)], 0.045, 0.012).at(0, 0, 0.012)
    bow = pipe([(0, -0.075, 0.05), (0, -0.065, 0.105), (0, 0.055, 0.105), (0, 0.055, 0.05)], 0.011, 0.02, 8)
    # Its nose points to the thumb; the sole is under the palm.
    return 'r', [(sole, METAL, (186, 188, 190)), (body + bow, LEATHER, (52, 74, 92))], basis((0, 1, 0), (1, 0, 0), (0, 0, -1)), FIST + np.array([0, 0, 0.105])


def _level(hold, side):
    """In the hand's directions: across and away from the person, along a thing that lies in the palm."""
    M, _ = grip(hold, side)
    away = M @ np.array([0, 0.25, 1.0])
    away = unit(away * [1, 1, 0])
    return np.array([away[1], -away[0], 0]) * (1 if side == 'r' else -1), away


def tablet():
    right, away = _level('tablet', 'l')
    up = np.cross(right, away)
    m = extrude(rrect(0.245, 0.170, 0.012, 3), 0.008, 0.002)
    glass = extrude(rrect(0.232, 0.157, 0.006, 2), 0.0006, 0).at(0, 0, 0.0078)
    s = 1 if up[2] > 0 else -1
    # Its back rests on palm and fingers, its face looks up out of the hand.
    return 'l', [(m, RUBBER, (30, 32, 35)), (glass, 'screen', (120, 190, 205))], basis(right, away, up * s) if s > 0 else basis(-right, away, -up), np.array([0.012, 0.125, 0.015])


def book():
    M, at = grip('book', 'l')
    n = M[2]
    # The left half lies on the left hand; both halves meet in front of the middle of the body.
    p0 = at + M[1] * 0.105 + n * 0.016
    spine = unit(np.cross(n, (1.0, 0, 0)))
    spine = spine if spine[2] > 0 else -spine
    k = -p0[0]
    across = unit(np.cross(spine, n) if np.cross(spine, n)[0] < 0 else -np.cross(spine, n))
    s0 = p0 + across * (k / across[0])
    out = []
    for half in (1, -1):
        flip = np.array([half, 1, 1.0])
        q = Mesh()
        cover = slab(0, -0.11, 0, 0.150, 0.11, 0.0035, 0.001)
        pages = Mesh()
        prof = [(0.002, 0.003), (0.012, 0.0165), (0.045, 0.0175), (0.10, 0.0145), (0.143, 0.0115), (0.143, 0.003)]
        pages += sweep([(0, -0.104, 0), (0, 0.104, 0)], [(-x, z) for x, z in prof], up=(0, 0, 1), angle=50)
        if pages.p[:, 0].max() < 0.01:
            pages = pages.mirror('x')
        lines = Mesh()
        for i in range(12):
            y = 0.080 - i * 0.0145
            lines += slab(0.022, y - 0.0016, 0.0178, 0.126 - (0.04 if i % 5 == 4 else 0), y + 0.0016, 0.0179, 0)
        T = np.stack([-across * flip, spine, n * flip], 1)
        for mesh, mat, colour in ((cover, LEATHER, 0), (pages, FELT, (222, 214, 196))):
            c = mesh.copy()
            c.p = (c.p @ T.T) + s0
            c.n = c.n @ T.T
            if np.linalg.det(T) < 0:
                c.t = c.t[:, ::-1]
            c.p, c.n = (c.p - at) @ M.T, c.n @ M.T
            out.append((c, mat, colour))
        del q, lines
    return 'l', out, np.eye(3), np.zeros(3)


def cards():
    M, at = grip('cards', 'l')
    pinch = np.array([0.045, 0.118, 0.040])
    face = M @ unit((-0.05, 0.30, -0.95))
    up = M @ np.array([0.1, 1.0, 0.3])
    up = unit(up - face * (up @ face))
    side = np.cross(up, face)
    front, back = Mesh(), Mesh()
    for i in range(5):
        c = extrude(rrect(0.056, 0.086, 0.005, 2), 0.0005, 0).at(0, 0.036, i * 0.0007).rz(24 - i * 12)
        front += c
        back += extrude(rrect(0.050, 0.080, 0.004, 2), 0.0002, 0).rx(180).at(0, 0.036, i * 0.0007 - 0.0001).rz(24 - i * 12)
    return 'l', [(front, FELT, (232, 228, 214)), (back, FELT, (146, 44, 40))], basis(side, up, face), pinch


def _pole(hold, name):
    """A long stick through both fists, down to the floor."""
    M, at = grip(hold, 'r')
    N, bt = grip(hold, 'l')
    p, q = at + FIST @ M, bt + FIST @ N
    d = unit(q - p)
    foot = q + d * (0.10 - q[1]) / d[1]
    top = p - d * 0.22
    return M, at, top, foot, d


def broom():
    M, at, top, foot, d = _pole('broom', 'broom')
    stick = rod(top, foot + d * 0.01, 0.0125, 8)
    ahead = unit(np.array([d[0], 0, d[2]]))
    across = np.array([ahead[2], 0, -ahead[0]])
    T = np.stack([across, ahead, (0, 1, 0)], 1)
    block, hair = box(0.34, 0.055, 0.036, 0.006), Mesh()
    for i in range(17):
        hair += slab(-0.165 + 0.0195 * i, -0.026, -0.075, -0.150 + 0.0195 * i, 0.026, 0.002, 0)
    for m in (block, hair):
        m.p, m.n = m.p @ T.T + foot, m.n @ T.T
        if np.linalg.det(T) < 0:
            m.t = m.t[:, ::-1]
    out = []
    for m, mat, colour in ((stick, LEATHER, (178, 138, 98)), (block, LEATHER, (160, 120, 82)), (hair, FELT, (150, 48, 38))):
        m.p, m.n = (m.p - at) @ M.T, m.n @ M.T
        out.append((m, mat, colour))
    return 'r', out, np.eye(3), np.zeros(3)


ITEMS = {'mug': mug, 'fork': fork, 'driver': driver, 'knife': knife, 'spanner': spanner, 'ladle': ladle, 'iron': iron, 'tablet': tablet, 'book': book, 'cards': cards, 'broom': broom}
SCREEN = 11  # one more material, after parts.LENS


def _part(name, pieces, bone, place):
    """Meshes with material and colour as one part on one bone. Colour 0 is chosen by who holds it."""
    colours, v, n, t, uv, mat, slot = [(128, 128, 128)], [], [], [], [], [], []
    at = 0
    for m, material, colour in pieces:
        m = m.copy()
        m.p, m.n = place(m.p, m.n)
        if colour == 0:
            c = 0
        else:
            if colour not in colours[1:]:
                colours.append(colour)
            c = colours.index(colour, 1)
        v.append(m.p), n.append(m.n), t.append(m.t + at), uv.append(m.uv)
        mat.append(np.full(len(m.p), SCREEN if material == 'screen' else material)), slot.append(np.full(len(m.p), c))
        at += len(m.p)
    v, n, t, uv = np.concatenate(v), np.concatenate(n), np.concatenate(t), np.concatenate(uv)
    # Triangles look the way their normals do.
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    bad = (f * n[t].sum(1)).sum(1) < 0
    t = np.where(bad[:, None], t[:, ::-1], t)
    w = np.zeros((len(v), len(order())))
    w[:, B[bone]] = 1
    p = Part(name, np.zeros((len(v), len(base()[0]))), v, t, uv - np.floor(uv.min(0)), joints_from=w)
    p.uv = np.clip(p.uv, -1.9, 1.9)
    p.mat, p.slot = np.concatenate(mat).astype(int), np.concatenate(slot).astype(int)
    p.n0 = n / np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
    p.dn = None
    p.levels = [p.t] * 3
    p.colours = colours
    p.bone = bone
    return p


def item(name):
    side, pieces, T, at = ITEMS[name]()
    F, wrist = frame(side)

    def place(p, n):
        return (p @ T.T + at) @ F + wrist, n @ T.T @ F

    return _part(f'item-{name}', pieces, f'hand_{side}', place)


def tray():
    """A steel mess tray with somebody's meal: x to the eater's left, y up, z away from them, its middle
    at the origin on the table. The main dish has the colour the game chooses."""
    rng = np.random.default_rng(7)
    W, D, H = 0.35, 0.255, 0.017
    steel, food = Mesh(), []
    steel += extrude(rrect(W - 0.012, D - 0.012, 0.030, 3), 0.0025, 0.0008)
    steel += sweep([(x, y, H - 0.004) for x, y in rrect(W, D, 0.034, 4)] + [(W / 2, D / 2 - 0.034, H - 0.004)], [(-0.010, -0.0125), (-0.0075, -0.0125), (-0.001, 0.002), (0.006, 0.002), (0.006, 0.0035), (-0.003, 0.0035)], caps=False, angle=50)
    # Ribs between the compartments: the big one is at the far side, the cutlery's along the near edge.
    for x0, y0, x1, y1 in ((-0.166, -0.052, 0.166, -0.052), (-0.045, -0.052, -0.045, 0.118), (0.080, -0.052, 0.080, 0.118), (-0.166, 0.038, -0.045, 0.038), (0.080, 0.034, 0.166, 0.034)):
        a, b = np.array([x0, y0]), np.array([x1, y1])
        long = np.linalg.norm(b - a)
        rib = extrude(rrect(long, 0.009, 0.0044, 2), H - 0.006, 0.003).rz(np.degrees(np.arctan2(*(b - a)[::-1])))
        steel += rib.at(*((a + b) / 2), 0.001)

    def mound(r, h, x, y, seg=14, rough=0.0016, stretch=1.0):
        m = lathe([(0, 0), (r, 0.0), (r * 0.93, h * 0.45), (r * 0.66, h * 0.85), (r * 0.3, h), (0, h * 1.02)], seg, 80)
        m.p = m.p + rng.normal(0, rough, m.p.shape) * (m.p[:, 2:] > 0.001)
        return m.scale(stretch, 1, 1).at(x, y, 0.0025)

    food.append((mound(0.058, 0.015, 0.018, 0.034, 18, 0.0012, 0.98), LEATHER, 0))
    lumps = Mesh()
    for _ in range(9):
        t, q = rng.uniform(0, 6.28), rng.uniform(0, 0.042)
        lumps += slab(-rng.uniform(0.007, 0.010), -0.0065, 0, 0.008, 0.0065, 0.010, 0).rz(rng.uniform(0, 90)).at(0.018 + q * np.cos(t), 0.034 + q * np.sin(t), 0.0125)
    food.append((lumps, LEATHER, (150, 84, 44)))
    food.append((mound(0.035, 0.020, -0.105, -0.007, 14, 0.0015, 1.35), LEATHER, (222, 208, 172)))  # mash
    green = Mesh()
    for _ in range(13):
        green += slab(-0.008, -0.004, 0, 0.008, 0.004, 0.008, 0).rz(rng.uniform(0, 90)).at(rng.uniform(-0.148, -0.066), rng.uniform(0.056, 0.102), 0.003 + rng.uniform(0, 0.006))
    food.append((green, LEATHER, (92, 112, 52)))
    roll = lathe([(0, 0), (0.034, 0.002), (0.040, 0.014), (0.032, 0.029), (0.014, 0.037), (0, 0.038)], 14, 80).scale(1.15, 0.85, 1).rz(70).at(0.123, -0.009, 0.0025)
    food.append((roll, LEATHER, (196, 142, 78)))
    cup = lathe([(0, 0), (0.031, 0), (0.034, 0.006), (0.036, 0.062), (0.0345, 0.062), (0.032, 0.008), (0, 0.006)], 16, 50).at(0.124, 0.076, 0.0025)
    water = cyl(0.0335, 0.001, 14, 0).at(0.124, 0.076, 0.047)
    knife = slab(-0.030, -0.099, 0.003, 0.060, -0.088, 0.0055, 0.0010) + slab(0.058, -0.1015, 0.003, 0.150, -0.0855, 0.0044, 0.0006)
    pieces = [(steel, METAL, (158, 162, 164)), (cup, METAL, (176, 180, 182)), (water, LEATHER, (120, 96, 66)), (knife, METAL, (196, 198, 200)), *food]
    # From the table's directions (x right as the eater sees it, y away, z up) to the eater's own.
    T = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    return _part('item-tray', pieces, order()[0], lambda p, n: (p @ T, n @ T))


def blanket(k):
    """The blanket of lying pose `k`, light enough for the game, and its turned-back sheet."""
    from .gear import grid
    from .lod import simplify
    from .lying import blanket as cover, poses, to_rest
    from .parts import tri_normals

    G, hips = poses()[f'lie-{k}']
    out = []
    ao = []
    for (p, open_), colour, most in zip(cover(f'lie-{k}'), (0, (214, 211, 202)), (3000, 640)):
        v, t, uv = grid(p)
        n = tri_normals(v, t)
        if n[:, 1].mean() < 0:
            t, n = t[:, ::-1], -n
        out.append((Mesh(v, n, uv, simplify(v, n, t, most)), FELT, colour))
        ao.append(open_.ravel())
    part = _part(f'item-blanket-{k}', out, 'pelvis', lambda p, n: (to_rest(G, hips, p, 'pelvis'), n @ G[B['pelvis']]))
    part.ao = np.concatenate(ao)
    return part
