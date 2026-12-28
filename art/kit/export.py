"""Writes meshes, rooms and light sheets as small files the game reads (src/render/pack.ts).

A pack is 'CMPZ' and then, gzipped: the length of a JSON header, the header, and blocks of data,
meshes among them compressed with meshoptimizer. Every corner of a mesh takes 24 bytes:

    0  int16 x3  position / `scale`          6  uint8 edge wear, uint8 material
    8  int8 x2   normal (octahedral)        10  uint8 glow group | 128 if lit per corner
   11  uint8     glow strength (x / 12)
   12  int16 x2  texture coordinates (metres x 512; pictures x 16384)
   16  uint16 x2 place on the light sheet (texels x 16)
   20  uint8 x4  tint (sRGB), opacity
"""
from __future__ import annotations

import gzip
import json
import os
import struct

import meshoptimizer as mo
import numpy as np
from PIL import Image

from .bake import GROUPS, TO_GAME
from .materials import MATERIALS
from .mesh import Mesh, srgb
from .paths import PUBLIC

PICTURES = [MATERIALS[k]['index'] for k in ('screen', 'decal')]
PASS = {'glass': 'glass', 'screen': 'screen', 'decal': 'decal', 'grating': 'grating'}


def oct8(n):
    n = n / np.maximum(1e-9, np.abs(n).sum(1, keepdims=True))
    x, y, z = n[:, 0], n[:, 1], n[:, 2]
    ox = np.where(z < 0, (1 - np.abs(y)) * np.where(x >= 0, 1, -1), x)
    oy = np.where(z < 0, (1 - np.abs(x)) * np.where(y >= 0, 1, -1), y)
    return np.clip(np.round(np.stack([ox, oy], 1) * 127), -127, 127).astype(np.int8)


def to_srgb8(c):
    c = np.clip(c, 0, 1)
    return np.round(np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255).astype(np.uint8)


DT = np.dtype([('p', '<i2', 3), ('e', 'u1'), ('m', 'u1'), ('n', 'i1', 2), ('g', 'u1'), ('s', 'u1'), ('uv', '<i2', 2), ('l', '<u2', 2), ('c', 'u1', 4)])


def corners(m: Mesh, uv2, per_vertex, origin, scale) -> np.ndarray:
    """A mesh's corners as 24-byte records, in the game's space."""
    v = np.zeros(len(m.p), DT)
    v['p'] = np.clip(np.round((m.p @ TO_GAME.T - origin) / scale), -32767, 32767)
    v['e'] = np.round(np.clip(m.e, 0, 1) * 255)
    v['m'] = m.m
    v['n'] = oct8(m.n @ TO_GAME.T)
    v['g'] = np.where(m.g[:, 0] < 8, m.g[:, 0], 0).astype(int) | (128 if per_vertex else 0)
    v['s'] = np.round(np.clip(m.g[:, 1] / 12, 0, 1) * 255)
    pic = np.isin(m.m, PICTURES)
    # Pictures: the page (or screen number) goes in the edge-wear byte, the place on it in the rest.
    page = np.floor(m.uv[:, 0] + 1e-6)
    v['e'] = np.where(pic, page, v['e'])
    uv = np.where(pic[:, None], (m.uv - np.stack([page, page * 0], 1)) * 32767, m.uv * 512)
    # Only 64 m either way can be stored, so a mesh far aft is moved by a whole number of tiles: every
    # surface repeats each 12 m.
    far = np.zeros(2)
    if not pic.all():
        far = np.round((uv[~pic].min(0) + uv[~pic].max(0)) / 2 / 6144) * 6144
    v['uv'] = np.clip(np.round(np.where(pic[:, None], uv, uv - far)), -32768, 32767)
    v['l'] = np.clip(np.round(uv2 * 16), 0, 65535)
    v['c'][:, :3] = to_srgb8(m.c)
    v['c'][:, 3] = 255
    return v


