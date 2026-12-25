"""Hair and beards. A style is a comb: at every point of the scalp it says which way the hair runs,
how long it is and how high it stands. Flat cards with painted strands are grown along that, a few
hundred per head, and fixed to the skin under them.

    python art/people/hair.py            paints the strand sheet
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache

import numpy as np
from scipy.spatial import cKDTree

if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from people.human import base, order  # noqa: E402
from people.lod import simplify  # noqa: E402
from people.parts import CARDS, HAIR as FUR, SLOTS, Part, _islands, fix, from_quads, quads_to_tris, tri_normals  # noqa: E402
from people.pattern import WORK  # noqa: E402
from people.shapes import average_body  # noqa: E402
from people.skin import beard_zone, hairline, marks  # noqa: E402

# The strand sheet: strips side by side, roots at the top. In sixteenths of its width: from, to.
STRIPS = {
    'dense': tuple((i, i + 1) for i in range(5)), 'loose': tuple((i, i + 1) for i in range(5, 9)),
    'wavy': tuple((i, i + 1) for i in range(9, 12)), 'curl': ((12, 14),), 'short': ((14, 16),),
}
SHEET = (1024, 512)


def _u(a):
    return a / np.maximum(1e-9, np.linalg.norm(a, axis=-1, keepdims=True))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@lru_cache
def _form():
    """The head and shoulders as a cloud of points with normals, and the scalp's triangles."""
    _, f, _, _, _ = base()
    v = average_body()
    q = np.concatenate([f[_islands()['head']], f[_islands()['body']]])
    t = quads_to_tris(q)
    n = tri_normals(v, t)
    c = v[t].mean(1)
    t = t[c[:, 1] > 1.15]
    g = np.random.default_rng(1)
    a = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1)
    k = g.choice(len(t), 60000, p=a / a.sum())
    r = np.sort(g.random((60000, 2)), 1)
    w = np.stack([r[:, 0], r[:, 1] - r[:, 0], 1 - r[:, 1]], 1)[..., None]
    P, N = (v[t[k]] * w).sum(1), _u((n[t[k]] * w).sum(1))
    return cKDTree(P), P, N


def _roots(keep, n, seed):
    """`n` well spread points of the skin where keep(points) is true: places, normals."""
    _, P, N = _form()
    k = np.nonzero((P[:, 1] > 1.40) & keep(P))[0]
    g = np.random.default_rng(seed)
    k = g.permutation(k)[: n * 24]
    p = P[k]
    pick = [0]
    d = np.linalg.norm(p - p[0], axis=1)
    for _ in range(n - 1):
        i = int(d.argmax())
        pick.append(i)
        d = np.minimum(d, np.linalg.norm(p - p[i], axis=1))
    return p[pick], N[k][pick]


