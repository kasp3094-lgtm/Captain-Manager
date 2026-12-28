"""The modelling kit: every wall panel, chair and mug is built from these parts.

A Mesh is a bag of triangles with, per vertex: position, normal, texture coordinates in metres,
material, tint, and `edge` (1 on bevels, where paint wears off first). Coordinates are metres,
right-handed, Z up: X to the right, Y away from you, so a thing's front faces -Y. Parts are made
at the origin and moved into place with chained calls:

    m = Mesh()
    m += box(1.8, 0.75, 0.035, r=0.01).at(0, 0, 0.74).mat('laminate', '#cbbd9f')
    m += pipe([(-0.7, 0, 0), (-0.7, 0, 0.72)], 0.02).mat('steel')

Every primitive has bevelled edges: they catch the light, which is most of what makes a model
look made rather than drawn.
"""
from __future__ import annotations

import math

import numpy as np

from .materials import MATERIALS

F = np.float64


def srgb(color) -> np.ndarray:
    """A colour as linear RGB: '#rrggbb', or three numbers taken as already linear."""
    if isinstance(color, str):
        h = color.lstrip('#')
        c = np.array([int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)], F)
        return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.array(color, F)


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-12, 1, n)


class Mesh:
    __slots__ = ('p', 'n', 'uv', 'm', 'c', 'e', 't', 'g')

    def __init__(self, p=None, n=None, uv=None, t=None, m=None, c=None, e=None, g=None):
        k = 0 if p is None else len(p)
        self.p = np.zeros((0, 3), F) if p is None else np.asarray(p, F).reshape(-1, 3)
        self.n = np.zeros((k, 3), F) if n is None else np.asarray(n, F).reshape(-1, 3)
        self.uv = np.zeros((k, 2), F) if uv is None else np.asarray(uv, F).reshape(-1, 2)
        self.t = np.zeros((0, 3), np.int64) if t is None else np.asarray(t, np.int64).reshape(-1, 3)
        self.m = np.zeros(k, np.int32) if m is None else np.asarray(m, np.int32)
        self.c = np.ones((k, 3), F) if c is None else np.asarray(c, F).reshape(-1, 3)
        self.e = np.zeros(k, F) if e is None else np.asarray(e, F)
        # Glow: 0 for none, else a lamp group (1 day, 2 night, 3 always on) and strength in `gs`.
        self.g = np.zeros((k, 2), F) if g is None else np.asarray(g, F).reshape(-1, 2)

    # ---- Putting parts together

    def copy(self) -> 'Mesh':
        return Mesh(self.p.copy(), self.n.copy(), self.uv.copy(), self.t.copy(), self.m.copy(), self.c.copy(), self.e.copy(), self.g.copy())

    def __iadd__(self, o: 'Mesh') -> 'Mesh':
        if o is None or len(o.t) == 0:
            return self
        k = len(self.p)
        self.p = np.concatenate([self.p, o.p])
        self.n = np.concatenate([self.n, o.n])
        self.uv = np.concatenate([self.uv, o.uv])
        self.m = np.concatenate([self.m, o.m])
        self.c = np.concatenate([self.c, o.c])
        self.e = np.concatenate([self.e, o.e])
        self.g = np.concatenate([self.g, o.g])
        self.t = np.concatenate([self.t, o.t + k])
        return self

    def __add__(self, o: 'Mesh') -> 'Mesh':
        r = self.copy()
        r += o
        return r

    @staticmethod
    def join(parts) -> 'Mesh':
        parts = [q for q in parts if q is not None and len(q.t)]
        if not parts:
            return Mesh()
        off = np.cumsum([0] + [len(q.p) for q in parts[:-1]])
        return Mesh(
            np.concatenate([q.p for q in parts]), np.concatenate([q.n for q in parts]), np.concatenate([q.uv for q in parts]),
            np.concatenate([q.t + o for q, o in zip(parts, off)]), np.concatenate([q.m for q in parts]),
            np.concatenate([q.c for q in parts]), np.concatenate([q.e for q in parts]), np.concatenate([q.g for q in parts]),
        )

    # ---- Moving (all return self, for chaining)

    def at(self, x=0.0, y=0.0, z=0.0) -> 'Mesh':
        self.p = self.p + np.array([x, y, z], F)
        return self

    def _rot(self, r: np.ndarray) -> 'Mesh':
        self.p = self.p @ r.T
        self.n = self.n @ r.T
        return self

    def rx(self, deg: float) -> 'Mesh':
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return self._rot(np.array([[1, 0, 0], [0, c, -s], [0, s, c]], F))

    def ry(self, deg: float) -> 'Mesh':
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return self._rot(np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], F))

    def rz(self, deg: float) -> 'Mesh':
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return self._rot(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], F))

    def scale(self, x=1.0, y=None, z=None) -> 'Mesh':
        y = x if y is None else y
        z = x if z is None else z
        self.p = self.p * np.array([x, y, z], F)
        self.n = _unit(self.n / np.array([x, y, z], F))
        if x * y * z < 0:
            self.t = self.t[:, ::-1]
        return self

    def mirror(self, axis='x') -> 'Mesh':
        k = 'xyz'.index(axis)
        s = np.ones(3)
        s[k] = -1
        self.p = self.p * s
        self.n = self.n * s
        self.t = self.t[:, ::-1]
        return self

    def both(self, axis='x') -> 'Mesh':
        """Itself and its mirror image."""
        return Mesh.join([self, self.copy().mirror(axis)])

    def bend(self, fn) -> 'Mesh':
        """Moves every point by a function of its position (numpy, vectorised); refits normals."""
        self.p = np.asarray(fn(self.p), F)
        return self.smooth(60)

    # ---- Looks

    def mat(self, name: str, tint=None) -> 'Mesh':
        self.m[:] = MATERIALS[name]['index']
        base = MATERIALS[name].get('tint', '#ffffff') if tint is None else tint
        self.c[:] = srgb(base)
        return self

    def tint(self, color) -> 'Mesh':
        self.c[:] = srgb(color)
        return self

    def glow(self, color, strength=1.0, group='day') -> 'Mesh':
        """Lights up: colour, strength (1 is a white wall in good light), and when it is on."""
        self.m[:] = MATERIALS['glow']['index']
        self.c[:] = srgb(color)
        self.g[:, 0] = {'day': 1, 'night': 2, 'always': 3}[group]
        self.g[:, 1] = strength
        return self

    def thin(self) -> 'Mesh':
        """Too small to matter to the light (screws, slats, seams): takes the light of the
        surface it sits on, and casts no shadow."""
        self.g[:, 0] = 9
        return self

    def behind(self) -> 'Mesh':
        """Blocks light but is only seen through gaps (backing plates): takes the light of the
        surface in front."""
        self.g[:, 0] = 8
        return self

    def worn(self, amount: float) -> 'Mesh':
        """How worn the edges are: 0 pristine, 1 bare metal."""
        self.e = np.where(self.e > 0, amount, 0.0)
        return self

    def uvs(self, scale=1.0, rot=0.0, shift=(0, 0)) -> 'Mesh':
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        self.uv = self.uv @ np.array([[c, s], [-s, c]], F) * scale + np.array(shift, F)
        return self

    def boxmap(self) -> 'Mesh':
        """Texture coordinates from position: each face takes the two axes it lies along."""
        n = np.abs(self.n)
        k = np.argmax(n, axis=1)
        p = self.p
        self.uv = np.where((k == 0)[:, None], p[:, [1, 2]], np.where((k == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]]))
        return self

    def smooth(self, angle=40.0) -> 'Mesh':
        """Normals averaged across edges flatter than `angle`, hard across sharper ones."""
        p, t = self.p, self.t
        fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        fu = _unit(fn)
        key = np.round(p / 1e-5).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        corners = t.reshape(-1)
        faces = np.repeat(np.arange(len(t)), 3)
        spot = inv[corners]
        order = np.argsort(spot, kind='stable')
        spot, corners_o, faces_o = spot[order], corners[order], faces[order]
        start = np.flatnonzero(np.r_[True, spot[1:] != spot[:-1]])
        end = np.r_[start[1:], len(spot)]
        limit = math.cos(math.radians(angle))
        out = np.zeros((len(t) * 3, 3), F)
        for a, b in zip(start, end):
            f = faces_o[a:b]
            u = fu[f]
            near = (u @ u.T) > limit
            out[order[a:b]] = near @ fn[f]
        # Corners keep their own vertex wherever their normals differ.
        out = _unit(out)
        q = np.concatenate([corners[:, None], np.round(out * 512).astype(np.int64)], axis=1)
        uniq, first, inv2 = np.unique(q, axis=0, return_index=True, return_inverse=True)
        src = corners[first]
        self.p, self.n, self.uv = p[src], out[first], self.uv[src]
        self.m, self.c, self.e, self.g = self.m[src], self.c[src], self.e[src], self.g[src]
        self.t = inv2.reshape(-1, 3)
        return self

    def split(self, limit=0.75) -> 'Mesh':
        """Cuts edges longer than `limit` in half until none are left, so that light stored at the
        corners can change along a long pipe or panel. Things that glow are left alone."""
        for _ in range(8):
            t = self.t
            if not len(t):
                break
            lit = self.g[t[:, 0], 0] == 0
            e = np.stack([np.linalg.norm(self.p[t[:, i]] - self.p[t[:, (i + 1) % 3]], axis=1) > limit for i in range(3)], 1) & lit[:, None]
            if not e.any():
                break
            pairs = np.sort(np.stack([t, np.roll(t, -1, 1)], 2)[e], axis=1)
            uniq, idx = np.unique(pairs, axis=0, return_inverse=True)
            k = len(self.p)
            a, b = uniq[:, 0], uniq[:, 1]
            n = self.n[a] + self.n[b]
            n = np.where(np.linalg.norm(n, axis=1, keepdims=True) > 1e-6, _unit(n), self.n[a])
            mid = np.full(e.shape, -1)
            mid[e] = k + idx.reshape(-1)
            self.p = np.concatenate([self.p, (self.p[a] + self.p[b]) / 2])
            self.n = np.concatenate([self.n, n])
            self.uv = np.concatenate([self.uv, (self.uv[a] + self.uv[b]) / 2])
            self.e = np.concatenate([self.e, (self.e[a] + self.e[b]) / 2])
            for f in ('m', 'c', 'g'):
                v = getattr(self, f)
                setattr(self, f, np.concatenate([v, v[a]]))
            out = [t[~e.any(1)]]
            cnt = e.sum(1)
            for i in range(3):
                j, l = (i + 1) % 3, (i + 2) % 3
                q = (cnt == 1) & e[:, i]
                out += [np.stack([t[q, i], mid[q, i], t[q, l]], 1), np.stack([mid[q, i], t[q, j], t[q, l]], 1)]
                q = (cnt == 2) & ~e[:, i]  # the two edges that meet at corner l are cut
                out += [np.stack([t[q, l], mid[q, l], mid[q, j]], 1), np.stack([mid[q, l], t[q, i], t[q, j]], 1), np.stack([mid[q, l], t[q, j], mid[q, j]], 1)]
            q = cnt == 3
            out += [np.stack([t[q, 0], mid[q, 0], mid[q, 2]], 1), np.stack([mid[q, 0], t[q, 1], mid[q, 1]], 1), np.stack([mid[q, 2], mid[q, 1], t[q, 2]], 1), np.stack([mid[q, 0], mid[q, 1], mid[q, 2]], 1)]
            self.t = np.concatenate(out)
        return self

    # ---- Measuring

    @property
    def size(self) -> np.ndarray:
        return np.ptp(self.p, axis=0) if len(self.p) else np.zeros(3)

    def bounds(self):
        return self.p.min(axis=0), self.p.max(axis=0)


