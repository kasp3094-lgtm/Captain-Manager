"""Deck 1: the bridge, the combat centre, and where the officers live and work."""
from dataclasses import replace

from rooms.base import outside, plan, shell
from rooms.dress import Dress
from rooms.kit import COMMAND, HAB, MEDICAL, handrail
from rooms.registry import room

# The only wood and leather aboard: the captain's and the wardroom's, older than the ship.
TEAK, HIDE = '#4a3122', '#3c2a20'


@room('bridge')
def bridge():
    """Armoured windows round the bow, the watch under them, and the captain's chair on its step."""
    r = plan('bridge')
    win = (0.98, 2.92, 'window')
    r.holes = {
        'fwd': [(1.06, 12.66, *win, 6.86, 11.6)],
        'stbd': [(0.70, 4.86, *win, 2.78, 4.16)],
        'port': [(r.x1 - 13.0, r.x1 - 8.84, *win, r.x1 - 10.92, 4.16)],
    }
    lights = [(x, y, True, 1.2) for x in (15.0, 18.4, 20.8) for y in (3.4, 13.6)] + [(19.9, y, True, 1.0) for y in (6.4, 10.6)] + [(12.6, y, True, 1.0) for y in (6.4, 10.6)] + [(16.9, y, True, 1.2) for y in (7.6, 9.4)]
    shell(r, COMMAND, 21, lights=lights, strength=17, dead=(9,), night=0.34)
    outside(r, sun=0.4)
    r.mood = 0.9
    d = Dress(r)

    # The step in the middle: captain, executive officer, and a rail to hold on to.
    d.platform(14.7, 6.35, 18.5, 10.65, 0.16)
    d.put('captains_chair', 16.2, 8.5, 'fwd', z=0.16)
    d.put('crew_seat', 16.5, 9.85, 280, z=0.16, tag='xo', seed=2)
    d.put('podium', 15.35, 9.75, 'aft', z=0.16, use=False)
    s = d.at(15.55, 7.15, 'aft', 0.16)
    s.put('side_table', 0, 0, r=0.17, h=0.62)
    s.put('desk_phone', 0.0, 0.03, 0.62, 160)
    s.put('mug', 0.02, -0.11, 0.62)
    d.rail([(15.0, 6.45), (18.1, 6.45)], 0.16)
    d.rail([(15.0, 10.55), (18.1, 10.55)], 0.16)

    # The watch under the big window: the helm, with sensors and navigation either side of it.
    h = d.put('helm', 11.35, 8.5, 'aft')
    for sp in h.prop.spots:
        d.at(11.35, 8.5, 'aft').put('crew_seat', sp['x'], sp['y'], 0, sp['turn'], use=False, seed=3 + int(sp['x'] > 0))
    d.at(11.35, 8.5, 'aft').put('mug', 1.12, 0.10, 1.03, color='#6a6f62')
    for y, f, post, pics in ((4.75, 75, 'sensors', ('trace', 'scope', 'sensors')), (12.25, 105, 'navigation', ('nav2', 'nav', 'status'))):
        c = d.at(12.45, y, f)
        c.put('console', post=post, left=pics[0], middle=pics[1], right=pics[2])
        d.crew(c, seed=int(y))
    r.put('overhead', 11.75, 8.5, 'aft', z=r.h, w=2.5, pics='nav|status|engines', seed=3)
    r.put('overhead', 14.2, 4.2, 'aft', z=r.h, w=1.7, pics='tactical|scope', seed=4)
    r.put('overhead', 14.2, 12.8, 'aft', z=r.h, w=1.7, pics='trace|comms', seed=5)

    # Manned when it matters: weapons to starboard, engineering and comms to port.
    for side, sets in (('stbd', ('weapons|turrets|tactical', 'tactical|sensors|nav2')), ('port', ('reactor|engines|power', 'comms|trace|text'))):
        for i, x in enumerate((15.3, 17.9)):
            a = d.against(side, x, 'bench_console', w=2.3, seed=i + (3 if side == 'port' else 1), pics=sets[i])
            d.crew(a, 0.0, seed=int(x) + (side == 'port'))
            if i == 0:
                a.put('mug', 0.78, -0.22, 0.75)
                a.put('clipboard', -0.62, -0.18, 0.75, 14)
            else:
                a.put('papers', 0.55, -0.20, 0.75, 8, n=3, seed=5 + i)
        d.hang(side, 16.6, 1.72, 'wall_screen', w=1.7, pic='tactical' if side == 'stbd' else 'trace')
        d.label(side, 19.35 if side == 'stbd' else 20.35, 1.72, 'stencil:starboard' if side == 'stbd' else 'stencil:port', w=0.75)

    # Behind the captain: damage board, racks, battle helmets, the ship's bell, and the watch's coffee.
    d.hang('aft', 12.3, 1.72, 'status_board', w=2.9, h=1.42)
    a = d.against('aft', 12.3, 'bench_console', w=2.6, seed=7, pics='damage|power|pumps')
    d.crew(a, 0.0, seed=9)
    for y in (14.95, 14.28, 2.02, 2.68):
        d.against('aft', y, 'rack', seed=int(y * 10), w=0.60, d=0.70)
    k = d.against('aft', 4.35, 'cabinet', w=1.5, d=0.46, h=0.90, tint=COMMAND.rib, doors=3, drawers=1)
    d.lay(k, 0.90, [('urn', -0.52, 0.02, 0, dict(label='label:coffee')), ('mug', -0.24, -0.08, 0, dict(full=0)), ('mug', -0.14, 0.03, 40, dict(color='#6a6f62', full=0)), ('mug', -0.22, 0.12, 90, dict(full=0)), ('books', 0.20, 0.06, 0, dict(n=4, seed=6)), ('helmet', 0.55, 0.02, 20, {})])
    d.hang('aft', 4.35, 1.40, 'whiteboard', w=1.35, h=0.85, pic='board:watch')
    d.hang('aft', 6.35, 1.56, 'field_kit', n=3, seed=5)
    d.label('aft', 8.5, 2.46, 'sign:crest', w=0.42)
    d.hang('aft', 7.45, 2.45, 'clock')
    d.switch('aft', 7.55)
    d.label('aft', 7.36, 1.62, 'sign:builder', w=0.30)
    d.hang('aft', 9.55, 1.42, 'ship_bell')
    d.hang('aft', 9.95, 1.35, 'intercom')
    d.hang('aft', 10.45, 1.50, 'readiness', state=2)
    d.hang('aft', 7.12, 2.52, 'horn')

    # Under the windows: a rail to lean on, and the lookouts' glasses.
    d.fixed('fwd', 8.5, handrail(-5.2, 5.2), 0.0)
    for y in (4.4, 6.3, 10.9):
        d.use(8.14 + 0.42, y, 270, 'lean', prop='rail')
    d.put('big_eyes', 9.15, 13.75, 'fwd')
    d.put('big_eyes', 9.15, 3.10, 'fwd')
    c = d.at(20.0, 5.4, 'fwd')
    c.put('chart_table', w=1.7, d=1.0, pic='nav')
    c.put('papers', -0.45, 0.2, 0.905, 20, n=3, seed=9)
    c.put('mug', 0.62, 0.30, 0.905)
    d.put('plot_board', 19.6, 12.35, 'fwd', pic='plot:range', use=False)
    # Four columns carry the deck plate overhead; whatever has to be in reach hangs on them.
    for i, (x, y, f, kit) in enumerate(((14.05, 5.45, 'aft', 'panel|phone'), (14.05, 11.55, 'aft', 'meter|lamp'), (18.95, 5.45, 'aft', 'breaker|phone'), (18.95, 10.85, 'aft', 'lamp|panel'))):
        d.put('stanchion', x, y, f, h=r.h - 0.02, kit=kit, seed=3 + i, tint=COMMAND.rib)
    d.services(2.55, 14.0, None, seed=8)
    d.services(14.3, 14.0, None, seed=9, tints=(COMMAND.rib, COMMAND.high))
    r.reflect_at = [(11.4, 8.5, 1.7), (16.5, 5.0, 1.6), (16.5, 12.0, 1.6), (20.2, 8.5, 1.6)]
    d.check()
    return r


