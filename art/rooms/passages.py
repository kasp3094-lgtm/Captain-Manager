"""The four main passageways: how you get anywhere, and where everybody meets. Doors, stairs and the
lift come from the deck plans; beside every door hangs a lit sign with the room's symbol, to be read
from far down the passage, and its name is on the slope above the door. What else stands and hangs
there belongs to whoever lives behind the doors.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, box, extrude, slab
from kit.parts import rng
from kit.scene import Room
from rooms.base import deck_z, ship
from rooms.dress import Dress
from rooms.kit import COMMAND, DOOR_H, DOOR_W, ENGINE, HAB, P_HALF, P_IN, P_TOP, P_WALL, WALL, WEAPONS, passage
from rooms.registry import room

# Each deck has its own colour along the lower wall, so you know where you are: blue, green, red, grey
# with orange ribs.
STYLES = {
    1: replace(COMMAND, floor='vinyl', floor_tint='#a9b0b3', low='#3f607f', high='#c6cac8', ceiling='#c4c8c6', light='#f8f3e8', strip='#8fb8ff'),
    2: replace(HAB, light='#fff0da', floor='vinyl', floor_tint='#c3bdae', low='#6f8f7c'),
    3: replace(WEAPONS, floor_tint='#a6a9aa', low='#80473c', high='#bab7ae', ceiling='#b4b3ab', light='#fbf2e2', strip='#ff8a6a', accent='#a5503c'),
    4: replace(ENGINE, floor='plate', side='plate', high='#b6b2a8', light='#fff0de', strip='#ffc070'),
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


class Along(Dress):
    """Dressing a passage: ribs stand where a room has pilasters, and the doors are other rooms'."""

    POST, PROUD = 0.068, 0.087

    def __init__(self, r: Room, bare):
        super().__init__(r)
        self.bare = bare
        self.g = rng(r.deck * 31)

    def posts(self, side):
        r = self.r
        return [x - r.x0 if side == 'stbd' else r.x1 - x for x in getattr(r, 'ribs', [])] if side in ('stbd', 'port') else []

    def tall(self, side, along, name, **kw):
        """Something that stands higher than the handrail."""
        if not any(s == side and a < along < b for s, a, b in self.bare):
            print(f'  ! {self.r.id}: {name} at {along} on the {side} wall stands through the handrail')
        return self.against(side, along, name, **kw)

    def reader(self, side, along, prop, out=0.80):
        """A place to stand and read what hangs on the wall."""
        x, y = self._xy(side, along, out)
        self.use(x, y, 0 if side == 'stbd' else 180, prop=prop)

    def board(self, side, along, z=1.16, w=1.3, h=0.80, seed=1, **kw):
        self.hang(side, along, z, 'noticeboard', w=w, h=h, seed=seed, **kw)
        self.reader(side, along, 'noticeboard')

    def shelf(self, side, along, pile, seed=1):
        """Boxes stacked against the wall: a list of columns, each [what, what, ...] from below."""
        g = rng(seed)
        sizes = {'crate': (0.65, 0.32), 'carton': (0.42, 0.30), 'big': (0.56, 0.40), 'ammo': (0.69, 0.275)}
        wide = [max(sizes[k][0] for k in col) + 0.07 for col in pile]
        x = along - sum(wide) / 2
        for col, w in zip(pile, wide):
            z = 0.0
            for k in col:
                turn = g.uniform(-4, 4)
                box_ = f'box:{int(g.integers(1, 13))}'
                at = x + w / 2 + g.uniform(-0.02, 0.02)
                if k == 'ammo':
                    self.against(side, at, 'ammo_crate', z=z, turn=turn * 0.5, gap=0.02, seed=int(g.integers(99)))
                elif k == 'crate':
                    self.against(side, at, 'crate', z=z, turn=turn, gap=0.02, tint=['#4b6455', '#4a5a72', '#8a5b32', '#6d6f6a', '#b08a3a'][int(g.integers(5))], label=box_)
                else:
                    ww, hh = sizes[k]
                    self.against(side, at, 'carton', z=z, turn=turn, gap=0.03, w=ww, d=0.36, h=hh, seed=int(g.integers(99)), label=box_)
                z += sizes[k][1] + 0.002
            x += w

    def snaps(self, side, along, z, names, spread=0.19):
        """Photos and children's drawings, taped up a little crooked."""
        n = len(names)
        for i, name in enumerate(names):
            self.poster(side, along + (i - (n - 1) / 2) * spread, z + self.g.uniform(-0.05, 0.05), name, tilt=self.g.uniform(-5, 5))

    def framed(self, side, along, z, pic, w, frame='#5a4030'):
        self.hang(side, along, z, 'picture', pic=pic, w=w, frame=frame)

    def wear(self, dirty):
        """What boots, trolleys and thirty-eight years do to a passage."""
        r, g = self.r, self.g
        for side in ('stbd', 'port'):
            x = r.x0 + 1.0
            while x < r.x1 - 1.0:
                if all(abs(x - a) > b / 2 + 0.55 for a, b, *_ in doors_on(r.deck, r.y0 if side == 'stbd' else r.y1)):
                    k = f'scuff:{int(g.integers(1, 5))}'
                    m = decal(k, w=g.uniform(0.5, 0.8))
                    self._stick(side, x, 0.13, m)
                    if g.random() < dirty:
                        m = decal(f'drip:{int(g.integers(1, 4))}', w=0.16)
                        self._stick(side, x + g.uniform(-0.4, 0.4), 1.30, m)
                x += g.uniform(1.6, 3.4)
        x = r.x0 + 2
        while x < r.x1 - 2:
            if g.random() < 0.12 + dirty * 0.6:
                self.deck(f'stain:{int(g.integers(1, 5))}', x, (r.y0 + r.y1) / 2 + g.uniform(-1.2, 1.2), w=g.uniform(0.22, 0.5), face=['fwd', 'aft', 'port', 'stbd'][int(g.integers(4))])
            x += g.uniform(1.5, 4.0)

    def _stick(self, side, along, z, m):
        from rooms.base import on_wall

        if len(m.p) and all(abs(along - q) > 0.45 for q in self.r.ribs):
            on_wall(self.r, side, along, m, z, -0.0125)