def grow(name, roots, normals, comb, *, segments=4, strips=('dense',), width=0.015, seed=1, layers=(0.0, 1.0), close=0.0016, slot='hair', hug=True):
    """Cards from roots. `comb(p, n, t, root, layer)` → the way to go (need not lie on the skin),
    how far from the skin to be, for t in 0…1 along the hair; plus `comb.length(root)` in metres."""
    tree, P, N = _form()
    g = np.random.default_rng(seed + 100)
    m = len(roots)
    layer = g.uniform(*layers, m)
    L = comb.length(roots) * g.uniform(0.82, 1.12, m)
    p, n = roots.copy(), normals.copy()
    rows, norms, holds = [], [], []
    hold = roots.copy()
    sub = 3
    p = p + n * close
    for s in range(segments * sub + 1):
        t = s / (segments * sub)
        if s % sub == 0:
            rows.append(p.copy()), norms.append(n.copy()), holds.append(hold.copy())
        want, high = comb(p, n, t, roots, layer)
        want = _u(want + g.normal(0, 0.10, (m, 3)))
        if hug:  # what lies on the head runs along it, not into it
            lies = np.isfinite(high)[:, None]
            want = np.where(lies, _u(want - n * (want * n).sum(1, keepdims=True)), want)
        p = p + want * (L / (segments * sub))[:, None]
        dist, k = tree.query(p, k=6)
        w = 1 / np.maximum(dist, 1e-4)
        w = (w / w.sum(1, keepdims=True))[..., None]
        near, nn = (P[k] * w).sum(1), _u((N[k] * w).sum(1))
        h = ((p - near) * nn).sum(1)
        low = close + layer * 0.004
        stay = np.where(np.isfinite(high), high, np.maximum(h, low))
        lift = np.maximum(stay, low)
        follow = np.where(np.isfinite(high), 0.8 if hug else 0.55, 1.0) * np.where(np.isfinite(high) | (h < low), 1, 0)
        p = p + nn * ((lift - h) * follow)[:, None]
        n = _u(n * 0.5 + nn * 0.5)
        # Lying on the skin, it moves with the skin under it; hanging free, with where it left it.
        lying = (np.linalg.norm(p - near, axis=1) < 0.024) & np.isfinite(high)
        hold = np.where(lying[:, None], near, hold)
    rows, norms = np.array(rows), np.array(norms)  # (rows, cards, 3)
    d = _u(np.gradient(rows, axis=0))
    side = _u(np.cross(d, norms))
    nrm = _u(np.cross(side, d))
    nrm *= np.sign((nrm * norms).sum(-1, keepdims=True))
    R = segments + 1
    w = np.broadcast_to(np.asarray(width, float), m) * g.uniform(0.8, 1.2, m)
    t = np.linspace(0, 1, R)
    wide = w[None] * np.interp(t, [0, 0.2, 0.7, 1], [0.75, 1, 1, 0.8])[:, None]
    tilt = g.normal(0, 0.16, m)[None, :, None]
    s2 = _u(side + nrm * tilt)
    a, b = rows - s2 * wide[..., None] / 2, rows + s2 * wide[..., None] / 2
    pts = np.stack([a, b], 2)  # rows, cards, 2, 3
    ids = np.array([k for s in strips for k in STRIPS[s]])[g.integers(0, sum(len(STRIPS[s]) for s in strips), m)]
    flip = g.integers(0, 2, m)
    u0, u1 = (ids[:, 0] + 0.03) / 16, (ids[:, 1] - 0.03) / 16
    u0, u1 = np.where(flip, u1, u0), np.where(flip, u0, u1)
    uv = np.stack([np.stack([np.broadcast_to(u0, (R, m)), np.broadcast_to(u1, (R, m))], 2), np.broadcast_to(1 - t[:, None, None], (R, m, 2))], -1)
    ix = np.arange(R * m * 2).reshape(R, m, 2)
    quads = np.stack([ix[:-1, :, 0], ix[:-1, :, 1], ix[1:, :, 1], ix[1:, :, 0]], -1)  # (segments, cards, 4)
    q = quads.reshape(-1, 4)
    v = pts.reshape(-1, 3)
    at = np.broadcast_to(np.array(holds)[:, :, None], pts.shape).reshape(-1, 3)
    part = fix(name, v, quads_to_tris(q), uv.reshape(-1, 2), CARDS, slot, to='body', rigid=at)
    bend = 0.42
    nn = np.stack([_u(nrm - side * bend), _u(nrm + side * bend)], 2).reshape(-1, 3)
    nn = _u(nn * 0.75 + np.broadcast_to(norms[:, :, None], pts.shape).reshape(-1, 3) * 0.6)
    part.n0 = nn
    part.dn = _Same(len(v))
    part.ao = np.clip(np.interp(np.broadcast_to(t[:, None, None], (R, m, 2)).ravel(), [0, 0.35, 1], [0.45, 0.85, 1.0]) * np.broadcast_to((0.62 + 0.38 * layer)[None, :, None], (R, m, 2)).ravel(), 0, 1)
    part.w = _head_weights(v)
    # Farther away: fewer segments, then fewer cards.
    step = next(k for k in (2, 3, segments) if segments % k == 0)
    some = np.arange(m) % 5 < 3
    part.levels = [part.t, _coarser(ix[:, some], step), _coarser(ix[:, ::3], segments if segments < 5 else segments // 2)]
    return part


LAYERS = 6  # shells of short hair; the shader knows this number


def fur(name, zone, depth, lean, *, beard=False, most=1000):
    """Hair too short for cards: the skin again, six times, each layer farther out. The shader draws a
    dot for every strand on every layer. `zone(p)`: which corners have any; `depth(p)`: metres;
    `lean(p)`: which way it lies."""
    from people.parts import head

    h = head()
    p, n = h.at(), h.normals()
    on = zone(p) & (h.mat == 0)
    t = h.t[on[h.t].any(1)]
    # Not on the neck: its piece of the sheet is far too coarse to draw single hairs on.
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    u, v = h.uv[t[:, 1]] - h.uv[t[:, 0]], h.uv[t[:, 2]] - h.uv[t[:, 0]]
    room = np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) / np.linalg.norm(np.cross(b - a, c - a), axis=1)
    t = simplify(p, n, t[room > np.median(room) / 8], most)
    used = np.unique(t)
    new = np.full(len(p), -1)
    new[used] = np.arange(len(used))
    t, m = new[t], len(used)
    P, N = p[used], n[used]
    way = _u(lean(P) - N * (lean(P) * N).sum(1, keepdims=True))
    parts = []
    for k in range(LAYERS):
        x = (k + 1) / LAYERS
        d = depth(P)[:, None]
        q = Part.__new__(Part)
        q.name, q.on, q.t = name, h.on[used], t
        q.off = P + (N * x + way * 0.75 * x**1.6) * d - h.on[used] @ average_body()
        # Which layer, and whether it is beard, is in the whole part of the texture coordinate.
        q.uv = np.clip(h.uv[used], 0.0005, 0.9995) + [k % 4 - 2, k // 4 + (2 if beard else 0) - 2]
        q.mat, q.slot = np.full(m, FUR), np.full(m, SLOTS.index('hair'))
        q.ao = np.full(m, 0.35 + 0.42 * x)
        q.soft, q.w, q.n0, q.dn = 0, h.weights()[used], _u(N + way * 0.35), _Same(m)
        q.levels = [t, t if k % 2 else t[:0], t if k == 3 else t[:0]]
        parts.append(q)
    return merge(parts)


class _Same(dict):
    """Normals that don't change with the body's shape."""

    def __init__(self, n):
        super().__init__()
        self.n = n

    def __missing__(self, k):
        return np.zeros((self.n, 3))


def _coarser(ix, step):
    R = ix.shape[0]
    rows = list(range(0, R, step))
    if rows[-1] != R - 1:
        rows.append(R - 1)
    j = ix[rows]
    q = np.stack([j[:-1, :, 0], j[:-1, :, 1], j[1:, :, 1], j[1:, :, 0]], -1).reshape(-1, 4)
    return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])