# ---- Boxes -----------------------------------------------------------------------------------


def box(w: float, d: float, h: float, r: float = 0.006, seg: int = 1) -> Mesh:
    """A box centred on X and Y, standing on Z = 0, with its edges bevelled by `r`."""
    hx, hy, hz = w / 2, d / 2, h / 2
    r = min(r, hx * 0.98, hy * 0.98, hz * 0.98)
    parts_p, parts_n, tris, edge = [], [], [], []

    if r <= 0:
        for k in range(3):
            for s in (1, -1):
                a, b = (k + 1) % 3, (k + 2) % 3
                n = np.zeros(3)
                n[k] = s
                c = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)) if s > 0 else ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                    q = np.zeros(3)
                    q[k], q[a], q[b] = s, u, v
                    c.append(q * (hx, hy, hz))
                i = len(parts_p)
                parts_p += c
                parts_n += [n] * 4
                tris += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
        m = Mesh(np.array(parts_p), np.array(parts_n), None, np.array(tris))
        return m.boxmap().at(0, 0, hz)

    inner = np.array([hx - r, hy - r, hz - r])
    half = np.array([hx, hy, hz])
    # Flat faces, then bevel strips and corner patches with their own vertices (worn edges).
    for k in range(3):
        a, b = (k + 1) % 3, (k + 2) % 3
        for s in (1, -1):
            n = np.zeros(3)
            n[k] = s
            i = len(parts_p)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)) if s > 0 else ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                q = np.zeros(3)
                q[k], q[a], q[b] = s * half[k], u * inner[a], v * inner[b]
                parts_p.append(q)
                parts_n.append(n)
                edge.append(0)
            tris += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    angles = [math.pi / 2 * j / seg for j in range(seg + 1)]
    for k in range(3):  # strips along axis k
        a, b = (k + 1) % 3, (k + 2) % 3
        for sa in (1, -1):
            for sb in (1, -1):
                i = len(parts_p)
                for th in angles:
                    n = np.zeros(3)
                    n[a], n[b] = sa * math.cos(th), sb * math.sin(th)
                    for e in (-1, 1):
                        q = np.zeros(3)
                        q[k] = e * inner[k]
                        q[a] = sa * inner[a] + r * n[a]
                        q[b] = sb * inner[b] + r * n[b]
                        parts_p.append(q)
                        parts_n.append(n)
                        edge.append(1)
                for j in range(seg):
                    q = (i + 2 * j, i + 2 * j + 1, i + 2 * j + 3, i + 2 * j + 2)
                    if sa * sb < 0:
                        q = q[::-1]
                    tris += [(q[0], q[2], q[1]), (q[0], q[3], q[2])]
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                s = np.array([sx, sy, sz])
                i = len(parts_p)
                idx = {}
                for u in range(seg + 1):
                    for v in range(seg + 1 - u):
                        w3 = seg - u - v
                        if seg == 1:
                            n = np.array([u, v, w3], F)
                        else:
                            n = _unit(np.array([math.sin(math.pi / 2 * u / seg), math.sin(math.pi / 2 * v / seg), math.sin(math.pi / 2 * w3 / seg)]))
                        idx[u, v] = len(parts_p) - i
                        parts_p.append(s * inner + s * n * r)
                        parts_n.append(s * n)
                        edge.append(1)
                for u in range(seg):
                    for v in range(seg - u):
                        q = [(idx[u, v], idx[u + 1, v], idx[u, v + 1])]
                        if v < seg - u - 1:
                            q.append((idx[u + 1, v], idx[u + 1, v + 1], idx[u, v + 1]))
                        for f in q:
                            f = tuple(i + z for z in f)
                            tris.append(f if sx * sy * sz > 0 else f[::-1])
    p, n, t = np.array(parts_p), np.array(parts_n), np.array(tris)
    # Orient every triangle outwards.
    fc = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    flip = np.einsum('ij,ij->i', fc, n[t].mean(axis=1)) < 0
    t[flip] = t[flip][:, ::-1]
    return Mesh(p, _unit(n), None, t, e=np.array(edge, F)).boxmap().at(0, 0, hz)


