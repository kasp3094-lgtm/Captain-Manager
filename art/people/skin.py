"""The skin everyone shares, in shades and zones only: the game tints it per person.

    python art/people/skin.py

Three pictures on the skin sheet (parts.SHEET, 2048 x 1024):
    skin_a   red: darker or lighter; green: how much blood shows; blue: lips; alpha: eyebrows
    skin_b   red: where a beard grows; green: where hair grows; blue: freckles and moles; alpha: gloss
    skin_n   red, green: pores and creases everybody has; blue, alpha: the lines that come with age
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from people.human import DATA, base  # noqa: E402
from people.paint import from_height, line, noise, raster, spread, step  # noqa: E402
from people.parts import SHEET, _islands, quads_to_tris, skin_uv, tri_normals  # noqa: E402
from people.pattern import WORK  # noqa: E402
from people.shapes import average_body  # noqa: E402

W, H = SHEET


def mask_image(name):
    from PIL import Image

    a = np.asarray(Image.open(f'{DATA}/textures/mpfb_{name}.jpg').convert('L')).astype(float) / 255
    return a


@lru_cache
def texels():
    """For every texel of the sheet: place, normal, MakeHuman's own texture place, island."""
    _, f, vt, ft, _ = base()
    v = average_body()
    names = ['head', 'ear-l', 'ear-r', 'hand-l', 'body', 'mouth']
    P, UV, MH, ISL, N = [], [], [], [], []
    n = tri_normals(v, quads_to_tris(np.concatenate([f[_islands()[k]] for k in _islands()])))
    for i, k in enumerate(names):
        q = _islands()[k]
        P.append(v[f[q]].reshape(-1, 3)), N.append(n[f[q]].reshape(-1, 3))
        MH.append(vt[ft[q]].reshape(-1, 2)), UV.append(skin_uv(k, vt[ft[q]]).reshape(-1, 2)), ISL.append(np.full(len(q) * 4, i))
    P, N, MH, UV, ISL = (np.concatenate(x) for x in (P, N, MH, UV, ISL))
    t = quads_to_tris(np.arange(len(P)).reshape(-1, 4))
    who, b = raster(UV, t, W, H)
    m = who >= 0
    c, w = t[who[m]], b[m][..., None]
    out = {k: np.zeros((H, W, a.shape[1])) for k, a in (('p', P), ('n', N), ('mh', MH))}
    for k, a in (('p', P), ('n', N), ('mh', MH)):
        out[k][m] = (a[c] * w).sum(1)
    out['n'] /= np.maximum(1e-9, np.linalg.norm(out['n'], axis=-1, keepdims=True))
    isl = np.full((H, W), -1)
    isl[m] = ISL[c[:, 0]]
    # Metres per texel, from how fast the place changes.
    gx = np.linalg.norm(np.gradient(out['p'], axis=1), axis=-1)
    out['mpt'] = float(np.median(gx[(isl == 0) & (out['p'][..., 2] > 0.1)]))
    return out['p'], out['n'], out['mh'], isl, out['mpt']


def sample(img, mh):
    h, w = img.shape
    return ndimage.map_coordinates(img, [(1 - mh[..., 1]) * h - 0.5, mh[..., 0] * w - 0.5], order=1, mode='nearest')


@lru_cache
def marks():
    """Landmarks of the average face, in metres."""
    v = average_body()
    _, f, _, _, fg = base()
    eye = v[np.unique(f[fg == 'helper-l-eye'])]
    p, _, mh, isl, _ = texels()
    lips = (sample(mask_image('lips'), mh) > 0.5) & (isl == 0)
    L = p[lips]
    face = p[(isl == 0) & (np.abs(p[..., 0]) < 0.004)]
    tip = face[np.argmax(face[:, 2])]
    head = p[isl == 0]
    return {
        'eye': eye.mean(0), 'eye_r': float(np.ptp(eye[:, 1]) / 2),
        'mouth_x': float(L[:, 0].max()), 'mouth_y': float(L[np.argmax(L[:, 0]), 1]), 'lips': (float(L[:, 1].min()), float(L[:, 1].max())),
        'nose': tip, 'top': float(head[:, 1].max()), 'back': float(head[:, 2].min()),
        'chin': float(face[(face[:, 2] > 0.08)][:, 1].min()),
    }