@room('cic')
def cic():
    """The ship's heart in a fight. Dark, so the tubes can be read: the plotting table under its ring of
    scopes, clear boards to write on, and everybody who feeds them."""
    r = plan('cic')
    style = replace(COMMAND, low='#363e45', high='#545e66', rib='#485158', ceiling='#2f363b', light='#dfe9f2')
    lights = [(x, y, True, 0.8) for x in (24.0, 30.0) for y in (2.5, 5.9)]
    shell(r, style, 31, lights=lights, strength=7.5, night=0.3)
    r.mood = 0.68
    d = Dress(r)
    d.put('plot_table', 27.0, 4.62, 'fwd')
    r.put('scopes', 27.0, 4.62, 'fwd', z=r.h, drop=0.98)
    for x, pics in ((23.45, 'sensors|trace|scope'), (25.85, 'tactical|sensors|trace'), (28.25, 'weapons|turrets|status'), (30.6, 'comms|text|damage')):
        a = d.against('stbd', x, 'bench_console', w=2.15, seed=int(x * 3), pics=pics)
        d.crew(a, seed=int(x))
    d.hang('fwd', 3.75, 1.02, 'wall_screen', w=2.1, pic='scope', ratio=0.6)
    d.put('plot_board', 31.22, 4.62, 'fwd', pic='plot:tote', back=0)
    d.put('plot_board', 23.35, 5.72, 125, pic='plot:range', w=1.3, back=0, use=False)
    for i, x in enumerate((28.55, 29.22, 29.89, 30.56)):
        d.against('port', x, 'rack', seed=40 + i, w=0.62, d=0.66)
    r.put('overhead', 24.7, 4.75, 'aft', z=r.h, w=1.5, pics='sensors|trace', seed=7)
    d.hang('aft', 2.75, 1.45, 'whiteboard', w=1.0, h=0.7, pic='board:guns')
    d.hang('port', 27.05, 1.56, 'field_kit', n=2, seed=8)
    d.hang('port', 24.45, 1.42, 'readiness', state=2)
    d.label('port', 23.75, 1.55, 'sign:restricted', w=0.36)
    d.switch('port', 26.35)
    m = d.at(27.0, 4.62, 'stbd', 0.90)
    m.put('mug', 0.80, -0.36, 0.0)
    m.put('clipboard', -0.72, -0.44, 0.0, 30)
    d.services(3.1, seed=12, tints=(style.rib, style.high))
    r.reflect_at = [(24.6, 4.2, 1.5), (29.4, 4.2, 1.5)]
    d.check()
    return r


