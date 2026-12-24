"""Recorded movement on our skeleton. The recordings are Carnegie Mellon's motion capture library
(mocap.cs.cmu.edu), in B. Hahne's BVH conversion, whose first frame is a T-pose.

    python art/people/motion.py sheet out.png 16_15 13_08@300-900 …     strips of stick figures

A movement is (turns, hips) at 30 frames a second: per frame and bone a rotation relative to its
parent in upright axes (skeleton.json), and where the pelvis is. Feet stay where the recorded
feet were, scaled to our legs.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

import numpy as np

if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from people.human import joints, order, rig  # noqa: E402
from people.pattern import WORK  # noqa: E402
from people.shapes import average_body  # noqa: E402

REPO = os.environ.get('CMU', '/home/user/una-dinosauria/cmu-mocap')
FPS = 30
BONES = order()
B = {n: i for i, n in enumerate(BONES)}
_rig = rig()
PARENT = np.array([B.get(_rig[n].get('parent') or '', -1) for n in BONES])
_j = joints(average_body())
REST = np.array([_j[n] for n in BONES])


def unit(a):
    return a / np.maximum(1e-12, np.linalg.norm(a, axis=-1, keepdims=True))


# ---- Rotations -----------------------------------------------------------------------------------


def about(axis, a):
    """Rotation matrices about x, y or z (0, 1, 2), angles in radians."""
    c, s, o, i = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    rows = {0: [i, o, o, o, c, -s, o, s, c], 1: [c, o, s, o, i, o, -s, o, c], 2: [c, -s, o, s, c, o, o, o, i]}[axis]
    return np.stack(rows, -1).reshape(*np.shape(a), 3, 3)


def between(a, b):
    """The shortest rotation that takes direction a to direction b (any leading axes)."""
    a, b = np.broadcast_arrays(unit(np.asarray(a, float)), unit(np.asarray(b, float)))
    v = np.cross(a, b)
    c = (a * b).sum(-1)[..., None, None]
    K = np.zeros((*v.shape[:-1], 3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 2] = -v[..., 2], v[..., 1], -v[..., 0]
    K[..., 1, 0], K[..., 2, 0], K[..., 2, 1] = v[..., 2], -v[..., 1], v[..., 0]
    return np.eye(3) + K + K @ K / np.maximum(1e-9, 1 + c)


def frame(first, second):
    """Axes with the first along `first` and the second as near `second` as can be, as columns."""
    x = unit(np.asarray(first, float))
    z = unit(np.cross(x, second))
    return np.stack([x, np.cross(z, x), z], -1)


def to_quat(m):
    """x, y, z, w."""
    m = np.asarray(m)
    w = np.sqrt(np.maximum(0, 1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2])) / 2
    x = np.sqrt(np.maximum(0, 1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2])) / 2
    y = np.sqrt(np.maximum(0, 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2])) / 2
    z = np.sqrt(np.maximum(0, 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2])) / 2
    q = np.stack([x, y, z, w], -1)
    k = q.argmax(-1)
    s = np.ones_like(q)
    a, b, c = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    d, e, f = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    o = np.ones_like(a)
    table = [np.stack(t, -1) for t in ((o, d, e, a), (d, o, f, b), (e, f, o, c), (a, b, c, o))]
    for i in range(4):
        s = np.where((k == i)[..., None], table[i], s)
    return unit(q * np.where(s < 0, -1.0, 1.0))


def to_matrix(q):
    x, y, z, w = np.moveaxis(unit(np.asarray(q, float)), -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(*x.shape, 3, 3)


def twist_of(m, axis):
    """How far a rotation turns about an axis (radians), leaving the rest aside."""
    q = to_quat(m)
    d = (q[..., :3] * axis).sum(-1)
    a = 2 * np.arctan2(d, q[..., 3])
    return (a + np.pi) % (2 * np.pi) - np.pi


def turn(axis, a):
    """Rotation by `a` about a unit axis."""
    a = np.asarray(a, float)
    return to_matrix(np.concatenate([np.sin(a / 2)[..., None] * axis, np.cos(a / 2)[..., None]], -1))


# ---- The recordings ------------------------------------------------------------------------------


def bvh(name):
    """names, parents, global rotations (frames, joints, 3, 3) and places (frames, joints, 3), 30 a second.
    The first frame is the T-pose."""
    path = f'{WORK}/mocap/{name}.npz'
    if os.path.exists(path):
        d = np.load(path)
        return list(d['names']), d['parents'], d['G'], d['P']
    folder = int(name.split('_')[0])
    text = subprocess.run(['git', '-C', REPO, 'cat-file', '-p', f'HEAD:data/{folder:03d}/{name}.bvh'], capture_output=True, text=True, check=True).stdout
    head, data = text.split('MOTION')
    names, parents, offsets, chans, stack = [], [], [], [], []
    end = False
    for line in head.splitlines():
        w = line.split()
        if not w:
            continue
        if w[0] in ('ROOT', 'JOINT'):
            names.append(w[1]), parents.append(stack[-1] if stack else -1), stack.append(len(names) - 1)
        elif w[0] == 'End':
            stack.append(-2)
        elif w[0] == 'OFFSET' and stack[-1] >= 0:
            offsets.append([float(x) for x in w[1:4]])
        elif w[0] == 'CHANNELS':
            chans.append(w[2:])
        elif w[0] == '}':
            stack.pop()
    lines = data.strip().splitlines()
    step = float(re.search(r'([\d.]+)', lines[1].split(':')[1]).group(1))
    X = np.array([np.fromstring(x, sep=' ') for x in lines[2:]])
    first, rest = X[:1], X[1:]
    every = max(1, round(1 / FPS / step))
    J = len(names)
    G = P = None
    at = 0
    local, root = [], None
    for c in chans:
        m = None
        for k, ch in enumerate(c):
            if ch.endswith('rotation'):
                r = about('XYZ'.index(ch[0]), np.radians(X[:, at + k]))
                m = r if m is None else m @ r
        if len(c) == 6:
            root = X[:, at : at + 3]
        local.append(m)
        at += len(c)
    off = np.array(offsets)
    G, P = np.zeros((len(X), J, 3, 3)), np.zeros((len(X), J, 3))
    for j in range(J):
        p = parents[j]
        if p < 0:
            G[:, j], P[:, j] = local[j], root + off[j]
        else:
            G[:, j], P[:, j] = G[:, p] @ local[j], P[:, p] + (G[:, p] @ off[j])
    # Smooth a little, then thirty a second.
    q = to_quat(G[1:])
    for _ in range(2):
        q[1:-1] = unit(q[1:-1] * 2 + q[:-2] * np.sign((q[:-2] * q[1:-1]).sum(-1, keepdims=True)) + q[2:] * np.sign((q[2:] * q[1:-1]).sum(-1, keepdims=True)))
    G = np.concatenate([G[:1], to_matrix(q[::every])])
    P = np.concatenate([P[:1], P[1::every]])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path, names=np.array(names), parents=np.array(parents), G=G.astype(np.float32), P=P.astype(np.float32))
    return names, np.array(parents), G, P


# ---- Onto our skeleton ---------------------------------------------------------------------------

FROM = {
    'pelvis': 'Hips', 'spine_01': 'LowerBack', 'spine_02': 'Spine', 'spine_03': 'Spine1', 'neck_01': 'Neck1', 'head': 'Head',
    'clavicle_l': 'LeftShoulder', 'upperarm_l': 'LeftArm', 'lowerarm_l': 'LeftForeArm', 'hand_l': 'LeftHand',
    'clavicle_r': 'RightShoulder', 'upperarm_r': 'RightArm', 'lowerarm_r': 'RightForeArm', 'hand_r': 'RightHand',
    'thigh_l': 'LeftUpLeg', 'calf_l': 'LeftLeg', 'foot_l': 'LeftFoot', 'ball_l': 'LeftToeBase',
    'thigh_r': 'RightUpLeg', 'calf_r': 'RightLeg', 'foot_r': 'RightFoot', 'ball_r': 'RightToeBase',
}


def _tpose():
    """For every bone, the rotation that takes our rest shape to the recordings' T-pose."""
    out = np.tile(np.eye(3), (len(BONES), 1, 1))
    for s, k in (('l', 1.0), ('r', -1.0)):
        sh, el, wr = (REST[B[f'{n}_{s}']] for n in ('upperarm', 'lowerarm', 'hand'))
        mid, ind, pin = (REST[B[f'{n}_01_{s}']] for n in ('middle', 'index', 'pinky'))
        side, down = np.array([k, 0, 0]), np.array([0, -k, 0])
        hinge = np.cross(el - sh, wr - el)
        out[B[f'upperarm_{s}']] = frame(side, down) @ frame(el - sh, hinge).T
        out[B[f'lowerarm_{s}']] = frame(side, down) @ frame(wr - el, hinge).T
        out[B[f'hand_{s}']] = frame(side, [0, 0, 1]) @ frame(mid - wr, ind - pin).T
        hip, knee, ankle, ball = (REST[B[f'{n}_{s}']] for n in ('thigh', 'calf', 'foot', 'ball'))
        out[B[f'thigh_{s}']] = between(knee - hip, [0.0, -1, 0])
        out[B[f'calf_{s}']] = between(ankle - knee, [0.0, -1, 0])
    return out


