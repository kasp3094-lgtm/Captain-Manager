"""The pattern all clothes are cut from: MakeHuman's smooth "tights" layer, which follows every body
shape. This module knows its topology: rings around limbs and trunk to cut along, seams, one texture
layout for every garment, and how to subdivide it.

All arrays are in the pattern's own numbering (2674 corners, 2650 quads), metres, Y up, facing +Z.
"""
from __future__ import annotations

import heapq
import os
from collections import defaultdict
from functools import lru_cache

import numpy as np
import scipy.sparse as sp

from .human import AVERAGE, base, joints, shape

WORK = os.environ.get('ART_WORK', os.path.join(os.path.dirname(__file__), '..', '..', 'artifacts', 'art'))


@lru_cache
def pattern():
    """(which vertices of the base mesh, quads)."""
    _, f, _, _, fg = base()
    t = f[fg == 'helper-tights']
    used = np.unique(t)
    m = np.full(f.max() + 20000, -1)
    m[used] = np.arange(len(used))
    return used, m[t]


@lru_cache
def average():
    used, _ = pattern()
    return shape(AVERAGE)[used]


def quad_normals(v, q):
    n = np.zeros_like(v)
    fn = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
    for k in range(4):
        np.add.at(n, q[:, k], fn)
    return n / np.maximum(1e-12, np.linalg.norm(n, axis=1, keepdims=True))


def cross2(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def edges_of(q):
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]])
    return np.unique(np.sort(e, 1), axis=0)


def relax(x, q, n, times=5, amount=0.5, rim=False):
    """Smooths values over the mesh. `rim`: open edges only along themselves, so that they stay where
    they are instead of creeping in over the cloth."""
    if rim:
        e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]])
        e, times_seen = np.unique(np.sort(e[e[:, 0] != e[:, 1]], 1), axis=0, return_counts=True)
        border = times_seen == 1
        on_rim = np.zeros(n, bool)
        on_rim[e[border]] = True
        e, border = np.concatenate([e, e[:, ::-1]]), np.tile(border, 2)
        e = e[border | ~on_rim[e[:, 0]]]
    else:
        e = edges_of(q)
        e = np.concatenate([e, e[:, ::-1]])
    a = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    d = np.maximum(1, np.asarray(a.sum(1)).ravel())
    flat = x.ndim == 1
    x = x[:, None] if flat else x
    for _ in range(times):
        x = (1 - amount) * x + amount * (a @ x) / d[:, None]
    return x[:, 0] if flat else x


@lru_cache
def _links():
    _, q = pattern()
    faces = defaultdict(list)
    near = defaultdict(set)
    for i, k in enumerate(q):
        for a, b in zip(k, np.roll(k, -1)):
            faces[(min(a, b), max(a, b))].append(i)
            near[a].add(b), near[b].add(a)
    return faces, near


def ring(point, axis):
    """The closed ring of edges around a limb or the trunk: starts at the corner nearest to `point`
    and runs as square to `axis` as the mesh lets it."""
    v = average()
    faces, near = _links()
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = int(np.argmin(np.linalg.norm(v - point, axis=1)))
    b = min(near[a], key=lambda k: abs((v[k] - v[a]) @ axis) / np.linalg.norm(v[k] - v[a]))
    out = [a, int(b)]
    while True:
        p, c = out[-2], out[-1]
        used = {f for f in faces[(min(p, c), max(p, c))]}
        nxt = [k for k in near[c] if k != p and not used & set(faces[(min(k, c), max(k, c))])]
        if not nxt:
            nxt = [k for k in near[c] if k != p]
        n = int(min(nxt, key=lambda k: abs((v[k] - v[c]) @ axis) / np.linalg.norm(v[k] - v[c]) - 0.2 * ((v[k] - v[c]) @ (v[c] - v[p])) / np.linalg.norm(v[k] - v[c]) / np.linalg.norm(v[c] - v[p])))
        if n == out[0]:
            return out
        if n in out or len(out) > 200:
            raise ValueError(f'ring at {point} does not close: {len(out)}')
        out.append(n)


