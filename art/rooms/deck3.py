"""Deck 3: guns, missiles, marines, the hangar and the ship's stores."""
import math
from dataclasses import replace

from kit.graphics import decal
from kit.mesh import Mesh, cyl, pipe, slab
from rooms.base import plan, shell
from rooms.deck2 import berthing
from rooms.dress import Dress
from rooms.kit import HAB, WEAPONS
from rooms.registry import room

STEEL = replace(WEAPONS, low='#7b8287', high='#c6c8c4', rib='#8f9593', ceiling='#b9bcb9', light='#fbf4e6')


@room('railgun-room')
def railgun_room():
    """Six metres of gun and the people who keep it from tearing the bow off."""
    r = plan('railgun-room')
    shell(r, STEEL, 301, lights=[(x, y, True, 1.5) for x in (12.4, 16.2, 20.0, 22.6) for y in (1.8, 5.4)], strength=13, floor_mat='plate')
    d = Dress(r)
    d.put('railgun', 14.6, 3.15, 'port')
    d.hazard(10.6, 2.15, 17.0, 4.2)
    d.deck('stencil:railgun', 13.6, 5.0, w=1.6)
    d.put('gantry_rail', 12.35, 4.65, 'stbd', w=2.4)
    r.put('hoist', 17.6, 3.15, 'port', z=r.h, drop=1.1)
    d.against('stbd', 18.8, 'slug_rack', cols=8, rows=5, seed=2)
    d.against('stbd', 20.9, 'slug_rack', cols=8, rows=5, seed=3)
    d.against('aft', 2.7, 'capacitors', n=4, rows=2, seed=4)
    d.label('aft', 5.35, 1.35, 'label:danger-hv', w=0.36)
    a = d.against('port', 14.6, 'bench_console', w=2.4, seed=33, pics='weapons|power|temp', body='#7b8287')
    d.crew(a)
    d.lay(a, 0.75, [('mug', 0.80, -0.22, 0, dict(color='#a8473a')), ('clipboard', -0.78, -0.16, 10, {})])
    d.hang('port', 12.3, 1.18, 'whiteboard', w=1.2, h=0.85, pic='board:3')
    d.against('port', 12.3, 'workbench', w=1.7, seed=7)
    d.put('tool_cart', 20.6, 5.9, 200, seed=2)
    d.put('bomb_cart', 18.35, 5.55, 'aft')
    d.against('port', 21.6, 'lockers', n=5, seed=22, tint='#7b8287')
    d.hang('port', 17.2, 0.0, 'oxygen_mask', seed=2)
    d.poster('port', 22.95, 1.30, 'poster:strap-it', w=0.40)
    d.poster('fwd', 6.1, 1.35, 'label:hearing', w=0.32)
    d.label('stbd', 22.9, 1.45, 'stencil:slugs', w=0.42)
    d.hang('port', 19.0, 2.42, 'clock')
    d.switch('port', 18.15)
    d.services(6.3, seed=33, tints=('#4d6f86', '#b3482f'))
    d.services(0.98, seed=34, tints=('#c99a2e', '#c4c8c4'))
    r.reflect_at = [(13.5, 5.2, 1.5), (19.8, 4.2, 1.5)]
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('junior-berthing-b')
def junior_berthing_b():
    r, d = berthing('junior-berthing-b', 311, [('stbd', 25.32), ('stbd', 27.40), ('stbd', 31.10), ('stbd', 33.18)],
                    replace(HAB, low='#8a6a4f', high='#ebe3d1', light='#ffe6c2'), '#7a5a40', ('#7a4b3a', '#5d6b52', '#4c5b6b', '#8a7a5a'),
                    [(26.4, 4.4, True, 1.3), (29.4, 4.4, True, 1.3), (32.4, 4.4, True, 1.3)], '#a69a88')
    d.against('stbd', 29.25, 'lockers', n=4, seed=23, tint='#8a6a4f')
    d.against('fwd', 4.6, 'lockers', n=8, seed=24, tint='#8a6a4f')
    d.against('aft', 4.6, 'lockers', n=8, seed=25, tint='#8a6a4f')
    d.put('rug', 27.0, 5.0, 'port', w=2.6, d=1.7, tint='#7a8a4a', border='#e0d5bb')
    d.against('port', 27.0, 'sofa', w=2.0, tint='#a8553a', seed=31, cushion_tint='#4f7a7c', throw='#c9a06a')
    d.put('coffee_table', 27.0, 5.15, 'stbd', w=0.95)
    d.lay(d.at(27.0, 5.15, 'stbd'), 0.40, [('cards', 0.0, 0.0, 0, dict(seed=51, r=0.20, hands=3)), ('mug', 0.36, 0.10, 0, dict(color='#4a7a8c')), ('mug', -0.36, -0.08, 0, dict(color='#a8473a'))])
    d.put('armchair', 25.55, 5.6, 'aft', tint='#5f7a6a', seed=32)
    d.hang('port', 32.0, 1.35, 'tv', w=1.05, pic='tv:1')
    d.against('port', 32.0, 'cabinet', w=1.5, d=0.42, h=0.85, tint='#8a6a4f', doors=3, drawers=0)
    d.lay(d.at(32.0, 6.6, 'stbd'), 0.85, [('radio', -0.45, 0.02, 0, {}), ('dishes', 0.10, 0.0, 0, dict(seed=22, n=2)), ('small_plant', 0.52, 0.0, 0, dict(seed=31))])
    d.poster('port', 25.2, 1.25, 'poster:arcade', w=0.45, tilt=1)
    d.poster('port', 27.0, 1.40, 'poster:sea', w=0.45)
    d.poster('port', 33.6, 1.25, 'poster:film-romance', w=0.45, tilt=-1)
    d.hang('port', 30.7, 1.15, 'noticeboard', w=0.9, h=0.85, seed=36)
    d.at(26.3, 1.76, 'port').put('boots', 0, 0, 0, 5, seed=24)
    d.at(28.35, 1.78, 'port').put('shoes', 0, 0, 0, -8, seed=25)
    d.at(32.1, 1.76, 'port').put('boots', 0, 0, 0, 9, seed=26)
    d.put('duffel', 33.75, 2.55, 'fwd', seed=24, tint='#5d6b52')
    d.r.put('string_lights', 29.25, 2.0, 'port', z=2.52, w=9.0, n=32, drop=0.14, seed=91)
    d.switch('port', 28.5)
    d.hang('port', 29.5, 2.42, 'clock')
    r.reflect_at = [(27.0, 4.0, 1.5), (31.8, 4.4, 1.5)]
    d.check()
    return r