@room('captains-quarters')
def captains_quarters():
    """Home: bare frames overhead, and under them the few good things a captain is allowed: old
    panelling, a desk, cracked leather, books with a bar across to keep them on the shelf."""
    r = plan('captains-quarters')
    style = replace(COMMAND, low='#4a4038', high='#6b7274', rib='#59605f', ceiling='#3d4242', accent='#5a4632', light='#fff0d8')
    lights = [(36.4, 5.5, True, 1.2), (38.6, 4.6, True, 1.0), (33.4, 5.0, True, 1.0), (41.3, 5.3, True, 1.0)]
    shell(r, style, 41, lights=lights, strength=11, low_mat='wood', dead=(1,))
    r.mood = 1.0
    d = Dress(r)

    # The desk: its back to the stars, facing whoever comes in.
    t = d.at(36.4, 3.02, 'stbd')
    t.put('desk', w=1.75, d=0.80, top='#2f3d36', body=TEAK, mat='leather', seed=3)
    t.put('office_chair', -0.05, -0.62, 0, 186, tint=HIDE, use=False)
    d.lay(t, 0.755, [('laptop', -0.10, -0.06, 180, dict(pic='mail')), ('desk_lamp', -0.70, 0.16, 200, {}), ('papers', 0.42, -0.10, 176, dict(n=4, seed=2)), ('mug', 0.24, 0.16, 0, {}), ('desk_phone', 0.68, 0.14, 170, {}), ('book_open', -0.52, -0.18, 172, {})])
    for dx, a in ((-0.45, 14), (0.50, -12)):
        t.put('chair', dx, 1.02, 0, a)
    d.put('safe', 34.62, 2.02, 'port')

    # Leather, a low table, the ships that carried the name before.
    d.against('fwd', 3.15, 'sofa', w=2.0, tint=HIDE, seed=5)
    d.put('coffee_table', 33.85, 3.15, 'aft', w=1.0, top='wood', tint=TEAK)
    d.lay(d.at(33.85, 3.15, 'aft'), 0.40, [('chess', -0.22, 0.0, 90, dict(seed=2)), ('glass_tumbler', 0.18, -0.10, 0, {}), ('books', 0.34, 0.08, 25, dict(n=2, seed=8))])
    d.put('armchair', 33.62, 2.06, 'port', tint=HIDE, seed=4)
    d.hang('fwd', 3.15, 1.42, 'picture', pic='art:2', w=1.25)
    d.hang('fwd', 1.98, 1.62, 'bulkhead_lamp')
    d.hang('fwd', 4.42, 1.62, 'bulkhead_lamp')
    d.against('fwd', 5.5, 'bookcase', w=1.5, h=2.05, seed=14, wood=TEAK, mat='wood')

    # Port side: a long sideboard, the chart of the Reach, a sword nobody has drawn in sixty years.
    k = d.against('port', 37.55, 'cabinet', w=2.2, d=0.46, h=0.80, tint=TEAK, mat='wood', doors=4, drawers=2, top=TEAK, top_mat='wood')
    d.lay(k, 0.80, [('ship_model', -0.55, 0.02, 0, dict(w=0.72)), ('radio', 0.22, 0.04, 0, {}), ('glass_tumbler', 0.56, -0.05, 0, dict(full=0)), ('glass_tumbler', 0.66, 0.03, 0, dict(full=0)), ('desk_lamp', 0.93, 0.04, 200, {})])
    d.hang('port', 37.05, 1.28, 'picture', pic='map:reach', w=1.05)
    d.hang('port', 38.35, 1.72, 'sabre')
    d.poster('port', 38.15, 1.25, 'photo:3', w=0.18, tilt=2)
    d.poster('port', 38.45, 1.22, 'photo:7', w=0.18, tilt=-3)
    d.poster('port', 33.35, 1.30, 'flag', w=0.95, tape=False)
    d.hang('port', 40.0, 0.0, 'coat_hooks', n=2, seed=8)
    d.hang('port', 35.0, 2.42, 'clock', r=0.12)
    d.switch('port', 34.0)

    # Behind a half bulkhead: the bunk, a locker, a basin and a mirror.
    d.partition(39.45, 1.66, 39.45, 4.35, h=2.12, tint=style.high, mat='hull')
    d.put('bed', 41.55, 2.75, 'fwd', w=1.2, wood=TEAK, seed=6)
    n = d.at(40.45, 1.98, 'port')
    n.put('side_table', 0, 0, r=0.20)
    d.lay(n, 0.50, [('desk_lamp', 0.02, 0.04, 30, {}), ('book_open', -0.03, -0.12, 160, dict(tint='#2f3a42'))])
    d.hang('stbd', 41.75, 1.30, 'wall_shelf', w=1.2, seed=5, wood=TEAK, mat='wood')
    d.against('aft', 4.75, 'wardrobe', w=1.15, tint='#59605f')
    d.against('port', 41.45, 'washbasins', n=1, seed=5, pitch=0.85)
    d.put('boots', 40.35, 4.10, 200, seed=2)
    d.put('foot_locker', 40.10, 3.35, 'aft', seed=7)
    d.hang('aft', 6.0, 1.50, 'readiness', state=2)
    r.reflect_at = [(34.0, 4.4, 1.5), (37.4, 4.6, 1.5), (41.0, 4.6, 1.5)]
    d.check()
    return r


