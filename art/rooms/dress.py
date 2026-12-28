"""Helpers for dressing rooms: standing things against walls, hanging things on them, laying
tables, and checking that people can still get about.

    d = Dress(r)
    d.against('port', 36.0, 'cabinet', w=1.2)          # its back to the port wall, middle at x 36
    d.hang('port', 37.4, 1.5, 'tv')                    # on the wall, 1.5 m up
    d.poster('fwd', 3.2, 1.35, 'poster:tamsin')        # paper on a wall (y 3.2 on an end wall)
    t = d.at(33, 1.7, 'aft'); t.put('mug', 0.2, 0.1, 0.742)   # relative to a thing's own middle
    d.check()                                          # prints clashes and places nobody can reach
"""
from __future__ import annotations

import math
from collections import deque

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, box, cyl, extrude, hexa, pipe, rrect, sheet, slab
from kit.scene import Room, build_prop, matrix, turn
from rooms.base import on_wall, openings, wall_frame
from rooms.kit import PLATE, glow_strip, manhole, pipes, stiffener, strap, tray, vent

INTO = {'stbd': 'port', 'port': 'stbd', 'fwd': 'aft', 'aft': 'fwd'}


class At:
    """A place and a direction: things are put relative to it, x to its left hand… the same axes
    the props use (front is -Y)."""

    def __init__(self, d: 'Dress', x, y, face, z=0.0):
        self.d, self.x, self.y, self.z, self.a = d, x, y, z, turn(face)

    def put(self, name, dx=0.0, dy=0.0, z=0.0, turn=0.0, **kw):
        c, s = math.cos(math.radians(self.a)), math.sin(math.radians(self.a))
        x, y = self.x + c * dx - s * dy, self.y - (s * dx + c * dy)
        return self.d.r.put(name, x, y, 180 - (self.a + turn), z=self.z + z, **kw)


# The usual height of the things that hang on walls.
HANG = {
    'coat_hooks': 1.65, 'towel_hung': 1.2, 'utensils': 1.45, 'mug_rack': 1.35, 'shrine': 1.2, 'dartboard': 1.45,
    'intercom': 1.35, 'defib': 1.2, 'oxygen_mask': 1.3, 'hose_reel': 1.0, 'tool_wall': 1.1, 'breakers': 1.0,
}