def _ear(p):
    """How far a point is from the ear and the few millimetres round it, in metres (negative: on it)."""
    z, y = p[..., 2] - 0.0405, (p[..., 1] - marks()['eye'][1] + 0.0205) / 1.45
    d = (np.abs(z) ** 2.6 + np.abs(y) ** 2.6) ** (1 / 2.6) - 0.0200
    return np.where(np.abs(p[..., 0]) > 0.055, d, 9)


def hairline(p):
    """How far inside the hair a point of the head is, in metres (negative: bare skin)."""
    k = marks()
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    ey, ez = k['eye'][1], k['eye'][2]
    # In front: an edge across the forehead that rounds back over the temples and down to the ears.
    front = y - (ey + 0.058 - 0.010 * np.exp(-((x / 0.016) ** 2)) + 0.006 * step(0.030, 0.048, x))
    side_z = np.interp(y, [ey - 0.045, ey - 0.02, ey + 0.010, ey + 0.035, ey + 0.055], [0.071, 0.074, 0.078, 0.092, 0.118])
    side = side_z - z
    a = np.where(x > 0.040, np.minimum(side + 0.012 * step(0.05, 0.04, x), 9), front)
    a = np.where((x > 0.036) & (x < 0.052), np.maximum(np.minimum(front, 0.02), side), a)
    a = np.where(z < 0.03, 9, a)  # all of that is about the front of the head
    # Around the ears, and the nape.
    low = y - np.interp(z, [-0.06, -0.01, 0.022, 0.045, 0.06], [ey - 0.095, ey - 0.082, ey - 0.030, ey - 0.030, ey - 0.030])
    return np.minimum(np.minimum(a, low), _ear(p))


def beard_zone(p):
    k = marks()
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    my, ny = k['mouth_y'], k['nose'][1]
    # Below a line from the nose's foot to the ear, above the throat, and not behind the jaw.
    top = np.interp(x, [0, 0.022, 0.034, 0.056, 0.075], [ny - 0.010, ny - 0.012, my + 0.004, ny - 0.004, ny + 0.030])
    low = k['chin'] + np.interp(z, [0.036, 0.050, 0.065, 0.090, 0.130], [0.046, 0.034, 0.010, -0.012, -0.022])
    a = step(-0.004, 0.006, top - y) * step(-0.008, 0.008, y - low) * step(0.034, 0.048, z) * step(-0.002, 0.002, _ear(p))
    lips = np.hypot(np.maximum(x - 0.004, 0) / 0.026, (y - my) / 0.0125)
    a *= step(0.95, 1.12, lips)
    under = np.hypot(x / 0.013, (y - (k['lips'][0] - 0.004)) / 0.004)
    # It thins out next to the ears; those with hair on their heads have sideburns there.
    a *= 1 - step(k['eye'][1] - 0.028, k['eye'][1] - 0.004, y)
    return a * (1 - 0.6 * step(1.3, 0.8, under))


