"""What people wear besides the draped clothes: boots and shoes, collars, belts, marks of rank, caps,
identity tags, the marines' vest, glasses, headsets, aprons. Every piece is shaped against the average body and then fixed to the skin or
the clothes under it (parts.fix), so it follows every build.

People space: metres, Y up, facing +Z, the person's left is +X.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree

from .human import base, order
from .parts import CLOTH, FELT, LEATHER, METAL, RUBBER, Part, _islands, cloth, fix, garment, quads_to_tris, rest_joints, tri_normals
from .pattern import WORK, relax  # noqa: F401  (the clothes this file reads are made there)
from .shapes import average_body

# On clothes, texture coordinates point into the outfit's sheet; anything else uses metres. This spot
# of the clothes sheet is plain cloth, for collars and belts made of the same stuff.
PLAIN = (0.62, 0.06)


def grid(p, closed=False, cap=None):
    """A skin over rows of points (rows, columns, 3): corners, triangles, metres along both ways."""
    r, c = p.shape[:2]
    q = np.concatenate([p, p[:, :1]], 1) if closed else p
    cc = q.shape[1]
    along = np.concatenate([np.zeros((r, 1)), np.cumsum(np.linalg.norm(np.diff(q, axis=1), axis=2), 1)], 1)
    down = np.concatenate([np.zeros((1, cc)), np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=2), 0)], 0)
    along = np.broadcast_to(along[along[:, -1].argmax()], (r, cc))
    i = np.arange(r * cc).reshape(r, cc)
    a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    t = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, e], 1)])
    v, uv = q.reshape(-1, 3), np.stack([along, down], -1).reshape(-1, 2)
    if cap is not None:  # closes a round end with a fan: cap = 0 (first row) or -1 (last row)
        row = i[cap]
        v = np.concatenate([v, p[cap].mean(0)[None]])
        uv = np.concatenate([uv, uv[row].mean(0)[None]])
        n = len(v) - 1
        f = np.stack([row[1:], row[:-1], np.full(cc - 1, n)], 1)
        t = np.concatenate([t, f if cap == 0 else f[:, ::-1]])
    return v, t, uv


def join(*meshes):
    """Several (corners, triangles, uv) as one."""
    v, t, uv, n = [], [], [], 0
    for a, b, c in meshes:
        v.append(a), t.append(b + n), uv.append(c)
        n += len(a)
    return np.concatenate(v), np.concatenate(t), np.concatenate(uv)


def flip(m):
    return m[0], m[1][:, ::-1], m[2]


def cube(w, h, d, at=(0, 0, 0), r=None):
    """A box with its edges broken a little, as rounded rings from back to front."""
    r = min(w, h, d) * 0.22 if r is None else r
    rows = []
    for z, s in ((-d / 2, r), (-d / 2 + r, 0), (d / 2 - r, 0), (d / 2, r)):
        rows.append([(x * (w / 2 - s), y * (h / 2 - s), z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    a = join(grid(np.array(rows), True, 0), flip(_lid(np.array(rows[-1]))))
    return a[0] + np.asarray(at, float), a[1], a[2]


def _lid(row):
    v = np.concatenate([row, row.mean(0)[None]])
    n = len(row)
    return v, np.array([(k, n, (k + 1) % n) for k in range(n)]), v[:, :2]


def tube(path, r, seg=8, closed=False):
    """A round wire along points."""
    p = np.asarray(path, float)
    d = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    up = np.eye(3)[np.abs(d).max(0).argmin()]  # the axis the wire runs along least
    a = np.cross(d, up)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(a, d)
    k = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    r = np.broadcast_to(r, len(p))[:, None, None]
    rows = p[:, None] + r * (np.cos(k)[None, :, None] * a[:, None] + np.sin(k)[None, :, None] * b[:, None])
    if closed:
        rows = np.concatenate([rows, rows[:1]])
    return flip(grid(rows, True))


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- Feet ----------------------------------------------------------------------------------------


def _foot_rows(rows, seg=22, n=2.35):
    """Rings around a left foot from (height, front, back, half width) seen from the ankle."""
    k = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    s, c = np.sin(k), np.cos(k)
    out = []
    for y, front, back, w in rows:
        e = 2 / n
        z = np.where(c > 0, front, back) * np.sign(c) * np.abs(c) ** e
        x = w * np.sign(s) * np.abs(s) ** e
        t = np.clip((z + 0.06) / 0.26, 0, 1)
        x *= np.interp(t, [0, 0.25, 0.42, 0.72, 0.9, 1], [0.80, 0.80, 0.80, 1.0, 0.94, 0.9]) if front > 0.12 else 1
        x += 0.006 * np.sin(np.pi * np.clip(t, 0, 1)) * (front > 0.12) - 0.008 * smoothstep(0.7, 1, t) * (front > 0.12)
        x -= 0.010 * smoothstep(0.09, 0.17, y)  # the shin stands a little inside the foot
        out.append(np.stack([x, np.full(seg, y), z], 1))
    return np.array(out)


def _on_foot(name, mesh, mat, slot, soft=0):
    """A left foot's piece on both feet. It hangs on the ankle, and bends at the ball of the foot."""
    v, t, uv = mesh
    j = rest_joints()
    out = None
    for s in 'lr':
        k = 1 if s == 'l' else -1
        a, b = j[f'foot_{s}'], j[f'ball_{s}']
        d = b - a
        d = np.array([d[0], 0, d[2]]) / np.hypot(d[0], d[2])
        side = np.array([d[2], 0, -d[0]])
        p = np.array([a[0], 0, a[2]]) + v[:, :1] * k * side + v[:, 1:2] * [0, 1, 0] + v[:, 2:] * d
        w = np.zeros((len(v), len(order())))
        toe = smoothstep(0.095, 0.150, v[:, 2]) * smoothstep(0.10, 0.05, v[:, 1])
        leg = smoothstep(0.095, 0.150, v[:, 1])
        w[:, order().index(f'ball_{s}')] = toe
        w[:, order().index(f'calf_{s}')] = leg * (1 - toe)
        w[:, order().index(f'foot_{s}')] = (1 - leg) * (1 - toe)
        q = fix(name, p, t if k > 0 else t[:, ::-1], uv, mat, slot, to='body', rigid=a + [0, 0.02, 0], soft=soft)
        q.w = w
        out = q if out is None else out + q
    return out


