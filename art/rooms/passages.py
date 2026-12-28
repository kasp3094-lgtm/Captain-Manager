"""The four main passageways: how you get anywhere, and where everybody meets. Doors, stairs and the
lift come from the deck plans. Over every door is the room's name, beside it a plate with its code, and
standing out from the wall a plate to be read from far down the passage; every frame has its number.
What else stands and hangs there belongs to whoever works and sleeps behind the doors.
"""
from __future__ import annotations

import numpy as np

from kit.graphics import decal, regions
from kit.mesh import Mesh, slab
from kit.parts import CRATES, rng
from kit.scene import Room, build_prop
from props.structure import LEG
from rooms.base import deck_z, on_wall, openings, ship, wall_frame
from rooms.dress import Dress
from rooms.kit import COMMAND, DOOR_H, DOOR_W, ENGINE, HAB, P_HALF, P_TOP, WALL, WEAPONS, door_frame, door_light, frame_corners, passage, stiffener, strap, two_tone
from rooms.registry import room

# Each deck is painted for the people who work there: command blue-grey, grey, gun-metal, and the dark
# steel of the engineers. The stripe along the wall is the deck's own colour.
STYLES = {1: COMMAND, 2: HAB, 3: WEAPONS, 4: ENGINE}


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

    POST, PROUD = 0.10, LEG + 0.015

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

    def screen(self, side, along, pic, w=0.95, z=1.22):
        self.hang(side, along, z, 'wall_screen', pic=pic, w=w, strength=1.0)
        self.reader(side, along, 'wall_screen')

    def wax(self, side, along, pic, w=1.2, h=0.8, z=1.16):
        """A black board written on in grease pencil."""
        self.hang(side, along, z, 'whiteboard', w=w, h=h, pic=pic)
        self.reader(side, along, 'whiteboard')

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
                    self.against(side, at, 'crate', z=z, turn=turn, gap=0.02, tint=CRATES[int(g.integers(len(CRATES)))], label=box_)
                else:
                    ww, hh = sizes[k]
                    self.against(side, at, 'carton', z=z, turn=turn, gap=0.03, w=ww, d=0.36, h=hh, seed=int(g.integers(99)), label=box_)
                z += sizes[k][1] + 0.002
            x += w

    def snaps(self, side, along, z, names, spread=0.19):
        """Photos and letters, taped up a little crooked."""
        n = len(names)
        for i, name in enumerate(names):
            self.poster(side, along + (i - (n - 1) / 2) * spread, z + self.g.uniform(-0.05, 0.05), name, tilt=self.g.uniform(-5, 5))

    def framed(self, side, along, z, pic, w, frame='#33393b'):
        self.hang(side, along, z, 'picture', pic=pic, w=w, frame=frame, mat='paint_worn')

    def free(self, side, along, half, z0, z1, deep=0.0):
        """Whether a stretch of wall is still bare; `deep` also minds what stands on the deck in front."""
        *_, L, at = wall_frame(self.r, side)
        c = at(along, 0)
        a, b = c - half, c + half
        if a < 0.05 or b > L - 0.05:
            return False
        if any(a < p + self.POST + 0.01 and b > p - self.POST - 0.01 for p in self.posts(side)):
            return False
        if any(a < o[1] + 0.03 and b > o[0] - 0.03 and z0 < o[3] and z1 > o[2] for o in openings(self.r, side)):
            return False
        busy = [(p, q, u, v) for p, q, u, v, _ in self.taken.get(side, [])] + (self._near(side) if deep else [])
        return not any(a < q + 0.03 and b > p - 0.03 and z0 < v + 0.02 and z1 > u - 0.02 for p, q, u, v in busy)

    def spread(self, name, z, every, start=2.0, seek=1.7, sides=('stbd', 'port'), **kw):
        """The same thing again and again along the passage, now to starboard and now to port, each time
        at the nearest bare place: telephones, lanterns, loudspeakers."""
        r = self.r
        lo, hi = build_prop(name, **kw).mesh.bounds()
        half, i, x = (hi[0] - lo[0]) / 2, 0, r.x0 + start
        while x < r.x1 - 0.5:
            for side in (sides[i % len(sides)], sides[(i + 1) % len(sides)]):
                at = next((x + s * k * 0.1 for k in range(int(seek * 10)) for s in (1, -1) if self.free(side, x + s * k * 0.1, half, z + lo[2], z + hi[2])), None)
                if at is not None:
                    self.hang(side, at, z, name, **kw)
                    break
            i += 1
            x += every

    def marks(self):
        """Every frame's number, stencilled on both of its legs."""
        r = self.r
        m = Mesh()
        for x in r.ribs:
            for y, turn in ((r.y0 + LEG + 0.0022, 0), (r.y1 - LEG - 0.0022, 180)):
                m += decal(f'fr:{min(92, max(6, round(x)))}', w=0.112).rz(turn).at(x, -y, r.z0 + 1.47)
        r.add(m)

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
        if len(m.p) and all(abs(along - q) > 0.45 for q in self.r.ribs):
            on_wall(self.r, side, along, m, z, -0.0125)


