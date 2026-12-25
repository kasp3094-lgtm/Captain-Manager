"""The shapes a person is blended from: build, age and ancestry for the whole body, features of the
face, and expressions. The game mixes them itself (src/render/crew), so anyone described in
content/crew gets a body and a face without rebuilding any art.

Each shape is how far every corner of MakeHuman's base mesh moves at full strength, in metres.
"""
from __future__ import annotations

import os
from functools import lru_cache

import numpy as np

from .human import AVERAGE, DATA, base, shape, target

PEOPLES = ('african', 'asian', 'caucasian')


def mix(age='young', muscle='average', weight='average', man=0.5, peoples=None):
    peoples = peoples or {p: 1 / 3 for p in PEOPLES}
    w = {}
    for s, k in (('male', man), ('female', 1 - man)):
        w[f'macrodetails/universal-{s}-{age}-{muscle}muscle-{weight}weight'] = k
        for p, x in peoples.items():
            w[f'macrodetails/{p}-{s}-{age}'] = k * x
    return w


# From the average person to: a man (-1: a woman), someone heavy, and so on.
BODY = {
    'man': mix(man=1),
    'heavy': mix(weight='max'),
    'thin': mix(weight='min'),
    'strong': mix(muscle='max'),
    'soft': mix(muscle='min'),
    'old': mix(age='old'),
    **{p: mix(peoples={p: 1}) for p in PEOPLES},
}

PAIRS = (('incr', 'decr'), ('up', 'down'), ('out', 'in'), ('forward', 'backward'), ('convex', 'concave'))

# Features of the face, from -1 to 1. Names of MakeHuman's targets without their ending, with how
# much of each; `lr:` stands for the left and the right one together.
FACE = {
    'nose-width': {'nose/nose-scale-horiz': 0.6, 'nose/nose-width3': 0.5, 'nose/nose-nostrils-width': 0.4},
    'nose-length': {'nose/nose-scale-vert': 1},
    'nose-depth': {'nose/nose-scale-depth': 1},
    'nose-hump': {'nose/nose-hump': 1},
    'nose-tip': {'nose/nose-point': 1},
    'nose-tip-width': {'nose/nose-point-width': 1},
    'nose-bridge': {'nose/nose-width1': 0.7, 'nose/nose-width2': 0.7},
    'nose-curve': {'nose/nose-curve': 1},
    'mouth-width': {'mouth/mouth-scale-horiz': 1},
    'lip-upper': {'mouth/mouth-upperlip-height': 0.8, 'mouth/mouth-upperlip-volume': 0.8},
    'lip-lower': {'mouth/mouth-lowerlip-height': 0.8, 'mouth/mouth-lowerlip-volume': 0.8},
    'mouth-height': {'mouth/mouth-trans': 1},
    'mouth-angles': {'mouth/mouth-angles': 1},
    'cupids-bow': {'mouth/mouth-cupidsbow': 1},
    'laugh-lines': {'mouth/mouth-laugh-lines': 1},
    'eye-size': {'lr:eyes/eye-scale': 1},
    'eye-tilt': {'lr:eyes/eye-corner2': 1},
    'eye-distance': {'lr:eyes/eye-trans': 1},
    'eye-open': {'lr:eyes/eye-height2': 1},
    'eye-bags': {'lr:eyes/eye-bag': 1},
    'eye-fold': {'lr:eyes/eye-eyefold': 1},
    'brow-height': {'eyebrows/eyebrows-trans': 1},
    'brow-angle': {'eyebrows/eyebrows-angle': 1},
    'cheek-bones': {'lr:cheek/cheek-bones': 1},
    'cheek-volume': {'lr:cheek/cheek-volume': 1},
    'chin-width': {'chin/chin-width': 1},
    'chin-out': {'chin/chin-prominent': 1},
    'chin-height': {'chin/chin-height': 1},
    'chin-cleft': {'chin/chin-cleft': 1},
    'jaw': {'chin/chin-bones': 1},
    'head-fat': {'head/head-fat': 1},
    'head-width': {'head/head-scale-horiz': 1},
    'head-length': {'head/head-scale-vert': 1},
    'head-square': {'head/head-square': 0.5, 'head/head-oval': -0.5},
    'forehead': {'forehead/forehead-nubian': 0.6, 'forehead/forehead-scale-vert': 0.5},
    'ears': {'lr:ears/ear-wing': 1},
}

