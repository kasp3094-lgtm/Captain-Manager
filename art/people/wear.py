"""The look of the clothes: one sheet per outfit with the folds of the draped cloth, and seams,
pockets, zips and buttons painted on top.

    python art/people/wear.py [names…] [--look]

Two pictures per outfit, on the pattern's layout (pattern.layout):
    _n   red, green: which way the surface leans; blue: how open it is to the light; alpha: how rough
    _m   red: the trim colour; green: the second colour; blue: darker or lighter; alpha: metal
"""
from __future__ import annotations

import os
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from kit.cloth import folds  # noqa: E402
from people.garments import HEM  # noqa: E402
from people.paint import box, from_height, line, noise, noise_in, raster, spread, step  # noqa: E402
from people.parts import garment, quads_to_tris, rest_joints, tri_normals  # noqa: E402
from people.pattern import PANELS, WORK, armhole, layout, places, average, pattern, relax, subdivide  # noqa: E402
from people.shapes import average_body  # noqa: E402

SIZE = 1024
FRONT, BACK, LEG_F, LEG_B, SLEEVE = range(5)
PIT = 1.14  # how low the armholes reach


class Sheet:
    """One outfit's sheet: for every texel where it is on the dressed body, and what is painted."""

    def __init__(self, top, legs, size=SIZE):
        self.size = size
        self.mpt = layout()[1] / size  # metres per texel
        shape = (size, size)
        self.p, self.lean = np.zeros((*shape, 3)), np.zeros((*shape, 2))
        self.panel, self.dip = np.full(shape, -1), np.zeros(shape)
        self.arm, self.leg = np.full(shape, 9.0), np.full(shape, 9.0)
        self._drape(legs, (LEG_F, LEG_B))
        over = self._drape(top, (FRONT, BACK, SLEEVE, LEG_F, LEG_B))
        self.mask = self.panel >= 0
        # A shirt or jacket that hangs over the trousers uses the top of the legs' pieces.
        self.tails = over & np.isin(self.panel, (LEG_F, LEG_B)) & (top != legs)
        self.h = np.zeros(shape)
        self.trim, self.second, self.shade, self.metal = (np.zeros(shape) for _ in range(4))
        self.rough = np.full(shape, 0.5)
        # Distance to the edge of the piece, which is where it is sewn.
        self.edge = np.zeros(shape)
        for k in range(5):
            self.edge = np.maximum(self.edge, ndimage.distance_transform_edt(np.pad(self.panel == k, 1))[1:-1, 1:-1])
        self.edge = np.maximum(self.edge - 0.5, 0) * self.mpt
        # The outside of a leg, and how far in front of the line down the middle of that. (The pieces
        # meet there too, but along the edges of the mesh, which jump to and fro.)
        self.outside = self.on(LEG_F, LEG_B) & (self.x > np.interp(self.y, [0.1, 0.5, 0.80, 0.95], [0.19, 0.15, 0.115, 0.09]))
        self.side = np.where(self.outside, self.z - np.interp(self.y, [0.1, 0.35, 0.65, 0.95], [0.003, 0.008, 0.033, 0.031]), 9.0)
        self._armholes()

    x = property(lambda s: s.p[..., 0])
    y = property(lambda s: s.p[..., 1])
    z = property(lambda s: s.p[..., 2])

    def _drape(self, name, which):
        on, off, q, uv, panel = garment(name)
        p = on @ average_body() + off
        smooth = relax(p, q, len(p), 14, rim=True)
        n_hi, n_lo = (tri_normals(k, quads_to_tris(q)) for k in (relax(p, q, len(p), 1, rim=True), smooth))
        dip = ((p - relax(p, q, len(p), 30, rim=True)) * n_lo).sum(1)
        arm, leg, _ = places()
        u, q0 = pattern()
        keep = np.isin(panel, which)
        q, uv, panel = q[keep], uv[keep], panel[keep]
        # Only the left limbs are painted: the right ones share the sheet.
        left = (panel < 2) | (p[q].mean(1)[:, 0] > 0)
        q, uv, panel = q[left], uv[left], panel[left]
        cor = q.reshape(-1)
        tris = quads_to_tris(np.arange(len(cor)).reshape(-1, 4))
        cuv = uv.reshape(-1, 2)
        who, b = raster(cuv, tris, self.size, self.size)
        m = who >= 0
        t = tris[who[m]]
        w = b[m][..., None]
        at = lambda a: (a[cor][t] * w).sum(1)
        self.p[m] = at(p)
        self.panel[m] = panel[t[:, 0] // 4]
        self.dip[m] = at(dip[:, None])[:, 0]
        # The way the texture runs over the smooth surface (as the shader sees it).
        a, c = smooth[cor][tris], cuv[tris]
        e1, e2, d1, d2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0], c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        tu = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det[:, None]
        tu = tu[who[m]]
        nl = at(n_lo)
        nl /= np.linalg.norm(nl, axis=1, keepdims=True)
        tu -= nl * (tu * nl).sum(1, keepdims=True)
        tu /= np.linalg.norm(tu, axis=1, keepdims=True)
        tv = np.cross(nl, tu)
        nh = at(n_hi)
        nh /= np.linalg.norm(nh, axis=1, keepdims=True)
        up = np.maximum((nh * nl).sum(1), 0.25)
        self.lean[m] = np.stack([(nh * tu).sum(1) / up, (nh * tv).sum(1) / up], 1)
        # Down the arm and the leg, from the joints.
        for k, v in (('arm', arm), ('leg', leg)):
            val = _down(p, k)
            getattr(self, k)[m] = np.where(np.isin(panel[t[:, 0] // 4], (SLEEVE,) if k == 'arm' else (LEG_F, LEG_B)), at(val[:, None])[:, 0], 9.0)
        return m

    def _armholes(self):
        """Where a sleeve is sewn on. The pieces meet there along the edges of the mesh, in steps; the
        seam, and any colour that ends at it, follow the plane through the shoulder instead."""
        ring = average()[armhole(1)]
        mid = ring.mean(0)
        a, b, out = np.linalg.svd(ring - mid)[2]
        out = out * np.sign(out[0])
        q = np.stack([np.abs(self.x), self.y, self.z], -1) - mid
        sleeve = self.on(SLEEVE)
        trunk = self.on(FRONT, BACK) & (self.y > ring[:, 1].min() - 0.004)
        # How far outside of the seam, and how far round it, in metres.
        self.hole = np.where(sleeve | trunk, q @ out, -9.0)
        self.turn = np.arctan2(q @ a, q @ b) * 0.10
        self.body = (self.on(FRONT, BACK) | sleeve) * step(0.0008, -0.0008, self.hole)
        self.behind = self.on(BACK) | (sleeve & (self.z < mid[2]))
        # The texels whose nearest edge is that ragged one.
        uv, _, panel = layout()
        rough = np.zeros((self.size, self.size), bool)
        edges = {frozenset(e) for k in (1, -1) for r in [armhole(k)] for e in zip(r, r[1:] + r[:1])}
        for quad, corners in zip(pattern()[1], uv):
            for i in range(4):
                if frozenset((int(quad[i]), int(quad[(i + 1) % 4]))) in edges:
                    at = np.linspace(corners[i], corners[(i + 1) % 4], 200) * self.size
                    rows = np.clip(self.size - at[:, 1], 0, self.size - 1).astype(int)
                    rough[rows, np.clip(at[:, 0], 0, self.size - 1).astype(int)] = True
        self.ragged = ndimage.distance_transform_edt(~rough) * self.mpt <= self.edge + 2 * self.mpt

    # ---- Brushes ----

    def on(self, *panels):
        return np.isin(self.panel, panels) & ~self.tails

    def raise_(self, amount, where):
        self.h += amount * where

    def seam(self, d, where, deep=0.0007, w=0.0022):
        """A seam: a groove with a slight swell on both sides. (A texel is about 2 mm.)"""
        self.h += where * (-deep * line(d, w) + deep * 0.5 * line(np.abs(d) - 2.6 * w, w * 1.4))
        self.shade -= 0.055 * where * line(d, w * 1.3)

    def stitch(self, d, along, where, gap=0.0042):
        """A row of stitches."""
        dash = step(-0.35, 0.25, np.cos(2 * np.pi * along / gap))
        self.h += where * line(d, 0.0009) * (0.00028 * dash - 0.00026)
        self.shade += where * line(d, 0.0009) * (0.12 * dash - 0.05)

    def sewn(self, *panels, second=0.0062, where=True):
        """The seams around the pieces themselves."""
        self._sewn(self.on(*panels) & where & ~self.ragged, second)
        if FRONT in panels:
            w = np.abs(self.hole) < 0.02
            self.h += w * (-0.0010 * line(self.hole, 0.0022))
            self.shade -= w * 0.10 * line(self.hole, 0.0022)
            self.stitch(np.abs(self.hole) - second, self.turn, w)

    def hang(self, side=True):
        """The part of a shirt or jacket that hangs over the trousers: a hem, and seams at the sides."""
        t = self.tails
        self._sewn(t & side & (np.abs(self.x) > 0.03), 0.005)
        self.stitch(self.y - HEM - 0.017, self.x + self.z, t)

    def _sewn(self, w, second):
        self.h += w * (-0.0010 * line(self.edge, 0.0022))
        self.shade -= w * 0.10 * line(self.edge, 0.0022)
        u, v = self.along()
        self.stitch(self.edge - second, u + v, w)

    def along(self):
        g = np.arange(self.size) * self.mpt
        return g[None, :], g[::-1][:, None]

    def patch(self, a, b, w, h, where, high=0.0009, r=0.006, second=0.0, puff=0.0):
        """Something flat sewn on: edge, stitches, and optionally in the second colour."""
        d = box(a, b, w, h, r)
        inside = step(0.0008, -0.0008, d) * where
        self.h += inside * high + where * puff * step(0, -0.02, d)
        self.shade -= where * 0.10 * line(d, 0.0018)
        self.stitch(d + 0.0032, a + b, where)
        if second:
            self.second = np.maximum(self.second, inside * second)
        return d

    def pocket(self, a, b, w, h, where, flap=0.042, button=False, puff=0.0022, second=0.0, slant=0.0):
        """A patch pocket with a flap. a, b: metres right and up from its middle."""
        a = a - slant * b
        self.patch(a, b, w, h, where, second=second, puff=puff)
        if flap:
            top = h / 2 + 0.004
            fb = b - top + flap / 2
            droop = 0.004 * (1 - (2 * a / w) ** 2)  # deeper in the middle
            d = box(a, fb + droop / 2, w + 0.006, flap + droop, 0.007)
            inside = step(0.0009, -0.0009, d) * where
            self.h += inside * 0.0016
            self.shade -= where * 0.16 * line(d - 0.0012, 0.0022) * (fb < 0)
            self.stitch(d + 0.0034, a + b, where)
            if second:
                self.second = np.maximum(self.second, inside * second)
            if button:
                self.button(a, fb + flap / 2 - 0.010, where)

    def button(self, a, b, where, r=0.0062, metal=0.0):
        d = np.hypot(a, b)
        k = step(r + 0.0007, r - 0.0007, d) * where
        rim = line(d - r * 0.80, 0.0011) * where
        self.h += k * 0.0012 + rim * 0.0005
        for s in ((0.0016, 0.0016), (-0.0016, 0.0016), (0.0016, -0.0016), (-0.0016, -0.0016)):
            self.shade -= where * 0.25 * step(0.0011, 0.0004, np.hypot(a - s[0], b - s[1])) * (metal == 0)
        self.shade -= where * 0.22 * line(d - r - 0.0012, 0.0012)
        self.shade += 0.10 * k
        self.metal = np.maximum(self.metal, k * metal)
        self.rough = np.where(k > 0.5, 0.35, self.rough)

    def zip(self, a, where, tape=0.012):
        """A zip along a = 0 with a strip of cloth either side."""
        self.h += where * (0.0009 * step(tape, tape - 0.0015, np.abs(a)) - 0.0008 * step(0.0042, 0.003, np.abs(a)) + 0.0007 * line(a, 0.0017))
        self.shade -= where * (0.28 * step(0.0046, 0.0034, np.abs(a)) - 0.05 * line(np.abs(a) - tape, 0.0015))
        self.metal = np.maximum(self.metal, where * line(a, 0.0018) * 0.9)
        self.stitch(np.abs(a) - tape + 0.0030, self.y, where)

    def ribs(self, d, where, pitch=0.0045, high=0.0007):
        # Where the cloth is stretched over too few texels for ribs, there are none.
        fine = step(0.44, 0.34, np.hypot(*np.gradient(d)) / pitch)
        s = np.cos(2 * np.pi * d / pitch) * fine
        self.h += where * high * s
        self.shade += where * 0.05 * s

    def creases(self, where, seed, amount=1.0, angle=0.0, spread=np.pi):
        """What wearing leaves in the cloth: bundles of shallow folds, a hand long, and a little
        unevenness. angle: which way they run, up from the sheet's rows; spread: how far they stray."""
        shape = (self.size, self.size)
        many = round(42 * (self.size * self.mpt) ** 2)
        self.h += where * amount * folds(shape, self.mpt, seed, many, (0.09, 0.28), (0.006, 0.014), (0.03, 0.12), angle, spread)
        self.h += where * amount * 0.00022 * noise(shape, 78, seed + 5, 2)

    # ---- Result ----

    def done(self):
        m = self.mask
        h = spread(self.h, m, 8)
        gx, gy = from_height(ndimage.gaussian_filter(h, 0.45), self.mpt)
        lean = self.lean * 1.15
        lean /= np.maximum(1, np.linalg.norm(lean, axis=-1, keepdims=True) / 0.9)
        n = np.stack([lean[..., 0] - gx * 1.6, lean[..., 1] - gy * 1.6, np.ones(m.shape)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        hollow = np.clip(-self.dip / 0.007, 0, 1) - 0.25 * np.clip(self.dip / 0.007, 0, 1)
        fine = np.clip((ndimage.gaussian_filter(h, 3) - h) / 0.0012, -0.3, 1)
        ao = np.clip(1 - 0.55 * hollow - 0.30 * fine, 0.25, 1)
        a = np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, ao, np.clip(self.rough, 0, 1)], -1)
        b = np.stack([self.trim, self.second, np.clip(0.5 + self.shade, 0, 1), self.metal], -1)
        return spread(np.clip(a, 0, 1), m), spread(np.clip(b, 0, 1), m)


def _down(p, kind):
    """Metres along the limb from its first joint, for draped corners."""
    j = rest_joints()
    names = ('upperarm', 'lowerarm', 'hand') if kind == 'arm' else ('thigh', 'calf', 'foot')
    x = np.abs(p[:, 0:1]) * [1, 0, 0] + p * [0, 1, 1]
    c = np.array([j[f'{n}_l'] for n in names])
    best, at, run = np.full(len(p), 9.0), np.zeros(len(p)), 0.0
    for a, b in zip(c[:-1], c[1:]):
        L = np.linalg.norm(b - a)
        t = np.clip((x - a) @ (b - a) / L / L, -0.4 if run == 0 else 0, 1.3 if run else 1)
        d = np.linalg.norm(x - a - t[:, None] * (b - a), axis=1)
        at = np.where(d < best, run + t * L, at)
        best = np.minimum(best, d)
        run += L
    return at


# ---- Outfits -------------------------------------------------------------------------------------


def _trousers(s: Sheet, cargo=False, crease=False, stripe=False, knees=False, fly=True, second_pocket=0.0):
    f, b, x, y, z = s.on(LEG_F), s.on(LEG_B), s.x, s.y, s.z
    s.sewn(LEG_F, LEG_B, where=not stripe or ~s.outside)
    legs = f | b
    # Waistband, belt loops.
    s.patch(x * 0, y - 0.968, 1.0, 0.030, legs & (y > 0.94), high=0.0008, r=0.001)
    if fly:
        s.stitch(x - 0.030 + 9 * (y <= 0.875), y, f)
        s.seam(x - 0.002, f & (y > 0.86) & (y < 0.955), 0.0006)
    # Slanted front pockets, welt pockets behind.
    d = (x - 0.105) * 0.93 - (0.94 - y) * 0.30
    s.seam(d, f & (y < 0.953) & (y > 0.80), 0.0012, 0.002)
    s.stitch(d + 0.006, y, f & (y < 0.953) & (y > 0.80))
    s.pocket(x - 0.085, y - 0.878, 0.115, 0.105, b & (z < 0), flap=0.040 if cargo else 0, button=cargo, puff=0.0012, second=second_pocket)
    if cargo:  # on the side seam, above the knee: painted on both pieces
        near = legs & (x > 0.12) & (s.leg > 0.16) & (s.leg < 0.42)
        s.pocket(s.side, 0.285 - s.leg, 0.155, 0.175, near, flap=0.055, button=True, puff=0.0045, second=second_pocket)
    if knees:
        c = 0.40 - s.leg
        s.patch(x - 0.135, c, 0.17, 0.215, f, high=0.0011, r=0.022, second=0.0 if knees is True else knees)
        s.seam(c + 0.03, f & (np.abs(x - 0.135) < 0.075), 0.0005)
        s.seam(c - 0.03, f & (np.abs(x - 0.135) < 0.075), 0.0005)
    if crease:
        mid = x - np.interp(y, [0.1, 0.5, 0.86], [0.182, 0.143, 0.115])
        s.h += f * 0.0016 * line(mid, 0.0045) * step(0.90, 0.80, y)
    if stripe:
        s.trim = np.maximum(s.trim, legs * step(0.0105, 0.0095, np.abs(s.side)))
        s.seam(np.abs(s.side) - 0.0115, legs, 0.0004)
    s.stitch(y - 0.115, x + z, legs)


def _long_sleeves(s: Sheet, cuff=0.05, pen=False, badge=False):
    a = s.on(SLEEVE)
    s.sewn(SLEEVE)
    e = 0.478 - s.arm  # up from the end of the sleeve
    s.seam(e - cuff, a, 0.0009)
    s.stitch(e - cuff + 0.004, s.x * 1.4 + s.z, a)
    s.stitch(e - 0.006, s.x * 1.4 + s.z, a)
    s.h += a * 0.0009 * step(cuff + 0.001, cuff - 0.001, e)


def coverall(size=SIZE):
    s = Sheet('suit', 'suit', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    s.sewn(FRONT, BACK)
    _long_sleeves(s)
    _trousers(s, cargo=True, knees=0.0001, fly=False)
    trunk = f | b
    s.zip(x, (f | s.on(LEG_F)) & (y > 0.86) & (y < 1.395))
    s.patch(x, y - 1.13, 0.052, 0.62, f, high=0.0007, r=0.002)
    yoke = np.where(s.behind, y - 1.30, y - 1.315 - 0.10 * np.abs(x))
    s.seam(yoke, (s.body > 0.5) & (s.behind | (np.abs(x) > 0.027)), 0.0008)
    s.stitch(yoke + 0.006, x, (s.body > 0.5) & s.behind)
    for k in (1, -1):
        s.pocket(k * x - 0.088, y - 1.232, 0.092, 0.110, f, flap=0.036, button=True, puff=0.0026, second=0.0)
        s.seam(k * x - 0.092, b & (y < 1.30) & (y > 1.0), 0.0006)  # pleats behind
    s.pocket(x - 0.088, y - 1.236, 0.016, 0.085, f & (x > 0.12), flap=0, puff=0.001)
    # Waist: elastic at the back, a sewn band all round.
    s.patch(x * 0, y - 0.990, 2.0, 0.044, trunk | s.on(LEG_F, LEG_B), high=0.0010, r=0.001)
    s.ribs(x, b & (np.abs(y - 0.99) < 0.020), 0.009, 0.0009)
    # A tool pocket on the upper sleeve.
    arm = s.on(SLEEVE)
    s.pocket((s.z - 0.012) * 1.0, 0.150 - s.arm, 0.082, 0.105, arm & (s.x > 0.17) & _outer(s), flap=0.030, puff=0.0016)
    s.creases(s.mask, 3)
    s.second = np.maximum(s.second, s.body * step(-0.001, 0.001, yoke))
    return s


def _outer(s: Sheet):
    """The outside of the sleeve: away from the seam that runs under the arm."""
    return s.edge > 0.055


def shirt(size=SIZE):
    s = Sheet('suit', 'suit', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    s.sewn(FRONT, BACK)
    _long_sleeves(s, 0.058)
    _trousers(s, crease=True)
    s.patch(x, y - 1.19, 0.032, 0.60, f, high=0.0008, r=0.001)
    for k in range(6):
        s.button(x, y - 1.352 + 0.066 * k, f)
    for k in (1, -1):
        s.pocket(k * x - 0.084, y - 1.235, 0.096, 0.112, f, flap=0.040, button=True, puff=0.0014)
    s.seam(y - 1.33 - 0.02 * np.cos(x * 9), (s.body > 0.5) & s.behind, 0.0008)
    s.seam(np.abs(x) - 0.02, b & (y < 1.325) & (y > 1.02), 0.0007)
    s.creases(s.mask, 8, 0.6)
    return s


def fatigues(size=SIZE):
    s = Sheet('suit', 'suit', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    s.sewn(FRONT, BACK)
    _long_sleeves(s, 0.055)
    _trousers(s, cargo=True, knees=True)
    s.patch(x, y - 1.19, 0.046, 0.62, f, high=0.0014, r=0.001)
    for k in (1, -1):
        s.pocket(k * x - 0.092, y - 1.225, 0.108, 0.128, f, flap=0.046, puff=0.0030, slant=0.30)
        s.seam(k * x - 0.10, b & (y < 1.32) & (y > 1.0), 0.0010)
    s.seam(y - 1.32, (s.body > 0.5) & s.behind, 0.0009)
    s.pocket(s.z - 0.012, 0.160 - s.arm, 0.115, 0.125, s.on(SLEEVE) & _outer(s), flap=0.036, puff=0.0028)
    s.patch(s.z - 0.0, 0.330 - s.arm, 0.10, 0.14, s.on(SLEEVE) & (s.edge < 0.12) & (s.edge > 0.01), high=0.0008, r=0.02)
    s.creases(s.mask, 12, 1.0)
    # Broken-up shapes in the second and trim colours, which run on from piece to piece. Both sleeves
    # and both legs have the same ones, so towards them the trunk's are the same on both sides too.
    q = np.stack([np.abs(x), y, s.z], -1)
    own = (s.on(FRONT, BACK) * step(0.13, 0.05, np.abs(x)))[..., None]

    def shapes(size, seed, octaves):
        return own[..., 0] * noise_in(s.p, size, seed + 50, octaves) + (1 - own[..., 0]) * noise_in(q, size, seed, octaves)

    def cover(field, share):
        cut = np.quantile(field[s.mask], 1 - share)
        # Without the specks, which look like holes: what isn't cut off by a seam and under 15 cm2.
        spot, n = ndimage.label((field > cut - 0.035) & s.mask)
        small = np.bincount(spot.ravel(), minlength=n + 1) * s.mpt ** 2 < 0.0015
        whole = ndimage.minimum(s.edge, spot, np.arange(n + 1)) > 2 * s.mpt
        return step(cut - 0.035, cut + 0.035, field) * ~(small & whole)[spot]

    warp = shapes(0.30, 31, 2) * 0.5
    s.second = cover(shapes(0.17, 32, 3) + warp, 0.50)
    s.trim = cover(shapes(0.12, 37, 3) - warp * 0.6, 0.25)
    return s


def tunic(size=SIZE):
    """The officers' jacket and trousers."""
    s = Sheet('jacket', 'suit', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    s.sewn(FRONT, BACK)
    s.hang()
    _long_sleeves(s, 0.075)
    _trousers(s, crease=True, stripe=True)
    # Closed on the right side: an edge that runs from the collar, turns, and goes straight down.
    edge = x + np.interp(y, [0.80, 1.24, 1.33, 1.42], [0.058, 0.058, 0.040, 0.004])
    cover = f * step(-0.0010, 0.0010, edge) * (x < 0.09)
    s.h += cover * 0.0016
    s.trim = np.maximum(s.trim, f * step(0.0042, 0.0032, np.abs(edge - 0.0032)) * (x < 0.05))
    s.shade -= f * 0.18 * line(edge + 0.0022, 0.0022)
    s.stitch(edge - 0.014, y, f & (x < 0.05))
    e = 0.478 - s.arm
    a = s.on(SLEEVE)
    s.trim = np.maximum(s.trim, a * step(0.0036, 0.0026, np.abs(e - 0.071)))
    s.seam(y - 1.30 - 0.12 * np.abs(x), (s.body > 0.5) & ~s.behind & (np.abs(x) > 0.05), 0.0007)
    s.seam(y - 1.31, (s.body > 0.5) & s.behind, 0.0007)
    for k in (1, -1):
        s.seam(k * x - 0.062 - 0.10 * np.maximum(y - 1.12, 0), b & (y < 1.31), 0.0006)
        s.seam(k * x - 0.098 + 0.05 * np.maximum(1.12 - y, 0), f & (y < 1.22), 0.0005)
    s.pocket(x - 0.090, y - 1.262, 0.092, 0.012, f, flap=0, puff=0.0006)
    s.creases(s.mask & ~s.on(LEG_F, LEG_B), 19, 0.35)
    return s


def whites(size=SIZE):
    """The galley: a double-breasted jacket, checked trousers."""
    s = Sheet('jacket', 'suit', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    s.sewn(FRONT, BACK)
    _long_sleeves(s, 0.085)
    s.hang()
    _trousers(s)
    edge = x + np.interp(y, [0.80, 1.20, 1.36, 1.42], [0.066, 0.074, 0.088, 0.060])
    s.h += f * step(-0.001, 0.001, edge) * 0.0015
    s.shade -= f * 0.15 * line(edge + 0.002, 0.0022)
    s.stitch(edge - 0.007, y, f & (x < 0.05))
    for k in range(5):
        for q in (-1, 1):
            s.button(x - q * np.interp(1.33 - 0.075 * k, [1.0, 1.33], [0.052, 0.066]), y - 1.33 + 0.075 * k, f, 0.0072)
    s.seam(y - 1.32, (s.body > 0.5) & s.behind, 0.0007)
    s.pocket(s.z - 0.010, 0.13 - s.arm, 0.055, 0.080, s.on(SLEEVE) & _outer(s), flap=0, puff=0.001)
    s.creases(s.mask, 25, 0.6)
    legs = s.on(LEG_F, LEG_B)
    u, v = s.along()
    c = ((np.floor(u / 0.011) + np.floor(v / 0.011)) % 2) * 0.75
    s.second = np.maximum(s.second, legs * c)
    return s


def scrubs(size=SIZE):
    s = Sheet('tee', 'suit', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    s.sewn(FRONT, BACK, SLEEVE)
    _trousers(s)
    # A V at the neck, bound in the trim colour.
    d = np.abs(x) - np.maximum(y - 1.315, 0) * 0.62
    s.trim = np.maximum(s.trim, f * step(0.0165, 0.0155, d) * step(-0.002, 0.0, d) * (y > 1.29))
    s.shade -= f * 0.45 * step(0.001, -0.001, d) * (y > 1.315)
    s.seam(d - 0.017, f & (y > 1.29), 0.0008)
    s.pocket(x - 0.088, y - 1.225, 0.105, 0.115, f, flap=0, puff=0.0018)
    s.hang()
    s.stitch(0.152 - s.arm, s.x + s.z, s.on(SLEEVE))
    s.creases(s.mask, 41, 0.8)
    return s


def tee(size=SIZE):
    s = Sheet('tee', 'shorts', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    s.sewn(FRONT, BACK, SLEEVE, second=0.004, where=s.on(SLEEVE) | (y > PIT))  # knitted in the round
    neck = np.hypot(x / 0.075, (y - np.where(f, 1.425, 1.45)) / 0.075) * 0.075
    rib = (f | b) & (y > 1.32)
    s.ribs(np.arctan2(x, s.z + 0.0) * 0.08, rib & (neck < 0.050), 0.0040, 0.0004)
    s.seam(neck - 0.050, rib, 0.0008)
    s.hang(side=False)
    s.stitch(0.152 - s.arm, s.x + s.z, s.on(SLEEVE))
    legs = s.on(LEG_F, LEG_B)
    s.sewn(LEG_F, LEG_B)
    s.trim = np.maximum(s.trim, legs * step(0.0135, 0.0125, np.abs(s.side)))
    s.creases(s.mask, 47, 0.5)
    return s


def sweater(size=SIZE):
    """The navy pullover: ribbed, with cloth patches at shoulder and elbow."""
    s = Sheet('jacket', 'suit', size)
    f, b, x, y = s.on(FRONT), s.on(BACK), s.x, s.y
    a = s.on(SLEEVE)
    _trousers(s, cargo=True)
    s.sewn(FRONT, BACK, SLEEVE, second=0.005, where=s.on(SLEEVE) | (y > PIT))
    s.hang(side=False)
    u, _ = s.along()
    girth = np.arctan2(x, s.z - 0.01) * 0.16  # round the body, so that the ribs run straight down
    s.ribs(girth, s.tails, 0.0065, 0.0010)
    knit = (f | b) & (y > 0.92)
    s.ribs(girth, knit, 0.0085, 0.0009)
    around = np.where(a, u, 0)
    s.ribs(around, a, 0.0085, 0.0009)
    e = 0.478 - s.arm
    s.h += a * 0.0012 * step(0.066, 0.064, e)
    s.shade -= a * 0.14 * line(e - 0.066, 0.002)
    d = y - 1.318 - 0.06 * np.abs(x)
    s.h = np.where((s.body > 0.5) & (d > 0), 0.0012, s.h)
    s.second = np.maximum(s.second, s.body * step(-0.001, 0.001, d))
    s.stitch(d - 0.004, x, s.body > 0.5)
    el = box(s.z + 0.012, 0.262 - s.arm, 0.085, 0.13, 0.03)
    k = a & (s.edge < 0.10)
    s.h = np.where(k & (el < 0), 0.0012, s.h)
    s.second = np.maximum(s.second, k * step(0.001, -0.001, el))
    s.stitch(el + 0.004, s.arm + s.z, k)
    s.rough[:] = 0.75
    return s


OUTFITS = (coverall, shirt, fatigues, tunic, whites, scrubs, tee, sweater)
LAYERS = [f.__name__ for f in OUTFITS]


def main():
    from multiprocessing import Pool

    from PIL import Image

    names = [a for a in sys.argv[1:] if not a.startswith('--')] or LAYERS
    out = f'{WORK}/people/sheets'
    os.makedirs(out, exist_ok=True)
    with Pool(4) as pool:
        for n, k in zip(names, pool.map(_one, names)):
            for s, a in zip('nm', k):
                Image.fromarray(np.round(a * 255).astype(np.uint8), 'RGBA').save(f'{out}/{n}_{s}.png')
            print(n)


def _one(name):
    return OUTFITS[LAYERS.index(name)]().done()


if __name__ == '__main__':
    main()
