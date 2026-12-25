"""A short stretch of passage that isn't part of the ship: for judging frames, plates, lamps and colours
quickly. `python art/tools/preview.py room slice~deck=3 --at 21,8.6,1.65,90,2 --at 21,8.6,1.65,90,2,1`"""
from __future__ import annotations

from kit.mesh import sheet
from kit.scene import Room
from rooms.kit import DOOR_H, P_TOP, passage
from rooms.registry import room


@room('slice')
def slice_(deck=2):
    from rooms.passages import STYLES

    st = STYLES[int(deck)]
    r = Room('slice', 20, 7, 36, 10, 0, P_TOP, 'Passage')
    doors = [(23, 'stbd', 1.1, 'door'), (30.6, 'stbd', 1.1, 'door'), (26.6, 'port', 1.1, 'door'), (33.4, 'port', 1.3, 'open')]
    passage(r, st, doors, 7, 10, 3)
    for x, f in ((20, 'aft'), (36, 'fwd')):
        r.wall(sheet(3.1, 2.8).at(1.5, 0, 0).mat('hull', st.high), x, 7 if f == 'aft' else 10, f)
    for x, side, w, _ in doors:  # closed doors behind the frames
        s = 1 if side == 'stbd' else -1
        y = 7 if side == 'stbd' else 10
        r.wall(sheet(w + 0.1, DOOR_H + 0.05).at(w / 2 + 0.05, 0, 0).mat('paint_worn', '#59625e'), x - s * (w / 2 + 0.05), y - s * 0.07, 'port' if side == 'stbd' else 'stbd')
    r.deck, r.plan, r.hull_side, r.style, r.plate_top = 2, {'id': 'slice', 'doors': []}, None, st, P_TOP
    r.holes = {side: [((a - 20 if side == 'stbd' else 36 - a) - w / 2 - 0.17, (a - 20 if side == 'stbd' else 36 - a) + w / 2 + 0.17, 0, DOOR_H + 0.14, k, 0, w) for a, s, w, k in doors if s == side] for side in ('stbd', 'port')}
    from rooms.passages import Along

    Along(r, []).steel(sides=('stbd', 'port'))
    r.reflect_at = [(x, 8.5, 1.5) for x in (22, 28, 34)]
    r.mood = 0.85
    return r
