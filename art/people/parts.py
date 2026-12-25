"""The pieces people are put together from: skin, eyes, teeth, clothes, boots, hats. Each piece hangs
on the base mesh (every corner is a weighted mix of base-mesh corners plus an offset), so it follows
every body shape and every joint by itself.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

import numpy as np
import scipy.sparse as sp

from .human import DATA, base, group, joints, order
from .pattern import WORK, layout, pattern, relax, subdivide, subdivide_corners
from .shapes import average_body, deltas

# What a corner is made of; the game's shader switches on it.
SKIN, CLOTH, LEATHER, METAL, EYE, MOUTH, HAIR, CARDS, FELT, RUBBER, LENS = range(11)
# Whose colour it takes: filled in per person when they are put together.
SLOTS = ('skin', 'hair', 'main', 'trim', 'second', 'legs', 'boots', 'metal', 'white', 'dark', 'eyes')


@lru_cache
def joint_weights() -> np.ndarray:
    """How much each joint moves each corner of the base mesh: (corners, 53)."""
    w = json.load(open(f'{DATA}/rigs/standard/weights.game_engine.json'))
    w = w.get('weights', w)
    names = order()
    out = np.zeros((len(base()[0]), len(names)))
    for n, rows in w.items():
        i, x = zip(*rows) if rows else ((), ())
        out[list(i), names.index(n)] = x
    return out / np.maximum(1e-9, out.sum(1, keepdims=True))


def tri_normals(p, t):
    n = np.zeros_like(p)
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    for k in range(3):
        np.add.at(n, t[:, k], f)
    return n / np.maximum(1e-12, np.linalg.norm(n, axis=1, keepdims=True))


def quads_to_tris(q):
    t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    return t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]


class Part:
    """`on`: sparse (corners, base corners). `off`: what is added to that. `t`: triangles."""

    def __init__(self, name, on, off, t, uv, mat=CLOTH, slot='main', soft=0, joints_from=None):
        self.name, self.on, self.off, self.t = name, sp.csr_matrix(on), np.asarray(off, float), np.asarray(t, int)
        n = self.on.shape[0]
        self.uv = np.asarray(uv, float)
        self.mat = np.broadcast_to(np.asarray(mat), n).astype(int).copy()
        s = [slot] * n if isinstance(slot, str) else slot
        self.slot = np.array([SLOTS.index(x) for x in s])
        self.ao = np.ones(n)
        self.soft = soft  # rounds of smoothing before the normals are taken (folds are in the texture)
        self.w = None if joints_from is None else joints_from
        self.levels = None

    def __add__(self, o):
        n = self.on.shape[0]
        p = Part(self.name, sp.vstack([self.on, o.on]), np.vstack([self.off, o.off]), np.vstack([self.t, o.t + n]), np.vstack([self.uv, o.uv]))
        p.mat, p.slot, p.ao = (np.concatenate([getattr(self, k), getattr(o, k)]) for k in ('mat', 'slot', 'ao'))
        p.soft = self.soft
        p.w = np.vstack([self.weights(), o.weights()])
        p.n0 = np.vstack([self.normals(), o.normals()])
        p.dn = {k: np.vstack([self.normal_change(k), o.normal_change(k)]) for k in all_deltas()}
        return p

    def at(self, v=None):
        return self.on @ (average_body() if v is None else v) + self.off

    def weights(self):
        return self.on @ joint_weights() if self.w is None else self.w

    @property
    def weld(self):
        """Corners in the same place (split only by texture seams) count as one."""
        if not hasattr(self, '_weld'):
            _, self._weld = np.unique(np.round(self.at() / 2e-5).astype(np.int64), axis=0, return_inverse=True)
            self._weld = self._weld.reshape(-1)
        return self._weld

    def normals(self, p=None):
        if p is None and getattr(self, 'n0', None) is not None:
            return self.n0
        p = self.at() if p is None else p
        k = self.weld
        m = k.max() + 1
        c = np.bincount(k, minlength=m)
        q = np.stack([np.bincount(k, p[:, i], m) / c for i in range(3)], 1)
        t = k[self.t]
        if self.soft:
            q = relax(q, np.c_[t, t[:, 2]], m, self.soft, rim=True)
        n = tri_normals(q, t)[k]
        return n

    def normal_change(self, name):
        if getattr(self, 'dn', None) is not None:
            return self.dn[name]
        d = self.on @ all_deltas()[name]
        if np.abs(d).max() < 5e-5:
            return np.zeros_like(d)
        # Taken at a third of the shape's strength: closer to what a mix of shapes does.
        s = 0.33
        return (self.normals(self.at() + d * s) - self.normals()) / s


@lru_cache
def all_deltas() -> dict[str, np.ndarray]:
    return {**deltas('body'), **deltas('face'), **deltas('expression')}


# ---- Skin ----------------------------------------------------------------------------------------

# The skin sheet, 2048 x 1024: where each piece of MakeHuman's own layout goes on it.
SHEET = (2048, 1024)


@lru_cache
def _islands():
    """MakeHuman's texture layout: which island every body quad is on."""
    from scipy.sparse.csgraph import connected_components

    _, f, vt, ft, fg = base()
    e = np.concatenate([ft[:, [0, 1]], ft[:, [1, 2]], ft[:, [2, 3]], ft[:, [3, 0]]])
    _, lab = connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(vt), len(vt))), directed=False)
    body = np.nonzero(fg == 'body')[0]
    v = average_body()
    names = {}
    for i in np.unique(lab[ft[body, 0]]):
        q = body[lab[ft[body, 0]] == i]
        c = v[f[q]].mean((0, 1))
        n = len(q)
        names[{3938: 'body', 3116: 'head', 398: 'mouth'}.get(n) or (('hand' if c[1] > 0.5 else 'foot') if n > 500 else 'ear') + ('-l' if c[0] > 0 else '-r')] = q
    return names


