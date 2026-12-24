"""The human body everything starts from: MakeHuman's base mesh, shaped by its targets.

MakeHuman's base mesh, targets, weights and masks are CC0 (public domain); see CREDITS.md. They
are read from a clone of github.com/makehumancommunity/mpfb2 (set MPFB to its src/mpfb/data
folder), not copied into this repo.

Space: metres, Y up, facing +Z, the person's left is +X, feet on Y = 0: the game's own.

    python art/people/human.py      writes art/people/skeleton.json, the shared skeleton
"""
from __future__ import annotations

import gzip
import json
import os
from functools import lru_cache

import numpy as np

DATA = os.environ.get('MPFB', '/home/user/makehumancommunity/mpfb2/src/mpfb/data')
HERE = os.path.dirname(os.path.abspath(__file__))


@lru_cache
def base():
    """Vertices (decimetres), quads, texture coordinates and which group each face is in."""
    v, vt, f, ft, fg = [], [], [], [], []
    g = ''
    for line in open(f'{DATA}/3dobjs/base.obj'):
        p = line.split()
        if not p:
            continue
        if p[0] == 'v':
            v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt':
            vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'g':
            g = p[1]
        elif p[0] == 'f':
            q = [x.split('/') for x in p[1:]]
            if len(q) == 3:
                q.append(q[2])
            f.append([int(x[0]) - 1 for x in q])
            ft.append([int(x[1]) - 1 for x in q])
            fg.append(g)
    return np.array(v), np.array(f), np.array(vt), np.array(ft), np.array(fg)


@lru_cache(maxsize=2048)
def target(name: str):
    """A target's vertices and how far it moves them, e.g. 'nose/nose-width1-incr'."""
    path = f'{DATA}/targets/{name}.target.gz'
    i, d = [], []
    for line in gzip.open(path, 'rt'):
        if line.startswith('#') or not line.strip():
            continue
        p = line.split()
        i.append(int(p[0]))
        d.append([float(x) for x in p[1:4]])
    return np.array(i, np.int64), np.array(d, np.float64).reshape(-1, 3)


def shape(weights: dict[str, float]) -> np.ndarray:
    """The base mesh with targets applied, in metres, standing on Y = 0."""
    v = base()[0].copy()
    for name, w in weights.items():
        if abs(w) > 1e-6:
            i, d = target(name)
            v[i] += d * w
    v *= 0.1
    v[:, 1] -= v[body_vertices()][:, 1].min()
    return v


@lru_cache
def groups() -> dict:
    """Named vertex groups as lists of [first, last] vertex ranges."""
    return json.load(open(f'{DATA}/mesh_metadata/basemesh_vertex_groups.json'))


def group(name: str) -> np.ndarray:
    return np.concatenate([np.arange(a, b + 1) for a, b in groups()[name]])


@lru_cache
def body_vertices() -> np.ndarray:
    return group('body')


@lru_cache
def rig() -> dict:
    r = json.load(open(f'{DATA}/rigs/standard/rig.game_engine.json'))
    return r.get('bones', r)


def joints(v: np.ndarray) -> dict[str, np.ndarray]:
    """Where each bone starts, for a shaped body: the centre of its joint cube."""
    out = {}
    for name, b in rig().items():
        h = b['head']
        out[name] = v[group(h['cube_name'])].mean(0) if h['strategy'] == 'CUBE' else v[h['vertex_indices']].mean(0)
    return out


def tails(v: np.ndarray) -> dict[str, np.ndarray]:
    out = {}
    for name, b in rig().items():
        t = b['tail']
        if t['strategy'] == 'CUBE':
            out[name] = v[group(t['cube_name'])].mean(0)
        else:
            out[name] = v[t.get('vertex_indices') or t.get('vertices')].mean(0)
    return out


# Bones in the order every file uses: parents first.
def order() -> list[str]:
    b = rig()
    out: list[str] = []

    def walk(n):
        out.append(n)
        for k in sorted(b):
            if b[k]['parent'] == n:
                walk(k)

    walk('Root')
    return out


AVERAGE = {
    'macrodetails/universal-male-young-averagemuscle-averageweight': 0.5,
    'macrodetails/universal-female-young-averagemuscle-averageweight': 0.5,
    **{f'macrodetails/{r}-{s}-young': 1 / 6 for r in ('african', 'asian', 'caucasian') for s in ('male', 'female')},
}


def write_skeleton():
    v = shape(AVERAGE)
    j, t = joints(v), tails(v)
    names = order()
    b = rig()
    data = {
        'about': 'The skeleton every body and every movement shares. Metres, Y up, facing +Z, left is +X. '
        'At rest no bone is rotated: a pose is, per bone, a rotation in these upright axes relative to its parent, '
        'plus where the pelvis is. Each person has their own joint positions; these are the average.',
        'bones': [
            {'name': n, 'parent': names.index(b[n]['parent']) if b[n]['parent'] else -1, 'at': [round(float(x), 5) for x in (j[n] if n != 'Root' else np.zeros(3))], 'tail': [round(float(x), 5) for x in t[n]]}
            for n in names
        ],
        'height': round(float(v[body_vertices()][:, 1].max()), 4),
    }
    json.dump(data, open(f'{HERE}/skeleton.json', 'w'), indent=1)
    return data


if __name__ == '__main__':
    d = write_skeleton()
    print(len(d['bones']), 'bones, height', d['height'])
    for q in d['bones']:
        print(f"{q['name']:14s} {d['bones'][q['parent']]['name'] if q['parent'] >= 0 else '-':12s} {q['at']}")
