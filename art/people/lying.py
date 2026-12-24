"""People in bed: three ways to lie, and a blanket drawn over each: thick cloth that rounds off what is under it,
falls to the mattress close beside the body and is tucked in at the edges of the bed.

A lying person's own space has its origin in the middle of the bed on top of the mattress: y up, z towards
the feet, and x to their left when they lie on their back.
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from people.motion import ARMS, B, BONES, LEGS, PARENT, REST, between, follow, turn  # noqa: E402
from people.parts import joint_weights  # noqa: E402
from people.shapes import average_body  # noqa: E402

# How far above the mattress's middle the top of the head lies: the pillow is under it.
CROWN = -0.88
SINK = 0.018
X, Y, Z = np.eye(3)


def _under(names):
    """These bones and all they carry."""
    out = {B[n] for n in names}
    for i, p in enumerate(PARENT):
        if p in out:
            out.add(i)
    return sorted(out)


def _turn(G, bone, axis, deg):
    G[_under([bone])] = turn(axis, np.radians(deg)) @ G[_under([bone])]


def _limb(G, hips, names, target, pole, straight=False):
    """Brings a wrist or an ankle somewhere; `straight`: the hand goes on in line with the forearm."""
    from people.motion import reach

    G = reach(G[None], hips[None], names, np.asarray(target, float)[None], np.asarray(pole, float)[None])[0]
    if straight:
        # Laid flat where it would dip into the mattress.
        way = G[B[names[1]]] @ (REST[B[names[2]]] - REST[B[names[1]]])
        flat = way * [1, 0, 1] if way[1] < 0 and target[1] < 0.15 else way
        G[_under([names[2]])] = between(way, flat) @ G[B[names[1]]]
    return G


@lru_cache
def poses():
    """name: (turns of all bones, place of the hips)."""
    out = {}
    for name, side in (('lie-1', 0), ('lie-2', -1), ('lie-3', 1)):
        G = np.tile(np.eye(3), (len(BONES), 1, 1))
        if side == 0:
            # On the back: head a little up on the pillow and to one side.
            _turn(G, 'neck_01', X, 9), _turn(G, 'head', X, 9), _turn(G, 'neck_01', Y, 10), _turn(G, 'head', Y, 14)
        else:
            _turn(G, 'spine_02', X, 8), _turn(G, 'neck_01', X, 7), _turn(G, 'head', X, 5)
        R = turn(X, np.radians(-90.0))
        if side:
            R = turn(Z, np.radians(-side * 54.0)) @ R
        G = R @ G
        G[0] = np.eye(3)  # the hips carry the turn, not the point on the floor
        # The trunk rests on the mattress, the head on its pillow.
        v = skin_at(G, np.zeros(3))
        w = joint_weights()[_body()]
        trunk = w[:, _trunk()].sum(1) > 0.7
        hips = np.array([0.0, -SINK - v[trunk, 1].min(), CROWN - v[:, 2].min()])
        front = np.array([-1.0 if side < 0 else 1.0, 0, 0])
        if side:
            hips -= front * 0.07 + [v[trunk][v[trunk, 1] < v[trunk, 1].min() + 0.1][:, 0].mean(), 0, 0]
        P = follow(G[None], hips[None])[0]
        for s, k in (('l', 1), ('r', -1)):
            sh, hip = P[B[f'upperarm_{s}']], P[B[f'thigh_{s}']]
            if side == 0:
                arm = [k * 0.27, 0.07, sh[2] + 0.45] if s == 'l' else [-0.05, 0.225, sh[2] + 0.34]
                G = _limb(G, hips, ARMS[s], arm, [k, 0.0, 0.15], True)
                ankle = [k * 0.10, 0.055, hip[2] + 0.80] if s == 'l' else [k * 0.17, 0.055, hip[2] + 0.74]
                G = _limb(G, hips, LEGS[s], ankle, [k * 0.9, 1, 0])
                _turn(G, f'foot_{s}', X, 32), _turn(G, f'foot_{s}', Z, -k * 24)
            else:
                low = (side < 0) == (s == 'r')
                arm = np.array([0, 0.05 if low else 0.10, sh[2] + (0.10 if low else 0.30)]) + front * (0.24 if low else 0.10) + [sh[0], 0, 0]
                G = _limb(G, hips, ARMS[s], arm, front * 0.5 + Z + Y * 0.5, True)
                ankle = np.array([hip[0], 0.045 if low else 0.10, hip[2] + (0.66 if low else 0.56)]) + front * (0.16 if low else 0.20)
                G = _limb(G, hips, LEGS[s], ankle, front + Z * 0.2)
                _turn(G, f'foot_{s}', front * [0, 0, 0] + [0, 1, 0], 18 * side)
        out[name] = (G, hips)
    return out


@lru_cache
def _trunk():
    return [B[n] for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'thigh_r', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r')]


def skin_at(G, hips, x=None, w=None):
    """The average body's skin (or other corners with their joints) in a pose."""
    if x is None:
        x, w = average_body()[_body()], joint_weights()[_body()]
    at = follow(G[None], np.asarray(hips, float)[None])[0]
    out = np.zeros_like(x)
    for j in range(len(BONES)):
        k = w[:, j] > 0
        if k.any():
            out[k] += w[k, j, None] * ((x[k] - REST[j]) @ G[j].T + at[j])
    return out


@lru_cache
def _body():
    from people.human import base

    _, f, _, _, fg = base()
    return np.unique(f[fg == 'body'])


def to_rest(G, hips, x, bone):
    """Back from the pose to the rest shape, for something that hangs on one bone."""
    at = follow(G[None], np.asarray(hips, float)[None])[0]
    return (x - at[B[bone]]) @ G[B[bone]] + REST[B[bone]]