def build(deck: int) -> Room:
    _, decks = ship()
    q = next(r for r in decks[deck]['rooms'] if r['type'] == 'passage')
    x, y, w, h = q['rect']
    r = Room(q['id'], x + WALL, y, x + w - WALL, y + h, deck_z(deck), P_TOP, q['name'])
    r.deck, r.plan, r.hull_side = deck, q, None
    st = r.style = STYLES[deck]
    r.plate_top, r.mood = P_TOP, 0.85
    sides = (('stbd', y), ('port', y + h))
    r.holes = {side: [] for side, _ in sides}
    for side, yy in sides:
        for a, b, k, _ in doors_on(deck, yy):
            c = a - r.x0 if side == 'stbd' else r.x1 - a
            r.holes[side].append((c - b / 2 - 0.17, c + b / 2 + 0.17, 0, DOOR_H + 0.14, k, c, b))
    bare = BARE[deck]
    d = Along(r, bare)
    ds = [(a, side, b, k) for side, yy in sides for a, b, k, _ in doors_on(deck, yy)]
    passage(r, st, ds, y, y + h, seed=deck * 7, bare=bare)
    ends(r, deck, st)
    for side, yy in sides:
        for a, b, k, name in doors_on(deck, yy):
            sign(r, a, yy, side, name)
            plates(d, a, b, side, name)
            s = 1 if side == 'stbd' else -1
            r.ghost(slab(a - b / 2 - 0.1, -yy + s * 0.12, r.z0, a + b / 2 + 0.1, -yy + s * 0.14, r.z0 + DOOR_H + 0.1, 0))
    r.reflect_at = [(x + w * (i + 0.5) / n, y + h / 2, 1.5) for n in [max(1, round(w / 7))] for i in range(n)][:12]
    d.wear((0.12, 0.2, 0.35, 0.6)[deck - 1])
    d.marks()
    DRESS[deck](d, r)
    # What every passage has, wherever there is still room for it.
    d.spread('handset', 1.28, 11.0, 4.0, seed=deck)
    d.spread('lantern', 1.80, 8.0, 7.0)
    d.spread('horn', 2.06, 15.0, 9.0, sides=('port', 'stbd'))
    d.steel(sides=('stbd', 'port'))
    return r


def sign(r: Room, x, y, side, name) -> None:
    """The room's name, on a black band over its door."""
    d = decal(f'sign:{name}', w=1.06)
    if not len(d.p):
        return
    w, h = np.ptp(d.p[:, 0]) / 2, np.ptp(d.p[:, 2])
    m = d.at(0, -0.0085, 2.266) + slab(-w - 0.010, -0.007, 2.257, w + 0.010, 0.014, 2.275 + h, 0.002).mat('steel_dark')
    r.fix(m, x, y, 'port' if side == 'stbd' else 'stbd')


def plates(d: Along, x, wide, side, name) -> None:
    """Beside a door: on one side the plate with the room's code, at eye height, where it just fits; on
    the other the one that stands out into the passage, to be seen from afar."""
    r = d.r
    edge = wide / 2 + 0.17
    others = [q for q in doors_on(r.deck, r.y0 if side == 'stbd' else r.y1) if q[3] != name]

    def room_(s):
        """How much bare wall there is on that side of the door."""
        gaps = [abs(q - x) - 0.075 for q in r.ribs if (q - x) * s > 0] + [abs(q[0] - x) - q[1] / 2 - 0.17 for q in others if (q[0] - x) * s > 0]
        return min([9.0, (r.x1 - x if s > 0 else x - r.x0), *gaps]) - edge

    fits = sorted((room_(s), s) for s in (1, -1) if room_(s) > 0.36)
    s = fits[0][1] if fits else 1 if room_(-1) > room_(1) else -1
    if fits and f'bulls:{name}' in regions()['pictures']:
        d.label(side, x + s * (edge + 0.18), 1.52, f'bulls:{name}', 0.27)
    at = x - s * (edge + 0.040)
    r.put('blade', at, r.y0 if side == 'stbd' else r.y1, 'fwd', z=1.985, solid=False, place=name, wall=-1 if side == 'stbd' else 1)