def _head_weights(v):
    w = np.zeros((len(v), len(order())))
    lo = smooth(1.475, 1.395, v[:, 1])
    w[:, order().index('head')] = 1 - lo
    w[:, order().index('spine_03')] = lo * 0.8
    w[:, order().index('neck_01')] = lo * 0.2
    return w


def merge(parts):
    """Cards from several growths as one part, keeping their levels."""
    out, lv, n = None, [[], [], []], 0
    for p in parts:
        for i in range(3):
            lv[i].append(p.levels[i] + n)
        n += len(p.off)
        if out is None:
            out = p
            continue
        q = Part.__new__(Part)
        import scipy.sparse as sp

        q.name, q.on, q.off = out.name, sp.vstack([out.on, p.on]).tocsr(), np.vstack([out.off, p.off])
        q.uv = np.vstack([out.uv, p.uv])
        q.mat, q.slot, q.ao = (np.concatenate([getattr(out, k), getattr(p, k)]) for k in ('mat', 'slot', 'ao'))
        q.soft, q.w, q.n0, q.dn = 0, np.vstack([out.w, p.w]), np.vstack([out.n0, p.n0]), _Same(n)
        out = q
    out.levels = [np.concatenate(x) for x in lv]
    out.t = out.levels[0]
    return out


# ---- Styles --------------------------------------------------------------------------------------

HAT = 0.034  # hair rooted higher than this above the eyes is hidden by a cap


