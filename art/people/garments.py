"""Clothes: cut from the pattern (pattern.py), given room to move, and dropped onto the average body
with Blender's cloth simulation, which makes the folds.

    python art/people/garments.py [suit jacket tee shorts]     simulates and keeps the results

Each result (artifacts/art/people/<name>.npz) holds the garment before and after, on the pattern
subdivided twice. people/build.py turns that into a light mesh with the folds in a normal map.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from people.pattern import WORK, average, cut, pattern, places, quad_normals, relax, ring, side_of_ring, subdivide  # noqa: E402

# How much air there is between body and cloth, in metres: down the trunk (by height), down the
# sleeve and down the leg (by metres from shoulder and hip). `long` is extra length along trunk,
# sleeve and leg, which is what crumples into folds. `hold` lists the ends that stay put.
GARMENTS = {
    'suit': dict(
        parts=('trunk', 'sleeves', 'legs'),
        trunk=((0.80, 0.88, 0.95, 0.985, 1.02, 1.08, 1.2, 1.30, 1.36, 1.42), (0.021, 0.019, 0.012, 0.006, 0.011, 0.017, 0.014, 0.009, 0.006, 0.006)),
        sleeve=((0, 0.08, 0.24, 0.40, 0.455, 0.481), (0.008, 0.012, 0.016, 0.017, 0.011, 0.007)),
        leg=((0, 0.15, 0.4, 0.6, 0.74, 0.80), (0.018, 0.024, 0.026, 0.028, 0.027, 0.026)),
        long=(1.05, 1.15, 1.085), around=1.035, bend=0.2, hold=('neck', 'waist', 'cuff', 'ankle'),
    ),
    'jacket': dict(
        parts=('trunk', 'sleeves', 'hips'),
        trunk=((0.80, 0.86, 0.95, 0.985, 1.08, 1.2, 1.30, 1.36, 1.42), (0.027, 0.025, 0.020, 0.019, 0.019, 0.016, 0.012, 0.009, 0.009)),
        sleeve=((0, 0.08, 0.24, 0.40, 0.481), (0.011, 0.014, 0.018, 0.018, 0.014)),
        leg=((0, 0.2), (0.030, 0.030)),
        long=(1.025, 1.085, 1.0), around=1.018, bend=0.9, hold=('neck',),
    ),
    'tee': dict(
        parts=('trunk', 'short sleeves', 'hips'),
        trunk=((0.80, 0.86, 0.985, 1.08, 1.2, 1.30, 1.36, 1.42), (0.023, 0.021, 0.021, 0.018, 0.012, 0.008, 0.005, 0.005)),
        sleeve=((0, 0.08, 0.17), (0.010, 0.015, 0.019)),
        leg=((0, 0.2), (0.026, 0.026)),
        long=(1.045, 1.03, 1.0), around=1.035, bend=0.08, hold=('neck',),
    ),
    'shorts': dict(
        parts=('hips', 'short legs'),
        trunk=((0.80, 0.88, 0.95, 0.985, 1.02), (0.024, 0.020, 0.010, 0.006, 0.006)),
        sleeve=((0, 0.5), (0.02, 0.02)),
        leg=((0, 0.1, 0.3), (0.022, 0.034, 0.044)),
        long=(1.0, 1.0, 1.02), around=1.03, bend=0.14, hold=('waist',),
    ),
}


HEM = 0.862  # how high a shirt or jacket ends, on the average body


def pieces(parts) -> np.ndarray:
    """Which of the pattern's quads a garment has."""
    v, (_, q) = average(), pattern()
    keep = np.zeros(len(q), bool)
    neck = cut('neck')
    trunk = side_of_ring([neck, cut('waist'), *_holes()], (0, 1.2, 0.1))
    if 'trunk' in parts:
        keep |= trunk
    low = side_of_ring([cut('waist')], (0, 0.9, 0.12))
    if 'legs' in parts or 'short legs' in parts:
        n = 'ankle' if 'legs' in parts else 'shorts'
        keep |= side_of_ring([cut('waist'), cut(n, 1), cut(n, -1)], (0, 0.93, 0.12))
    elif 'hips' in parts:
        keep |= low & side_of_ring([cut('hip')], (0, 0.93, 0.12))
    for k in (1, -1):
        if 'sleeves' in parts:
            keep |= side_of_ring([_holes()[(1 - k) // 2]], (k * 0.33, 1.14, 0.02))
        if 'short sleeves' in parts:
            keep |= side_of_ring([_holes()[(1 - k) // 2], cut('short sleeve', k)], (k * 0.205, 1.30, 0.02))
    return np.nonzero(keep)[0]


def _holes():
    from people.pattern import armhole

    return [armhole(1), armhole(-1)]


def free_space():
    """How far each corner can move out before it meets the body again (between the legs, armpits)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    v, (_, q) = average(), pattern()
    n = quad_normals(v, q)
    t = BVHTree.FromPolygons(v.tolist(), q.tolist())
    out = np.full(len(v), 1.0)
    for i in range(len(v)):
        h = t.ray_cast(Vector(v[i] + n[i] * 0.002), Vector(n[i]))
        if h[0] is not None:
            out[i] = h[3]
    return out


def loose(g) -> np.ndarray:
    """The garment's corners before it is dropped: the body, moved out by the room it is given."""
    v, (_, q) = average(), pattern()
    n = quad_normals(v, q)
    arm, leg, _ = places()
    c = np.interp(v[:, 1], *g['trunk'])
    # Blend from trunk to leg over the hips, and from trunk to sleeve over the shoulder.
    f = np.clip((0.90 - v[:, 1]) / 0.10, 0, 1) * np.isfinite(leg)
    c = c * (1 - f) + np.interp(np.nan_to_num(leg), *g['leg']) * f
    f = np.clip((np.nan_to_num(arm, nan=-1) + 0.01) / 0.05, 0, 1) * np.isfinite(arm)
    c = c * (1 - f) + np.interp(np.nan_to_num(arm), *g['sleeve']) * f
    c = np.minimum(c, free_space() * 0.36)
    c = relax(c, q, len(v), 5)
    out = v + n * c[:, None]
    out = 0.45 * out + 0.55 * relax(out, q, len(v), 3)
    if 'hips' in g['parts'] and 'trunk' in g['parts']:  # a level hem
        r = np.array(cut('hip'))
        a = np.arctan2(v[:, 0], v[:, 2])
        k = np.argsort(a[r])
        dip = np.interp(a, a[r][k], out[r][k, 1], period=2 * np.pi)
        out[:, 1] += (HEM - dip) * np.clip((0.985 - v[:, 1]) / 0.10, 0, 1)
        # Behind, it hangs straight across instead of following the body in at the middle.
        back = (v[:, 1] > 0.86) & (v[:, 1] < 0.985) & (v[:, 2] < 0) & (np.abs(v[:, 0]) < 0.056)
        side = back & (np.abs(v[:, 0]) > 0.040)
        k = np.nonzero(side)[0][np.argsort(out[side, 1])]
        out[back, 2] = np.minimum(out[back, 2], np.interp(out[back, 1], out[k, 1], out[k, 2]))
        apart = np.interp(np.abs(v[back, 0]), [0, 0.003, 0.014, 0.030], [0, 0.011, 0.015, 0.028])
        out[back, 0] = np.sign(v[back, 0].round(4)) * np.maximum(np.abs(out[back, 0]), apart)
    return out


def stretched(x, g):
    """The same garment with its extra length: what the cloth would be if nothing held it."""
    v = average()
    arm, leg, side = places()
    trunk, sleeve, legs = g['long']
    w = x.copy()
    y = x[:, 1]
    w[:, 1] = np.where(y > 0.985, 0.985 + (y - 0.985) * trunk, 0.985 - (0.985 - y) * (legs if 'legs' in g['parts'] or 'short legs' in g['parts'] else trunk))
    w[:, [0, 2]] *= g['around']
    # Along each sleeve, from the armhole.
    for k in (1, -1):
        s = np.isfinite(arm) & (side == k)
        o = np.array([k * 0.19, 1.31, 0.0])
        d = np.array([k * 0.62, -0.68, 0.32])
        d /= np.linalg.norm(d)
        t = np.clip((x[s] - o) @ d, 0, None)
        w[s] += d * (t * (sleeve - 1))[:, None]
    return w


def rings(q) -> list[np.ndarray]:
    """The open ends of a garment: the corners along each, in order."""
    e = np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)])
    _, inv, n = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True)
    after = {int(a): int(b) for a, b in e[n[inv.reshape(-1)] == 1]}
    out = []
    while after:
        first, at = after.popitem()
        ring = [first]
        while at != first:
            ring.append(at)
            at = after.pop(at)
        out.append(np.array(ring))
    return out


def ironed(x, y, q, times=10):
    """Folds only a cell or two of the mesh wide are the simulation's own, not the cloth's: this
    takes them out and leaves the wider ones as they are (Taubin's smoothing, of what moved)."""
    d = y - x
    held = np.abs(d).max(1) < 1e-5
    for _ in range(times):
        d = relax(relax(d, q, len(x), 1, 0.5, rim=True), q, len(x), 1, -0.53, rim=True)
        d[held] = 0
    return x + d


def pressed(x, y, q, width=0.05):
    """A hem is sewn double, which keeps it from crumpling: towards the ends that hang free, the
    dropped cloth `y` goes over into the shape it had before (`x`), moved by about as much."""
    from scipy.spatial import cKDTree

    free = [r for r in rings(q) if np.abs(y[r] - x[r]).max() > 1e-4]
    if not free:
        return y
    d, _ = cKDTree(x[np.concatenate(free)]).query(x)
    w = np.clip(1 - d / width, 0, 1)
    w = (w * w * (3 - 2 * w))[:, None]
    return y * (1 - w) + (x + relax(y - x, q, len(x), 60, rim=True)) * w


def to_blender(v):
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)


def from_blender(v):
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)