def build(deck: int) -> Room:
    _, decks = ship()
    q = next(r for r in decks[deck]['rooms'] if r['type'] == 'passage')
    x, y, w, h = q['rect']
    r = Room(q['id'], x + WALL, y, x + w - WALL, y + h, deck_z(deck), P_TOP, q['name'])
    r.deck, r.plan, r.hull_side = deck, q, None
    st = STYLES[deck]
    sides = (('stbd', y), ('port', y + h))
    r.holes = {side: [] for side, _ in sides}
    for side, yy in sides:
        for a, b, k, _ in doors_on(deck, yy):
            c = a - r.x0 if side == 'stbd' else r.x1 - a
            r.holes[side].append((c - b / 2 - 0.17, c + b / 2 + 0.17, 0, DOOR_H + 0.14, k, c, b))
    bare = BARE[deck]
    d = Along(r, bare)
    # Things are hung before the walls are built, once only to see where they go.
    ds = [(a, side, b, k) for side, yy in sides for a, b, k, _ in doors_on(deck, yy)]
    passage(r, st, ds, y, y + h, seed=deck * 7, bare=bare, furnished=[(s, r.x0, r.x1) for s in ('stbd', 'port')] if deck < 3 else FURNISHED[deck])
    for side, yy in sides:
        for a, b, k, name in doors_on(deck, yy):
            sign(r, a, yy, side, name)
            blade(r, a, b, yy, side, name)
            s = 1 if side == 'stbd' else -1
            r.ghost(slab(a - b / 2 - 0.1, -yy + s * 0.12, r.z0, a + b / 2 + 0.1, -yy + s * 0.14, r.z0 + DOOR_H + 0.1, 0))
    ends(r, deck, st)
    r.reflect_at = [(x + w * (i + 0.5) / n, y + h / 2, 1.5) for n in [max(1, round(w / 7))] for i in range(n)][:12]
    d.wear((0.1, 0.12, 0.35, 0.6)[deck - 1])
    DRESS[deck](d, r)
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


def blade(r: Room, x, wide, y, side, name) -> None:
    """The lit sign that hangs beside a door, square to the passage, on the side with more room."""
    off = wide / 2 + 0.03
    a, b = x - off, x + off
    room_ = lambda q: min([9, *(abs(q - rib) for rib in r.ribs)])
    at = a if room_(a) > room_(b) else b
    # On the starboard side the wall is at the sign's left hand as seen from forward.
    out = 0.50
    r.put('place_sign', at, y + out if side == 'stbd' else y - out, 'fwd', z=2.135, solid=False, place=name, wall=-1 if side == 'stbd' else 1)


def ends(r: Room, deck, st) -> None:
    """The bulkheads at each end: a big deck number, and the directory."""
    yc = (r.y0 + r.y1) / 2
    _, decks = ship()
    through = [d for q in decks[deck]['rooms'] for d in q.get('doors', []) if abs(d[1] - yc) < 0.3]
    for x, face, s in ((r.x0, 'aft', 1), (r.x1, 'fwd', -1)):
        door = any(abs(d[0] - x) < 0.4 for d in through)
        m = Mesh()
        # The passage's own outline, as a wall.
        # A little larger, and down below the floor, so that the corners are shut.
        e, z = 0.045, -0.03
        out = [(P_HALF + e, z), (P_HALF + e, P_WALL + e / 2), (P_HALF - P_IN + e / 2, P_TOP + e), (-P_HALF + P_IN - e / 2, P_TOP + e), (-P_HALF - e, P_WALL + e / 2), (-P_HALF - e, z)]
        if door:  # with the cut corners of the door's frame
            a, t = DOOR_W / 2 + 0.17, DOOR_H + 0.14
            out += [(-a, z), (-a, t - 0.14), (-a + 0.14, t), (a - 0.14, t), (a, t - 0.14), (a, z)]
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


