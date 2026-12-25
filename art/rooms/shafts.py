"""The two stairwells and the lift car. A stairwell is one tall room: from each deck's landing the
left-hand flight goes up and the right-hand flight goes down."""
from __future__ import annotations

import copy
from dataclasses import replace

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, cyl, extrude, pipe, rrect, slab
from kit.parts import rivets, tubes
from kit.scene import Room
from rooms.base import ceiling, deck_z, floor, on_wall, ship, wall
from rooms.kit import COMMAND, DOOR_H, DOOR_W, ENGINE, HAB, WALL, WEAPONS, door_frame, frame_corners, strap
from rooms.registry import room

STYLE = {1: COMMAND, 2: HAB, 3: WEAPONS, 4: ENGINE}
EDGE = '#85763c'  # the paint on every tread's edge, or what is left of it
WIDE = 1.3  # of the opening from the passage
RISE, GOING, STEPS = 0.175, 0.26, 10  # one flight


def stairs(shaft_id: str) -> Room:
    s, _ = ship()
    q = next(k for k in s['shafts'] if k['id'] == shaft_id)
    x, y, w, h = q['rect']
    top, low = min(q['decks']), max(q['decks'])
    r = Room(shaft_id, x + WALL, y + WALL, x + w - WALL, y + h - WALL, deck_z(low), (low - top) * s['deckHeight'] + 2.8, q['name'])
    r.deck, r.plan, r.hull_side = low, {'id': shaft_id, 'doors': []}, None
    X0, X1, Y0, Y1 = r.x0, r.x1, r.y0, r.y1
    xm = (X0 + X1) / 2
    storey = s['deckHeight']
    ox = q['opening'][0]
    land = Y0 + 1.02  # the near landing ends here, and the flights begin
    far = land + GOING * (STEPS - 1)
    gap = 0.05  # half the slot between the flights
    frame = '#4b5457'

    for d in range(low, top - 1, -1):  # walls, storey by storey, each in its deck's colours
        k = copy.copy(r)
        k.z0, k.h = deck_z(d), storey if d > top else 2.8
        c = ox - X0
        k.holes = {'stbd': [(c - WIDE / 2 - 0.17, c + WIDE / 2 + 0.17, 0, DOOR_H + 0.14, 'open', c, WIDE)]}
        st = STYLE[d]
        for i, side in enumerate(('stbd', 'port', 'fwd', 'aft')):
            wall(k, side, st, d * 40 + i, pilasters=False)
            for yy in (Y0 + 1.08, Y0 + 2.28, Y0 + 3.45) if i > 1 else ():
                on_wall(k, side, yy, strap(0, 0.12, k.h - 0.30, st.rib), 0)
        z = k.z0
        # The way on in the wall between the well and the passage.
        r.add(slab(ox - WIDE / 2 - 0.05, -Y0 - 0.02, z - 0.06, ox + WIDE / 2 + 0.05, -(y - 0.02), z - 0.0005, 0).mat('steel_dark'))
        r.ghost(slab(ox - WIDE / 2 - 0.1, -y - 0.02, z, ox + WIDE / 2 + 0.1, -y + 0.02, z + DOOR_H + 0.1, 0))
        # Lights: a guarded tube over the far landing, one over the near; red at night.
        for yy, zz in ((Y1, z + 2.66), (Y0, z + 2.62)):
            port = yy > (Y0 + Y1) / 2
            sgn = -1 if port else 1
            r.add(tubes(0.80, st.light, st.night).ry(90).rz(180 if port else 0).at(xm + (0.40 if port else -0.40), -yy - sgn * 0.004, zz))
            r.lamp((xm, yy + sgn * 0.10, zz - r.z0), (0.36, 0, 0), (0, 0, 0.035 * sgn), st.light, 54, 0)
            r.lamp((xm, yy + sgn * 0.10, zz - r.z0), (0.36, 0, 0), (0, 0, 0.035 * sgn), st.night, 30, 1)
        k.h = 2.8
        on_wall(k, 'port', xm, decal(f'deck:{d}', h=0.70), 1.82)
        side, face = ('fwd', 'aft') if d % 2 else ('aft', 'fwd')
        on_wall(k, side, Y0 + 0.62, decal(f'directory:{d}', h=0.72).at(0, -0.004, 0) + slab(-0.255, -0.0025, -0.008, 0.255, 0.014, 0.728, 0.002).mat('steel_dark'), 1.25)
        other = X1 if side == 'fwd' else X0
        r.put('lantern', other, Y0 + 0.36, 'fwd' if side == 'fwd' else 'aft', z=z - r.z0 + 1.72, solid=False)
        if d in (low, top):
            r.put('handset', other, Y0 + 0.72, 'fwd' if side == 'fwd' else 'aft', z=z - r.z0 + 1.28, solid=False, seed=d)
    k = copy.copy(r)
    k.z0, k.h = deck_z(top), 2.8
    ceiling(k, STYLE[top], 9, lights=[], beams=False)
    k = copy.copy(r)
    floor(k, replace(STYLE[low], floor='plate'), 'plate')

    # Landings: near ones level with each deck, far ones half way between.
    m = Mesh()
    for d in range(low, top - 1, -1):
        z = deck_z(d) - r.z0
        if d < low:
            m += slab(X0, -land, z - 0.05, X1, -Y0, z, 0.003).mat('plate')
            m += slab(X0, -land - 0.004, z - 0.24, X1, -land + 0.05, z - 0.045, 0.006).mat('paint_worn', frame).worn(0.8)
            r.floors.append((X0, Y0, X1, land, z))
            r.solids.append((X0, Y0, deck_z(d) - 0.24, X1, land, deck_z(d)))
        else:
            r.floors.append((X0, Y0, X1, Y1, 0.0))
        if d > top:
            zz = z + storey / 2
            m += slab(X0, -Y1, zz - 0.05, X1, -far, zz, 0.003).mat('plate')
            m += slab(X0, -far - 0.05, zz - 0.24, X1, -far + 0.004, zz - 0.045, 0.006).mat('paint_worn', frame).worn(0.8)
            r.floors.append((X0, far, X1, Y1, zz))
            r.solids.append((X0, far, r.z0 + zz - 0.24, X1, Y1, r.z0 + zz))
            for up, xa, xb in ((True, X0 + 0.03, xm - gap), (False, xm + gap, X1 - 0.03)):
                za = z if up else zz
                for i in range(STEPS - 1):
                    yy = land + GOING * i if up else far - GOING * (i + 1)
                    t = za + RISE * (i + 1)
                    m += slab(xa, -(yy + GOING + 0.02), t - 0.035, xb, -(yy - 0.0), t, 0.004).mat('plate')
                    ny = yy if up else yy + GOING
                    m += slab(xa, -ny - 0.016, t - 0.036, xb, -ny + 0.016, t + 0.0012, 0.002).mat('paint_worn', EDGE).worn(1)
                    r.solids.append((xa, yy, r.z0 + t - 0.035, xb, yy + GOING, r.z0 + t))
                r.ramps.append((xa, land, xb, far, za, za + storey / 2, 'y') if up else (xa, land, xb, far, za + storey / 2, za, 'y'))
    r.add(m.at(0, 0, r.z0), lit='atlas', density=18)

    # Strings, posts and rails.
    s2 = Mesh()
    for d in range(low, top, -1):
        z = deck_z(d) - r.z0
        zz = z + storey / 2
        for up, xs in ((True, (X0 + 0.02, xm - gap + 0.01)), (False, (xm + gap - 0.01, X1 - 0.02))):
            a, b = (land, z), (far, zz)
            if not up:
                a, b = (far, zz), (land, zz + storey / 2)
            for i, xx in enumerate(xs):
                n = 6
                pts = [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(n + 1)]
                for (y0, z0), (y1, z1) in zip(pts[:-1], pts[1:]):
                    q4 = np.array([[xx - 0.012, -y0, z0 - 0.20], [xx + 0.012, -y0, z0 - 0.20], [xx + 0.012, -y0, z0 + 0.09], [xx - 0.012, -y0, z0 + 0.09], [xx - 0.012, -y1, z1 - 0.20], [xx + 0.012, -y1, z1 - 0.20], [xx + 0.012, -y1, z1 + 0.09], [xx - 0.012, -y1, z1 + 0.09]])
                    s2 += _hexa(q4, flip=y1 < y0).mat('paint_worn', frame).worn(0.8)
                inner = (i == 1) if up else (i == 0)
                rail = [(xx, -a[0], a[1] + 0.93), (xx, -b[0], b[1] + 0.93)]
                if inner:
                    s2 += pipe([(xx, -a[0], a[1]), *rail, (xx, -b[0], b[1])], 0.019, 0.07, 9).mat('steel')
                    s2 += pipe([(xx, -a[0], a[1] + 0.48), (xx, -b[0], b[1] + 0.48)], 0.010, 0, 7).mat('steel')
                    for j in (1, 2):
                        f = j / 3
                        s2 += cyl(0.012, 0.92, 8).at(xx, -(a[0] + (b[0] - a[0]) * f), a[1] + (b[1] - a[1]) * f).mat('steel')
                    r.solids.append((xx - 0.02, min(a[0], b[0]), r.z0 + min(a[1], b[1]), xx + 0.02, max(a[0], b[0]), r.z0 + max(a[1], b[1]) + 0.93))
                else:
                    off = 0.05 if up else -0.05
                    s2 += pipe([(p[0] + off, p[1], p[2]) for p in rail], 0.019, 0, 9).mat('steel')
                    for j in (1, 3, 5):
                        f = j / 6
                        yy, z1 = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f + 0.93
                        s2 += pipe([(xx, -yy, z1 - 0.06), (xx + off, -yy, z1 - 0.05), (xx + off, -yy, z1)], 0.008, 0.02, 6).mat('steel')
    # A guard rail where the top landing looks down into the well, on the side with no way up.
    zt = deck_z(top) - r.z0
    s2 += pipe([(X0 + 0.04, -land + 0.03, zt), (X0 + 0.04, -land + 0.03, zt + 0.98), (xm - gap, -land + 0.03, zt + 0.98), (xm - gap, -land + 0.03, zt)], 0.019, 0.07, 9).mat('steel')
    s2 += pipe([(X0 + 0.04, -land + 0.03, zt + 0.5), (xm - gap, -land + 0.03, zt + 0.5)], 0.010, 0, 7).mat('steel')
    r.solids.append((X0, land - 0.05, r.z0 + zt, xm, land, r.z0 + zt + 1.0))
    r.add(s2.at(0, 0, r.z0))
    # Pipes all the way up one corner, and what gets kept under stairs.
    p = Mesh()
    H = r.h
    for i, (rad, tint) in enumerate(((0.045, '#5f6a68'), (0.035, '#7d6a34'), (0.03, '#7d8583'))):
        px, py = X1 - 0.08 - i * 0.11, Y1 - 0.075
        n = int(H / 1.75)
        for j in range(n):
            p += cyl(rad, H / n, 12, 0).at(px, -py, j * H / n).mat('paint_worn', tint)
            p += cyl(rad + 0.012, 0.03, 12, 0.004).at(px, -py, j * H / n + 0.9).mat('steel_dark')
    r.add(p.at(0, 0, r.z0))
    r.put('crate', xm + 0.45, Y1 - 0.35, 'stbd', w=0.6, d=0.42, h=0.34, label='box:7')
    r.put('broom', X0 + 0.10, Y1 - 0.12, 'aft')
    r.put('bucket', xm - 0.35, Y1 - 0.40, 'stbd')
    r.reflect_at = [(xm, Y0 + 0.55, deck_z(d) - r.z0 + 1.5) for d in q['decks']]
    r.mood = 0.85
    print(f'  {r.id}: {len(r.placed)} things, {len(r.ramps)} flights')
    return r


