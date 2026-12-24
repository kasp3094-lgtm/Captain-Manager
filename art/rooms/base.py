"""The shell of a room, straight from the deck plan: walls with doors and windows, ceiling with
its lights, and the deck. Dressing (furniture, clutter, signs) is added on top by rooms/deck*.py.

    r = plan('crew-mess')            # a Room with its shell not yet built
    shell(r, HAB, seed=4)            # walls, ceiling, floor, doors, windows, lamps
    r.put('mess_table', 33, 3.2)     # …and what's in it
"""
from __future__ import annotations

import math
import os
import sys
from functools import lru_cache

import numpy as np
import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from kit.graphics import decal  # noqa: E402
from kit.mesh import Mesh, box, cyl, extrude, pipe, plane, rrect, sheet, slab, sweep, torus  # noqa: E402
from kit.paths import CONTENT  # noqa: E402
from kit.scene import Flat, Room  # noqa: E402
from rooms.kit import DOOR_H, DOOR_W, WALL, Style, door_frame, door_light, frame_corners, hatch, panel, screw, vent  # noqa: E402

LOWEST = 4


@lru_cache
def ship():
    decks = {}
    for d in range(1, 5):
        decks[d] = yaml.safe_load(open(f'{CONTENT}/ship/deck{d}.yaml'))
    s = yaml.safe_load(open(f'{CONTENT}/ship/ship.yaml'))
    return s, decks


def deck_z(deck: int) -> float:
    return (LOWEST - deck) * ship()[0]['deckHeight']


def plan(room_id: str) -> Room:
    """A room of the ship, sized from the deck plan, walls not yet built."""
    _, decks = ship()
    for d, k in decks.items():
        for q in k['rooms']:
            if q['id'] == room_id:
                x, y, w, h = q['rect']
                r = Room(room_id, x + WALL, y + WALL, x + w - WALL, y + h - WALL, deck_z(d), q.get('height', 2.8), q['name'])
                r.deck, r.plan = d, q
                # Which walls face space: starboard side of starboard rooms, port side of port rooms.
                hull = k['hull']
                ys = [p[1] for p in hull]
                r.hull_side = 'stbd' if y < 3 else 'port' if y + h > max(ys) - 3 else None
                # A door listed on the room next door goes through this room's wall too.
                others = [d for o in k['rooms'] if o['id'] != room_id and o['type'] != 'passage' for d in o.get('doors', [])]
                through = [d for d in others if on_edge(q['rect'], d[0], d[1])]
                if through and q['type'] != 'passage':
                    r.plan = dict(q, doors=[*q.get('doors', []), *through])
                return r
    raise KeyError(room_id)


def on_edge(rect, px, py) -> bool:
    x, y, w, h = rect
    inside = x - 0.05 < px < x + w + 0.05 and y - 0.05 < py < y + h + 0.05
    return inside and min(abs(px - x), abs(px - x - w), abs(py - y), abs(py - y - h)) < 0.05


def side_of(r: Room, x, y):
    for s, d in (('stbd', abs(y - (r.y0 - WALL))), ('port', abs(y - (r.y1 + WALL))), ('fwd', abs(x - (r.x0 - WALL))), ('aft', abs(x - (r.x1 + WALL)))):
        if d < 0.05:
            return s
    raise ValueError(f'{r.id}: door at {x},{y} is not on a wall')


def wall_frame(r: Room, side):
    """A wall seen from inside: where its left end is, its length, which way the wall piece
    faces, and how to turn a plan position into metres from its left end."""
    if side == 'stbd':  # looking to starboard, the bow is on the left… x grows to the right
        return r.x0, r.y0, 'port', r.x1 - r.x0, lambda x, y: x - r.x0
    if side == 'port':
        return r.x1, r.y1, 'stbd', r.x1 - r.x0, lambda x, y: r.x1 - x
    if side == 'fwd':
        return r.x0, r.y1, 'aft', r.y1 - r.y0, lambda x, y: r.y1 - y
    return r.x1, r.y0, 'fwd', r.y1 - r.y0, lambda x, y: y - r.y0