TPOSE = _tpose()
FINGERS = [i for i, n in enumerate(BONES) if re.match(r'(index|middle|ring|pinky|thumb)_', n)]


def follow(G, hips):
    """Places of all joints from global rotations: (…, bones, 3)."""
    P = np.zeros((*G.shape[:-3], len(BONES), 3))
    for i, p in enumerate(PARENT):
        if p < 0:
            continue
        P[..., i, :] = hips if i == B['pelvis'] else P[..., p, :] + (G[..., p, :, :] @ (REST[i] - REST[p]))
    return P


def local(G):
    L = G.copy()
    for i, p in enumerate(PARENT):
        if p >= 0:
            L[..., i, :, :] = np.swapaxes(G[..., p, :, :], -1, -2) @ G[..., i, :, :]
    return L


def world(L):
    G = L.copy()
    for i, p in enumerate(PARENT):
        if p >= 0:
            G[..., i, :, :] = G[..., p, :, :] @ L[..., i, :, :]
    return G


def reach(G, hips, limb, target, pole=None):
    """Bends a leg or an arm (names of its three joints) so that its end is at `target`; the last bone keeps
    its own direction in space. Changes G."""
    a, b, c = (B[n] for n in limb)
    P = follow(G, hips)
    A, K, E = P[..., a, :], P[..., b, :], P[..., c, :]
    l1, l2 = np.linalg.norm(REST[b] - REST[a]), np.linalg.norm(REST[c] - REST[b])
    to = target - A
    d = np.linalg.norm(to, axis=-1, keepdims=True)
    way = to / np.maximum(d, 1e-9)
    d = np.clip(d, abs(l1 - l2) * 1.02 + 0.02, (l1 + l2) * 0.9992)
    out = (K - A) if pole is None else np.broadcast_to(pole, A.shape)
    out = out - (out * way).sum(-1, keepdims=True) * way
    weak = np.linalg.norm(out, axis=-1, keepdims=True) < 0.004
    hint = G[..., a, :, :] @ np.array([0, 0, 1.0])
    out = unit(np.where(weak, hint - (hint * way).sum(-1, keepdims=True) * way, out))
    ca = np.clip((l1**2 + d**2 - l2**2) / (2 * l1 * d), -1, 1)
    K2 = A + way * l1 * ca + out * l1 * np.sqrt(1 - ca**2)
    E2 = A + way * d
    G[..., a, :, :] = between(K - A, K2 - A) @ G[..., a, :, :]
    G[..., b, :, :] = between(E - K, E2 - K2) @ G[..., b, :, :]
    return G