def _hexa(q, flip=False) -> Mesh:
    """A box from its eight corners (bottom ring then the matching ring at the other end)."""
    q = np.asarray(q, float)
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (1, 5, 6, 2), (0, 3, 7, 4)]
    p, t, uv = [], [], []
    for f in faces:
        i = len(p)
        c = q[list(f)]
        p += list(c)
        e = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
        uv += [(0, 0), (e[0], 0), (e[0], e[1]), (0, e[1])]
        t += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    t = np.array(t)
    m = Mesh(np.array(p), None, np.array(uv), t)
    # Outward: the middle of the box lies behind every face.
    mid = q.mean(0)
    a, b, c = m.p[t[:, 0]], m.p[t[:, 1]], m.p[t[:, 2]]
    n = np.cross(b - a, c - a)
    bad = ((a - mid) * n).sum(1) < 0
    m.t = np.where(bad[:, None], t[:, ::-1], t)
    return m.smooth(20)


@room('ladder-fwd')
def ladder_fwd():
    return stairs('ladder-fwd')


@room('ladder-aft')
def ladder_aft():
    return stairs('ladder-aft')


@room('lift')
def lift():
    """The car, built where it waits on deck 1. The game moves it, light and all."""
    s, _ = ship()
    q = next(k for k in s['shafts'] if k['id'] == 'lift')
    x, y, w, h = q['rect']
    r = Room('lift', x + WALL, y + WALL, x + w - WALL, y + h - WALL, deck_z(min(q['decks'])), 2.36, q['name'])
    r.deck, r.plan, r.hull_side = 1, {'id': 'lift', 'doors': [[q['opening'][0], q['opening'][1]]]}, None
    X0, X1, Y0, Y1, z = r.x0, r.x1, r.y0, r.y1, r.z0
    st = r.style = HAB
    W, D = X1 - X0, Y1 - Y0
    # Walls: riveted plate, kicked and scraped by every trolley since it was built, and a rail.
    for side, L in (('port', W), ('fwd', D), ('aft', D)):
        m = slab(-0.05, 0.03, 0, L + 0.05, 0.05, r.h, 0).mat('steel_dark').behind()  # past the ends: shut corners
        n = 2
        for i in range(n):
            a, b = L * i / n + 0.004, L * (i + 1) / n - 0.004
            m += slab(a, 0.0, 0.10, b, 0.035, 0.98, 0.004).mat('plate')
            m += slab(a, 0.0, 1.00, b, 0.035, 2.20, 0.004).mat('hull', st.high).uvs(shift=(i * 0.7 + len(side), i * 0.4)).worn(0.7)
            zs = np.linspace(1.05, 2.15, 9)
            m += rivets([(a + 0.035, v) for v in zs] + [(b - 0.035, v) for v in zs], tint=st.high)
        m += slab(0, 0.004, 0, L, 0.04, 0.095, 0.004).mat('steel_dark') + slab(0, -0.004, 2.205, L, 0.04, r.h, 0.004).mat('paint_worn', st.rib)
        fx, fy, face = {'port': (X1, Y1, 'stbd'), 'fwd': (X0, Y1, 'aft'), 'aft': (X1, Y0, 'fwd')}[side]
        r.wall(m, fx, fy, face)
        rail = pipe([(0.10, 0.0, 0), (0.10, -0.05, 0), (L - 0.10, -0.05, 0), (L - 0.10, 0.0, 0)], 0.016, 0.03, 9).mat('steel')
        r.add(rail.rz({'port': 180, 'fwd': 90, 'aft': -90}[side]).at(fx, -fy, z + 0.99))
    # The front: its door frame, and the button panel beside it.
    c = q['opening'][0] - X0
    m = Mesh()
    for a, b in ((0, c - DOOR_W / 2 - 0.17), (c + DOOR_W / 2 + 0.17, W)):
        if b - a > 0.02:
            m += slab(a, 0.0, 0.0, b, 0.035, r.h, 0.005).mat('steel').worn(0.4)
    m += slab(c - DOOR_W / 2 - 0.17, 0.0, DOOR_H + 0.14, c + DOOR_W / 2 + 0.17, 0.035, r.h, 0.005).mat('steel')
    m += door_frame(st, deep=WALL / 2).at(c, 0, 0) + frame_corners(c - DOOR_W / 2 - 0.17, c + DOOR_W / 2 + 0.17, DOOR_H + 0.14, st.high)
    r.wall(m, X0, Y0, 'port')
    p = extrude(rrect(0.19, 0.64, 0.012, 2), 0.014, 0.003).rx(90).mat('paint_worn', st.frame).worn(0.8)
    p += rivets([(a * 0.080, b * 0.305) for a in (-1, 1) for b in (-1, 1)], 0.007, 0.004, '#9a9d9c', 'steel').at(0, -0.014, 0)
    decks = sorted(q['decks'])
    for i, d in enumerate(decks):
        zz = 0.17 - i * 0.115
        p += cyl(0.030, 0.012, 20, 0.003).rx(90).at(-0.028, -0.010, zz).mat('plastic', '#e9e6da')
        p += decal(f'number:{d}', h=0.032).at(-0.028, -0.0235, zz - 0.016)
        p += cyl(0.0335, 0.004, 20, 0).rx(90).at(-0.028, -0.012, zz).glow('#ffb45a', 2.2, 'always')
    p += slab(-0.055, -0.016, 0.235, 0.055, -0.008, 0.285, 0.002).mat('plastic', '#141618')
    on_wall(r, 'aft', Y0 + 0.42, p, 1.32, 0.0)
    r.ghost(slab(X0, -Y0 - 0.0, z, X1, -Y0 + 0.02, z + r.h, 0))
    # Floor, ceiling and one round lamp.
    floor(r, replace(st, floor='plate', floor_tint=None), 'plate')
    ceiling(r, st, 3, lights=[(X0 + W / 2, Y0 + D / 2, True, 1.1)], strength=9, beams=False, night=0.35)
    k = lambda side, along, m, zz: on_wall(r, side, along, m, zz)
    k('port', X0 + W * 0.28, decal('poster:orders', w=0.40).at(0, -0.004, 0), 1.30)
    k('port', X0 + W * 0.73, decal('paper:12', w=0.20).at(0, -0.004, 0), 1.45)
    k('fwd', Y0 + D * 0.55, decal('directory:1', h=0.70).at(0, -0.004, 0), 1.27)
    k('port', X0 + W * 0.5, decal('stencil:secure', w=0.80).at(0, -0.004, 0), 2.08)
    r.reflect_at = [(X0 + W / 2, Y0 + D / 2, 1.4)]
    r.uses = [{'x': X0 + W / 2, 'y': Y0 + D / 2, 'z': 0.0, 'yaw': 0, 'pose': 'stand', 'prop': 'lift'}]
    print(f'  {r.id}: {len(r.placed)} things')
    return r