@room('pd-control')
def pd_control():
    """Three seats, three turrets, and the worst nerves on the ship."""
    r = plan('pd-control')
    style = replace(WEAPONS, low='#56616a', high='#a3aba9', rib='#6f777a', ceiling='#8b9290', light='#e6ebf2')
    shell(r, style, 321, lights=[(36.2, 4.6, True, 1.3), (39.3, 4.6, True, 1.3), (37.75, 2.9, True, 1.1)], strength=10, floor_mat='rubber', floor_tint='#6a7074', high_mat='perf')
    d = Dress(r)
    for i, x in enumerate((35.75, 37.75, 39.75)):
        c = d.at(x, 1.62, 'port')
        c.put('console', left='sensors', middle=('turrets', 'tactical', 'turrets')[i], right='weapons', body='#5f676c')
        d.crew(c, pad='#6b3f38', shell='#5f676c')
        d.poster('stbd', x, 2.30, f'letter:{"ABC"[i]}', w=0.14, tape=False)
    d.at(37.75, 1.62, 'port').put('mug', 0.66, 0.06, 1.0, color='#d9a13b')
    for i, y in enumerate((1.15, 1.82, 2.49)):
        d.against('aft', y, 'rack', seed=90 + i, w=0.62, d=0.68)
    d.against('fwd', 1.5, 'rack', seed=95, w=0.62, d=0.68)
    d.hang('fwd', 3.85, 1.05, 'wall_screen', w=1.7, pic='scope')
    k = d.against('aft', 4.65, 'cabinet', w=1.5, d=0.45, h=0.90, tint='#5f676c', doors=3, drawers=0)
    d.lay(k, 0.90, [('urn', -0.50, 0.02, 0, dict(label='label:coffee')), ('mug', -0.22, -0.06, 0, dict(full=0)), ('mug', -0.12, 0.05, 0, dict(color='#a8473a', full=0)), ('helmet', 0.30, 0.0, 24, {}), ('papers', 0.55, -0.02, 6, dict(n=3, seed=31))])
    d.hang('aft', 4.65, 1.35, 'whiteboard', w=1.2, h=0.8, pic='board:2')
    d.against('fwd', 5.6, 'lockers', n=4, seed=27, tint='#5f676c')
    d.poster('port', 35.6, 1.30, 'poster:hatch', w=0.40)
    d.poster('port', 39.4, 1.35, 'photo:10', w=0.18, tilt=3)
    d.hang('port', 40.1, 1.35, 'intercom')
    d.switch('port', 36.85)
    d.strip(34.9, 0.84, 40.6, 0.875, 2.46, '#ff6a4d', 2.6, 2)
    d.services(6.1, seed=35)
    r.reflect_at = [(37.7, 4.2, 1.5)]
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('missile-magazine')
def missile_magazine():
    """Keep your voice down and your hands to yourself."""
    r = plan('missile-magazine')
    shell(r, STEEL, 331, lights=[(x, y, True, 1.4) for x in (42.8, 45.5, 48.2) for y in (2.6, 5.2)], strength=11, floor_mat='plate')
    d = Dress(r)
    d.against('stbd', 45.4, 'launch_cell', n=5, seed=3, gap=0.05)
    d.hazard(43.0, 1.85, 47.8, 2.75)
    d.put('missile_rack', 41.95, 4.35, 'aft', L=3.4, levels=3, cols=2, seed=4)
    d.put('missile_rack', 49.05, 3.1, 'fwd', L=3.4, levels=3, cols=2, seed=5)
    r.put('hoist', 44.3, 3.4, 'port', z=r.h, drop=0.9)
    d.put('bomb_cart', 46.75, 3.95, 'aft')
    a = d.against('port', 48.2, 'bench_console', w=1.9, seed=37, pics='weapons|temp', body='#7b8287')
    d.crew(a)
    d.against('port', 43.05, 'ammo_crate', seed=6)
    d.label('port', 43.3, 1.45, 'sign:restricted', w=0.36)
    d.label('fwd', 1.35, 1.6, 'label:weapons', w=0.30)
    d.label('aft', 5.6, 1.45, 'label:handsoff', w=0.30)
    d.poster('port', 46.8, 1.35, 'poster:strap-it', w=0.38)
    d.deck('number:4', 45.4, 5.6, w=0.42)
    d.switch('port', 46.15)
    d.services(6.3, seed=37, tints=('#8fb3c9', '#c4c8c4'))
    r.reflect_at = [(45.4, 4.2, 1.5)]
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('marine-berthing')
def marine_berthing():
    """Twelve marines, and everything in line. Almost everything."""
    r, d = berthing('marine-berthing', 341, [('stbd', 63.32), ('stbd', 65.40), ('stbd', 68.70), ('stbd', 70.78)],
                    replace(HAB, low='#6f7a58', high='#dfdcc8', rib='#8f927f', light='#fff0d8'), '#5d6b48', ('#5d6b52',),
                    [(64.4, 4.4, True, 1.3), (67.0, 4.4, True, 1.3), (69.8, 4.4, True, 1.3)], '#8f9384')
    d.against('stbd', 67.05, 'rifle_rack', n=6, seed=3)
    for i, y in enumerate((3.35, 4.10, 4.85)):
        d.at(71.35, y, 'fwd').put('armour', 0, 0, 0, (4, -3, 6)[i], seed=i + 1)
    d.against('aft', 6.15, 'weapon_locker', seed=5)
    d.against('fwd', 4.3, 'lockers', n=8, seed=28, tint='#6f7a58')
    d.put('mess_table', 66.4, 4.45, 'port', w=1.8, d=0.8, top='#b59a72')
    for s, f in ((-1, 'port'), (1, 'stbd')):
        d.put('bench', 66.4, 4.45 - s * 0.62, f, w=1.6, pad='#5d6b52')
    d.lay(d.at(66.4, 4.45, 'port'), 0.742, [('tools', -0.45, 0.05, 0, dict(n=5, seed=4)), ('mug', 0.20, 0.22, 0, dict(color='#5d6b52')), ('cap', 0.62, -0.10, 30, dict(tint='#4d5a4c')), ('mug', 0.75, 0.20, 0, dict(color='#e8e4d8'))])
    q = d.at(66.4, 4.45, 'port')
    q.put('rifle', 0.05, -0.18, 0.742, 4, lying=1)
    d.put('punchbag', 69.7, 5.55, 'stbd', top=r.h - 0.05)
    d.put('dumbbells', 63.6, 6.45, 'stbd', w=1.2, seed=5)
    d.hang('port', 64.6, 1.25, 'whiteboard', w=1.3, h=0.85, pic='board:1')
    d.poster('port', 65.8, 1.25, 'flag', w=0.9, tape=False)
    d.poster('port', 70.2, 1.25, 'poster:recruit', w=0.46)
    d.poster('port', 71.1, 1.35, 'photo:14', w=0.2, tilt=-3)
    d.poster('fwd', 6.2, 1.30, 'poster:match', w=0.44)
    for i, x in enumerate((62.85, 63.35, 64.95, 65.45, 68.25, 68.75, 70.35)):
        d.at(x, 1.76, 'port').put('boots', 0, 0, 0, 0, seed=30 + i)
    d.switch('port', 68.7)
    d.hang('port', 67.6, 2.42, 'clock')
    r.reflect_at = [(64.6, 4.2, 1.5), (69.0, 4.4, 1.5)]
    for x in (63.32, 65.40, 68.70, 70.78):
        d.strip_by('stbd', x, 0.90, 1.9, 0.272, '#ff8a52', 6.0)
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('brig')
def brig():
    """Two cells, one guard, and a book that everyone who has been in here has signed."""
    r = plan('brig')
    style = replace(STEEL, low='#6a7478', high='#b9bdba')
    shell(r, style, 351, lights=[(74.3, 5.2, True, 1.3), (77.6, 5.2, True, 1.3), (73.3, 1.9, True, 0.9), (75.9, 1.9, True, 0.9), (78.6, 1.9, True, 0.9)], strength=10, floor_mat='rubber', floor_tint='#8f9593')
    d = Dress(r)
    y = 3.35
    for i, x in enumerate((73.42, 76.0, 78.58)):
        d.put('cell', x, y, 'port', w=2.44, h=2.5, closed=0 if i == 2 else 1)
        c = d.at(x, 1.15, 'port')
        c.put('cot', -0.12, 0.06, seed=i + 2, use=False)
        d.poster('stbd', x + 0.6, 1.55, f'number:{i + 1}', w=0.15, tape=False)
        if i == 1:
            c.put('book_open', 0.45, 0.0, 0.52, 40)
            c.put('mug', 0.95, 0.12, 0.0)
        r.add(slab(x - 1.29, -y, r.z0 + 2.5, x + 1.29, -y + 0.05, r.z0 + r.h, 0.004).mat('paint', style.rib))
    for x in (74.71, 77.29):
        d.partition(x, r.y0, x, y, tint='#b9bdba')
    d.desk('aft', 5.35, [('monitor', 0.0, 0.12, 0, dict(pic='locked')), ('keyboard', 0.0, -0.14, 0, {}), ('mug', 0.45, 0.0, 0, dict(color='#4f7a55')), ('book_open', -0.48, -0.02, -10, dict(tint='#2f4a5f')), ('desk_lamp', 0.60, 0.16, -30, dict(tint='#4f7a55'))], w=1.4, seed=31)
    d.hang('aft', 5.35, 1.45, 'noticeboard', w=0.9, h=0.7, seed=39)
    d.against('fwd', 5.2, 'lockers', n=5, seed=29, tint='#6a7478')
    d.against('port', 73.6, 'bench', w=1.6, pad='#6a7478')
    d.poster('port', 73.6, 1.30, 'poster:talk', w=0.42)
    d.hang('port', 78.3, 1.35, 'intercom')
    d.hang('port', 76.0, 2.42, 'clock')
    d.switch('port', 77.0)
    d.label('fwd', 6.4, 1.6, 'sign:restricted', w=0.30)
    r.reflect_at = [(76.0, 5.0, 1.5), (73.4, 1.9, 1.5), (76.0, 1.9, 1.5), (78.6, 1.9, 1.5)]
    for x in (73.62, 76.2, 78.78):  # one in every cell, out of reach
        d.hang('stbd', x, 2.30, 'wall_light', tint='#ffb98a', strength=1.4, power=20.0, w=0.30, group='night')
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('forward-stores')
def forward_stores():
    """Rope, rations and spare everything. Behind the last shelf, somebody has made a den."""
    r = plan('forward-stores')
    shell(r, replace(STEEL, low='#7c8374', high='#c9c8bb'), 361, lights=[(x, y, True, 1.4) for x in (14.4, 17.4, 20.2) for y in (11.6, 14.6)], strength=12, floor_mat='plate')
    d = Dress(r)
    for i, x in enumerate((14.1, 16.9, 19.7)):
        d.against('port', x, 'shelving', w=2.5, d=0.55, load=('boxes', 'mixed', 'parts')[i], seed=50 + i, h=2.2)
    d.against('aft', 12.4, 'shelving', w=2.2, load='linen', seed=54)
    d.put('cargo', 19.35, 13.0, 'aft', seed=2)
    d.put('cargo', 17.75, 13.25, 188, seed=3, h=1.0)
    d.put('cargo', 19.5, 11.15, 'stbd', seed=5, h=0.9)
    for i, (x, y) in enumerate(((21.3, 14.35), (21.35, 15.0), (20.75, 10.75))):
        d.at(x, y, 'fwd').put('drum', 0, 0, 0, 20 * i, tint=('#3f6f8f', '#a8553a', '#4f7a55')[i], label=f'box:{5 + i}')
    d.at(18.35, 10.75, 'port').put('crate', 0, 0, 0, 6, label='box:2')
    d.at(18.35, 10.75, 'port').put('crate', 0, 0.0, 0.33, -5, label='box:9', tint='#7a5140')
    d.at(17.6, 10.6, 'port').put('rope', 0, 0, 0, 0, seed=3)
    # The den: a wall of shelves with a gap at the end.
    d.put('shelving', 12.55, 12.35, 'aft', w=2.6, d=0.5, load='boxes', seed=57, h=2.2)
    d.put('armchair', 10.85, 11.55, 60, tint='#8a5a3a', seed=41)
    d.put('rug', 11.25, 12.6, 'stbd', w=1.7, d=1.4, tint='#8f4433', border='#d9b06a')
    d.at(10.75, 13.35, 'aft').put('crate', 0, 0, 0, 4, label='box:4', lid=1)
    d.lay(d.at(10.75, 13.35, 'aft'), 0.335, [('radio', -0.10, 0.02, 0, {}), ('mug', 0.18, 0.02, 0, dict(color='#a8473a'))])
    d.at(10.65, 14.4, 'aft').put('books', 0, 0, 0, 10, n=6, seed=44)
    d.put('floor_lamp', 10.55, 10.75, 'aft')
    d.poster('fwd', 12.6, 1.25, 'poster:film-long-dark', w=0.46, tilt=-1.5)
    d.poster('fwd', 11.7, 1.35, 'photo:15', w=0.18, tilt=4)
    r.put('string_lights', 11.35, 12.3, 'aft', z=2.35, w=3.2, n=14, drop=0.16, seed=95)
    d.poster('stbd', 13.9, 1.30, 'label:dust', w=0.30, tilt=2)
    d.hang('stbd', 17.55, 1.25, 'whiteboard', w=0.9, h=0.7, pic='board:2')
    d.switch('stbd', 16.95)
    d.services(10.95, seed=39)
    r.reflect_at = [(15.8, 12.2, 1.5), (18.4, 12.0, 1.5), (11.3, 12.6, 1.4)]
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('armory')
def armory():
    """Every weapon signed out, signed in, and cleaned twice."""
    r = plan('armory')
    shell(r, replace(STEEL, low='#5f6a58', high='#bfc2b4'), 371, lights=[(50.2, 12.0, True, 1.3), (53.0, 12.0, True, 1.3), (51.6, 14.6, True, 1.5)], strength=11, floor_mat='rubber', floor_tint='#7f857c')
    d = Dress(r)
    d.against('port', 50.15, 'rifle_rack', n=10, seed=2)
    d.against('port', 53.05, 'rifle_rack', n=10, seed=6, gaps=3)
    for i, y in enumerate((11.0, 11.95, 12.9)):
        d.against('aft', y, 'weapon_locker', seed=20 + i, open=1 if i == 1 else 0)
    d.against('fwd', 13.55, 'workbench', w=2.2, seed=9, tint='#5f6a58', vise=1)
    d.hang('fwd', 13.55, 0.0, 'tool_wall', w=1.7, seed=4)
    d.at(49.6, 13.5, 'fwd').put('stool', 0, 0)
    d.at(48.95, 11.2, 'aft').put('ammo_crate', 0, 0, 0, 0, seed=8)
    d.at(54.45, 14.1, 'fwd').put('armour', 0, 0, 0, 4, seed=7)
    d.at(54.45, 14.85, 'fwd').put('armour', 0, 0, 0, -4, seed=8, visor=0)
    d.put('mess_table', 51.7, 13.0, 'port', w=1.6, d=0.75, top='#7b8287')
    q = d.at(51.7, 13.0, 'port')
    q.put('rifle', -0.10, 0.10, 0.742, -6, lying=1)
    d.lay(q, 0.742, [('tools', 0.35, -0.12, 8, dict(n=4, seed=6)), ('clipboard', -0.58, -0.16, 12, {}), ('mug', 0.70, 0.22, 0, dict(color='#5d6b52'))])
    d.label('stbd', 50.2, 1.45, 'sign:restricted', w=0.40)
    d.poster('stbd', 53.8, 1.30, 'poster:recruit', w=0.42)
    d.strip(49.0, 16.16, 54.2, 16.195, 2.46, '#ff7a5a', 1.8, 2)
    d.switch('stbd', 52.75)
    r.reflect_at = [(51.6, 11.8, 1.5)]
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('stores')
def stores():
    """Spare parts at one end, spare missiles at the other, and a storekeeper who worries about it."""
    r = plan('stores')
    shell(r, replace(STEEL, low='#8a7a4f', high='#cfcab8'), 381, lights=[(x, y, True, 1.4) for x in (56.8, 59.4, 62.0, 64.4) for y in (11.7, 14.6)], strength=11, floor_mat='plate')
    d = Dress(r)
    d.against('port', 56.6, 'shelving', w=2.5, d=0.55, load='parts', seed=60, h=2.2)
    d.against('port', 59.3, 'shelving', w=2.5, d=0.55, load='parts', seed=61, h=2.2)
    d.against('fwd', 13.0, 'shelving', w=2.6, d=0.5, load='mixed', seed=62, h=2.2)
    d.put('shelving', 58.0, 13.2, 'stbd', w=2.4, d=0.5, load='parts', seed=63, h=2.0)
    d.desk('stbd', 60.35, [('monitor', 0.0, 0.12, 0, dict(pic='text')), ('keyboard', 0.0, -0.14, 0, {}), ('papers', 0.45, 0.0, 6, dict(n=6, seed=41)), ('mug', -0.50, 0.0, 0, dict(color='#c9992e')), ('desk_lamp', -0.58, 0.18, 30, dict(tint='#a8332a'))], w=1.5, seed=33, chair_tint='#5a5f4a')
    d.hang('stbd', 60.35, 1.4, 'noticeboard', w=1.1, h=0.75, seed=43)
    d.partition(61.15, 12.6, 61.15, 16.36, h=2.2, tint='#a9aba0')
    d.put('missile_rack', 64.95, 14.55, 'fwd', L=3.0, levels=3, cols=1, seed=9)
    d.hazard(61.9, 12.4, 64.35, 15.9)
    for i, x in enumerate((61.85, 62.75)):
        d.at(x, 15.95, 'stbd').put('ammo_crate', 0, 0, 0, 3 * i, seed=11 + i)
    d.put('bomb_cart', 62.6, 13.7, 'stbd')
    d.at(56.0, 10.75, 'port').put('carton', 0, 0, 0, 8, seed=15)
    d.at(65.15, 10.85, 'port').put('cable_reel', 0, 0, 0, 30)
    d.label('stbd', 64.75, 1.45, 'label:weapons', w=0.30)
    d.poster('stbd', 56.2, 1.30, 'poster:hatch', w=0.40)
    d.label('port', 63.0, 1.55, 'stencil:ammo', w=0.45)
    d.switch('stbd', 58.35)
    d.switch('stbd', 62.45)
    d.services(10.9, seed=41, tints=('#c4c8c4', '#4d6f86'))
    r.reflect_at = [(58.0, 11.8, 1.5), (63.2, 11.6, 1.5)]
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('dc-central')
def dc_central():
    """When something burns or leaks, it is a light on this wall first."""
    r = plan('dc-central')
    style = replace(STEEL, low='#a8553a', high='#cfcfc8')
    shell(r, style, 391, lights=[(70.0, 11.9, True, 1.3), (73.2, 11.9, True, 1.3), (70.0, 14.2, True, 1.3), (73.2, 14.2, True, 1.3)], strength=11, floor_mat='rubber', floor_tint='#8f9593')
    d = Dress(r)
    d.hang('port', 71.6, 1.18, 'status_board', w=3.4, h=1.30)
    for i, x in enumerate((70.35, 72.85)):
        c = d.at(x, 14.75, 'stbd')
        c.put('console', left='damage', middle=('pumps', 'power')[i], right='temp', body='#8f9593')
        d.crew(c, pad='#7a3a2c', shell='#7b8287')
    d.put('chart_table', 71.6, 12.4, 'port', w=1.7, d=0.95, pic='damage')
    d.lay(d.at(71.6, 12.4, 'port'), 0.905, [('papers', 0.50, 0.12, 8, dict(n=3, seed=47)), ('mug', -0.68, -0.28, 0, dict(color='#e8e4d8'))])
    d.hang('fwd', 13.5, 0.0, 'coat_hooks', n=5, seed=45, tints='#c9a02a|#c9a02a|#a8332a|#c9a02a|#c9a02a')
    d.against('fwd', 13.5, 'bench', w=1.7, pad='#7a3a2c')
    for i, y in enumerate((12.95, 13.35, 13.75, 14.1)):
        d.at(68.75, y, 'aft').put('boots', 0, 0, 0, 0, seed=50 + i)
    d.against('fwd', 11.35, 'shelving', w=1.3, d=0.42, load='parts', seed=66)
    d.against('aft', 11.6, 'lockers', n=6, seed=35, tint='#a8332a')
    d.hang('aft', 13.4, 0.0, 'hose_reel')
    d.hang('aft', 14.1, 0.0, 'oxygen_mask', seed=4)
    d.hang('aft', 14.5, 0.0, 'oxygen_mask', seed=5)
    d.at(74.6, 13.3, 'fwd').put('toolbox', 0, 0, 0, 4, seed=5)
    d.at(74.55, 14.0, 'fwd').put('jerrycan', 0, 0, 0, 0, tint='#8a7a3a')
    d.hang('stbd', 69.6, 1.20, 'whiteboard', w=1.4, h=0.9, pic='board:1')
    d.poster('stbd', 73.4, 1.30, 'poster:hatch', w=0.42)
    d.hang('stbd', 74.3, 1.35, 'intercom')
    d.hang('stbd', 71.6, 2.42, 'clock')
    d.switch('stbd', 72.55)
    d.services(10.9, seed=43, tints=('#b3482f', '#b3482f'))
    r.reflect_at = [(71.6, 13.4, 1.5)]
    d.night_lamps('#ffb27c')
    d.check()
    return r