def side_of_ring(rings, seed):
    """The quads reached from the corner nearest to `seed` without crossing any of the rings."""
    v = average()
    _, q = pattern()
    faces, _ = _links()
    wall = {(min(a, b), max(a, b)) for r in rings for a, b in zip(r, r[1:] + r[:1])}
    start = int(np.argmin(np.linalg.norm(v[q].mean(1) - seed, axis=1)))
    seen, todo = {start}, [start]
    while todo:
        k = q[todo.pop()]
        for a, b in zip(k, np.roll(k, -1)):
            e = (min(a, b), max(a, b))
            if e in wall:
                continue
            for f in faces[e]:
                if f not in seen:
                    seen.add(f)
                    todo.append(f)
    m = np.zeros(len(q), bool)
    m[list(seen)] = True
    return m


@lru_cache
def places():
    """Where each corner is on the body: metres down the arm from the shoulder and down the leg
    from the hip (NaN elsewhere), and whether it is on the person's left (+1) or right (-1)."""
    v = average()
    j = joints(shape(AVERAGE))

    def along(names, s):
        p = np.array([j[f'{n}_{s}'] for n in names])
        best, at = np.full(len(v), 9.0), np.zeros(len(v))
        run = 0.0
        for a, b in zip(p[:-1], p[1:]):
            L = np.linalg.norm(b - a)
            t = (v - a) @ (b - a) / L / L
            t = np.clip(t, 0 if run else -0.5, 1 if b is not p[-1] else 1.5)
            d = np.linalg.norm(v - a - t[:, None] * (b - a), axis=1)
            at = np.where(d < best, run + t * L, at)
            best = np.minimum(d, best)
            run += L
        return at, best, run

    arm, leg = np.full(len(v), np.nan), np.full(len(v), np.nan)
    for s, k in (('l', 1), ('r', -1)):
        a, _, _ = along(('upperarm', 'lowerarm', 'hand'), s)
        l, _, _ = along(('thigh', 'calf', 'foot'), s)
        on_arm = _arm_quads(k)
        u = np.unique(pattern()[1][on_arm])
        arm[u] = a[u]
        lower = (v[:, 0] * k > -0.001) & (v[:, 1] < 0.86) & np.isnan(arm)
        leg[lower] = l[lower]
    return arm, leg, np.where(v[:, 0] >= 0, 1, -1)


@lru_cache
def armhole(k):
    """The ring where a sleeve is sewn on: the mesh has none there, so it's the edges nearest to a
    slanted plane through the shoulder."""
    v = average()
    at, square = np.array([k * 0.172, 1.33, 0.0]), np.array([k * 0.90, -0.43, 0.0])
    off = np.abs((v - at) @ square) + np.where(v[:, 0] * k > 0.08, 0, 9) + np.where(v[:, 1] > 1.1, 0, 9)
    n = quad_normals(v, pattern()[1])
    top = min(np.nonzero(off < 0.02)[0], key=lambda i: -v[i, 1])
    pit = min(np.nonzero(off < 0.02)[0], key=lambda i: v[i, 1] + abs(v[i, 2] - v[top, 2]) * 0.3)
    out = []
    for s in (1, -1):  # over the front, then back up behind
        p = path(int(top), int(pit), lambda a, b: 1 + 50 * (off[a] + off[b]) + (12 if (n[a][2] + n[b][2]) * s < -0.25 else 0))
        out.append(p)
    return out[0] + out[1][-2:0:-1]


@lru_cache
def _arm_quads(k):
    return side_of_ring([armhole(k)], (k * 0.33, 1.14, 0.02))