@lru_cache
def boots() -> Part:
    """Laced ankle boots."""
    upper = [
        (0.020, 0.190, 0.074, 0.0490), (0.034, 0.191, 0.0745, 0.0490), (0.050, 0.184, 0.0735, 0.0470), (0.062, 0.168, 0.072, 0.0440),
        (0.072, 0.146, 0.070, 0.0410), (0.082, 0.120, 0.068, 0.0390), (0.094, 0.098, 0.066, 0.0380), (0.108, 0.080, 0.065, 0.0385),
        (0.125, 0.068, 0.065, 0.0400), (0.145, 0.062, 0.067, 0.0430), (0.165, 0.060, 0.070, 0.0465), (0.180, 0.060, 0.073, 0.0490),
        (0.186, 0.057, 0.070, 0.0465), (0.176, 0.050, 0.062, 0.0410),
    ]
    sole = [(0.0, 0.186, 0.072, 0.0470), (0.004, 0.197, 0.079, 0.0530), (0.020, 0.199, 0.080, 0.0545), (0.027, 0.196, 0.078, 0.0525), (0.029, 0.186, 0.072, 0.0480)]
    a = _on_foot('boots', grid(_foot_rows(upper), True), LEATHER, 'boots')
    b = _on_foot('boots', grid(_foot_rows(sole), True, 0), RUBBER, 'dark')
    laces = []
    for y, f in ((0.066, 0.160), (0.075, 0.139), (0.085, 0.113), (0.097, 0.093), (0.112, 0.077), (0.129, 0.0665)):
        w = 0.019
        x = np.linspace(-w, w, 5)
        laces.append(tube(np.stack([x, y + 0.004 + 0.003 * np.sign(x) * (np.abs(x) / w), f + 0.0025 - 0.017 * (x / w) ** 2], 1), 0.0022, 5))
    c = _on_foot('boots', join(*laces), CLOTH, 'dark')
    c.uv[:] = PLAIN
    return a + b + c


@lru_cache
def shoes() -> Part:
    """Low shoes for off duty: a soft upper on a light sole."""
    upper = [
        (0.024, 0.182, 0.070, 0.0470), (0.036, 0.182, 0.071, 0.0470), (0.050, 0.170, 0.070, 0.0450), (0.060, 0.150, 0.069, 0.0425),
        (0.070, 0.124, 0.067, 0.0400), (0.080, 0.098, 0.065, 0.0385), (0.090, 0.078, 0.063, 0.0380), (0.097, 0.068, 0.062, 0.0385), (0.099, 0.062, 0.058, 0.0350), (0.090, 0.056, 0.054, 0.0320),
    ]
    sole = [(0.0, 0.180, 0.068, 0.0450), (0.005, 0.190, 0.076, 0.0510), (0.026, 0.191, 0.077, 0.0520), (0.033, 0.183, 0.0715, 0.0480)]
    laces = []
    for y, f in ((0.063, 0.142), (0.071, 0.121), (0.079, 0.100), (0.087, 0.083)):
        x = np.linspace(-0.016, 0.016, 5)
        laces.append(tube(np.stack([x, np.full(5, y + 0.004), f + 0.003 - 0.008 * (x / 0.016) ** 2], 1), 0.0024, 5))
    c = _on_foot('shoes', join(*laces), CLOTH, 'white')
    c.uv[:] = PLAIN
    return _on_foot('shoes', grid(_foot_rows(upper), True), LEATHER, 'boots') + _on_foot('shoes', grid(_foot_rows(sole), True, 0), RUBBER, 'white') + c


# ---- Collars -------------------------------------------------------------------------------------


@lru_cache
def _neckline(source, n=48):
    """The neck edge of a garment, as `n` points evenly round from the front: (base mix, places)."""
    on, off, q, _, _ = garment(source)
    p = on @ average_body() + off
    e = np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]), 1)
    e = e[e[:, 0] != e[:, 1]]
    u, c = np.unique(e, axis=0, return_counts=True)
    rim = np.unique(u[c == 1])
    rim = rim[(p[rim, 1] > 1.33) & (np.abs(p[rim, 0]) < 0.12)]
    c = np.array([0, 0, 0.012])
    a = np.arctan2(p[rim, 0] - c[0], p[rim, 2] - c[2])
    o = np.argsort(a)
    rim, a = rim[o], a[o]
    want = np.linspace(0, 2 * np.pi, n, endpoint=False)
    want = np.where(want > np.pi, want - 2 * np.pi, want)
    ext = np.concatenate([a - 2 * np.pi, a, a + 2 * np.pi])
    idx = np.concatenate([rim, rim, rim])
    k = np.searchsorted(ext, want)
    t = (want - ext[k - 1]) / np.maximum(1e-9, ext[k] - ext[k - 1])
    rows = np.repeat(np.arange(n), 2)
    m = sp.csr_matrix((np.stack([1 - t, t], 1).ravel(), (rows, np.stack([idx[k - 1], idx[k]], 1).ravel())), shape=(n, on.shape[0]))
    return m @ on, m @ p, want


@lru_cache
def _neck(n=48):
    """How far the skin of the neck is from its middle line, by height along it and direction."""
    _, f, _, _, _ = base()
    v = average_body()
    ids = np.unique(np.concatenate([f[_islands()['head']].ravel(), f[_islands()['body']].ravel()]))
    p = v[ids]
    p = p[(p[:, 1] > 1.34) & (p[:, 1] < 1.56) & (np.abs(p[:, 0]) < 0.12)]
    return p


NECK_AT, NECK_DIR = np.array([0, 1.40, 0.004]), np.array([0, 0.94, 0.34])


def _neck_radius(h, a):
    p = _neck()
    rel = p - NECK_AT
    along = rel @ NECK_DIR
    side = np.array([1.0, 0, 0])
    front = np.cross(side, NECK_DIR)
    x, z = rel @ side, rel @ front
    ang, r = np.arctan2(x, z), np.hypot(x, z)
    d = np.abs(np.angle(np.exp(1j * (ang - a))))
    w = np.exp(-((d / 0.16) ** 2) - ((along - h) / 0.010) ** 2)
    return (w * r).sum() / max(1e-9, w.sum())


