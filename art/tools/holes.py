"""Finds gaps in the rooms' walls: looks out from many places in every direction, the way the game
draws (backs of faces are not there), and says where one would see out of the ship.

    python art/tools/holes.py [room ids] [--rays 40000]

Doorways and windows don't count.
"""
import argparse
import multiprocessing as mp
import os
import sys

import numpy as np

ART = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ART)
sys.path.insert(0, os.path.join(ART, 'tools'))
from build import load, quiet  # noqa: E402
from kit.materials import MATERIALS  # noqa: E402
from rooms.base import openings, wall_frame  # noqa: E402
from rooms.kit import DOOR_H  # noqa: E402


def soup(room):
    """Everything in a room as triangles, in the ship's space, without glass and windows' views."""
    P, T, off = [], [], 0
    glass = MATERIALS['glass']['index']
    parts = [(o.mesh.p, o.mesh.t, o.mesh.m) for o in room.flats]
    parts += [(q.prop.mesh.p @ q.m[:3, :3].T + q.m[:3, 3], q.prop.mesh.t, q.prop.mesh.m) for q in room.placed]
    parts += [(m.p, m.t, m.m) for m in room.loose]
    for p, t, m in parts:
        P.append(p)
        T.append(t[m[t[:, 0]] != glass] + off)
        off += len(p)
    return np.concatenate(P), np.concatenate(T)


def through(room, side, x, y, z):
    """Whether a point on a wall lies in a doorway or a window."""
    at = wall_frame(room, side)[4](x, y)
    for a, b, low, high, kind, mid, w, *_ in openings(room, side):
        if kind in ('door', 'open'):
            if abs(at - mid) < w / 2 + 0.03 and low - 0.1 < z < low + DOOR_H + 0.03:
                return True
        elif a - 0.05 < at < b + 0.05 and low - 0.1 < z < high + 0.1:
            return True
    return False


def look(job):
    room_id, rays = job
    import bpy  # noqa: F401  (brings mathutils)
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    room = quiet(load()[room_id])
    p, t = soup(room)
    tree = BVHTree.FromPolygons(p.tolist(), t.tolist(), all_triangles=True)
    g = np.random.default_rng(5)
    x0, x1, y0, y1 = room.x0, room.x1, -room.y1, -room.y0
    out = []
    n = max(6, int((x1 - x0) * (y1 - y0) / 4))
    for _ in range(n):
        eye = np.array([g.uniform(x0 + 0.3, x1 - 0.3), g.uniform(y0 + 0.3, y1 - 0.3), room.z0 + getattr(room, 'door_z', 0) + g.uniform(1.2, 1.9)])
        d = g.normal(size=(rays // n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        for way in d:
            at, w = Vector(eye), Vector(way)
            for step in range(12):
                hit, normal, _, _ = tree.ray_cast(at, w)
                if hit is None:
                    # Seen from inside something solid, everything is a back: that is no gap. Nor is
                    # the underside of a thing that stands right on the deck.
                    if step < 4 and not (step and abs(at.z - room.z0) < 0.005):
                        lo, hi = np.array([x0, y0, room.z0]), np.array([x1, y1, room.z0 + room.h])
                        far = np.where(way > 0, (hi - eye) / np.maximum(way, 1e-9), (lo - eye) / np.minimum(way, -1e-9))
                        out.append(eye + way * far.min())
                    break
                if normal.dot(w) < 0:
                    break
                at = hit + w * 1e-4
    here = []
    for q in out:
        wall = min((abs(q[0] - x0), 'fwd'), (abs(q[0] - x1), 'aft'), (abs(q[1] - y0), 'port'), (abs(q[1] - y1), 'stbd'), (abs(q[2] - room.z0), 'floor'), (abs(q[2] - room.z0 - room.h), 'ceiling'))[1]
        if wall in ('floor', 'ceiling') or not through(room, wall, q[0], -q[1], q[2] - room.z0):
            here.append((wall, q[0], -q[1], q[2] - room.z0))
    # Looks that leave close to one another went through the same gap.
    gaps = []
    for wall, *q in here:
        near = next((k for k in gaps if k[0] == wall and np.linalg.norm(np.mean(k[1], 0) - q) < 0.4), None)
        near[1].append(q) if near else gaps.append((wall, [q]))
    return room_id, len(here), [(w, np.median(q, 0), len(q)) for w, q in sorted(gaps, key=lambda k: -len(k[1]))[:8]]


def main():
    a = argparse.ArgumentParser()
    a.add_argument('rooms', nargs='*')
    a.add_argument('--rays', type=int, default=40000)
    a = a.parse_args()
    names = a.rooms or list(load())
    with mp.Pool(4) as pool:
        for room_id, n, worst in pool.imap_unordered(look, [(k, a.rays) for k in names]):
            if n:
                print(f'{room_id}: {n} looks out of {a.rays} went through; most at', ', '.join(f'{w} x {x:.2f} y {y:.2f}, {z:.2f} m up ({c})' for w, (x, y, z), c in worst))
    print('done:', len(names), 'rooms')


if __name__ == '__main__':
    main()
