"""Deck 2: where the crew eats, sleeps, washes and spends its evenings."""
from dataclasses import replace

from kit.parts import rng
from rooms.base import outside, plan, shell
from rooms.dress import Dress
from rooms.kit import HAB, MEDICAL
from rooms.registry import room


@room('crew-mess')
def crew_mess():
    """36 seats, two windows, one hot counter. The heart of the ship."""
    r = plan('crew-mess')
    style = replace(HAB, low='#8f6a58', high='#ebe5d8', rib='#b7b3a6', ceiling='#e4e1d8', light='#ffe8cc')
    lights = [(x, y, True, 1.45) for x in (31.6, 34.4, 37.3, 40.2, 43.0) for y in (1.75, 4.35)] + [(44.9, 3.2, False, 1.45)]
    shell(r, style, 11, floor_mat='vinyl', floor_tint='#cfc3ab', checks='#a87a5c', lights=lights, strength=18)
    d = Dress(r)
    top = 0.742

    # Four tables by the windows, long benches bolted down, dinner in full swing.
    for i, x in enumerate((33.15, 35.55, 39.55, 41.95)):
        d.put('mess_table', x, 1.72, 'aft', w=1.95, d=0.8, top='#c79b6a')
        for s, f in ((-1, 'aft'), (1, 'fwd')):
            d.put('bench', x + s * 0.63, 1.72, f, w=1.85, pad=('#5a6b62', '#8a4f3a', '#5a6b62', '#3f5f72')[i])
        r.put('pendant', x, 1.72, 'port', z=r.h, drop=0.95, tint=('#c95f38', '#4f8a96', '#d9a63a', '#5f8f68')[i])
        t = d.at(x, 1.72, 'aft', top)
        t.put('condiments', -0.72 if i % 2 else 0.05, 0, 0, 20 * i, seed=i + 1)
        plan_ = [
            [('meal', 0.55, -0.23, 0, dict(kind='stew', seed=4, eaten=0.3)), ('meal', -0.45, 0.23, 180, dict(kind='stew', seed=9, eaten=0.7)), ('mug', 0.30, -0.10, 0, dict(color='#4a7a8c')), ('mug', -0.18, 0.12, 0, dict(color='#e8e4d8')), ('glass_tumbler', -0.62, 0.02, 0, {})],
            [('meal', 0.40, 0.23, 180, dict(kind='curry', seed=5, eaten=0.1)), ('meal', -0.10, -0.23, 0, dict(kind='curry', seed=12, eaten=0.5, tray='#8a7a5a')), ('meal', 0.62, -0.24, 0, dict(kind='rice', seed=3, eaten=0.8)), ('glass_tumbler', 0.14, 0.12, 0, {}), ('mug', 0.32, -0.12, 0, dict(color='#a8473a')), ('dishes', -0.35, 0.16, 0, dict(seed=3, n=2))],
            [('cards', 0.25, 0.0, 90, dict(seed=5, r=0.30)), ('mug', -0.18, -0.26, 0, dict(color='#d9a13b')), ('mug', 0.62, 0.24, 0, dict(color='#e8e4d8', full=0)), ('glass_tumbler', 0.60, -0.26, 0, {}), ('book_open', -0.45, 0.20, 170, {})],
            [('meal', -0.35, 0.23, 180, dict(kind='pasta', seed=8, eaten=0.2)), ('tablet', 0.35, -0.20, 14, dict(pic='mail')), ('mug', 0.05, -0.25, 0, dict(color='#4f7a55')), ('dishes', 0.70, 0.20, 0, dict(seed=7, n=3)), ('papers', 0.42, 0.18, 160, dict(n=2, seed=3))],
        ][i]
        for name, dx, dy, a, kw in plan_:
            t.put(name, dx, dy, 0, a, **kw)

    # Three round-the-table tables with loose chairs, nearer the passage.
    shells = ('#b9532f', '#3f6f7a', '#c9992e')
    for i, x in enumerate((34.75, 37.65, 40.55)):
        d.put('mess_table', x, 4.30, 'stbd', w=1.75, d=0.8, top='#c9a478')
        t = d.at(x, 4.30, 'stbd', top)
        g = rng(60 + i)
        n = 0
        for s in (-1, 1):
            for dx in (-0.55, 0.0, 0.55):
                pull = g.uniform(0.0, 0.10) if g.random() < 0.7 else g.uniform(0.15, 0.26)
                t.put('chair', dx + g.uniform(-0.03, 0.03), s * (0.60 + pull), -top, (0 if s > 0 else 180) + g.uniform(-10, 10), shell=shells[(i + n // 2) % 3])
                n += 1
        t.put('condiments', 0.0, 0.0, 0, 15 * i, seed=20 + i)
        for name, dx, dy, a, kw in [
            [('chess', -0.52, 0.0, 90, dict(seed=4)), ('mug', -0.18, 0.24, 0, dict(color='#7a4f8a')), ('mug', 0.5, -0.22, 0, dict(color='#e8e4d8')), ('book_open', 0.55, 0.20, 180, dict(tint='#2f4a5f'))],
            [('meal', -0.55, -0.23, 0, dict(kind='rice', seed=14, eaten=0.4)), ('meal', 0.02, 0.23, 180, dict(kind='stew', seed=15, eaten=0.1)), ('meal', 0.55, -0.23, 0, dict(kind='curry', seed=17, eaten=0.6, tray='#8a7a5a')), ('glass_tumbler', -0.28, -0.12, 0, {}), ('mug', 0.28, 0.16, 0, dict(color='#a8473a')), ('glass_tumbler', 0.27, -0.10, 0, dict(full=0))],
            [('laptop', 0.42, -0.05, 6, dict(pic='text')), ('papers', 0.0, -0.24, 0, dict(n=5, seed=6)), ('mug', 0.72, 0.18, 0, dict(color='#4a7a8c')), ('dishes', -0.55, 0.2, 0, dict(seed=8, n=1)), ('clipboard', -0.45, -0.2, 12, {})],
        ][i]:
            t.put(name, dx, dy, 0, a, **kw)

    # Forward end: somewhere soft to sit, and the coffee that keeps the ship flying.
    d.put('rug', 30.75, 1.85, 'stbd', w=2.6, d=2.0, tint='#9a4c38', border='#d9b06a')
    d.against('fwd', 1.75, 'sofa', w=2.0, tint='#587a68', seed=3)
    d.put('armchair', 31.55, 1.11, 'port', tint='#b87440', seed=2)
    d.put('coffee_table', 30.95, 1.85, 'aft', w=0.95)
    c = d.at(30.95, 1.85, 'aft', 0.40)
    c.put('books', -0.25, 0.05, 0, 20, n=3, seed=5)
    c.put('mug', 0.12, -0.1, color='#c9992e')
    c.put('dishes', 0.32, 0.08, n=1, seed=2)
    d.put('floor_lamp', 29.42, 0.92, 'aft')
    d.against('fwd', 3.42, 'bookcase', w=0.95, h=1.75, seed=9, wood='#a07650')
    d.put('guitar', 29.62, 2.94, 'aft')
    d.put('plant', 32.35, 1.08, 'port', size=1.15, seed=4, kind='tall')

    d.against('fwd', 5.05, 'counter', w=1.9, d=0.62, tint='#8f6a58', seed=4)
    b = d.at(29.14 + 0.32, 5.05, 'aft', 0.92)
    b.put('coffee_machine', 0.42, 0.02, tint='#8a2f26')
    b.put('urn', -0.10, 0.04, label='label:tea')
    b.put('urn', -0.42, 0.04, tint='#8f9a9c', label='label:coffee')
    for k in range(4):
        b.put('mug', 0.05 + 0.10 * (k % 2) + 0.02, -0.20 + 0.10 * (k // 2) - 0.03, color=('#e8e4d8', '#4a7a8c', '#a8473a', '#d9a13b')[k], full=0)
    b.put('dishes', -0.78, 0.0, n=4, seed=5)
    d.hang('fwd', 5.45, 0.24, 'mug_rack', n=8, seed=6, w=0.8)
    d.poster('fwd', 5.45, 1.88, 'label:mug', w=0.36, tilt=-1.5)
    d.poster('fwd', 4.35, 1.42, 'poster:quiz', w=0.36)
    d.poster('fwd', 1.68, 1.36, 'map:reach', w=1.15)
    d.poster('fwd', 2.45, 1.42, 'drawing:1', tilt=2)

    # Aft end: the hot counter, a tray stack, the galley's hatch and the menu.
    d.put('serving_counter', 44.26, 2.95, 'fwd', w=3.7, d=0.78, seed=5)
    d.against('aft', 1.35, 'fridge', w=0.95, h=1.95, d=0.62, doors=1, seed=4)
    d.against('aft', 3.75, 'counter', w=1.9, d=0.42, tint='#8a938f', seed=8, mat='steel', top_mat='steel', top='#c9ccc8')
    k = d.at(45.86 - 0.22, 3.75, 'fwd', 0.92)
    k.put('dishes', -0.7, 0.0, n=6, seed=11)
    k.put('dishes', -0.4, 0.0, n=8, seed=12)
    k.put('urn', 0.55, 0.0, tint='#8f9a9c', label='label:soup')
    k.put('coffee_machine', 0.12, 0.0)
    d.hang('aft', 3.75, 1.50, 'whiteboard', w=1.5, h=1.0, pic='board:menu')
    d.hang('aft', 5.35, 0.0, 'utensils', w=0.7, seed=3)
    d.hang('aft', 2.25, 1.40, 'wall_shelf', w=0.7, seed=4)
    d.put('tray_trolley', 43.95, 5.62, 'stbd', seed=3)

    # Port side, between the two archways: the ship's living-room wall.
    d.against('port', 37.5, 'cabinet', w=1.9, d=0.42, h=0.88, tint='#8f6a58', doors=4, drawers=2)
    s = d.at(37.5, 6.86 - 0.25, 'stbd', 0.88)
    s.put('radio', -0.62, 0.02)
    s.put('small_plant', 0.70, 0.0, seed=3)
    s.put('ship_model', 0.18, 0.02, w=0.46)
    s.put('gift', -0.22, 0.05)
    d.hang('port', 37.5, 1.32, 'tv', w=1.25, pic='tv:2')
    d.hang('port', 35.35, 1.18, 'noticeboard', w=1.3, h=0.85, seed=4)
    d.poster('port', 39.15, 1.22, 'poster:match', tilt=-1)
    d.poster('port', 34.25, 1.25, 'poster:strap-it', w=0.38)
    d.against('port', 35.0, 'bin', tint='#5f6a6e', r=0.19, h=0.62)
    d.against('port', 40.2, 'vending', seed=3)
    d.hang('stbd', 37.5, 1.18, 'picture', pic='art:1', w=0.95)
    d.against('stbd', 37.5, 'cabinet', w=1.35, d=0.36, h=0.72, tint='#a07650', mat='wood', doors=3, drawers=0, top='#a07650', top_mat='wood')
    w = d.at(37.5, r.y0 + 0.24, 'port', 0.72)
    w.put('plant', -0.48, 0.0, 0, size=0.62, seed=8, kind='broad', solid=False)
    w.put('football', 0.42, 0.02)
    w.put('books', 0.05, 0.0, n=5, seed=12)
    d.poster('stbd', 44.4, 1.20, 'poster:sea')
    d.poster('stbd', 45.25, 1.28, 'poster:talk', w=0.36)
    d.poster('stbd', 30.4, 1.25, 'poster:tamsin', tilt=-1)
    d.hang('stbd', 31.15, 1.55, 'wall_light')
    d.hang('port', 44.6, 2.12, 'clock')
    d.poster('port', 45.2, 1.35, 'poster:sleep', w=0.36)
    for x in (31.05, 43.95):
        d.switch('port', x)

    # Overhead: services along the passage side, warm bulbs strung over the tables.
    d.services(5.95, seed=5)
    for i, x in enumerate((33.0, 36.0, 39.0, 42.0)):
        r.put('string_lights', x, 3.02, 'port', z=2.62, w=3.0, n=13, drop=0.20, seed=20 + i)
    r.put('bunting', 34.4, 0.80, 'port', z=2.56, w=3.4, n=13)
    r.put('bunting', 40.8, 0.80, 'port', z=2.56, w=3.4, n=13)
    r.reflect_at = [(33.0, 3.1, 1.5), (37.5, 3.1, 1.5), (42.5, 3.1, 1.5)]
    d.check()
    return r


@room('sickbay')
def sickbay():
    """Four beds, a place to operate, and a doctor's desk with the lamp always on."""
    r = plan('sickbay')
    lights = [(x, y, True, 1.4) for x in (12.4, 16.4, 18.8, 21.2) for y in (2.0, 5.0)]
    shell(r, replace(MEDICAL, low='#8fbab6', high='#eef1ee', ceiling='#eaeeeb'), 131, lights=lights, strength=14, floor_mat='vinyl', floor_tint='#d3dad5')
    d = Dress(r)
    # Forward: the operating table under its lamp.
    d.put('surgery_table', 12.45, 3.15, 'port')
    r.put('surgical_light', 12.45, 3.45, 'port', z=r.h)
    d.put('vitals', 11.15, 2.75, 60, bag=1)
    d.put('med_trolley', 13.72, 3.75, 'port', seed=2)
    d.against('fwd', 1.35, 'med_cabinet', w=1.0, seed=3)
    d.against('fwd', 2.45, 'med_cabinet', w=1.0, seed=5)
    k = d.against('fwd', 4.75, 'sink_unit', w=1.5, bowls=1, dirty=0)
    d.hang('fwd', 4.75, 1.45, 'wall_cupboard', w=1.4, tint='#8fbab6')
    d.lay(k, 0.90, [('folded', 0.52, 0.05, 0, dict(n=3, seed=4, tints='#8fc0bb|#e6ebe8|#8fc0bb'))])
    for y in (1.72, 3.72):
        d.put('screen_curtain', 14.55, y, 'aft', drawn=0.5 if y < 2 else 0.25, seed=int(y))
    # The ward: heads to the hull, a monitor and a little table each.
    for i, x in enumerate((15.95, 17.95, 19.95, 21.95)):
        d.put('hospital_bed', x, 1.78, 'fwd', blanket=('#8fc0bb', '#a9bcd0', '#8fc0bb', '#c9d8c0')[i], raised=(22, 30, 8, 22)[i], seed=i + 1)
        if i < 3:
            d.put('vitals', x + 0.80, 1.05, 'port', bag=i % 2)
            d.put('screen_curtain', x + 1.02, 1.75, 'aft', drawn=(0.35, 0.8, 0.3)[i], seed=20 + i)
        d.poster('stbd', x, 1.55, f'number:{i + 1}', w=0.14, tape=False)
    d.at(15.35, 2.25, 'port').put('side_table', 0, 0, r=0.19, h=0.72)
    d.lay(d.at(15.35, 2.25, 'port'), 0.72, [('glass_tumbler', 0.06, -0.05, 0, {}), ('book_open', -0.03, 0.05, 160, dict(tint='#7a4b3a'))])
    d.put('chair', 17.25, 2.75, 40, shell='#5f8f8c')
    # Port side: the scanner, the doctor's corner.
    d.put('scanner', 20.0, 5.75, 'stbd')
    d.desk('aft', 5.15, [('laptop', -0.12, 0.0, 0, dict(pic='xray')), ('desk_lamp', 0.55, 0.14, -30, dict(tint='#c9a02a')), ('papers', 0.32, -0.12, 0, dict(n=5, seed=9)), ('mug', -0.46, 0.08, 0, dict(color='#a8473a')), ('small_plant', -0.60, 0.20, 0, dict(seed=5))], w=1.5, seed=14, chair_tint='#3f6f6c')
    d.hang('aft', 5.15, 1.35, 'wall_screen', w=0.95, pic='xray')
    d.hang('aft', 3.95, 1.38, 'whiteboard', w=0.8, h=0.7, pic='board:1')
    d.against('port', 14.2, 'cabinet', w=1.5, d=0.45, h=0.90, tint='#8fbab6', doors=3, drawers=3, top='#e6ebe8')
    d.lay(d.at(14.2, 6.62, 'stbd'), 0.90, [('folded', -0.45, 0.0, 0, dict(n=5, seed=8, tints='#e6ebe8|#a9bcd0|#e6ebe8')), ('glass_tumbler', 0.1, 0.0, 0, {})])
    d.hang('port', 14.95, 1.20, 'defib')
    d.poster('port', 13.0, 1.25, 'poster:sleep', w=0.42)
    d.poster('port', 11.6, 1.30, 'label:heart', w=0.36, tape=False)
    d.hang('port', 17.4, 1.15, 'noticeboard', w=0.9, h=0.7, seed=18)
    d.against('port', 18.2, 'office_chair', tint='#5f8f8c')
    d.put('plant', 22.45, 3.55, 'fwd', size=0.95, seed=41, kind='broad')
    d.hang('port', 16.0, 2.40, 'clock')
    d.switch('port', 17.0)
    d.against('port', 12.0, 'stool', seat='#5f8f8c')
    r.reflect_at = [(12.6, 4.8, 1.5), (17.6, 4.2, 1.5), (21.2, 4.0, 1.5)]
    d.check()
    return r


@room('ships-office')
def ships_office():
    """Leave slips, pay queries, lost property and the post: the yeoman's kingdom."""
    r = plan('ships-office')
    style = replace(HAB, low='#7a8f86', high='#ebe6d8', light='#fff0d8')
    shell(r, style, 141, lights=[(x, y, True, 1.3) for x in (24.7, 27.3) for y in (2.2, 5.0)], strength=13, floor_mat='carpet', floor_tint='#8a8f84')
    d = Dress(r)
    t = d.at(26.0, 3.05, 'stbd')
    t.put('desk', w=1.6, d=0.74, seed=4, top='#c39a6e')
    t.put('office_chair', -0.1, -0.60, 0, 172, tint='#7a4b38', use=False)
    d.lay(t, 0.755, [('monitor', 0.05, 0.12, 180, dict(pic='text')), ('keyboard', 0.05, -0.14, 180, {}), ('papers', 0.55, -0.02, 175, dict(n=7, seed=5)), ('mug', -0.42, -0.10, 0, dict(color='#d9a13b')), ('desk_lamp', -0.65, 0.16, 210, dict(tint='#3f6f5a')), ('small_plant', 0.70, 0.22, 0, dict(seed=7)), ('clipboard', -0.40, 0.16, 190, {})])
    t.put('chair', 0.25, 0.98, 0, 8, shell='#4f7a7c')
    d.desk('fwd', 2.0, [('laptop', -0.1, 0.0, 0, dict(pic='mail')), ('papers', 0.35, -0.05, 0, dict(n=6, seed=8)), ('desk_fan', -0.50, 0.14, 20, {}), ('mug', 0.52, 0.16, 0, dict(color='#4a7a8c'))], w=1.4, seed=6, chair_tint='#4f5a62')
    d.hang('fwd', 2.0, 1.35, 'wall_shelf', w=1.3, seed=15, what='books')
    d.against('fwd', 4.55, 'shelving', w=1.8, d=0.42, load='books', seed=12)
    for i, y in enumerate((1.05, 1.58, 2.11)):
        d.against('aft', y, 'filing_cabinet', n=4 if i != 1 else 3, seed=30 + i, tint=('#7f8d83', '#8a7f6f', '#7f8d83')[i])
    d.put('small_plant', 28.55, 1.58, 'fwd', z=1.02, seed=14)
    d.against('aft', 3.75, 'cabinet', w=1.5, d=0.45, h=0.90, tint='#7a8f86', doors=3, drawers=3)
    d.lay(d.at(28.6, 3.75, 'fwd'), 0.90, [('carton', -0.42, 0.0, 6, dict(seed=5, w=0.34, h=0.22, label='box:4')), ('gift', 0.02, 0.0, 15, dict(tint='#4f6a8a')), ('carton', 0.42, 0.02, -8, dict(seed=6, w=0.30, h=0.24, label='box:9'))])
    d.hang('aft', 4.25, 1.30, 'noticeboard', w=1.9, h=0.95, seed=21)
    d.hang('stbd', 26.0, 1.32, 'whiteboard', w=1.5, h=0.9, pic='board:2')
    d.poster('stbd', 24.3, 1.28, 'poster:language', w=0.44)
    d.poster('stbd', 28.1, 1.28, 'poster:recruit', w=0.44, tilt=1.5)
    # Ship's time in the middle, and what the time is in two ports.
    for x, rim, ahead in ((24.2, '#8a5a3a', -5), (24.62, '#3a3d40', 0), (25.04, '#8a5a3a', 7)):
        d.hang('port', x, 1.95, 'clock', r=0.13, rim=rim, ahead=ahead)
    d.poster('port', 28.0, 1.30, 'poster:talk', w=0.38)
    d.hang('port', 24.6, 0.0, 'coat_hooks', n=3, seed=23)
    d.put('plant', 28.35, 6.35, 'fwd', size=1.0, seed=43, kind='broad')
    d.against('port', 23.6, 'bin')
    d.switch('port', 27.25)
    d.put('duffel', 23.75, 5.95, 'aft', seed=6)
    r.reflect_at = [(26.0, 4.6, 1.5)]
    d.check()
    return r


@room('galley')
def galley():
    """Hot, bright and loud. Everything has a hook, and everything on the hooks gets used."""
    r = plan('galley')
    style = replace(HAB, low='#dfe0d6', high='#f2efe4', rib='#b9bab2', ceiling='#ecebe2', light='#fff1dc')
    shell(r, style, 151, lights=[(x, y, True, 1.4) for x in (47.8, 50.4, 53.0) for y in (2.4, 5.0)], strength=14, floor_mat='tile', floor_tint='#b98468', checks='#d9cdb8', tile=0.6, low_mat='tile', high_mat='tile')
    d = Dress(r)
    a = d.against('stbd', 49.55, 'range', w=1.5, seed=2)
    b = d.against('stbd', 51.10, 'range', w=1.5, seed=5)
    r.put('hood', 49.55, a.y + 0.02, 'port', z=1.95, w=1.55)
    r.put('hood', 51.10, b.y + 0.02, 'port', z=1.95, w=1.55)
    d.against('stbd', 47.55, 'counter', w=2.2, d=0.66, tint='#a9b0ac', mat='steel', top_mat='steel', top='#c9ccc8', seed=13)
    d.lay(d.at(47.55, 0.98, 'port'), 0.92, [('mixer', -0.72, 0.05, 0, {}), ('dishes', -0.05, 0.02, 0, dict(seed=5, n=8)), ('dishes', 0.30, 0.05, 0, dict(seed=6, n=6)), ('radio', 0.80, 0.10, -10, dict(tint='#a8473a'))])
    d.hang('stbd', 47.55, 1.42, 'wall_shelf', w=1.8, seed=33, what='mixed')
    d.against('stbd', 53.4, 'sink_unit', w=2.2, bowls=2, dirty=1)
    d.hang('stbd', 53.4, 0.0, 'utensils', w=1.2, seed=9)
    # The island: prep down the middle, pots overhead.
    for i, x in enumerate((48.75, 50.65)):
        d.put('prep_table', x, 3.65, 'stbd' if i else 'port', w=1.85, seed=3 + i)
        r.put('pot_rack', x, 3.65, 'port', z=2.1, w=1.55, seed=4 + i)
    d.against('fwd', 3.2, 'fridge', w=1.3, seed=8)
    d.against('fwd', 4.65, 'fridge', w=1.3, seed=9)
    d.against('fwd', 6.05, 'shelving', w=1.2, d=0.45, load='food', seed=21)
    d.against('port', 48.2, 'counter', w=2.4, d=0.6, tint='#dfe0d6', seed=16)
    k = d.at(48.2, 6.55, 'stbd', 0.92)
    k.put('urn', -0.95, 0.0, label='label:soup')
    k.put('coffee_machine', -0.42, 0.02, tint='#3f5a50')
    k.put('dishes', 0.35, 0.0, n=9, seed=17)
    k.put('dishes', 0.68, 0.0, n=6, seed=18)
    k.put('clipboard', 0.98, -0.08, 0, 10)
    d.hang('port', 47.4, 0.24, 'mug_rack', n=8, seed=9)
    d.hang('port', 49.0, 1.45, 'whiteboard', w=1.0, h=0.75, pic='board:menu')
    d.poster('port', 50.65, 1.30, 'label:hot', w=0.30, tape=False)
    d.against('aft', 2.95, 'shelving', w=1.7, d=0.48, load='food', seed=26)
    d.against('aft', 4.9, 'shelving', w=1.7, d=0.48, load='mixed', seed=27)
    d.put('tray_trolley', 53.95, 6.32, 'stbd', seed=5)
    d.at(47.05, 2.05, 'aft').put('crate', 0, 0, 0, 5, label='box:3', lid=0)
    d.hang('port', 51.2, 0.0, 'coat_hooks', n=2, seed=31, tints='#e8e4d8|#dfe4e1')
    d.against('port', 50.05, 'bin', r=0.21, h=0.65)
    d.switch('port', 53.45)
    d.hang('port', 52.4, 2.42, 'clock')
    d.services(5.7, seed=22, tints=('#c4c8c4', '#b3482f'))
    r.reflect_at = [(48.8, 2.2, 1.6), (52.4, 4.8, 1.6)]
    d.check()
    return r


def berthing(room_id, seed, stacks, style, curtain, blankets, lights, floor_tint):
    """The bones of a berthing room: racks three high along the walls. `stacks`: (side, along)."""
    r = plan(room_id)
    shell(r, style, seed, lights=lights, strength=11, floor_mat='rubber' if floor_tint[0] == '#' else 'vinyl', floor_tint=floor_tint)
    d = Dress(r)
    for i, (side, along) in enumerate(stacks):
        d.against(side, along, 'bunk_stack', levels=3, seed=seed * 7 + i, tidy=(0.7, 0.3, 0.5, 0.15)[i % 4], blanket=blankets[i % len(blankets)], curtain=curtain)
    return r, d


@room('po-berthing-a')
def po_berthing_a():
    r, d = berthing('po-berthing-a', 161, [('stbd', 56.32), ('stbd', 58.40), ('stbd', 60.48), ('fwd', 3.35)],
                    replace(HAB, low='#8a7a5c', high='#ebe5d4', light='#ffe9c8'), '#8a6a4a', ('#4c5b6b', '#7a4b3a', '#5d6b52'),
                    [(57.4, 4.3, True, 1.3), (60.9, 4.3, True, 1.3), (59.2, 6.1, True, 1.0)], '#a39a86')
    d.against('aft', 2.0, 'lockers', n=6, seed=3, tint='#8a7a5c')
    d.against('aft', 4.55, 'lockers', n=6, seed=4, tint='#8a7a5c')
    d.against('port', 56.45, 'lockers', n=7, seed=5, tint='#8a7a5c')
    d.put('rug', 59.9, 3.75, 'port', w=2.6, d=1.7, tint='#8f4433', border='#d9b06a')
    d.put('mess_table', 59.9, 3.75, 'port', w=1.4, d=0.75, top='#c79b6a')
    d.seats(59.9, 3.75, 'port', 'chair', at=(-0.38, 0.38), out=0.58, seed=5, shell='#4f7a7c')
    d.lay(d.at(59.9, 3.75, 'port'), 0.742, [('cards', 0.0, 0.0, 0, dict(seed=12, r=0.24, hands=3)), ('mug', -0.55, 0.20, 0, dict(color='#a8473a')), ('mug', 0.55, -0.18, 0, dict(color='#4a7a8c')), ('glass_tumbler', 0.50, 0.24, 0, dict(full=0))])
    d.hang('port', 61.2, 1.15, 'noticeboard', w=1.2, h=0.8, seed=24)
    d.poster('port', 62.6, 1.25, 'poster:band', w=0.45, tilt=-1)
    d.poster('fwd', 5.35, 1.25, 'poster:film-long-dark', w=0.45, tilt=1)
    d.poster('fwd', 1.3, 1.30, 'poster:sea', w=0.42)
    d.put('duffel', 62.75, 5.9, 'fwd', seed=8, tint='#4c5b6b')
    d.put('guitar', 55.42, 5.15, 'aft')
    d.at(57.35, 1.78, 'port').put('boots', 0, 0, 0, 5, seed=4)
    d.at(59.35, 1.76, 'port').put('shoes', 0, 0, 0, -8, seed=5)
    d.at(61.80, 1.50, 'port').put('sack', 0, 0, 0, 0, seed=6, tint='#8d99a3', h=0.56)
    d.r.put('string_lights', 58.4, 2.0, 'port', z=2.52, w=6.2, n=24, drop=0.12, seed=61)
    d.hang('port', 59.2, 2.42, 'clock')
    d.switch('port', 60.2)
    r.reflect_at = [(59.3, 4.4, 1.5)]
    d.check()
    return r


@room('po-berthing-b')
def po_berthing_b():
    r, d = berthing('po-berthing-b', 171, [('stbd', 64.82), ('stbd', 66.90), ('stbd', 68.98), ('aft', 3.35)],
                    replace(HAB, low='#5f7f86', high='#e6e6dc', light='#ffeacb'), '#4f7a86', ('#39434d', '#5b6f70', '#7a4b3a'),
                    [(66.0, 4.3, True, 1.3), (69.4, 4.3, True, 1.3), (68.0, 6.1, True, 1.0)], '#93a0a0')
    d.against('fwd', 2.05, 'lockers', n=6, seed=6, tint='#5f7f86')
    d.against('fwd', 4.6, 'lockers', n=6, seed=7, tint='#5f7f86')
    d.against('port', 70.7, 'lockers', n=6, seed=8, tint='#5f7f86')
    d.put('rug', 67.1, 3.95, 'port', w=2.9, d=1.8, tint='#4f7a7c', border='#e0d5bb')
    d.put('sofa', 67.1, 4.65, 'stbd', w=1.9, tint='#b87440', seed=13, cushion_tint='#4f7a7c')
    d.put('coffee_table', 67.1, 3.45, 'stbd', w=1.0)
    d.lay(d.at(67.1, 3.45, 'stbd'), 0.40, [('chess', 0.20, 0.0, 90, dict(seed=8)), ('mug', -0.22, 0.10, 0, dict(color='#e8e4d8')), ('mug', -0.38, -0.08, 0, dict(color='#d9a13b')), ('books', -0.08, -0.10, 20, dict(n=2, seed=9))])
    d.hang('port', 66.0, 1.35, 'tv', w=1.05, pic='tv:1')
    d.hang('port', 64.6, 1.18, 'noticeboard', w=0.9, h=0.8, seed=26)
    d.poster('aft', 5.35, 1.25, 'poster:reach', w=0.45)
    d.poster('fwd', 6.2, 1.25, 'poster:match', w=0.45, tilt=-1.5)
    d.put('football', 65.9, 1.62, 'port')
    d.at(66.0, 1.76, 'port').put('boots', -0.4, 0.05, 0, 5, seed=9)
    d.at(68.0, 1.76, 'port').put('shoes', 0, 0, 0, 12, seed=10)
    d.put('duffel', 64.2, 6.1, 'aft', seed=11, tint='#5d6b52')
    d.put('plant', 71.4, 5.95 - 0.55, 'fwd', size=0.9, seed=47, kind='broad')
    d.switch('port', 69.0)
    d.hang('port', 68.0, 2.42, 'clock')
    r.reflect_at = [(67.4, 5.4, 1.5)]
    for x in (64.82, 66.90, 68.98):  # low lights along the bunks, so nobody wakes the others
        d.strip_by('stbd', x, 0.90, 1.9, 0.272, '#ff9d52', 6.0)
    d.strip_by('aft', 3.35, 0.90, 1.9, 0.272, '#ff9d52', 6.0)
    d.check()
    return r


@room('chiefs-quarters')
def chiefs_quarters():
    """Six chiefs, two centuries of service, one dartboard."""
    r = plan('chiefs-quarters')
    style = replace(HAB, low='#a9744c', high='#dcd3bd', rib='#8a7458', ceiling='#e3dcc9', light='#ffe2b8')
    shell(r, style, 181, lights=[(73.6, 4.0, True, 1.2), (76.2, 4.0, True, 1.2), (78.6, 4.0, True, 1.1), (76.0, 6.1, True, 1.1)], strength=12, floor_mat='planks', floor_tint='#b08560', low_mat='wood')
    d = Dress(r)
    for i, x in enumerate((73.30, 75.38, 77.46)):
        d.against('stbd', x, 'bunk_stack', levels=2, seed=181 + i, tidy=0.75, blanket=('#5d6b52', '#7a4b3a', '#4c5b6b')[i], curtain='#7a5a40')
    d.against('aft', 1.75, 'lockers', n=6, seed=11, tint='#8a7458')
    d.put('rug', 78.2, 4.55, 'port', w=2.5, d=1.9, tint='#8f4433', border='#d9b06a')
    d.put('rug', 75.4, 2.35, 'port', w=4.4, d=0.95, tint='#46606a', border='#c9b27a')
    d.at(73.05, 1.50, 'port').put('boots', 0, 0, 0, 6, seed=61)
    d.at(75.05, 1.48, 'port').put('shoes', 0, 0, 0, -10, seed=62, tint='#7a4f3a')
    d.at(77.25, 1.50, 'port').put('boots', 0, 0, 0, 12, seed=63)
    d.put('duffel', 79.55, 3.55, 'fwd', seed=64, tint='#4c5b6b')
    d.against('aft', 4.55, 'sofa', w=1.95, tint='#8a5a3a', seed=15, cushion_tint='#4f6a5a', throw='#c9a06a')
    d.put('coffee_table', 78.05, 4.55, 'aft', w=1.0)
    d.lay(d.at(78.05, 4.55, 'aft'), 0.40, [('mug', -0.30, 0.05, 0, dict(color='#e8e4d8')), ('cards', 0.12, 0.0, 0, dict(seed=21, r=0.20, hands=2)), ('mug', 0.40, 0.10, 0, dict(color='#4f7a55')), ('dishes', -0.12, -0.12, 0, dict(seed=3, n=1))])
    d.put('armchair', 77.0, 4.35, 'aft', tint='#5f7a6a', seed=16)
    d.put('floor_lamp', 79.45, 5.95, 'fwd')
    d.hang('aft', 4.55, 1.42, 'picture', pic='art:ship', w=1.2)
    d.against('fwd', 2.75, 'cabinet', w=1.6, d=0.48, h=0.90, tint='#a9744c', mat='wood', doors=3, drawers=3, top='#d8cfb8')
    d.lay(d.at(72.42, 2.75, 'aft'), 0.90, [('coffee_machine', -0.42, 0.02, 0, dict(tint='#3a3f42')), ('mug', 0.0, -0.05, 0, dict(color='#a8473a', full=0)), ('mug', 0.10, 0.06, 0, dict(color='#e8e4d8', full=0)), ('radio', 0.50, 0.04, 0, {})])
    d.hang('fwd', 2.75, 1.45, 'wall_shelf', w=1.3, seed=37, what='mixed')
    d.hang('fwd', 5.0, 1.45, 'dartboard')
    d.poster('fwd', 6.1, 1.35, 'photo:6', w=0.2, tilt=2)
    d.poster('fwd', 6.35, 1.40, 'photo:8', w=0.2, tilt=-3)
    d.hang('port', 74.0, 1.35, 'tv', w=1.05, pic='tv:2')
    d.against('port', 74.0, 'bookcase', w=1.2, h=1.05, levels=3, seed=39, wood='#a9744c')
    d.hang('port', 77.75, 1.15, 'noticeboard', w=1.0, h=0.8, seed=28)
    d.hang('port', 78.95, 0.0, 'coat_hooks', n=3, seed=33)
    d.hang('port', 76.0, 2.42, 'clock')
    d.switch('port', 75.05)
    d.put('plant', 72.55, 1.15 + 3.0, 'aft', size=0.8, seed=49, kind='broad')
    r.reflect_at = [(76.2, 4.8, 1.5)]
    for x in (73.30, 75.38, 77.46):
        d.strip_by('stbd', x, 0.90, 1.9, 0.272, '#ffb27a', 6.0)
    d.strip_by('fwd', 2.75, 0.17, 1.2, 1.435, '#ffc88a', 5.0, 2)
    d.check()
    return r


@room('quiet-room')
def quiet_room():
    """The names of everyone the ship has lost, a candle that is never out, and no talking."""
    r = plan('quiet-room')
    style = replace(HAB, low='#5c5f86', high='#c6c1cb', rib='#84839a', ceiling='#c2beca', light='#ffe0b8')
    shell(r, style, 191, lights=[(12.2, 15.2, True, 1.0), (14.6, 15.2, True, 1.0), (12.2, 11.4, True, 1.0), (14.6, 11.4, True, 1.0)], strength=9, floor_mat='carpet', floor_tint='#5a5f80')
    d = Dress(r)
    d.hang('fwd', 13.2, 0.85, 'memorial', w=2.4, names=36)
    k = d.against('fwd', 13.2, 'cabinet', w=2.2, d=0.34, h=0.62, tint='#8a5a3a', mat='wood', doors=0, drawers=0, top='#8a5a3a', top_mat='wood')
    d.lay(k, 0.62, [('candles', -0.72, 0.0, 0, dict(n=4, seed=6)), ('candles', 0.70, 0.0, 0, dict(n=3, seed=8)), ('small_plant', -0.30, 0.02, 0, dict(seed=17)), ('cap', 0.22, 0.0, 20, {})])
    d.strip(10.30, 12.05, 10.335, 14.35, 2.42, '#ffcf94', 3.2, 2)
    for i, (x, y) in enumerate(((12.4, 12.55), (12.4, 13.85), (13.75, 12.55), (13.75, 13.85))):
        d.put('bench', x, y, 'fwd', w=1.15, pad='#6a6f96')
    d.put('rug', 11.45, 13.2, 'aft', w=2.2, d=1.0, tint='#4a4f7a', border='#c9a86a')
    d.hang('port', 13.0, 1.2, 'shrine', seed=2)
    d.hang('port', 14.9, 1.30, 'picture', pic='art:4', w=0.7)
    d.hang('port', 11.3, 1.30, 'picture', pic='art:3', w=0.6)
    d.against('aft', 14.9, 'bookcase', w=1.3, h=1.55, levels=4, seed=44, wood='#8a5a3a')
    d.put('armchair', 15.25, 12.75, 'fwd', tint='#7a7fa8', seed=18)
    d.put('floor_lamp', 15.50, 13.70, 'fwd')
    d.against('aft', 11.4, 'aquarium', w=1.0)
    d.put('plant', 10.62, 15.85, 'aft', size=1.15, seed=51, kind='tall')
    d.put('plant', 10.62, 10.65, 'aft', size=1.0, seed=52, kind='broad')
    d.label('stbd', 14.35, 1.55, 'sign:quiet', w=0.40)
    d.switch('stbd', 14.0)
    d.use(11.35, 13.2, 270, 'stand', prop='memorial')
    r.reflect_at = [(13.4, 13.2, 1.5)]
    d.check()
    return r


@room('laundry')
def laundry():
    """Warm, damp, and the best place aboard for gossip."""
    r = plan('laundry')
    style = replace(HAB, low='#7fa3b0', high='#eef0ea', ceiling='#eaece6', light='#fff3e0')
    shell(r, style, 201, lights=[(17.6, 12.0, True, 1.3), (20.4, 12.0, True, 1.3), (17.6, 14.6, True, 1.3), (20.4, 14.6, True, 1.3)], strength=12, floor_mat='tile', floor_tint='#dfe6e6', checks='#7fa3b0', tile=0.5)
    d = Dress(r)
    for i, x in enumerate((16.65, 17.38, 18.11, 18.84)):
        d.against('port', x, 'washer', seed=i + 1, dryer=0, stacked=0)
    for i, x in enumerate((19.75, 20.48, 21.21)):
        d.against('port', x, 'washer', seed=11 + i, dryer=1, stacked=1)
    d.hang('port', 17.7, 1.35, 'wall_shelf', w=1.9, seed=46, what='mixed')
    d.lay(d.at(17.7, 16.0, 'stbd'), 0.89, [('folded', 0.35, 0.0, 0, dict(n=4, seed=13))])
    d.put('ironing_board', 20.40, 13.0, 'stbd')
    d.at(20.40, 13.0, 'stbd').put('laundry_cart', -0.98, 0.15, 0, 10, seed=4)
    d.against('fwd', 13.0, 'counter', w=2.4, d=0.62, tint='#7fa3b0', seed=19, top='#e6e2d2')
    d.lay(d.at(16.46, 13.0, 'aft'), 0.92, [('folded', -0.9, 0.0, 0, dict(n=6, seed=14)), ('folded', -0.45, 0.02, 6, dict(n=4, seed=15)), ('folded', 0.05, 0.0, -4, dict(n=5, seed=16)), ('radio', 0.92, 0.12, -14, dict(tint='#4f7a7c')), ('folded', 0.50, 0.02, 5, dict(n=7, seed=17))])
    d.hang('fwd', 13.0, 1.45, 'wall_cupboard', w=1.6, tint='#7fa3b0')
    d.put('laundry_cart', 16.75, 11.35, 'aft', seed=5)
    d.put('clothes_line', 20.1, 14.45, 'port', z=2.05, w=2.4, seed=3, solid=False)
    d.against('aft', 11.8, 'bench', w=1.6, pad='#5f8a9a')
    d.at(21.55, 12.6, 'fwd').put('books', 0, 0.02, 0.0, 10, n=6, seed=20)
    d.hang('aft', 11.75, 1.20, 'noticeboard', w=1.1, h=0.8, seed=31)
    d.poster('aft', 13.4, 1.30, 'poster:film-romance', w=0.42, tilt=-1)
    d.poster('stbd', 17.6, 1.30, 'label:outoforder', w=0.28, tilt=2)
    d.poster('stbd', 21.2, 1.25, 'poster:talk', w=0.40)
    d.put('bucket', 16.55, 10.6, 'aft')
    d.switch('stbd', 18.55)
    d.services(15.4, seed=24, tints=('#3f7f5f', '#c4c8c4'))
    r.reflect_at = [(18.9, 12.4, 1.5)]
    d.check()
    return r


def washroom(room_id, seed, tint, low, basins, benches, posters):
    """Toilets, showers and basins; the colour and the arrangement differ fore and aft."""
    r = plan(room_id)
    xc = (r.x0 + r.x1) / 2
    style = replace(MEDICAL, low=low, high='#eff0ea', rib='#bcc6c2', ceiling='#e9ebe6', light='#fff4e4')
    shell(r, style, seed, lights=[(xc - 1.2, 11.6, True, 1.2), (xc + 1.2, 11.6, True, 1.2), (xc, 13.6, True, 1.4)], strength=12, floor_mat='tile', floor_tint=tint, low_mat='tile', high_mat='tile')
    d = Dress(r)
    d.against('port', r.x0 + 1.48, 'stalls', n=3, seed=seed, tint=low, gap=0.03, w=0.92)
    d.against('port', r.x1 - 1.05, 'stalls', n=2, kind='shower', seed=seed + 1, tint=low, gap=0.03, w=0.98)
    d.against(basins, 12.35, 'washbasins', n=3, seed=seed + 2)
    d.hang(benches, 12.2, 0.0, 'coat_hooks', n=4, seed=seed + 3, tints='#d8d4c8|#8fa39b|#c9a06a|#a9bcd0')
    d.against(benches, 12.2, 'bench', w=1.7, pad='#7f9a96')
    d.hang(benches, 13.75, 1.2, 'towel_shelf', w=0.8, seed=seed + 4)
    inner = 'aft' if benches == 'fwd' else 'fwd'
    bx = r.x0 + 0.42 if benches == 'fwd' else r.x1 - 0.42
    d.at(bx + (0.45 if benches == 'fwd' else -0.45), 11.7, inner).put('shoes', 0, 0, 0, 15, seed=seed)
    d.at(bx, 13.1, inner).put('duffel', 0, 0, 0, 0, seed=seed, w=0.5, tint='#4c5b6b')
    for side, along, z, pic, w in posters:
        d.poster(side, along, z, pic, w)
    d.services(14.65, seed=seed + 5, tints=('#4d6f86', '#c4c8c4'))
    return r, d, xc


@room('heads-fwd')
def heads_fwd():
    r, d, xc = washroom('heads-fwd', 211, '#a9c0c4', '#8fb4b8', 'aft', 'fwd', [('stbd', 25.2, 1.30, 'poster:sleep', 0.38), ('aft', 10.75, 1.45, 'label:hot', 0.24)])
    d.switch('stbd', 28.0)
    r.reflect_at = [(xc, 12.2, 1.5)]
    d.check()
    return r


@room('heads-aft')
def heads_aft():
    r, d, xc = washroom('heads-aft', 221, '#c9b8a0', '#c08a6a', 'fwd', 'aft', [('stbd', 41.7, 1.30, 'poster:hatch', 0.38), ('fwd', 10.75, 1.45, 'label:outoforder', 0.24)])
    d.switch('stbd', 44.6)
    r.reflect_at = [(xc, 12.2, 1.5)]
    d.check()
    return r


@room('junior-berthing-a')
def junior_berthing_a():
    """Twelve racks and two people for each of them. Somebody is always asleep."""
    r, d = berthing('junior-berthing-a', 231, [('port', 31.32), ('port', 33.40), ('port', 37.10), ('port', 39.18)],
                    replace(HAB, low='#7f8d6f', high='#eae6d6', light='#ffe6c2'), '#6a7a58', ('#5d6b52', '#4c5b6b', '#8a5a3a', '#5b6f70'),
                    [(32.4, 12.4, True, 1.3), (35.2, 12.4, True, 1.3), (38.2, 12.4, True, 1.3)], '#a0a493')
    d.against('port', 35.25, 'lockers', n=4, seed=12, tint='#7f8d6f')
    d.against('fwd', 12.1, 'lockers', n=8, seed=13, tint='#7f8d6f')
    d.against('aft', 12.1, 'lockers', n=8, seed=14, tint='#7f8d6f')
    d.put('rug', 35.2, 12.75, 'port', w=2.7, d=1.8, tint='#4f6a7a', border='#e0d5bb')
    d.put('mess_table', 35.2, 12.75, 'port', w=1.4, d=0.75, top='#c79b6a')
    d.seats(35.2, 12.75, 'port', 'chair', at=(-0.38, 0.38), out=0.58, seed=9, shell='#b9532f')
    d.lay(d.at(35.2, 12.75, 'port'), 0.742, [('cards', -0.05, 0.0, 0, dict(seed=31, r=0.26, hands=4)), ('mug', 0.58, 0.20, 0, dict(color='#4f7a55')), ('mug', -0.58, -0.22, 0, dict(color='#e8e4d8')), ('dishes', 0.55, -0.20, 0, dict(seed=9, n=1))])
    d.hang('stbd', 33.4, 1.12, 'noticeboard', w=1.5, h=0.95, seed=33)
    d.poster('stbd', 31.3, 1.25, 'poster:film-long-dark', w=0.45, tilt=1)
    d.poster('stbd', 32.0, 1.35, 'photo:5', w=0.18, tilt=-3)
    d.poster('stbd', 37.6, 1.25, 'poster:arcade', w=0.45, tilt=-1)
    d.poster('stbd', 38.6, 1.25, 'poster:quiz', w=0.42)
    d.poster('stbd', 39.6, 1.25, 'poster:tamsin', w=0.45, tilt=1)
    d.at(32.4, 15.2, 'stbd').put('boots', 0, 0, 0, 5, seed=14)
    d.at(33.9, 15.15, 'stbd').put('boots', 0, 0, 0, -10, seed=15)
    d.at(36.4, 15.02, 'stbd').put('sack', 0, 0, 0, 0, seed=19, tint='#a9b0a0', h=0.54)
    d.at(38.1, 15.2, 'stbd').put('shoes', 0, 0, 0, 12, seed=16)
    d.put('duffel', 30.75, 14.2, 'aft', seed=13, tint='#7a5140')
    d.put('duffel', 39.75, 14.3, 'fwd', seed=14, tint='#4c5b6b')
    d.r.put('string_lights', 35.2, 15.0, 'port', z=2.52, w=8.6, n=30, drop=0.14, seed=71)
    d.switch('stbd', 36.4)
    d.hang('stbd', 35.4, 2.42, 'clock')
    r.reflect_at = [(33.0, 12.8, 1.5), (37.6, 12.8, 1.5)]
    d.check()
    return r


@room('food-stores')
def food_stores():
    """Eighty days of dinners for a hundred people, and one locked drawer of chocolate."""
    r = plan('food-stores')
    style = replace(HAB, low='#8f968c', high='#dcdad0', ceiling='#d9d8cf', light='#fff1de')
    shell(r, style, 241, lights=[(50.0, 13.2, False, 1.4), (53.4, 13.2, False, 1.4), (51.7, 11.2, True, 1.2)], strength=11, floor_mat='rubber', floor_tint='#9a9f9a')
    d = Dress(r)
    d.against('fwd', 12.3, 'fridge', w=1.5, seed=14, h=2.1)
    d.against('fwd', 14.95, 'shelving', w=2.2, load='food', seed=41)
    d.against('aft', 12.0, 'shelving', w=2.2, load='food', seed=42)
    d.against('aft', 14.6, 'shelving', w=2.2, load='food', seed=43)
    d.against('port', 51.55, 'shelving', w=2.2, load='food', seed=44)
    d.put('shelving', 51.35, 13.75, 'stbd', w=2.1, load='mixed', seed=45)
    d.at(49.0, 10.75, 'aft').put('drum', 0, 0, 0, 0, tint='#8f968c', label='box:5')
    d.at(49.65, 10.65, 'aft').put('drum', 0, 0, 0, 0, tint='#4f7a55', label='box:6', h=0.7)
    d.at(53.95, 10.65 + 0.05, 'fwd').put('crate', 0, 0, 0, 4, label='box:3', w=0.62)
    d.at(53.95, 10.70, 'fwd').put('crate', 0, 0, 0.33, -6, label='box:8', w=0.60, tint='#8a5a3a')
    d.at(53.0, 15.75, 'stbd').put('carton', 0, 0, 0, 10, seed=8)
    d.at(53.0, 15.75, 'stbd').put('carton', 0, 0, 0.30, -5, seed=9, w=0.32)
    d.at(53.45, 15.7, 'stbd').put('carton', 0, 0, 0, -8, seed=10)
    d.poster('stbd', 50.2, 1.35, 'label:handsoff', w=0.32)
    d.switch('stbd', 52.75)
    d.services(15.9, seed=26)
    r.reflect_at = [(51.6, 11.7, 1.5)]
    d.night_lamps()
    d.check()
    return r


@room('gym')
def gym():
    """Two hours a day each, by order of the surgeon."""
    r = plan('gym')
    style = replace(HAB, low='#c0703a', high='#e8e3d6', rib='#8d8f8a', ceiling='#d9d8d0', light='#fff2e0')
    shell(r, style, 251, lights=[(x, y, True, 1.4) for x in (56.8, 60.0, 63.6) for y in (11.8, 14.6)], strength=13, floor_mat='rubber', floor_tint='#6f7a80')
    d = Dress(r)
    for i, x in enumerate((56.15, 57.35)):
        d.put('treadmill', x, 15.1, 'port', accent=('#d2702a', '#3f8f8a')[i])
    for i, x in enumerate((58.75, 59.65)):
        d.put('exercise_bike', x, 15.35, 'port', accent=('#3f8f8a', '#c9a02a')[i])
    d.put('rower', 60.95, 14.95, 'port')
    d.hang('port', 58.6, 1.32, 'tv', w=1.3, pic='tv:2')
    d.put('bench_press', 63.9, 14.75, 'stbd')
    d.against('aft', 12.2, 'dumbbells', w=1.8, seed=3)
    d.hang('aft', 12.2, 1.12, 'mirror', w=1.9, h=1.15) 
    d.put('punchbag', 56.35, 12.6, 'stbd')
    d.put('mat', 60.2, 12.35, 'port', w=1.9, d=0.7, tint='#3f7a8a')
    d.put('mat', 62.35, 12.35, 'port', w=1.9, d=0.7, tint='#a8473a')
    d.put('gym_ball', 64.95, 10.75, 'fwd', tint='#c9a02a')
    d.put('kettlebells', 63.55, 10.65, 'port', n=4)
    d.at(55.55, 11.6, 'aft').put('mat', 0, 0, 0, 90, rolled=1, tint='#4f7a55')
    d.against('fwd', 13.85, 'bench', w=1.6, pad='#4a5058')
    d.hang('fwd', 13.85, 0.0, 'coat_hooks', n=4, seed=41, tints='#d8d4c8|#a8473a|#8fa39b|#4c5b6b')
    d.at(55.95, 14.35, 'aft').put('shoes', 0, 0.12, 0, -8, seed=21)
    d.poster('fwd', 11.0, 1.25, 'poster:match', w=0.46)
    d.hang('stbd', 57.6, 1.20, 'whiteboard', w=1.5, h=0.9, pic='board:1')
    d.poster('stbd', 59.2, 1.25, 'poster:strap-it', w=0.40)
    d.hang('stbd', 62.6, 1.1, 'towel_shelf', w=0.9, seed=9)
    d.against('stbd', 55.75, 'bin', r=0.18, h=0.6)
    d.against('port', 62.6, 'lockers', n=4, seed=17, tint='#c0703a', h=1.75)
    d.switch('stbd', 61.95)
    d.hang('stbd', 61.0, 2.42, 'clock')
    d.services(10.9, seed=28)
    r.reflect_at = [(57.4, 13.2, 1.5), (62.6, 13.2, 1.5)]
    d.night_lamps()
    d.check()
    return r


@room('rec-room')
def rec_room():
    """Sofas, a big screen, two machines that take tokens, and the sun through the window."""
    r = plan('rec-room')
    style = replace(HAB, low='#4f7a7c', high='#efe8d8', rib='#a9a698', ceiling='#e6e1d3', light='#ffe6c2')
    lights = [(70.2, 12.2, True, 1.4), (73.6, 11.6, True, 1.4), (76.8, 11.6, True, 1.4), (70.2, 14.8, True, 1.4), (74.0, 14.2, True, 1.2), (77.2, 14.2, True, 1.2)]
    shell(r, style, 261, lights=lights, strength=11, floor_mat='planks', floor_tint='#c39466')
    outside(r, sun=0.55)
    d = Dress(r)
    # The sofa corner, aimed at the screen on the aft wall.
    d.put('rug', 77.2, 13.2, 'aft', w=3.4, d=3.0, tint='#b5553c', border='#e6c07a')
    d.hang('aft', 13.25, 1.10, 'tv', w=1.9, pic='tv:1')
    k = d.against('aft', 13.25, 'cabinet', w=2.0, d=0.42, h=0.62, tint='#a07650', mat='wood', doors=4, drawers=0, top='#a07650', top_mat='wood')
    d.lay(k, 0.62, [('books', -0.72, 0.0, 0, dict(n=4, seed=22)), ('small_plant', 0.82, 0.0, 0, dict(seed=23)), ('gift', 0.30, 0.04, 14, {})])
    d.put('sofa', 76.15, 13.2, 'aft', w=2.2, tint='#e0a04a', seed=21, cushion_tint='#4f7a7c', throw='#7a4b3a')
    d.put('sofa', 77.75, 11.35, 'port', w=2.0, tint='#4f7f8a', seed=22, cushion_tint='#d9723c')
    d.put('armchair', 78.1, 15.45, 'stbd', tint='#a8553a', seed=23)
    d.put('coffee_table', 77.45, 13.2, 'aft', w=1.1)
    d.lay(d.at(77.45, 13.2, 'aft'), 0.40, [('mug', -0.35, 0.05, 0, dict(color='#e8e4d8')), ('cards', 0.10, 0.02, 0, dict(seed=41, r=0.20, hands=3)), ('mug', 0.42, -0.10, 0, dict(color='#4a7a8c')), ('dishes', -0.10, -0.15, 0, dict(seed=12, n=1))])
    d.put('floor_lamp', 79.45, 11.2, 'fwd')
    d.put('plant', 79.35, 15.85, 'fwd', size=1.2, seed=61, kind='tall')
    # Games forward.
    d.against('fwd', 11.0, 'arcade', tint='#2f3a5a', accent='#d2702a')
    d.against('fwd', 11.85, 'arcade', tint='#5a2f3a', accent='#3fa0a0')
    d.against('fwd', 13.15, 'jukebox')
    d.put('foosball', 70.55, 12.85, 'aft')
    d.against('fwd', 14.55, 'vending', seed=8, tint='#7a3d3a')
    d.poster('fwd', 15.75, 1.25, 'poster:arcade', w=0.46)
    # By the window: two small tables, a view, and the sun.
    for i, x in enumerate((74.1, 75.9)):
        d.put('side_table', x, 15.45, 'stbd', r=0.32, h=0.70)
        d.put('chair', x - 0.62, 15.42, 'aft', shell=('#d9723c', '#4f7a7c')[i])
        d.put('chair', x + 0.60, 15.50, 'fwd', shell=('#4f7a7c', '#c9992e')[i])
        d.lay(d.at(x, 15.45, 'stbd'), 0.70, [[('chess', 0.0, 0.0, 0, dict(seed=33))], [('mug', -0.10, 0.08, 0, dict(color='#a8473a')), ('book_open', 0.10, -0.04, 30, {})]][i])
    d.against('port', 71.0, 'bookcase', w=1.7, h=1.9, seed=48, wood='#a07650')
    d.put('guitar', 72.25, 16.02, 'stbd')
    d.put('football', 69.4, 15.9, 'aft')
    d.against('stbd', 69.6, 'counter', w=1.6, d=0.55, tint='#4f7a7c', seed=27)
    d.lay(d.at(69.6, 10.45, 'port'), 0.92, [('coffee_machine', -0.45, 0.03, 0, dict(tint='#a8473a')), ('mug', 0.0, -0.05, 0, dict(full=0)), ('mug', 0.11, 0.05, 0, dict(color='#4f7a55', full=0)), ('dishes', 0.50, 0.0, 0, dict(seed=13, n=4))])
    d.hang('stbd', 69.6, 0.24, 'mug_rack', n=8, seed=12)
    d.hang('stbd', 74.4, 1.20, 'noticeboard', w=1.5, h=0.95, seed=35)
    d.poster('stbd', 75.9, 1.25, 'poster:band', w=0.46, tilt=1)
    d.hang('stbd', 78.8, 1.45, 'dartboard')
    d.poster('stbd', 77.2, 1.28, 'poster:film-romance', w=0.44, tilt=-1.5)
    for i, x in enumerate((70.6, 74.2, 77.8)):
        r.put('string_lights', x, 13.9, 'port', z=2.58, w=3.6, n=15, drop=0.20, seed=81 + i)
    d.switch('stbd', 73.35)
    r.reflect_at = [(70.6, 13.6, 1.5), (74.8, 13.4, 1.5), (77.2, 12.4, 1.5)]
    d.check()
    return r