def _collar(name, source, shape, mat=CLOTH, slot='main', n=96, closed=True, soft=0, neck=(), lining=None):
    """`shape(angle)` → rows (up along the neck, out from its skin) from the edge of the garment on.
    `neck` says how much each of them moves with the neck rather than with the garment. A row of the
    lining moves exactly like the row it lies behind (`lining`), so that it never comes through."""
    on0, p0, ang = _neckline(source, n)
    side = np.array([1.0, 0, 0])
    front = np.cross(side, NECK_DIR)
    cols = []
    # The edge it is sewn to wavers with the folds; the collar's own edges run true.
    level = np.fft.rfft((p0 - NECK_AT) @ NECK_DIR)
    level[4:] = 0
    level = np.fft.irfft(level, len(p0))
    for a, start, h0 in zip(ang, p0, level):
        # Starts just outside the garment's edge and a little below it, so no gap shows.
        pts = [start + 0.0015 * np.array([np.sin(a), 0, np.cos(a)]) - [0, 0.006, 0], start + 0.0030 * np.array([np.sin(a), 0.6, np.cos(a)])]
        for up, out in shape(a):
            h = h0 + up
            r = _neck_radius(max(h, 0.0), a) + out
            pts.append(NECK_AT + NECK_DIR * h + r * (np.sin(a) * side + np.cos(a) * front))
        cols.append(pts)
    p = np.array(cols).transpose(1, 0, 2)
    v, t, uv = grid(p[::-1], closed)
    part = fix(name, v, t, np.broadcast_to(PLAIN, (len(v), 2)) + uv * [0.05, 0.05], mat, slot, to='body', soft=soft)
    # The lower edge moves with the garment, the upper one with the neck.
    rows, cc = p.shape[0], len(v) // p.shape[0]
    share = np.clip((np.arange(rows) - 1) / 2, 0, 1)  # the first two are the edge it is sewn to
    share[2 : 2 + len(neck)] = neck
    behind = np.arange(rows)
    for row, front in (lining or {}).items():
        behind[2 + row] = 2 + front
    share = np.repeat(share[::-1], cc)
    col = np.tile(np.arange(cc) % n, rows)
    where = part.at()
    lead = ((rows - 1 - behind[::-1])[:, None] * cc + np.arange(cc)).ravel()
    part.on = part.on[lead]
    share = share[lead]
    part.on = sp.csr_matrix(sp.diags(share) @ part.on + sp.diags(1 - share) @ on0[col])
    part.off = where - part.on @ average_body()
    return part


def _gap(a, w):
    """0 in the middle of the front, 1 beyond `w` radians from it."""
    return smoothstep(w * 0.5, w, np.abs(a))


@lru_cache
def stand_collar(source='suit') -> Part:
    def shape(a):
        # Two rounded corners meet at the front.
        h = 0.034 * (0.56 + 0.44 * np.sqrt(1 - (1 - min(1, abs(a) / 0.20)) ** 2))
        return [(h * 0.55, 0.0095), (h, 0.0080), (h + 0.0013, 0.0064), (h - 0.001, 0.0046), (h * 0.4, 0.0040)]

    return _collar('stand-collar', source, shape)


@lru_cache
def shirt_collar(source='suit') -> Part:
    def shape(a):
        g = _gap(a, 0.30)
        h = 0.026 * (0.25 + 0.75 * g) + 0.008 * smoothstep(1.2, 3.0, abs(a))
        fall = 0.030 + 0.030 * np.exp(-(((abs(a) - 0.42) / 0.30) ** 2)) * g
        out = (0.011 + 0.017 * np.exp(-(((abs(a) - 0.40) / 0.5) ** 2))) * g  # only the leaves stand out
        return [
            (h * 0.7, 0.0065), (h, 0.0085), (h + 0.0015, 0.0105), (h - 0.003, 0.0130),
            (h - fall * 0.55 * g - 0.002, 0.0135 + out * 0.55), (h - fall * g - 0.003, 0.0125 + out), (h - fall * g - 0.002, 0.0095 + out), (h - fall * 0.5 * g - 0.006, 0.0105 + out * 0.4),
        ]

    # The fold goes with the neck; the leaves' tips lie on the shirt.
    return _collar('shirt-collar', source, shape, neck=(0.5, 1, 1, 1, 0.6, 0.2, 0.2, 0.6), lining={6: 5, 7: 4})


@lru_cache
def rib_collar(source='tee') -> Part:
    return _collar('rib-collar', source, lambda a: [(0.009, 0.0085), (0.015, 0.0060), (0.0155, 0.0035), (0.010, 0.0025)])


# ---- On the clothes ------------------------------------------------------------------------------


@lru_cache
def _round(source, y0, y1, n=40, z0=0.004):
    """How far a garment reaches out at a height, in `n` directions from the front."""
    on, off, _, _, _ = garment(source)
    p = on @ average_body() + off
    p = p[(p[:, 1] > y0) & (p[:, 1] < y1) & (np.abs(p[:, 0]) < 0.24)]
    a, r = np.arctan2(p[:, 0], p[:, 2] - z0), np.hypot(p[:, 0], p[:, 2] - z0)
    want = np.linspace(0, 2 * np.pi, n, endpoint=False)
    out = []
    for w in want:
        d = np.abs(np.angle(np.exp(1j * (a - w))))
        k = d < 0.12
        out.append(np.quantile(r[k], 0.85))
    out = np.array(out)
    for _ in range(3):
        out = (np.roll(out, 1) + 2 * out + np.roll(out, -1)) / 4
    return want, out, z0


@lru_cache
def belt(source='suit') -> Part:
    a, r, z0 = _round(source, 0.955, 0.992)
    rows = []
    for dy, dr in ((0.988, -0.004), (0.989, 0.0035), (0.986, 0.0055), (0.958, 0.0055), (0.955, 0.0035), (0.956, -0.004)):
        rows.append(np.stack([np.sin(a) * (r + dr), np.full(len(a), dy), z0 + np.cos(a) * (r + dr)], 1))
    v, t, uv = grid(np.array(rows), True)
    strap = fix('belt', v, t, uv, LEATHER, 'dark')
    front = z0 + r[0] + 0.0075
    plate = join(cube(0.050, 0.038, 0.005, (0, 0.972, front)))
    return strap + fix('belt', *plate, METAL, 'metal', rigid=(0, 0.972, front - 0.01))


