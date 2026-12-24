"""Deck 1: the bridge, the combat centre, and where the officers live and work."""
from dataclasses import replace

from rooms.base import outside, plan, shell
from rooms.dress import Dress
from rooms.kit import COMMAND, HAB, MEDICAL, handrail
from rooms.registry import room

WALNUT = '#8a5f42'


@room('bridge')
def bridge():
    """Windows right round the bow, the watch under them, and the captain's chair on its step."""
    r = plan('bridge')
    style = replace(COMMAND, low='#3d5e7e', high='#dcdcd4', rib='#7c8b96', ceiling='#d6d8d4', light='#fdf3e6')
    win = (0.98, 2.92, 'window')
    r.holes = {
        'fwd': [(1.06, 12.66, *win, 6.86, 11.6)],
        'stbd': [(0.70, 4.86, *win, 2.78, 4.16)],
        'port': [(r.x1 - 13.0, r.x1 - 8.84, *win, r.x1 - 10.92, 4.16)],
    }
    lights = [(x, y, True, 1.3) for x in (15.0, 18.4, 20.8) for y in (3.4, 13.6)] + [(x, y, True, 1.0) for x in (12.6, 19.9) for y in (6.4, 10.6)]
    shell(r, style, 21, lights=lights, strength=20, floor_mat='rubber', floor_tint='#66737d')
    outside(r, sun=0.55)
    d = Dress(r)

    # The step in the middle: captain, executive officer, and a rail to hold on to.
    d.platform(14.7, 6.35, 18.5, 10.65, 0.16, tint='#2f4a68')
    d.put('captains_chair', 16.2, 8.5, 'fwd', z=0.16, pad='#9a6238', shell='#4c5963')
    d.put('crew_seat', 16.5, 9.85, 280, z=0.16, tag='xo', pad='#9a6238', seed=2)
    d.put('podium', 15.35, 9.75, 'aft', z=0.16, use=False)
    s = d.at(15.55, 7.15, 'aft', 0.16)
    s.put('side_table', 0, 0, r=0.17, h=0.62)
    s.put('red_phone', 0.0, 0.03, 0.62, 160)
    s.put('mug', 0.02, -0.11, 0.62, color='#2f4a5f')
    d.rail([(15.0, 6.45), (18.1, 6.45)], 0.16)
    d.rail([(15.0, 10.55), (18.1, 10.55)], 0.16)

    # The watch under the big window: the helm, with sensors and navigation either side of it.
    h = d.put('helm', 11.35, 8.5, 'aft', body='#93a0a8')
    for sp in h.prop.spots:
        d.at(11.35, 8.5, 'aft').put('crew_seat', sp['x'], sp['y'], 0, sp['turn'], use=False, pad='#9a6238', seed=3 + int(sp['x'] > 0))
    d.at(11.35, 8.5, 'aft').put('mug', 1.12, 0.10, 1.03, color='#c9992e')
    for y, f, post, pics in ((4.75, 75, 'sensors', ('trace', 'scope', 'sensors')), (12.25, 105, 'navigation', ('nav2', 'nav', 'status'))):
        c = d.at(12.45, y, f)
        c.put('console', post=post, left=pics[0], middle=pics[1], right=pics[2], body='#93a0a8')
        d.crew(c, pad='#9a6238', seed=int(y))
    r.put('overhead', 11.75, 8.5, 'aft', z=r.h, w=2.5, pics='nav|status|engines', seed=3)
    r.put('overhead', 14.2, 4.2, 'aft', z=r.h, w=1.7, pics='tactical|scope', seed=4)
    r.put('overhead', 14.2, 12.8, 'aft', z=r.h, w=1.7, pics='trace|comms', seed=5)

    # Manned when it matters: weapons to starboard, engineering and comms to port.
    for side, sets in (('stbd', ('weapons|turrets|tactical', 'tactical|sensors|nav2')), ('port', ('reactor|engines|power', 'comms|trace|text'))):
        for i, x in enumerate((15.3, 17.9)):
            a = d.against(side, x, 'bench_console', w=2.3, seed=i + (3 if side == 'port' else 1), pics=sets[i], body='#93a0a8')
            d.crew(a, 0.0, pad='#9a6238', seed=int(x) + (side == 'port'))
            if i == 0:
                a.put('mug', 0.78, -0.22, 0.75, color='#a8473a' if side == 'stbd' else '#4f7a55')
                a.put('clipboard', -0.62, -0.18, 0.75, 14)
            else:
                a.put('papers', 0.55, -0.20, 0.75, 8, n=3, seed=5 + i)
        d.hang(side, 16.6, 1.72, 'wall_screen', w=1.7, pic='tactical' if side == 'stbd' else 'trace')

    # Behind the captain: damage board, racks, the crest, and the watch's coffee.
    d.hang('aft', 12.3, 1.72, 'status_board', w=2.9, h=1.42)
    a = d.against('aft', 12.3, 'bench_console', w=2.6, seed=7, pics='damage|power|pumps', body='#93a0a8')
    d.crew(a, 0.0, pad='#9a6238', seed=9)
    for y in (14.95, 14.28):
        d.against('aft', y, 'rack', seed=int(y * 10), w=0.60, d=0.70)
    for y in (2.02, 2.68):
        d.against('aft', y, 'rack', seed=int(y * 10), w=0.60, d=0.70)
    k = d.against('aft', 4.55, 'cabinet', w=1.9, d=0.46, h=0.90, tint='#3d5e7e', doors=4, drawers=2, top='#a9744c', top_mat='wood')
    d.lay(k, 0.90, [('urn', -0.70, 0.02, 0, dict(label='label:coffee')), ('mug', -0.42, -0.08, 0, dict(color='#e8e4d8', full=0)), ('mug', -0.32, 0.03, 40, dict(color='#2f4a5f', full=0)), ('mug', -0.40, 0.12, 90, dict(color='#a8473a', full=0)), ('ship_model', 0.35, 0.02, 0, dict(w=0.62)), ('small_plant', 0.84, 0.0, 0, dict(seed=6))])
    d.hang('aft', 4.55, 1.42, 'picture', pic='art:ship', w=1.35)
    d.hang('aft', 6.65, 0.0, 'coat_hooks', n=4, seed=5)
    d.label('aft', 8.5, 2.46, 'sign:crest', w=0.42)
    d.label('aft', 7.0, 1.72, 'sign:builder', w=0.34)
    d.hang('aft', 7.45, 2.45, 'clock')
    d.switch('aft', 7.55)
    d.hang('aft', 9.6, 1.35, 'intercom')

    # Under the windows: a rail to lean on, a telescope that isn't on any inventory, green things.
    d.fixed('fwd', 8.5, handrail(-5.2, 5.2), 0.0)
    for y in (4.4, 6.3, 10.9):
        d.use(8.14 + 0.42, y, 270, 'lean', prop='rail')
    d.put('telescope', 9.05, 13.95, 140)
    d.put('plant', 8.72, 2.25, 'aft', size=1.05, seed=3, kind='broad')
    c = d.at(20.0, 5.6, 'fwd')
    c.put('chart_table', w=1.7, d=1.0, pic='nav')
    c.put('papers', -0.45, 0.2, 0.905, 20, n=3, seed=9)
    c.put('mug', 0.62, 0.30, 0.905, color='#4a7a8c')
    d.services(2.55, 14.0, None, seed=8, drop=0.2)
    d.services(14.3, 14.0, None, seed=9, drop=0.2, tints=('#3f6f8f', '#c4c8c4'))
    for x in (14.4, 19.3):
        d.label('stbd', x, 1.75, 'plate:3', w=0.2)
    r.reflect_at = [(11.4, 8.5, 1.7), (16.5, 5.0, 1.6), (16.5, 12.0, 1.6), (20.2, 8.5, 1.6)]
    d.check()
    return r