def ends(r: Room, deck, st) -> None:
    """The bulkheads at each end: a big deck number, and the directory."""
    yc = (r.y0 + r.y1) / 2
    _, decks = ship()
    through = [d for q in decks[deck]['rooms'] for d in q.get('doors', []) if abs(d[1] - yc) < 0.3]
    top, a, t = P_TOP + 0.02, DOOR_W / 2 + 0.17, DOOR_H + 0.14
    e = P_HALF + 0.045  # a little wide, so that the corners are shut
    for x, face, s in ((r.x0, 'aft', 1), (r.x1, 'fwd', -1)):
        door = any(abs(d[0] - x) < 0.4 for d in through)
        m = Mesh()
        for p, q, z in ((-e, -a, 0), (a, e, 0), (-a, a, t)) if door else ((-e, e, 0),):
            m += slab(p, 0.034, z - 0.03, q, 0.045, top + 0.02, 0).mat('steel_dark').behind()
            m += two_tone(p, q, z, top, st, deck * 3 + s)
            if not z:
                m += slab(p, -0.006, 0, q, 0.034, 0.11, 0.005).mat('paint_worn', st.frame).worn(0.7)
        if door:
            m += frame_corners(-a, a, t, st.high) + door_frame(st) + door_light(st)
            r.ghost(slab(x - 0.14 * s - 0.01, -yc - 0.7, r.z0, x - 0.14 * s + 0.01, -yc + 0.7, r.z0 + DOOR_H + 0.1, 0))
            for k in (-1.08, 1.08):
                m += stiffener(k, 0.12, top - 0.35, st.rib)
        else:
            m += strap(0.02, 0.12, top - 0.05, st.rib)
            for k in (-1.2, -0.42, 0.42, 1.2):
                m += stiffener(k, 0.12, 0.96, st.low)
            m += decal(f'deck:{deck}', h=1.02).at(-0.70, 0.0115, 1.16)
            m += decal(f'directory:{deck}', h=0.86).at(0.72, -0.0035, 1.20) + slab(0.72 - 0.305, -0.002, 1.19, 0.72 + 0.305, 0.014, 2.07, 0.002).mat('steel_dark')
        r.wall(m.at(P_HALF, 0, 0), x, yc + s * P_HALF, face)


# ---- What stands and hangs there -----------------------------------------------------------------

# Where something stands that is higher than the handrail: (side, from, to).
BARE = {
    1: [('stbd', 32.1, 33.9), ('stbd', 59.3, 60.9), ('port', 59.2, 61.2)],
    2: [('stbd', 36.7, 38.9), ('stbd', 48.8, 50.7), ('stbd', 53.6, 55.6), ('port', 48.8, 50.7), ('port', 53.6, 55.6), ('port', 73.6, 74.9), ('port', 15.2, 17.2), ('port', 28.2, 29.2), ('stbd', 56.0, 58.0), ('stbd', 62.0, 62.9)],
    3: [('stbd', 10.3, 12.4), ('stbd', 41.6, 43.6), ('stbd', 62.7, 65.2), ('port', 10.3, 14.8), ('port', 17.5, 19.8), ('port', 36.8, 38.8), ('port', 41.6, 43.6), ('port', 53.6, 55.6), ('port', 58.5, 62.3), ('port', 72.8, 77.3), ('stbd', 77.6, 79.7), ('stbd', 39.2, 41.2)],
    4: [('port', 10.3, 12.4), ('port', 12.7, 14.8), ('port', 17.5, 19.6), ('port', 27.6, 36.4), ('port', 36.8, 38.8), ('port', 41.6, 42.9), ('port', 55.2, 58.1), ('port', 63.2, 65.6), ('stbd', 12.7, 14.8), ('stbd', 17.5, 21.9), ('stbd', 27.6, 31.6), ('stbd', 35.1, 38.8), ('stbd', 58.4, 60.0), ('stbd', 66.0, 67.6)],
}