class Comb:
    def __init__(self, way, length):
        self.way, self._length = way, length

    def __call__(self, p, n, t, root, layer):
        return self.way(p, n, t, root, layer)

    def length(self, root):
        return np.broadcast_to(self._length(root) if callable(self._length) else self._length, len(root)).copy()


def _ground():
    k = marks()
    return k['eye'][1], k


def _up(p, a=0.040, b=0.078):
    """0 on the sides and back of the head, 1 on top."""
    ey, _ = _ground()
    return smooth(ey + a, ey + b, p[:, 1])[:, None]


def _inside(edge=0.0, below=None, above=None):
    ey, _ = _ground()

    def keep(p):
        k = hairline(p) > edge
        if below is not None:
            k &= p[:, 1] < ey + below
        if above is not None:
            k &= p[:, 1] >= ey + above
        return k

    return keep


def _split(name, comb, n, hat=True, **o):
    """Grows in two parts, so that a hat can hide the upper one."""
    edge = o.pop('edge', 0.001)
    ey, _ = _ground()
    inner = _inside(edge, below=HAT)
    # Nothing long grows in front of the ears.
    clear = lambda p: inner(p) & ~((p[:, 2] > 0.028) & (p[:, 1] < ey + 0.012))
    lo = _roots(clear, round(n * 0.42), 3)
    hi = _roots(_inside(edge, above=HAT), round(n * 0.58), 4)
    a = [grow(name, *lo, comb, seed=5, **o), grow(name, *lo, comb, seed=6, **{**o, 'layers': (0.0, 0.3)})]
    b = [grow(name, *hi, comb, seed=7, **o), grow(name, *hi, comb, seed=8, **{**o, 'layers': (0.0, 0.3)})]
    return merge(a), merge(b)


def _lie(p):
    """Which way short hair lies: down at the sides and back, forward on top."""
    k = _up(p, 0.02, 0.07)
    return np.array([[0.0, -1.0, -0.30]]) * (1 - k) + np.array([[0.12, 0.0, 1.0]]) * k


def _under(name, low, high, lean=_lie):
    """A layer of fur, `low` metres deep at the sides and `high` on top: below and above a cap."""
    deep = lambda p: (low + (high - low) * _up(p, 0.0, 0.07)[:, 0]) * smooth(-0.004, 0.010, hairline(p))
    return tuple(fur(name, keep, deep, lean) for keep in (_inside(-0.003, below=HAT), _inside(-0.003, above=HAT - 0.004)))


def _both(under, cards):
    return tuple(merge([a, b]) for a, b in zip(under, cards))


def buzz():
    """Clipped to a few millimetres."""
    return _under('buzz', 0.0022, 0.0036)


def crop():
    """Short all round, a little longer on top, brushed forward."""

    def way(p, n, t, r, layer):
        k = _up(r)
        side = _u(np.stack([0 * r[:, 0], -np.ones(len(r)), -0.35 * np.ones(len(r))], 1))
        top = _u(np.stack([0.35 + 0 * r[:, 0], 0.15 * np.ones(len(r)), np.ones(len(r))], 1))
        return side * (1 - k) + top * k, 0.0030 + (0.0095 * k[:, 0] + 0.0015) * np.sin(np.pi * min(1, t * 0.8 + 0.2)) * (0.5 + layer)

    lo, hi = _under('crop', 0.0050, 0.0085)
    r, n = _roots(_inside(0.003, above=0.036), 520, 4)
    top = grow('crop', r, n, Comb(way, lambda r: 0.018 + 0.020 * _up(r)[:, 0]), seed=7, segments=3, strips=('loose', 'dense'), width=0.0065)
    return lo, merge([hi, top])