@room('cic')
def cic():
    """Dark, so the screens can be read: the holotable, and everybody who feeds it."""
    r = plan('cic')
    style = replace(COMMAND, low='#465460', high='#7c8a94', rib='#64717c', ceiling='#66727a', frame='#333c43', light='#cfdeff')
    lights = [(x, y, True, 0.9) for x in (24.0, 27.0, 30.0) for y in (2.5, 5.9)]
    shell(r, style, 31, lights=lights, strength=8.5, floor_mat='rubber', floor_tint='#5b656d', low_mat='perf', high_mat='perf')
    r.mood = 0.55
    d = Dress(r)
    d.put('holotable', 27.0, 4.75, 'fwd')
    for x, pics in ((23.45, 'sensors|trace|scope'), (25.85, 'tactical|sensors|trace'), (28.25, 'weapons|turrets|status'), (30.6, 'comms|text|damage')):
        a = d.against('stbd', x, 'bench_console', w=2.15, seed=int(x * 3), pics=pics, body='#4a555d')
        d.crew(a, pad='#33424e', shell='#4d5961')
    d.hang('fwd', 3.35, 1.02, 'wall_screen', w=2.3, pic='scope', ratio=0.6)
    d.hang('aft', 4.2, 0.98, 'wall_screen', w=2.7, pic='tactical', ratio=0.58)
    for i, x in enumerate((28.55, 29.22, 29.89, 30.56)):
        d.against('port', x, 'rack', seed=40 + i, w=0.62, d=0.66)
    r.put('overhead', 27.0, 6.2, 'stbd', z=r.h, w=1.5, pics='status|nav', seed=6)
    r.put('overhead', 24.7, 4.75, 'aft', z=r.h, w=1.5, pics='sensors|trace', seed=7)
    k = d.against('fwd', 5.45, 'cabinet', w=1.1, d=0.42, h=0.88, tint='#3a454d', doors=2, drawers=1, top='#3b4145')
    d.lay(k, 0.88, [('mug', -0.36, -0.05, 0, dict(color='#a8473a')), ('mug', -0.24, 0.08, 0, dict(color='#e8e4d8', full=0)), ('papers', 0.05, 0.0, 12, dict(n=4, seed=3)), ('desk_fan', 0.38, 0.04, 20, {})])
    d.hang('port', 27.1, 1.25, 'whiteboard', w=1.2, h=0.8, pic='board:2')
    d.label('port', 24.35, 1.55, 'sign:restricted', w=0.36)
    d.switch('port', 26.35)
    m = d.at(27.0, 4.75, 'stbd', 0.93)
    m.put('mug', 0.86, -0.26, 0.0, color='#d9a13b')
    m.put('tablet', -0.80, -0.36, 0.0, 30, pic='tactical')
    d.services(3.1, seed=12)
    for x0, x1 in ((22.4, 26.6), (27.4, 31.6)):
        d.strip(x0, 1.84, x1, 1.875, 2.46, '#5fa8ff', 3.0, 2)
    r.reflect_at = [(24.6, 4.2, 1.5), (29.4, 4.2, 1.5)]
    d.check()
    return r


