"""Writes the crew for the game: every part people are put together from, at three levels of detail,
with the shapes that blend them, and the sheets that colour them.

    python art/people/build.py [--parts] [--sheets]        (both without arguments)

public/assets/crew/crew.bin is a pack (kit/export.py) with
    bones, joints       the skeleton; `jointMoves`: how each body shape moves the joints
    body, face, look    names of the shapes: build and age, features of the face, expressions
    parts               per part: 24 bytes a corner, triangles per level, and what each shape moves
    items               things people hold (items.py): the bone they hang on, and their colours; the first
                        is chosen by who holds it

A corner:  0 int16 x3 place (1/16384 m)   6 int8 x3 normal   9 uint8 material (parts.SKIN…)
          10 int16 x2 texture (1/16384)  14 uint8 x4 joints  18 uint8 x4 weights
          22 uint8 whose colour (parts.SLOTS)                23 uint8 how open it is to the light
"""
from __future__ import annotations

import os
import subprocess
import sys
import time

import meshoptimizer as mo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from kit.export import Pack  # noqa: E402
from kit.paths import PUBLIC  # noqa: E402
from people import gear, hair, items  # noqa: E402
from people.human import joints, order, rig  # noqa: E402
from people.lod import simplify  # noqa: E402
from people.parts import SLOTS, all_deltas, cloth, face_extras, head, skin  # noqa: E402
from people.pattern import WORK  # noqa: E402
from people.shapes import BODY, EXPRESSIONS, FACE, average_body, deltas  # noqa: E402
from people.wear import LAYERS  # noqa: E402

UNIT = 16384

CORNER = np.dtype([('p', '<i2', 3), ('n', 'i1', 3), ('m', 'u1'), ('uv', '<i2', 2), ('j', 'u1', 4), ('w', 'u1', 4), ('s', 'u1'), ('ao', 'u1')])


def trunk(c, panel):
    return panel < 2


def legs(c, panel):
    return (panel == 2) | (panel == 3)


def arms(c):
    """Bare arms from 3 to 5 cm up inside a short sleeve (pattern.py cuts it at 0.26, 1.24, and it hangs
    a little shorter) to the wrist. None farther up, where they would come through the shirt when they move."""
    x = np.abs(c[:, 0])
    return ((x - c[:, 1]) * 0.7071 > -0.693 - 0.085) & (c[:, 1] > 0.95)


def shins(c):
    """Bare legs from 5 to 10 cm up inside a pair of shorts."""
    return (c[:, 1] < 0.66) & (np.abs(c[:, 0]) < 0.32)


def feet_free(c):
    return c[:, 1] > 0.06


# Officers' bars, from the shoulder in: 1 is a full one. Everyone else: how many chevrons, and a chief's star.
BARS = {1: (1,), 2: (1, 0.45), 3: (1, 1), 4: (1, 1, 0.45, 1)}
BADGES = ((1, False), (2, False), (3, False), (2, True), (3, True))

# name: (how to make it, triangles at each level)
PARTS = {
    'head': (head, (6400, 2300, 620)),
    'face': (face_extras, (820, 260, 60)),
    'lashes': (hair.lashes, None),
    'hands': (lambda: skin('hands', [('hand-l', None), ('hand-r', None)]), (4200, 1300, 260)),
    'arms': (lambda: skin('arms', [('body', arms)]), (900, 420, 120)),
    'shins': (lambda: skin('shins', [('body', shins)]), (800, 360, 100)),
    'suit': (lambda: cloth('suit', 'suit', tucked=True), (9800, 3200, 850)),
    'suit-long': (lambda: cloth('suit-long', 'suit'), (9800, 3200, 850)),
    'jacket': (lambda: cloth('jacket', 'jacket'), (6200, 2100, 560)),
    'tee': (lambda: cloth('tee', 'tee'), (3600, 1300, 380)),
    'trousers': (lambda: cloth('trousers', 'suit', lambda c, p: legs(c, p) & (c[:, 1] < 0.985), 'legs', under=True), (4600, 1500, 420)),
    'trousers-tucked': (lambda: cloth('trousers-tucked', 'suit', lambda c, p: legs(c, p) & (c[:, 1] < 0.985), 'legs', tucked=True, under=True), (4600, 1500, 420)),
    'shorts': (lambda: cloth('shorts', 'shorts', slot='legs', under=True), (2200, 800, 260)),
    'boots': (gear.boots, (2200, 760, 200)),
    'shoes': (gear.shoes, (1800, 640, 180)),
    'stand-collar': (lambda: gear.stand_collar('suit'), (560, 280, 90)),
    'jacket-collar': (lambda: gear.stand_collar('jacket'), (560, 280, 90)),
    'shirt-collar': (lambda: gear.shirt_collar('suit'), (760, 380, 110)),
    'coat-collar': (lambda: gear.shirt_collar('jacket'), (760, 380, 110)),
    'rib-collar': (lambda: gear.rib_collar('tee'), (460, 240, 80)),
    'jacket-rib': (lambda: gear.rib_collar('jacket'), (460, 240, 80)),
    'belt': (gear.belt, (460, 240, 80)),
    # Marks of rank (content/crew/uniforms.yaml says whose), for each kind of top.
    **{f'{on}-bars-{n}': (lambda bars=bars, on=on: gear.boards(bars, on), (420, 160, 40)) for on in ('suit', 'jacket') for n, bars in BARS.items()},
    **{f'{on}-chevrons-{n}{"-star" * star}': (lambda n=n, star=star, on=on: gear.chevrons(n, star, on), None) for on in ('suit', 'jacket') for n, star in BADGES},
    'tags': (gear.tags, (384, 180, 0)),
    'vest': (gear.vest, (3000, 1000, 300)),
    'apron': (gear.apron, (700, 360, 110)),
    'cap': (gear.cap, (900, 420, 130)),
    'field-cap': (gear.field_cap, (800, 380, 120)),
    'beret': (gear.beret, (800, 380, 130)),
    'galley-cap': (gear.galley_cap, (420, 220, 90)),
    'glasses': (gear.glasses, (900, 300, 60)),
    'headset': (gear.headset, (900, 380, 90)),
}