def slab(x0, y0, z0, x1, y1, z1, r=0.006, seg=1) -> Mesh:
    """A box between two corners."""
    return box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), r, seg).at((x0 + x1) / 2, (y0 + y1) / 2, min(z0, z1))


# ---- Turned and swept shapes ------------------------------------------------------------------


def hexa(q) -> Mesh:
    """A box with any eight corners: a ring of four at one end, then the matching ring at the other."""
    q = np.asarray(q, F)
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (1, 5, 6, 2), (0, 3, 7, 4)]
    p, t, uv = [], [], []
    for f in faces:
        i = len(p)
        c = q[list(f)]
        p += list(c)
        e = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
        uv += [(0, 0), (e[0], 0), (e[0], e[1]), (0, e[1])]
        t += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    t = np.array(t)
    m = Mesh(np.array(p), None, np.array(uv), t)
    # Outward: the middle of the box lies behind every face.
    mid = q.mean(0)
    a, b, c = m.p[t[:, 0]], m.p[t[:, 1]], m.p[t[:, 2]]
    n = np.cross(b - a, c - a)
    bad = ((a - mid) * n).sum(1) < 0
    m.t = np.where(bad[:, None], t[:, ::-1], t)
    return m.smooth(20)


def _steps(points, limit=0.5) -> np.ndarray:
    """Puts extra points along straight runs longer than `limit`, so light can change along them."""
    p = np.array(points, F)
    out = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / limit - 0.05)))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(out)