@room('captains-quarters')
def captains_quarters():
    """Home: a desk under the window, somewhere to sit with an officer who needs a talk, and a bed
    behind a wooden screen."""
    r = plan('captains-quarters')
    style = replace(COMMAND, low='#a9744c', high='#ddd5c4', rib='#8a6f58', ceiling='#e6e0d3', frame='#4a4038', accent='#d9a13b', light='#ffe2bd')
    lights = [(x, y, True, 1.2) for x in (33.6, 36.4, 38.4) for y in (5.6,)] + [(33.4, 2.7, True, 1.0), (36.4, 3.3, True, 1.2), (41.3, 5.3, True, 1.0)]
    shell(r, style, 41, lights=lights, strength=16, floor_mat='carpet', floor_tint='#3f5f66', low_mat='wood')
    d = Dress(r)

    # The desk: its back to the stars, facing whoever comes in.
    t = d.at(36.4, 3.02, 'stbd')
    t.put('desk', w=1.75, d=0.80, top=WALNUT, body='#7a5638', seed=3)
    t.put('office_chair', -0.05, -0.62, 0, 186, tint='#5a3a28', use=False)
    d.lay(t, 0.755, [('laptop', -0.10, -0.06, 180, dict(pic='mail')), ('desk_lamp', -0.70, 0.16, 200, dict(tint='#3f6f5a')), ('papers', 0.42, -0.10, 176, dict(n=4, seed=2)), ('mug', 0.24, 0.16, 0, dict(color='#2f4a5f')), ('tablet', 0.66, 0.12, 150, dict(pic='ship')), ('small_plant', -0.74, -0.18, 0, dict(seed=4))])
    for dx, a in ((-0.45, 14), (0.50, -12)):
        t.put('chair', dx, 1.02, 0, a, shell='#7a4a30')

    # Sofa, low table, the ship's history on the walls.
    d.put('rug', 33.75, 3.15, 'aft', w=2.6, d=2.2, tint='#8f4433', border='#d9b06a')
    d.against('fwd', 3.15, 'sofa', w=2.0, tint='#4a6a72', seed=5, cushion_tint='#c9853a')
    d.put('coffee_table', 33.85, 3.15, 'aft', w=1.0, top=WALNUT)
    d.lay(d.at(33.85, 3.15, 'aft'), 0.40, [('chess', -0.22, 0.0, 90, dict(seed=2)), ('glass_tumbler', 0.18, -0.10, 0, {}), ('books', 0.34, 0.08, 25, dict(n=2, seed=8))])
    d.put('armchair', 33.62, 2.12, 'port', tint='#a9683a', seed=4)
    d.put('floor_lamp', 32.46, 1.92, 'aft')
    d.hang('fwd', 3.15, 1.42, 'picture', pic='art:2', w=1.25)
    d.against('fwd', 5.5, 'bookcase', w=1.5, h=2.05, seed=14, wood=WALNUT)
    d.poster('fwd', 4.52, 1.45, 'photo:3', w=0.18)
    d.poster('fwd', 4.52, 1.70, 'photo:7', w=0.18, tilt=2)

    # Port side: a long sideboard, the flag, the crew's drawings.
    k = d.against('port', 37.55, 'cabinet', w=2.2, d=0.46, h=0.80, tint=WALNUT, mat='wood', doors=4, drawers=2, top=WALNUT, top_mat='wood')
    d.lay(k, 0.80, [('ship_model', -0.55, 0.02, 0, dict(w=0.72)), ('radio', 0.22, 0.04, 0, {}), ('candles', 0.62, -0.05, 0, dict(n=2, seed=3)), ('small_plant', 0.92, 0.02, 0, dict(seed=9))])
    d.hang('port', 37.15, 1.35, 'picture', pic='map:reach', w=1.05)
    d.poster('port', 38.35, 1.55, 'drawing:2', w=0.24, tilt=2)
    d.poster('port', 38.62, 1.42, 'drawing:3', w=0.22, tilt=-3)
    d.poster('port', 33.35, 1.35, 'flag', w=0.95, tape=False)
    d.hang('port', 40.0, 0.0, 'coat_hooks', n=2, seed=8)
    d.hang('port', 35.0, 2.42, 'clock', r=0.12)
    d.switch('port', 34.0)

    # Behind the slatted screen: the bed, a wardrobe, a basin and a mirror.
    d.slats(39.45, 1.70, 39.45, 4.35)
    d.put('bed', 41.55, 2.75, 'fwd', w=1.35, cover='#3f5a72', wood=WALNUT, seed=6)
    n = d.at(40.45, 1.98, 'port')
    n.put('side_table', 0, 0, r=0.20)
    d.lay(n, 0.50, [('desk_lamp', 0.02, 0.04, 30, dict(tint='#a8473a')), ('book_open', -0.03, -0.12, 160, dict(tint='#2f4a5f'))])
    d.hang('stbd', 41.55, 1.30, 'picture', pic='art:3', w=0.95)
    d.against('aft', 4.75, 'wardrobe', w=1.15, tint=WALNUT)
    d.against('port', 41.45, 'washbasins', n=1, seed=5, pitch=0.85)
    d.put('shoes', 40.55, 4.15, 200, seed=2)
    d.put('rug', 40.55, 3.10, 'stbd', w=1.5, d=0.85, tint='#c9b594', border='#7a4b3a')
    d.put('plant', 39.0, 2.05, 'port', size=1.1, seed=11, kind='tall')
    d.put('telescope', 34.85, 2.25, 20)
    for x, y0, y1 in ((32.32, 2.0, 4.3),):
        d.strip(x, y0, x + 0.035, y1, 2.46, '#ffcf94', 3.4, 2)
    d.strip(34.6, 1.86, 38.2, 1.895, 2.46, '#ffcf94', 2.6, 2)
    r.reflect_at = [(34.0, 4.4, 1.5), (37.4, 4.6, 1.5), (41.0, 4.6, 1.5)]
    d.check()
    return r


