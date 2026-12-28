"""Where the hands of people go: for every place someone sits, stands or works, how far in front of them
the desk, counter or rail begins and how high it is, or how far away the panel on the wall is; and whether
the table in front of a seat is clear, so that a tray can stand there. Measured on the finished room, so it
is right however things are arranged. The game puts people's hands there (src/render/crew/holds.ts).

    python art/kit/spots.py [room ids]      measures again and updates the built rooms
"""
from __future__ import annotations

import json
import os
import struct
import sys

import numpy as np

AHEAD = np.arange(0.06, 0.92, 0.02)
ACROSS = np.array([-0.17, -0.06, 0.06, 0.17])
# What to look for from each pose: lowest and highest desk, and how far up the eyes' side starts.
LOOK = {'sit': (0.55, 0.95, 1.05), 'type': (0.50, 1.05, 1.12), 'relax': None, 'lie': None, 'run': None, 'cycle': (0.85, 1.35, 1.4), 'stretch': None}
STANDING = (0.70, 1.30, 1.42)
# Where a mess tray stands, from the edge of the table: ahead and to both sides, without its round corners
# (art/people/items.py; the game puts it there in src/render/crew/person.ts).
TRAY = [(f, s) for f in np.linspace(0.045, 0.295, 10) for s in np.linspace(-0.172, 0.172, 10) if abs(f - 0.17) < 0.12 or abs(s) < 0.16]


def triangles(room) -> np.ndarray:
    """Every triangle of a room in ship space: (n, 3, 3)."""
    out = []
    for q in room.placed:
        if q.tag == 'ghost':
            continue
        p = q.prop.mesh.p @ q.m[:3, :3].T + q.m[:3, 3]
        out.append(p[q.prop.mesh.t])
    for f in room.flats:
        out.append(f.mesh.p[f.mesh.t])
    return np.concatenate(out).astype(np.float32) if out else np.zeros((0, 3, 3), np.float32)


def pierce(T, a, b, along, points, start):
    """First hit of rays that run down axis `along` from `start` through points on axes a, b: distances (inf: none)."""
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    d = (B[:, a] - A[:, a]) * (C[:, b] - A[:, b]) - (B[:, b] - A[:, b]) * (C[:, a] - A[:, a])
    ok = np.abs(d) > 1e-9
    A, B, C, d = A[ok], B[ok], C[ok], d[ok]
    out = np.full(len(points), np.inf)
    for i, (u, v) in enumerate(points):
        w1 = ((u - A[:, a]) * (C[:, b] - A[:, b]) - (v - A[:, b]) * (C[:, a] - A[:, a])) / d
        w2 = ((B[:, a] - A[:, a]) * (v - A[:, b]) - (B[:, b] - A[:, b]) * (u - A[:, a])) / d
        hit = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1)
        if hit.any():
            far = start - (A[hit, along] + w1[hit] * (B[hit, along] - A[hit, along]) + w2[hit] * (C[hit, along] - A[hit, along]))
            far = far[far > 0]
            if len(far):
                out[i] = far.min()
    return out


def measure(uses, tris, z0):
    """Adds `desk` [edge, height] and `wall` (distance) to the uses that have one, and `clear` to seats
    with room for a tray on the table."""
    if not len(tris):
        return uses
    middle = tris.mean(1)
    size = np.abs(tris - middle[:, None]).max((1, 2))
    for u in uses:
        u.pop('desk', None), u.pop('wall', None), u.pop('clear', None)
        look = LOOK.get(u['pose'], STANDING)
        if look is None:
            continue
        low, high, top = look
        yaw = np.radians(u['yaw'])
        at = np.array([u['x'], -u['y'], z0 + (u['z'] if u['pose'] in ('run', 'cycle') else u['z'])])
        fwd, left = np.array([np.sin(yaw), np.cos(yaw), 0]), np.array([-np.cos(yaw), np.sin(yaw), 0])
        near = np.linalg.norm(middle[:, :2] - at[:2] - fwd[:2] * 0.45, axis=1) < 0.75 + size
        near &= (tris[:, :, 2].max(1) > at[2] + 0.4) & (tris[:, :, 2].min(1) < at[2] + 2.0)
        T = tris[near] - at
        if not len(T):
            continue
        T = np.stack([T @ fwd, T @ left, T[..., 2]], -1)  # ahead, left, up
        pts = [(f, s) for f in AHEAD for s in ACROSS]
        h = top - pierce(T, 0, 1, 2, pts, top).reshape(len(AHEAD), len(ACROSS))
        # The first line across where most of it is as high as a desk.
        solid = ((h > low) & (h < high)).sum(1) >= 3
        if solid.any():
            i = int(np.argmax(solid))
            if AHEAD[i] < 0.80:
                area = h[i + 1 : i + 9]
                area = area[(area > low) & (area < high)]
                if len(area) > 6:
                    u['desk'] = [round(float(AHEAD[i]) - 0.01, 3), round(float(np.median(area)), 3)]
        if u['pose'] == 'sit' and 'desk' in u:
            edge, table = u['desk']
            at = top - pierce(T, 0, 1, 2, [(edge + f, s) for f, s in TRAY], top)
            if (np.abs(at - table) > 0.003).sum() <= 1:  # not even papers
                u['clear'] = 1
        if u['pose'] in ('work', 'stand', 'cook', 'lean'):
            # Straight ahead at chest height: turn the axes so the rays run forward.
            F = T * [-1, 1, 1]
            far = pierce(F, 1, 2, 0, [(s, z) for s in (-0.12, 0.12) for z in (1.12, 1.3)], 0.0)
            far = far[np.isfinite(far)]
            if len(far) >= 3 and np.median(far) < 1.0:
                u['wall'] = round(float(np.median(far)), 3)
    return uses


def patch(path, uses):
    """Puts measured uses into a built room file without building it again."""
    import gzip

    raw = gzip.decompress(open(path, 'rb').read()[4:])
    n = struct.unpack('<I', raw[:4])[0]
    head = json.loads(raw[4 : 4 + n])
    head['uses'] = uses
    text = json.dumps(head, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(b'CMPZ' + gzip.compress(struct.pack('<I', len(text)) + text + raw[4 + n :], 9, mtime=0))


def one(room_id):
    from tools.build import load, quiet

    from kit.paths import PUBLIC

    r = quiet(load()[room_id])
    uses = measure(r.uses, triangles(r), r.z0)
    path = f'{PUBLIC}/ship/rooms/{room_id}.bin'
    if os.path.exists(path):
        patch(path, uses)
    return room_id, uses


if __name__ == '__main__':
    import multiprocessing as mp

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from kit.spots import one as job
    from tools.build import load

    ids = sys.argv[1:] or list(load())
    with mp.Pool(int(os.environ.get('JOBS', 3))) as pool:
        for room_id, uses in pool.imap_unordered(job, ids, 1):
            d = [u for u in uses if 'desk' in u]
            print(f"{room_id}: {len(uses)} places, {len(d)} desks" + ''.join(f"  {u['pose']}@{u['prop'].split('~')[0]}{u.get('desk', '')}{'|' + str(u['wall']) if 'wall' in u else ''}" for u in uses if u['pose'] not in ('lie', 'relax', 'run', 'stretch')), flush=True)