def lathe(profile, seg: int = 24, angle=35.0, arc=360.0) -> Mesh:
    """Turns a profile [(radius, height), …] (bottom to top along the outside) round the Z axis."""
    pr = _steps(profile)
    closed = abs(arc) >= 359.9
    k = seg if closed else seg + 1
    th = np.radians(arc) * np.arange(seg + 1) / seg
    n_pts = len(pr)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    p, uv = [], []
    for j in range(seg + 1):
        c, s = math.cos(th[j]), math.sin(th[j])
        p.append(np.stack([pr[:, 0] * c, pr[:, 0] * s, pr[:, 1]], axis=1))
        uv.append(np.stack([np.maximum(pr[:, 0], pr[:, 0].max() * 0.5) * th[j], d], axis=1))
    p, uv = np.concatenate(p), np.concatenate(uv)
    t = []
    for j in range(seg):
        for i in range(n_pts - 1):
            a, b = j * n_pts + i, (j + 1) * n_pts + i
            if pr[i, 0] > 1e-9:
                t.append((a, b, b + 1) if pr[i + 1, 0] > 1e-9 else (a, b, a + 1))
            if pr[i + 1, 0] > 1e-9:
                t.append((a, b + 1, a + 1))
    m = Mesh(p, None, uv, np.array(t))
    return m.smooth(angle)