def parted(length=0.062):
    """Parted on the left and combed over."""

    def way(p, n, t, r, layer):
        k = _up(r, 0.036, 0.066)
        over = r[:, 0] < 0.030
        side = _u(np.stack([0 * r[:, 0], -np.ones(len(r)), -0.45 * np.ones(len(r))], 1))
        top = np.where(over[:, None], _u(np.array([[-1.0, 0.1 - 0.9 * t, 0.10]])), _u(np.array([[0.8, -0.8, -0.35]])))
        front = smooth(0.09, 0.13, r[:, 2])[:, None]
        top = _u(top + front * np.array([[0.0, 0.25, -0.75 * t]]))
        rise = 0.0040 + 0.0065 * np.exp(-(((r[:, 0] - 0.02) / 0.03) ** 2))
        return side * (1 - k) + top * k, 0.0028 + rise * k[:, 0] * np.sin(np.pi * min(1, 0.25 + 0.75 * t)) * (0.45 + 0.75 * layer)

    return _both(_under('parted', 0.0050, 0.0030), _split('parted', Comb(way, lambda r: 0.018 + (length - 0.018) * _up(r, 0.036, 0.066)[:, 0]), 700, segments=4, strips=('dense', 'dense', 'loose'), width=0.0075))


def swept():
    """Combed straight back."""

    def way(p, n, t, r, layer):
        k = _up(r, 0.02, 0.06)
        side = _u(np.stack([0 * r[:, 0], -0.55 * np.ones(len(r)), -np.ones(len(r))], 1))
        top = _u(np.stack([0.4 * r[:, 0] / 0.07, 0.25 - 0.6 * t + 0 * r[:, 0], -np.ones(len(r))], 1))
        front = smooth(0.075, 0.12, r[:, 2])
        return side * (1 - k) + top * k, 0.0028 + (0.0035 + 0.0075 * front) * k[:, 0] * np.sin(np.pi * min(1, 0.3 + 0.7 * t)) * (0.5 + 0.7 * layer)

    return _both(_under('swept', 0.0050, 0.0030), _split('swept', Comb(way, lambda r: 0.022 + 0.050 * _up(r, 0.02, 0.06)[:, 0]), 680, segments=4, strips=('dense', 'loose'), width=0.0075))


def sides():
    """Only a ring round the back and sides is left."""
    ey, _ = _ground()
    deep = lambda p: 0.0055 * smooth(-0.004, 0.010, hairline(p)) * smooth(0.056, 0.018, p[:, 1] - ey)
    return fur('sides', _inside(-0.003, below=0.052), deep, _lie), None


def curly(length=0.030, name='curly'):
    """Tight curls that stand away from the head."""

    def way(p, n, t, r, layer):
        g = np.random.default_rng(int(t * 97) + 5)
        k = _up(r, 0.0, 0.07)[:, 0]
        out = n * 1.0 + 0.75 * _u(g.normal(0, 1, (len(r), 3))) + np.array([[0, -0.25, 0]])
        return out, 0.003 + (0.35 + 0.65 * k) * length * 0.85 * t * (0.55 + 0.6 * layer)

    o = dict(segments=2, strips=('curl',), width=0.016, hug=False)
    return _both(_under(name, 0.0055, 0.0090), _split(name, Comb(way, lambda r: length * (0.55 + 0.6 * _up(r, 0.0, 0.07)[:, 0])), 640, **o))


def _tie(p, at):
    return _u(at - p)