def openings(r: Room, side):
    """Doors and windows on a wall: [(from, to, bottom, top, kind, middle)], metres from its left."""
    x0, y0, _, L, at = wall_frame(r, side)
    out = []
    up = getattr(r, 'door_z', 0.0)  # rooms that reach below the deck they are entered from
    for d in r.plan.get('doors', []):
        if side_of(r, d[0], d[1]) == side:
            w = d[2] if len(d) > 2 else DOOR_W
            c = at(d[0], d[1])
            out.append((c - w / 2 - 0.17, c + w / 2 + 0.17, up, up + DOOR_H + 0.14, 'open' if len(d) > 2 else 'door', c, w))
    if side == r.hull_side:
        for a, b in r.plan.get('windows', []):
            p, q = sorted((at(a, 0), at(b, 0)))
            out.append((p, q, 0.86, 2.18, 'window', (p + q) / 2, q - p))
    # Glass between two rooms, listed on one of them in the plan: [x, y, width].
    for q in ship()[1][r.deck]['rooms'] if hasattr(r, 'deck') else []:
        for px, py, w in q.get('panes', []):
            if on_side(r, side, px, py):
                c = at(px, py)
                out.append((c - w / 2, c + w / 2, 0.95, 2.35, 'pane', c, w, q['id'] == r.id))
    for o in getattr(r, 'holes', {}).get(side, []):
        out.append(o)
    return sorted(out)


def on_side(r: Room, side, x, y) -> bool:
    """Whether a plan point lies on one of the room's walls."""
    d = {'stbd': abs(y - (r.y0 - WALL)), 'port': abs(y - (r.y1 + WALL)), 'fwd': abs(x - (r.x0 - WALL)), 'aft': abs(x - (r.x1 + WALL))}[side]
    return d < 0.05 and r.x0 - 0.2 < x < r.x1 + 0.2 and r.y0 - 0.2 < y < r.y1 + 0.2


def spans(L, cuts):
    """The parts of 0..L not covered by the cuts."""
    out, x = [], 0.0
    for a, b in sorted(cuts):
        if a - x > 0.02:
            out.append((x, a))
        x = max(x, b)
    if L - x > 0.02:
        out.append((x, L))
    return out


def split_span(a, b, w):
    n = max(1, round((b - a) / w))
    return [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]