@room('xo-cabin')
def xo_cabin():
    """Squared away: bunk made, books by height, boots in line. Nothing here is not issue."""
    r = plan('xo-cabin')
    shell(r, COMMAND, 51, lights=[(45.25, 2.9, True, 1.2), (45.25, 5.6, True, 1.1)], strength=10.5, dead=(0,))
    r.mood = 1.1
    d = Dress(r)
    d.put('bed', 44.30, 2.22, 'port', w=1.0, wood='#5d6666', mat='paint_worn', seed=2)
    d.hang('stbd', 44.3, 1.32, 'wall_shelf', w=1.1, seed=3)
    n = d.at(45.72, 1.98, 'port')
    n.put('side_table', 0, 0, r=0.20)
    d.lay(n, 0.50, [('desk_lamp', 0.02, 0.05, 20, {}), ('glass_tumbler', -0.10, -0.06, 0, {})])
    d.desk('aft', 3.65, [('laptop', -0.12, 0.0, 0, dict(pic='text')), ('desk_lamp', 0.52, 0.14, 150, {}), ('papers', 0.32, -0.10, 0, dict(n=2, seed=4)), ('mug', -0.48, 0.05, 0, {})], w=1.4, seed=5)
    d.hang('aft', 3.65, 1.42, 'wall_shelf', w=1.2, seed=12)
    d.against('fwd', 4.55, 'wardrobe', w=1.0)
    d.against('fwd', 5.75, 'filing_cabinet', n=3, seed=3)
    d.put('foot_locker', 43.60, 3.35, 'aft', seed=4)
    d.at(46.95, 5.45, 'fwd').put('boots', 0, 0, 0, 0, seed=2)
    d.at(46.95, 5.80, 'fwd').put('boots', 0, 0, 0, 0, seed=3)
    d.put('chair', 46.55, 6.35, 200)
    d.hang('aft', 5.6, 0.0, 'coat_hooks', n=2, seed=11)
    d.hang('fwd', 3.2, 1.40, 'whiteboard', w=0.95, h=0.75, pic='board:watch')
    d.poster('fwd', 2.35, 1.50, 'photo:14', w=0.16, tilt=2)
    d.poster('aft', 2.15, 1.42, 'poster:orders', w=0.42)
    d.label('fwd', 5.75, 1.62, 'plate:7', w=0.26)
    d.switch('port', 46.15)
    d.hang('port', 44.1, 1.95, 'clock', r=0.11)
    d.hang('port', 43.75, 1.40, 'handset')
    r.reflect_at = [(45.3, 4.6, 1.5)]
    d.check()
    return r


