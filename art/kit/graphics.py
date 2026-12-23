"""Signs, posters, labels, stains and display pictures, drawn by art/graphics (as web pages) and
listed in art/graphics/regions.json.

    m += decal('poster:tamsin', w=0.42).at(1.2, -0.002, 1.3)   # on a wall panel facing -Y
    m += display('nav', 0.46, 0.29).at(0, -0.01, 1.1)
"""
from __future__ import annotations

import json
import os

import numpy as np

from .materials import MATERIALS
from .mesh import Mesh, sheet
from .paths import ROOT

PAGE = 2048
_file = os.path.join(ROOT, 'art', 'graphics', 'regions.json')
_regions: dict | None = None
_missing: set = set()


def regions() -> dict:
    global _regions
    if _regions is None:
        _regions = json.load(open(_file)) if os.path.exists(_file) else {'pictures': {}, 'screens': {}}
    return _regions


def decal(name: str, w: float | None = None, h: float | None = None, tint='#ffffff') -> Mesh:
    """A picture standing in the XZ plane, facing -Y, its bottom centre at the origin. Leave out
    the size for its natural one; keep it 1-2 mm in front of the surface it's on."""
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
    return m


def display(name: str, w: float, h: float, strength=1.0, group='always', tint='#ffffff') -> Mesh:
    """A lit display picture, standing in the XZ plane, facing -Y, bottom centre at the origin."""
    cells = regions()['screens']
    cell = cells.get(name)
    if cell is None:
        if name not in _missing:
            _missing.add(name)
            print(f'  (no screen called {name!r} yet)')
        cell = 0
    m = sheet(w, h).glow(tint, strength, group)
    m.m[:] = MATERIALS['screen']['index']
    m.uv = np.stack([cell + np.clip(m.p[:, 0] / w + 0.5, 0.0, 0.996), m.p[:, 2] / h], 1)
    return m


def flat_decal(name: str, w=None, h=None, tint='#ffffff') -> Mesh:
    """The same, lying on a deck or table (facing up), centred, its top towards +Y."""
    m = decal(name, w, h, tint)
    if not len(m.p):
        return m
    hh = np.ptp(m.p[:, 2])
    return m.at(0, 0, -hh / 2).rx(-90)