def prepare(name):
    """One part, ready to write."""
    make, targets = PARTS[name] if name in PARTS else (None, None)
    part = make()
    return name, finish(part, targets)


def finish(part, targets):
    p, n = part.at(), part.normals()
    if targets is None:
        levels = part.levels or [part.t] * 3
    else:
        levels, t = [], part.t
        for k in targets:
            t = simplify(p, n, t, k) if k else t[:0]
            levels.append(t)
    # Only the corners any level still uses, in the order the first level meets them.
    idx = levels[0].reshape(-1).astype(np.uint32)
    vc = np.zeros_like(idx)
    if len(idx):
        mo.optimize_vertex_cache(vc, idx, len(idx), len(p))
    seen = np.concatenate([vc] + [x.reshape(-1) for x in levels[1:]]).astype(int)
    _, first = np.unique(seen, return_index=True)
    keep = seen[np.sort(first)]
    new = np.full(len(p), -1)
    new[keep] = np.arange(len(keep))
    out = [new[vc.astype(int)].astype(np.uint16)] + [new[x.reshape(-1)].astype(np.uint16) for x in levels[1:]]
    assert len(keep) < 65536, part.name
    v = np.zeros(len(keep), CORNER)
    v['p'] = np.round(p[keep] * UNIT)
    v['n'] = np.round(n[keep] * 127)
    v['m'] = part.mat[keep]
    v['uv'] = np.round(np.clip(part.uv[keep], -2, 1.9999) * UNIT)
    v['s'], v['ao'] = part.slot[keep], np.round(part.ao[keep] * 255)
    w = np.asarray(part.weights())[keep]
    top = np.argsort(-w, 1)[:, :4]
    ww = np.take_along_axis(w, top, 1)
    ww /= np.maximum(ww.sum(1, keepdims=True), 1e-9)
    q = np.floor(ww * 255).astype(int)
    q[:, 0] += 255 - q.sum(1)
    v['j'], v['w'] = np.where(q > 0, top, 0), q
    if hasattr(part, 'bone'):  # things people hold: they only go along with one bone
        return v, out, {}, part.colours, part.bone
    # What every shape does to it: left out where it does nothing.
    moves = {}
    on = part.on[keep]
    for kind in ('body', 'face', 'expression'):
        for s, d in deltas(kind).items():
            dp = on @ d
            if np.abs(dp).max() < 1.5e-4:
                continue
            dn = part.normal_change(s)[keep]
            hit = np.nonzero((np.abs(dp).max(1) > 4e-5) | (np.abs(dn).max(1) > 0.02))[0]
            if len(hit) > 0.7 * len(keep):
                hit = None
            sel = slice(None) if hit is None else hit
            moves[s] = (hit, np.round(dp[sel] * UNIT).astype('<i2'), np.round(np.clip(dn[sel], -1.98, 1.98) * 64).astype('i1'))
    return v, out, moves


