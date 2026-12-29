"""Lights a room: lays its surfaces out on a sheet of light texels, runs the baker (baker/), and
turns the result into images the game can load.
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import subprocess

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from .materials import MATERIALS
from .paths import BIN, PUBLIC, WORK
from .scene import Room

# Ship space (X, Y = -plan y, Z up) to the game's space (X, Y up, Z = plan y).
TO_GAME = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)

NO_LIGHTMAP, GLASS, LAMP, NO_SHADOW, PER_VERTEX, TWO_SIDED, NO_RASTER = 2, 4, 8, 16, 32, 1, 64
GROUPS = 2  # day lamps, night lamps


def average_colours():
    rows = json.load(open(f'{PUBLIC}/ship/materials.json'))
    fixed = np.array([r.get('fixed', [0, 0, 0]) for r in rows])
    tinted = np.array([r.get('tinted', [0.8, 0.8, 0.8]) for r in rows])
    metal = np.array([r.get('metal', 0) for r in rows])
    return fixed, tinted, metal


def pack_tiles(sizes, widths=(128, 256, 512, 1024, 2048)):
    """Fits rectangles on the smallest sheet that holds them. Returns places and the size."""
    from rectpack import newPacker, PackingMode, MaxRectsBssf, SORT_LSIDE

    area = sum(w * h for w, h in sizes)
    options = sorted(((w, h) for w in widths for h in widths if w >= h and w <= 2 * h), key=lambda s: s[0] * s[1])
    for w, h in options:
        if w * h < area * 1.02 or max(max(s) for s in sizes) > w:
            continue
        pk = newPacker(mode=PackingMode.Offline, pack_algo=MaxRectsBssf, sort_algo=SORT_LSIDE, rotation=False)
        for i, (a, b) in enumerate(sizes):
            pk.add_rect(a, b, i)
        pk.add_bin(w, h)
        pk.pack()
        got = {r[5]: (r[1], r[2]) for r in pk.rect_list()}
        if len(got) == len(sizes):
            return [got[i] for i in range(len(sizes))], (w, h)
    raise ValueError(f'light sheet full: {area} texels wanted')


def lay_out(room: Room, scale=1.0):
    """Every surface and prop with its place on the light sheet."""
    sizes, items = [], []
    for f in room.flats:
        a, b, h = (f.mesh.p - f.o) @ f.u, (f.mesh.p - f.o) @ f.v, (f.mesh.p - f.o) @ f.n
        d = min(f.density * scale, 2040 / max(np.ptp(a), np.ptp(b)))  # long passages must fit the sheet too
        w, k = int(math.ceil(np.ptp(a) * d)) + 1, int(math.ceil(np.ptp(b) * d)) + 1
        uv = np.stack([(a - a.min()) * d + 0.5, (b - b.min()) * d + 0.5], 1)
        sizes.append((w + 2, k + 2))
        items.append(('flat', f, uv, h))
    for q in room.placed:
        w, h = q.prop.tile
        sizes.append((int(w) + (1 if q.prop.lit == 'atlas' else 0), int(h) + (1 if q.prop.lit == 'atlas' else 0)))
        items.append(('prop', q, q.prop.uv2, None))
    at, size = pack_tiles(sizes)
    return [(k, o, uv + np.array(a) + (1 if k == 'flat' else 0), h, a) for (k, o, uv, h), a in zip(items, at)], size


def bake(room: Room, quality='draft', log=print, threads=0, keep=False):
    """Runs the baker. Returns the light sheets and probes, in the game's space. With `keep`, the
    result is kept, and a room whose shapes, colours and lamps haven't changed isn't lit again."""
    q = {'draft': (3, 96, 0.7, 0.8), 'good': (4, 200, 1.0, 1.0), 'final': (5, 512, 1.5, 1.0)}[quality]
    bounces, rays, direct, scale = q
    items, (W, H) = lay_out(room, scale)
    fixed, tinted, metal = average_colours()

    P, Nn, UV, HH, T, FL, C, M, G = [], [], [], [], [], [], [], [], []
    PT = []
    off = 0

    def add(p, n, uv, h, t, m, c, g, flags):
        nonlocal off
        P.append(p), Nn.append(n), UV.append(uv), HH.append(np.zeros(len(p)) if h is None else h)
        T.append(t + off), C.append(c), M.append(m), G.append(g), FL.append(np.full(len(t), flags))
        off += len(p)

    for kind, o, uv, h, _ in items:
        if kind == 'flat':
            add(o.mesh.p, o.mesh.n, uv, h, o.mesh.t, o.mesh.m, o.mesh.c, o.mesh.g, 0)
            # Backs and sides of panels read the light of the front.
            t, p = o.mesh.t, o.mesh.p
            fc = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
            FL[-1] = np.where(fc @ o.n < 0.3 * np.linalg.norm(fc, axis=1), NO_RASTER, 0)
            # Small and flat things on a wall share the wall's own light, texel for texel.
            on = (o.mesh.g[t[:, 0], 0] == 9) | (o.mesh.m[t[:, 0]] == MATERIALS['decal']['index'])
            FL[-1] |= np.where(on, NO_LIGHTMAP, 0)
        else:
            me, mt = o.prop.mesh, o.m
            p = me.p @ mt[:3, :3].T + mt[:3, 3]
            s = np.linalg.norm(mt[:3, 0])
            n = me.n @ mt[:3, :3].T / s
            c = me.c if o.tint is None else me.c * o.tint
            fl = PER_VERTEX if o.prop.lit != 'atlas' else 0
            if fl:
                k = (uv[:, 1].astype(int) * W + uv[:, 0].astype(int)).astype(np.uint32)
                PT.append((p, n, k))
            add(p, n, uv, None, me.t, me.m, c, me.g, fl)
    for me in room.loose:
        add(me.p, me.n, np.zeros((len(me.p), 2)), None, me.t, me.m, me.c, me.g, NO_LIGHTMAP)

    p, n, uv, h = np.concatenate(P), np.concatenate(Nn), np.concatenate(UV), np.concatenate(HH)
    t, fl = np.concatenate(T), np.concatenate(FL).astype(np.uint32)
    c, m, g = np.concatenate(C), np.concatenate(M), np.concatenate(G)
    tm = m[t[:, 0]]
    tc = c[t].mean(1)
    alb = fixed[tm] + tinted[tm] * tc
    alb = np.minimum(alb * np.where(metal[tm] > 0.5, 0.8, 1.0)[:, None], 0.92)
    glow, glass = MATERIALS['glow']['index'], MATERIALS['glass']['index']
    screen, decal, grating = (MATERIALS[k]['index'] for k in ('screen', 'decal', 'grating'))
    emi = np.zeros((len(t), 3))
    tg = g[t[:, 0]]
    is_glow = (tm == glow) | (tm == screen)
    emi[is_glow] = tc[is_glow] * tg[is_glow][:, 1:2]
    alb[is_glow] = 0.3
    fl[tg[:, 0] == 9] |= NO_SHADOW
    fl[tg[:, 0] == 8] |= NO_RASTER
    # Lamps that are on day and night count in both light sets: sampled as lamps, see below.
    fl[is_glow] |= NO_LIGHTMAP | LAMP
    fl[tm == glass] |= NO_LIGHTMAP | GLASS
    alb[tm == glass] = 0.92
    fl[tm == decal] |= NO_SHADOW
    fl[tm == grating] |= NO_SHADOW

    lamps = []
    for l in room.lamps:
        for grp in ((0, 1) if l.group == 2 else (l.group,)):
            lamps.append(np.concatenate([TO_GAME @ l.c, TO_GAME @ l.u, TO_GAME @ l.v, l.rgb, [0, 0]]).astype(np.float32))
            lamps[-1][12:].view(np.uint32)[:] = (grp, int(l.two_sided))
    discs = []
    for d, rad, rgb, grp in room.discs:
        d = TO_GAME @ (np.array(d, float) * [1, -1, 1])
        for gg in ((0, 1) if grp == 2 else (grp,)):
            discs.append(np.concatenate([d / np.linalg.norm(d), [math.cos(math.radians(rad))], rgb, [0]]).astype(np.float32))
            discs[-1][7:].view(np.uint32)[:] = gg

    probes = room.probes_at if room.probes_at is not None else probe_grid(room)
    refl = room.reflect_at or [((room.x0 + room.x1) / 2, (room.y0 + room.y1) / 2, 1.5)]
    conv = lambda q: np.array([[x, room.z0 + z, y] for x, y, z in q], np.float32).reshape(-1, 3)
    pp, rr = conv(probes), conv(refl)

    pts = b''
    npts = 0
    if PT:
        a = np.concatenate([x[0] for x in PT]) @ TO_GAME.T
        b = np.concatenate([x[1] for x in PT]) @ TO_GAME.T
        k = np.concatenate([x[2] for x in PT])
        rec = np.zeros(len(a), np.dtype([('p', '<f4', 3), ('n', '<f4', 3), ('k', '<u4')]))
        rec['p'], rec['n'], rec['k'] = a, b, k
        pts, npts = rec.tobytes(), len(a)

    os.makedirs(f'{WORK}/bake', exist_ok=True)
    src, dst = f'{WORK}/bake/{room.id}.in', f'{WORK}/bake/{room.id}.out'
    res = 64 if quality == 'draft' else 128
    if (m == MATERIALS['mirror']['index']).any():
        res *= 2
    with open(src, 'wb') as f:
        f.write(np.array([0x31424D43, len(p), len(t), len(lamps), 0, len(discs), len(pp), len(rr), GROUPS, W, H, res, npts], np.uint32).tobytes())
        f.write(np.array(room.env, np.float32).tobytes())
        f.write(np.concatenate([p @ TO_GAME.T, n @ TO_GAME.T, uv, h[:, None]], 1).astype(np.float32).tobytes())
        f.write(t.astype(np.uint32).tobytes())
        f.write(alb.astype(np.float32).tobytes())
        f.write(emi.astype(np.float32).tobytes())
        grp = np.where(tg[:, 0] == 2, 1, 0).astype(np.uint32)
        f.write((fl | (grp << 8)).astype(np.uint32).tobytes())
        for l in lamps:
            f.write(l.tobytes())
        for d in discs:
            f.write(d.tobytes())
        f.write(pts)
        f.write(pp.tobytes())
        f.write(rr.tobytes())
    kept = None
    if keep:
        with open(src, 'rb') as f, open(f'{BIN}/baker', 'rb') as g:
            key = hashlib.blake2b(f.read() + g.read() + repr(q).encode(), digest_size=8).hexdigest()
        os.makedirs(f'{WORK}/baked', exist_ok=True)
        kept = f'{WORK}/baked/{room.id}.{key}.out'
    if kept and os.path.exists(kept):
        log(f'{room.id}: light unchanged')
        out = read(kept)
        os.remove(src)
    else:
        env = {**os.environ, **({'BAKER_THREADS': str(threads)} if threads else {})}
        r = subprocess.run([f'{BIN}/baker', src, dst, str(bounces), str(rays), str(direct)], capture_output=True, text=True, env=env)
        if r.returncode:
            raise RuntimeError(r.stderr)
        log(f'{room.id}: {r.stdout.strip()}')
        out = read(dst)
        os.remove(src)
        if kept:
            for old in glob.glob(f'{WORK}/baked/{room.id}.*.out'):
                os.remove(old)
            os.replace(dst, kept)
        else:
            os.remove(dst)
    mend(out, items, W)
    out.update(items=items, size=(W, H), probes=pp, reflect=rr)
    return out


def probe_grid(room: Room, step=1.25):
    """Points in the air where people's light is looked up."""
    nx = max(2, int(round((room.x1 - room.x0) / step)) + 1)
    ny = max(2, int(round((room.y1 - room.y0) / step)) + 1)
    zs = [0.4, 1.5] if room.h < 4 else [0.4, 1.5, 3.0, room.h - 0.8]
    xs = np.linspace(room.x0 + 0.35, room.x1 - 0.35, nx)
    ys = np.linspace(room.y0 + 0.35, room.y1 - 0.35, ny)
    room.grid = (nx, ny, len(zs), zs)
    return [(x, y, z) for z in zs for y in ys for x in xs]