def command(d: Along, r: Room) -> None:
    """Deck 1: the way to the bridge and the combat centre. Inspected daily, and it shows."""
    d.use(22.66, 7.52, 90, prop='sentry_post')
    d.screen('stbd', 23.3, 'watch', 1.0)
    d.hang('stbd', 24.15, 1.42, 'readiness', state=2)
    d.against('stbd', 28.0, 'bench')
    d.poster('stbd', 27.5, 1.24, 'poster:alarms')
    d.poster('stbd', 28.2, 1.22, 'poster:recognition')
    d.hang('stbd', 30.75, 1.26, 'banner', pic='flag', w=1.25, rod='#6f7577')
    a = d.tall('stbd', 33.0, 'cabinet', w=1.4, d=0.36, h=0.88, tint='#4f5a60')
    d.lay(a, 0.88, [('helmet', -0.48, 0.02, 12, dict(tint='#4a545c')), ('papers', 0.05, 0.0, 8, dict(n=4, seed=3)), ('clipboard', 0.42, 0.02, -12, dict(seed=2))])
    d.framed('stbd', 33.0, 1.30, 'map:reach', 1.05)
    d.hang('stbd', 36.25, 0, 'intercom')
    d.label('stbd', 37.95, 1.46, 'sign:builder', 0.42)
    d.against('stbd', 40.4, 'bench')
    d.board('stbd', 40.4, 1.22, w=1.3, h=0.75, seed=11)
    d.hang('stbd', 43.35, 1.60, 'helmets', n=3, tint='#4a545c', lamp=0, seed=5)
    d.hang('stbd', 47.25, 0, 'coat_hooks', n=4, seed=6, tints='#2f3a45|#39434d|#26313b')
    d.hang('stbd', 48.5, 1.86, 'clock')
    d.poster('stbd', 52.45, 1.22, 'poster:orders')
    d.against('stbd', 54.8, 'bench')
    d.hang('stbd', 54.8, 1.22, 'litter')
    d.poster('stbd', 57.8, 1.22, 'poster:ranks')
    a = d.tall('stbd', 60.1, 'cabinet', w=1.1, d=0.38, h=0.90, tint='#4f5a60')
    d.lay(a, 0.90, [('urn', -0.30, 0.0, 0, dict(label='label:coffee')), ('mug', 0.02, -0.04, 30, dict(full=0)), ('mug', 0.14, 0.06, 80, dict(full=0)), ('mug', 0.24, -0.07, 200, dict(full=0)), ('clipboard', 0.44, 0.02, 14, dict(seed=5))])
    d.poster('stbd', 60.1, 1.42, 'label:mug', 0.27)
    # Port side.
    d.board('port', 25.55, 1.20, w=1.0, h=0.72, seed=21)
    d.wax('port', 28.97, 'board:3', 0.74, 0.50, 1.30)
    d.hang('port', 30.2, 0, 'oxygen_mask')
    d.hang('port', 31.35, 0, 'intercom')
    d.screen('port', 33.0, 'ship', 0.9)
    d.against('port', 38.3, 'foot_locker', tint='#4a545c', seed=4)
    d.poster('port', 37.6, 1.22, 'poster:signals')
    d.snaps('port', 41.25, 1.38, ['drawing:1', 'photo:4'], 0.30)
    d.label('port', 45.1, 1.18, 'arrow:stairs:right', 0.62)
    d.label('port', 48.42, 1.16, 'directory:1', 0.42)
    d.against('port', 52.75, 'duffel', tint='#39434d', seed=4)
    d.poster('port', 52.45, 1.24, 'poster:talk')
    d.against('port', 55.7, 'laundry_cart', seed=5, tint='#a9aca4')
    d.tall('port', 60.2, 'repair_locker', n=1, w=1.25, tint='#4f5a60')