def main():
    from PIL import Image

    p, n, mh, isl, mpt = texels()
    m = isl >= 0
    k = marks()
    print({a: (np.round(b, 4).tolist() if not isinstance(b, float) else round(b, 4)) for a, b in k.items()}, 'mm per texel', round(mpt * 1000, 3))
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    sx = p[..., 0]
    shape = (H, W)
    head = isl == 0
    ears = (isl == 1) | (isl == 2)
    hand = isl == 3
    front = head & (n[..., 2] > 0.1)
    lips = sample(mask_image('lips'), mh) * head
    lips = ndimage.gaussian_filter(lips, 1.2)
    nails = sample(mask_image('fingernails'), mh) * hand
    lids = sample(mask_image('eyelids'), mh) * head
    ex, ey, ez = k['eye']
    my, mx = k['mouth_y'], k['mouth_x']
    nose = k['nose']
    # The slit between the lips is a hole in the head's piece of the sheet.
    row, col = np.nonzero(lips > 0.5)
    slit = np.zeros(shape, bool)
    slit[row.min() : row.max(), col.min() : col.max()] = True
    slit = ndimage.binary_opening(slit & ~m & (lips < 0.01) | (slit & (isl < 0)), iterations=1)
    lab, _ = ndimage.label(slit)
    mid = lab[(row.min() + row.max()) // 2 - 6 : (row.min() + row.max()) // 2 + 14, (col.min() + col.max()) // 2]
    slit = lab == np.bincount(mid[mid > 0]).argmax() if (mid > 0).any() else np.zeros(shape, bool)
    parting = ndimage.distance_transform_edt(~slit) * mpt if slit.any() else np.full(shape, 1.0)

    # ---- Shape: pores and creases ----
    g = np.random.default_rng(5)
    pores = np.zeros(shape)
    for sig, amp in ((0.75, 1.0), (1.5, 0.8)):
        q = ndimage.gaussian_filter(g.standard_normal(shape), sig)
        pores += amp * -np.maximum(0, -q / q.std() - 0.6) ** 1.3
    tzone = np.exp(-(((x - 0) / 0.022) ** 2 + ((y - nose[1]) / 0.028) ** 2)) + 0.7 * np.exp(-(((x - 0.034) / 0.018) ** 2 + ((y - nose[1]) / 0.022) ** 2)) + 0.35 * step(ey + 0.02, ey + 0.04, y)
    strength = np.where(head, 0.30 + 0.8 * np.clip(tzone, 0, 1), 0.35) * (1 - 0.9 * np.clip(lips, 0, 1)) * (1 - 0.6 * lids)
    h = pores * strength * 1.15e-5 * 2.2
    h += ndimage.gaussian_filter(g.standard_normal(shape), 2.6) * 7.4 * 0.7e-5
    # Lips: fine lines that fan out from the middle.
    q = ndimage.gaussian_filter1d(g.standard_normal(4000), 5.5)
    q /= q.std()
    fan = sx * (1 + 5 * np.abs(y - my))
    h += lips * 4.5e-5 * -np.abs(np.interp((fan + 0.05) * 40000, np.arange(4000), q))
    # Hands: skin over the knuckles, lines of the palm, nails.
    knuckle = noise(shape, 60, 9, 2)
    h += hand * 3.5e-5 * np.abs(knuckle) * (n[..., 1] > -0.2)
    rim = ndimage.gaussian_filter(nails, 1.0)
    h += 2.2e-4 * rim
    h -= 2.6e-4 * np.clip(ndimage.gaussian_filter(nails, 2.2) - rim, 0, 1)

    # ---- Lines that come with age ----
    a = np.zeros(shape)
    wob = noise(shape, 7, 21, 3) * 0.0016
    for i, dy in enumerate((0.026, 0.0345, 0.043, 0.0515)):
        d = y - (ey + dy + 0.0030 * np.cos(x / 0.03 * 1.4) + wob * (1 + 0.3 * i))
        a -= front * [2.0, 2.6, 2.4, 1.4][i] * 1e-4 * line(d, 0.0013) * step(0.052, 0.022, x)
    for s in (-1, 1):  # between the brows
        d = sx - s * 0.0065 - 0.12 * s * (y - ey - 0.012) + wob * 0.4
        a -= front * 2.2e-4 * line(d, 0.0011) * line(y - ey - 0.016, 0.010)
    # Crow's feet: a fan from the outer corner of the eye.
    cx, cy = ex + 0.0165, ey - 0.001
    r, th = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    for t0, amp in ((0.62, 1.2), (0.28, 2.0), (-0.06, 2.2), (-0.42, 1.6)):
        a -= (head & (z > 0.05)) * amp * 1e-4 * line((th - t0 - 3 * wob * 20 * r) * np.maximum(r, 0.004), 0.0009) * step(0.002, 0.007, r) * step(0.026, 0.012, r) * (np.abs(th - t0) < 0.6)
    # From the nose past the corners of the mouth, and down from the corners.
    ty = np.clip((nose[1] + 0.004 - y) / (nose[1] + 0.004 - (my - 0.004)), 0, 1.25)
    cxl = 0.0165 + (mx + 0.0085 - 0.0165) * np.sin(np.clip(ty, 0, 1) * np.pi / 2) ** 0.9 + 0.002 * np.maximum(ty - 1, 0)
    a -= front * 6.0e-4 * line(x - cxl + wob * 0.5, 0.0024) * step(1.22, 0.95, ty) * step(0.0, 0.10, ty)
    a -= front * 2.8e-4 * line(x - mx - 0.0035 - 0.10 * (my - y) + wob, 0.0016) * step(my - 0.002, my - 0.006, y) * step(my - 0.026, my - 0.014, y)
    # Below the eyes, and across the throat.
    under = np.hypot(x - ex, (y - ey) * 1.35) - 0.0205
    a -= front * 2.6e-4 * line(under + wob * 0.5, 0.0014) * step(ey - 0.004, ey - 0.010, y)
    under = np.hypot(x - ex + 0.002, (y - ey) * 1.25) - 0.0255
    a -= front * 1.6e-4 * line(under + wob * 0.8, 0.0014) * step(ey - 0.006, ey - 0.014, y)
    for dy in (-0.030, -0.047, -0.066):
        a -= m * 3.0e-4 * line(y - (k['chin'] + dy) + 0.02 * x + wob * 1.5, 0.0020) * ((isl == 0) | (isl == 4)) * (np.abs(x) < 0.05) * (z > 0.02)
    a += head * noise(shape, 46, 77, 3) * 4.0e-5 * (y < ey + 0.06)
    a -= hand * 1.2e-4 * np.maximum(0, 1 - 3 * np.abs(noise(shape, 30, 78, 3))) ** 2 * (n[..., 1] > -0.3)

    # ---- Shade, blood, zones ----
    shade = 0.5 + 0.045 * noise(shape, 10, 3, 4) * m + 0.012 * noise(shape, 160, 4, 2)
    shade += 0.02 * pores * strength
    shade -= 0.10 * front * np.exp(-((np.hypot((x - ex + 0.001) / 1.25, (y - ey + 0.0105)) / 0.0085) ** 2))  # under the eyes
    shade -= 0.12 * lids
    shade -= 0.34 * head * np.exp(-((parting / 0.0022) ** 2))  # between the lips
    nostril = np.hypot((x - 0.0068) / 0.0052, (y - (nose[1] - 0.0085)) / 0.0036)
    shade -= 0.42 * front * step(1.15, 0.45, nostril) * (n[..., 1] < 0.15)
    hollow = ears & (np.hypot((z - 0.028) / 0.010, (y - (ey - 0.018)) / 0.012) < 1)
    shade -= 0.12 * ndimage.gaussian_filter(hollow.astype(float), 6)
    shade += 0.14 * nails + 0.05 * hand * (n[..., 1] < -0.35)
    shade += 0.05 * front * np.exp(-(((x - 0.030) / 0.02) ** 2 + ((y - ey + 0.022) / 0.014) ** 2))

    blood = 0.16 + 0.10 * noise(shape, 14, 13, 3)
    blood += 0.50 * front * np.exp(-(((x - 0.040) / 0.020) ** 2 + ((y - nose[1] - 0.004) / 0.018) ** 2))
    blood += 0.55 * front * np.exp(-((x / 0.014) ** 2 + ((y - nose[1] + 0.002) / 0.013) ** 2))
    blood += 0.25 * front * np.exp(-((x / 0.016) ** 2 + ((y - k['chin'] - 0.012) / 0.014) ** 2))
    blood += 0.42 * ears + 0.30 * lids + 0.25 * front * np.exp(-((np.hypot(x - ex + 0.008, y - ey) / 0.012) ** 2))
    if hand.any():
        pts = p[hand]
        tips = pts[np.argsort(pts[:, 1])[: max(1, len(pts) // 12)]]
        d, _ = cKDTree(tips[::20]).query(pts)
        blood[hand] += 0.45 * np.exp(-((d / 0.012) ** 2)) + 0.22 * np.clip(np.abs(knuckle[hand]) - 0.5, 0, 1)
    blood += 0.35 * nails
    blood = np.clip(blood * (1 - lips), 0, 1)

    # ---- Eyebrows: every hair by itself ----
    brows = np.zeros(shape)
    sel = np.nonzero(front & (np.abs(y - ey - 0.02) < 0.03) & (x < 0.07))
    tree = cKDTree(np.stack([sx[sel], y[sel]], 1))
    for s in (-1, 1):
        for i in range(520):
            t = g.beta(1.15, 1.35)
            wide = 0.0046 * (1 - 0.58 * t) * (0.50 + 0.50 * min(1, t / 0.2))
            off = np.clip(g.normal(0, 0.42), -1, 1) * wide
            px = 0.0125 + 0.040 * t
            py = ey + 0.0178 + 0.0060 * np.sin(min(1, t / 0.66) * np.pi / 2) - 0.0082 * max(0, t - 0.60) ** 1.3 / 0.40 ** 1.3 + off
            ang = np.interp(t, [0, 0.12, 0.35, 0.7, 1], [1.45, 1.0, 0.42, -0.05, -0.42]) + g.normal(0, 0.16) - 0.55 * off / max(wide, 1e-4) * (t > 0.1)
            L = g.uniform(0.0050, 0.0085) * (1 - 0.35 * t)
            q = np.linspace(0, 1, 16)
            bx, by = px + np.cos(ang - 0.35 * q) * L * q, py + np.sin(ang - 0.35 * q) * L * q
            _, j = tree.query(np.stack([s * bx, by], 1), distance_upper_bound=0.002)
            ok = j < tree.n
            r0, c0 = sel[0][j[ok]], sel[1][j[ok]]
            al = 0.50 * (1 - q[ok] ** 2) * min(1, 0.35 + t / 0.16) * min(1, (1.02 - t) / 0.2)
            brows[r0, c0] = 1 - (1 - brows[r0, c0]) * (1 - al)
    brows = np.clip(ndimage.gaussian_filter(brows, 0.55) * 1.05 + 0.30 * ndimage.gaussian_filter(brows, 3.5), 0, 1)

    # ---- Where hair and beard grow, spots, gloss ----
    dots = ndimage.gaussian_filter(g.standard_normal(shape), 0.6)
    dots = np.clip(0.5 + dots / dots.std() * 0.42, 0, 1)
    # (The neck is another piece of the sheet, too coarse for single hairs: it gets their shade.)
    beard = beard_zone(p) * np.where(head, 0.35 + 0.65 * dots, (isl == 4) * (0.35 + 0.65 * dots[head].mean()))
    hl = hairline(p)
    fuzz = noise(shape, 90, 17, 2) * 0.0035 + noise(shape, 30, 18, 2) * 0.002
    fuzz *= 1 - 0.75 * step(0.022, 0.012, _ear(p))  # trimmed neatly round the ears
    hair = step(-0.006, 0.010, hl + fuzz) * (head & (y > ey - 0.10)) * (0.45 + 0.55 * dots)
    spots = np.zeros(shape)
    cand = np.nonzero(m & (isl != 5))
    tp = cKDTree(p[cand])
    on_face = np.nonzero(front[cand] & (y[cand] > my))[0]
    for i in range(420):
        c = on_face[g.integers(len(on_face))] if i < 330 else g.integers(len(cand[0]))
        if i < 330 and g.random() > np.exp(-(((x[cand][c] - 0.02) / 0.032) ** 2 + ((y[cand][c] - nose[1] - 0.008) / 0.022) ** 2)):
            continue
        r = g.uniform(0.0005, 0.0012) if i < 408 else g.uniform(0.0010, 0.0018)
        j = tp.query_ball_point(p[cand][c], r * 1.6)
        d = np.linalg.norm(p[cand][j] - p[cand][c], axis=1)
        v = (0.42 if i < 408 else 0.9) * step(r * 1.4, r * 0.4, d) * g.uniform(0.5, 1)
        spots[cand[0][j], cand[1][j]] = np.maximum(spots[cand[0][j], cand[1][j]], v)
    gloss = 0.36 + 0.24 * np.clip(tzone, 0, 1) + 0.30 * lips + 0.45 * nails + 0.18 * lids + 0.10 * noise(shape, 40, 23, 2) - 0.12 * hand

    # ---- Pictures ----
    def normal(hh, k):
        gx, gy = from_height(ndimage.gaussian_filter(spread(hh, m, 6), 0.4), mpt)
        nn = np.stack([-gx * k, -gy * k, np.ones(shape)], -1)
        nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        return nn[..., :2] * 0.5 + 0.5

    out = f'{WORK}/people/sheets'
    os.makedirs(out, exist_ok=True)
    pics = {
        'skin_a': np.stack([shade, blood, lips, brows], -1),
        'skin_b': np.stack([beard, hair, spots, gloss], -1),
        'skin_n': np.concatenate([normal(h, 3.0), normal(a, 1.0)], -1),
    }
    for name, q in pics.items():
        q = spread(np.clip(q, 0, 1), m)
        Image.fromarray(np.round(q * 255).astype(np.uint8), 'RGBA').save(f'{out}/{name}.png')
        print(name)


if __name__ == '__main__':
    main()
