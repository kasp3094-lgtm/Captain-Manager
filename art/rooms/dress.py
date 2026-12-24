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
from kit.mesh import Mesh, box, cyl, sheet, slab
from kit.scene import Room, build_prop, turn
from rooms.base import on_wall, openings, wall_frame
from rooms.kit import pipes, tray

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


class Dress:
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
                if a < p + 0.055 and b > p - 0.055:
                    q = r.x0 + p if side == 'stbd' else r.x1 - p if side == 'port' else r.y1 - p if side == 'fwd' else r.y0 + p
                    print(f'  ! {r.id}: {what} at {along} on the {side} wall sits on the pilaster at {q:.2f}')
        for a2, b2, y0, y1, w2 in self.taken.get(side, []):
            if a < b2 - 0.01 and b > a2 + 0.01 and z0 < y1 - 0.01 and z1 > y0 + 0.01:
                print(f'  ! {r.id}: {what} and {w2} overlap on the {side} wall (at {along})')
        self.taken.setdefault(side, []).append((a, b, z0, z1, what))
        return c

    def _xy(self, side, along, out):
        r = self.r
        return {'stbd': (along, r.y0 + out), 'port': (along, r.y1 - out), 'fwd': (r.x0 + out, along), 'aft': (r.x1 - out, along)}[side]

    def hang(self, side, along, z, name, dz=0.0, **kw):
        """A prop fixed to a wall; `z` is where its own zero goes (props drawn at their own height,
        such as the clock, take 0)."""
        tint = kw.pop('tint_all', None)
        p = build_prop(name, **kw)
        lo, hi = p.mesh.bounds()
        c = (lo[0] + hi[0]) / 2
        self._claim(side, along, (hi[0] - lo[0]) / 2, z + lo[2], z + hi[2], name)
        x, y = self._xy(side, along, -0.012)
        return self.at(x, y, INTO[side]).put(name, -c, 0, z, tint=tint, solid=False, **kw)

    def against(self, side, along, name, gap=None, z=0.0, turn=0.0, **kw):
        """A prop standing with its back to a wall."""
        extra = {k: kw.pop(k) for k in ('tint', 'solid', 'use', 'tag') if k in kw and k != 'tint'}
        p = build_prop(name, **kw)
        lo, hi = p.mesh.bounds()
        half = (hi[0] - lo[0]) / 2
        c = self._claim(side, along, half, z + lo[2], z + hi[2], name, front=True)
        near = any(c - half < q + 0.06 and c + half > q - 0.06 for q in self.posts(side))
        g = gap if gap is not None else 0.068 if near else 0.012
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
        self._claim(side, along, ww / 2, z, z + hh, pic)
        on_wall(self.r, side, along, m, z, -0.0125)

    def label(self, side, along, z, pic, w=None, **k):
        self.poster(side, along, z, pic, w, tape=False, **k)

    def switch(self, side, along, z=1.12):
        """A light switch and its little lamp, where a hand would look for it."""
        m = box(0.085, 0.012, 0.13, 0.004).at(0, -0.006, 0).mat('plastic', '#e4e1d6')
        for k in (-1, 1):
            m += box(0.028, 0.008, 0.05, 0.003).rx(6).at(k * 0.018, -0.014, 0.055).mat('plastic', '#f1efe6')
        m += cyl(0.003, 0.002, 8, 0).rx(90).at(0, -0.0125, 0.03).glow('#ffb35c', 2.0, 'always')
        self._claim(side, along, 0.05, z, z + 0.13, 'switch')
        on_wall(self.r, side, along, m, z, -0.014)

    # ---- Overhead

    def services(self, y, x0=None, x1=None, seed=1, drop=0.16, tints=('#b3482f', '#c4c8c4'), radii=(0.034, 0.022), cables=True, along='x'):
        """Pipes and a cable tray under the ceiling, running fore and aft at `y` (or across, at x)."""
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
            if z1 - r.z0 < 0.12 or z0 - r.z0 > 1.75:
                continue
            dx = np.maximum(np.maximum(x0 - X, X - x1), 0)[:, None]
            dy = np.maximum(np.maximum(y0 - Y, Y - y1), 0)[None, :]
            free &= dx * dx + dy * dy > radius * radius
        return X, Y, free

    def check(self):
        """Says when a doorway is blocked or a place to sit or work can't be reached."""
        r = self.r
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
            if dist > (0.95 if u['pose'] in ('sit', 'relax', 'lie', 'type', 'cycle', 'run') else 0.4):
                bad += 1
                print(f"  ! {r.id}: nobody can get to the {u['prop'].split('~')[0]} at {u['x']:.1f}, {u['y']:.1f} ({dist:.2f} m short)")
        print(f'  {r.id}: {len(r.placed)} things, {len(r.uses)} places for people, {bad} out of reach, {free.sum() * step * step:.0f} m² to walk on')