def skin_uv(island, uv):
    """From MakeHuman's texture coordinates to the skin sheet's (0…1, y up)."""
    u, w = uv[..., 0], uv[..., 1]
    if island == 'head':  # turned upright: 1560 x 823 pixels
        x, y = 8 + (w - 0.149) / 0.669 * 1560, 1024 - 8 - (u - 0.641) / 0.353 * 823
    elif island.startswith('ear'):
        a, b = (0.086, 0.547) if island == 'ear-l' else (0.012, 0.547)
        x, y = 1590 + (u - a) * 1500, 24 + (w - b) * 1500
    elif island.startswith('hand'):  # both hands share one piece
        u = u if island == 'hand-l' else 1.1238 - u
        x, y = 1590 + (u - 0.5695) * 1900, 540 + (w - 0.0105) * 1900
    elif island == 'mouth':
        x, y = 1590 + (u - 0.758) * 600, 420 + (w - 0.012) * 600
    else:  # trunk, arms and legs: seen only around collars, sleeves and shorts
        x, y = 1720 + (u - 0.009) * 430, 24 + (w - 0.138) * 430
    return np.stack([x / SHEET[0], y / SHEET[1]], -1)


def from_quads(name, quads, corner_uv, mat, slot, soft=0):
    """A part made of quads of the base mesh. `corner_uv`: (quads, 4, 2)."""
    n = len(base()[0])
    key = np.concatenate([quads.reshape(-1, 1), np.round(corner_uv.reshape(-1, 2) * 1e5).astype(int)], 1)
    u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(quads.shape)
    on = sp.coo_matrix((np.ones(len(u)), (np.arange(len(u)), u[:, 0])), shape=(len(u), n))
    return Part(name, on, np.zeros((len(u), 3)), quads_to_tris(inv), corner_uv.reshape(-1, 2)[first], mat, slot, soft)


def skin(name, parts) -> Part:
    """Skin from islands of the body: [(island, which(centres of its quads) → bool or None)]."""
    _, f, vt, ft, _ = base()
    v = average_body()
    qs, us = [], []
    for island, which in parts:
        q = _islands()[island]
        if which is not None:
            q = q[which(v[f[q]].mean(1))]
        qs.append(f[q]), us.append(skin_uv(island, vt[ft[q]]))
    return from_quads(name, np.concatenate(qs), np.concatenate(us), SKIN, 'skin')


def head() -> Part:
    """Head, neck and as much of the chest as an open collar shows."""
    near = lambda c: (c[:, 1] > 1.335) & (np.abs(c[:, 0]) < 0.10 + 0.25 * np.clip(c[:, 1] - 1.36, 0, 1))
    p = skin('head', [('head', None), ('ear-l', None), ('ear-r', None), ('body', near), ('mouth', None)])
    inside = p.uv[:, 0] * SHEET[0]
    y = p.uv[:, 1] * SHEET[1]
    p.mat[(inside > 1585) & (inside < 1692) & (y > 415) & (y < 500)] = MOUTH
    return p


# How wide the teeth are from the middle outwards, millimetres.
UPPER = (8.5, 6.5, 7.5, 7.0, 7.0, 10.0, 10.0, 9.0)
LOWER = (5.3, 5.9, 6.9, 7.0, 7.0, 11.0, 10.5, 9.0)