@room('wardroom')
def wardroom():
    """Where the officers eat: one long table that has been to four ships, pendants on chains over it,
    and the names of the captains on the bulkhead."""
    r = plan('wardroom')
    style = replace(HAB, low='#4a4038', high='#757b78', rib='#5f6664', ceiling='#434847', accent='#5a4632', light='#fff0d8')
    lights = [(x, 5.75, True, 1.2) for x in (49.0, 52.2, 55.4, 58.2)] + [(49.0, 2.6, True, 1.1), (58.5, 2.6, True, 1.1)]
    shell(r, style, 61, lights=lights, strength=7.5, low_mat='wood', dead=(2, 5))
    r.mood = 0.85
    d = Dress(r)
    d.put('conference_table', 53.8, 4.0, 'port', w=4.4, d=1.2, tint=TEAK, inlay=0)
    d.seats(53.8, 4.0, 'port', 'chair', at=(-1.55, -0.52, 0.52, 1.55), out=0.86, seed=4, tint=HIDE)
    d.at(53.8, 4.0, 'port').put('chair', -2.62, 0.05, 0, 95, tint=HIDE)
    d.at(53.8, 4.0, 'port').put('chair', 2.68, -0.04, 0, -82, tint=HIDE)
    d.lay(d.at(53.8, 4.0, 'port'), 0.75, [
        ('meal', -1.55, -0.38, 0, dict(kind='pasta', seed=3, eaten=0.3)), ('glass_tumbler', -1.25, -0.22, 0, {}),
        ('meal', -0.52, 0.38, 180, dict(kind='curry', seed=5, eaten=0.6)), ('glass_tumbler', -0.80, 0.25, 0, {}), ('dishes', 0.52, 0.36, 0, dict(seed=2, n=3)),
        ('papers', 1.55, -0.34, 4, dict(n=4, seed=6)), ('mug', 1.22, -0.22, 0, {}), ('clipboard', 1.62, 0.34, 190, {}), ('condiments', -0.45, -0.05, 90, dict(seed=5)), ('mug', 0.92, 0.22, 0, {})])
    for x in (52.4, 53.8, 55.2):
        r.put('pendant', x, 4.0, 'port', z=r.h, drop=0.95, strength=26, r=0.20)

    # The sideboard, the old ship over it, the captains' names.
    k = d.against('port', 54.2, 'cabinet', w=2.8, d=0.48, h=0.92, tint=TEAK, mat='wood', doors=6, drawers=3)
    d.lay(k, 0.92, [('urn', -1.12, 0.02, 0, dict(label='label:coffee')), ('urn', -0.82, 0.02, 0, dict(label='label:tea')), ('dishes', -0.42, 0.02, 0, dict(seed=6, n=7)), ('dishes', -0.12, 0.02, 0, dict(seed=8, n=5)), ('ship_model', 0.72, 0.02, 0, dict(w=0.80))])
    d.hang('port', 54.2, 1.42, 'picture', pic='art:ship', w=1.5)
    d.hang('port', 52.35, 1.42, 'picture', pic='photo:2', w=0.32)
    d.hang('port', 56.05, 1.42, 'picture', pic='photo:9', w=0.32)
    d.hang('port', 57.25, 1.15, 'noticeboard', w=0.9, h=0.8, seed=8)
    d.poster('fwd', 5.75, 1.25, 'flag', w=1.0, tape=False)
    d.label('fwd', 4.62, 1.35, 'sign:builder', w=0.42)

    # Aft: leather for after dinner, and the wardroom's own library.
    d.against('aft', 3.1, 'sofa', w=1.9, tint=HIDE, seed=7)
    d.put('coffee_table', 58.15, 3.1, 'fwd', w=0.95, top='wood', tint=TEAK)
    d.lay(d.at(58.15, 3.1, 'fwd'), 0.40, [('cards', 0.05, 0.0, 0, dict(seed=9, r=0.22)), ('glass_tumbler', -0.34, 0.1, 0, {}), ('glass_tumbler', 0.36, -0.12, 0, dict(full=0))])
    d.put('armchair', 57.95, 2.08, 'port', tint=HIDE, seed=8)
    d.against('aft', 5.4, 'bookcase', w=1.7, h=2.05, seed=22, wood=TEAK, mat='wood')
    d.hang('aft', 3.1, 1.30, 'picture', pic='art:1', w=0.9)
    d.hang('aft', 1.98, 1.62, 'bulkhead_lamp')
    d.hang('aft', 4.25, 1.62, 'bulkhead_lamp')

    # Forward: a serving bench with the galley's hatch phone over it.
    f = d.against('fwd', 3.1, 'cabinet', w=1.9, d=0.55, h=0.92, doors=4, drawers=2)
    d.lay(f, 0.92, [('radio', -0.62, 0.05, 0, {}), ('glass_tumbler', 0.1, -0.05, 0, dict(full=0)), ('glass_tumbler', 0.22, 0.05, 0, dict(full=0)), ('glass_tumbler', 0.32, -0.08, 0, dict(full=0)), ('books', 0.68, 0.05, 10, dict(n=3, seed=4)), ('dishes', -0.18, 0.04, 0, dict(seed=4, n=6))])
    d.hang('fwd', 3.1, 1.42, 'wall_shelf', w=1.2, seed=8, what='mixed')
    d.hang('fwd', 1.98, 1.42, 'handset')
    d.switch('port', 51.0)
    d.hang('port', 49.0, 1.5, 'clock', r=0.17)
    d.hang('port', 48.2, 0.0, 'coat_hooks', n=2, seed=19)
    r.reflect_at = [(49.2, 4.2, 1.5), (53.8, 5.6, 1.5), (58.2, 4.6, 1.5)]
    d.check()
    return r