def cyl(r: float, h: float, seg: int = 20, bevel: float = 0.004, r2=None) -> Mesh:
    """A cylinder standing on Z = 0 (or a cone, with a second radius at the top)."""
    r2 = r if r2 is None else r2
    b = min(bevel, r * 0.6, max(r2, 1e-6) * 0.6 if r2 > 0 else bevel, h * 0.45)
    if b <= 0:
        m = lathe([(0, 0), (r, 0), (r2, h), (0, h)], seg)
        return m
    pts = [(0, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (0, h)]
    m = lathe(pts, seg, angle=50)
    z = m.p[:, 2]
    rad = np.hypot(m.p[:, 0], m.p[:, 1])
    side = np.abs(m.n[:, 2]) < 0.9
    m.e = np.where(side & ((z < b * 1.1) | (z > h - b * 1.1)) & (rad < max(r, r2) - b * 0.4), 1.0, 0.0)
    caps = np.abs(m.n[:, 2]) > 0.9
    m.uv[caps] = m.p[caps][:, :2]
    return m


def sphere(r: float, seg: int = 20, rings=None) -> Mesh:
    rings = rings or max(6, seg // 2)
    pr = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    pr[0], pr[-1] = (0, -r), (0, r)
    m = lathe(pr, seg, angle=180)
    m.n = _unit(m.p)
    return m


def torus(R: float, r: float, seg: int = 28, ring: int = 10) -> Mesh:
    pr = [(R + r * math.cos(2 * math.pi * i / ring), r * math.sin(2 * math.pi * i / ring)) for i in range(ring + 1)]
    m = lathe(pr, seg, angle=180)
    return m


def _frames(path: np.ndarray, up=None):
    """A smooth set of side/up axes along a path (parallel transport)."""
    d = _unit(np.gradient(path, axis=0))
    u = np.array([0, 0, 1], F) if up is None else np.array(up, F)
    if abs(d[0] @ u) > 0.95:
        u = np.array([1, 0, 0], F)
    s = _unit(np.cross(d[0], u))
    sides, ups = [], []
    for i in range(len(path)):
        s = _unit(s - d[i] * (s @ d[i]))
        sides.append(s)
        ups.append(np.cross(s, d[i]))
    return d, np.array(sides), np.array(ups)


def rounded(points, radius: float, step=5) -> np.ndarray:
    """A path through points with its corners rounded."""
    pts = [np.array(p, F) for p in points]
    if radius <= 0 or len(pts) < 3:
        return np.array(pts)
    out = [pts[0]]
    for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
        u, v = _unit(a - b), _unit(c - b)
        ang = math.acos(float(np.clip(u @ v, -1, 1)))
        if ang > math.pi - 0.02:
            out.append(b)
            continue
        cut = min(radius / math.tan(ang / 2), np.linalg.norm(a - b) * 0.49, np.linalg.norm(c - b) * 0.49)
        p, q = b + u * cut, b + v * cut
        for i in range(step + 1):
            k = i / step
            out.append((1 - k) ** 2 * p + 2 * k * (1 - k) * b + k * k * q)
    out.append(pts[-1])
    return np.array(out)


def sweep(path, profile, closed_profile=True, caps=True, up=None, angle=40.0) -> Mesh:
    """Drags a 2D profile [(side, up), …] along a path."""
    path = _steps(path)
    pr = np.array(profile, F)
    _, sides, ups = _frames(path, up)
    # Mitre: widen the profile where the path turns.
    n = len(pr)
    rows = [path[i] + pr[:, :1] * sides[i] + pr[:, 1:] * ups[i] for i in range(len(path))]
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    around = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([pr, pr[:1]]), axis=0), axis=1))]
    cols = n + 1 if closed_profile else n
    p = np.concatenate([np.vstack([r, r[:1]]) if closed_profile else r for r in rows])
    uv = np.concatenate([np.stack([np.full(cols, a), around[:cols]], axis=1) for a in along])
    t = []
    for i in range(len(path) - 1):
        for j in range(cols - 1):
            a, b = i * cols + j, (i + 1) * cols + j
            t += [(a, a + 1, b + 1), (a, b + 1, b)]
    m = Mesh(p, None, uv, np.array(t))
    if caps and closed_profile:
        for i, flip in ((0, True), (len(path) - 1, False)):
            c = rows[i].mean(axis=0)
            k = np.vstack([rows[i], c])
            f = [(j, (j + 1) % n, n) for j in range(n)]
            f = np.array(f)
            m += Mesh(k, None, np.vstack([pr, pr.mean(axis=0)]), f[:, ::-1] if flip else f)
    # Outwards: the profile may have been given either way round.
    area = 0.5 * np.sum(pr[:, 0] * np.roll(pr[:, 1], -1) - np.roll(pr[:, 0], -1) * pr[:, 1])
    if area > 0:
        m.t = m.t[:, ::-1]
    return m.smooth(angle)