def living(d: Along, r: Room) -> None:
    """Deck 2: where most of the crew sleep and eat, between watches."""
    # Forward: sickbay's waiting corner, the wall of photographs by the quiet room, the laundry.
    d.hang('stbd', 11.2, 1.0, 'litter')
    d.against('stbd', 13.3, 'bench')
    d.poster('stbd', 12.85, 1.24, 'poster:bleeding')
    d.poster('stbd', 13.65, 1.22, 'poster:sleep')
    d.hang('stbd', 14.55, 0, 'defib')
    d.label('port', 11.2, 1.30, 'sign:quiet', 0.42)
    d.poster('port', 14.3, 1.24, 'poster:hatch')
    d.hang('port', 16.18, 0.62, 'photo_wall', w=1.95, h=1.42, seed=3)
    d.against('port', 17.30, 'sack', tint='#8b8776', seed=1)
    d.against('port', 18.12, 'laundry_cart', seed=9, tint='#a9aca4')
    d.board('stbd', 18.55, 1.14, w=1.8, h=0.86, seed=31)
    d.snaps('stbd', 19.98, 1.40, ['drawing:2', 'photo:4'], 0.31)
    d.poster('stbd', 21.02, 1.22, 'poster:section')
    d.poster('stbd', 21.60, 1.25, 'poster:talk', tilt=1.2)
    d.label('port', 21.3, 1.16, 'directory:2', 0.42)
    d.wax('stbd', 23.4, 'board:watch', 1.2, 0.8)
    d.hang('port', 25.4, 1.60, 'helmets', n=3, tint='#54574a|#5b6365', lamp=0, seed=7)
    d.poster('stbd', 27.4, 1.22, 'poster:recruit')
    # The washroom has just been mopped.
    d.against('port', 28.45, 'bucket', gap=0.02)
    d.against('port', 28.95, 'broom')
    d.hang('stbd', 28.65, 0, 'coat_hooks', n=4, seed=3)
    d.wax('stbd', 30.25, 'board:menu', 1.2, 0.8)
    d.against('port', 32.65, 'boot_rack', n=6, seed=3, mixed=0)
    d.hang('port', 32.65, 0, 'coat_hooks', n=6, seed=12)
    d.poster('port', 30.25, 1.24, 'poster:strap-it')
    # Outside the mess: water, a place to queue, and what the ship wants you to know while you do.
    d.against('stbd', 35.4, 'bench')
    d.poster('stbd', 35.0, 1.22, 'poster:water')
    d.poster('stbd', 35.62, 1.25, 'poster:signals', tilt=-1.0)
    d.tall('stbd', 37.2, 'scuttlebutt')
    d.screen('stbd', 38.2, 'watch', 0.8)
    d.against('stbd', 40.1, 'bench')
    d.poster('stbd', 39.7, 1.24, 'poster:ranks')
    d.poster('stbd', 40.4, 1.22, 'poster:orders', tilt=0.8)
    d.against('stbd', 36.41, 'bin', gap=0.04)
    d.against('port', 37.15, 'duffel', seed=2)
    d.against('port', 37.98, 'duffel', tint='#6a6450', seed=3)
    d.poster('port', 37.2, 1.22, 'poster:alarms')
    d.snaps('port', 38.2, 1.36, ['photo:5', 'photo:13', 'photo:16', 'photo:2'], 0.19)
    d.against('port', 40.1, 'bench')
    d.poster('port', 39.75, 1.22, 'poster:suit')
    d.snaps('port', 40.62, 1.36, ['drawing:3', 'photo:8'], 0.28)
    d.hang('port', 42.1, 0, 'towel_hung')
    d.board('stbd', 45.35, 1.18, w=1.15, h=0.74, seed=41)
    d.against('stbd', 45.2, 'foot_locker', tint='#5b6365', seed=3)
    d.label('port', 45.35, 1.16, 'directory:2', 0.42)
    d.against('stbd', 47.3, 'bench')
    d.poster('stbd', 47.0, 1.24, 'poster:weapon')
    d.poster('stbd', 48.2, 1.36, 'photo:10', tilt=3)
    # Galley and food stores: deliveries.
    d.shelf('stbd', 49.75, [['crate', 'crate', 'crate'], ['big', 'carton'], ['crate', 'carton']], seed=3)
    d.tall('port', 49.75, 'net_stow', w=1.65, h=1.45, seed=5)
    d.label('port', 52.93, 1.28, 'label:cold', 0.26)
    d.shelf('port', 54.55, [['crate', 'big'], ['crate', 'crate'], ['carton']], seed=9)
    d.against('stbd', 54.1, 'jerrycan', tint='#6a6450')
    d.against('stbd', 54.5, 'jerrycan', tint='#6a6450')
    d.shelf('stbd', 55.1, [['crate', 'crate']], seed=14)
    d.poster('stbd', 54.3, 1.24, 'poster:hatch')
    # Petty officers' berthing and the gym.
    d.against('stbd', 57.05, 'boot_rack', n=5, seed=8, mixed=0)
    d.hang('stbd', 57.05, 0, 'coat_hooks', n=5, seed=22)
    d.poster('port', 56.35, 1.22, 'poster:section', tilt=-1.5)
    d.against('port', 57.3, 'kettlebells', gap=0.05)
    d.against('port', 59.1, 'bench', w=1.3)
    d.hang('port', 59.25, 0, 'towel_hung', dz=0.1)
    d.against('stbd', 61.2, 'bench')
    d.poster('stbd', 60.75, 1.22, 'poster:sleep')
    d.poster('stbd', 61.45, 1.24, 'poster:strap-it', tilt=1.0)
    d.against('stbd', 62.45, 'sack', tint='#5a5c47', seed=5, h=0.72)
    d.hang('port', 62.5, 1.60, 'helmets', n=2, tint='#54574a|#5b6365', lamp=0, seed=9)
    d.board('stbd', 64.25, 1.16, w=1.3, h=0.8, seed=51)
    d.against('stbd', 63.8, 'boots', seed=5)
    d.against('stbd', 64.2, 'boots', seed=6)
    d.against('stbd', 66.35, 'boot_rack', n=4, seed=17, mixed=0)
    d.against('port', 64.3, 'bench')
    d.poster('port', 64.3, 1.24, 'poster:recognition')
    d.label('port', 68.35, 1.16, 'directory:2', 0.42)
    # The recreation space's end.
    d.poster('port', 69.2, 1.22, 'poster:recruit')
    d.poster('port', 69.82, 1.24, 'poster:water')
    d.against('stbd', 71.75, 'bench')
    d.hang('stbd', 71.75, 1.22, 'litter')
    d.tall('port', 74.25, 'repair_locker', n=2, w=1.15)
    d.against('port', 76.25, 'bench')
    d.poster('port', 75.85, 1.22, 'poster:talk')
    d.poster('port', 76.55, 1.24, 'poster:suit', tilt=-1.0)
    d.framed('stbd', 74.15, 1.36, 'art:ship', 0.95)
    d.against('stbd', 78.55, 'bench', w=1.3)
    d.board('stbd', 78.55, 1.20, w=1.1, h=0.74, seed=61)
    d.against('port', 79.2, 'foot_locker', seed=9)


