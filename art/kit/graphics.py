"""Signs, posters, labels, stains and display pictures, drawn by art/graphics (as web pages) and
listed in art/graphics/regions.json.

    m += decal('poster:tamsin', w=0.42).at(1.2, -0.002, 1.3)   # on a wall panel facing -Y
    m += display('nav', 0.46, 0.29).at(0, -0.01, 1.1)
    m += display('live:plot', 2.9, 2.0)                        # drawn while the game runs
"""
from __future__ import annotations

import functools
import json
import os

import numpy as np
import yaml

from .materials import MATERIALS
from .mesh import Mesh, sheet
from .paths import ROOT

PAGE = 2048
# Displays that are drawn while the game runs (src/render/displays/) are numbered after the screens on the
# sheet, in the order of content/ship/displays.yaml.
SHEET = 48
_file = os.path.join(ROOT, 'art', 'graphics', 'regions.json')
_regions: dict | None = None
_missing: set = set()


def regions() -> dict:
    global _regions
    if _regions is None:
        _regions = json.load(open(_file)) if os.path.exists(_file) else {'pictures': {}, 'screens': {}}
    return _regions


@functools.cache
def live() -> list:
    """The displays the game draws, by their numbers."""
    return [one['id'] for one in yaml.safe_load(open(os.path.join(ROOT, 'content', 'ship', 'displays.yaml')))]


def decal(name: str, w: float | None = None, h: float | None = None, tint='#ffffff', lit=0.0) -> Mesh:
    """A picture standing in the XZ plane, facing -Y, its bottom centre at the origin. Leave out
    the size for its natural one; keep it 1-2 mm in front of the surface it's on. `lit`: how strongly
    it shines by itself, as writing does on a plate lit along its edge."""
    r = regions()['pictures'].get(name)
    if r is None:
        if name not in _missing:
            _missing.add(name)
            print(f'  (no picture called {name!r} yet)')
        return Mesh()
    page, x, y, pw, ph, mw, mh = r
    if w is None and h is None:
        w, h = mw, mh
    elif w is None:
        w = h * mw / mh
    elif h is None:
        h = w * mh / mw
    m = sheet(w, h).mat('decal', tint)
    u0, u1 = (x + 0.5) / PAGE, (x + pw - 0.5) / PAGE
    v0, v1 = (y + ph - 0.5) / PAGE, (y + 0.5) / PAGE  # picture rows run down
    a = m.p[:, 0] / w + 0.5
    b = m.p[:, 2] / h
    m.uv = np.stack([page + u0 + (u1 - u0) * a, v0 + (v1 - v0) * b], 1)
    if lit:
        m.g[:] = 3, lit
    return m


def display(name: str, w: float, h: float, strength=1.0, group='always', tint='#ffffff', bulge=0.0, shape=None, crop=None) -> Mesh:
    """A lit display picture, standing in the XZ plane, facing -Y, bottom centre at the origin. `bulge`:
    how far its middle stands out, as the glass of a picture tube does. `shape`: an outline [(x, z), …]
    to cut it to, within the same `w` by `h`. `crop`: the part of the picture to show, (left, right,
    bottom, top) in shares of it. 'live:…' is one the game draws itself."""
    cells = regions()['screens']
    cell = SHEET + live().index(name[5:]) if name.startswith('live:') else cells.get(name)
    if cell is None:
        if name not in _missing:
            _missing.add(name)
            print(f'  (no screen called {name!r} yet)')
        cell = 0
    if shape:
        q = np.array([(x, 0.0, z) for x, z in shape])
        c = q.mean(0)
        k = np.arange(len(q))
        fan = np.stack([k, np.roll(k, -1), np.full(len(q), len(q))], 1)
        p = np.vstack([q, c])
        turn = np.cross(p[fan[0, 1]] - p[fan[0, 0]], c - p[fan[0, 0]])[1]
        m = Mesh(p, np.tile([0, -1.0, 0], (len(p), 1)), p[:, [0, 2]], fan if turn < 0 else fan[:, ::-1])
    else:
        m = sheet(w, h, *((6, 5) if bulge else (1, 1)))
    m.glow(tint, strength, group)
    m.m[:] = MATERIALS['screen']['index']
    a, b = m.p[:, 0] / w + 0.5, m.p[:, 2] / h
    left, right, low, high = crop or (0.0, 1.0, 0.0, 1.0)
    m.uv = np.stack([cell + np.clip(left + a * (right - left), 0.0, 0.999), low + b * (high - low)], 1)
    if bulge:
        m.p[:, 1] -= bulge * 16 * a * (1 - a) * b * (1 - b)
    return m


def flat_decal(name: str, w=None, h=None, tint='#ffffff') -> Mesh:
    """The same, lying on a deck or table (facing up), centred, its top towards +Y."""
    m = decal(name, w, h, tint)
    if not len(m.p):
        return m
    hh = np.ptp(m.p[:, 2])
    return m.at(0, 0, -hh / 2).rx(-90)