@room('hangar')
def hangar():
    """Two decks high: a gallery along the passage side, stairs down, and the cutter in her cradle."""
    r = plan('hangar')
    drop = 3.5
    r.z0 -= drop
    r.h += drop
    r.door_z = drop
    style = replace(STEEL, low='#6f7f86', high='#c3c7c2', rib='#8a9296', ceiling='#a9afad', light='#fff6e6')
    lights = [(x, y, True, 1.6) for x in (26.6, 30.4, 34.2, 38.0, 41.8, 44.6) for y in (13.0, 15.4)] + [(x, 11.1, True, 1.3) for x in (27.0, 31.6, 37.0, 42.4)]
    shell(r, style, 401, lights=lights, strength=34, floor_mat='plate')
    d = Dress(r)
    X0, X1, Y0, Y1 = r.x0, r.x1, r.y0, r.y1
    edge, top_x, foot_x = 12.1, 30.0, 25.3

    # The gallery: a plated deck on beams, a rail along its edge, stairs down at the forward end.
    g = Mesh()
    for i in range(18):
        a, b = X0 + (X1 - X0) * i / 18, X0 + (X1 - X0) * (i + 1) / 18
        g += slab(a, -edge, drop - 0.05, b, -Y0, drop, 0.001).mat('plate')
    g += slab(X0, -edge, drop - 0.26, X1, -edge + 0.10, drop - 0.05, 0.006).mat('paint_worn', '#c99a2e').worn(0.8)
    for i in range(10):
        x = X0 + 0.3 + (X1 - X0 - 0.6) * i / 9
        g += slab(x - 0.05, -edge + 0.10, drop - 0.22, x + 0.05, -Y0, drop - 0.05, 0.006).mat('paint', style.rib)
    for x in (30.6, 35.6, 40.6):
        g += slab(x - 0.07, -edge + 0.02, 0, x + 0.07, -edge + 0.16, drop - 0.05, 0.01).mat('paint_worn', '#8a9296').worn(0.8)
        g += slab(x - 0.14, -edge - 0.05, 0, x + 0.14, -edge + 0.23, 0.02, 0.004).mat('steel_dark')
    r.add(g.at(0, 0, r.z0), lit='atlas', density=16)
    r.solids.append((X0, Y0, r.z0 + drop - 0.26, X1, edge, r.z0 + drop))
    d.rail([(top_x + 0.02, edge - 0.05), (X1 - 0.05, edge - 0.05)], drop, mat='steel', bars=2)
    d.strip(27.5, 11.0, 43.0, 11.06, drop - 0.28, '#fff0d8', 5.0, 2)

    # Stairs: twenty steps down along the gallery's edge.
    n, run = 20, (top_x - foot_x) / 20
    s = Mesh()
    ya, yb = edge, edge + 1.0
    for i in range(n):
        x1, z1 = top_x - i * run, drop * (n - 1 - i) / n
        if i < n - 1:
            s += slab(x1 - run - 0.02, -yb + 0.03, z1 - 0.035, x1, -ya - 0.03, z1, 0.004).mat('plate')
            s += slab(x1 - run - 0.02, -yb + 0.03, z1 - 0.036, x1 - run + 0.02, -ya - 0.03, z1 + 0.001, 0.002).mat('paint_worn', '#c99a2e')
    ang = math.degrees(math.atan2(drop, top_x - foot_x))
    length = math.hypot(drop, top_x - foot_x)
    for y in (ya + 0.02, yb - 0.02):
        s += slab(0, -0.02, -0.28, length, 0.02, 0.0, 0.004).mat('paint_worn', '#c99a2e').worn(0.8).ry(-ang).at(foot_x, -y, 0.06)
        s += pipe([(foot_x + 0.02, -y, 0.0), (foot_x + 0.02, -y, 0.95), (top_x, -y, drop + 0.95), (top_x, -y, drop)], 0.019, 0.08, 9).mat('steel')
        s += pipe([(foot_x + 0.02, -y, 0.48), (top_x, -y, drop + 0.48)], 0.010, 0, 7).mat('steel')
        for i in range(1, 5):
            x = foot_x + (top_x - foot_x) * i / 5
            s += cyl(0.013, 0.92, 8).at(x, -y, drop * i / 5 + 0.03).mat('steel')
    r.add(s.at(0, 0, r.z0))
    r.floors = [(X0, Y0, X1, Y1, 0.0), (X0, Y0, X1, edge, drop)]
    r.ramps = [(foot_x, ya, top_x, yb, 0.0, drop, 'x')]
    for i in range(n):
        x1 = top_x - i * run
        r.solids.append((x1 - run, ya, r.z0, x1, yb, r.z0 + drop * (n - 1 - i) / n))
    for y in (yb - 0.02,):
        r.solids.append((foot_x, y - 0.02, r.z0, top_x, y + 0.02, r.z0 + drop + 0.95))

    # The boat, her shore lines, and the big door she leaves by.
    d.put('cutter', 34.6, 14.72, 'port')
    d.hazard(29.6, 13.3, 39.4, 16.1)
    d.deck('stencil:cutter', 41.3, 13.4, w=1.7)
    door = Mesh()
    for i in range(9):
        door += slab(29.0, 0.0, 0.10 + i * 0.50, 40.2, 0.05, 0.58 + i * 0.50, 0.012).mat('paint_worn', '#b9a052' if i in (0,) else '#9aa3a2').worn(0.6)
    for x in (28.85, 40.35):
        door += slab(x - 0.16, -0.05, 0, x + 0.16, 0.10, 4.75, 0.015).mat('paint_worn', '#c99a2e').worn(0.9)
    door += slab(28.7, -0.05, 4.60, 40.5, 0.10, 4.90, 0.015).mat('paint_worn', '#c99a2e').worn(0.9)
    door += decal('number:1', h=1.1).at(30.6, -0.004, 2.3) + decal('number:1', h=1.1).at(38.6, -0.004, 2.3)
    r.add(door.at(0, -Y1 + 0.02, r.z0), lit='atlas', density=14)
    r.put('crane_hook', 35.0, 14.7, 'port', z=r.h, w=7.0, drop=1.3)
    d.put('chocks', 32.4, 13.35, 'port')
    d.put('chocks', 36.6, 13.4, 20)
    d.put('fuel_cart', 40.9, 15.55, 200)
    d.put('tool_cart', 31.0, 12.95 + 0.25, 'aft', seed=6)
    d.put('work_lamp', 39.65, 13.0, 235)
    d.at(39.9, 14.2, 'fwd').put('toolbox', 0, 0, 0, 20, seed=9, open=1)
    d.at(33.4, 12.95, 'port').put('jerrycan', 0, 0, 0, 0)

    # Aft: the boarding airlock with its suits.
    a = d.at(X1 - 0.23, 14.4, 'fwd')
    a.put('airlock', 0, 0)
    d.label('aft', 14.4, 2.75, 'sign:airlock', w=0.95)
    d.hazard(43.9, 13.3, 45.5, 15.5)
    for i, x in enumerate((41.9, 42.75, 43.6)):
        d.at(x, 15.92, 'stbd').put('spacesuit', 0, 0, 0, (4, -5, 3)[i], seed=i + 1)
    d.hang('aft', 12.75, 1.35, 'intercom')

    # Under the gallery: a bench, parts, lockers.
    d.against('stbd', 33.2, 'workbench', w=2.4, seed=13)
    d.hang('stbd', 33.2, 0.0, 'tool_wall', w=2.0, seed=9)
    d.against('stbd', 36.4, 'shelving', w=2.4, d=0.5, load='parts', seed=70, h=2.2)
    d.against('stbd', 39.0, 'shelving', w=2.4, d=0.5, load='mixed', seed=71, h=2.2)
    d.against('stbd', 42.4, 'lockers', n=8, seed=37, tint='#6f7f86')
    d.against('stbd', 30.6, 'gas_bottles', n=4, seed=3)
    d.at(26.2, 10.95, 'port').put('cargo', 0, 0, 0, 4, seed=12, h=1.1)
    d.at(27.7, 10.9, 'port').put('cargo', 0, 0, 0, -3, seed=13, h=0.8)
    d.at(26.6, 14.6, 'aft').put('cargo', 0, 0, 0, 5, seed=14)
    d.at(26.5, 15.75, 'aft').put('crate', 0, 0, 0, 8, w=0.8, d=0.6, h=0.5, label='box:10')
    d.at(28.0, 15.8, 'stbd').put('cable_reel', 0, 0, 0, 20)

    # Up on the gallery: the flight boss's desk, helmets, a plant that likes the noise.
    q = d.at(43.6, Y0 + 0.42, 'port', drop)
    q.put('bench_console', w=2.2, seed=51, pics='airlock|suit|comms', body='#7b8287')
    q.put('crew_seat', 0, -0.66, 0, 180, use=False)
    q.put('mug', 0.72, -0.22, 0.75, color='#4a7a8c')
    q = d.at(39.4, Y0 + 0.24, 'port', drop)
    q.put('lockers', n=6, seed=39, tint='#c99a2e')
    q = d.at(28.0, Y0 + 0.30, 'port', drop)
    q.put('bench', w=1.7, pad='#6f7f86')
    d.at(25.0, 10.7, 'aft', drop).put('plant', 0, 0, 0, 0, size=1.0, seed=71, kind='broad')
    for side, along, z, pic, w in (('stbd', 31.0, 1.35, 'poster:hatch', 0.42), ('stbd', 29.6, 1.35, 'poster:strap-it', 0.42), ('stbd', 37.2, 1.45, 'label:eyes', 0.30), ('fwd', 11.4, 1.4, 'deck:3', 0.6)):
        d.poster(side, along, drop + z, pic, w)
    d.hang('stbd', 41.4, drop + 1.25, 'whiteboard', w=1.2, h=0.85, pic='board:3')
    d.hang('stbd', 35.0, drop + 2.42, 'clock', r=0.18)
    d.use(33.0, edge - 0.50, 180, 'lean', z=drop, prop='rail')
    d.use(37.6, edge - 0.50, 180, 'lean', z=drop, prop='rail')
    r.reflect_at = [(28.0, 13.9, 2.4), (34.6, 12.6, 1.6), (42.0, 14.0, 1.8), (30.0, 11.1, drop + 1.5), (40.0, 11.1, drop + 1.5)]
    print(f'  {r.id}: {len(r.placed)} things, {len(r.uses)} places for people')
    return r