def subdivide(q, n):
    """Catmull-Clark: the matrix that gives the finer mesh's corners from `n` coarse ones, and its
    quads (each coarse quad's four children are next to each other, in corner order)."""
    e = edges_of(q)
    key = {(a, b): i for i, (a, b) in enumerate(map(tuple, e))}
    ne, nf = len(e), len(q)
    count = np.zeros(ne)
    fe = np.zeros((nf, 4), int)
    for i, k in enumerate(q):
        for c in range(4):
            a, b = k[c], k[(c + 1) % 4]
            fe[i, c] = key[(min(a, b), max(a, b))]
            count[fe[i, c]] += 1
    r, c, w = [], [], []

    def put(i, j, x):
        r.append(np.asarray(i).ravel()), c.append(np.asarray(j).ravel()), w.append(np.broadcast_to(x, np.shape(i)).ravel())

    # Face points.
    fp = n + ne + np.arange(nf)
    for k in range(4):
        put(fp, q[:, k], 0.25)
    # Edge points.
    ep = n + np.arange(ne)
    inner = count == 2
    for k in range(2):
        put(ep, e[:, k], np.where(inner, 0.25, 0.5))
    for k in range(4):
        i = fe[:, k]
        ok = inner[i]
        for m in range(4):
            put(ep[i[ok]], q[ok, m], 0.25 * 0.25)
    # Old corners.
    val = np.bincount(e.ravel(), minlength=n).astype(float)
    edge_v = np.zeros(n, bool)
    edge_v[e[~inner].ravel()] = True
    used = val > 0
    idx = np.arange(n)
    ins = used & ~edge_v
    put(idx[ins], idx[ins], 1 - 7 / 4 / val[ins])
    for a, b in ((0, 1), (1, 0)):
        i, k = e[:, a], e[:, b]
        ok = ins[i]
        put(i[ok], k[ok], 3 / 2 / val[i[ok]] ** 2)
    for a in range(4):
        i = q[:, a]
        ok = ins[i]
        d = 1 / 4 / val[i[ok]] ** 2
        # Standard rule: corners across the face count once, neighbours are in two faces.
        put(i[ok], q[ok, (a + 2) % 4], d)
    be = e[~inner]
    put(idx[edge_v], idx[edge_v], 0.75)
    for a, b in ((0, 1), (1, 0)):
        put(be[:, a], be[:, b], 0.125)
    put(idx[~used], idx[~used], 1.0)
    s = sp.coo_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), shape=(n + ne + nf, n)).tocsr()
    s = sp.diags(1 / np.asarray(s.sum(1)).ravel()) @ s
    kids = np.stack([np.stack([q[:, k], n + fe[:, k], fp, n + fe[:, (k + 3) % 4]], 1) for k in range(4)], 1).reshape(-1, 4)
    return s.tocsr(), kids


def subdivide_corners(uv):
    """Per-quad corner values (quads, 4, 2) for the same finer mesh, split evenly."""
    out = []
    mid = uv.mean(1)
    for k in range(4):
        a, b, d = uv[:, k], uv[:, (k + 1) % 4], uv[:, (k + 3) % 4]
        out.append(np.stack([a, (a + b) / 2, mid, (a + d) / 2], 1))
    return np.stack(out, 1).reshape(-1, 4, 2)


def path(start, goal, cost):
    """The cheapest way over the edges from one corner to another."""
    v = average()
    _, near = _links()
    best, came, heap = {start: 0.0}, {}, [(0.0, start)]
    while heap:
        d, a = heapq.heappop(heap)
        if a == goal:
            break
        if d > best.get(a, 1e9):
            continue
        for b in near[a]:
            x = d + np.linalg.norm(v[a] - v[b]) * cost(a, b)
            if x < best.get(b, 1e9):
                best[b], came[b] = x, a
                heapq.heappush(heap, (x, b))
    out = [goal]
    while out[-1] != start:
        out.append(came[out[-1]])
    return out[::-1]