def weapons(d: Along, r: Room) -> None:
    """Deck 3: everything that goes bang, the cutter, and the marines."""
    d.shelf('stbd', 11.35, [['ammo', 'ammo', 'ammo'], ['ammo', 'ammo']], seed=2)
    d.label('stbd', 12.95, 1.40, 'label:weapons', 0.28)
    d.hang('stbd', 14.0, 1.60, 'helmets', n=4, tint='#54574a', lamp=0, seed=4)
    d.against('stbd', 13.7, 'duffel', seed=5)
    d.hang('stbd', 15.45, 0, 'oxygen_mask')
    d.screen('stbd', 16.6, 'weapons', 1.0)
    d.tall('port', 12.6, 'net_stow', w=2.0, h=1.5, seed=7)
    d.shelf('port', 14.2, [['crate', 'crate']], seed=8)
    d.tall('port', 18.65, 'gas_bottles', n=3, seed=2)
    d.label('port', 19.4, 1.35, 'label:gas', 0.22)
    d.label('port', 21.3, 1.16, 'directory:3', 0.42)
    d.poster('stbd', 20.6, 1.22, 'poster:strap-it')
    d.against('stbd', 21.35, 'jerrycan')
    d.board('stbd', 23.3, 1.16, w=1.3, h=0.8, seed=61)
    d.against('stbd', 25.8, 'boot_rack', n=6, seed=23, mixed=0)
    d.hang('stbd', 25.8, 0, 'coat_hooks', n=6, seed=31, tints='#4f503f|#39434d|#5b5c4c')
    d.against('stbd', 27.75, 'duffel', tint='#6a6450', seed=8)
    d.snaps('stbd', 27.8, 1.36, ['photo:6', 'photo:15', 'photo:3'], 0.18)
    # The hangar's side: flight gear, and hazard paint where the trolleys come out.
    d.hang('port', 25.75, 1.60, 'helmets', n=5, tint='#b9b4a2|#8a7a4a|#b9b4a2', seed=9)
    d.against('port', 25.4, 'chocks', gap=0.06, turn=90)
    d.shelf('port', 27.75, [['crate'], ['crate']], seed=21)
    d.screen('port', 30.1, 'airlock', 1.05, 1.18)
    d.hang('port', 32.3, 0, 'oxygen_mask')
    d.hang('port', 33.1, 0, 'defib')
    d.hazard(33.95, 8.75, 36.05, 9.86, 0.11)
    d.against('stbd', 32.75, 'bench')
    d.poster('stbd', 32.4, 1.22, 'poster:recognition')
    d.poster('stbd', 33.1, 1.24, 'poster:suit')
    d.screen('stbd', 35.15, 'scope', 0.9)
    d.shelf('port', 37.8, [['crate', 'crate'], ['crate', 'big'], ['big']], seed=33)
    d.shelf('stbd', 40.2, [['ammo', 'ammo'], ['ammo', 'ammo', 'ammo']], seed=12)
    d.tall('stbd', 42.6, 'lockers', n=6, w=0.31, d=0.38, h=1.8, seed=4)
    d.tall('port', 42.6, 'gas_bottles', n=4, seed=6)
    d.label('port', 45.3, 1.16, 'directory:3', 0.42)
    # The marines' half.
    d.poster('stbd', 46.75, 1.22, 'poster:weapon')
    d.hang('stbd', 47.8, 0, 'intercom')
    d.hang('stbd', 49.75, 1.60, 'field_kit', n=3, seed=14)
    d.against('stbd', 48.75, 'foot_locker', seed=11, w=0.7)
    d.wax('stbd', 52.1, 'board:2', 1.2, 0.8)
    d.label('port', 49.7, 1.38, 'label:weapons', 0.30)
    d.shelf('port', 49.75, [['ammo', 'ammo'], ['ammo']], seed=15)
    d.shelf('port', 54.6, [['big', 'carton'], ['crate', 'crate', 'crate'], ['carton', 'carton']], seed=17)
    d.against('stbd', 54.6, 'bench')
    d.poster('stbd', 54.1, 1.22, 'poster:recruit')
    d.snaps('stbd', 55.0, 1.36, ['photo:11', 'photo:7'], 0.2)
    d.board('stbd', 57.1, 1.16, w=1.3, h=0.8, seed=71)
    d.against('stbd', 59.5, 'boot_rack', n=6, seed=29, mixed=0.0)
    d.hang('stbd', 59.5, 0, 'coat_hooks', n=6, seed=41, tints='#4f503f|#5b5c4c')
    d.against('stbd', 61.5, 'ammo_crate', seed=6)
    d.tall('stbd', 63.95, 'lockers', n=7, w=0.33, d=0.38, h=1.8, tint='#585a4c', seed=8)
    d.shelf('port', 59.5, [['crate', 'big'], ['big', 'big'], ['crate', 'crate']], seed=19)
    d.shelf('port', 61.55, [['crate', 'crate', 'carton'], ['carton', 'carton']], seed=25)
    d.label('port', 68.2, 1.16, 'directory:3', 0.42)
    d.hang('port', 69.35, 0, 'oxygen_mask')
    # Damage control: whatever the next bad day needs, by the door.
    d.hang('stbd', 71.4, 1.60, 'helmets', n=5, tint='#b9b4a2|#8a7a4a', seed=21)
    d.hang('stbd', 71.4, 0.32, 'shoring', n=6, L=2.0, seed=3)
    d.label('stbd', 74.55, 1.36, 'sign:restricted', 0.42)
    d.tall('port', 73.9, 'repair_locker', n=3, w=1.25)
    d.tall('port', 76.2, 'gas_bottles', n=4, seed=11)
    d.shelf('stbd', 78.6, [['crate', 'crate'], ['big', 'carton'], ['crate']], seed=27)
    d.against('port', 78.6, 'barrier', w=1.0, gap=0.02)


