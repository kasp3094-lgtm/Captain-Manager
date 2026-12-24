"""Finds furniture that stands in a wall, hangs through the ceiling or sinks into the floor, and lamps
that shine from outside their room (which then only seems a little dark).

    python art/tools/outside.py [room ids]
"""
import multiprocessing as mp
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import load, quiet  # noqa: E402

# How far a thing may reach into a wall, in metres: leaves and coats touch it.
SLACK = 0.07
# These are made to go up through the ceiling.
THROUGH = ('hood', 'breakers')


def outside(room_id):
    """What sticks out of one room: lines of text, worst first."""
    room = quiet(load()[room_id])
    lo, hi = np.array([room.x0, -room.y1, room.z0]), np.array([room.x1, -room.y0, room.z0 + room.h])
    out = []
    for q in room.placed:
        name = q.prop.name.split('~')[0]
        if name.startswith(f'{room_id}.') or name in THROUGH:  # doors and windows belong in the walls
            continue
        p = q.prop.mesh.p @ q.m[:3, :3].T + q.m[:3, 3]
        a, b = p.min(0), p.max(0)
        x, y, z = (a + b) / 2
        ways = {'forward wall': lo[0] - a[0], 'aft wall': b[0] - hi[0], 'port wall': lo[1] - a[1], 'starboard wall': b[1] - hi[1], 'floor': lo[2] - a[2], 'ceiling': b[2] - hi[2]}
        out += [(d, f'{name} at {x:.2f}, {-y:.2f}: {100 * d:.0f} cm into the {way}') for way, d in ways.items() if d > SLACK]
    for lamp in room.lamps:
        if (lamp.c < lo - 0.05).any() or (lamp.c > hi + 0.05).any():
            x, y, z = lamp.c
            out.append((9, f'a lamp at {x:.2f}, {-y:.2f}, {z - room.z0:.2f} m up, in a room {room.h:.2f} m high'))
    return [text for _, text in sorted(out, reverse=True)]


def main():
    ids, wrong = sys.argv[1:] or list(load()), 0
    with mp.Pool(4) as pool:
        for room_id, found in zip(ids, pool.imap(outside, ids, 1)):
            for text in found:
                print(f'{room_id:20} {text}')
            wrong += len(found)
    print(f'{len(ids)} rooms, {wrong} things stick out')
    sys.exit(1 if wrong else 0)


if __name__ == '__main__':
    main()