# Rings everything is cut along (where, and the direction of the limb there).
RINGS = {
    'neck': ((0, 1.40, 0.08), (0, 1, 0.15)),
    'waist': ((0, 0.985, 0.12), (0, 1, 0)),
    'hip': ((0, 0.86, 0.12), (0, 1, 0)),
    'ankle': ((0.18, 0.10, 0.08), (0, 1, 0)),
    'short sleeve': ((0.26, 1.24, 0.06), (0.7, -0.7, 0)),
    'shorts': ((0.12, 0.62, 0.1), (0.1, -1, 0)),
}


@lru_cache
def cut(name, k=1):
    p, a = RINGS[name]
    return ring((p[0] * k, *p[1:]), (a[0] * k, *a[1:]))


PANELS = ('front', 'back', 'leg front', 'leg back', 'sleeve')


@lru_cache
def layout():
    """Texture coordinates for every quad's corners in 0…1 (quads, 4, 2), metres per unit, and which
    panel each quad is on (-1: feet, which no garment has): the trunk's front and back, and a leg's
    front and back and a sleeve, which the right side shares with the left, mirrored."""
    cache = os.path.join(WORK, 'people', 'layout.npz')
    if os.path.exists(cache):
        d = np.load(cache)
        return d['uv'], float(d['size']), d['panel']
    import bpy
    from rectpack import newPacker

    v, (_, q) = average(), pattern()
    n = quad_normals(v, q)
    seams = set()

    def sew(p):
        seams.update((min(a, b), max(a, b)) for a, b in zip(p[:-1], p[1:]))

    sideways = lambda a, b: 1 + 14 * abs(n[a][2] + n[b][2]) / 2
    middle = lambda a, b: 1 + 400 * (abs(v[a, 0]) + abs(v[b, 0]))
    crotch = min((i for i in range(len(v)) if abs(v[i, 0]) < 0.004 and 0.7 < v[i, 1] < 0.9), key=lambda i: v[i, 1])
    waist, neck = cut('waist'), ring((0, 1.445, 0.07), (0, 1, 0.1))
    sew(waist + waist[:1])
    centre = [i for i in waist if abs(v[i, 0]) < 0.004]
    sew(path(max(centre, key=lambda i: v[i, 2]), crotch, middle))
    sew(path(min(centre, key=lambda i: v[i, 2]), crotch, middle))
    for k in (1, -1):
        r, ankle = armhole(k), cut('ankle', k)
        sew(r + r[:1])
        sew(ankle + ankle[:1])
        pit, top = min(r, key=lambda i: v[i, 1]), max(r, key=lambda i: v[i, 1])
        side = min(neck, key=lambda i: -k * v[i, 0])
        sew(path(top, side, sideways))
        hip = max(waist, key=lambda i: k * v[i, 0])
        sew(path(pit, hip, lambda a, b: sideways(a, b) + (9 if n[a][0] * k < 0 else 0)))
        sew(path(hip, max(ankle, key=lambda i: k * v[i, 0]), lambda a, b: sideways(a, b) + (9 if n[a][0] * k < 0 else 0)))
        sew(path(crotch, min(ankle, key=lambda i: k * v[i, 0]), lambda a, b: sideways(a, b) + (9 if n[a][0] * k > 0 else 0)))
        ends = [i for e, f in _links()[0].items() if len(f) == 1 for i in e if v[i, 0] * k > 0.3]
        wrist = min(ends, key=lambda i: v[i, 1] + abs(v[i, 2] - 0.19) * 0.6)
        sew(path(pit, wrist, lambda a, b: 1 + 8 * (1 + (n[a][1] + n[b][1]) / 2)))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new('p')
    me.from_pydata(v.tolist(), [], q.tolist())
    me.update()
    for e in me.edges:
        a, b = e.vertices
        e.use_seam = (min(a, b), max(a, b)) in seams
    ob = bpy.data.objects.new('p', me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=False, iterations=60)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.zeros(len(q) * 8)
    me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 4, 2)
    faces, _ = _links()  # which chart each quad is in
    chart, m = np.full(len(q), -1), 0
    for s in range(len(q)):
        if chart[s] >= 0:
            continue
        chart[s] = m
        todo = [s]
        while todo:
            k = q[todo.pop()]
            for a, b in zip(k, np.roll(k, -1)):
                e = (min(a, b), max(a, b))
                if e not in seams:
                    for f in faces[e]:
                        if chart[f] < 0:
                            chart[f] = m
                            todo.append(f)
        m += 1
    flat = {}
    for k in range(m):
        sel = chart == k
        c = v[q[sel]].mean((0, 1))
        if c[1] < 0.12 or sel.sum() < 30:
            continue
        z = n[np.unique(q[sel])][:, 2].mean() > 0
        name = ('sleeve' if abs(c[0]) > 0.2 and c[1] > 1 else ('front' if z else 'back') if c[1] > 0.99 else 'leg front' if z else 'leg back')
        key = name if name in ('front', 'back') else (name, c[0] > 0)
        w = uv[sel]
        p3 = v[q[sel]]
        a3 = 0.5 * np.linalg.norm(np.cross(p3[:, 2] - p3[:, 0], p3[:, 3] - p3[:, 1]), axis=1).sum()
        w = w * np.sqrt(a3 / (0.5 * np.abs(cross2(w[:, 2] - w[:, 0], w[:, 3] - w[:, 1])).sum()))
        # Turned so that up on the body is up on the sheet, seen from outside.
        up = -np.abs(p3[..., 0]).ravel() if name == 'sleeve' else p3[..., 1].ravel()
        x = w.reshape(-1, 2) - w.reshape(-1, 2).mean(0)
        g = np.linalg.lstsq(x, up - up.mean(), rcond=None)[0]
        g /= np.linalg.norm(g)
        w = np.stack([x @ [g[1], -g[0]], x @ g], 1).reshape(w.shape)
        if cross2(w[:, 2] - w[:, 0], w[:, 3] - w[:, 1]).sum() < 0:
            w[..., 0] *= -1
        flat[key] = (sel, w - w.reshape(-1, 2).min(0))
    pad = 0.014
    left = {k: flat[k if k in ('front', 'back') else (k, True)] for k in PANELS}
    sizes = {k: np.ptp(w.reshape(-1, 2), 0) + pad for k, (_, w) in left.items()}
    for size in np.arange(1.0, 2.2, 0.01):
        pk = newPacker(rotation=False)
        for k, s in sizes.items():
            pk.add_rect(int(s[0] * 1000) + 1, int(s[1] * 1000) + 1, k)
        pk.add_bin(int(size * 1000), int(size * 1000))
        pk.pack()
        if len(pk.rect_list()) == len(sizes):
            break
    at = {r[5]: np.array(r[1:3]) / 1000 + pad / 2 for r in pk.rect_list()}
    out, panel = np.zeros((len(q), 4, 2)), np.full(len(q), -1)
    for i, k in enumerate(PANELS):
        out[left[k][0]] = left[k][1] + at[k]
        panel[left[k][0]] = i
    qs = {tuple(sorted(k)): i for i, k in enumerate(q)}
    vm = mirror()
    for i, k in enumerate(PANELS[2:], 2):
        for f in np.nonzero(flat[(k, False)][0])[0]:
            j = qs[tuple(sorted(vm[q[f]]))]
            w = {int(a): out[j][c] for c, a in enumerate(q[j])}
            out[f] = [w[int(vm[a])] for a in q[f]]
            panel[f] = i
    print('panels (m):', {k: s.round(2).tolist() for k, s in sizes.items()}, 'sheet', round(float(size), 2))
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    np.savez(cache, uv=out / size, size=size, panel=panel)
    return out / size, float(size), panel


@lru_cache
def mirror():
    """The corner opposite each corner, across the middle of the body."""
    from scipy.spatial import cKDTree

    v = average()
    d, i = cKDTree(v).query(v * [-1, 1, 1])
    if d.max() > 0.004:
        print('pattern is not quite symmetrical:', d.max())
    return i