def engines(d: Along, r: Room) -> None:
    """Deck 4: the engineers' own street, always half taken apart."""
    d.screen('stbd', 11.4, 'air', 0.95)
    for x, t in ((13.2, '#4d5a60'), (13.76, '#7d6a34'), (14.32, '#4d5a60')):
        d.against('stbd', x, 'drum', tint=t, r=0.24, h=0.78)
    d.label('stbd', 16.98, 1.34, 'label:hearing', 0.26)
    d.shelf('port', 11.35, [['crate', 'crate'], ['big', 'big'], ['crate']], seed=2)
    d.tall('port', 13.75, 'gas_bottles', n=4, seed=3)
    for x in (15.6, 16.3):
        d.hang('port', x, 0, 'breakers', seed=int(x * 10))
    d.label('port', 16.85, 1.36, 'label:danger-hv', 0.24)
    d.tall('port', 18.55, 'tool_cart', tint='#4a5a66', seed=4)
    d.label('port', 21.3, 1.16, 'directory:4', 0.42)
    d.tall('stbd', 18.5, 'net_stow', w=1.7, h=1.4, seed=6)
    d.tall('stbd', 20.9, 'bucket', gap=0.02)
    d.tall('stbd', 21.4, 'broom')
    d.board('stbd', 23.3, 1.16, w=1.3, h=0.8, seed=81)
    d.label('stbd', 25.45, 1.34, 'label:eyes', 0.24)
    d.tall('stbd', 28.4, 'welding_cart')
    d.tall('stbd', 30.6, 'gas_bottles', n=4, seed=8)
    # Somebody has had this panel off since Tuesday.
    d.hang('port', 33.05, 0.95, 'open_hatch', seed=5)
    d.put('work_lamp', 32.05, 9.50, 'aft', h=1.45)
    d.put('toolbox', 32.62, 9.70, 'stbd', open=1, seed=6)
    d.put('tools', 33.75, 9.40, 'stbd', n=4, seed=3)
    d.put('barrier', 31.35, 9.52, 'fwd', w=0.9)
    d.put('barrier', 34.75, 9.52, 'aft', w=0.9)
    d.put('cable_reel', 35.75, 9.62, 'stbd')
    d.shelf('port', 37.8, [['crate', 'big'], ['crate', 'crate'], ['carton', 'carton']], seed=9)
    d.against('port', 40.2, 'bench')
    d.hang('port', 40.2, 1.16, 'whiteboard', w=1.2, h=0.8, pic='board:1')
    d.reader('port', 40.9, 'whiteboard', 0.95)
    d.tall('port', 42.25, 'lockers', n=4, w=0.31, d=0.40, h=1.8, tint='#6d6447', seed=6)
    d.poster('port', 43.6, 1.22, 'poster:hatch')
    d.label('port', 45.35, 1.16, 'directory:4', 0.42)
    # The watch's corner: kettle, boots, overalls.
    a = d.tall('stbd', 35.75, 'cabinet', w=1.1, d=0.40, h=0.90)
    d.lay(a, 0.90, [('urn', -0.32, 0.0, 0, dict(label='label:tea')), ('mug', 0.0, -0.05, 40, dict(full=0)), ('mug', 0.12, 0.05, 100, dict(full=0)), ('mug', 0.25, -0.06, 10, dict(full=0)), ('radio', 0.42, 0.06, -10, {})])
    d.poster('stbd', 35.75, 1.44, 'label:mug', 0.27)
    d.tall('stbd', 37.8, 'lockers', n=6, w=0.32, d=0.40, h=1.8, tint='#6d6447', seed=11)
    d.against('stbd', 40.2, 'boot_rack', n=6, seed=37, mixed=0)
    d.hang('stbd', 40.2, 0, 'coat_hooks', n=6, seed=51, tints='#8a6a3a|#5f5e4e|#4a4d44')
    d.hang('stbd', 41.97, 1.60, 'helmets', n=3, tint='#8a7a4a|#b9b4a2', seed=8)
    d.label('stbd', 44.75, 1.34, 'label:hearing', 0.26)
    d.hang('stbd', 45.5, 0, 'oxygen_mask')
    d.screen('stbd', 47.35, 'reactor', 1.05, 1.18)
    d.against('stbd', 49.8, 'bench')
    d.board('stbd', 52.2, 1.16, w=1.2, h=0.78, seed=91)
    d.label('stbd', 54.35, 1.34, 'label:radiation', 0.28)
    d.hazard(54.9, 7.12, 57.1, 8.05, 0.11)
    for x in (49.35, 50.0):
        d.hang('port', x, 0, 'breakers', seed=int(x * 10))
    d.label('port', 50.55, 1.36, 'label:danger-hv', 0.24)
    d.put('rope', 53.95, 9.62, 'stbd', seed=3, tint='#1f2224')
    d.against('port', 54.5, 'toolbox', tint='#6d6447', seed=9)
    for x, t in ((55.75, '#4d5a60'), (56.3, '#4d5a60')):
        d.against('port', x, 'drum', tint=t, r=0.24, h=0.78)
    d.tall('port', 57.45, 'tool_cart', tint='#5f5e4e', seed=8)
    d.shelf('stbd', 59.15, [['crate', 'crate'], ['big']], seed=12)
    d.screen('stbd', 61.5, 'jump', 1.0, 1.18)
    d.label('stbd', 63.7, 1.34, 'label:rotating', 0.26)
    d.tall('port', 64.4, 'gas_bottles', n=5, seed=13)
    d.tall('stbd', 66.8, 'tool_cart', tint='#7d6a34', seed=12)


DRESS = {1: command, 2: living, 3: weapons, 4: engines}

for k in range(1, 5):
    room(f'passage-{k}')(lambda k=k: build(k))