# ---- What stands and hangs there -----------------------------------------------------------------

# Where something stands that is higher than the handrail: (side, from, to).
BARE = {
    1: [('stbd', 32.1, 33.9), ('stbd', 59.3, 60.9)],
    2: [('stbd', 36.7, 38.9), ('stbd', 48.8, 50.7), ('stbd', 53.6, 55.6), ('port', 48.8, 50.7), ('port', 53.6, 55.6), ('port', 73.6, 74.9), ('port', 15.2, 17.2), ('port', 28.2, 29.2), ('stbd', 56.0, 58.0), ('stbd', 62.0, 62.9)],
    3: [('stbd', 10.3, 12.4), ('stbd', 41.6, 43.6), ('stbd', 62.7, 65.2), ('port', 10.3, 14.8), ('port', 17.5, 19.8), ('port', 36.8, 38.8), ('port', 41.6, 43.6), ('port', 53.6, 55.6), ('port', 58.5, 62.3), ('port', 72.8, 77.3), ('stbd', 77.6, 79.7), ('stbd', 39.2, 41.2)],
    4: [('port', 10.3, 12.4), ('port', 12.7, 14.8), ('port', 17.5, 19.6), ('port', 27.6, 36.4), ('port', 36.8, 38.8), ('port', 41.6, 42.9), ('port', 55.2, 58.1), ('port', 63.2, 65.6), ('stbd', 12.7, 14.8), ('stbd', 17.5, 21.9), ('stbd', 27.6, 31.6), ('stbd', 35.1, 38.8), ('stbd', 58.4, 60.0), ('stbd', 66.0, 67.6)],
}
# Where something hangs on the working decks; elsewhere there they keep their vents and boxes.
FURNISHED = {
    3: [('stbd', 12.6, 24.5), ('stbd', 24.6, 28.5), ('stbd', 31.9, 36.5), ('stbd', 46.2, 62.4), ('stbd', 70.3, 75.0), ('port', 20.0, 22.0), ('port', 24.6, 33.6), ('port', 43.9, 50.8), ('port', 67.7, 70.2), ('port', 75.1, 79.8)],
    4: [('stbd', 10.2, 14.9), ('stbd', 22.1, 29.3), ('stbd', 39.1, 42.8), ('stbd', 44.5, 55.0), ('stbd', 58.2, 64.3), ('port', 15.0, 22.0), ('port', 39.1, 50.9), ('port', 53.5, 55.0)],
}