def read(path):
    b = np.fromfile(path, np.uint8)
    hd = b[:32].view(np.uint32)
    _, W, H, G, nP, nR, res, levels = (int(x) for x in hd)
    at = 32

    def take(n, dt):
        nonlocal at
        k = n * np.dtype(dt).itemsize
        a = b[at : at + k].view(dt)
        at += k
        return a.copy()

    N = W * H
    light = [take(N * 3, np.float32).reshape(H, W, 3) for _ in range(G)]
    d = take(N * 3, np.float32).reshape(H, W, 3)
    ao = take(N, np.float32).reshape(H, W)
    ok = take(N, np.uint8).reshape(H, W)
    sh = take(nP * G * 12, np.float32).reshape(nP, G, 4, 3)
    pok = take(nP, np.uint8)
    refl = [[[take((res >> m) ** 2 * 3, np.float32).reshape(res >> m, res >> m, 3) for m in range(levels)] for _ in range(G)] for _ in range(nR)]
    return {'light': light, 'dir': d, 'ao': ao, 'ok': ok, 'sh': sh, 'probe_ok': pok, 'refl': refl}


def skins(me) -> list:
    """A mesh's separate parts: the triangles of each, and the box round them."""
    _, same = np.unique(np.round(me.p / 1e-4).astype(np.int64), axis=0, return_inverse=True)
    t = same.reshape(-1)[me.t]
    k = t.max() + 1
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]]])
    _, part = connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), (k, k)), False)
    part = part[t[:, 0]]
    order = np.argsort(part, kind='stable')
    tri = me.p[me.t[order]].astype(np.float32)
    cuts = np.flatnonzero(np.diff(part[order])) + 1
    return [(q, q.min((0, 1)) - 0.03, q.max((0, 1)) + 0.03) for q in np.split(tri, cuts)]


