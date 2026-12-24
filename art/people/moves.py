"""The crew's movements for the game: pieces of the recordings (motion.py), turned to face forward,
put in place, made to repeat, and written to public/assets/crew/moves.bin.

    python art/people/moves.py [--sheet out.png] [names …]

A move belongs to a family (its name before the dash); the game picks among a family's moves, so
people don't all stand or walk alike. Kinds:
    stand   on the spot, feet around the origin
    sit     hips over the origin; `seat` is how high the hips were
    gait    one cycle of steps, walking on the spot; `travel` is how far a cycle goes
    talk    gestures: only the spine, arms and head count
Per frame: a turn per bone (x, y, z as int16; w is never negative) and where the hips are, relative to
the rest pose and in units of its hip height (int16 / 16384).
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from kit.export import Pack  # noqa: E402
from kit.paths import PUBLIC  # noqa: E402
from people.lying import poses  # noqa: E402
from people.motion import B, BONES, FINGERS, FPS, LEGS, REST, about, bvh, follow, local, reach, retarget, sheet, to_matrix, to_quat, turn, unit  # noqa: E402

# family: kind, pieces (recording, first frame, last frame). Standing and sitting pieces go round and
# round, so none may hold anything that is only done once, such as a bow or a reach for the floor.
MOVES = {
    'stand': ('stand', [('77_02', 5, 220), ('82_08', 5, 240), ('111_28', 0, 118), ('113_21', 25, 340), ('40_10', 102, 184), ('40_10', 562, 656), ('111_28', 268, 400), ('111_28', 400, 476), ('18_08', 60, 296)]),
    'sit': ('sit', [('86_15', 416, 650), ('86_15', 1260, 1440), ('14_31', 96, 200), ('14_32', 368, 472), ('13_04', 1028, 1132), ('13_04', 400, 504), ('13_05', 948, 1052), ('13_05', 156, 260), ('114_05', 192, 296), ('14_30', 460, 530), ('86_15', 688, 950), ('22_21', 30, 97), ('23_21', 40, 97)]),
    'walk': ('gait', [('07_01', 31, 63), ('08_02', 43, 74), ('35_28', 58, 92), ('16_15', 37, 72), ('35_30', 61, 99), ('113_25', 53, 91), ('104_02', 54, 91), ('91_29', 393, 430), ('16_47', 61, 94), ('38_01', 50, 82)]),
    'stroll': ('gait', [('08_04', 70, 109), ('120_20', 523, 573), ('07_04', 68, 111)]),
    'hurry': ('gait', [('07_11', 23, 55), ('08_10', 27, 56)]),
    'run': ('gait', [('35_18', 3, 26), ('16_36', 11, 35)]),
    'carry': ('gait', [('111_36', 260, 295)]),
    'talk': ('talk', [('80_14', 90, 200), ('80_14', 200, 330), ('40_11', 100, 176), ('19_08', 20, 160), ('19_08', 290, 360), ('111_25', 0, 72), ('80_48', 60, 160), ('18_08', 290, 360), ('18_08', 360, 420), ('40_10', 905, 985)]),
    'chat': ('talk', [('22_21', 0, 97), ('86_15', 790, 960), ('23_21', 0, 60), ('19_12', 120, 215)]),
    'wave': ('talk', [('111_37', 0, 80)]),
    'laugh': ('talk', [('79_70', 30, 110)]),
    'box': ('stand', [('14_01', 60, 420), ('13_17', 60, 330)]),
    'stretch': ('stand', [('111_32', 0, 150), ('42_01', 40, 180), ('86_04', 300, 560)]),
    'sweep': ('stand', [('13_23', 240, 420)]),
    'mop': ('stand', [('14_13', 150, 330)]),
}

# How far the head looks down on average (radians), and how much closer the arms hang than recorded:
# the recorded people wore markers on their hips.
LEVEL = {'stand': 0.05, 'sit': 0.09, 'gait': 0.07}
TUCK = {'stand': 0.07, 'gait': 0.08}

UPPER = [i for i, n in enumerate(BONES) if n.startswith(('spine', 'neck', 'head', 'clavicle', 'upperarm', 'lowerarm', 'hand'))]
WHOLE = sorted(UPPER + [B[n] for n in ('pelvis', 'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r')])
FEET = [B['foot_l'], B['foot_r']]


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def mix(qa, qb, w):
    """Between two sets of turns (quaternions); w is per frame."""
    s = np.where((qa * qb).sum(-1, keepdims=True) < 0, -1.0, 1.0)
    w = np.asarray(w)[:, None, None]
    return unit(qa * (1 - w) + qb * s * w)


def turned(G, hips, yaw):
    R = about(1, np.array(-yaw))
    G = R @ G
    G[:, 0] = np.eye(3)
    return G, hips @ R.T


def heading(G):
    f = (G[:, B['pelvis']] @ np.array([0, 0, 1.0])).mean(0)
    return np.arctan2(f[0], f[2])


def level(kind, G):
    """Takes out how the recorded head was tilted, keeping its movements: they were measured from a
    calibration pose in which few looked straight ahead."""
    f = G[:, B['head']] @ np.array([0, 0, 1.0])
    pitch = np.arcsin(np.clip(f[:, 1].mean(), -1, 1)) + LEVEL[kind]
    for bone, share in (('neck_01', 0.45), ('head', 1.0)):
        side = unit(np.cross([0, 1.0, 0], G[:, B[bone]] @ np.array([0, 0, 1.0])))
        G[:, B[bone]] = turn(side, np.full(len(G), pitch * share)) @ G[:, B[bone]]
    # The same for a head that hangs to one side.
    up, f = G[:, B['head']] @ np.array([0, 1.0, 0]), G[:, B['head']] @ np.array([0, 0, 1.0])
    ear = unit(np.cross([0, 1.0, 0], f))
    roll = 0.85 * np.arcsin(np.clip((up * ear).sum(1).mean(), -1, 1))
    for bone, share in (('neck_01', 0.45), ('head', 1.0)):
        ahead = unit(G[:, B[bone]] @ np.array([0, 0, 1.0]))
        G[:, B[bone]] = turn(ahead, np.full(len(G), roll * share)) @ G[:, B[bone]]
    return G


def tuck(kind, G):
    """Brings hanging arms in; raised arms stay as they are."""
    for s, k in (('l', 1.0), ('r', -1.0)):
        shoulder, arm = B[f'upperarm_{s}'], [i for i, n in enumerate(BONES) if n.endswith(f'_{s}') and n.split('_')[0] in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')]
        way = REST[B[f'lowerarm_{s}']] - REST[shoulder]
        d = unit(G[:, shoulder] @ way)
        hang = np.clip((-d[:, 1] - 0.75) / 0.2, 0, 1) * np.clip(d[:, 0] * k / 0.12, 0, 1)
        ahead = unit(G[:, B['pelvis']] @ np.array([0, 0, 1.0]))
        R = turn(ahead, -k * TUCK[kind] * hang)
        G[:, arm] = R[:, None] @ G[:, arm]
    return G


def take(kind, name, a, b, blend=None):
    """One piece of a recording, faced forward and in place, that ends where it begins."""
    last = len(bvh(name)[2]) - 1
    n = blend if blend is not None else (6 if kind == 'gait' else 0 if kind == 'talk' else 14)
    # A few frames before or after the piece, to fade its end into its beginning.
    after = b + n <= last
    a0, b0 = (a, b + n) if after else (max(0, a - n), b)
    n = min(n, a - a0) if not after else n
    G, hips = retarget(name, a0, b0)
    T = b - a
    if kind == 'gait':
        s = a - a0
        way = hips[min(s + T, len(hips) - 1)] - hips[s]
        G, hips = turned(G, hips, np.arctan2(way[0], way[2]))
        way = hips[min(s + T, len(hips) - 1)] - hips[s]
        travel = float(way[2]) * T / (min(s + T, len(hips) - 1) - s)
        P = follow(G, hips)
        k = (np.arange(len(hips)) - s)[:, None] / T
        shift = np.array([way[0], 0, travel]) * k + hips[s] * [1, 0, 1]
        hips = hips - shift
        feet = P[:, FEET] - shift[:, None]
    else:
        G, hips = turned(G, hips, heading(G))
        P = follow(G, hips)
        middle = P[:, B['pelvis']].mean(0) if kind == 'sit' else P[:, FEET].mean((0, 1))
        off = middle * [1, 0, 1]
        hips, feet, travel = hips - off, P[:, FEET] - off, 0.0
    if kind in LEVEL:
        G = level(kind, G)
    if kind in TUCK:
        G = tuck(kind, G)
    q = to_quat(G)
    if n:
        w = smooth((np.arange(n) + 0.5) / n)
        if after:
            head, tail = slice(0, n), slice(T, T + n)
            q[head], hips[head] = mix(q[tail], q[head], w), hips[tail] * (1 - w[:, None]) + hips[head] * w[:, None]
            feet[head] = feet[tail] * (1 - w[:, None, None]) + feet[head] * w[:, None, None]
            q, hips, feet = q[:T], hips[:T], feet[:T]
        else:
            head, tail = slice(0, n), slice(T, T + n)
            q[tail], hips[tail] = mix(q[tail], q[head], w), hips[tail] * (1 - w[:, None]) + hips[head] * w[:, None]
            feet[tail] = feet[tail] * (1 - w[:, None, None]) + feet[head] * w[:, None, None]
            q, hips, feet = q[n : T + n], hips[n : T + n], feet[n : T + n]
    if kind == 'gait':
        mid = hips.mean(0) * [1, 0, 1]
        hips, feet = hips - mid, feet - mid
    G = to_matrix(q)
    for i, s in enumerate('lr'):
        G = reach(G, hips, LEGS[s], feet[:, i])
    return G, hips, travel


def build(names=None):
    """Every move: name → (kind, G, hips, travel)."""
    out = {}
    for key, (G, hips) in poses().items():
        if not names or key in names or 'lie' in names:
            out[key] = ('lie', np.stack([G] * 4), np.stack([hips] * 4), 0.0)
    for family, (kind, pieces) in MOVES.items():
        for i, (name, a, b) in enumerate(pieces):
            key = f'{family}-{i + 1}'
            if names and key not in names and family not in names:
                continue
            out[key] = (kind, *take(kind, name, a, b))
    return out


def seam(G, hips):
    """How far joints jump where the move starts again, against their usual step."""
    P = follow(G, hips)[:, WHOLE]
    steps = np.linalg.norm(np.diff(P, axis=0), axis=-1).max(1)
    return float(np.linalg.norm(P[0] - P[-1], axis=-1).max()), float(np.percentile(steps, 95))


def pack(moves, path=f'{PUBLIC}/crew/moves.bin'):
    k = Pack()
    k.head['bones'] = {'whole': WHOLE, 'upper': UPPER}
    k.head['moves'] = {}
    for key, (kind, G, hips, travel) in moves.items():
        bones = UPPER if kind == 'talk' else WHOLE
        # Slow movements need fewer frames.
        every = 1 if kind == 'gait' else 2
        L = to_quat(local(G))[::every][:, bones]
        L = L * np.where(L[..., 3:] < 0, -1, 1)
        h = (hips[::every] - REST[B['pelvis']]) / REST[B['pelvis'], 1]
        # Step by step from frame to frame packs better.
        q = np.round(L[..., :3] * 32767).astype(np.int32)
        q = np.concatenate([q[:1], np.diff(q, axis=0)]).astype('<i2')
        p = np.round(h * 16384).astype(np.int32)
        p = np.concatenate([p[:1], np.diff(p, axis=0)]).astype('<i2')
        head = {'kind': kind, 'frames': len(L), 'fps': FPS / every, 'turns': k.array(np.ascontiguousarray(q.transpose(2, 1, 0))), 'hips': k.array(np.ascontiguousarray(p.T))}
        if travel:
            head['travel'] = round(travel / REST[B['pelvis'], 1], 4)
        if kind == 'sit':
            head['seat'] = round(float(hips[:, 1].mean() / REST[B['pelvis'], 1]) - 1, 4)
        k.head['moves'][key] = head
    size = k.write(path)
    frames = sum(m['frames'] for m in k.head['moves'].values())
    print(f'moves.bin: {len(moves)} moves, {frames} frames, {size / 1e6:.2f} MB')


if __name__ == '__main__':
    args = sys.argv[1:]
    out = args[args.index('--sheet') + 1] if '--sheet' in args else None
    names = {a for a in args if not a.startswith('--') and a != out}
    moves = build(names)
    for key, (kind, G, hips, travel) in moves.items():
        jump, step = seam(G, hips)
        note = '' if kind == 'talk' or jump < max(2.5 * step, 0.02) else '   <- jumps'
        print(f'{key:12s} {kind:6s} {len(G) / FPS:5.1f} s  hips {hips[:, 1].mean():.2f}  seam {jump * 100:4.1f} cm, step {step * 100:4.1f} cm' + (f'  {travel / len(G) * FPS:.2f} m/s' if travel else '') + note)
    if not names:
        pack(moves)
    if out:
        sheet(out, [((G, hips), key) for key, (kind, G, hips, travel) in moves.items()])