def command(d: Along, r: Room) -> None:
    """Deck 1: tidy, a little proud of itself."""
    d.use(22.66, 7.52, 90, prop='sentry_post')
    d.hang('stbd', 23.3, 1.22, 'wall_screen', pic='brief', w=1.0, strength=1.0)
    d.reader('stbd', 23.5, 'wall_screen')
    d.against('stbd', 28.0, 'bench', pad='#3d4c5c')
    d.framed('stbd', 28.0, 1.40, 'art:ship', 1.15, '#3a2a20')
    d.against('stbd', 29.22, 'plant', size=0.8, seed=3)
    d.hang('stbd', 30.75, 1.26, 'banner', pic='flag', w=1.25)
    a = d.tall('stbd', 33.0, 'cabinet', w=1.4, d=0.36, h=0.88, tint='#6b4a34', mat='wood', top='#8a5a3a', top_mat='wood')
    d.lay(a, 0.88, [('ship_model', 0.05, 0.0, 0, dict(w=0.62)), ('small_plant', -0.52, 0.02, 0, dict(seed=4)), ('candles', 0.54, 0.02, 0, {})])
    d.framed('stbd', 33.0, 1.32, 'map:reach', 0.95)
    d.hang('stbd', 36.25, 0, 'intercom')
    for x, p, w in ((37.35, 'photo:14', 0.36), (37.95, 'photo:5', 0.36), (38.55, 'photo:9', 0.36)):
        d.framed('stbd', x, 1.44, p, w, '#2b2420')
    d.against('stbd', 40.4, 'bench', pad='#3d4c5c')
    d.board('stbd', 40.4, 1.22, w=1.3, h=0.75, seed=11)
    d.against('stbd', 42.25, 'plant', size=0.75, seed=8, kind='broad')
    d.framed('stbd', 43.35, 1.36, 'art:2', 0.8)
    d.against('stbd', 44.28, 'shoes', tint='#2a2624', seed=2)
    d.hang('stbd', 47.25, 0, 'coat_hooks', n=4, seed=6, tints='#2f3a45|#39434d|#26313b')
    d.hang('stbd', 48.5, 1.86, 'clock')
    d.framed('stbd', 52.45, 1.38, 'art:3', 0.52)
    d.against('stbd', 54.8, 'bench', pad='#7a4a34')
    d.hang('stbd', 54.8, 1.48, 'wall_shelf', w=1.1, seed=12)
    d.against('stbd', 56.02, 'plant', size=0.8, seed=5)
    d.framed('stbd', 57.8, 1.36, 'art:4', 0.40)
    a = d.tall('stbd', 60.1, 'cabinet', w=1.1, d=0.38, h=0.90, tint='#51616e')
    d.lay(a, 0.90, [('urn', -0.30, 0.0, 0, dict(label='label:coffee')), ('mug', 0.02, -0.04, 30, dict(color='#e8e4d8', full=0)), ('mug', 0.14, 0.06, 80, dict(color='#4a6fa5', full=0)), ('mug', 0.24, -0.07, 200, dict(color='#e8e4d8', full=0)), ('small_plant', 0.44, 0.04, 0, dict(seed=9))])
    d.poster('stbd', 60.1, 1.42, 'label:mug', 0.27)
    # Port side
    d.board('port', 25.55, 1.20, w=1.0, h=0.72, seed=21, felt='#5b6b7a')
    d.hang('port', 28.85, 1.22, 'whiteboard', w=0.95, h=0.66, pic='board:3')
    d.hang('port', 30.2, 0, 'oxygen_mask')
    d.hang('port', 31.35, 0, 'intercom')
    d.hang('port', 33.0, 1.25, 'tv', w=0.95, pic='tv:2')
    d.reader('port', 32.8, 'tv', 0.95)
    d.against('port', 38.62, 'sack', seed=4, h=0.56)
    d.against('port', 38.10, 'sack', seed=7, h=0.50, tint='#8d99a3')
    d.framed('port', 37.5, 1.40, 'art:1', 0.62)
    d.snaps('port', 41.25, 1.38, ['drawing:1', 'photo:4'], 0.30)
    d.against('port', 41.0, 'shoes', tint='#4c5b6b', seed=3)
    d.framed('port', 42.6, 1.44, 'photo:7', 0.27)
    d.label('port', 45.1, 1.18, 'arrow:stairs:right', 0.62)
    d.label('port', 48.42, 1.16, 'directory:1', 0.42)
    d.against('port', 52.75, 'duffel', tint='#3d4a57', seed=4)
    d.framed('port', 52.45, 1.40, 'photo:12', 0.34)
    d.against('port', 55.7, 'laundry_cart', seed=5, tint='#b9c2c6')
    d.hang('port', 60.2, 1.5, 'towel_shelf', w=0.8, seed=3)
    d.against('port', 59.5, 'bin', gap=0.05)
    d.against('port', 63.3, 'plant', size=0.9, seed=11)