def write_parts():
    from multiprocessing import Pool

    t0 = time.time()
    k = Pack()
    skel = order()
    rest = joints(average_body())
    r = rig()
    parent = {n: (r[n].get('parent') or '') for n in skel} if isinstance(next(iter(r.values())), dict) else {}
    k.head['bones'] = [{'name': n, 'parent': skel.index(parent[n]) if parent.get(n) in skel else -1} for n in skel]
    k.head['joints'] = [[round(float(x), 5) for x in rest[n]] for n in skel]
    k.head['jointMoves'] = {}
    for s in BODY:
        j = joints(average_body() + deltas('body')[s])
        k.head['jointMoves'][s] = [[round(float(x), 5) for x in j[n] - rest[n]] for n in skel]
    k.head['body'], k.head['face'], k.head['look'] = list(BODY), list(FACE), list(EXPRESSIONS)
    k.head['slots'], k.head['wear'] = list(SLOTS), LAYERS
    k.head['parts'] = {}
    all_deltas()
    average_body()
    done = {}
    with Pool(4) as pool:
        for got in pool.imap_unordered(_work, list(PARTS) + [f'hair:{s}' for s in hair.STYLES] + [f'item:{s}' for s in [*items.ITEMS, 'blanket-1', 'blanket-2', 'blanket-3']]):
            done.update(got)
    total = 0
    k.head['items'] = {}
    for name in sorted(done):
        v, idx, moves, *thing = done[name]
        if thing:
            colours, bone = thing
            k.head['items'][name.removeprefix('item-')] = {'bone': skel.index(bone), 'colours': [list(c) for c in colours]}
        a0 = k.at
        ref = {'nv': len(v), 'v': k.raw(mo.encode_vertex_buffer(v, len(v), CORNER.itemsize)), 'levels': []}
        for i in idx:
            j = i.astype(np.uint32)
            ref['levels'].append([k.raw(mo.encode_index_buffer(j, len(j), len(v))) if len(j) else -1, len(j)])
        ref['moves'] = {}
        for s, (hit, dp, dn) in moves.items():
            ref['moves'][s] = [-1 if hit is None else k.array(hit.astype('<u2')), k.array(_planes(dp)), k.array(_planes(dn)), len(dp)]
        k.head['parts'][name] = ref
        total += len(v)
        print(f'{name:18s} {len(v):6d} corners  {" ".join(str(n // 3) for _, n in ref["levels"]):>16s} triangles  {len(moves):3d} shapes  {(k.at - a0) / 1024:7.0f} KB')
    size = k.write(f'{PUBLIC}/crew/crew.bin')
    print(f'crew.bin: {size / 1e6:.2f} MB, {time.time() - t0:.0f} s')


def _planes(a):
    """Columns one after another, each as steps from the one before: packs far better."""
    a = np.concatenate([a[:1], np.diff(a.astype(np.int32), axis=0).astype(a.dtype)]) if len(a) else a
    return np.ascontiguousarray(a.T)


def _work(name):
    if name.startswith('item:'):
        n = name[5:]
        return {f'item-{n}': finish(items.blanket(int(n[-1])) if n.startswith('blanket') else items.item(n), None)}
    if not name.startswith('hair:'):
        n, d = prepare(name)
        return {n: d}
    style = name[5:]
    a, b = hair.STYLES[style]()
    out = {f'hair-{style}': finish(a, None)}
    if b is not None:
        out[f'hair-{style}-top'] = finish(b, None)
    return out


def write_sheets():
    """Packs the painted sheets: clothes as two stacks of pictures, skin and hair as one each."""
    basisu = os.environ.get('BASISU', '/home/user/binomialllc/basis_universal/bin/basisu')
    s, out = f'{WORK}/people/sheets', f'{PUBLIC}/crew'
    os.makedirs(out, exist_ok=True)
    fine = ['-uastc', '-uastc_level', '2', '-uastc_rdo_l', '1.5', '-linear', '-mip_linear']
    small = ['-q', '200', '-linear', '-mip_linear']
    jobs = {
        'wear_n': (fine, [f'{n}_n' for n in LAYERS]),
        'wear_m': ([*fine[:4], '3', '-linear', '-mip_linear'], [f'{n}_m' for n in LAYERS]),
        'skin': (['-q', '235', '-linear', '-mip_linear'], ['skin_a', 'skin_b']),
        'skin_n': (fine, ['skin_n']),
        'hair': (small, ['hair']),
    }
    run = []
    for name, (opts, files) in jobs.items():
        args = [basisu, '-ktx2', *(['-tex_type', '2darray'] if len(files) > 1 else []), '-mipmap', *opts, '-output_file', f'{out}/{name}.ktx2']
        for f in files:
            args += ['-file', f'{s}/{f}.png']
        run.append((name, subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
    for name, p in run:
        text, _ = p.communicate()
        ok = p.returncode == 0
        print(name, f'{os.path.getsize(f"{out}/{name}.ktx2") / 1e6:.2f} MB' if ok else text[-1500:])


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--sheets' in a or not a:
        write_sheets()
    if '--parts' in a or not a:
        write_parts()