def tied(tail=True):
    """Pulled back tightly, to a tail or a bun."""
    ey, _ = _ground()
    at = np.array([0, ey + (0.022 if tail else 0.040), -0.052 if tail else -0.049])

    def way(p, n, t, r, layer):
        return _tie(p, at) + 0.25 * _tie(r, at), 0.0026 + 0.0030 * layer + 0.0030 * np.sin(np.pi * t) * _up(r, 0.02, 0.06)[:, 0]

    def length(r):
        d = np.linalg.norm(r - at, axis=1)
        return d * 1.22

    name = 'tail' if tail else 'bun'
    a, b = _both(_under(name, 0.0016, 0.0020, lambda p: at - p), _split(name, Comb(way, length), 720, segments=6, strips=('dense', 'dense', 'loose'), width=0.0075, edge=0.003))
    # What hangs from the tie, or is wound round it.
    g = np.random.default_rng(3)
    if tail:
        n = 90
        r = np.tile(at + [0, 0, -0.001], (n, 1)) + g.normal(0, 0.0055, (n, 3)) * [1, 1, 0.5]
        nn = _u(g.normal(0, 1, (n, 3)) * [1, 0.3, 0.6] + [0, 0.3, -0.7])

        def fall(p, nrm, t, root, layer):
            away = _u(np.array([[0, 0.15, -1.0]])) * max(0, 1 - 3.2 * t) + np.array([[0, -1.0, 0.06]]) * min(1, 3.2 * t)
            return away + 0.25 * nn * (0.6 - t), np.full(len(p), np.inf)

        c = grow(name, r, nn, Comb(fall, 0.215), seed=11, segments=7, strips=('dense', 'loose', 'wavy'), width=0.011, layers=(1.0, 4.0))
        a = merge([a, c])
        a.mat[-0:] = a.mat[-0:]
        return a, b
    pts, tri, uv, nrm = [], [], [], []
    k = 0
    c = at + np.array([0, 0.004, -0.013])
    for i in range(30):
        ax = _u(g.normal(0, 1, 3) * [0.55, 0.55, 1.0])
        e1 = _u(np.cross(ax, [0.3, 1, 0.2]))
        e2 = np.cross(ax, e1)
        a0 = g.uniform(0, 2 * np.pi)
        R0 = 0.0275 * g.uniform(0.86, 1.04)
        S = 7
        for s in range(S + 1):
            th = a0 + 2.6 * s / S
            d = np.cos(th) * e1 + np.sin(th) * e2
            for q in (-1, 1):
                pos = d * R0 + ax * q * 0.0095
                pos = _u(pos) * R0 * [1.08, 1.0, 0.80]
                pts.append(c + pos), nrm.append(_u(pos))
                uv.append(((i % 5 + (0.06 if q < 0 else 0.94)) / 16, 1 - 0.85 * s / S))
        for s in range(S):
            j = k + s * 2
            tri += [(j, j + 1, j + 3), (j, j + 3, j + 2)]
        k += 2 * (S + 1)
    ball = fix(name, np.array(pts), np.array(tri), np.array(uv), CARDS, 'hair', to='body', rigid=at + [0, 0, 0.012])
    ball.n0, ball.dn, ball.w = np.array(nrm), _Same(len(pts)), _head_weights(np.array(pts))
    ball.ao[:] = np.tile(np.repeat(g.uniform(0.6, 1.0, 30), 1).repeat(2 * 8), 1)
    ball.levels = [ball.t, ball.t, ball.t.reshape(30, -1, 3)[::2].reshape(-1, 3)]
    return merge([a, ball]), b


def long(length=0.30, name='long', part=0.012):
    """Falls to the shoulders from a parting."""
    ey, k0 = _ground()

    def way(p, n, t, r, layer):
        s = np.where(r[:, 0] > part, 1.0, -1.0)
        on_top = _up(r, 0.03, 0.07)[:, 0]
        first = np.clip(1 - 3.2 * t, 0, 1) * on_top
        ear = smooth(0.02, 0.06, p[:, 2]) * smooth(ey + 0.02, ey - 0.03, p[:, 1])
        d = np.stack([s * (0.9 * first + 0.02), -0.25 * first - (1 - first), -(0.55 * first + 0.50 * ear + 0.10 * (p[:, 1] > ey - 0.02))], 1)
        # Past the face, never over it.
        face = smooth(ey + 0.078, ey + 0.040, p[:, 1]) * smooth(0.030, 0.062, p[:, 2]) * smooth(0.082, 0.066, np.abs(p[:, 0]))
        d = d + np.stack([2.6 * s * face, 0.35 * face, -1.6 * face], 1)
        near = p[:, 1] > ey - 0.045
        high = 0.0045 + 0.009 * on_top * np.sin(np.pi * min(1, 0.2 + t)) + 0.006 * layer
        # Below the ears it hangs free and only rests on the neck and shoulders.
        return d, np.where(near, high, np.inf)

    keep = _inside(0.001)
    r, n = _roots(keep, 480, 3)
    o = dict(segments=8, width=0.011)
    c = Comb(way, lambda r: length * (0.72 + 0.34 * _up(r, -0.02, 0.07)[:, 0]) * (1 - 0.18 * smooth(0.06, 0.11, r[:, 2])))
    a = [grow(name, r, n, c, seed=5, strips=('dense', 'loose', 'wavy'), layers=(0.6, 2.2), **o), grow(name, *_roots(keep, 340, 8), c, seed=6, strips=('dense',), layers=(0.0, 0.6), **o)]
    return merge(a), None