def wall(r: Room, side, style: Style, seed=0, pilasters=True, low_mat='paint', high_mat=None, strip=True) -> None:
    g = np.random.default_rng(seed)
    x, y, face, L, _ = wall_frame(r, side)
    H = r.h
    ops = openings(r, side)
    m = Mesh()
    gap = 0.006
    high_mat = high_mat or style.wall_mat
    top = H - 0.24
    # Backing, with holes where the openings are.
    for a, b in spans(L, [(o[0] + 0.03, o[1] - 0.03) for o in ops]):  # past the ends, so corners are shut
        m += slab(a - 0.045 * (a < 0.001), 0.036, 0, b + 0.045 * (b > L - 0.001), 0.045, H + 0.02, 0).mat('steel_dark').behind()
    for o in ops:
        if o[3] < H:
            m += slab(o[0] + 0.03, 0.036, o[3] - 0.03, o[1] - 0.03, 0.045, H + 0.02, 0).mat('steel_dark').behind()
        if o[2] > 0:
            m += slab(o[0] + 0.03, 0.036, 0, o[1] - 0.03, 0.045, o[2] + 0.03, 0).mat('steel_dark').behind()
        if o[4] in ('door', 'open'):
            m += frame_corners(o[0], o[1], o[3], style.high)
    # Pilasters at a steady pitch, clear of the openings.
    posts = []
    if pilasters:
        n = max(1, round(L / 2.4))
        for i in range(n + 1):
            p = min(max(L * i / n, 0.055), L - 0.055)
            if all(p < o[0] - 0.08 or p > o[1] + 0.08 for o in ops):
                posts.append(p)
        for p in posts:
            m += slab(p - 0.05, -0.055, 0, p + 0.05, 0.036, H, 0.007).mat('paint_worn', style.rib).worn(0.6)
            m += slab(p - 0.058, -0.063, 0, p + 0.058, 0.03, 0.10, 0.005).mat('steel_dark')
    cuts = [(p - 0.05, p + 0.05) for p in posts]
    doors = [(o[0], o[1]) for o in ops if o[2] <= 0.01]
    lowcut = doors + cuts
    full = [(o[0], o[1]) for o in ops]
    # Skirting, lower band, strake.
    wins = [(o[0] - 0.07, o[1] + 0.07) for o in ops if o[2] > 0]
    for a, b in spans(L, lowcut):
        m += slab(a, 0.016, 0, b, 0.04, 0.10, 0.004).mat('paint_worn', style.frame).worn(0.5)
        # Under a window the band is lower: cut it at the window's edges.
        marks = sorted({a, b, *[min(max(e, a), b) for w in wins for e in w]})
        for p, q, hi in [(p, q, 0.80 if any(w[0] < (e + f) / 2 < w[1] for w in wins) else 0.98) for e, f in zip(marks[:-1], marks[1:]) if f - e > 0.05 for p, q in split_span(e, f, 1.05)]:
            wide = q - p - gap
            k = g.random()
            if k < 0.10 and wide > 0.7 and hi > 0.9:
                m += panel(wide, hi - 0.11, style.low, 'paint_worn', screws=False).at(p + gap / 2, 0.014, 0.11)
                m += hatch(0.46, 0.56, style.low, style.accent).at((p + q) / 2 - 0.23, 0.012, 0.24)
            else:
                m += panel(wide, hi - 0.11, style.low, low_mat).at(p + gap / 2, 0.014, 0.11)
        for p, q in spans(b - a, [(w[0] - a, w[1] - a) for w in wins]):
            m += slab(a + p, -0.002, 0.985, a + q, 0.03, 1.03, 0.005).mat('steel_dark')
    # Upper band: one row of panels, or several in a room of two decks.
    rows = split_span(1.036, top, 1.9)
    for z0, z1 in rows:
        here = [(o[0], o[1]) for o in ops if o[2] < z1 and o[3] > z0]
        tall = z1 - z0 - (0.0 if z1 == top else 0.05)
        for a, b in spans(L, here + cuts):
            for p, q in split_span(a, b, 1.05):
                wide = q - p - gap
                k = g.random()
                m += panel(wide, tall, style.high, high_mat, screws=high_mat.startswith('paint')).at(p + gap / 2, 0.014, z0)
                if k < 0.12 and wide > 0.65:
                    m += vent(0.44, 0.22, style.high).at((p + q) / 2 - 0.22, 0.004, z1 - 0.34)
        if z1 != top:
            for a, b in spans(L, cuts + [(o[0], o[1]) for o in ops if o[2] < z1 and o[3] > z1 - 0.05]):
                m += slab(a, -0.004, z1 - 0.046, b, 0.03, z1 - 0.004, 0.005).mat('steel_dark')
        for o in ops:  # beside the row, above and below doors and windows
            if o[2] < z1 and o[3] > z0:
                if z1 - o[3] > 0.05:
                    m += panel(o[1] - o[0], z1 - o[3] - gap, style.high, high_mat, screws=False).at(o[0], 0.014, o[3] + gap)
                if o[2] - z0 > 0.25:
                    m += panel(o[1] - o[0], o[2] - z0 - gap, style.high, high_mat, screws=False).at(o[0], 0.014, z0)
    # A service duct along the top, with a soft strip of light over the wall.
    for a, b in spans(L, []):
        prof = [(-0.036, 0), (0.05, 0), (0.095, 0.05), (0.095, 0.235), (-0.036, 0.235)]
        k = max(1, int(L / 1.2))
        path = [(a + (b - a) * i / k, 0.0, top) for i in range(k + 1)]
        d = sweep(path, [(-p, q) for p, q in prof], caps=False, up=(0, 0, 1), angle=30)
        if d.p[:, 1].min() > -0.05:
            d.p[:, 1] *= -1
            d.n[:, 1] *= -1
            d.t = d.t[:, ::-1]
        m += d.mat('paint', style.rib)
        for i in range(1, k):
            xx = a + (b - a) * i / k
            m += slab(xx - 0.012, -0.099, top + 0.045, xx + 0.012, -0.05, top + 0.235, 0.002).mat('paint', style.rib)
    r.wall(m, x, y, face)
    # Door portals and window frames.
    for o in ops:
        c, w = o[5], o[6]
        if o[4] in ('door', 'open'):
            # Half of the wall is ours. Passages have no thickness of their own.
            f = door_frame(style, w, deep=WALL / 2 if by_passage(r, side) else WALL)
            if o[4] == 'door':
                f += door_light(style, w)
            r.wall(f.at(c, 0, o[2]), x, y, face)
        elif o[4] == 'window':
            window(r, side, style, o)
        elif o[4] == 'pane':
            window(r, side, style, o, deep=0.142, glass=o[7])