@lru_cache
def boards(bars=(1, 1), source='jacket') -> Part:
    """Shoulder boards, for officers. `bars`: how wide each is, from the shoulder in; 1 is a full one."""
    on, off, q, _, _ = garment(source)
    p = on @ average_body() + off
    from scipy.interpolate import griddata

    m = (p[:, 1] > 1.27) & (p[:, 0] > 0.04) & (p[:, 0] < 0.20) & (np.abs(p[:, 2]) < 0.09)
    out = None
    for k in (1, -1):
        rows = []
        for i, s in enumerate(np.linspace(0, 1, 8)):
            x = 0.074 + 0.088 * s
            w = 0.0215 * (np.sqrt(max(0.0, 1 - (max(0, 0.16 - s) / 0.16) ** 2)) * 0.5 + 0.5)
            cols = []
            for u in (-1, -1, -0.5, 0, 0.5, 1, 1):
                cols.append((x, 0.004 + u * w))
            cols = np.array(cols)
            y = griddata(p[m][:, [0, 2]], p[m][:, 1], cols, 'linear')
            y = np.where(np.isfinite(y), y, np.nanmean(y))
            y = y * 0.35 + 0.65 * np.nanmax(y)
            lift = np.array([-0.004, 0.0035, 0.0055, 0.006, 0.0055, 0.0035, -0.004])
            rows.append(np.stack([k * cols[:, 0], y + lift, cols[:, 1]], 1))
        rows = np.array(rows)
        ends = [rows[0] - [0, 0.006, 0], *rows, rows[-1] - [0, 0.006, 0]]
        v, t, uv = grid(np.array(ends))
        mid = rows.reshape(-1, 3).mean(0)
        a = fix('boards', v, t[:, ::-1] if k > 0 else t, uv, FELT, 'dark', rigid=mid - [0, 0.008, 0])
        s = 0.90
        for wide in bars:
            half = 0.0046 * wide
            s -= half / 0.088
            i = s * 7
            r0 = rows[int(i)] * (1 - i % 1) + rows[int(i) + 1] * (i % 1)
            d = np.array([k * half, -0.0012 * wide, 0])
            st = np.array([r0[1:-1] - d + [0, 0.0010, 0], r0[1:-1] + d + [0, 0.0010, 0]])
            v2, t2, uv2 = grid(st)
            a = a + fix('boards', v2, t2[:, ::-1] if k > 0 else t2, uv2, METAL, 'metal', rigid=mid - [0, 0.008, 0])
            s -= (half + 0.0052) / 0.088
        out = a if out is None else out + a
    # They bend with the shoulder as the cloth under them does.
    under = cloth('under', source)
    _, near = cKDTree(under.at()).query(out.at(), k=6)
    out.w = under.weights()[near].mean(1)
    return out


def _sleeve(source, side):
    """The outside of a sleeve laid flat: what a point is made of that lies `z` in front of the arm's
    middle and `arm` metres down from the shoulder. Returns a function (z, arm) → (mix, places, out)."""
    from .wear import SLEEVE, _down

    on, off, q, _, panel = garment(source)
    p = on @ average_body() + off
    j = rest_joints()
    a, b = j['upperarm_l'], j['lowerarm_l']
    along = (b - a) / np.linalg.norm(b - a)
    out = np.cross(along, [0, 0, 1.0])
    out *= np.sign(out[0]) / np.linalg.norm(out)
    m = p * [side, 1, 1]
    t = quads_to_tris(q[(panel == SLEEVE) & (m[q].mean(1)[:, 0] > 0)])
    n = tri_normals(relax(m, np.c_[t, t[:, 2]], len(m), 10, rim=True), t if side > 0 else t[:, ::-1])
    flat = np.stack([m[:, 2], _down(m, 'arm')], 1)
    # The outside only: not the cloth that gathers under the arm.
    keep = ((n[t] @ out).mean(1) > 0.15) & (((m[t] - a) @ out).min(1) > 0.018) & (flat[t][..., 1].max(1) < 0.24)
    t = t[keep]
    A, B, C = (flat[t[:, i]] for i in range(3))
    det = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1])

    def at(points):
        rows, w3 = [], []
        for z, s in points:
            u = ((z - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (s - A[:, 1])) / det
            v = ((B[:, 0] - A[:, 0]) * (s - A[:, 1]) - (z - A[:, 0]) * (B[:, 1] - A[:, 1])) / det
            w = np.stack([1 - u - v, u, v], 1)
            k = w.min(1).argmax()  # the triangle it is in, or the nearest to that
            rows.append(t[k]), w3.append(np.clip(w[k], 0, 1) / np.clip(w[k], 0, 1).sum())
        rows, w3 = np.array(rows), np.array(w3)
        mix = sp.csr_matrix((w3.ravel(), (np.repeat(np.arange(len(rows)), 3), rows.ravel())), shape=(len(rows), len(p)))
        k = mix @ n * [side, 1, 1]
        return mix @ on, mix @ p, k / np.linalg.norm(k, axis=1, keepdims=True)

    return at


@lru_cache
def chevrons(count, star=False, source='suit') -> Part:
    """A rating's badge, sewn on both sleeves below the department's colour: chevrons, and a chief's star."""
    out = None
    high = 0.013 + 0.0095 * count + (0.016 if star else 0)
    top = 0.071
    mid = 0.010
    for side in (1, -1):
        at = _sleeve(source, side)

        def patch(points, t, lift, mat, slot):
            on, p, n = at([(mid + z, top + s) for z, s in points])
            q = p + n * np.asarray(lift)[:, None]
            t = np.asarray(t)
            return Part('chevrons', on, q - on @ average_body(), t if side > 0 else t[:, ::-1], np.asarray(points) * 1.0 + PLAIN, mat, slot)

        # The badge itself: stiff cloth, its edge turned down to the sleeve.
        zs, ss = np.linspace(-0.0225, 0.0225, 7), np.linspace(-0.004, high + 0.004, 6)
        g = [(z, s) for s in ss for z in zs]
        edge = np.array([(i in (0, 5)) or (j in (0, 6)) for i in range(6) for j in range(7)])
        i = np.arange(42).reshape(6, 7)
        a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        t = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        part = patch(g, t, np.where(edge, -0.0010, 0.0026), FELT, 'dark')
        marks, tris = [], []
        for k in range(count):
            s0 = (0.016 if star else 0) + 0.0095 * k
            for one in (-1, 1):
                n0 = len(marks)
                for u in np.linspace(0, 1, 4):
                    marks += [(one * 0.0175 * (1 - u), s0 + 0.0105 * u), (one * 0.0175 * (1 - u), s0 + 0.0105 * u + 0.0056)]
                for u in range(3):
                    a, b, c, d = (n0 + 2 * u + x for x in (0, 2, 3, 1))
                    tris += [(a, b, c), (a, c, d)] if one < 0 else [(a, c, b), (a, d, c)]
        if star:
            n0 = len(marks)
            marks.append((0, 0.0065))
            for k in range(10):
                r = 0.0078 if k % 2 == 0 else 0.0033
                marks.append((r * np.sin(k * np.pi / 5), 0.0065 - r * np.cos(k * np.pi / 5)))
            tris += [(n0, n0 + 1 + k, n0 + 1 + (k + 1) % 10) for k in range(10)]
        part = part + patch(marks, tris, np.full(len(marks), 0.0036), CLOTH, 'metal')
        out = part if out is None else out + part
    out.levels = [out.t, out.t, out.t[:0]]
    return out


@lru_cache
def tags(source='tee') -> Part:
    """Two identity plates on a ball chain, over the undershirt."""
    on, off, _, _, panel = garment(source)
    p = on @ average_body() + off
    front = p[(p[:, 2] > 0.0) & (np.abs(p[:, 0]) < 0.12) & (p[:, 1] > 1.15)]

    def reach(x, y):
        k = np.exp(-(((front[:, 0] - x) / 0.018) ** 2) - ((front[:, 1] - y) / 0.018) ** 2)
        return (k * front[:, 2]).sum() / k.sum()

    _, rim, angle = _neckline(source)
    chain = []
    for side in (-1, 1):
        path = []
        for u in np.linspace(0, 1, 16):
            x, y = side * 0.064 * (1 - u) ** 0.85, 1.392 - 0.132 * u ** 1.15
            path.append((x, y, reach(x, y) + 0.0032))
        # Up over the neckband, and in behind it.
        edge = rim[np.abs(angle - side * 1.02).argmin()]
        away = np.array([np.sin(side * 1.02), 0, np.cos(1.02)])
        chain.append(tube([edge + away * -0.004 + [0, 0.019, 0], edge + away * 0.0085 + [0, 0.020, 0], edge + away * 0.0085 + [0, 0.006, 0], *path[1:]], 0.0014, 5))
    low = np.array([0, 1.258, reach(0, 1.25) + 0.004])
    t = fix('tags', *join(*chain), METAL, 'metal')
    plates = []
    for x, y, lean, z in ((-0.005, -0.024, 0.10, 0.0), (0.006, -0.027, -0.16, 0.0024)):
        v, f, uv = cube(0.027, 0.046, 0.0016, r=0.0006)
        c, s = np.cos(lean), np.sin(lean)
        v = v @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])
        # They hang from their hole and lie against the shirt.
        slope = (reach(0, 1.262) - reach(0, 1.215)) / 0.047
        v = v + [x, y, 0]
        v[:, 2] += z - v[:, 1] * -slope
        plates.append((v + low, f, uv))
    return t + fix('tags', *join(*plates), METAL, 'metal', rigid=low - [0, 0.02, 0.005])