class Dress:
    # Half a pilaster's width, and how far it stands out from the wall.
    POST, PROUD = 0.055, 0.056

    def __init__(self, r: Room):
        self.r = r
        self.taken: dict[str, list] = {}

    def at(self, x, y, face='port', z=0.0) -> At:
        return At(self, x, y, face, z)

    def put(self, *a, **k):
        return self.r.put(*a, **k)

    # ---- Walls

    def posts(self, side):
        """Where the wall's pilasters stand, in metres along the plan."""
        r = self.r
        *_, L, at = wall_frame(r, side)
        n = max(1, round(L / 2.4))
        ops = openings(r, side)
        out = []
        for i in range(n + 1):
            p = min(max(L * i / n, 0.055), L - 0.055)
            if all(p < o[0] - 0.08 or p > o[1] + 0.08 for o in ops):
                out.append(p)
        return out

    def _claim(self, side, along, half, z0, z1, what, front=False):
        """Notes a stretch of wall as used, and complains when something is already there."""
        r = self.r
        *_, L, at = wall_frame(r, side)
        c = at(along, 0) if side in ('stbd', 'port') else at(0, along)
        a, b = c - half, c + half
        if a < -0.02 or b > L + 0.02:
            print(f'  ! {r.id}: {what} runs off the {side} wall by {max(-a, b - L):.2f} m')
        for o in openings(r, side):
            if a < o[1] and b > o[0] and z0 < o[3] and z1 > o[2]:
                print(f'  ! {r.id}: {what} covers a {o[4]} on the {side} wall (at {along})')
        if not front:
            for p in self.posts(side):
                if a < p + self.POST and b > p - self.POST:
                    q = r.x0 + p if side == 'stbd' else r.x1 - p if side == 'port' else r.y1 - p if side == 'fwd' else r.y0 + p
                    print(f'  ! {r.id}: {what} at {along} on the {side} wall sits on the pilaster at {q:.2f}')
        for a2, b2, y0, y1, w2 in self.taken.get(side, []):
            if a < b2 - 0.01 and b > a2 + 0.01 and z0 < y1 - 0.2 and z1 > y0 + 0.2:
                print(f'  ! {r.id}: {what} and {w2} overlap on the {side} wall (at {along})')
        self.taken.setdefault(side, []).append((a, b, z0, z1, what))
        return c

    def _fit(self, side, along, half, z0, z1):
        """Where something can hang near `along`: moved clear of a pilaster when a small step does
        it, else mounted across the pilaster's face. Returns the place and how far it stands off."""
        r = self.r
        *_, L, at = wall_frame(r, side)
        c = at(along, 0) if side in ('stbd', 'port') else at(0, along)
        sign = 1 if side in ('stbd', 'aft') else -1
        posts = self.posts(side)
        busy = [(o[0], o[1]) for o in openings(r, side) if z0 < o[3] and z1 > o[2]]
        busy += [(a, b) for a, b, y0, y1, _ in self.taken.get(side, []) if z0 < y1 - 0.01 and z1 > y0 + 0.01]

        def free(q):
            return q - half > 0 and q + half < L and all(q + half < a or q - half > b for a, b in busy)

        hit = [p for p in posts if c - half < p + self.POST and c + half > p - self.POST]
        if not hit:
            return along, 0.0
        gap = self.POST + 0.005 + half
        steps = [q for p in hit for q in (p + gap, p - gap)]
        good = [q for q in steps if free(q) and not any(q - half < p + self.POST and q + half > p - self.POST for p in posts)]
        if good:
            q = min(good, key=lambda v: abs(v - c))
            if abs(q - c) <= (0.18 if half > 0.4 else 0.6):
                return along + sign * (q - c), 0.0
        return along, self.PROUD

    def _xy(self, side, along, out):
        r = self.r
        return {'stbd': (along, r.y0 + out), 'port': (along, r.y1 - out), 'fwd': (r.x0 + out, along), 'aft': (r.x1 - out, along)}[side]

    def hang(self, side, along, z, name, dz=0.0, **kw):
        """A prop fixed to a wall; `z` is where its own zero goes. Things that always hang at the
        same height (see HANG) take 0, or how much higher than usual they should be."""
        if name in HANG and z < 0.6:
            z += HANG[name]
        kw = self.r.options(name, kw, z)
        p = build_prop(name, **kw)
        lo, hi = p.mesh.bounds()
        c = (lo[0] + hi[0]) / 2
        along, off = self._fit(side, along, (hi[0] - lo[0]) / 2, z + lo[2], z + hi[2])
        self._claim(side, along, (hi[0] - lo[0]) / 2, z + lo[2], z + hi[2], name, front=off > 0)
        x, y = self._xy(side, along, off - 0.012)
        return self.at(x, y, INTO[side]).put(name, -c, 0, z, solid=False, **kw)

    def against(self, side, along, name, gap=None, z=0.0, turn=0.0, **kw):
        """A prop standing with its back to a wall."""
        extra = {k: kw.pop(k) for k in ('tint', 'solid', 'use', 'tag') if k in kw and k != 'tint'}
        kw = self.r.options(name, kw, z)
        p = build_prop(name, **kw)
        lo, hi = p.mesh.bounds()
        half = (hi[0] - lo[0]) / 2
        c = self._claim(side, along, half, z + lo[2], z + hi[2], name, front=True)
        near = any(c - half < q + self.POST + 0.005 and c + half > q - self.POST - 0.005 for q in self.posts(side))
        g = gap if gap is not None else self.PROUD + 0.012 if near else 0.012
        x, y = self._xy(side, along, hi[1] + g)
        self.at(x, y, INTO[side]).put(name, -(lo[0] + hi[0]) / 2, 0, z, turn, **kw, **extra)
        return self.at(x, y, INTO[side])

    def poster(self, side, along, z, pic, w=None, tilt=0.0, tape=True, tint='#ffffff'):
        """Paper on a wall: `z` is its bottom edge."""
        m = decal(pic, w=w, tint=tint)
        if not len(m.p):
            return
        ww, hh = np.ptp(m.p[:, 0]), np.ptp(m.p[:, 2])
        m.at(0, 0, 0)
        if tape:
            for sx in (-1, 1):
                for zz in (0.01, hh - 0.01):
                    m += sheet(0.035, 0.018).mat('paper', '#d9cfae').ry(sx * 38).at(sx * (ww / 2 - 0.006), -0.0007, zz - 0.009)
        if tilt:
            m.at(0, 0, -hh / 2).ry(tilt).at(0, 0, hh / 2)
        along, off = self._fit(side, along, ww / 2, z, z + hh)
        self._claim(side, along, ww / 2, z, z + hh, pic, front=off > 0)
        on_wall(self.r, side, along, m, z, off - 0.0125)

    def label(self, side, along, z, pic, w=None, **k):
        self.poster(side, along, z, pic, w, tape=False, **k)

    def switch(self, side, along, z=1.12):
        """A light switch and its little lamp, where a hand would look for it."""
        m = box(0.085, 0.012, 0.13, 0.004).at(0, -0.006, 0).mat('paint_worn', '#565f61').worn(1.0)
        for k in (-1, 1):
            m += box(0.026, 0.010, 0.05, 0.003).rx(6).at(k * 0.018, -0.014, 0.055).mat('plastic', '#1d2022')
        m += cyl(0.003, 0.002, 8, 0).rx(90).at(0, -0.0125, 0.03).glow('#ffb35c', 2.0, 'always')
        along, _ = self._fit(side, along, 0.05, z, z + 0.13)
        self._claim(side, along, 0.05, z, z + 0.13, 'switch')
        on_wall(self.r, side, along, m, z, -0.014)

    # ---- Bare steel

    def _near(self, side, reach=0.30):
        """What stands close to a wall, as [(from, to, bottom, top)] in metres from its left end."""
        r = self.r
        *_, at = wall_frame(r, side)
        out = []
        for x0, y0, z0, x1, y1, z1 in r.solids:
            gap = {'stbd': y0 - r.y0, 'port': r.y1 - y1, 'fwd': x0 - r.x0, 'aft': r.x1 - x1}[side]
            if gap < reach:
                a, b = sorted((at(x0, y0), at(x1, y1)))
                out.append((a, b, z0 - r.z0, z1 - r.z0))
        return out

    def _plan(self, side, s):
        """The plan coordinate of a place `s` metres from a wall's left end."""
        r = self.r
        return {'stbd': r.x0 + s, 'port': r.x1 - s, 'fwd': r.y1 - s, 'aft': r.y0 + s}[side]

    def steel(self, density=0.75, sides=None, seed=None):
        """Finishes the bare walls, round everything that stands and hangs there already: riveted straps
        over the joints between plates, and in the free stretches stiffeners, covers, vents, conduits
        and boxes. `density`: how much of the free wall gets something."""
        r = self.r
        g = np.random.default_rng(seed if seed is not None else sum(map(ord, r.id)))
        st = getattr(r, 'style', None)
        if st is None:
            return
        for side in sides or getattr(r, 'walled', ('stbd', 'port', 'fwd', 'aft')):
            *_, L, _ = wall_frame(r, side)
            high = getattr(r, 'plate_top', r.h)
            posts = sorted(self.posts(side))
            ops = openings(r, side)
            taken = [(a, b, z0, z1) for a, b, z0, z1, _ in self.taken.get(side, [])]
            taken += [(o[0], o[1], o[2], o[3]) for o in ops]
            stands = self._near(side)

            def free(a, b, z0, z1, deep=True):
                return not any(p < b and q > a and u < z1 and v > z0 for p, q, u, v in (taken + stands if deep else taken))

            edges = [0.0, *posts, L]
            for a, b in zip(edges[:-1], edges[1:]):
                if b - a < 0.3:
                    continue
                n = max(1, round((b - a) / 1.2))
                for i in range(1, n):
                    s = a + (b - a) * i / n
                    self._strap(side, s, high, taken, st)
                for i in range(n):  # one plate at a time
                    side_gap = self.POST + 0.02
                    p, q = a + (b - a) * i / n + (0.06 if i else side_gap), a + (b - a) * (i + 1) / n - (0.06 if i < n - 1 else side_gap)
                    if g.random() < density:
                        self._fill(side, p, q, high, free, st, g)

    def _strap(self, side, s, high, taken, st):
        z, w = 0.12, 0.05
        for u, v in sorted((u - 0.03, v + 0.03) for p, q, u, v in taken if p < s + w and q > s - w) + [(high - 0.03, 99)]:
            if u - z > 0.25:
                on_wall(self.r, side, self._plan(side, s), strap(0, z, u, st.rib), 0)
            z = max(z, v)

    def _fill(self, side, p, q, high, free, st, g):
        """Something technical on the plate between p and q, where there is room for it."""
        r, w, c = self.r, q - p, (p + q) / 2
        at = self._plan(side, c)
        up, low = free(p, q, 1.12, 2.1), free(p, q, 0.12, 0.98) and not getattr(r, 'panelled', False)

        def bars(z0, z1, tint):
            n = max(2, round(w / 0.36))
            m = Mesh()
            for i in range(n):
                m += stiffener(-w / 2 + w * (i + 0.5) / n, z0, z1, tint)
            on_wall(r, side, at, m, 0)

        def boxes():
            kind = ['box', 'breaker', 'panel', 'panel', 'meter'][int(g.integers(5))]
            bw, bh = g.uniform(0.20, 0.32), g.uniform(0.26, 0.40)
            if w > bw + 0.1:
                z = g.uniform(1.28, 1.42)
                s = c + g.uniform(-1, 1) * max(0.0, (w - bw) / 2 - 0.08)
                self.hang(side, self._plan(side, s), z, 'junction', kind=kind, w=round(bw, 2), h=round(bh, 2), up=round(min(high, 2.72) - 0.24 - z - bh, 2), seed=int(g.integers(12)), tint=st.high)

        if up and low and w > 0.75 and g.random() < 0.22:
            self.hang(side, at, 0.42, 'valve_station', w=round(min(0.8, w - 0.1), 2), n=3 if w > 0.95 else 2, seed=int(g.integers(9)), tint=st.rib, up=round(min(high, 2.72) - 1.45, 2))
            return
        if up:
            k = g.random()
            if k < 0.34:
                boxes()
            elif k < 0.62:
                bars(1.10, min(high, 2.72) - 0.30, st.high)
            elif k < 0.80 and w > 0.5:
                on_wall(r, side, at, manhole(0.44, 0.62, st.rib, int(g.integers(99))), 1.62)
            elif w > 0.6:
                on_wall(r, side, at, vent(0.52, 0.34, st.rib).at(-0.26, PLATE - 0.024, 0), 1.52)
        if low:
            k = g.random()
            if k < 0.45:
                bars(0.12, 0.94, st.low)
            elif k < 0.70 and w > 0.72:
                on_wall(r, side, at, manhole(0.62, 0.44, st.rib, int(g.integers(99))), 0.54)
            elif k < 0.88 and w > 0.6:
                on_wall(r, side, at, vent(0.52, 0.30, st.rib).at(-0.26, PLATE - 0.024, 0), 0.34)

    # ---- Overhead

    def services(self, y, x0=None, x1=None, seed=1, drop=0.125, tints=('#6d6447', '#7d8583'), radii=(0.034, 0.022), cables=True, along='x'):
        """Pipes and a cable tray under the ceiling, through the beams, running fore and aft at `y` (or
        across, at x)."""
        r = self.r
        z = r.z0 + r.h - drop
        if along == 'x':
            a, b = x0 if x0 is not None else r.x0 + 0.02, x1 if x1 is not None else r.x1 - 0.02
            m = pipes(a, b, -y + 0.16, z, radii, tints)
            if cables:
                m += tray(a, b, -y, z - 0.01, seed, 0.2)
        else:
            a, b = x0 if x0 is not None else r.y0 + 0.02, x1 if x1 is not None else r.y1 - 0.02
            m = pipes(a, b, 0.16, z, radii, tints)
            if cables:
                m += tray(a, b, 0.0, z - 0.01, seed, 0.2)
            m.rz(-90).at(y, 0, 0)
        r.add(m)

    # ---- Tables

    def seats(self, x, y, face, name='chair', at=(-0.55, 0.0, 0.55), out=0.62, sides=(-1, 1), seed=1, skip=(), **kw):
        """Chairs along both sides of a table that stands at (x, y)."""
        g = np.random.default_rng(seed)
        t = self.at(x, y, face)
        k = 0
        for s in sides:
            for dx in at:
                if k not in skip:
                    pull = g.uniform(-0.02, 0.10) if g.random() < 0.7 else g.uniform(0.12, 0.24)
                    t.put(name, dx + g.uniform(-0.03, 0.03), s * (out + pull), 0, (0 if s > 0 else 180) + g.uniform(-9, 9), **kw)
                k += 1

    def desk(self, side, along, things=(), chair='office_chair', chair_tint='#33383d', seed=1, dx=-0.12, **kw):
        """A desk against a wall with its chair pulled out a little and things on it:
        (name, dx, dy, turn, options) from the middle of the desk top, -y towards the sitter."""
        g = np.random.default_rng(seed)
        a = self.against(side, along, 'desk', seed=seed, **kw)
        a.put(chair, dx + g.uniform(-0.04, 0.04), -g.uniform(0.54, 0.66), 0, 180 + g.uniform(-28, 28), tint=chair_tint, use=False)
        self.lay(a, 0.755, things)
        return a

    @staticmethod
    def lay(a, z, things):
        """Puts things on a surface `z` above a place."""
        for name, dx, dy, t, kw in things:
            a.put(name, dx, dy, z, t, **kw)

    def crew(self, a, dx=0.0, out=0.66, name='crew_seat', turn=0.0, **kw):
        """A seat in front of a console; the console itself says who works there."""
        return a.put(name, dx, -out, 0, 180 + turn, use=False, **kw)

    def use(self, x, y, yaw, pose='stand', z=0.0, prop='spot', **kw):
        """A place for somebody to be that isn't part of a prop; yaw 0 looks to starboard, 90 aft."""
        self.r.uses.append({'x': x, 'y': y, 'z': z, 'yaw': yaw, 'pose': pose, 'prop': prop, **kw})

    # ---- Building pieces

    def fixed(self, side, along, mesh, z=0.0, out=0.0):
        """A piece built along +X with its front at -Y, fixed to a wall at its middle."""
        r = self.r
        x, y = self._xy(side, along, out)
        q = matrix(x, y, r.z0 + z, INTO[side])
        m = mesh.copy()
        m._rot(q[:3, :3]).at(*q[:3, 3])
        return r.add(m)

    def deck(self, pic, x, y, w=None, h=None, face='port', tint='#ffffff', z=0.0):
        """Paint on the deck: its foot towards `face`. It shares the floor's light."""
        r = self.r
        m = decal(pic, w=w, h=h, tint=tint)
        if not len(m.p):
            return
        hh = np.ptp(m.p[:, 2])
        q = matrix(x, y, r.z0 + z + 0.003, face)
        m = m.rx(-90).at(0, -hh / 2, 0)._rot(q[:3, :3]).at(*q[:3, 3])
        # A long floor is laid in stretches: the paint belongs to the one it lies on.
        mid = m.p.mean(0)[:2]

        def off(f):
            lo, hi = f.mesh.p.min(0)[:2], f.mesh.p.max(0)[:2]
            return float(np.maximum(0, np.maximum(lo - mid, mid - hi)).max())

        floors = [f for f in r.flats if f.n[2] > 0.99 and abs(f.o[2] - r.z0 - z) < 0.01]
        if floors:
            min(floors, key=off).mesh += m
        else:
            r.floor(m)

    def hazard(self, x0, y0, x1, y1, w=0.12, z=0.0):
        """A yellow and black border painted on the deck round a rectangle."""
        for a, b, c, d, f in ((x0, y0, x1, y0, 'port'), (x0, y1, x1, y1, 'port'), (x0, y0, x0, y1, 'aft'), (x1, y0, x1, y1, 'aft')):
            L = max(abs(c - a), abs(d - b)) + (w if f == 'port' else -w)
            n = max(1, round(L / 1.0))
            for i in range(n):
                k = (i + 0.5) / n - 0.5
                self.deck('stripe:hazard', (a + c) / 2 + (k * L if f == 'port' else 0), (b + d) / 2 + (k * L if f == 'aft' else 0), w=L / n, h=w, face=f, z=z)

    def partition(self, x0, y0, x1, y1, h=None, tint='#a9aba8', mat='paint', t=0.06):
        """A thin wall between two plan points (along x or along y), panelled both sides."""
        r = self.r
        h = h or r.h
        L = abs(x1 - x0) + abs(y1 - y0)
        along = 'x' if abs(x1 - x0) > abs(y1 - y0) else 'y'
        m, n = Mesh(), max(1, round(L / 1.05))
        for i in range(n):
            a, b = L * i / n + 0.003, L * (i + 1) / n - 0.003
            m += slab(a, -t / 2, 0.10, b, t / 2, h - 0.08, 0.005).mat(mat, tint).worn(0.4)
        m += slab(0, -t / 2 - 0.006, 0, L, t / 2 + 0.006, 0.10, 0.004).mat('steel_dark') + slab(0, -t / 2 - 0.006, h - 0.08, L, t / 2 + 0.006, h, 0.004).mat('steel_dark')
        if along == 'y':
            m.rz(-90)
        r.add(m.at(min(x0, x1), -min(y0, y1), r.z0), lit='atlas', density=20)
        r.solids.append((min(x0, x1) - t / 2, min(y0, y1) - t / 2, r.z0, max(x0, x1) + t / 2, max(y0, y1) + t / 2, r.z0 + h))

    def platform(self, x0, y0, x1, y1, h=0.16, mat='nonskid', tint='#3f4549', edge='#85763c', corner=0.12):
        """A low step up with cut corners, a covering, a steel nosing and its edge painted to be seen."""
        r = self.r
        w, d = x1 - x0, y1 - y0
        m = extrude(rrect(w, d, corner, 6), h - 0.004, 0.012).mat('steel').worn(0.7)
        m += extrude(rrect(w - 0.10, d - 0.10, corner - 0.05, 6), 0.004, 0.001).at(0, 0, h - 0.004).mat(mat, tint)
        m += extrude(rrect(w + 0.004, d + 0.004, corner, 6), 0.045, 0.0).at(0, 0, h * 0.5).mat('paint_worn', edge).worn(1.0)
        m.at((x0 + x1) / 2, -(y0 + y1) / 2, r.z0)
        r.add(m, lit='atlas', density=20)
        r.solids.append((x0, y0, r.z0, x1, y1, r.z0 + h))

    def rail(self, pts, z=0.0, h=0.95, mat='steel', solid=True, bars=1):
        """A guard rail through plan points, with posts at every one and at most 1.1 m apart."""
        r = self.r
        q = [np.array([x, -y, r.z0 + z]) for x, y in pts]
        m = pipe([tuple(p + [0, 0, h]) for p in q], 0.020, 0.10, 10).mat(mat)
        for k in range(bars):
            m += pipe([tuple(p + [0, 0, h * (0.52 - 0.24 * k)]) for p in q], 0.010, 0.10, 8).mat('steel')
        for a, b in zip(q[:-1], q[1:]):
            n = max(1, math.ceil(np.linalg.norm(b - a) / 1.1))
            for i in range(n + 1):
                p = a + (b - a) * i / n
                m += cyl(0.015, h, 10).at(*p).mat('steel') + cyl(0.045, 0.012, 14, 0.003).at(*p).mat('steel')
            if solid:
                lo, hi = np.minimum(a, b), np.maximum(a, b)
                r.solids.append((lo[0] - 0.03, -hi[1] - 0.03, r.z0 + z, hi[0] + 0.03, -lo[1] + 0.03, r.z0 + z + h))
        r.add(m)

    def flight(self, x0, y0, x1, y1, low, high, up, frame='#4b5457', edge='#85763c'):
        """Steel steps in a rectangle on the plan, climbing towards `up` ('fwd', 'aft', 'port' or
        'stbd') from a floor at height `low` to one at `high`, with a string and a handrail on both
        sides. As in the stairwells, steps are 17.5 cm high and the last one up is the floor itself."""
        r = self.r
        ux, uy = {'aft': (1, 0), 'fwd': (-1, 0), 'port': (0, 1), 'stbd': (0, -1)}[up]
        L, W = (x1 - x0, y1 - y0) if ux else (y1 - y0, x1 - x0)
        n = max(2, round((high - low) / 0.175))
        rise, going = (high - low) / n, L / (n - 1)
        # Built climbing along +X with its middle on the X axis.
        a, s = W / 2, Mesh()
        steps = Mesh()
        for i in range(n - 1):
            t = low + rise * (i + 1)
            steps += slab(i * going, -a + 0.02, t - 0.035, (i + 1) * going + 0.02, a - 0.02, t, 0.004).mat('plate')
            steps += slab(i * going - 0.004, -a + 0.02, t - 0.036, i * going + 0.032, a - 0.02, t + 0.0012, 0.002).mat('paint_worn', edge).worn(1.0)
        at = lambda k: (L * k, low + (high - low) * k)  # a share of the way up
        for y in (-a, a):
            q = []
            for x, z in (at(0), at(1)):
                q += [(x, y - 0.012, max(z - 0.20, low - 0.001 if x == 0 else -9)), (x, y + 0.012, max(z - 0.20, low - 0.001 if x == 0 else -9)), (x, y + 0.012, z + 0.10), (x, y - 0.012, z + 0.10)]
            s += hexa(q).mat('paint_worn', frame).worn(0.9)
            s += pipe([(0.02, y, low), (0.02, y, low + 0.95), (L - 0.02, y, high + 0.95), (L - 0.02, y, high)], 0.019, 0.08, 9).mat('steel')
            s += pipe([(0.02, y, low + 0.48), (L - 0.02, y, high + 0.48)], 0.010, 0, 7).mat('steel')
            m = max(1, round(L / 0.95))
            for k in range(1, m):
                x, z = at(k / m)
                s += cyl(0.013, 0.92, 8).at(x, y, z + 0.03).mat('steel')
        turned = {'aft': 0, 'fwd': 180, 'port': -90, 'stbd': 90}[up]
        fx, fy = (x0 if up == 'aft' else x1 if up == 'fwd' else (x0 + x1) / 2), (y0 if up == 'port' else y1 if up == 'stbd' else (y0 + y1) / 2)
        r.add(steps.rz(turned).at(fx, -fy, r.z0), lit='atlas', density=18)
        r.add(s.rz(turned).at(fx, -fy, r.z0))

        def block(k0, k1, side0, side1, z0, z1):
            """Something solid between two shares of the way up and two distances from the middle."""
            p = [(fx + ux * L * k - uy * v, fy + uy * L * k + ux * v) for k in (k0, k1) for v in (side0, side1)]
            r.solids.append((min(q[0] for q in p), min(q[1] for q in p), r.z0 + z0, max(q[0] for q in p), max(q[1] for q in p), r.z0 + z1))

        for i in range(n - 1):
            t = low + rise * (i + 1)
            block(i / (n - 1), (i + 1) / (n - 1), -a, a, t - 0.035, t)
        parts = max(1, round((high - low) / 0.55))
        for v in (-a, a):
            for k in range(parts):
                block(k / parts, (k + 1) / parts, v - 0.02, v + 0.02, at(k / parts)[1] - 0.10, at((k + 1) / parts)[1] + 0.95)
        climb = (low, high) if up in ('aft', 'port') else (high, low)
        r.ramps.append((x0, y0, x1, y1, *climb, 'x' if ux else 'y'))

    def strip(self, x0, y0, x1, y1, z, color='#ffd2a0', strength=2.2, group=2, up=False):
        """A thin bright strip that lights what is under it (or over it)."""
        r = self.r
        glow = {0: 'day', 1: 'night', 2: 'always'}[group]
        r.loose.append(glow_strip(x0, -y1, x1, -y0, r.z0 + z, color, strength, glow, down=not up))
        dy = (y1 - y0) / 2
        r.lamp(((x0 + x1) / 2, (y0 + y1) / 2, z + (0.004 if up else -0.004)), ((x1 - x0) / 2, 0, 0), (0, -dy if up else dy, 0), color, strength, group)

    def strip_by(self, side, along, out, w, z, color='#ffb46a', strength=4.0, group=1, up=False):
        """A light strip `w` metres long, parallel to a wall and `out` metres from it: under a bunk, a shelf, a worktop."""
        x, y = self._xy(side, along, out)
        a, b = (w / 2, 0.012) if side in ('stbd', 'port') else (0.012, w / 2)
        self.strip(x - a, y - b, x + a, y + b, z, color, strength, group, up)

    def night_lamps(self, tint='#ffc27a', strength=1.6, power=30.0):
        """A small caged lamp over every door, lit at night, so nobody falls over their own boots.
        Where a clock hangs over the door already, the lamp goes beside it: hang the clock first."""
        r = self.r
        z, half = 2.44, 0.17
        for side in ('stbd', 'port', 'fwd', 'aft'):
            for o in openings(r, side):
                if o[4] == 'door':
                    c = o[5]
                    for a, b, z0, z1, _ in self.taken.get(side, []):
                        if a < c + half and b > c - half and z0 < z + 0.06 and z1 > z - 0.06:
                            c = b + half + 0.06
                    along = {'stbd': r.x0 + c, 'port': r.x1 - c, 'fwd': r.y1 - c, 'aft': r.y0 + c}[side]
                    self.hang(side, along, z, 'wall_light', tint=tint, strength=strength, power=power, w=0.30, group='night')

    def slats(self, x0, y0, x1, y1, h=None, wood='#8a5a3a', step=0.11, w=0.035, d=0.06):
        """An open screen of upright wooden slats between two plan points, floor to ceiling."""
        r = self.r
        h = h or r.h
        a, b = np.array([x0, -y0, r.z0]), np.array([x1, -y1, r.z0])
        L = np.linalg.norm(b - a)
        n = max(2, round(L / step))
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m = slab(0, -d / 2 - 0.006, 0, L, d / 2 + 0.006, 0.07, 0.006).mat('wood', wood)
        m += slab(0, -d / 2 - 0.006, h - 0.06, L, d / 2 + 0.006, h, 0.006).mat('wood', wood)
        for i in range(n + 1):
            x = w / 2 + (L - w) * i / n
            m += slab(x - w / 2, -d / 2, 0.07, x + w / 2, d / 2, h - 0.06, 0.004).mat('wood', wood)
        r.add(m.rz(yaw).at(*a))
        r.solids.append((min(x0, x1) - 0.04, min(y0, y1) - 0.04, r.z0, max(x0, x1) + 0.04, max(y0, y1) + 0.04, r.z0 + h))

    # ---- Checks

    def grid(self, step=0.1, radius=0.23):
        """Where a person can stand: True where free."""
        r = self.r
        nx, ny = int((r.x1 - r.x0) / step) + 1, int((r.y1 - r.y0) / step) + 1
        X = r.x0 + (np.arange(nx) + 0.5) * step
        Y = r.y0 + (np.arange(ny) + 0.5) * step
        free = np.ones((nx, ny), bool)
        free &= ((X > r.x0 + radius) & (X < r.x1 - radius))[:, None]
        free &= ((Y > r.y0 + radius) & (Y < r.y1 - radius))[None, :]
        for d in r.plan.get('doors', []):  # the way through the wall
            w = (d[2] if len(d) > 2 else 1.1) / 2 - radius
            near = (np.abs(X - d[0]) < w)[:, None] & (np.abs(Y - d[1]) < 0.45)[None, :]
            near |= (np.abs(X - d[0]) < 0.45)[:, None] & (np.abs(Y - d[1]) < w)[None, :]
            free |= near
        for x0, y0, z0, x1, y1, z1 in r.solids:
            if z1 - r.z0 < 0.24 or z0 - r.z0 > 1.75:
                continue
            dx = np.maximum(np.maximum(x0 - X, X - x1), 0)[:, None]
            dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0)[None, :]
            free &= dx * dx + dy * dy > radius * radius
        return X, Y, free

    def check(self):
        """Says when a doorway is blocked or a place to sit or work can't be reached."""
        r = self.r
        self.steel(getattr(r, 'bare_steel', 0.7))
        X, Y, free = self.grid()
        step = X[1] - X[0]
        seen = np.zeros_like(free)
        start = None
        for d in r.plan.get('doors', []):
            i, j = int(np.argmin(np.abs(X - d[0]))), int(np.argmin(np.abs(Y - d[1])))
            if not free[i, j]:
                print(f'  ! {r.id}: the door at {d[0]}, {d[1]} is blocked')
                continue
            if start is None:
                start = (i, j)
            elif not seen[i, j]:
                print(f'  ! {r.id}: no way across to the door at {d[0]}, {d[1]}')
                continue
            if not seen[i, j]:
                q = deque([(i, j)])
                seen[i, j] = True
                while q:
                    a, b = q.popleft()
                    for p, o in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= p < len(X) and 0 <= o < len(Y) and free[p, o] and not seen[p, o]:
                            seen[p, o] = True
                            q.append((p, o))
        ok = np.argwhere(seen)
        pts = np.stack([X[ok[:, 0]], Y[ok[:, 1]]], 1) if len(ok) else np.zeros((0, 2))
        bad = 0
        for u in r.uses:
            if not len(pts):
                break
            dist = np.hypot(pts[:, 0] - u['x'], pts[:, 1] - u['y']).min()
            if dist > (1.15 if u['pose'] in ('sit', 'relax', 'lie', 'type', 'cycle', 'run') else 0.4):
                bad += 1
                print(f"  ! {r.id}: nobody can get to the {u['prop'].split('~')[0]} at {u['x']:.1f}, {u['y']:.1f} ({dist:.2f} m short)")
        print(f'  {r.id}: {len(r.placed)} things, {len(r.uses)} places for people, {bad} out of reach, {free.sum() * step * step:.0f} m² to walk on')