def by_passage(r: Room, side) -> bool:
    """Whether a wall runs along a passage (a stairwell's always does)."""
    if side not in ('stbd', 'port'):
        return False
    y = r.y0 - WALL if side == 'stbd' else r.y1 + WALL
    for q in ship()[1][r.deck]['rooms']:
        x0, y0, w, h = q['rect']
        if q['type'] == 'passage' and x0 < (r.x0 + r.x1) / 2 < x0 + w and min(abs(y - y0), abs(y - y0 - h)) < 0.05:
            return True
    return False


def window(r: Room, side, style: Style, o, deep=0.42, glass=True) -> None:
    """A wide armoured window in the hull: deep frame, mullions, glass, space outside. Between two
    rooms each side builds half of a shallower one, and one of them hangs the glass."""
    x, y, face, L, _ = wall_frame(r, side)
    a, b, z0, z1 = o[:4]
    w, h = b - a, z1 - z0
    m = Mesh()
    f = 0.09
    n = max(1, round(w / 1.6))
    # Splayed reveal: the wall opens into a slot.
    outer = rrect(w, h, 0.12, 4)
    inner = rrect(w - 0.16, h - 0.16, 0.10, 4)
    k = len(outer)
    lo, hi = np.array(outer), np.array(inner)
    p = np.concatenate([np.c_[lo[:, 0], np.full(k, 0.0), lo[:, 1]], np.c_[hi[:, 0], np.full(k, deep), hi[:, 1]]])
    t = []
    for i in range(k):
        j = (i + 1) % k
        t += [(i, k + j, j), (i, k + i, k + j)]
    s = Mesh(p, None, np.c_[np.arange(2 * k) * 0.08, p[:, 1]], np.array(t)).smooth(50)
    if (s.n[:, [0, 2]] * s.p[:, [0, 2]]).sum(1).mean() > 0:
        s.t = s.t[:, ::-1]
        s.n = -s.n
    m += s.mat('paint', style.rib)
    ring = extrude(rrect(w + 0.14, h + 0.14, 0.17, 5), 0.03, 0.008, [rrect(w - 0.01, h - 0.01, 0.115, 5)]).rx(90).at(0, 0.012, 0)
    m += ring.mat('paint_worn', style.frame).worn(0.7)
    for i in range(1, n):
        xx = -w / 2 + w * i / n
        m += slab(xx - 0.035, deep - min(0.12, deep * 0.6), -h / 2 + 0.06, xx + 0.035, deep + 0.02 * glass, h / 2 - 0.06, 0.012).mat('paint_worn', style.frame).worn(0.6)
    m += slab(-w / 2 + 0.04, 0.03, -h / 2 + 0.004, w / 2 - 0.04, deep, -h / 2 + 0.028, 0.004).mat('steel').worn(0.5)
    from kit.scene import matrix

    q = matrix(x, y, r.z0, face)
    m.at((a + b) / 2, 0, (z0 + z1) / 2)._rot(q[:3, :3]).at(*q[:3, 3])
    r.add(m, lit='atlas', density=22)
    if not glass:
        return
    g = sheet(w - 0.12, h - 0.12).mat('glass', '#dbe9ec').at((a + b) / 2, deep - 0.02, z0 + 0.06)
    r.loose.append(g._rot(q[:3, :3]).at(*q[:3, 3]))