def angle(v):
    """Half the part of the view that triangles take up, from their corners as seen from there: (…, corner, xyz)."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = ([v[..., k, i] for i in range(3)] for k in range(3))
    la, lb, lc = (np.sqrt(x * x + y * y + z * z) for x, y, z in ((ax, ay, az), (bx, by, bz), (cx, cy, cz)))
    full = la * lb * lc + (ax * bx + ay * by + az * bz) * lc + (bx * cx + by * cy + bz * cz) * la + (cx * ax + cy * ay + cz * az) * lb
    return np.arctan2(ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx), full)


def turns(at, tri):
    """How often a skin goes round each point: one inside it, none outside, something between the two
    where it was left open on a side that nobody sees."""
    n = max(1, 400_000 // len(tri))
    return np.concatenate([angle(tri[None] - at[i : i + n, None, None]).sum(1) for i in range(0, len(at), n)]) / (2 * np.pi)


def turns_big(at, tri, bunch=24):
    """The same for a skin of very many triangles, a rock's: those that lie close together and far from the
    point count as one, only the others one by one."""
    c = tri.mean(1)
    k = np.minimum(1023, (c - c.min(0)) / np.maximum(1e-9, np.ptp(c, axis=0)) * 1024).astype(np.int64)
    code = np.zeros(len(k), np.int64)
    for bit in range(10):  # near each other in space, near each other in the row
        for i in range(3):
            code |= (k[:, i] >> bit & 1) << (3 * bit + i)
    tri = tri[np.argsort(code)]
    tri = np.concatenate([tri, np.repeat(tri[-1:, :1], 3, 1).repeat(-len(tri) % bunch, 0)]).reshape(-1, bunch, 3, 3)
    middle = tri.mean((1, 2))
    way = np.cross(tri[:, :, 1] - tri[:, :, 0], tri[:, :, 2] - tri[:, :, 0]).sum(1) / 2
    reach = np.sqrt(((tri - middle[:, None, None]) ** 2).sum(-1).max((1, 2)))
    out = np.zeros(len(at))
    for i in range(0, len(at), 256):
        d = middle[None] - at[i : i + 256, None]
        r = np.sqrt((d * d).sum(-1))
        far = r > 2.0 * reach
        out[i : i + 256] = np.where(far, (d * way).sum(-1) / np.maximum(r, 1e-6) ** 3, 0).sum(1) / (4 * np.pi)
        p, q = np.nonzero(~far)
        out[i : i + 256] += np.bincount(p, angle(tri[q] - at[i + p][:, None, None]).sum(1), len(d)) / (2 * np.pi)
    return out


def inside(prop, ask):
    """Which of a thing's corners are inside another part of it: those whose view is taken up by
    its skin, seen from behind. Only the corners in `ask` are looked at; the answer is remembered."""
    known = prop.__dict__.setdefault('buried', np.full(len(prop.mesh.p), -1, np.int8))
    q = np.flatnonzero(ask & (known < 0))
    if len(q):
        me = prop.mesh
        at = (me.p[q] + me.n[q] * 0.002).astype(np.float32)
        round_ = np.zeros(len(q))
        if 'skins' not in prop.__dict__:
            prop.skins = skins(me)
        for tri, lo, hi in prop.skins:  # only a part that reaches as far as the corner can hide it
            near = np.flatnonzero(((at > lo) & (at < hi)).all(1))
            if len(near):
                round_[near] += (turns_big if len(tri) > 8000 else turns)(at[near], tri)
        known[q] = round_ > 0.3
    return known > 0


def mend(out, items, W):
    """Corners buried in other things take the light of the corners next to them; where those are
    buried too (a stub between two flanges), that of the nearest ones that face the same way."""
    L, D, A, ok = out['light'], out['dir'], out['ao'], out['ok']
    n_light = 3 * len(L)
    for kind, o, uv, _, _ in items:
        if kind != 'prop' or o.prop.lit == 'atlas':
            continue
        x, y = uv[:, 0].astype(int), uv[:, 1].astype(int)
        vals = np.concatenate([g[y, x] for g in L] + [D[y, x], A[y, x][:, None]], 1)
        good = ok[y, x] > 0
        if good.all() or not good.any():
            continue
        bright = vals[:, :n_light].sum(1)
        dim = (vals[:, -1] < 0.1) | (bright < 0.15 * np.median(bright[good]))
        good &= ~(dim & inside(o.prop, dim & good))
        me = o.prop.mesh
        t = me.t
        # Corners at the same place count as one.
        _, same = np.unique(np.round(me.p / 1e-4).astype(np.int64), axis=0, return_inverse=True)
        same = same.reshape(-1)
        k = same.max() + 1
        e = np.concatenate([same[t[:, [0, 1]]], same[t[:, [1, 2]]], same[t[:, [2, 0]]]])
        e = np.concatenate([e, e[:, ::-1]])
        # A corner that looks out through a crack among buried ones is as good as buried.
        for _ in range(4):
            shut = np.ones(k)
            shut[same[good]] = 0
            share = np.bincount(e[:, 0], shut[e[:, 1]], k) / np.maximum(1, np.bincount(e[:, 0], minlength=k))
            drop = good & dim & (share[same] >= 0.4)
            if not drop.any():
                break
            good &= ~drop
        s, w = np.zeros((k, vals.shape[1])), np.zeros(k)
        np.add.at(s, same[good], vals[good])
        np.add.at(w, same[good], 1)
        have = w > 0
        s[have] /= w[have][:, None]
        for _ in range(2):
            if have.all():
                break
            s2, w2 = np.zeros_like(s), np.zeros(k)
            use = have[e[:, 1]] & ~have[e[:, 0]]
            np.add.at(s2, e[use, 0], s[e[use, 1]])
            np.add.at(w2, e[use, 0], 1)
            new = w2 > 0
            if not new.any():
                break
            s[new] = s2[new] / w2[new][:, None] * np.r_[np.full(n_light, 0.8), np.ones(3), 0.8]
            have |= new
        bad = ~good
        vals[bad] = s[same[bad]]
        lost, near = np.flatnonzero(~have[same]), np.flatnonzero(good)
        if len(lost):
            far, i = cKDTree(me.p[near]).query(me.p[lost], k=min(24, len(near)))
            far, i = far.reshape(len(lost), -1), near[i.reshape(len(lost), -1)]
            facing = np.einsum('ijk,ik->ij', me.n[i], me.n[lost])
            w = np.clip(facing, 0.02, None) / (far + 0.02)
            vals[lost] = (vals[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
        v = vals[bad]
        for i, g in enumerate(L):
            g[y[bad], x[bad]] = v[:, i * 3 : i * 3 + 3]
        D[y[bad], x[bad]] = v[:, -4:-1]
        A[y[bad], x[bad]] = v[:, -1]