@room('xo-cabin')
def xo_cabin():
    """Squared away: bed made, books by height, boots in line. One good chair."""
    r = plan('xo-cabin')
    style = replace(HAB, low='#5f7482', high='#e4e2da', rib='#9aa4a8', ceiling='#e2e2dc', light='#fff0dc')
    shell(r, style, 51, lights=[(45.25, 2.9, True, 1.3), (45.25, 5.6, True, 1.2)], strength=14, floor_mat='carpet', floor_tint='#6a7a80')
    d = Dress(r)
    d.put('bed', 44.30, 2.22, 'port', w=1.0, cover='#39434d', wood='#a07650', seed=2)
    d.hang('stbd', 44.3, 1.32, 'wall_shelf', w=1.1, seed=3)
    n = d.at(45.72, 1.98, 'port')
    n.put('side_table', 0, 0, r=0.20)
    d.lay(n, 0.50, [('desk_lamp', 0.02, 0.05, 20, dict(tint='#39434d')), ('glass_tumbler', -0.10, -0.06, 0, {})])
    d.desk('aft', 3.65, [('laptop', -0.12, 0.0, 180 + 180, dict(pic='text')), ('desk_lamp', 0.52, 0.14, 150, dict(tint='#c9a02a')), ('papers', 0.32, -0.10, 0, dict(n=2, seed=4)), ('mug', -0.48, 0.05, 0, dict(color='#e8e4d8'))], w=1.4, chair_tint='#39434d', seed=5)
    d.hang('aft', 3.65, 1.42, 'wall_shelf', w=1.2, seed=12)
    d.against('fwd', 4.55, 'wardrobe', w=1.0, tint='#a07650')
    d.put('armchair', 46.72, 5.95, 'stbd', tint='#5f7482', seed=6)
    d.put('floor_lamp', 47.05, 5.05, 'fwd')
    d.put('rug', 45.35, 4.15, 'aft', w=1.9, d=1.35, tint='#5a6b75', border='#d8d2c0')
    d.at(43.55, 5.75, 'aft').put('boots', 0, 0, 0, 0, seed=2)
    d.at(43.55, 6.10, 'aft').put('shoes', 0, 0, 0, 0, seed=3)
    d.put('kettlebells', 43.62, 3.35, 'aft', n=2)
    d.hang('fwd', 6.15, 0.0, 'coat_hooks', n=2, seed=11)
    d.hang('fwd', 3.2, 1.40, 'picture', pic='art:1', w=0.75)
    d.poster('aft', 2.15, 1.42, 'poster:recruit', w=0.42)
    d.label('aft', 5.55, 1.55, 'plate:7', w=0.26)
    d.switch('port', 46.15)
    d.hang('port', 44.1, 2.05, 'clock', r=0.11)
    r.reflect_at = [(45.3, 4.6, 1.5)]
    d.check()
    return r