def ceiling(r: Room, style: Style, seed=0, lights=None, strength=9.0, beams=True, night=0.06, pitch=2.4) -> None:
    """Panels between beams, with recessed lights. `lights`: [(x, y, along-x?, length)], or None
    for a sensible grid."""
    from rooms.kit import light_trough

    g = np.random.default_rng(seed + 5)
    W, D, z = r.x1 - r.x0, r.y1 - r.y0, r.z0 + r.h
    m = Mesh()
    nx = max(1, round(W / pitch))
    xs = [r.x0 + W * i / nx for i in range(nx + 1)]
    if lights is None:
        rows = [0.5] if D < 4 else [0.29, 0.71] if D < 9 else [0.2, 0.5, 0.8]
        lights = [((a + b) / 2, r.y0 + D * f, True, min(1.5, b - a - 0.5)) for a, b in zip(xs[:-1], xs[1:]) for f in rows]
    lw = 0.30
    r.dusk = style.night
    holes = []
    for x, y, along, l in lights:
        hx, hy = (l / 2, lw / 2) if along else (lw / 2, l / 2)
        holes.append((x - hx, y - hy, x + hx, y + hy))
    ny = max(1, round(D / 1.25))
    for a, b in zip(xs[:-1], xs[1:]):
        for j in range(ny):
            c, d = r.y0 + D * j / ny, r.y0 + D * (j + 1) / ny
            mat = 'perf' if g.random() < 0.6 else 'paint'
            for p0, q0, p1, q1 in subtract((a + 0.004, c + 0.004, b - 0.004, d - 0.004), holes):
                m += slab(p0, -q1, z, p1, -q0, z + 0.02, 0.003).mat(mat, style.ceiling)
    m += slab(r.x0 - 0.05, -r.y1 - 0.05, z + 0.03, r.x1 + 0.05, -r.y0 + 0.05, z + 0.04, 0).mat('steel_dark').behind()
    if beams:
        for x in xs[1:-1]:
            m += slab(x - 0.055, -r.y1, z - 0.10, x + 0.055, -r.y0, z + 0.02, 0.008).mat('paint_worn', style.rib).worn(0.5)
    for (x, y, along, l), (x0, y0, x1, y1) in zip(lights, holes):
        q = light_trough(0, 0, 0, l, lw, style)
        if not along:
            q.rz(90)
        m += q.at(x, -y, z)
        u, v = ((l / 2 - 0.03, 0, 0), (0, lw / 2 - 0.03, 0)) if along else ((lw / 2 - 0.03, 0, 0), (0, l / 2 - 0.03, 0))
        r.lamp((x, y, r.h - 0.006), u, v, style.light, strength)
        r.lamp((x, y, r.h - 0.006), u, v, style.night, strength * night, group=1)
    # Sprinklers, a speaker.
    for x in xs[:-1]:
        px, py = x + (xs[1] - xs[0]) * 0.5, r.y0 + D * 0.5
        if all(not (h[0] - 0.1 < px < h[2] + 0.1 and h[1] - 0.1 < py < h[3] + 0.1) for h in holes):
            m += cyl(0.035, 0.012, 14, 0.003).at(px, -py, z - 0.012).mat('paint', style.ceiling)
            m += cyl(0.009, 0.035, 8).at(px, -py, z - 0.045).mat('brass')
    r.flats.append(Flat(m, np.array([0, 0, z]), np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, -1.0]), 24))