def circle(r: float, seg: int = 10) -> list:
    return [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]


def rrect(w: float, h: float, r: float, seg: int = 3) -> list:
    """A rounded rectangle outline, centred."""
    r = min(r, w / 2, h / 2)
    out = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            th = math.radians(a + 90 * i / seg)
            out.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    return out


def pipe(points, r: float, bend=None, seg: int = 10, caps=True) -> Mesh:
    """A round pipe through points, its corners bent."""
    return sweep(rounded(points, r * 3 if bend is None else bend), circle(r, seg), caps=caps, angle=60)


def bar(points, w: float, h: float, bend=0.0, r=0.003) -> Mesh:
    """A rectangular bar along a path."""
    return sweep(rounded(points, bend), rrect(w, h, r, 1), angle=50)


# ---- Plates and flat shapes --------------------------------------------------------------------


def soft(outline, r: float, n: int = 4):
    """A closed outline with its corners rounded."""
    q = np.array(outline, F)
    out = []
    for i in range(len(q)):
        a, b, c = q[i - 1], q[i], q[(i + 1) % len(q)]
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        p0, p2 = b + (a - b) / la * min(r, la * 0.48), b + (c - b) / lc * min(r, lc * 0.48)
        for t in np.linspace(0, 1, n + 1):
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p2)
    return out