@room('wardroom')
def wardroom():
    """The officers' dining room: one long table, good chairs, three big windows' worth of view."""
    r = plan('wardroom')
    style = replace(HAB, low='#a9744c', high='#8fa394', rib='#7f7364', ceiling='#e6e0d3', frame='#4a4038', light='#ffe2bd')
    lights = [(x, 5.75, True, 1.3) for x in (49.0, 52.2, 55.4, 58.2)] + [(49.0, 2.6, True, 1.2), (58.5, 2.6, True, 1.2)]
    shell(r, style, 61, lights=lights, strength=12, floor_mat='planks', floor_tint='#b08560', low_mat='wood')
    d = Dress(r)
    d.put('rug', 53.8, 4.0, 'port', w=5.6, d=2.7, tint='#40584e', border='#c9a86a')
    d.put('conference_table', 53.8, 4.0, 'port', w=4.4, d=1.2, wood=WALNUT, inlay=0)
    d.seats(53.8, 4.0, 'port', 'chair', at=(-1.55, -0.52, 0.52, 1.55), out=0.86, seed=4, shell='#7a3f2c')
    d.at(53.8, 4.0, 'port').put('chair', -2.62, 0.05, 0, 95, shell='#7a3f2c')
    d.at(53.8, 4.0, 'port').put('chair', 2.68, -0.04, 0, -82, shell='#7a3f2c')
    d.lay(d.at(53.8, 4.0, 'port'), 0.75, [
        ('candles', 0.0, 0.0, 0, dict(n=3, seed=2)), ('meal', -1.55, -0.38, 0, dict(kind='pasta', seed=3, eaten=0.3, tray='')), ('glass_tumbler', -1.25, -0.22, 0, {}),
        ('meal', -0.52, 0.38, 180, dict(kind='curry', seed=5, eaten=0.6, tray='')), ('glass_tumbler', -0.80, 0.25, 0, {}), ('dishes', 0.52, 0.36, 0, dict(seed=2, n=3)),
        ('papers', 1.55, -0.34, 4, dict(n=4, seed=6)), ('mug', 1.22, -0.22, 0, dict(color='#e8e4d8')), ('tablet', 1.62, 0.34, 190, dict(pic='nav')), ('condiments', -0.45, -0.05, 90, dict(seed=5)), ('mug', 0.92, 0.22, 0, dict(color='#2f4a5f'))])
    for x in (52.4, 53.8, 55.2):
        r.put('pendant', x, 4.0, 'port', z=r.h, drop=0.95, tint='#c9a24a', strength=26, r=0.20)

    # The bar and the sideboard.
    k = d.against('port', 54.2, 'cabinet', w=2.8, d=0.48, h=0.92, tint=WALNUT, mat='wood', doors=6, drawers=3, top='#d8cfb8', top_mat='laminate')
    d.lay(k, 0.92, [('coffee_machine', -1.05, 0.02, 0, dict(tint='#3f5a50')), ('dishes', -0.42, 0.02, 0, dict(seed=6, n=7)), ('dishes', -0.12, 0.02, 0, dict(seed=8, n=5)), ('ship_model', 0.62, 0.02, 0, dict(w=0.80)), ('small_plant', 1.22, 0.0, 0, dict(seed=5))])
    d.hang('port', 54.2, 1.42, 'picture', pic='art:ship', w=1.5)
    d.hang('port', 52.35, 1.45, 'picture', pic='photo:2', w=0.32)
    d.hang('port', 56.05, 1.45, 'picture', pic='photo:9', w=0.32)
    d.hang('port', 57.15, 1.15, 'noticeboard', w=0.9, h=0.8, seed=8)
    d.poster('fwd', 5.75, 1.25, 'flag', w=1.0, tape=False)

    # Aft: a corner for after dinner.
    d.put('rug', 58.55, 3.2, 'fwd', w=2.2, d=1.9, tint='#8f4433', border='#d9b06a')
    d.against('aft', 3.1, 'sofa', w=1.9, tint='#6a4a38', seed=7, cushion_tint='#4f7a6a', throw='#d8cfb8')
    d.put('coffee_table', 58.15, 3.1, 'fwd', w=0.95, top=WALNUT)
    d.lay(d.at(58.15, 3.1, 'fwd'), 0.40, [('cards', 0.05, 0.0, 0, dict(seed=9, r=0.22)), ('glass_tumbler', -0.34, 0.1, 0, {}), ('glass_tumbler', 0.36, -0.12, 0, dict(full=0))])
    d.put('armchair', 57.95, 2.12, 'port', tint='#40685a', seed=8)
    d.against('aft', 5.4, 'bookcase', w=1.7, h=2.05, seed=22, wood=WALNUT)
    d.hang('aft', 3.1, 1.22, 'picture', pic='art:4', w=0.9)
    d.put('plant', 59.4, 2.10, 'fwd', size=1.1, seed=15, kind='broad')

    # Forward: the side bar, and something to listen to.
    f = d.against('fwd', 3.2, 'counter', w=1.8, d=0.55, tint='#5a4030', top='#d8cfb8', seed=9)
    d.lay(f, 0.92, [('radio', -0.55, 0.05, 0, {}), ('glass_tumbler', 0.1, -0.05, 0, dict(full=0)), ('glass_tumbler', 0.22, 0.05, 0, dict(full=0)), ('glass_tumbler', 0.32, -0.08, 0, dict(full=0)), ('books', 0.65, 0.05, 10, dict(n=3, seed=4))])
    d.hang('fwd', 3.2, 1.45, 'wall_shelf', w=1.2, seed=8, what='mixed', wood=WALNUT)
    d.put('plant', 48.1, 1.98 + 0.05, 'aft', size=1.0, seed=17, kind='tall')
    d.switch('port', 51.0)
    d.hang('port', 49.0, 1.5, 'clock', r=0.17)
    d.strip(50.4, 1.86, 57.2, 1.895, 2.46, '#ffcf94', 2.6, 2)
    r.reflect_at = [(49.2, 4.2, 1.5), (53.8, 5.6, 1.5), (58.2, 4.6, 1.5)]
    d.check()
    return r