@lru_cache
def vest(source='suit') -> Part:
    """What marines carry on watch: a webbing vest with pouches, a radio, a canteen and a holster."""
    on, off, q, _, panel = garment(source)
    p = on @ average_body() + off
    body = p[np.unique(q[panel < 2])]
    hips = p[np.unique(q[(panel == 2) | (panel == 3)])]
    z0 = 0.004

    def round_(y, a, points=body):
        """How far the shirt reaches at a height, in directions `a` from the front."""
        near = points[np.abs(points[:, 1] - y) < 0.022]
        ang, r = np.arctan2(near[:, 0], near[:, 2] - z0), np.hypot(near[:, 0], near[:, 2] - z0)
        d = np.abs(np.angle(np.exp(1j * (ang[None] - np.asarray(a)[:, None]))))
        return np.array([np.quantile(r[k], 0.88) if (k := row < 0.13).sum() > 3 else np.nan for row in d])

    # Rows from the bottom up: how high, how far off the shirt (webbing stands out a little).
    rows = [(1.022, 0.010), (1.024, 0.0165)]
    for y in (1.045, 1.085, 1.125, 1.165):
        rows += [(y, 0.0165), (y + 0.003, 0.0195), (y + 0.024, 0.0195), (y + 0.027, 0.0165)]
    rows += [(1.215, 0.0165), (1.240, 0.0165), (1.265, 0.0165), (1.290, 0.0165), (1.315, 0.0160), (1.338, 0.0155), (1.340, 0.008)]
    ys, outs = np.array(rows).T
    n = 25
    shell = []
    for middle, wide in ((0.0, [1.60, 1.60, 1.22, 0.98, 0.86]), (np.pi, [1.60, 1.60, 1.22, 1.02, 0.92])):
        half = np.interp(ys, [1.0, 1.205, 1.245, 1.295, 1.34], wide)
        u = np.concatenate([[-1], np.linspace(-1, 1, n), [1]])
        r = np.array([round_(y, middle + h * u) for y, h in zip(ys, half)])
        bad = np.isnan(r)
        r[bad] = np.interp(np.nonzero(bad)[0], np.nonzero(~bad)[0], r[~bad])
        # Webbing is stiff: it lies on the folds, not in them.
        for _ in range(6):
            s = r.copy()
            s[:, 1:-1] = (r[:, :-2] + 2 * r[:, 1:-1] + r[:, 2:]) / 4
            s[1:-1] = (s[:-2] + 2 * s[1:-1] + s[2:]) / 4
            r = np.maximum(s, r - 0.003)
        lift = outs[:, None] * np.ones(n + 2)
        lift[:, [0, -1]] = 0.004
        a = middle + half[:, None] * u
        g = np.stack([np.sin(a) * (r + lift), np.broadcast_to(ys[:, None], a.shape), z0 + np.cos(a) * (r + lift)], -1)
        shell.append(grid(g))
        if middle == 0:
            front = [(h * u[1:-1], row[1:-1]) for h, row in zip(half, r)]

    def face(y, a):
        return float(np.interp(y, ys, [np.interp(a, where, row) for where, row in front]))

    # Over the shoulders, measured round a line through them.
    for side in (1, -1):
        cols = []
        for x, up in zip(np.array([0.066, 0.066, 0.079, 0.092, 0.105, 0.105]), (-0.002, 0.0145, 0.016, 0.016, 0.0145, -0.002)):
            near = body[np.abs(body[:, 0] - side * x) < 0.012]
            ang, r = np.arctan2(near[:, 1] - 1.28, near[:, 2]), np.hypot(near[:, 1] - 1.28, near[:, 2])
            th = np.linspace(0.16, np.pi - 0.14, 17)
            reach = np.array([np.quantile(r[np.abs(ang - k) < 0.16], 0.85) for k in th])
            for _ in range(2):
                reach[1:-1] = (reach[:-2] + 2 * reach[1:-1] + reach[2:]) / 4
            far = reach + up + 0.0125 * smoothstep(0.62, 0.30, np.minimum(th, np.pi - th))
            cols.append(np.stack([np.full(17, side * x), 1.28 + np.sin(th) * far, np.cos(th) * far], 1))
        g = grid(np.array(cols).transpose(1, 0, 2))
        shell.append(g if side < 0 else flip(g))
    v, t, uv = join(*shell)
    part = fix('vest', v, t, np.broadcast_to(PLAIN, uv.shape) + 0.05 * uv, CLOTH, 'second')
    under = cloth('under', source)
    _, near = cKDTree(under.at()).query(part.at(), k=6)
    part.w = under.weights()[near].mean(1)
    # It is stiff: a raised arm moves the shoulder under it, but doesn't pull it out of shape.
    arms = [k for k, name in enumerate(order()) if 'arm' in name or 'hand' in name]
    chest = order().index('spine_03')
    part.w[:, chest] += 0.9 * part.w[:, arms].sum(1)
    part.w[:, arms] *= 0.1

    def stick(mesh, y, a, off, mat=CLOTH, slot='second', reach=None):
        """Something fixed on the vest, facing the way the vest does there."""
        c, s = np.cos(a), np.sin(a)
        r = (face(y, a) if reach is None else reach) + off
        turn = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        at = np.array([np.sin(a) * r, y, z0 + np.cos(a) * r])
        v, t, uv = mesh
        return fix('vest', v @ turn + at, t, np.broadcast_to(PLAIN, uv.shape) + 0.05 * uv, mat, slot, rigid=at - np.array([np.sin(a), 0, np.cos(a)]) * 0.02)

    for a in (-0.60, -0.02, 0.56):  # magazines
        part += stick(join(cube(0.064, 0.112, 0.032, (0, 0, 0.012), 0.006), cube(0.068, 0.046, 0.039, (0, 0.038, 0.013), 0.006)), 1.092, a, 0.0175)
        part += stick(cube(0.016, 0.022, 0.004, (0, 0.012, 0.034), 0.001), 1.092, a, 0.0175, RUBBER, 'dark')
    part += stick(join(cube(0.050, 0.082, 0.028, (0, 0, 0.012), 0.004), tube([(0.014, 0.036, 0.012), (0.015, 0.066, 0.012), (0.017, 0.096, 0.010)], 0.0036, 6), tube([(-0.012, 0.036, 0.014), (-0.012, 0.052, 0.014)], 0.006, 8)), 1.262, 0.52, 0.0165, RUBBER, 'dark')
    part += stick(cube(0.058, 0.030, 0.032, (0, -0.022, 0.013), 0.004), 1.262, 0.52, 0.0165)
    side = float(round_(1.075, [2.05])[0])
    part += stick(join(cube(0.082, 0.120, 0.046, (0, 0, 0.018), 0.014), cube(0.086, 0.044, 0.050, (0, 0.046, 0.018), 0.012)), 1.085, 2.05, 0.017, reach=side)
    # A pistol in its holster, low on the right hip.
    hip = float(np.nanmax(round_(0.90, [-1.35, -1.25], hips)))
    part += stick(join(cube(0.056, 0.150, 0.030, (0, -0.020, 0.008), 0.006), cube(0.060, 0.050, 0.036, (0, 0.034, 0.009), 0.006)), 0.895, -1.22, 0.006, LEATHER, 'dark', hip)
    grip = cube(0.030, 0.070, 0.022, r=0.005)
    co, si = np.cos(0.32), np.sin(0.32)
    grip = (grip[0] @ np.array([[co, si, 0], [-si, co, 0], [0, 0, 1.0]]) + [0.012, 0.070, 0.008], grip[1], grip[2])
    part += stick(grip, 0.895, -1.22, 0.006, RUBBER, 'dark', hip)
    return part