LEGS = {s: (f'thigh_{s}', f'calf_{s}', f'foot_{s}') for s in 'lr'}
ARMS = {s: (f'upperarm_{s}', f'lowerarm_{s}', f'hand_{s}') for s in 'lr'}


def retarget(name, start=0, end=None):
    """One recording as global rotations and pelvis places of our skeleton."""
    names, parents, Gs, Ps = bvh(name)
    n = {x: i for i, x in enumerate(names)}
    T0 = Gs[0]
    f = slice(1 + start, None if end is None else 1 + end)
    Ps0, whole = Ps[0], Ps[1:]
    Gs, Ps = Gs[f].astype(float), Ps[f].astype(float)
    F = len(Gs)
    G = np.tile(np.eye(3), (F, len(BONES), 1, 1))
    for ours, theirs in FROM.items():
        G[:, B[ours]] = Gs[:, n[theirs]] @ T0[n[theirs]].T @ TPOSE[B[ours]]
    # Fingers go along with the hand.
    for i in FINGERS:
        G[:, i] = G[:, B['hand_' + BONES[i][-1]]]
    # The size of the recorded person's legs against ours.
    leg = lambda P, a, b, c: np.linalg.norm(P[b] - P[a]) + np.linalg.norm(P[c] - P[b])
    theirs = leg(Ps0, n['LeftUpLeg'], n['LeftLeg'], n['LeftFoot'])
    ours = leg(REST, B['thigh_l'], B['calf_l'], B['foot_l'])
    k = ours / theirs
    # The floor is where feet stand still: the calibration poses are too rough to tell.
    ankles = whole[:, [n['LeftFoot'], n['RightFoot']]] * k
    speed = np.linalg.norm(np.gradient(ankles, axis=0), axis=-1) * FPS
    heights = ankles[..., 1]
    still = heights[speed <= max(0.12, np.percentile(speed, 12))]
    floor = np.median(still[still < np.percentile(still, 50) + 0.03])
    sole = REST[B['foot_l'], 1]
    hips = (Ps[:, n['Hips']] - Ps0[n['Hips']]) * k + REST[B['pelvis']]
    thighs = (Ps[:, n['LeftUpLeg'], 1] + Ps[:, n['RightUpLeg'], 1]) / 2 * k
    hips[:, 1] = thighs - floor + sole + REST[B['pelvis'], 1] - REST[B['thigh_l'], 1]
    PT = follow(TPOSE[None], REST[None, B['pelvis']])[0]
    for s, foot in (('l', 'LeftFoot'), ('r', 'RightFoot')):
        goal = (Ps[:, n[foot]] - Ps0[n[foot]]) * k + PT[B[f'foot_{s}']]
        goal[:, 1] = np.maximum(Ps[:, n[foot], 1] * k - floor + sole, 0.05)
        G = reach(G, hips, LEGS[s], goal)
    for s in 'lr':
        G = share_twist(G, s)
    return G, hips