def drape(name, frames=42):
    import bpy

    g = GARMENTS[name]
    v, (_, q) = average(), pattern()
    n = quad_normals(v, q)
    which = pieces(g['parts'])
    used = np.unique(q[which])
    m = np.full(len(v), -1)
    m[used] = np.arange(len(used))
    q0 = m[q[which]]
    x0 = loose(g)
    rest0 = stretched(x0, g)
    s1, q1 = subdivide(q0, len(used))
    s2, q2 = subdivide(q1, s1.shape[0])
    s = s2 @ s1
    x, rest = s @ x0[used], s @ rest0[used]
    # What holds it.
    pin = np.zeros(len(v))
    if 'neck' in g['hold']:
        pin[cut('neck')] = 1
    if 'waist' in g['hold']:
        pin[cut('waist')] = 1
    if 'ankle' in g['hold']:
        for k in (1, -1):
            pin[cut('ankle', k)] = 1
    if 'cuff' in g['hold']:
        arm, _, _ = places()
        ends = np.unique(q[_open_ends()])
        pin[ends[np.isfinite(arm[ends])]] = 0
        from people.pattern import _links

        for e, f in _links()[0].items():
            if len(f) == 1:
                pin[[i for i in e if np.isfinite(arm[i])]] = 1
    pin = np.clip((s @ pin[used] - 0.35) / 0.4, 0, 1)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    def obj(nm, p, f):
        me = bpy.data.meshes.new(nm)
        me.from_pydata(to_blender(p).tolist(), [], np.asarray(f).tolist())
        me.update()
        o = bpy.data.objects.new(nm, me)
        sc.collection.objects.link(o)
        return o

    # A jacket or shirt goes over trousers: the hips below it are thicker.
    under = np.where(v[:, 1] < 0.99, 0.014, 0.003)[:, None] if name in ('jacket', 'tee') else 0
    body = obj('body', v + n * (under - 0.002), q)
    body.modifiers.new('c', 'COLLISION')
    body.collision.thickness_outer, body.collision.cloth_friction, body.collision.damping = 0.004, 12, 0.4
    o = obj(name, x, q2)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    o.shape_key_add(name='Basis')
    k = o.shape_key_add(name='rest')
    k.data.foreach_set('co', to_blender(rest).ravel())
    k.value = 0
    vg = o.vertex_groups.new(name='pin')
    for i in np.nonzero(pin > 0.01)[0]:
        vg.add([int(i)], float(pin[i]), 'REPLACE')
    c = o.modifiers.new('cloth', 'CLOTH')
    t = c.settings
    t.quality, t.mass, t.air_damping = 8, 0.25, 1.5
    t.tension_stiffness = t.compression_stiffness = 18
    t.shear_stiffness, t.bending_stiffness = 6, g['bend']
    t.tension_damping = t.compression_damping = 8
    t.shear_damping, t.bending_damping = 6, 0.6
    t.rest_shape_key = k
    if pin.any():
        t.vertex_group_mass, t.pin_stiffness = 'pin', 1
    c.collision_settings.collision_quality, c.collision_settings.distance_min = 3, 0.004
    c.collision_settings.use_self_collision = False
    c.point_cache.frame_start, c.point_cache.frame_end = 1, frames + 5
    sc.frame_end = frames + 5
    for f in range(1, frames + 1):
        sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    out = np.zeros(len(x) * 3)
    e.vertices.foreach_get('co', out)
    out = pressed(x, ironed(x, from_blender(out.reshape(-1, 3)), q2), q2)
    os.makedirs(f'{WORK}/people', exist_ok=True)
    np.savez(f'{WORK}/people/{name}.npz', which=which, used=used, before=x, after=out, quads=q2)
    print(f'{name}: {len(x)} corners, moved {np.abs(out - x).mean() * 1000:.0f} mm on average, {np.abs(out - x).max() * 1000:.0f} mm at most')


def _open_ends():
    from people.pattern import _links

    return [f[0] for e, f in _links()[0].items() if len(f) == 1]


if __name__ == '__main__':
    for nm in sys.argv[1:] or GARMENTS:
        drape(nm)
