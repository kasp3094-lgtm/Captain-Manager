"""Finds lamps that shine into their own shade. A prop's lamp is a rectangle that shines out of one
side (kit/scene.py `lamp`); turned the wrong way round it lights the inside of the prop, and the room
only seems a little dark.

    python art/tools/lamps.py          # what is wrong
    python art/tools/lamps.py --all    # every lamp: which way it shines, and how much gets out
"""
import argparse
import multiprocessing as mp
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import load, quiet  # noqa: E402

LOOKS = 160
NAMES = {(2, 1): 'up', (2, -1): 'down', (1, -1): 'front', (1, 1): 'back', (0, -1): 'left', (0, 1): 'right'}


def props_of(room_id):
    """The props in a room that have lamps, each once: its lamps, and the shapes that can be in the way."""
    room, out = quiet(load()[room_id]), {}
    for q in room.placed:
        if q.prop.lamps and q.prop.name not in out:
            m = q.prop.mesh
            solid = m.t[m.g[m.t[:, 0], 0] < 0.5]  # glowing glass lets light through
            out[q.prop.name] = [(l.c, l.u, l.v, l.two_sided) for l in q.prop.lamps], m.p[solid]
    return out


def free(start, way, corners):
    """The share of looks that leave the prop: rays against its triangles."""
    a, e1, e2 = corners[:, 0], corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    out = 0
    for o, d in zip(start, way):
        p = np.cross(d, e2)
        det = (e1 * p).sum(1)
        inv = np.divide(1, det, out=np.zeros_like(det), where=np.abs(det) > 1e-12)
        t = o - a
        u = (t * p).sum(1) * inv
        q = np.cross(t, e1)
        v = (q @ d) * inv
        far = (e2 * q).sum(1) * inv
        out += not np.any((inv != 0) & (u >= 0) & (v >= 0) & (u + v <= 1) & (far > 2e-3))
    return out / len(start)


def shares(lamp, corners, g):
    """How much of a lamp's light leaves the prop, as it is and turned round."""
    c, u, v, _ = lamp
    n = np.cross(u, v)
    n = n / np.linalg.norm(n)
    a = g.uniform(-1, 1, (LOOKS, 2))
    up, turn = np.sqrt(g.random(LOOKS)), g.random(LOOKS) * 2 * np.pi
    side = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0))
    side = side / np.linalg.norm(side)
    out = np.sqrt(1 - up**2)[:, None] * (np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * np.cross(n, side))
    start = c + a[:, :1] * u + a[:, 1:] * v
    axis = int(np.argmax(np.abs(n)))
    return NAMES[axis, int(np.sign(n[axis]))], free(start, out + up[:, None] * n, corners), free(start, out - up[:, None] * n, corners)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--all', action='store_true')
    show = a.parse_args().all
    found, wrong = {}, 0
    with mp.Pool(4) as pool:
        for room, props in zip(ids := list(load()), pool.imap(props_of, ids, 1)):
            for name, what in props.items():
                found.setdefault(name, (*what, room))
    g = np.random.default_rng(1)
    for name, (lamps, corners, room) in sorted(found.items()):
        for lamp in lamps:
            way, now, turned = shares(lamp, corners, g)
            bad = not lamp[3] and now < 0.35 and turned > now + 0.1
            wrong += bad
            if show or bad:
                print(f'{name:28} in {room:20} shines {way:5}: {100 * now:3.0f}% gets out, turned round {100 * turned:3.0f}%{"  <- wrong way?" if bad else ""}')
    print(f'{len(found)} props with lamps, {wrong} of their lamps seem to be the wrong way round')
    sys.exit(1 if wrong else 0)


if __name__ == '__main__':
    main()