def share_twist(G, s, part=0.55):
    """Lets the forearm take part of the hand's turn, so the wrist doesn't wring."""
    lo, ha = B[f'lowerarm_{s}'], B[f'hand_{s}']
    axis = unit(REST[ha] - REST[lo])
    rel = np.swapaxes(G[:, lo], -1, -2) @ G[:, ha]
    a = twist_of(rel, axis)
    G[:, lo] = G[:, lo] @ turn(axis, a * part)
    return G


# ---- Looking at them -----------------------------------------------------------------------------

LINKS = [(i, p) for i, p in enumerate(PARENT) if p >= 0 and BONES[i] not in ('pelvis',) and not BONES[i].endswith(('_02_l', '_03_l', '_02_r', '_03_r')) and BONES[i][:4] not in ('ring', 'pink', 'inde')]


def sheet(out, clips, poses=16, size=(2000, 210), yaw=30.0):
    """Strips of stick figures, one row a clip, for choosing pieces of recordings."""
    from PIL import Image, ImageDraw

    W, H = size
    img = Image.new('RGB', (W, H * len(clips)), '#f4f1ea')
    d = ImageDraw.Draw(img)
    for r, clip in enumerate(clips):
        if isinstance(clip, tuple):
            ((G, hips), clip), a = clip, 0
        else:
            name, _, span = clip.partition('@')
            a, b = (int(x) for x in span.split('-')) if span else (0, None)
            G, hips = retarget(name, a, b)
        P = follow(G, hips)
        ks = np.linspace(0, len(G) - 1, poses).astype(int)
        ry = np.radians(yaw)
        for c, k in enumerate(ks):
            q = P[k] - [P[k, 1, 0], 0, P[k, 1, 2]]
            x, z = q[:, 0] * np.cos(ry) - q[:, 2] * np.sin(ry), q[:, 0] * np.sin(ry) + q[:, 2] * np.cos(ry)
            u = (c + 0.5) * W / poses - x * H * 0.52
            v = (r + 1) * H - 14 - q[:, 1] * H * 0.52
            for i, p in LINKS:
                side = BONES[i][-2:]
                col = '#c2563a' if side == '_l' else '#2d6d9e' if side == '_r' else '#333'
                d.line([u[p], v[p], u[i], v[i]], fill=col, width=3 if z[i] > 0 else 2)
            h = B['head']
            t = G[k, h] @ np.array([0, 0.09, 0.02])
            tx = t[0] * np.cos(ry) - t[2] * np.sin(ry)
            cx, cy = u[h] - tx * H * 0.52, v[h] - t[1] * H * 0.52
            d.ellipse([cx - 9, cy - 11, cx + 9, cy + 11], outline='#333', width=2)
            nose = G[k, h] @ np.array([0, 0.05, 0.16])
            nx = nose[0] * np.cos(ry) - nose[2] * np.sin(ry)
            d.line([cx, cy, u[h] - nx * H * 0.52, v[h] - nose[1] * H * 0.52], fill='#888', width=2)
            d.text((u.mean() - 14, (r + 1) * H - 12), str(a + k), fill='#777')
        d.text((4, r * H + 3), f'{clip}  {len(G)} frames, {len(G) / FPS:.1f} s', fill='#000')
        d.line([0, (r + 1) * H - 14, W, (r + 1) * H - 14], fill='#ddd')
    img.save(out)


if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        sheet(sys.argv[2], sys.argv[3:])