def subtract(rect, holes):
    """A rectangle with rectangular holes cut out, as smaller rectangles."""
    parts = [rect]
    for hx0, hy0, hx1, hy1 in holes:
        out = []
        for x0, y0, x1, y1 in parts:
            if hx0 >= x1 or hx1 <= x0 or hy0 >= y1 or hy1 <= y0:
                out.append((x0, y0, x1, y1))
                continue
            if hy0 > y0:
                out.append((x0, y0, x1, hy0))
            if hy1 < y1:
                out.append((x0, hy1, x1, y1))
            a, b = max(y0, hy0), min(y1, hy1)
            if hx0 > x0:
                out.append((x0, a, hx0, b))
            if hx1 < x1:
                out.append((hx1, a, x1, b))
        parts = out
    return [p for p in parts if p[2] - p[0] > 0.01 and p[3] - p[1] > 0.01]


def floor(r: Room, style: Style, mat=None, tint=None, border='steel', holes=(), checks=None, size=0.6) -> None:
    """The deck. `checks` is a second colour for a chequered floor of `size` metre tiles."""
    z = r.z0
    m = Mesh()
    W, D = r.x1 - r.x0, r.y1 - r.y0
    b = 0.09
    i = b - 0.006  # a little way under the border
    parts = subtract((r.x0 + i, r.y0 + i, r.x1 - i, r.y1 - i), holes)
    for x0, y0, x1, y1 in parts:
        if checks:
            nx, ny = max(1, round((x1 - x0) / size)), max(1, round((y1 - y0) / size))
            g = np.random.default_rng(7)
            for i in range(nx):
                for j in range(ny):
                    a, c = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                    p = plane((x1 - x0) / nx, (y1 - y0) / ny).at(a + (x1 - x0) / nx / 2, -(c + (y1 - y0) / ny / 2), z)
                    # Each tile is cut from the middle of its own metre of sheet, clear of the seams.
                    w = max((x1 - x0) / nx, (y1 - y0) / ny)
                    p.uv = p.p[:, :2] - p.p[:, :2].min(0) + g.integers(0, 8, 2) + g.uniform(0.02, max(0.03, 0.98 - w), 2)
                    m += p.mat(mat or style.floor, checks if (i + j) % 2 else tint or style.floor_tint)
            continue
        nx, ny = max(1, int((x1 - x0) / 1.5)), max(1, int((y1 - y0) / 1.5))
        p = plane(x1 - x0, y1 - y0, nx, ny).at((x0 + x1) / 2, -(y0 + y1) / 2, z)
        # Measured from the room's middle: far from it, texture coordinates would run out.
        p.uv = p.p[:, :2] - np.round([(r.x0 + r.x1) / 2, -(r.y0 + r.y1) / 2])
        m += p.mat(mat or style.floor, tint or style.floor_tint)
    for x0, y0, x1, y1 in ((r.x0, r.y0, r.x1, r.y0 + b), (r.x0, r.y1 - b, r.x1, r.y1), (r.x0, r.y0 + b, r.x0 + b, r.y1 - b), (r.x1 - b, r.y0 + b, r.x1, r.y1 - b)):
        n = max(1, int(max(x1 - x0, y1 - y0) / 1.5))
        # The border runs on under the wall's foot, so no gap shows.
        x0, x1 = x0 - 0.045 * (x0 == r.x0), x1 + 0.045 * (x1 == r.x1)
        y0, y1 = y0 - 0.045 * (y0 == r.y0), y1 + 0.045 * (y1 == r.y1)
        q = plane(x1 - x0, y1 - y0, n if x1 - x0 > y1 - y0 else 1, n if y1 - y0 >= x1 - x0 else 1).at((x0 + x1) / 2, -(y0 + y1) / 2, z + 0.0015)
        m += q.mat(border)
    # The deck runs on through the doorways.
    z += getattr(r, 'door_z', 0.0)
    for d in r.plan.get('doors', []):
        w = d[2] if len(d) > 2 else DOOR_W
        s = side_of(r, d[0], d[1])
        if s in ('stbd', 'port'):
            y0, y1 = (d[1] - 0.02, r.y0 + 0.02) if s == 'stbd' else (r.y1 - 0.02, d[1] + 0.02)
            m += plane(w + 0.1, abs(y1 - y0)).at(d[0], -(y0 + y1) / 2, z + 0.0005).mat('steel_dark')
        else:
            x0, x1 = (d[0] - 0.02, r.x0 + 0.02) if s == 'fwd' else (r.x1 - 0.02, d[0] + 0.02)
            m += plane(abs(x1 - x0), w + 0.1).at((x0 + x1) / 2, -d[1], z + 0.0005).mat('steel_dark')
    r.flats.append(Flat(m, np.array([0, 0, r.z0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), 34))


def shell(r: Room, style: Style, seed=1, floor_mat=None, floor_tint=None, checks=None, tile=0.6, lights=None, strength=9.0, beams=True, walls=('stbd', 'port', 'fwd', 'aft'), low_mat='paint', high_mat=None, ceil=True, deck=True, **kw) -> Room:
    """Walls, ceiling and deck in a zone's style."""
    r.style = style
    for i, s in enumerate(walls):
        wall(r, s, style, seed * 10 + i, low_mat=low_mat, high_mat=high_mat)
    if ceil:
        ceiling(r, style, seed, lights, strength, beams, **kw)
    if deck:
        floor(r, style, floor_mat, floor_tint, checks=checks, size=tile)
    # Closed doors, so light doesn't leak: the game draws its own moving ones.
    for d in r.plan.get('doors', []):
        w = d[2] if len(d) > 2 else DOOR_W
        s, z = side_of(r, d[0], d[1]), r.z0 + getattr(r, 'door_z', 0.0)
        r.ghost(slab(d[0] - w / 2 - 0.1, -d[1] - 0.02, z, d[0] + w / 2 + 0.1, -d[1] + 0.02, z + DOOR_H + 0.05, 0) if s in ('stbd', 'port') else slab(d[0] - 0.02, -d[1] - w / 2 - 0.1, z, d[0] + 0.02, -d[1] + w / 2 + 0.1, z + DOOR_H + 0.05, 0))
    if r.plan.get('windows'):
        outside(r)
    return r


def outside(r: Room, planet='#9fb6d8', sun=0.0) -> None:
    """Light from space through the windows: the planet's glow to starboard, low down; the sun off
    the port bow (`sun` is how bright its patches are); and a breath of starlight."""
    from kit.mesh import srgb

    r.discs.append(((0.2, -1.0, 0.02), 24, srgb(planet) * 2.6, 2))
    if sun:
        r.discs.append(((-0.45, 0.8, 0.4), 0.75, srgb('#ffe3bd') * 23000 * sun, 2))
    r.env = [np.array([0.004, 0.005, 0.008])] * 2


def on_wall(r: Room, side, along, m: Mesh, z=0.0, out=0.0) -> None:
    """Fixes a thin thing (sign, poster, switch) to a wall so it shares the wall's light sheet:
    `along` is a plan coordinate (x for side walls, y for end walls)."""
    x, y, face, L, at = wall_frame(r, side)
    d = at(along, 0) if side in ('stbd', 'port') else at(0, along)
    r.fix(m.copy().at(d, -out, z), x, y, face)