@room('observation')
def observation():
    """The lookout: glasses on their posts, a hard bench, a log to fill in. People come here off watch
    all the same, because it has the biggest window aboard."""
    r = plan('observation')
    shell(r, COMMAND, 71, lights=[(61.2, 5.5, True, 1.0), (62.9, 5.5, True, 1.0)], strength=6.5, dead=(1,))
    r.mood = 0.8
    d = Dress(r)
    for x, t in ((60.95, -3), (63.05, 5)):
        d.put('big_eyes', x, 2.28, 'stbd', tilt=4.0 + t)
    d.put('bench', 61.98, 3.75, 'stbd', w=1.9, d=0.36, pad='#2f3331')
    d.put('bench', 61.98, 4.75, 'stbd', w=1.9, d=0.36, pad='#2f3331')
    a = d.against('fwd', 4.1, 'cabinet', w=1.1, d=0.42, h=1.02, doors=2, drawers=1, tint=COMMAND.rib, top='#2c3432', top_mat='rubber')
    d.lay(a, 1.02, [('book_open', -0.16, -0.02, 0, {}), ('desk_lamp', 0.36, 0.08, -20, {}), ('mug', -0.44, 0.08, 0, {})])
    d.poster('fwd', 4.1, 1.42, 'poster:recognition', w=0.50)
    d.hang('fwd', 5.35, 1.40, 'handset')
    d.hang('fwd', 6.15, 0.0, 'coat_hooks', n=2, seed=31)
    d.hang('aft', 3.3, 1.40, 'readiness', state=2)
    d.hang('aft', 4.75, 1.56, 'field_kit', n=2, seed=6)
    d.against('aft', 6.2, 'net_stow', w=0.9, h=1.1, d=0.56, seed=4)
    d.poster('port', 63.25, 1.40, 'photo:12', w=0.2, tilt=-2)
    d.poster('port', 60.75, 1.45, 'paper:9', w=0.21, tilt=1)
    d.switch('port', 61.05)
    for x in (61.55, 62.45):
        d.use(x, 1.64 + 0.42, 0, 'lean', prop='window')
    r.reflect_at = [(62.0, 3.6, 1.4)]
    d.check()
    return r


@room('ready-room')
def ready_room():
    """Where missions are briefed: four rows of split leather seats facing a lectern, a lit map and
    the flag. Battle helmets behind, coffee by the door."""
    r = plan('ready-room')
    shell(r, COMMAND, 81, lights=[(x, y, True, 1.2) for x in (25.6, 28.2, 30.6) for y in (11.6, 14.2)], strength=8, dead=(1, 4))
    r.mood = 0.85
    d = Dress(r)
    n = 1
    for x in (25.22, 26.42, 27.62, 28.82):
        for y in (11.68, 12.36, 13.92, 14.60):
            d.put('briefing_seat', x, y, 'aft', seed=n % 6, number=n % 12 + 1)
            n += 1
    d.hang('aft', 12.75, 0.98, 'wall_screen', w=2.35, pic='brief', ratio=0.58)
    d.put('podium', 31.05, 14.35, 'aft')
    d.poster('aft', 14.65, 1.20, 'flag', w=0.95, tape=False)
    d.label('aft', 12.75, 2.44, 'sign:crest', w=0.36)
    d.hang('aft', 11.0, 1.35, 'whiteboard', w=0.95, h=0.75, pic='board:3')
    d.hang('port', 30.4, 1.10, 'picture', pic='map:reach', w=1.45, frame='#3d4446', mat='paint_worn')
    d.poster('port', 28.95, 1.25, 'poster:recognition', w=0.48)
    d.poster('port', 25.55, 1.30, 'poster:signals', w=0.44)
    k = d.against('stbd', 30.35, 'cabinet', w=1.7, d=0.44, h=0.90, tint=COMMAND.rib, doors=3, drawers=1)
    d.lay(k, 0.90, [('urn', -0.62, 0.02, 0, dict(label='label:coffee')), ('mug', -0.34, -0.08, 0, dict(full=0)), ('mug', -0.24, 0.05, 30, dict(full=0)), ('mug', -0.13, -0.06, 70, dict(color='#6a6f62', full=0)), ('books', 0.22, 0.02, 0, dict(n=4, seed=10)), ('clipboard', 0.58, 0.0, 12, {})])
    d.hang('stbd', 30.35, 1.25, 'noticeboard', w=1.5, h=0.85, seed=13)
    d.hang('fwd', 13.55, 1.56, 'field_kit', n=4, seed=15)
    d.hang('fwd', 11.35, 0.0, 'coat_hooks', n=4, seed=15)
    d.at(24.72, 11.35, 'aft').put('duffel', 0, 0, 0, 80, seed=3, w=0.62)
    d.hang('stbd', 28.95, 1.40, 'readiness', state=2)
    d.hang('stbd', 25.6, 1.60, 'clock')
    d.switch('stbd', 28.45)
    d.against('stbd', 31.65, 'bin')
    r.reflect_at = [(27.0, 10.8, 1.5), (30.2, 12.6, 1.5)]
    d.check()
    return r


