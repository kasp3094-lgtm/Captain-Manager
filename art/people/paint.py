"""Painting on people: which point of the surface every texel of a sheet shows, and brushes that work
in metres on the surface. Heights are in metres and end up in the normal map."""
from __future__ import annotations

import numpy as np
from scipy import ndimage


def raster(uv, tris, w, h):
    """For every texel the triangle that covers it (-1: none) and the weights of its corners.
    `uv` in 0…1 with v up; the arrays run from the top row down."""
    a = uv[tris] * [w, h]
    a[..., 1] = h - a[..., 1]
    lo, hi = np.floor(a.min(1) - 0.5).astype(int), np.ceil(a.max(1) + 0.5).astype(int)
    who = np.full((h, w), -1)
    bary = np.zeros((h, w, 3))
    size = (hi - lo).max(1)
    det = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
    good = np.abs(det) > 1e-9
    todo = np.nonzero(good)[0]
    for step in (4, 8, 16, 32, 64, 128, 256, 512):
        k = todo[(size[todo] <= step) & (size[todo] > step // 2 if step > 4 else True)]
        chunk = max(1, 4_000_000 // (step * step))
        for s in range(0, len(k), chunk):
            i = k[s : s + chunk]
            gy, gx = np.mgrid[0:step, 0:step]
            x = lo[i, 0][:, None] + gx.ravel()[None]
            y = lo[i, 1][:, None] + gy.ravel()[None]
            px, py = x + 0.5, y + 0.5
            A = a[i]
            b1 = ((px - A[:, None, 0, 0]) * (A[:, None, 2, 1] - A[:, None, 0, 1]) - (A[:, None, 2, 0] - A[:, None, 0, 0]) * (py - A[:, None, 0, 1])) / det[i][:, None]
            b2 = ((A[:, None, 1, 0] - A[:, None, 0, 0]) * (py - A[:, None, 0, 1]) - (px - A[:, None, 0, 0]) * (A[:, None, 1, 1] - A[:, None, 0, 1])) / det[i][:, None]
            b0 = 1 - b1 - b2
            ok = (b0 >= -1e-4) & (b1 >= -1e-4) & (b2 >= -1e-4) & (x >= 0) & (y >= 0) & (x < w) & (y < h)
            r, c = np.nonzero(ok)
            who[y[r, c], x[r, c]] = i[r]
            bary[y[r, c], x[r, c]] = np.stack([b0[r, c], b1[r, c], b2[r, c]], 1)
    return who, bary


def spread(img, mask, far=24):
    """Fills texels outside the pieces with their nearest neighbour's, so mipmaps don't bleed."""
    d, (y, x) = ndimage.distance_transform_edt(~mask, return_indices=True)
    out = img.copy()
    k = ~mask & (d < far)
    out[k] = img[y[k], x[k]]
    return out


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def box(a, b, w, h, r=0.004):
    """Signed distance to a rectangle with rounded corners, centred on 0."""
    x, y = np.abs(a) - w / 2 + r, np.abs(b) - h / 2 + r
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r


def line(d, w=0.0012):
    return np.exp(-((d / w) ** 2))


def noise(shape, cells, seed, octaves=4, gain=0.55):
    """Cloudy noise that repeats over the sheet, about -1…1."""
    g = np.random.default_rng(seed)
    out, a = np.zeros(shape), 1.0
    for _ in range(octaves):
        cy, cx = max(1, round(cells * shape[0] / shape[1])), cells
        q = g.standard_normal((cy, cx))
        q = np.pad(q, 2, mode='wrap')
        zy, zx = shape[0] / cy, shape[1] / cx
        yy, xx = np.mgrid[0 : shape[0], 0 : shape[1]]
        out += a * ndimage.map_coordinates(q, [yy / zy + 1.5, xx / zx + 1.5], order=3)
        a *= gain
        cells *= 2
    return out / 1.4


def noise_in(p, size, seed, octaves=3, gain=0.55):
    """The same kind of noise at places in space (…, 3), with clouds about `size` metres big: it runs
    on from one piece of cloth to the next."""
    out, a = np.zeros(p.shape[:-1]), 1.0
    for k in range(octaves):
        q = np.random.default_rng(seed + 100 * k).standard_normal((24, 24, 24))
        at = np.moveaxis(p / size + 7.3, -1, 0)
        out += a * ndimage.map_coordinates(q, at, order=3, mode='grid-wrap')
        a *= gain
        size /= 2
    return out / 1.4


def from_height(h, metres_per_texel):
    """The slope of a height field, per axis of the sheet (x right, y up)."""
    gy, gx = np.gradient(h, metres_per_texel)
    return gx, -gy