@lru_cache
def apron(source='suit') -> Part:
    on, off, _, _, _ = garment(source)
    p = on @ average_body() + off
    ys = np.linspace(1.235, 0.53, 20)
    cols = np.linspace(-1, 1, 15)
    rows = []
    for y in ys:
        half = np.interp(y, [0.53, 0.90, 1.02, 1.08, 1.235], [0.200, 0.195, 0.180, 0.125, 0.100])
        near = p[(np.abs(p[:, 1] - y) < 0.05) & (p[:, 2] > -0.02) & (np.abs(p[:, 0]) < 0.26)]
        row = []
        for c in cols:
            x = c * half
            k = np.exp(-(((near[:, 0] - x) / 0.045) ** 2))
            z = (near[:, 2] + 0.03 * np.log(np.maximum(k, 1e-9))).max() + np.interp(y, [0.80, 0.92], [0.017, 0.012])
            row.append((x, y, z))
        rows.append(row)
    g = np.array(rows)
    for _ in range(3):
        g[1:-1, :, 2] = np.maximum(g[1:-1, :, 2], (g[:-2, :, 2] + g[2:, :, 2]) / 2)
    strap = []
    for k in (1, -1):
        s = g[0, -1 if k > 0 else 0]
        strap.append(tube([s + [0, -0.004, 0], s + [-k * 0.012, 0.055, -0.012], (k * 0.066, 1.372, 0.052), (k * 0.060, 1.405, 0.0), (k * 0.030, 1.408, -0.052), (0, 1.404, -0.060)], 0.0045, 6))
    # One layer: cloth is drawn from both sides.
    v, t, uv = flip(grid(g))
    part = fix('apron', v, t, PLAIN + 0.1 * uv, CLOTH, 'white')
    # Its middle hangs between the thighs instead of going along with one of them.
    w = np.asarray(part.weights()).reshape(len(ys), len(cols), -1)
    mid = len(cols) // 2
    w[:, mid] = (w[:, mid - 1] + w[:, mid + 1]) / 2
    part.w = w.reshape(len(v), -1)
    tie = fix('apron', *join(*strap), CLOTH, 'white', to='body')
    tie.uv[:] = PLAIN
    return part + tie


# ---- On the head ---------------------------------------------------------------------------------