@room('observation')
def observation():
    """The quietest seats aboard, and the biggest fish."""
    r = plan('observation')
    style = replace(HAB, low='#5f8790', high='#c3d0cf', rib='#8a9b9e', ceiling='#cfd6d4', frame='#4a565e', light='#ffdcae')
    shell(r, style, 71, lights=[(61.2, 5.7, True, 1.0), (62.9, 5.7, True, 1.0)], strength=9, floor_mat='carpet', floor_tint='#5f82a0')
    d = Dress(r)
    d.put('rug', 61.7, 3.3, 'stbd', w=2.4, d=2.0, tint='#3a5a6a', border='#c9b594')
    d.put('sofa', 61.38, 4.05, 'stbd', w=1.9, tint='#c98a4a', seed=9, cushion_tint='#3f6f7a', throw='#e0d5bb')
    d.put('coffee_table', 61.5, 2.98, 'stbd', w=0.9, top=WALNUT)
    d.lay(d.at(61.5, 2.98, 'stbd'), 0.40, [('mug', -0.25, 0.08, 0, dict(color='#a8473a')), ('mug', 0.05, 0.12, 0, dict(color='#4a7a8c')), ('book_open', 0.28, -0.03, 10, dict(tint='#7a4b3a'))])
    d.put('telescope', 60.75, 2.35, 10)
    d.put('armchair', 63.38, 3.95, 340, tint='#4f7a7c', seed=10)
    d.against('fwd', 5.35, 'aquarium', w=1.1)
    d.against('aft', 5.85, 'bookcase', w=1.3, h=1.95, seed=31, wood=WALNUT)
    d.put('plant', 63.4, 1.98, 'fwd', size=1.0, seed=21, kind='broad')
    d.put('plant', 60.52, 6.45, 'aft', size=1.15, seed=23, kind='tall')
    d.put('floor_lamp', 63.55, 4.85, 'fwd')
    d.poster('aft', 3.05, 1.35, 'poster:tamsin', w=0.45)
    d.poster('port', 63.25, 1.40, 'photo:12', w=0.2, tilt=-2)
    r.put('string_lights', 62.0, 2.0, 'port', z=2.50, w=3.4, n=15, drop=0.14, seed=31)
    d.switch('port', 61.05)
    for x in (61.6, 62.5):
        d.use(x, 1.64 + 0.42, 0, 'lean', prop='window')
    r.reflect_at = [(62.0, 3.6, 1.4)]
    d.check()
    return r


@room('ready-room')
def ready_room():
    """Where the watch is briefed: a table, a big screen, and coffee."""
    r = plan('ready-room')
    style = replace(COMMAND, low='#4a5d6b', high='#c9cfcf', ceiling='#cdd2d2', light='#f4f1ea')
    shell(r, style, 81, lights=[(x, y, True, 1.3) for x in (25.8, 28.2, 30.6) for y in (11.6, 14.0)], strength=12, floor_mat='carpet', floor_tint='#55636d')
    d = Dress(r)
    d.put('conference_table', 27.7, 12.9, 'port', w=3.5, d=1.25, wood='#a8794f')
    d.seats(27.7, 12.9, 'port', 'chair', at=(-1.15, 0.0, 1.15), out=0.88, seed=8, shell='#3f5f72')
    d.at(27.7, 12.9, 'port').put('office_chair', -2.12, 0.0, 0, 90, tint='#33383d')
    d.lay(d.at(27.7, 12.9, 'port'), 0.75, [('papers', -1.15, -0.36, 5, dict(n=4, seed=2)), ('mug', -0.82, -0.40, 0, dict(color='#a8473a')), ('tablet', 0.05, -0.38, 3, dict(pic='brief')), ('papers', 0.02, 0.38, 184, dict(n=3, seed=5)), ('mug', 0.38, 0.30, 0, dict(color='#e8e4d8')), ('clipboard', 1.15, 0.36, 178, {}), ('glass_tumbler', 1.42, -0.30, 0, {}), ('ship_model', 0.55, 0.0, 12, dict(w=0.42)), ('mug', 1.05, -0.34, 0, dict(color='#4f7a55', full=0)), ('dishes', -0.55, 0.05, 0, dict(seed=5, n=2))])
    d.hang('aft', 12.8, 0.98, 'wall_screen', w=2.35, pic='brief', ratio=0.58)
    d.put('podium', 31.2, 14.55, 215)
    d.hang('port', 25.6, 1.15, 'whiteboard', w=1.6, h=1.0, pic='board:3')
    d.poster('port', 27.95, 1.25, 'map:reach', w=1.35)
    d.poster('port', 30.0, 1.30, 'poster:hatch', w=0.40)
    k = d.against('fwd', 13.2, 'cabinet', w=1.9, d=0.46, h=0.90, tint='#4a5d6b', doors=4, drawers=2, top='#c9b594')
    d.lay(k, 0.90, [('urn', -0.65, 0.02, 0, dict(label='label:coffee')), ('urn', -0.35, 0.02, 0, dict(tint='#8a2f26', label='label:tea')), ('mug', -0.10, -0.08, 0, dict(full=0)), ('mug', 0.0, 0.05, 30, dict(color='#a8473a', full=0)), ('mug', 0.11, -0.06, 70, dict(color='#4a7a8c', full=0)), ('books', 0.45, 0.02, 0, dict(n=4, seed=10)), ('helmet', 0.76, 0.0, 20, {})])
    d.hang('fwd', 13.2, 1.30, 'noticeboard', w=1.5, h=0.9, seed=13)
    d.hang('fwd', 11.35, 0.0, 'coat_hooks', n=4, seed=15)
    d.put('plant', 24.75, 15.0 - 0.05, 'aft', size=0.95, seed=27, kind='broad')
    d.poster('stbd', 25.4, 1.25, 'flag', w=0.95, tape=False)
    d.hang('stbd', 29.3, 1.6, 'clock')
    d.poster('stbd', 30.4, 1.25, 'poster:language', w=0.42)
    d.switch('stbd', 28.6)
    d.against('stbd', 31.35, 'bin')
    d.services(10.75, seed=15)
    r.reflect_at = [(26.4, 11.5, 1.5), (30.0, 11.8, 1.5)]
    d.check()
    return r