@room('comms-room')
def comms_room():
    """Racks, reels, a teleprinter that never stops, and one chair."""
    r = plan('comms-room')
    shell(r, COMMAND, 91, lights=[(33.9, 12.2, True, 1.1), (36.4, 12.2, True, 1.1)], strength=8.5, night=0.4)
    r.mood = 1.0
    d = Dress(r)
    for i, x in enumerate((32.95, 33.62, 34.29, 34.96, 35.63, 36.30, 36.97)):
        d.against('port', x, 'rack', seed=60 + i, w=0.63, d=0.72, door=1 if i in (2, 5) else 0)
    a = d.against('fwd', 12.6, 'bench_console', w=2.3, seed=11, pics='comms|trace|text')
    d.crew(a)
    d.lay(a, 0.75, [('mug', 0.75, -0.22, 0, {}), ('papers', -0.72, -0.18, 6, dict(n=3, seed=12))])
    b = d.against('aft', 12.5, 'workbench', w=1.9, seed=5)
    d.hang('aft', 12.5, 1.42, 'wall_shelf', w=1.4, seed=17, what='mixed')
    b.put('stool', 0.45, -0.62)
    d.against('aft', 13.95, 'teleprinter', seed=2)
    d.put('cable_reel', 37.25, 10.98, 60, r=0.34, tint='#5a5c47')
    d.against('stbd', 33.4, 'shelving', w=1.5, d=0.40, load='parts', seed=8)
    d.poster('stbd', 36.75, 1.25, 'poster:signals', w=0.44)
    d.label('fwd', 11.0, 1.55, 'sign:restricted', w=0.36)
    d.hang('fwd', 14.35, 1.4, 'noticeboard', w=0.6, h=0.7, seed=17)
    d.hang('aft', 14.02, 1.98, 'clock', r=0.11)
    d.switch('stbd', 34.55)
    d.services(11.0, seed=17, tints=(COMMAND.rib, COMMAND.high))
    r.reflect_at = [(35.0, 12.6, 1.5)]
    d.check()
    return r


def stateroom(n: int):
    """Two officers' cabin: two racks, two lockers, one desk to share. Which two is in the details."""
    r = plan(f'stateroom-{n}')
    x0, xc = r.x0, (r.x0 + r.x1) / 2
    shell(r, HAB, 100 + n, lights=[(xc, 11.7, True, 1.1), (xc, 13.9, True, 0.9)], strength=8, dead=(1,) if n in (2, 3) else ())
    r.mood = 1.1 if n in (2, 3) else 0.9
    d = Dress(r)
    d.against('port', x0 + 1.12, 'bunk_stack', levels=2, seed=10 * n + 3, tidy=0.7)
    d.against('port', x0 + 2.95, 'lockers', n=3, seed=n)
    a = [
        [('laptop', -0.10, 0.0, 0, dict(pic='nav')), ('desk_lamp', 0.45, 0.14, -30, {}), ('mug', -0.42, 0.05, 0, {}), ('papers', 0.30, -0.12, 0, dict(n=3, seed=7))],
        [('book_open', -0.08, -0.05, 0, {}), ('books', 0.40, 0.10, 10, dict(n=5, seed=6)), ('desk_lamp', -0.48, 0.14, 30, {})],
        [('laptop', -0.08, 0.0, 0, dict(pic='text')), ('desk_lamp', 0.48, 0.14, -30, {}), ('mug', 0.22, 0.02, 0, {}), ('mug', 0.30, 0.12, 0, dict(color='#6a6f62', full=0)), ('cap', -0.44, 0.08, 20, {})],
        [('papers', -0.10, -0.04, 0, dict(n=5, seed=3)), ('desk_lamp', 0.48, 0.14, -30, {}), ('chess', -0.40, 0.08, 0, dict(seed=4)), ('mug', 0.24, 0.12, 20, {})],
    ][n - 1]
    d.desk('fwd', 11.75, a, w=1.25, seed=n + 2)
    d.hang('fwd', 11.75, 1.38, 'wall_shelf', w=1.05, seed=20 + n, what=('books', 'books', 'mixed', 'mixed')[n - 1])
    d.against('aft', 12.6, 'washbasins', n=1, seed=30 + n, pitch=0.80)
    d.hang('aft', 11.75, 0.0, 'towel_hung', seed=n)
    d.hang('fwd', 13.25, 0.0, 'coat_hooks', n=2, seed=40 + n)
    d.at(x0 + 0.35, 14.15, 'aft').put('boots', 0, 0, 0, 8, seed=n)
    if n == 1:
        d.poster('aft', 13.75, 1.35, 'map:reach', w=0.75)
        d.poster('fwd', 12.75, 1.42, 'photo:4', w=0.16, tilt=3)
        d.at(r.x1 - 0.36, 13.75, 'fwd').put('foot_locker', 0, 0, 0, 0, seed=2)
    elif n == 2:
        d.poster('aft', 13.75, 1.35, 'poster:recognition', w=0.44, tilt=-1)
        d.at(r.x1 - 0.36, 13.75, 'fwd').put('duffel', 0, 0, 0, 0, seed=6, w=0.68)
        d.poster('fwd', 12.75, 1.45, 'photo:21', w=0.15, tilt=-2)
    elif n == 3:
        d.poster('aft', 13.75, 1.35, 'poster:signals', w=0.44, tilt=1)
        d.put('duffel', r.x1 - 0.45, 13.85, 'fwd', seed=4, w=0.62)
        d.put('kettlebells', r.x1 - 0.32, 13.25, 'fwd', n=1)
    else:
        for k, (y, z, p, t) in enumerate(((13.55, 1.35, 'drawing:1', 2), (13.92, 1.45, 'photo:26', -3), (13.62, 1.68, 'photo:11', 4))):
            d.poster('aft', y, z, p, w=0.24 if k < 1 else 0.15, tilt=t)
        d.put('sack', r.x1 - 0.34, 13.55, 'fwd', seed=3, tint='#8b8874')
    d.switch('stbd', xc + 0.92)
    d.hang('stbd', xc - 1.05, 1.40, 'handset')
    r.reflect_at = [(xc, 12.4, 1.45)]
    d.check()
    return r