def _soft(y, n, grow=True):
    """Rounded off over `n` cells; `grow`: spread first, so that high points stay as high."""
    from scipy.ndimage import gaussian_filter, maximum_filter

    return gaussian_filter(maximum_filter(y, 2 * n + 1) if grow else y, n * 0.85, mode='nearest')


WIDE, END = 0.745, 0.965  # the blanket: how wide (clear of the bunk's curtain), and where its foot end is
FROM = CROWN + 0.32  # the blanket's upper edge: at the shoulders


@lru_cache
def blanket(name):
    """The blanket, and the sheet turned back over its edge: for each its corners (rows from the shoulders to
    the feet, columns across, 3) and how open they are to the light."""
    from people import gear
    from people.parts import cloth

    G, hips = poses()[name]
    # What is under it: the clothed body, and the hands and feet.
    under = [skin_at(G, hips, p.at(), p.weights()) for p in (cloth('suit', 'suit', tucked=True), gear.boots())] + [skin_at(G, hips)]
    v = np.concatenate(under)
    nx, nz = 56, 106
    gx, gz = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1) * WIDE, np.linspace(FROM, END, nz + 1))
    dx, dz = WIDE / nx, (END - FROM) / nz
    floor = np.zeros(gx.shape)
    for ox in (-1, 0, 1):
        for oz in (-1, 0, 1):
            i = np.round((v[:, 2] + oz * 0.012 - FROM) / dz).astype(int)
            j = np.round((v[:, 0] + ox * 0.012) / dx + nx / 2).astype(int)
            ok = (i >= 0) & (i <= nz) & (j >= 0) & (j <= nx)
            np.maximum.at(floor, (i[ok], j[ok]), v[ok, 1])
    floor = np.maximum(floor + 0.012, 0.060)  # over the made bed
    edge = np.clip((WIDE / 2 - np.abs(gx)) / 0.035, 0, 1)
    foot = np.clip((END - gz) / 0.04, 0, 1)
    rim = np.minimum(edge, foot)
    # A thick blanket rounds off knees, elbows and feet; and weighs them down, more so away from the shoulders,
    # where the body shows. (What is under it isn't drawn.)
    press = 1 - 0.30 * np.clip((gz - FROM - 0.05) / 0.35, 0, 1) ** 0.8
    floor = 0.060 + (_soft(floor, 3) - 0.060) * press
    # Low towards the edges, where the curtain hangs.
    floor = np.minimum(floor, 0.075 + 2.1 * (WIDE / 2 - np.abs(gx)))
    # Cloth under tension: every point as high as its neighbours pull it, less its weight.
    y = np.full(gx.shape, floor.max())
    for _ in range(900):
        p = np.pad(y, 1, mode='edge')
        y = np.maximum((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4 - 0.00115, floor)
        y = np.where(rim < 0.03, 0.0, y)
    y = np.where(rim < 1, y, _soft(y, 2, False))
    # Folds: fine creases everywhere, and bigger ones that run down the slopes to the edge.
    g = np.random.default_rng({'lie-1': 4, 'lie-2': 7, 'lie-3': 9}[name])
    loose = np.clip((y - floor) / 0.02, 0, 1)
    slope = np.clip(np.abs(np.gradient(y, dx, axis=1)), 0, 1.6)
    folds = np.zeros(gx.shape)
    for k in range(5):
        a, f, q = g.uniform(-0.6, 0.6), g.uniform(38, 75), g.uniform(0, 6.3)
        way = gz * np.cos(a) + np.abs(gx) * np.sin(a) * np.sign(g.uniform(-1, 1)) + 0.03 * np.sin(gx * 9 + q * 2) + 0.02 * np.sin(gz * 7 + q)
        folds += np.abs(np.sin(way * f + q)) ** 0.6 * g.uniform(0.5, 1)
    folds = (folds / 5 - 0.35) * (0.007 + 0.015 * np.minimum(slope, 1)) * (0.35 + 0.65 * loose)
    for k in range(4):
        a, f, q = g.uniform(0, 3.1), g.uniform(60, 120), g.uniform(0, 6.3, 2)
        folds += 0.0016 * np.sin((gz * np.cos(a) + gx * np.sin(a)) * f + q[0] + 2 * np.sin(gz * 13 + gx * 8 + q[1])) * (0.4 + loose)
    y = y + np.clip(folds, -0.004, None) * np.clip(rim * 2, 0, 1)
    y = np.where(rim < 0.999, y * rim**0.5 - 0.045 * (1 - rim), y)
    p = np.stack([gx, y, gz], -1)
    # Valleys between folds are darker.
    soft = y
    for _ in range(14):
        q = np.pad(soft, 1, mode='edge')
        soft = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4
    shade = np.clip(0.80 + (y - soft) / 0.012 * 0.30, 0.35, 1) * (0.72 + 0.28 * np.clip(rim, 0, 1))
    # The sheet turned back over the edge, a little wavy.
    rows = 11
    turned = p[:rows].copy()
    turned[..., 1] += 0.016 + 0.006 * np.sin(np.linspace(0, np.pi, rows))[:, None]
    turned[..., 2] += 0.008 * np.sin(gx[:rows] * 14 + 1) * np.linspace(0, 1, rows)[:, None] - 0.012
    turned[-1, :, 1] -= 0.012
    turned[0, :, 1] -= 0.02
    return (p, shade), (turned, np.clip(shade[:rows] + 0.1, 0.5, 1))


if __name__ == '__main__':
    for nm in poses():
        (q, _), _ = blanket(nm)
        print(f'{nm}: hips {poses()[nm][1].round(2)}, blanket up to {q[..., 1].max():.2f} m, by its edges {q[:, [2, -3], 1].max():.2f} m')