U = 'expression/units/caucasian/'
EXPRESSIONS = {
    'blink-left': {U + 'eye-left-closure': 1},
    'blink-right': {U + 'eye-right-closure': 1},
    'wide': {U + 'eye-left-opened-up': 1, U + 'eye-right-opened-up': 1},
    'squint': {U + 'eye-left-slit': 1, U + 'eye-right-slit': 1},
    'brow-down': {U + 'eyebrows-left-down': 1, U + 'eyebrows-right-down': 1},
    'brow-up': {U + 'eyebrows-left-up': 1, U + 'eyebrows-right-up': 1},
    'brow-inner': {U + 'eyebrows-left-inner-up': 1, U + 'eyebrows-right-inner-up': 1},
    'open': {U + 'mouth-open': 1},
    'smile': {U + 'mouth-corner-puller': 1},
    'frown': {U + 'mouth-depression': 1},
    'purse': {U + 'mouth-pursing': 1},
    'forward': {U + 'mouth-protusion': 1},
    'press': {U + 'mouth-compression': 1},
    'stretch': {U + 'mouth-retraction': 1},
    'upper-lip': {U + 'mouth-elevation': 1},
    'lower-lip': {U + 'mouth-depression-retraction': 1},
    'part': {U + 'mouth-parling': 1},
    'sneer': {U + 'nose-left-elevation': 1, U + 'nose-right-elevation': 1},
}


def _exists(name):
    return os.path.exists(f'{DATA}/targets/{name}.target.gz')


def _add(out, name, k):
    i, d = target(name)
    np.add.at(out, i, d * k * 0.1)


def _axis(out, name, k):
    """One feature: half of what growing it does, minus half of what shrinking it does."""
    if name.startswith('lr:'):
        folder, n = name[3:].split('/')
        for s in 'lr':
            _axis(out, f'{folder}/{s}-{n}', k)
        return
    for more, less in PAIRS:
        if _exists(f'{name}-{more}'):
            _add(out, f'{name}-{more}', k / 2)
            _add(out, f'{name}-{less}', -k / 2)
            return
    _add(out, name, k)


@lru_cache
def average_body():
    return shape(AVERAGE)


@lru_cache
def deltas(kind: str) -> dict[str, np.ndarray]:
    """'body', 'face' or 'expression': name → (corners of the base mesh, 3)."""
    v = average_body()
    out = {}
    if kind == 'body':
        for n, w in BODY.items():
            out[n] = shape(w) - v
        return out
    for n, w in (FACE if kind == 'face' else EXPRESSIONS).items():
        d = np.zeros_like(v)
        for t, k in w.items():
            if kind == 'face':
                _axis(d, t, k)
            else:
                _add(d, t, k)
        out[n] = d
    if kind == 'expression':
        # MakeHuman leaves the tongue up when the jaw goes down: it goes most of the way with it.
        _, f, _, _, fg = base()
        jaw, tongue = (np.unique(f[fg == f'helper-{part}']) for part in ('lower-teeth', 'tongue'))
        turn, *_ = np.linalg.lstsq(np.c_[v[jaw], np.ones(len(jaw))], out['open'][jaw], rcond=None)
        out['open'][tongue] = 0.85 * np.c_[v[tongue], np.ones(len(tongue))] @ turn
    return out


if __name__ == '__main__':
    for k in ('body', 'face', 'expression'):
        for n, d in deltas(k).items():
            print(f'{k:10s} {n:16s} moves {(np.abs(d).max(1) > 2e-4).sum():6d} corners, at most {np.linalg.norm(d, axis=1).max() * 1000:.0f} mm')