def tidy(v: np.ndarray, t: np.ndarray):
    """Merges identical corners and orders triangles for the graphics card."""
    b = np.frombuffer(v.tobytes(), np.uint8).reshape(-1, DT.itemsize)
    _, first, inv = np.unique(b, axis=0, return_index=True, return_inverse=True)
    t = inv.reshape(-1)[t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    v = v[first]
    if not len(t):
        return v[:0], t
    idx = t.reshape(-1).astype(np.uint32)
    idx2 = np.zeros_like(idx)
    mo.optimize_vertex_cache(idx2, idx, len(idx), len(v))
    out = np.zeros(len(v), DT)
    n = mo.optimize_vertex_fetch(out, idx2, v, len(idx2), len(v), DT.itemsize)
    return out[:n], idx2.reshape(-1, 3)


class Pack:
    """Collects blocks of data and writes them with their description."""

    def __init__(self):
        self.head, self.blocks, self.data, self.at = {}, [], [], 0

    def raw(self, b: bytes) -> int:
        self.blocks.append({'at': self.at, 'size': len(b)})
        pad = -len(b) % 4
        self.data.append(b + b'\0' * pad)
        self.at += len(b) + pad
        return len(self.blocks) - 1

    def array(self, a: np.ndarray) -> int:
        i = self.raw(a.tobytes())
        self.blocks[i]['type'] = a.dtype.str
        return i

    def mesh(self, v: np.ndarray, t: np.ndarray) -> dict:
        idx = t.reshape(-1).astype(np.uint32)
        a = self.raw(mo.encode_vertex_buffer(v, len(v), DT.itemsize))
        b = self.raw(mo.encode_index_buffer(idx, len(idx), len(v)))
        return {'v': a, 'i': b, 'nv': len(v), 'ni': len(idx)}

    def write(self, path):
        h = json.dumps({**self.head, 'blocks': self.blocks}, separators=(',', ':')).encode()
        h += b' ' * (-len(h) % 4)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(b'CMPZ' + gzip.compress(struct.pack('<I', len(h)) + h + b''.join(self.data), 9, mtime=0))
        return os.path.getsize(path)


def split(m: Mesh):
    """A mesh's triangles by drawing pass: solid, glass, screens, decals, gratings."""
    kind = m.m[m.t[:, 0]]
    names = {v['index']: PASS.get(k, 'solid') for k, v in MATERIALS.items()}
    label = np.array([names[int(k)] for k in kind]) if len(kind) else np.array([])
    return {p: m.t[label == p] for p in ('solid', 'glass', 'screen', 'decal', 'grating') if (label == p).any()}


def fit_scale(m: Mesh):
    return max(1e-4, float(np.abs(m.p).max()) / 32000)


def write_props(props, path):
    """The shared library: every prop once."""
    k = Pack()
    k.head['props'] = {}
    for p in sorted((p for p in props if '.' not in p.name), key=lambda p: p.name):
        k.head['props'][p.name] = write_prop(k, p)
    return k.write(path)


def write_prop(k: Pack, p) -> dict:
    s = fit_scale(p.mesh)
    v = corners(p.mesh, p.uv2, p.lit != 'atlas', np.zeros(3), s)
    return {'scale': s, 'tile': [int(x) for x in p.tile], 'parts': {n: k.mesh(*tidy(v, t)) for n, t in split(p.mesh).items()}}


# How finely the tone of light is kept: steps for every doubling of its red or blue against its green.
TONE = 32


def encode_light(a: np.ndarray, top: float, root=2) -> np.ndarray:
    """Light into eight bits, as three grey pictures one under the other: how bright it is (its root,
    against `top`), then how red and how blue it is for its green. Browsers read grey exactly, but
    colours they round, always a little towards green, which shows on every dim wall.
    src/render/refine.ts puts the three together again."""
    a = np.clip(a, 0, None)
    bright = a.mean(-1)
    lit = bright > 0
    # Next to no light has no colour to speak of: it gets the room's usual one.
    usual = a[lit].mean(0) if lit.any() else np.ones(3)
    dim = 0.05 * float(np.median(bright[lit])) if lit.any() else 1.0
    c = a + dim * usual / usual.mean()
    planes = [np.clip(bright / top, 0, 1) ** (1 / root) * 255] + [128 + TONE * np.log2(c[..., k] / c[..., 1]) for k in (0, 2)]
    return np.round(np.clip(np.concatenate(planes), 0, 255)).astype(np.uint8)


def picture(img: np.ndarray, path: str, quality: int):
    """Saves numbers as a picture: grey, or with full colour resolution (the usual formats blur the
    channels into each other)."""
    Image.fromarray(img).save(path, 'AVIF', quality=quality, subsampling='4:0:0' if img.ndim == 2 else '4:4:4', speed=4)


def write_room(room, out, folder=None, meta=None, shared=None):
    """Everything about one room: surfaces, where its props stand, light sheets, probes. Props that
    aren't in the `shared` library (a set of names; None: all are) travel in the room's own file."""
    folder = folder or f'{PUBLIC}/ship/rooms'
    os.makedirs(folder, exist_ok=True)
    k = Pack()
    c = TO_GAME @ np.array([(room.x0 + room.x1) / 2, -(room.y0 + room.y1) / 2, room.z0])
    reach = max(room.x1 - room.x0, room.y1 - room.y0) / 2 + 3
    scale = max(reach, room.h + 2) / 32000
    parts = {}
    vs, ts = [], []
    off = 0
    own = lambda o: o.prop.name.startswith(f'{room.id}.')
    for kind, o, uv, h, _ in out['items']:
        if kind == 'flat':
            vs.append(corners(o.mesh, uv, False, c, scale)), ts.append((o.mesh, off))
            off += len(o.mesh.p)
        elif own(o) and o.tag != 'ghost':
            # One-off pieces travel with the room rather than in the shared library.
            me = o.prop.mesh.copy()
            me.p = me.p @ o.m[:3, :3].T + o.m[:3, 3]
            vs.append(corners(me, uv, o.prop.lit != 'atlas', c, scale)), ts.append((me, off))
            off += len(me.p)
    for me in room.loose:
        vs.append(corners(me, np.zeros((len(me.p), 2)), False, c, scale)), ts.append((me, off))
        off += len(me.p)
    if vs:
        v = np.concatenate(vs)
        by = {}
        for me, o in ts:
            for n, t in split(me).items():
                by.setdefault(n, []).append(t + o)
        parts = {n: k.mesh(*tidy(v, np.concatenate(t))) for n, t in by.items()}
    inst, lib = [], {}
    for kind, o, _, _, at in out['items']:
        if kind != 'prop' or o.tag == 'ghost' or own(o):
            continue
        m = np.eye(4)
        m[:3, :3] = TO_GAME @ o.m[:3, :3] @ TO_GAME.T
        m[:3, 3] = TO_GAME @ o.m[:3, 3]
        r = {'p': o.prop.name, 'm': [round(float(x), 4) for x in m[:3].reshape(-1)], 'l': [int(at[0]), int(at[1])]}
        if o.tint is not None:
            r['c'] = [int(x) for x in to_srgb8(np.array(o.tint))]
        if o.tag:
            r['tag'] = o.tag
        inst.append(r)
        if shared is not None and o.prop.name not in shared and o.prop.name not in lib:
            lib[o.prop.name] = write_prop(k, o.prop)
    W, H = out['size']
    tops = []
    for g, s in zip(range(GROUPS), 'ab'):
        light = out['light'][g]
        tops.append(float(np.clip(np.percentile(light.max(-1), 99.9) * 1.15, 0.05, 40)))
        picture(encode_light(light, tops[-1]), f'{folder}/{room.id}_{s}.avif', 74)
    d = np.concatenate([np.clip(out['dir'] * 0.5 + 0.5, 0, 1), np.clip(out['ao'], 0, 1)[..., None]], -1)
    picture(np.round(d * 255).astype(np.uint8), f'{folder}/{room.id}_d.avif', 70)
    k.head.update(
        id=room.id, name=room.name, centre=[round(float(x), 4) for x in c], scale=scale, parts=parts, props=inst, lib=lib,
        light={'size': [W, H], 'top': tops}, box=[room.x0, room.y0, room.z0, room.x1, room.y1, room.z0 + room.h],
        solids=[[round(float(x), 3) for x in b] for b in room.solids], uses=room.uses, screens=room.screens, doors=room.doors, floors=room.floors, ramps=room.ramps,
        **({'clocks': room.clocks} if room.clocks else {}), **({'machines': room.machines} if room.machines else {}), **(meta or {}),
    )
    from .spots import measure, triangles

    k.head['uses'] = measure(room.uses, triangles(room), room.z0)
    if getattr(room, 'grid', None):
        nx, ny, nz, zs = room.grid
        sh, ok = fill_probes(out['sh'], out['probe_ok'], (nz, ny, nx))
        k.head['probes'] = {'n': [nx, ny, nz], 'z': zs, 'inset': 0.35, 'sh': k.array(sh.astype(np.float16))}
    k.head['exposure'] = [round(exposure(out, g) * room.mood, 3) for g in range(GROUPS)]
    k.head['dusk'] = [round(float(x), 3) for x in srgb(room.dusk)]
    k.head['reflect'] = {'at': [[float(x) for x in p] for p in out['reflect']], 'file': f'{room.id}_r.avif', 'res': len(out['refl'][0][0][0]), 'levels': len(out['refl'][0][0])}
    k.head['reflect']['top'] = write_reflection(out['refl'], f'{folder}/{room.id}_r.avif')
    return k.write(f'{folder}/{room.id}.bin')


def exposure(out, group):
    """How far the eye opens in this room: dim rooms are lifted most of the way, not all of it.
    At night they stay dim, but light enough to see where one puts one's feet; the darkest a little more."""
    ok = out['probe_ok'] > 0
    light = np.maximum(out['sh'][ok, group, 0], 0) @ [0.2126, 0.7152, 0.0722]
    key = float(np.median(light)) if len(light) else 0.3
    most = 14.0 if group == 0 else float(np.clip(11.2 * (0.0055 / max(key, 1e-4)) ** 0.5, 11.2, 16.0))
    return float(np.clip((0.40 / max(key, 0.004)) ** 0.8, 0.35, most))


def fill_probes(sh, ok, shape):
    """Probes that fell inside walls or furniture take their neighbours' light."""
    nz, ny, nx = shape
    a = sh.reshape(nz, ny, nx, -1).copy()
    good = ok.reshape(nz, ny, nx) > 0
    for _ in range(8):
        if good.all():
            break
        s, w = np.zeros_like(a), np.zeros(good.shape)
        for ax in range(3):
            for d in (1, -1):
                g = np.roll(good, d, ax)
                edge = [slice(None)] * 3
                edge[ax] = 0 if d == 1 else -1
                g[tuple(edge)] = False
                s += np.roll(a, d, ax) * g[..., None]
                w += g
        new = ~good & (w > 0)
        a[new] = s[new] / w[new][:, None]
        good |= new
    return a.reshape(sh.shape), good


def write_reflection(refl, path):
    """Reflections as one picture: a column per level, a row per probe and light group. Kept as
    fourth roots: a lamp is a thousand times as bright as a dark floor, and both need their colour."""
    res, levels = len(refl[0][0][0]), len(refl[0][0])
    top = float(np.clip(np.percentile(np.concatenate([g[0].max(-1).ravel() for p in refl for g in p]), 99.7), 0.5, 30))
    rows = []
    for p in refl:
        for g in p:
            row = np.zeros((res + 2, sum((res >> m) + 2 for m in range(levels)), 3), np.float32)
            x = 0
            for m in range(levels):
                r = res >> m
                row[: r + 2, x : x + r + 2] = gutter(g[m])
                x += r + 2
            rows.append(row)
    img = np.concatenate(rows)
    picture(encode_light(img, top, 4), path, 82)
    return top


def gutter(a):
    """A border of one texel that continues the octahedral map past its edges."""
    r = len(a)
    b = np.zeros((r + 2, r + 2, 3), a.dtype)
    b[1:-1, 1:-1] = a
    b[0, 1:-1], b[-1, 1:-1] = a[0, ::-1], a[-1, ::-1]
    b[1:-1, 0], b[1:-1, -1] = a[::-1, 0], a[::-1, -1]
    b[0, 0], b[0, -1], b[-1, 0], b[-1, -1] = a[-1, -1], a[-1, 0], a[0, -1], a[0, 0]
    return b