def living(d: Along, r: Room) -> None:
    """Deck 2: where most of the crew live, and it shows."""
    # Forward: sickbay's waiting corner, the quiet room, the laundry.
    d.against('stbd', 10.75, 'plant', size=0.95, seed=2)
    d.framed('stbd', 11.45, 1.36, 'art:1', 0.7)
    d.against('stbd', 13.3, 'bench', pad='#4f8f8a')
    d.poster('stbd', 12.85, 1.24, 'poster:talk')
    d.poster('stbd', 13.65, 1.22, 'poster:sleep')
    d.hang('stbd', 14.55, 0, 'defib')
    d.label('port', 11.2, 1.30, 'sign:quiet', 0.55)
    d.against('port', 10.8, 'plant', size=0.85, seed=6)
    d.against('port', 14.4, 'bench', w=0.9, pad='#7a6a8a')
    d.framed('port', 14.4, 1.38, 'art:4', 0.42)
    d.against('port', 15.75, 'laundry_cart', seed=2, tint='#c9c3b0')
    d.against('port', 16.48, 'sack', seed=1)
    d.against('port', 17.06, 'sack', seed=2, tint='#a9b0a0', h=0.54)
    d.against('port', 18.1, 'laundry_cart', seed=9, tint='#8fa0a8')
    d.poster('port', 16.6, 1.26, 'poster:hatch')
    d.board('stbd', 18.55, 1.14, w=1.8, h=0.86, seed=31)
    d.snaps('stbd', 19.98, 1.40, ['drawing:2', 'drawing:1', 'photo:4'], 0.31)
    d.poster('stbd', 21.02, 1.22, 'poster:quiz')
    d.poster('stbd', 21.60, 1.25, 'poster:language', tilt=1.2)
    d.label('port', 21.3, 1.16, 'directory:2', 0.42)
    d.hang('stbd', 23.4, 1.20, 'wall_screen', pic='mail', w=1.05, strength=1.0)
    d.reader('stbd', 23.4, 'wall_screen')
    d.hang('port', 25.4, 1.5, 'towel_shelf', w=0.9, seed=5)
    d.poster('stbd', 27.4, 1.22, 'poster:recruit')
    # The washroom has just been mopped.
    d.against('port', 28.45, 'bucket', gap=0.02)
    d.against('port', 28.95, 'broom')
    d.put('wet_floor', 28.5, 9.12, 'stbd')
    d.hang('stbd', 28.65, 0, 'coat_hooks', n=4, seed=3)
    d.hang('stbd', 30.25, 1.16, 'whiteboard', w=1.2, h=0.8, pic='board:menu')
    d.reader('stbd', 30.25, 'whiteboard')
    d.against('port', 32.65, 'boot_rack', n=6, seed=3)
    d.hang('port', 32.65, 0, 'coat_hooks', n=6, seed=12)
    d.poster('port', 30.25, 1.24, 'poster:strap-it')
    # Outside the mess: something to eat at any hour, films, bunting from somebody's birthday.
    d.against('stbd', 35.4, 'bench', pad='#a8593a')
    d.poster('stbd', 35.0, 1.22, 'poster:film-romance')
    d.poster('stbd', 35.62, 1.25, 'poster:film-long-dark', tilt=-1.0)
    d.tall('stbd', 37.28, 'vending', d=0.46, seed=2)
    d.tall('stbd', 38.24, 'vending', d=0.46, seed=5, tint='#7a3a30')
    d.use(37.45, 7.98, 0, 'stand', prop='vending')
    d.against('stbd', 40.1, 'bench', pad='#4d6b58')
    d.poster('stbd', 39.7, 1.24, 'poster:match')
    d.poster('stbd', 40.4, 1.22, 'poster:band', tilt=1.5)
    d.against('stbd', 36.41, 'bin', gap=0.04)
    for x in (34.8, 38.0, 41.0):
        r.put('bunting', x, 8.5, 'fwd', z=2.50, solid=False, w=1.9, n=9, drop=0.10)
    d.against('port', 37.15, 'duffel', tint='#5d6b52', seed=2)
    d.against('port', 37.98, 'duffel', tint='#7a5140', seed=3)
    d.poster('port', 37.2, 1.22, 'poster:tamsin')
    d.snaps('port', 38.2, 1.36, ['photo:5', 'photo:13', 'photo:16', 'photo:2'], 0.19)
    d.hang('port', 37.8, 2.04, 'string_lights', w=2.0, n=9, drop=0.09)
    d.hang('port', 40.1, 2.04, 'string_lights', w=1.9, n=9, drop=0.09, seed=4)
    d.against('port', 40.1, 'bench', pad='#5a6b62')
    d.poster('port', 39.75, 1.22, 'poster:sea')
    d.snaps('port', 40.62, 1.36, ['drawing:3', 'photo:8'], 0.28)
    d.hang('port', 42.1, 0, 'towel_hung', tint='#7fa39a')
    d.board('stbd', 45.35, 1.18, w=1.15, h=0.74, seed=41)
    d.against('stbd', 45.2, 'carton', w=0.5, d=0.34, h=0.26, seed=3)
    d.at(45.2, 7.19, 'port').put('folded', 0, 0, 0.262, 8, n=3, seed=8)
    d.label('port', 45.35, 1.16, 'directory:2', 0.42)
    d.against('stbd', 47.3, 'bench', pad='#5a6b7a')
    d.hang('stbd', 47.3, 1.42, 'wall_shelf', w=1.4, seed=21)
    d.poster('stbd', 48.2, 1.36, 'photo:10', tilt=3)
    # Galley and food stores: deliveries.
    d.shelf('stbd', 49.75, [['crate', 'crate', 'crate'], ['big', 'carton'], ['crate', 'carton']], seed=3)
    d.shelf('port', 49.7, [['big', 'big'], ['crate', 'crate', 'carton'], ['carton', 'carton', 'carton']], seed=5)
    d.label('port', 52.93, 1.28, 'label:cold', 0.26)
    d.shelf('port', 54.55, [['crate', 'big'], ['crate', 'crate'], ['carton']], seed=9)
    d.against('stbd', 54.1, 'jerrycan', tint='#cfc9b4')
    d.against('stbd', 54.5, 'jerrycan', tint='#cfc9b4')
    d.shelf('stbd', 55.1, [['crate', 'crate']], seed=14)
    d.poster('stbd', 54.3, 1.24, 'poster:hatch')
    # Petty officers' berthing and the gym.
    d.against('stbd', 57.05, 'boot_rack', n=5, seed=8)
    d.hang('stbd', 57.05, 0, 'coat_hooks', n=5, seed=22)
    d.poster('port', 56.35, 1.22, 'poster:match', tilt=-1.5)
    d.against('port', 57.3, 'kettlebells', gap=0.05)
    d.against('port', 59.1, 'bench', w=1.3, pad='#3d4c5c')
    d.hang('port', 59.25, 0, 'towel_hung', tint='#c9b08a', dz=0.1)
    d.against('stbd', 61.2, 'bench', pad='#7a4a34')
    d.poster('stbd', 60.75, 1.22, 'poster:band')
    d.poster('stbd', 61.45, 1.24, 'poster:reach', tilt=1.0)
    d.tall('stbd', 62.45, 'guitar')
    d.hang('port', 62.35, 1.5, 'towel_shelf', w=0.9, seed=9)
    d.board('stbd', 64.25, 1.16, w=1.3, h=0.8, seed=51)
    d.against('stbd', 63.8, 'boots', seed=5)
    d.against('stbd', 64.2, 'shoes', tint='#c9c3b4', seed=6)
    d.against('stbd', 66.35, 'boot_rack', n=4, seed=17)
    d.against('port', 64.3, 'bench', pad='#5a6b62')
    d.poster('port', 64.3, 1.24, 'poster:quiz')
    d.label('port', 68.35, 1.16, 'directory:2', 0.42)
    # The rec room's end.
    d.poster('port', 69.2, 1.22, 'poster:film-long-dark')
    d.poster('port', 69.72, 1.26, 'poster:arcade', 0.24)
    d.against('stbd', 71.75, 'bench', pad='#a8593a')
    for x, p, w in ((71.15, 'photo:14', 0.34), (71.75, 'photo:5', 0.34), (72.35, 'photo:1', 0.34)):
        d.framed('stbd', x, 1.42, p, w, '#2b2420')
    d.hang('stbd', 71.75, 2.04, 'string_lights', w=2.5, n=11, drop=0.10, seed=7)
    d.tall('port', 74.25, 'vending', d=0.46, seed=9, tint='#4d6b58')
    d.against('port', 76.25, 'bench', pad='#4f6f8a')
    d.poster('port', 75.85, 1.22, 'poster:film-romance')
    d.poster('port', 76.55, 1.24, 'poster:sea', tilt=-1.0)
    d.framed('stbd', 74.2, 1.36, 'art:2', 0.7)
    d.against('stbd', 74.75, 'plant', size=0.7, seed=14)
    d.against('stbd', 78.55, 'bench', w=1.3, pad='#7a4a34')
    d.framed('stbd', 78.55, 1.38, 'art:3', 0.5)
    d.against('port', 79.2, 'plant', size=1.0, seed=17)