def _row(e: Part, widths, up):
    """Texture coordinates for a row of teeth, for the shader to draw them one by one: across, which
    tooth it is, in eighths from the middle; up, 1 at the gums and 2 at the biting edge (0 to 1 is the
    inside of the mouth, -1 the tongue). `up`: which way that edge points."""
    from scipy.spatial import cKDTree

    p = e.at()
    edge = np.argsort(-up * p[:, 1])[: len(p) // 4]
    edge = edge[np.argsort(p[edge, 0])]
    line = p[edge]
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line[:, [0, 2]], axis=0), axis=1))])
    way -= np.interp(0, line[:, 0], way)
    fine = np.linspace(way[0], way[-1], 3000)
    x, y, z = (np.interp(fine, way, line[:, i]) for i in range(3))
    _, near = cKDTree(np.stack([x, z], 1)).query(p[:, [0, 2]])
    s = fine[near]
    tooth = np.sign(s) * np.interp(np.abs(s) * 1000, np.cumsum((0, *widths)), np.arange(len(widths) + 1))
    e.uv = np.stack([tooth / 8, 2 - np.clip(np.abs(p[:, 1] - y[near]) / 0.0164, 0, 1)], 1)
    return e


def face_extras() -> Part:
    """Eyeballs, teeth, tongue, lashes."""
    _, f, vt, ft, fg = base()
    v = average_body()
    out = None
    n = len(base()[0])
    for s in 'lr':
        g = np.unique(f[fg == f'helper-{s}-eye'])
        c = v[g].mean(0)
        r = np.linalg.norm(v[g] - c, axis=1)
        rad = float(np.median(r))
        # A new, smooth ball, denser towards the front; its texture coordinates say where on the
        # ball a point is, so the shader can draw the iris and turn it to look around.
        rings, seg = [0, 0.16, 0.30, 0.45, 0.62, 0.8, 1.0, 1.25, 1.6], 20
        p, uv = [(0, 0, 1)], [(0.5, 0.5)]
        for a in rings[1:]:
            for k in range(seg):
                b = 2 * np.pi * k / seg
                d = (np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a))
                p.append(d)
                uv.append((0.5 + a / 4 * np.cos(b), 0.5 + a / 4 * np.sin(b)))
        t = [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)]
        for j in range(len(rings) - 2):
            for k in range(seg):
                a, b = 1 + j * seg + k, 1 + j * seg + (k + 1) % seg
                t += [(a, a + seg, b + seg), (a, b + seg, b)]
        p = np.array(p) * rad
        on = sp.csr_matrix((np.full(len(p) * len(g), 1 / len(g)), (np.repeat(np.arange(len(p)), len(g)), np.tile(g, len(p)))), shape=(len(p), n))
        e = Part('face', on, p, np.array(t), np.array(uv), EYE, 'eyes')
        out = e if out is None else out + e
    # The base mesh has both rows of teeth too high: of the upper one nothing would show in speech, and
    # of the lower one far too much.
    for grp, slot, widths, up, lift in (('upper-teeth', 'white', UPPER, -1, -0.0040), ('lower-teeth', 'white', LOWER, 1, -0.0025), ('tongue', 'trim', None, 1, 0)):
        sel = fg == f'helper-{grp}'
        e = from_quads('face', f[sel], np.broadcast_to([0.0, -1.0], (sel.sum(), 4, 2)).copy(), MOUTH, slot)
        e.off = e.off + [0, lift, -0.001 if up > 0 and widths else 0]
        out = out + (_row(e, widths, up) if widths else e)
    return out


# ---- Clothes -------------------------------------------------------------------------------------


@lru_cache
def garment(name: str):
    """A draped garment (garments.py): its corners on the base mesh, offsets, quads and layout."""
    d = np.load(f'{WORK}/people/{name}.npz')
    which, used, after, q2 = d['which'], d['used'], d['after'], d['quads']
    base_used, q = pattern()
    uv, size, panel = layout()
    m = np.full(len(base_used), -1)
    m[used] = np.arange(len(used))
    s1, q1 = subdivide(m[q[which]], len(used))
    s2, _ = subdivide(q1, s1.shape[0])
    s = (s2 @ s1).tocsr()
    pick = sp.coo_matrix((np.ones(len(used)), (np.arange(len(used)), base_used[used])), shape=(len(used), len(base()[0]))).tocsr()
    on = s @ pick
    cuv = subdivide_corners(subdivide_corners(uv[which]))
    return on, after - on @ average_body(), q2, cuv, np.repeat(panel[which], 16)