@room('comms-room')
def comms_room():
    """Racks, reels and the warm corner somebody has made among them."""
    r = plan('comms-room')
    style = replace(COMMAND, low='#4b5a5f', high='#b3b9b5', ceiling='#a9b0ae', light='#ffeacb')
    shell(r, style, 91, lights=[(33.9, 12.2, True, 1.2), (36.4, 12.2, True, 1.2)], strength=11, floor_mat='rubber', floor_tint='#5f686b')
    d = Dress(r)
    for i, x in enumerate((32.95, 33.62, 34.29, 34.96, 35.63, 36.30, 36.97)):
        d.against('port', x, 'rack', seed=60 + i, w=0.63, d=0.72, door=1 if i in (2, 5) else 0)
    a = d.against('fwd', 12.6, 'bench_console', w=2.3, seed=11, pics='comms|trace|text')
    d.crew(a)
    d.lay(a, 0.75, [('mug', 0.75, -0.22, 0, dict(color='#c9992e')), ('papers', -0.72, -0.18, 6, dict(n=3, seed=12))])
    b = d.against('aft', 12.7, 'workbench', w=1.9, seed=5)
    d.hang('aft', 12.7, 1.42, 'wall_shelf', w=1.4, seed=17, what='mixed')
    b.put('stool', 0.45, -0.62)
    d.put('cable_reel', 37.2, 11.05, 60, r=0.34)
    d.at(36.75, 11.0, 'fwd').put('carton', 0, 0, 0, 12, seed=4)
    d.put('small_plant', 33.0, 15.0, 'stbd', z=2.06, seed=3)
    d.against('stbd', 33.4, 'shelving', w=1.5, d=0.40, load='parts', seed=8)
    d.poster('stbd', 36.75, 1.25, 'poster:quiz', w=0.40, tilt=2)
    d.poster('fwd', 11.0, 1.35, 'poster:band', w=0.42, tilt=-1.5)
    d.hang('fwd', 14.35, 1.4, 'noticeboard', w=0.6, h=0.7, seed=17)
    d.hang('aft', 14.25, 1.65, 'clock', r=0.11)
    d.switch('stbd', 34.55)
    d.services(11.0, seed=17)
    d.services(13.9, seed=18, tints=('#c9a23a', '#3f6f8f'))
    r.put('string_lights', 34.3, 12.6, 'aft', z=2.36, w=2.3, n=11, drop=0.12, seed=41)
    r.reflect_at = [(35.0, 12.6, 1.5)]
    d.strip_by('aft', 12.7, 0.15, 1.25, 1.405, '#ffc88a', 5.0, 2)
    d.check()
    return r