def weapons(d: Along, r: Room) -> None:
    """Deck 3: everything that goes bang, the cutter, and the marines."""
    d.shelf('stbd', 11.35, [['ammo', 'ammo', 'ammo'], ['ammo', 'ammo']], seed=2)
    d.label('stbd', 12.95, 1.40, 'label:weapons', 0.28)
    d.hang('stbd', 14.0, 1.60, 'helmets', n=4, tint='#5d6b52', lamp=0, seed=4)
    d.against('stbd', 13.7, 'duffel', tint='#4f5a46', seed=5)
    d.hang('stbd', 15.45, 0, 'oxygen_mask')
    d.hang('stbd', 16.6, 1.20, 'wall_screen', pic='weapons', w=1.0, strength=1.0)
    d.reader('stbd', 16.6, 'wall_screen')
    d.shelf('port', 12.6, [['crate', 'crate', 'crate'], ['big', 'big'], ['crate', 'big', 'carton'], ['carton', 'carton'], ['crate', 'crate']], seed=7)
    d.tall('port', 18.65, 'gas_bottles', n=3, seed=2)
    d.label('port', 19.4, 1.35, 'label:gas', 0.22)
    d.label('port', 21.3, 1.16, 'directory:3', 0.42)
    d.poster('stbd', 20.6, 1.22, 'poster:strap-it')
    d.against('stbd', 21.35, 'jerrycan')
    d.board('stbd', 23.3, 1.16, w=1.3, h=0.8, seed=61, felt='#5a6350')
    d.against('stbd', 25.8, 'boot_rack', n=6, seed=23, mixed=0.15)
    d.hang('stbd', 25.8, 0, 'coat_hooks', n=6, seed=31, tints='#4c5b3c|#39434d|#5d6b52')
    d.against('stbd', 27.75, 'duffel', tint='#6d6048', seed=8)
    d.snaps('stbd', 27.8, 1.36, ['photo:6', 'photo:15', 'photo:3'], 0.18)
    # The hangar's side: flight gear, and hazard paint where the trolleys come out.
    d.hang('port', 25.75, 1.60, 'helmets', n=5, tint='#d9d4c2|#c9642a|#d9d4c2', seed=9)
    d.against('port', 25.4, 'chocks', gap=0.06, turn=90)
    d.shelf('port', 27.75, [['crate'], ['crate']], seed=21)
    d.hang('port', 30.1, 1.16, 'wall_screen', pic='airlock', w=1.15, strength=1.0)
    d.reader('port', 30.1, 'wall_screen')
    d.hang('port', 32.3, 0, 'oxygen_mask')
    d.hang('port', 33.1, 0, 'defib')
    d.hazard(33.95, 8.75, 36.05, 9.86, 0.11)
    d.against('stbd', 32.75, 'bench', pad='#5a6350')
    d.poster('stbd', 32.75, 1.22, 'poster:recruit')
    d.hang('stbd', 35.15, 1.20, 'wall_screen', pic='scope', w=1.0, strength=1.0)
    d.shelf('port', 37.8, [['crate', 'crate'], ['crate', 'big'], ['big']], seed=33)
    d.shelf('stbd', 40.2, [['ammo', 'ammo'], ['ammo', 'ammo', 'ammo']], seed=12)
    d.tall('stbd', 42.6, 'lockers', n=6, w=0.31, d=0.38, h=1.8, tint='#5c6063', seed=4)
    d.tall('port', 42.6, 'gas_bottles', n=4, seed=6)
    d.label('port', 45.3, 1.16, 'directory:3', 0.42)
    # The marines' half.
    d.poster('stbd', 46.75, 1.22, 'poster:hatch')
    d.hang('stbd', 47.8, 0, 'intercom')
    for x, t, k in ((49.06, '#5d6b52', 1), (49.72, '#4c5b3c', 2), (50.38, '#6d6048', 3)):
        d.against('stbd', x, 'duffel', tint=t, seed=k, w=0.62)
    d.hang('stbd', 49.75, 1.60, 'helmets', n=5, tint='#5d6b52|#4c5b3c', lamp=0, seed=14)
    d.hang('stbd', 52.1, 1.16, 'whiteboard', w=1.2, h=0.8, pic='board:2')
    d.reader('stbd', 52.1, 'whiteboard')
    d.label('port', 49.7, 1.38, 'label:weapons', 0.30)
    d.shelf('port', 49.75, [['ammo', 'ammo'], ['ammo']], seed=15)
    d.shelf('port', 54.6, [['big', 'carton'], ['crate', 'crate', 'crate'], ['carton', 'carton']], seed=17)
    d.against('stbd', 54.6, 'bench', pad='#4c5b3c')
    d.poster('stbd', 54.1, 1.22, 'poster:recruit')
    d.snaps('stbd', 55.0, 1.36, ['photo:11', 'photo:7'], 0.2)
    d.board('stbd', 57.1, 1.16, w=1.3, h=0.8, seed=71, felt='#5a6350')
    d.against('stbd', 59.5, 'boot_rack', n=6, seed=29, mixed=0.0)
    d.hang('stbd', 59.5, 0, 'coat_hooks', n=6, seed=41, tints='#4c5b3c|#5d6b52')
    d.against('stbd', 61.5, 'ammo_crate', seed=6)
    d.tall('stbd', 63.95, 'lockers', n=7, w=0.33, d=0.38, h=1.8, tint='#5a6350', seed=8)
    d.shelf('port', 59.5, [['crate', 'big'], ['big', 'big'], ['crate', 'crate']], seed=19)
    d.shelf('port', 61.55, [['crate', 'crate', 'carton'], ['carton', 'carton']], seed=25)
    d.label('port', 68.2, 1.16, 'directory:3', 0.42)
    d.hang('port', 69.35, 0, 'oxygen_mask')
    # Damage control: whatever the next bad day needs, by the door.
    d.hang('stbd', 71.4, 1.60, 'helmets', n=5, tint='#d9d4c2|#c9642a', seed=21)
    d.against('stbd', 71.4, 'bench', pad='#5a6b62')
    d.label('stbd', 74.55, 1.36, 'sign:restricted', 0.42)
    d.against('port', 73.6, 'toolbox', tint='#2f5f86', seed=3)
    d.against('port', 74.2, 'toolbox', tint='#8a7a3a', seed=4)
    d.hang('port', 73.9, 0, 'oxygen_mask')
    d.tall('port', 76.2, 'gas_bottles', n=4, seed=11)
    d.shelf('stbd', 78.6, [['crate', 'crate'], ['big', 'carton'], ['crate']], seed=27)
    d.against('port', 78.6, 'barrier', w=1.0, gap=0.02)