def cloth(name, source, keep=None, slot='main', soft=14, tucked=False, under=False) -> Part:
    """A garment as a part. `keep`: which quads, from their centres (after draping) and panels.
    `tucked`: the trousers go into the boots. `under`: a shirt or jacket hangs over their top, which is
    a little narrower there, so that it doesn't come through when they move."""
    on, off, q, uv, panel = garment(source)
    p = on @ average_body() + off
    if tucked:
        t = np.clip((0.222 - p[:, 1]) / 0.052, 0, 1)
        t = (t * t * (3 - 2 * t))[:, None]
        for s in 'lr':
            a, b = rest_joints()[f'foot_{s}'], rest_joints()[f'calf_{s}']
            k = (p[:, 0] > 0) == (s == 'l')
            mid = a + (b - a) * ((p[k, 1:2] - a[1]) / (b[1] - a[1])) + [-0.004 if s == 'l' else 0.004, 0, -0.004]
            q2 = mid + (p[k] - mid) * (1 - 0.50 * t[k])
            q2[:, 1] = p[k, 1] - 0.012 * np.sin(np.pi * t[k, 0])  # hangs over the edge a little
            p[k] = q2
    if under:
        t = np.clip((p[:, 1] - 0.845) / 0.035, 0, 1)
        p = p - tri_normals(p, quads_to_tris(q)) * (0.006 * t * t * (3 - 2 * t))[:, None]
    off = p - on @ average_body()
    # Left and right share one drawing, mirrored: along the middle of the trousers they are two pieces
    # (or, seen from afar, a triangle across the middle would show the same bit of it on both sides).
    right = (panel > 1) & (panel < 4) & ((on @ average_body())[q].mean(1)[:, 0] < 0)
    if keep is not None:
        k = keep(p[q].mean(1), panel)
        q, uv, right = q[k], uv[k], right[k]
    key = np.concatenate([q.reshape(-1, 1), np.round(uv.reshape(-1, 2) * 20000).astype(int), np.repeat(right, 4)[:, None]], 1)
    u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    i = u[:, 0]
    return Part(name, on[i], off[i], quads_to_tris(inv.reshape(-1, 4)), uv.reshape(-1, 2)[first], CLOTH, slot, soft)


# ---- Things that sit on the body ----------------------------------------------------------------


@lru_cache
def _surface(kind):
    """The surface loose pieces are fixed to: 'body' or 'pattern' (the smooth layer)."""
    _, f, _, _, fg = base()
    q = f[fg == ('body' if kind == 'body' else 'helper-tights')]
    t = quads_to_tris(q)
    from scipy.spatial import cKDTree

    return t, cKDTree(average_body()[t].mean(1))


def fix(name, p, t, uv, mat, slot, to='pattern', joint=None, soft=0, rigid=None) -> Part:
    """Any mesh, fixed to the surface under it: each corner to the nearest triangle. `rigid`: a point
    all of it hangs on, so it keeps its shape. `joint`: the only joint that moves it."""
    p = np.asarray(p, float)
    tris, tree = _surface(to)
    v = average_body()
    at = p if rigid is None else np.broadcast_to(np.asarray(rigid, float), p.shape)
    _, k = tree.query(at, k=12)
    best, w3, kk = np.full(len(p), 9.0), np.zeros((len(p), 3)), np.zeros(len(p), int)
    for j in range(k.shape[1]):
        a, b, c = (v[tris[k[:, j], i]] for i in range(3))
        q, w = closest(at, a, b, c)
        d = np.linalg.norm(q - at, axis=1)
        ok = d < best
        best, w3[ok], kk[ok] = np.minimum(d, best), w[ok], k[ok, j]
    on = sp.coo_matrix((w3.ravel(), (np.repeat(np.arange(len(p)), 3), tris[kk].ravel())), shape=(len(p), len(v))).tocsr()
    jw = None
    if joint:
        jw = np.zeros((len(p), len(order())))
        for n, x in ({joint: 1} if isinstance(joint, str) else joint).items():
            jw[:, order().index(n)] = x
    return Part(name, on, p - on @ v, t, uv, mat, slot, soft, jw)


def closest(p, a, b, c):
    """Nearest point on each triangle and its weights."""
    ab, ac, ap = b - a, c - a, p - a
    dot = lambda x, y: (x * y).sum(1)
    d00, d01, d11, d20, d21 = dot(ab, ab), dot(ab, ac), dot(ac, ac), dot(ap, ab), dot(ap, ac)
    den = np.maximum(1e-18, d00 * d11 - d01 * d01)
    y, z = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    w = np.stack([1 - y - z, y, z], 1)
    out = (w < 0).any(1)
    if out.any():
        best = np.full(out.sum(), 9.0)
        bw = np.zeros((out.sum(), 3))
        P = p[out]
        for i, j, (s, e) in ((0, 1, (a, b)), (1, 2, (b, c)), (2, 0, (c, a))):
            s, e = s[out], e[out]
            t = np.clip(dot(P - s, e - s) / np.maximum(1e-18, dot(e - s, e - s)), 0, 1)
            d = np.linalg.norm(P - s - t[:, None] * (e - s), axis=1)
            k = d < best
            best[k] = d[k]
            bw[k] = 0
            bw[k, i], bw[k, j] = 1 - t[k], t[k]
        w[out] = bw
    return w[:, :1] * a + w[:, 1:2] * b + w[:, 2:] * c, w


@lru_cache
def rest_joints():
    return joints(average_body())