for _n in range(1, 5):
    room(f'stateroom-{_n}')(lambda n=_n: stateroom(n))


@room('officers-head')
def officers_head():
    """Old tile, steel stalls, a drain that sings when the ship turns."""
    r = plan('officers-head')
    style = replace(MEDICAL, low='#7f8d8a', high='#a5ada8', rib='#788481')
    shell(r, style, 111, lights=[(58.2, 11.4, True, 1.2), (58.2, 13.4, True, 1.2)], strength=9, floor_mat='tile', floor_tint='#7c8784', low_mat='tile')
    d = Dress(r)
    d.against('port', 57.4, 'stalls', n=2, seed=3, gap=0.03, tint='#7b8784')
    d.against('port', 59.25, 'stalls', n=1, kind='shower', seed=5, gap=0.03, w=0.98, tint='#7b8784')
    d.against('fwd', 11.75, 'washbasins', n=2, seed=6)
    d.against('aft', 11.6, 'bench', w=1.2)
    d.hang('aft', 11.6, 0.0, 'coat_hooks', n=3, seed=21)
    d.hang('aft', 12.75, 1.1, 'towel_shelf', w=0.8, seed=4)
    d.put('bucket', 56.70, 13.35, 'aft')
    d.poster('fwd', 13.1, 1.35, 'poster:water', w=0.36)
    d.switch('stbd', 59.15)
    d.at(59.3, 11.95, 'fwd').put('boots', 0, 0, 0, 20, seed=5)
    r.reflect_at = [(58.2, 12.0, 1.5)]
    d.check()
    return r


@room('officers-stores')
def officers_stores():
    r = plan('officers-stores')
    shell(r, HAB, 121, lights=[(62.1, 11.8, True, 1.1), (62.1, 13.9, True, 1.0)], strength=9, dead=(1,))
    r.mood = 1.1
    d = Dress(r)
    d.against('fwd', 12.9, 'shelving', w=2.0, load='food', seed=3)
    d.against('aft', 12.9, 'shelving', w=2.0, load='linen', seed=6)
    d.against('port', 62.1, 'net_stow', w=1.7, h=1.6, d=0.62, seed=9)
    d.put('broom', 60.55, 14.95, 'aft')
    d.put('bucket', 60.7, 14.45, 'aft', mop=1)
    d.at(63.45, 11.2, 'fwd').put('carton', 0, 0, 0, 8, seed=2)
    d.at(63.42, 11.2, 'fwd').put('carton', 0.02, 0, 0.30, -12, seed=3, w=0.34)
    d.at(63.45, 14.6, 'fwd').put('crate', 0, 0, 0, 4)
    d.at(60.65, 11.3, 'aft').put('drum', 0, 0, 0, 0, label='box:7')
    d.label('port', 63.45, 1.5, 'label:handsoff', w=0.24)
    d.switch('stbd', 62.95)
    r.reflect_at = [(62.1, 12.6, 1.5)]
    d.night_lamps()
    d.check()
    return r