@lru_cache
def _skull():
    """The bare head: corners above the ears' lower edge, without the ears."""
    _, f, _, _, _ = base()
    v = average_body()
    return v[np.unique(f[_islands()['head']])]


HEAD = np.array([0, 1.575, 0.040])  # about the middle of the skull


def _head_radius(d, wide=0.10):
    """How far the head reaches from HEAD in the directions d (rows of unit vectors)."""
    p = _skull() - HEAD
    r = np.linalg.norm(p, axis=1)
    c = d @ (p / r[:, None]).T
    w = np.exp((c - 1) / (wide * wide / 2))
    return (w * r).sum(1) / w.sum(1)


def _dirs(tilt, seg, lat):
    """Directions round the head: `lat` radians above a plane that is tilted up in front by `tilt`."""
    k = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    d = np.stack([np.sin(k) * np.cos(lat), np.full(seg, np.sin(lat)), np.cos(k) * np.cos(lat)], 1)
    c, s = np.cos(tilt), np.sin(tilt)
    return np.stack([d[:, 0], d[:, 1] * c + d[:, 2] * s, d[:, 2] * c - d[:, 1] * s], 1), k


@lru_cache
def cap() -> Part:
    """The ship's cap: six panels and a curved peak."""
    seg, tilt, rows = 30, 0.10, []
    for i, lat in enumerate((0.02, 0.05, 0.22, 0.42, 0.62, 0.84, 1.08, 1.32, 1.50)):
        d, k = _dirs(tilt, seg, lat)
        r = _head_radius(d) + 0.0085 + 0.009 * np.sin(min(1.0, i / 5) * np.pi / 2) - 0.006 * (i == 0)
        r = r + 0.010 * np.clip(d[:, 2], 0, 1) * np.sin(min(1, i / 4) * np.pi / 2)  # stands up in front
        rows.append(HEAD + d * r[:, None])
    dome = grid(np.array(rows), True, -1)
    k = np.linspace(-1.02, 1.02, 13)
    d = np.stack([np.sin(k), np.full(13, 0.04), np.cos(k)], 1)
    c, s = np.cos(tilt), np.sin(tilt)
    d = np.stack([d[:, 0], d[:, 1] * c + d[:, 2] * s, d[:, 2] * c - d[:, 1] * s], 1)
    r = _head_radius(d / np.linalg.norm(d, axis=1, keepdims=True)) + 0.008
    e = HEAD + d * r[:, None]
    peak = []
    for u, drop in ((0, 0.0), (0.35, 0.002), (0.7, 0.006), (1.0, 0.012)):
        L = 0.066 * np.sqrt(np.clip(1 - (k / 1.10) ** 2, 0, 1))
        q = e + np.stack([0.12 * u * np.sin(k) * L, -drop - 0.018 * (k / 1.02) ** 2 * u, u * L], 1)
        peak.append(q)
    peak = np.array(peak)
    top, under = grid(peak), flip(grid(peak - [0, 0.0028, 0]))
    m = join(dome, flip(top), flip(under))
    a = fix('cap', *m, FELT, 'main', to='body', joint='head')
    # A badge on the front, a button on top.
    d, _ = _dirs(tilt, 1, 0.34)
    at = HEAD + d[0] * (_head_radius(d)[0] + 0.0300)
    badge = cube(0.030, 0.026, 0.003, (0, 0, 0))
    lean = np.array([[1, 0, 0], [0, 0.95, -0.32], [0, 0.32, 0.95]])
    b = fix('cap', badge[0] @ lean.T + at, badge[1], badge[2], METAL, 'metal', to='body', joint='head', rigid=at)
    return a + b


@lru_cache
def field_cap() -> Part:
    """The working cap of marines and deck gangs: straight sides, a flat top, a short stiff peak."""
    seg, tilt = 32, 0.09
    d, k = _dirs(tilt, seg, 0.03)
    base_ = HEAD + d * (_head_radius(d) + 0.0090)[:, None]
    top = float(_skull()[:, 1].max()) + 0.0050
    mid = np.array([0, 0, base_[:, 2].mean()])
    rows = [base_ - (base_ - HEAD) * [0.05, 0, 0.05], base_]
    for u, out in ((0.10, 1.008), (0.36, 1.012), (0.38, 1.000), (0.66, 0.975), (0.90, 0.925), (0.985, 0.890), (1.0, 0.860)):
        # The crown is a little higher in front.
        high = top + 0.004 * np.cos(k)
        y = base_[:, 1] + (high - base_[:, 1]) * u
        lean = np.array([0, 0, -0.10 * u * (top - 1.60)])
        # Never inside the head, whatever its shape at that height.
        flat = (base_ - mid) * [1, 0, 1] * out
        rows.append(np.stack([flat[:, 0], y, mid[2] + flat[:, 2]], 1) + lean)
    last = rows[-1]
    for s, dip in ((0.93, 0.0), (0.5, 0.0025), (0.12, 0.003)):
        c = last.mean(0)
        rows.append(c + (last - c) * [s, 1, s] - [0, dip, 0])
    dome = grid(np.array(rows), True, -1)
    a = np.linspace(-0.98, 0.98, 13)
    d = np.stack([np.sin(a), np.full(13, 0.02), np.cos(a)], 1)
    c, s = np.cos(tilt), np.sin(tilt)
    d = np.stack([d[:, 0], d[:, 1] * c + d[:, 2] * s, d[:, 2] * c - d[:, 1] * s], 1)
    e = HEAD + d * (_head_radius(d / np.linalg.norm(d, axis=1, keepdims=True)) + 0.0085)[:, None]
    peak = []
    for u, drop in ((0, 0.0), (0.4, 0.004), (0.75, 0.010), (1.0, 0.017)):
        L = 0.054 * np.clip(1 - (np.abs(a) / 0.982) ** 2.6, 0, 1) ** 0.6
        peak.append(e + np.stack([0.10 * u * np.sin(a) * L, -drop * L / 0.054 - 0.10 * (a / 0.98) ** 2 * u * L, u * L], 1))
    peak = np.array(peak)
    m = join(dome, flip(flip(grid(peak))), flip(grid(peak - [0, 0.0030, 0])))
    return fix('field-cap', *m, FELT, 'main', to='body', joint='head')