def extrude(outline, h: float, bevel: float = 0.003, holes=()) -> Mesh:
    """Extrudes a 2D outline (X, Y) upwards, with a bevelled top edge."""
    import mapbox_earcut as earcut

    def ccw(q):
        q = np.array(q, F)
        a = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        return q if a > 0 else q[::-1]

    def inset(q, d):
        e = _unit(np.roll(q, -1, axis=0) - q)
        nrm = np.stack([e[:, 1], -e[:, 0]], axis=1)  # outwards for ccw
        prev = np.roll(nrm, 1, axis=0)
        m = _unit(prev + nrm)
        k = 1 / np.maximum(0.35, np.einsum('ij,ij->i', m, nrm))
        return q - m * (d * k)[:, None]

    outer = ccw(outline)
    inner = [ccw(q)[::-1] for q in holes]
    b = min(bevel, h * 0.45)
    m = Mesh()
    rings = [outer] + inner
    top = [inset(q, b) for q in rings]
    pts = np.concatenate(top)
    ends = np.cumsum([len(q) for q in top]).astype(np.uint32)
    f = np.array(earcut.triangulate_float64(pts, ends)).reshape(-1, 3).astype(np.int64)
    d1, d2 = pts[f[:, 1]] - pts[f[:, 0]], pts[f[:, 2]] - pts[f[:, 0]]
    fc = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    f[fc < 0] = f[fc < 0][:, ::-1]
    k = len(pts)
    m += Mesh(np.c_[pts, np.full(k, h)], np.tile([0, 0, 1.0], (k, 1)), pts, f)
    low = np.concatenate(rings)
    m += Mesh(np.c_[low, np.zeros(k)], np.tile([0, 0, -1.0], (k, 1)), low, f[:, ::-1])
    for q, i in zip(rings, top):
        n = len(q)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.roll(q, -1, axis=0) - q, axis=1))]
        lo = np.c_[q, np.zeros(n)]
        md = np.c_[q, np.full(n, h - b)]
        hi = np.c_[i, np.full(n, h)]
        for a, c, z0, z1, worn in ((lo, md, 0, h - b, 0), (md, hi, h - b, h, 1)):
            p = np.concatenate([np.vstack([a, a[:1]]), np.vstack([c, c[:1]])])
            uv = np.concatenate([np.stack([d, np.full(n + 1, z0)], 1), np.stack([d, np.full(n + 1, z1)], 1)])
            t = []
            for j in range(n):
                t += [(j, j + 1, n + 2 + j), (j, n + 2 + j, n + 1 + j)]
            s = Mesh(p, None, uv, np.array(t)).smooth(50)
            s.e[:] = worn
            m += s
    return m


def sheet(w: float, h: float, nx=1, ny=1) -> Mesh:
    """A flat rectangle standing up in the XZ plane, facing -Y, its bottom centre at the origin."""
    x, z = np.meshgrid(np.linspace(-w / 2, w / 2, nx + 1), np.linspace(0, h, ny + 1))
    p = np.stack([x.ravel(), np.zeros(x.size), z.ravel()], axis=1)
    t = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            t += [(a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)]
    return Mesh(p, np.tile([0, -1.0, 0], (len(p), 1)), p[:, [0, 2]], np.array(t))


def plane(w: float, d: float, nx=1, ny=1) -> Mesh:
    """A flat rectangle lying in the XY plane, facing up, centred."""
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, nx + 1), np.linspace(-d / 2, d / 2, ny + 1))
    p = np.stack([x.ravel(), y.ravel(), np.zeros(x.size)], axis=1)
    t = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            t += [(a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)]
    return Mesh(p, np.tile([0, 0, 1.0], (len(p), 1)), p[:, :2], np.array(t))


def cushion(w: float, d: float, h: float, puff=0.35, n=10, crown=0.12) -> Mesh:
    """A soft pad: rounded all over, fuller in the middle."""
    u = np.linspace(-1, 1, n + 1)
    x, y = np.meshgrid(u, u)

    def shape(top):
        ex = np.sign(x) * (1 - (1 - np.abs(x)) ** 1.6)
        ey = np.sign(y) * (1 - (1 - np.abs(y)) ** 1.6)
        fall = (1 - np.abs(x) ** 6) * (1 - np.abs(y) ** 6)
        z = h / 2 * fall**puff + (h * crown * (1 - x**2) * (1 - y**2) if top else 0)
        s = 1 if top else -1
        return np.stack([ex.ravel() * w / 2, ey.ravel() * d / 2, s * z.ravel()], axis=1)

    a, b = shape(True), shape(False)
    t = []
    for j in range(n):
        for i in range(n):
            k = j * (n + 1) + i
            t += [(k, k + 1, k + n + 2), (k, k + n + 2, k + n + 1)]
    t = np.array(t)
    m = Mesh(np.vstack([a, b]), None, np.vstack([a[:, :2], b[:, :2]]), np.vstack([t, t[:, ::-1] + len(a)]))
    return m.smooth(100).at(0, 0, h / 2)
