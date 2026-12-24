"""The four main passageways: how you get anywhere. Doors, stairs and the lift come from the deck
plans; every door has its sign on the slope above it, where you can read it from down the passage.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, box, cyl, extrude, pipe, plane, rrect, sheet, slab, sweep, torus
from kit.scene import Room
from rooms.base import deck_z, ship
from rooms.kit import COMMAND, DOOR_H, DOOR_W, ENGINE, HAB, P_HALF, P_IN, P_TOP, P_WALL, WALL, WEAPONS, cut_wall, passage
from rooms.registry import room

STYLES = {
    1: replace(COMMAND, floor='vinyl', floor_tint='#9fabb5'),
    2: replace(HAB, light='#fff0da', floor='vinyl', floor_tint='#c3bdae'),
    3: replace(WEAPONS, floor_tint='#a6a9aa'),
    4: replace(ENGINE, floor='plate', side='plate'),
}


def doors_on(deck: int, y: float):
    """Every opening onto the passage from one side: (x, width, kind, room or shaft)."""
    s, decks = ship()
    out = []
    for q in decks[deck]['rooms']:
        for d in q.get('doors', []):
            if abs(d[1] - y) < 0.01:
                out.append((d[0], d[2] if len(d) > 2 else DOOR_W, 'open' if len(d) > 2 else 'door', q['id']))
    for q in s['shafts']:
        if deck in q['decks'] and abs(q['opening'][1] - y) < 0.01:
            out.append((q['opening'][0], 1.3 if q['type'] == 'ladder' else 1.1, 'open' if q['type'] == 'ladder' else 'door', q['id']))
    return sorted(out)


def build(deck: int) -> Room:
    _, decks = ship()
    q = next(r for r in decks[deck]['rooms'] if r['type'] == 'passage')
    x, y, w, h = q['rect']
    r = Room(q['id'], x + WALL, y, x + w - WALL, y + h, deck_z(deck), P_TOP, q['name'])
    r.deck, r.plan, r.hull_side = deck, q, None
    st = STYLES[deck]
    ds = [(a, 'stbd', b, k) for a, b, k, _ in doors_on(deck, y)] + [(a, 'port', b, k) for a, b, k, _ in doors_on(deck, y + h)]
    passage(r, st, ds, y, y + h, seed=deck * 7)
    for side, yy in (('stbd', y), ('port', y + h)):
        for a, b, k, name in doors_on(deck, yy):
            sign(r, a, yy, side, name)
            s = 1 if side == 'stbd' else -1
            r.ghost(slab(a - b / 2 - 0.1, -yy + s * 0.12, r.z0, a + b / 2 + 0.1, -yy + s * 0.14, r.z0 + DOOR_H + 0.1, 0))
    ends(r, deck, st)
    r.reflect_at = [(x + w * (i + 0.5) / n, y + h / 2, 1.5) for n in [max(1, round(w / 7))] for i in range(n)][:12]
    return r


def sign(r: Room, x, y, side, name) -> None:
    """The room's name on the slope over its door."""
    d = decal(f'sign:{name}', h=0.15)
    if not len(d.p):
        return
    ang = math.degrees(math.atan2(P_IN, P_TOP - P_WALL))
    m = d.at(0, -0.006, 0.16).rx(ang)
    m += box(np.ptp(d.p[:, 0]) + 0.02, 0.004, 0.17, 0.0015).at(0, -0.002, 0.15).rx(ang).mat('steel_dark')
    r.fix(m.at(0, 0.0, P_WALL), x, y, 'port' if side == 'stbd' else 'stbd')


def ends(r: Room, deck, st) -> None:
    """The bulkheads at each end: a big deck number, and the directory."""
    yc = (r.y0 + r.y1) / 2
    _, decks = ship()
    through = [d for q in decks[deck]['rooms'] for d in q.get('doors', []) if abs(d[1] - yc) < 0.3]
    for x, face, s in ((r.x0, 'aft', 1), (r.x1, 'fwd', -1)):
        door = any(abs(d[0] - x) < 0.4 for d in through)
        m = Mesh()
        # The passage's own outline, as a wall.
        out = [(-P_HALF, 0), (P_HALF, 0), (P_HALF, P_WALL), (P_HALF - P_IN, P_TOP), (-P_HALF + P_IN, P_TOP), (-P_HALF, P_WALL)]
        if door:
            a = DOOR_W / 2 + 0.17
            out = [(-P_HALF, 0), (-a, 0), (-a, DOOR_H + 0.14), (a, DOOR_H + 0.14), (a, 0), (P_HALF, 0), (P_HALF, P_WALL), (P_HALF - P_IN, P_TOP), (-P_HALF + P_IN, P_TOP), (-P_HALF, P_WALL)]
        m += extrude(out, 0.03, 0.002).rx(90).at(0, 0.03, 0).mat('paint', st.high)
        if door:
            from rooms.kit import door_frame, door_light

            m += door_frame(st) + door_light(st)
            r.ghost(slab(x - 0.14 * s - 0.01, -yc - 0.7, r.z0, x - 0.14 * s + 0.01, -yc + 0.7, r.z0 + DOOR_H + 0.1, 0))
        else:
            m += slab(-P_HALF, -0.012, 0, P_HALF, 0.0, 0.9, 0.004).mat('paint_worn', st.accent).worn(0.4)
            m += decal(f'deck:{deck}', h=1.05, tint='#3c4446').at(-0.62, -0.002, 1.12)
            m += decal(f'directory:{deck}', h=0.9).at(0.72, -0.003, 1.15)
        r.wall(m.at(P_HALF, 0, 0), x, yc - s * P_HALF * -1 if face == 'aft' else yc - P_HALF, face)


for d in range(1, 5):
    room(f'passage-{d}')(lambda d=d: build(d))