@lru_cache
def beret() -> Part:
    seg, tilt = 30, 0.24
    rows = []
    for lat, out in ((0.02, 0.004), (0.03, 0.0075), (0.13, 0.0085), (0.17, 0.006)):
        d, k = _dirs(tilt, seg, lat)
        rows.append(HEAD + d * (_head_radius(d) + out)[:, None])
    d, k = _dirs(tilt, seg, 0.30)
    lean = 0.5 - 0.5 * np.sin(k + 0.5)  # hangs over the right ear
    body = []
    for lat, out in ((0.34, 0.020), (0.52, 0.030), (0.74, 0.024), (1.0, 0.014), (1.28, 0.010), (1.49, 0.010)):
        d, k = _dirs(tilt, seg, lat)
        r = _head_radius(d) + out + lean * 0.030 * np.exp(-(((lat - 0.42) / 0.30) ** 2))
        q = HEAD + d * r[:, None]
        q[:, 1] -= lean * 0.022 * np.exp(-(((lat - 0.36) / 0.32) ** 2))
        body.append(q)
    a = fix('beret', *grid(np.array(rows[:4]), True), LEATHER, 'dark', to='body', joint='head')
    b = fix('beret', *grid(np.array(rows[3:] + body), True, -1), FELT, 'main', to='body', joint='head')
    d, _ = _dirs(tilt, 1, 0.34)
    d = np.array([[0.36, d[0][1], d[0][2]]])
    d /= np.linalg.norm(d)
    at = HEAD + d[0] * (_head_radius(d)[0] + 0.0215)
    c = cube(0.022, 0.028, 0.004)
    co, si = np.cos(0.38), np.sin(0.38)
    turn = np.array([[co, 0, si], [0, 1, 0], [-si, 0, co]]) @ np.array([[1, 0, 0], [0, 0.92, -0.39], [0, 0.39, 0.92]])
    return a + b + fix('beret', c[0] @ turn.T + at, c[1], c[2], METAL, 'metal', to='body', joint='head', rigid=at)


@lru_cache
def galley_cap() -> Part:
    """The cooks' cap: a band and a soft flat top."""
    rows = []
    for lat, out in ((0.16, 0.003), (0.17, 0.0075), (0.44, 0.0100), (0.62, 0.0150), (0.80, 0.0130), (1.10, 0.0110), (1.40, 0.0105)):
        d, _ = _dirs(0.16, 28, lat)
        rows.append(HEAD + d * (_head_radius(d) + out)[:, None])
    p = fix('galley-cap', *grid(np.array(rows), True, -1), CLOTH, 'white', to='body', joint='head')
    p.uv = np.broadcast_to(PLAIN, p.uv.shape) + 0.05 * p.uv
    return p


@lru_cache
def glasses() -> Part:
    from .skin import marks

    k = marks()
    ex, ey, ez = k['eye']
    z = ez + k['eye_r'] + 0.012
    rims = []
    for s in (-1, 1):
        a = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        e = 2 / 3.0
        x = 0.0245 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e
        y = 0.0185 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
        q = np.stack([s * (ex + 0.002) + x, ey - 0.004 + y, z - 0.004 * ((s * x + 0.02) / 0.045) ** 2], 1)
        rims.append(tube(q, 0.0016, 6, closed=True))
    rims.append(tube([(-0.0085, ey + 0.002, z), (0, ey + 0.0045, z + 0.002), (0.0085, ey + 0.002, z)], 0.0015, 6))
    for s in (-1, 1):
        rims.append(tube([(s * (ex + 0.0265), ey + 0.003, z - 0.004), (s * (ex + 0.041), ey + 0.003, z - 0.012), (s * 0.0745, ey - 0.001, 0.045), (s * 0.0745, ey - 0.004, 0.030), (s * 0.0735, ey - 0.018, 0.020)], 0.0016, 6))
    v, t, uv = join(*rims)
    # The front rests on the nose; the ends of the arms go where the ears are.
    behind = v[:, 2] < z - 0.03
    at = np.where(behind[:, None], np.stack([np.sign(v[:, 0]) * 0.070, np.full(len(v), ey), v[:, 2]], 1), np.array([0, ey - 0.008, z - 0.015]))
    return fix('glasses', v, t, uv, METAL, 'dark', to='body', joint='head', rigid=at)


@lru_cache
def headset() -> Part:
    ear = np.array([0.079, 1.532, 0.030])
    a = np.linspace(-1, 1, 17)
    d = np.stack([np.sin(a * 1.62), np.cos(a * 1.62), np.full(17, -0.05)], 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    r = np.maximum(_head_radius(d), 0.0) + 0.0145
    arc = HEAD + d * r[:, None]
    band = []
    for w, h in ((-0.009, -0.0018), (-0.009, 0.0018), (0.009, 0.0018), (0.009, -0.0018)):
        band.append(arc + np.array([0, 0, w]) + d * h)
    band = grid(np.array(band + band[:1]))
    cups = []
    for s in (-1, 1):
        rows = []
        for x, rad in ((-0.006, 0.026), (0.004, 0.031), (0.013, 0.029), (0.017, 0.020), (0.0175, 0.004)):
            k = np.linspace(0, 2 * np.pi, 16, endpoint=False)
            rows.append(np.stack([np.full(16, s * (ear[0] + x)), ear[1] + 1.12 * rad * np.sin(k), ear[2] + rad * np.cos(k)], 1))
        g = grid(np.array(rows), True)
        cups.append(g if s < 0 else flip(g))
    boom = tube([ear + [0.012, -0.010, 0.010], ear + [0.008, -0.034, 0.050], (0.058, 1.480, 0.118), (0.034, 1.474, 0.158)], 0.0021, 6)
    mic = tube([(0.040, 1.4745, 0.151), (0.034, 1.474, 0.158), (0.026, 1.4745, 0.163)], [0.004, 0.0062, 0.004], 8)
    p = fix('headset', *join(band, *cups), RUBBER, 'dark', to='body', joint='head')
    return p + fix('headset', *join(boom, mic), METAL, 'dark', to='body', joint='head', rigid=ear)


GEAR = {
    'boots': boots, 'shoes': shoes, 'stand-collar': stand_collar, 'shirt-collar': shirt_collar, 'rib-collar': rib_collar, 'belt': belt,
    'boards': boards, 'chevrons': lambda: chevrons(3, True), 'tags': tags, 'vest': vest, 'apron': apron, 'cap': cap, 'field-cap': field_cap,
    'beret': beret, 'galley-cap': galley_cap, 'glasses': glasses, 'headset': headset,
}