def beard():
    """Short and trimmed, fuller at the chin, with a moustache."""
    _, k = _ground()

    def lean(p):
        lip = (p[:, 1] > k['mouth_y'] + 0.002) & (np.abs(p[:, 0]) < 0.034)
        out = np.sign(p[:, 0])
        return np.where(lip[:, None], np.stack([0.9 * out, -0.7 + 0 * out, 0 * out], 1), np.stack([0.1 * out, -1 + 0 * out, 0.25 + 0 * out], 1))

    deep = lambda p: (0.0048 + 0.0052 * smooth(k['mouth_y'], k['chin'], p[:, 1])) * smooth(0.0, 0.7, beard_zone(p)) + 0.0004
    return fur('beard', lambda p: (beard_zone(p) > 0.02) & (p[:, 1] < k['eye'][1]), deep, lean, beard=True), None


def lashes() -> Part:
    """MakeHuman's own strips along the eyelids, with painted lashes."""
    _, f, vt, ft, fg = base()
    out = None
    for g in ('helper-l-eyelashes-2', 'helper-r-eyelashes-2'):  # the upper lids'
        s = fg == g
        uv = vt[ft[s]]
        lo, hi = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
        q = (uv - lo) / (hi - lo)
        u = np.stack([(7.0 + 0.03 + 0.94 * q[..., 0]) / 8, 0.004 + 0.13 * q[..., 1]], -1)
        p = from_quads('lashes', f[s], u, CARDS, 'dark')
        out = p if out is None else out + p
    return out


STYLES = {
    'buzz': buzz, 'crop': crop, 'parted': parted, 'swept': swept, 'sides': sides, 'curly': curly, 'tail': lambda: tied(True), 'bun': lambda: tied(False),
    'long': long, 'bob': lambda: long(0.185, 'bob', -0.02), 'beard': beard,
}


# ---- The strand sheet ----------------------------------------------------------------------------