def engines(d: Along, r: Room) -> None:
    """Deck 4: the engineers' own street, always half taken apart."""
    d.hang('stbd', 11.4, 1.20, 'wall_screen', pic='air', w=0.95, strength=1.0)
    d.reader('stbd', 11.4, 'wall_screen')
    for x, t in ((13.2, '#3f6f8f'), (13.76, '#b08a3a'), (14.32, '#3f6f8f')):
        d.against('stbd', x, 'drum', tint=t, r=0.24, h=0.78)
    d.label('stbd', 16.98, 1.34, 'label:hearing', 0.26)
    d.shelf('port', 11.35, [['crate', 'crate'], ['big', 'big'], ['crate']], seed=2)
    d.tall('port', 13.75, 'gas_bottles', n=4, seed=3)
    for x in (15.6, 16.3):
        d.hang('port', x, 0, 'breakers', seed=int(x * 10))
    d.label('port', 16.85, 1.36, 'label:danger-hv', 0.24)
    d.tall('port', 18.55, 'tool_cart', tint='#2f5f86', seed=4)
    d.label('port', 21.3, 1.16, 'directory:4', 0.42)
    d.shelf('stbd', 18.5, [['crate', 'crate', 'carton'], ['big', 'carton'], ['crate', 'crate']], seed=6)
    d.tall('stbd', 20.9, 'bucket', gap=0.02)
    d.tall('stbd', 21.4, 'broom', tint='#3f6f8f')
    d.board('stbd', 23.3, 1.16, w=1.3, h=0.8, seed=81, felt='#6d6a55')
    d.label('stbd', 25.45, 1.34, 'label:eyes', 0.24)
    d.tall('stbd', 28.4, 'welding_cart')
    d.tall('stbd', 30.6, 'gas_bottles', n=4, seed=8)
    # Somebody has had this panel off since Tuesday.
    d.hang('port', 33.05, 0.95, 'open_hatch', seed=5)
    d.put('work_lamp', 32.05, 9.50, 'aft', h=1.45)
    d.put('toolbox', 32.62, 9.70, 'stbd', tint='#2f5f86', open=1, seed=6)
    d.put('tools', 33.75, 9.40, 'stbd', n=4, seed=3)
    d.put('barrier', 31.35, 9.52, 'fwd', w=0.9)
    d.put('barrier', 34.75, 9.52, 'aft', w=0.9)
    d.put('cable_reel', 35.75, 9.62, 'stbd')
    d.shelf('port', 37.8, [['crate', 'big'], ['crate', 'crate'], ['carton', 'carton']], seed=9)
    d.against('port', 40.2, 'bench', pad='#6d6a55')
    d.hang('port', 40.2, 1.16, 'whiteboard', w=1.2, h=0.8, pic='board:1')
    d.reader('port', 40.9, 'whiteboard', 0.95)
    d.tall('port', 42.25, 'lockers', n=4, w=0.31, d=0.40, h=1.8, tint='#8a7a4a', seed=6)
    d.poster('port', 43.6, 1.22, 'poster:quiz')
    d.label('port', 45.35, 1.16, 'directory:4', 0.42)
    # The watch's corner: kettle, boots, overalls.
    a = d.tall('stbd', 35.75, 'cabinet', w=1.1, d=0.40, h=0.90, tint='#5a5f58')
    d.lay(a, 0.90, [('urn', -0.32, 0.0, 0, dict(label='label:tea')), ('mug', 0.0, -0.05, 40, dict(color='#d9a13b', full=0)), ('mug', 0.12, 0.05, 100, dict(color='#4f7a55', full=0)), ('mug', 0.25, -0.06, 10, dict(color='#e8e4d8', full=0)), ('radio', 0.42, 0.06, -10, dict(tint='#7a5140'))])
    d.poster('stbd', 35.75, 1.44, 'label:mug', 0.27)
    d.tall('stbd', 37.8, 'lockers', n=6, w=0.32, d=0.40, h=1.8, tint='#7f8d83', seed=11)
    d.against('stbd', 40.2, 'boot_rack', n=6, seed=37, mixed=0.1)
    d.hang('stbd', 40.2, 0, 'coat_hooks', n=6, seed=51, tints='#c08a2c|#6d6a55|#39434d')
    d.hang('stbd', 42.1, 1.60, 'helmets', n=3, tint='#d9a13b|#d9d4c2', seed=8)
    d.label('stbd', 44.75, 1.34, 'label:hearing', 0.26)
    d.hang('stbd', 45.5, 0, 'oxygen_mask')
    d.hang('stbd', 47.35, 1.16, 'wall_screen', pic='reactor', w=1.2, strength=1.0)
    d.reader('stbd', 47.35, 'wall_screen')
    d.against('stbd', 49.8, 'bench', pad='#6d6a55')
    d.board('stbd', 52.2, 1.16, w=1.2, h=0.78, seed=91, felt='#6d6a55')
    d.label('stbd', 54.35, 1.34, 'label:radiation', 0.28)
    d.hazard(54.9, 7.12, 57.1, 8.05, 0.11)
    for x in (49.35, 50.0):
        d.hang('port', x, 0, 'breakers', seed=int(x * 10))
    d.label('port', 50.55, 1.36, 'label:danger-hv', 0.24)
    d.put('rope', 53.95, 9.62, 'stbd', seed=3, tint='#1f2224')
    d.against('port', 54.5, 'toolbox', tint='#8a7a3a', seed=9)
    for x, t in ((55.75, '#4f7a8a'), (56.3, '#4f7a8a')):
        d.against('port', x, 'drum', tint=t, r=0.24, h=0.78)
    d.tall('port', 57.45, 'tool_cart', tint='#4f6f58', seed=8)
    d.put('wet_floor', 60.0, 9.02, 'fwd')
    d.shelf('stbd', 59.15, [['crate', 'crate'], ['big']], seed=12)
    d.hang('stbd', 61.5, 1.16, 'wall_screen', pic='jump', w=1.15, strength=1.0)
    d.reader('stbd', 61.5, 'wall_screen')
    d.label('stbd', 63.7, 1.34, 'label:rotating', 0.26)
    d.tall('port', 64.4, 'gas_bottles', n=5, seed=13)
    d.tall('stbd', 66.8, 'tool_cart', tint='#8a5b32', seed=12)


DRESS = {1: command, 2: living, 3: weapons, 4: engines}

for k in range(1, 5):
    room(f'passage-{k}')(lambda k=k: build(k))