def stateroom(n: int):
    """Two officers' cabin. The same furniture in all four, and nothing else the same."""
    r = plan(f'stateroom-{n}')
    x0, xc = r.x0, (r.x0 + r.x1) / 2
    look = [
        dict(low='#6d8291', high='#e4e2da', carpet='#6f7d86', blanket='#4c5b6b', curtain='#59677a', chair='#33505f', wood='#a07650'),
        dict(low='#8a9a84', high='#ebe5d8', carpet='#7a8472', blanket='#7a4b3a', curtain='#8a6a4a', chair='#7a4a30', wood='#a07650'),
        dict(low='#8f6a58', high='#e9e2d4', carpet='#7a6a60', blanket='#39434d', curtain='#5d6b52', chair='#39434d', wood='#8a5a3a'),
        dict(low='#77718a', high='#e6e2dc', carpet='#6f6a7c', blanket='#8a5a6a', curtain='#6a5a7a', chair='#5a4a6a', wood='#a07650'),
    ][n - 1]
    style = replace(HAB, low=look['low'], high=look['high'], light='#ffeacb')
    shell(r, style, 100 + n, lights=[(xc, 11.7, True, 1.2), (xc, 13.9, True, 1.0)], strength=13, floor_mat='carpet', floor_tint=look['carpet'])
    d = Dress(r)
    d.against('port', x0 + 1.12, 'bunk_stack', levels=2, seed=10 * n + 3, tidy=0.55, blanket=look['blanket'], curtain=look['curtain'])
    d.against('port', x0 + 2.95, 'lockers', n=3, tint=look['low'], seed=n)
    lamps = ('#c9a02a', '#3f6f5a', '#a8473a', '#7a5a8a')
    a = [
        [('laptop', -0.10, 0.0, 0, dict(pic='nav')), ('desk_lamp', 0.45, 0.14, -30, dict(tint=lamps[0])), ('mug', -0.42, 0.05, 0, dict(color='#4a7a8c')), ('papers', 0.30, -0.12, 0, dict(n=3, seed=7))],
        [('book_open', -0.08, -0.05, 0, dict(tint='#2f4a5f')), ('books', 0.40, 0.10, 10, dict(n=5, seed=6)), ('desk_lamp', -0.48, 0.14, 30, dict(tint=lamps[1])), ('small_plant', 0.08, 0.18, 0, dict(seed=8))],
        [('tablet', -0.08, -0.04, 0, dict(pic='tv:2')), ('desk_lamp', 0.48, 0.14, -30, dict(tint=lamps[2])), ('mug', 0.22, 0.02, 0, dict(color='#a8473a')), ('mug', 0.30, 0.12, 0, dict(color='#e8e4d8', full=0)), ('football', -0.44, 0.08, 0, {})],
        [('laptop', -0.10, 0.0, 0, dict(pic='mail')), ('desk_lamp', 0.48, 0.14, -30, dict(tint=lamps[3])), ('candles', -0.46, 0.10, 0, dict(n=2, seed=4)), ('gift', 0.24, 0.12, 20, dict(tint='#4f6a8a'))],
    ][n - 1]
    d.desk('fwd', 11.75, a, w=1.25, chair_tint=look['chair'], seed=n + 2)
    d.hang('fwd', 11.75, 1.38, 'wall_shelf', w=1.05, seed=20 + n, wood=look['wood'], what=('books', 'books', 'mixed', 'mixed')[n - 1])
    d.against('aft', 12.6, 'washbasins', n=1, seed=30 + n, pitch=0.80)
    d.hang('aft', 11.75, 0.0, 'towel_hung', seed=n, tint=('#d8d4c8', '#c9a06a', '#8fa39b', '#c9b0bb')[n - 1])
    d.put('rug', xc, 12.75, 'port', w=1.6, d=1.0, tint=('#5a6b75', '#9a5a3a', '#4f6a5a', '#7a5a7a')[n - 1], border='#d8cfb8')
    d.hang('fwd', 13.25, 0.0, 'coat_hooks', n=2, seed=40 + n)
    d.at(x0 + 0.35, 14.15, 'aft').put('shoes', 0, 0, 0, 8, seed=n)
    if n == 1:
        d.poster('aft', 13.75, 1.35, 'poster:reach', w=0.46)
        d.put('guitar', r.x1 - 0.30, 13.55, 'fwd')
        d.poster('fwd', 12.75, 1.42, 'photo:4', w=0.16, tilt=3)
    elif n == 2:
        d.poster('aft', 13.75, 1.35, 'poster:film-romance', w=0.44, tilt=-1)
        d.put('plant', r.x1 - 0.42, 13.9, 'fwd', size=0.9, seed=33, kind='broad')
        r.put('string_lights', xc, 12.9, 'port', z=2.52, w=3.2, n=13, drop=0.14, seed=51)
    elif n == 3:
        d.poster('aft', 13.75, 1.35, 'poster:match', w=0.46, tilt=1)
        d.put('duffel', r.x1 - 0.45, 13.85, 'fwd', seed=4, w=0.62)
        d.put('kettlebells', r.x1 - 0.32, 13.25, 'fwd', n=1)
    else:
        for k, (y, z, p, t) in enumerate(((13.55, 1.35, 'drawing:1', 2), (13.92, 1.45, 'drawing:3', -3), (13.62, 1.68, 'photo:11', 4))):
            d.poster('aft', y, z, p, w=0.24 if k < 2 else 0.15, tilt=t)
        d.put('sack', r.x1 - 0.34, 13.55, 'fwd', seed=3, tint='#b9b2a0')
    d.switch('stbd', xc + 0.92)
    r.reflect_at = [(xc, 12.4, 1.45)]
    d.check()
    return r


for _n in range(1, 5):
    room(f'stateroom-{_n}')(lambda n=_n: stateroom(n))


@room('officers-head')
def officers_head():
    r = plan('officers-head')
    style = replace(MEDICAL, low='#8fb0ad', high='#eef0ec', ceiling='#e6eae7', light='#fff6ea')
    shell(r, style, 111, lights=[(58.2, 11.4, True, 1.3), (58.2, 13.4, True, 1.3)], strength=13, floor_mat='tile', floor_tint='#b9c4c0', low_mat='tile', high_mat='tile')
    d = Dress(r)
    d.against('port', 57.4, 'stalls', n=2, seed=3, gap=0.03)
    d.against('port', 59.25, 'stalls', n=1, kind='shower', seed=5, gap=0.03, w=0.98)
    d.against('fwd', 11.75, 'washbasins', n=2, seed=6)
    d.against('aft', 11.6, 'bench', w=1.2, pad='#5f7f7c')
    d.hang('aft', 11.6, 0.0, 'coat_hooks', n=3, seed=21)
    d.hang('aft', 12.75, 1.1, 'towel_shelf', w=0.8, seed=4)
    d.put('bucket', 56.70, 13.35, 'aft')
    d.poster('fwd', 13.1, 1.35, 'poster:sleep', w=0.36)
    d.switch('stbd', 59.15)
    d.at(59.3, 11.95, 'fwd').put('shoes', 0, 0, 0, 20, seed=5)
    r.reflect_at = [(58.2, 12.0, 1.5)]
    d.check()
    return r


@room('officers-stores')
def officers_stores():
    r = plan('officers-stores')
    style = replace(HAB, low='#6f7a78', high='#cfcdc2', light='#fff0de')
    shell(r, style, 121, lights=[(62.1, 11.8, True, 1.2), (62.1, 13.9, True, 1.0)], strength=11, floor_mat='rubber', floor_tint='#8a8f8c')
    d = Dress(r)
    d.against('fwd', 12.9, 'shelving', w=2.0, load='food', seed=3)
    d.against('aft', 12.9, 'shelving', w=2.0, load='linen', seed=6)
    d.against('port', 62.1, 'shelving', w=1.8, load='boxes', seed=9)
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