def paint():
    """red: lighter and darker strands; green: a number per strand; blue: how deep it lies; alpha."""
    from PIL import Image

    W, H = SHEET
    g = np.random.default_rng(4)
    img = np.zeros((H, W, 4))
    img[..., :3] = 0.5

    def strand(left, w, x, y0, y1, thick, tone, num, deep):
        """x: pixel column per row, drawn over what is there."""
        rows = np.arange(max(0, int(y0)), min(H, int(y1)))
        xs = x[rows]
        t = (rows - y0) / max(1, y1 - y0)
        th = thick * np.interp(t, [0, 0.05, 0.6, 1], [0.8, 1, 0.85, 0.15])
        for d in range(-3, 4):
            c = np.round(xs).astype(int) + d
            ok = (c >= 1) & (c < w - 1)
            a = np.clip(th / 2 + 0.5 - np.abs(c - xs), 0, 1)
            r, cc = rows[ok], c[ok] + left
            a = a[ok][:, None]
            shine = tone * (1 - 0.18 * np.abs(c - xs)[ok] / np.maximum(th[ok], 0.5))
            col = np.stack([shine, np.full(len(r), num), np.full(len(r), deep)], 1)
            img[r, cc, :3] = img[r, cc, :3] * (1 - a) + col * a
            img[r, cc, 3] = np.maximum(img[r, cc, 3], a[:, 0])

    y = np.arange(H)
    for kind, (s0, s1) in [(k, s) for k, v in STRIPS.items() for s in v]:
        left, w = s0 * W // 16, (s1 - s0) * W // 16
        n = {'dense': 74, 'loose': 30, 'wavy': 44, 'curl': 46, 'short': 0}[kind]
        for i in range(n):
            deep = i / n
            # Fewer strands towards the sides, so that a card has no edge.
            x0 = 4 + (w - 8) * g.beta(1.7, 1.7)
            tone = np.clip(0.30 + 0.40 * deep + g.normal(0, 0.12), 0.06, 0.97)
            if kind == 'curl':
                r = g.uniform(5, 15)
                f = g.uniform(2.6, 4.6)
                ph = g.uniform(0, 6.3)
                cx = g.uniform(18, w - 18)
                # Loops: drawn as a curve that turns back on itself.
                s = np.linspace(0, 1, 1500)
                px = cx + (r * np.sin(2 * np.pi * f * s + ph)) * (0.4 + 0.6 * s) + 8 * np.sin(3 * s + ph)
                py = 4 + s * g.uniform(330, 500) + r * 1.5 * np.cos(2 * np.pi * f * s + ph)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        c, q = np.round(px).astype(int) + dx, np.round(py).astype(int) + dy
                        ok = (c > 0) & (c < w - 1) & (q >= 0) & (q < H)
                        a = np.clip(1.35 - np.hypot(c - px, q - py), 0, 1)[ok][:, None]
                        col = np.array([[tone, i / n, deep]])
                        z = img[q[ok], c[ok] + left]
                        z[:, :3] = z[:, :3] * (1 - a) + col * a
                        z[:, 3] = np.maximum(z[:, 3], a[:, 0])
                        img[q[ok], c[ok] + left] = z
                continue
            wave = {'dense': 1.2, 'loose': 2.6, 'wavy': 5.0}[kind]
            f = g.uniform(0.5, 1.3) if kind != 'wavy' else g.uniform(1.5, 2.3)
            # The strands of a lock close up towards its tip.
            pull = (w / 2 - x0) * g.uniform(0.15, 0.6 if kind != 'loose' else 0.25)
            x = x0 + pull * (y / H) ** 1.5 + wave * np.sin(2 * np.pi * f * y / H + (0.6 * x0 / w * 6 + g.uniform(0, 1.0))) * (0.2 + 0.8 * y / H)
            end = H * (1 - (g.beta(1.0, 1.9) * 0.70 if kind != 'loose' else g.beta(1.2, 1.7) * 0.85))
            strand(left, w, x, H * g.uniform(0, 0.10), end, g.uniform(1.2, 2.2) if kind != 'loose' else g.uniform(1.0, 1.7), tone, i / n, deep)
        if kind == 'short':
            # Bristles for beards on the upper part, lashes at the very bottom (left half).
            for i in range(130):
                x0, y0 = g.uniform(4, w - 4), g.uniform(0, 210)
                x = x0 + (y - y0) / H * g.normal(0, 40) + 3 * np.sin(y / 60 + i)
                strand(left, w, x, y0, y0 + g.uniform(90, 190), g.uniform(1.6, 2.6), np.clip(0.35 + g.normal(0.1, 0.14), 0.1, 0.95), i / 130, i / 130)
            # Lashes along the bottom.
            for start, count, long_, thick in ((3, 34, 58, 1.7),):
                wide = w - 6
                for i in range(count):
                    x0 = start + (i + g.uniform(0.2, 0.8)) * wide / count
                    L = long_ * g.uniform(0.62, 1.0)
                    lean = 10 * ((x0 - start) / wide - 0.42) + g.normal(0, 1.6)
                    for s in np.linspace(0, 1, 90):
                        px, py = x0 + lean * s * s, H - 1 - L * s
                        th = thick * (1 - 0.75 * s)
                        for c in range(int(px) - 1, int(px) + 3):
                            if start <= c < start + wide:
                                al = np.clip(th / 2 + 0.5 - abs(c - px), 0, 1)
                                z = img[round(py), c + left]
                                z[3] = max(z[3], al)
                                z[:3] = (0.30, i / count, 0.5)
    # Spread colour under the see-through parts.
    from people.paint import spread

    a = img[..., 3:4]
    img[..., :3] = spread(img[..., :3], a[..., 0] > 0.2, 60)
    out = f'{WORK}/people/sheets'
    os.makedirs(out, exist_ok=True)
    Image.fromarray(np.round(np.clip(img, 0, 1) * 255).astype(np.uint8), 'RGBA').save(f'{out}/hair.png')
    print('hair')


if __name__ == '__main__':
    paint()
