"""How cloth creases: bundles of long, soft folds that fade out at both ends. Both the ship's cloth
surface (textures/build.py) and the crew's clothes (people/wear.py) are creased with it."""
from __future__ import annotations

import math

import numpy as np


def folds(shape, texel, seed, count, length, width, steep, angle=0.0, spread=math.pi):
    """Heights in metres, for a sheet of `shape` texels of `texel` metres that repeats at its edges.

    About `count` bundles of one to four folds, evenly spread. `length` and `width` of a fold are
    ranges in metres, `steep` the range of its slope. They run along `angle` (radians up from the
    rows), give or take half of `spread`, and neighbours in much the same direction.
    """
    g = np.random.default_rng(seed)
    rows, cols = shape
    size = np.array([cols, rows]) * texel
    # The direction turns slowly over the sheet: a few waves that fit it a whole number of times.
    waves = [(g.integers(-2, 3), g.integers(-2, 3), g.uniform(0, 2 * math.pi)) for _ in range(5)]
    nx = max(1, round(math.sqrt(count * size[0] / size[1])))
    ny = max(1, round(count / nx))
    out = np.zeros(shape)
    for i in range(nx * ny):
        at = (np.array([i % nx, i // nx]) + g.uniform(0, 1, 2)) / [nx, ny]
        turn = sum(math.sin(2 * math.pi * (a * at[0] + b * at[1]) + c) for a, b, c in waves) / len(waves)
        way = angle + (np.clip(1.6 * turn, -1, 1) * 0.5 + g.normal(0, 0.05)) * spread
        at = at * size
        w = g.uniform(*width)
        half = 0.5 * g.uniform(*length)
        ahead = np.array([math.cos(way), math.sin(way)])
        side = np.array([-ahead[1], ahead[0]])
        for k in range(g.integers(1, 5)):
            _fold(
                out, texel, at + side * k * w * g.uniform(2.6, 3.8) + ahead * half * g.uniform(-0.5, 0.5),
                way + g.normal(0, 0.07), half * g.uniform(0.6, 1.1), w * g.uniform(0.7, 1.15), g.uniform(*steep) * 0.85 ** k, g.normal(0, 0.09), g.choice((-1, 1)),
            )
    return np.sqrt(out)


def _fold(out, texel, at, way, half, w, steep, bend, side):
    """Adds one fold (its height squared, so that folds run into each other softly)."""
    rows, cols = out.shape
    c, s = math.cos(way), math.sin(way)
    reach = 3.2 * w
    box = (abs(c) * half + abs(s) * reach + abs(bend) * half, abs(s) * half + abs(c) * reach + abs(bend) * half)
    i0, i1 = (int(np.floor((at[0] - box[0]) / texel)), int(np.ceil((at[0] + box[0]) / texel)))
    j0, j1 = (int(np.floor((at[1] - box[1]) / texel)), int(np.ceil((at[1] + box[1]) / texel)))
    x, y = np.meshgrid(np.arange(i0, i1 + 1) * texel - at[0], np.arange(j0, j1 + 1) * texel - at[1])
    along, across = (x * c + y * s) / half, y * c - x * s
    across = across - bend * half * along**2
    fade = np.clip(1 - along**2, 0, 1)
    # One flank is steeper than the other, and the fold gets narrower towards its ends.
    wide = w * (0.45 + 0.55 * fade) * np.where(across * side > 0, 1.25, 0.75)
    h = steep * w * 1.16 * fade**1.5 * np.exp(-((across / wide) ** 2))
    # (x runs right and y up; the rows of the sheet run down.)
    np.add.at(out, ((rows - 1 - np.arange(j0, j1 + 1))[:, None] % rows, np.arange(i0, i1 + 1)[None] % cols), h**2)
