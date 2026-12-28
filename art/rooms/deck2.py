"""Deck 2: where the crew eats, sleeps, washes and spends its evenings."""
from dataclasses import replace

from kit.parts import rng
from rooms.base import outside, plan, shell
from rooms.dress import Dress
from rooms.kit import HAB, MEDICAL
from rooms.registry import room

GREY, DRAB, NAVY = '#4e524c', '#565744', '#434a50'  # the three blankets the service has ever issued
CUP = '#6a6f62'  # the enamel that isn't white


@room('crew-mess')
def crew_mess():
    """36 seats on bare steel, two windows, one hot counter. The heart of the ship."""
    r = plan('crew-mess')
    lights = [(x, y, True, 1.3) for x in (31.6, 34.4, 37.3, 40.2, 43.0) for y in (4.35,)] + [(x, 2.75, True, 1.2) for x in (31.6, 37.3, 43.0)] + [(44.9, 3.2, False, 1.3)]
    shell(r, HAB, 11, lights=lights, strength=11, dead=(3, 6))
    r.mood = 0.9
    d = Dress(r)
    top = 0.742

    # Long tables by the windows, benches bolted down, dinner in full swing; a lamp over each.
    for i, x in enumerate((30.75, 33.15, 35.55, 39.55, 41.95)):
        d.put('mess_table', x, 1.72, 'aft', w=1.95, d=0.8)
        for s, f in ((-1, 'aft'), (1, 'fwd')):
            d.put('bench', x + s * 0.63, 1.72, f, w=1.85)
        r.put('pendant', x, 1.72, 'port', z=r.h, drop=0.95)
        t = d.at(x, 1.72, 'aft', top)
        t.put('condiments', -0.72 if i % 2 else 0.05, 0, 0, 20 * i, seed=i + 1)
        for name, dx, dy, a, kw in [
            [('mug', 0.52, -0.22, 0, {}), ('mug', 0.40, 0.24, 0, dict(color=CUP)), ('papers', -0.42, -0.18, 8, dict(n=3, seed=2)), ('dishes', -0.60, 0.20, 0, dict(seed=4, n=2))],
            [('meal', 0.55, -0.23, 0, dict(kind='stew', seed=4, eaten=0.3)), ('meal', -0.45, 0.23, 180, dict(kind='stew', seed=9, eaten=0.7)), ('mug', 0.30, -0.10, 0, {}), ('mug', -0.18, 0.12, 0, dict(color=CUP)), ('glass_tumbler', -0.62, 0.02, 0, {})],
            [('meal', 0.40, 0.23, 180, dict(kind='curry', seed=5, eaten=0.1)), ('meal', -0.10, -0.23, 0, dict(kind='curry', seed=12, eaten=0.5)), ('meal', 0.62, -0.24, 0, dict(kind='rice', seed=3, eaten=0.8)), ('glass_tumbler', 0.14, 0.12, 0, {}), ('mug', 0.32, -0.12, 0, {}), ('dishes', -0.35, 0.16, 0, dict(seed=3, n=2))],
            [('cards', 0.25, 0.0, 90, dict(seed=5, r=0.30)), ('mug', -0.18, -0.26, 0, {}), ('mug', 0.62, 0.24, 0, dict(full=0)), ('glass_tumbler', 0.60, -0.26, 0, {}), ('book_open', -0.45, 0.20, 170, {})],
            [('meal', -0.35, 0.23, 180, dict(kind='pasta', seed=8, eaten=0.2)), ('clipboard', 0.35, -0.20, 14, {}), ('mug', 0.05, -0.25, 0, dict(color=CUP)), ('dishes', 0.70, 0.20, 0, dict(seed=7, n=3)), ('papers', 0.42, 0.18, 160, dict(n=2, seed=3))],
        ][i]:
            t.put(name, dx, dy, 0, a, **kw)

    # Three tables with loose chairs, nearer the passage.
    for i, x in enumerate((34.75, 37.65, 40.55)):
        d.put('mess_table', x, 4.30, 'stbd', w=1.75, d=0.8)
        t = d.at(x, 4.30, 'stbd', top)
        g = rng(60 + i)
        for s in (-1, 1):
            for dx in (-0.55, 0.0, 0.55):
                pull = g.uniform(0.0, 0.10) if g.random() < 0.7 else g.uniform(0.15, 0.26)
                t.put('chair', dx + g.uniform(-0.03, 0.03), s * (0.60 + pull), -top, (0 if s > 0 else 180) + g.uniform(-10, 10))
        t.put('condiments', 0.0, 0.0, 0, 15 * i, seed=20 + i)
        for name, dx, dy, a, kw in [
            [('chess', -0.52, 0.0, 90, dict(seed=4)), ('mug', -0.18, 0.24, 0, {}), ('mug', 0.5, -0.22, 0, dict(color=CUP)), ('book_open', 0.55, 0.20, 180, dict(tint='#2f3a42'))],
            [('meal', -0.55, -0.23, 0, dict(kind='rice', seed=14, eaten=0.4)), ('meal', 0.02, 0.23, 180, dict(kind='stew', seed=15, eaten=0.1)), ('meal', 0.55, -0.23, 0, dict(kind='curry', seed=17, eaten=0.6)), ('glass_tumbler', -0.28, -0.12, 0, {}), ('mug', 0.28, 0.16, 0, {}), ('glass_tumbler', 0.27, -0.10, 0, dict(full=0))],
            [('laptop', 0.42, -0.05, 6, dict(pic='text')), ('papers', 0.0, -0.24, 0, dict(n=5, seed=6)), ('mug', 0.72, 0.18, 0, {}), ('dishes', -0.55, 0.2, 0, dict(seed=8, n=1)), ('clipboard', -0.45, -0.2, 12, {})],
        ][i]:
            t.put(name, dx, dy, 0, a, **kw)

    # Forward end: the coffee that keeps the ship flying.
    b = d.against('fwd', 5.05, 'cabinet', w=1.9, d=0.62, h=0.92, doors=4, drawers=2)
    d.lay(b, 0.92, [('urn', 0.55, 0.04, 0, dict(label='label:coffee')), ('urn', 0.25, 0.04, 0, dict(label='label:tea')), ('urn', -0.05, 0.04, 0, dict(label='label:soup')), ('dishes', -0.72, 0.04, 0, dict(n=5, seed=5))]
          + [('mug', -0.42 + 0.11 * (k % 3), -0.12 + 0.11 * (k // 3), 20 * k, dict(color='#c9cac3' if k != 2 else CUP, full=0)) for k in range(6)])
    d.hang('fwd', 5.05, 0.24, 'mug_rack', n=10, seed=6, w=1.0)
    d.label('fwd', 5.05, 1.90, 'label:mug', w=0.36)
    d.against('fwd', 3.45, 'scuttlebutt')
    d.poster('fwd', 1.72, 1.36, 'map:reach', w=1.15)
    d.hang('fwd', 2.72, 1.42, 'readiness', state=2)
    d.poster('fwd', 0.92, 1.45, 'photo:18', w=0.16, tilt=2)

    # Aft end: the hot counter, a tray stack, the galley's hatch and the menu.
    d.put('serving_counter', 44.26, 2.95, 'fwd', w=3.7, d=0.78, seed=5)
    d.against('aft', 1.35, 'fridge', w=0.95, h=1.95, d=0.62, doors=1, seed=4)
    d.against('aft', 3.75, 'cabinet', w=1.9, d=0.44, h=0.92, doors=4, drawers=0)
    k = d.at(45.86 - 0.22, 3.75, 'fwd', 0.92)
    k.put('dishes', -0.7, 0.0, n=6, seed=11)
    k.put('dishes', -0.4, 0.0, n=8, seed=12)
    k.put('dishes', -0.1, 0.0, n=5, seed=13)
    k.put('urn', 0.55, 0.0, label='label:soup')
    d.hang('aft', 3.75, 1.40, 'whiteboard', w=1.5, h=1.0, pic='board:menu')
    d.hang('aft', 5.35, 0.0, 'utensils', w=0.7, seed=3)
    d.hang('aft', 2.25, 1.40, 'wall_shelf', w=0.7, seed=4, what='mixed')
    d.put('tray_trolley', 43.95, 5.62, 'stbd', seed=3)

    # Port side, between the two archways: what everybody reads while they queue.
    s = d.against('port', 37.5, 'cabinet', w=1.9, d=0.42, h=0.88, doors=4, drawers=2)
    d.lay(s, 0.88, [('radio', -0.62, 0.02, 0, {}), ('ship_model', 0.18, 0.02, 0, dict(w=0.46)), ('books', 0.70, 0.02, 0, dict(n=4, seed=31))])
    d.hang('port', 37.5, 1.40, 'tv', w=0.95, pic='tv:2')
    d.hang('port', 35.35, 1.18, 'noticeboard', w=1.3, h=0.85, seed=4)
    d.poster('port', 39.15, 1.22, 'poster:talk', w=0.42, tilt=-1)
    d.poster('port', 34.25, 1.25, 'poster:strap-it', w=0.38)
    d.against('port', 35.0, 'bin', r=0.19, h=0.62)
    d.hang('port', 40.3, 1.55, 'field_kit', n=3, seed=12)
    d.hang('stbd', 37.5, 1.18, 'picture', pic='art:ship', w=0.95, frame='#3d4446', mat='paint_worn')
    w = d.against('stbd', 37.5, 'cabinet', w=1.35, d=0.36, h=0.72, doors=3, drawers=0)
    d.lay(w, 0.72, [('books', -0.35, 0.0, 0, dict(n=6, seed=12)), ('helmet', 0.32, 0.0, 15, {})])
    d.poster('stbd', 44.4, 1.20, 'poster:recruit', w=0.44)
    d.poster('stbd', 45.25, 1.28, 'poster:sleep', w=0.36)
    d.poster('stbd', 29.9, 1.25, 'poster:water', w=0.40, tilt=-1)
    d.hang('port', 44.6, 2.12, 'clock')
    d.hang('port', 45.2, 1.40, 'handset')
    d.hang('port', 30.1, 2.06, 'horn')
    for x in (31.05, 43.95):
        d.switch('port', x)
    d.services(5.95, seed=5)
    r.reflect_at = [(33.0, 3.1, 1.5), (37.5, 3.1, 1.5), (42.5, 3.1, 1.5)]
    d.check()
    return r


@room('sickbay')
def sickbay():
    """Four beds, a table to operate on, and a desk with its lamp always on. The only clean paint aboard."""
    r = plan('sickbay')
    lights = [(x, y, True, 1.2) for x in (12.4, 16.4, 18.8, 21.2) for y in (2.0, 5.0)]
    shell(r, MEDICAL, 131, lights=lights, strength=11, dead=(5,))
    d = Dress(r)
    # Forward: the operating table under its lamp.
    d.put('surgery_table', 12.45, 3.15, 'port')
    r.put('surgical_light', 12.45, 3.45, 'port', z=r.h)
    d.put('vitals', 11.15, 2.75, 60, bag=1)
    d.put('med_trolley', 13.72, 3.75, 'port', seed=2)
    d.against('fwd', 1.35, 'med_cabinet', w=1.0, seed=3)
    d.against('fwd', 2.45, 'med_cabinet', w=1.0, seed=5)
    k = d.against('fwd', 4.75, 'sink_unit', w=1.5, bowls=1, dirty=0)
    d.hang('fwd', 4.75, 1.45, 'wall_cupboard', w=1.4, tint=MEDICAL.rib, mat='paint_worn')
    d.lay(k, 0.90, [('folded', 0.52, 0.05, 0, dict(n=3, seed=4, tints='#8fa39b|#c5c9c4|#8fa39b'))])
    for y in (1.72, 3.72):
        d.put('screen_curtain', 14.55, y, 'aft', drawn=0.5 if y < 2 else 0.25, seed=int(y), tint='#87938c')
    # The ward: heads to the hull, a monitor and a little table each.
    for i, x in enumerate((15.95, 17.95, 19.95, 21.95)):
        d.put('hospital_bed', x, 1.78, 'fwd', blanket=('#66706a', NAVY, '#66706a', GREY)[i], raised=(22, 30, 8, 22)[i], seed=i + 1)
        if i < 3:
            d.put('vitals', x + 0.80, 1.05, 'port', bag=i % 2)
            d.put('screen_curtain', x + 1.02, 1.75, 'aft', drawn=(0.35, 0.8, 0.3)[i], seed=20 + i, tint='#87938c')
        d.poster('stbd', x, 1.55, f'number:{i + 1}', w=0.14, tape=False)
    d.at(15.35, 2.25, 'port').put('side_table', 0, 0, r=0.19, h=0.72)
    d.lay(d.at(15.35, 2.25, 'port'), 0.72, [('glass_tumbler', 0.06, -0.05, 0, {}), ('book_open', -0.03, 0.05, 160, {})])
    d.put('chair', 17.25, 2.75, 40)
    # Port side: the scanner, the doctor's corner, stretchers on the bulkhead for a bad day.
    d.put('scanner', 20.0, 5.75, 'stbd')
    d.desk('aft', 5.15, [('laptop', -0.12, 0.0, 0, dict(pic='xray')), ('desk_lamp', 0.55, 0.14, -30, {}), ('papers', 0.32, -0.12, 0, dict(n=5, seed=9)), ('mug', -0.46, 0.08, 0, {}), ('books', -0.60, 0.22, 0, dict(n=3, seed=5))], w=1.5, seed=14)
    d.hang('aft', 5.15, 1.35, 'wall_screen', w=0.95, pic='xray')
    d.hang('aft', 3.90, 1.30, 'whiteboard', w=0.8, h=0.7, pic='board:1')
    d.against('port', 14.2, 'cabinet', w=1.5, d=0.45, h=0.90, tint=MEDICAL.rib, doors=3, drawers=3)
    d.lay(d.at(14.2, 6.62, 'stbd'), 0.90, [('folded', -0.45, 0.0, 0, dict(n=5, seed=8, tints='#c5c9c4|#8d9790|#c5c9c4')), ('glass_tumbler', 0.1, 0.0, 0, {}), ('clipboard', 0.42, 0.0, 10, {})])
    d.hang('port', 14.95, 1.20, 'defib')
    d.hang('port', 12.35, 1.42, 'litter', seed=2)
    d.hang('port', 12.35, 0.72, 'litter', seed=3)
    d.poster('port', 11.0, 1.30, 'label:heart', w=0.36, tape=False)
    d.poster('port', 13.95, 1.25, 'poster:bleeding', w=0.42)
    d.hang('port', 17.45, 1.15, 'noticeboard', w=0.9, h=0.7, seed=18)
    d.against('port', 18.25, 'office_chair')
    d.against('aft', 6.35, 'gas_bottles', n=2, seed=4)
    d.hang('port', 16.0, 2.40, 'clock')
    d.switch('port', 17.0)
    d.hang('aft', 2.95, 1.42, 'handset')
    d.at(13.35, 6.35, 'stbd').put('stool', 0, 0)
    r.reflect_at = [(12.6, 4.8, 1.5), (17.6, 4.2, 1.5), (21.2, 4.0, 1.5)]
    d.check()
    return r


@room('ships-office')
def ships_office():
    """Leave slips, pay queries, lost property and the post: the yeoman's kingdom, in triplicate."""
    r = plan('ships-office')
    shell(r, HAB, 141, lights=[(x, y, True, 1.2) for x in (24.7, 27.3) for y in (2.2, 5.0)], strength=9.5, dead=(3,))
    r.mood = 0.9
    d = Dress(r)
    t = d.at(26.0, 3.05, 'stbd')
    t.put('desk', w=1.6, d=0.74, seed=4)
    t.put('office_chair', -0.1, -0.60, 0, 172, use=False)
    d.lay(t, 0.755, [('monitor', 0.05, 0.12, 180, dict(pic='text')), ('keyboard', 0.05, -0.14, 180, {}), ('papers', 0.55, -0.02, 175, dict(n=7, seed=5)), ('mug', -0.42, -0.10, 0, {}), ('desk_lamp', -0.65, 0.16, 210, {}), ('desk_phone', 0.64, 0.22, 170, {}), ('clipboard', -0.40, 0.16, 190, {})])
    t.put('chair', 0.25, 0.98, 0, 8)
    d.desk('fwd', 2.0, [('laptop', -0.1, 0.0, 0, dict(pic='mail')), ('papers', 0.35, -0.05, 0, dict(n=6, seed=8)), ('desk_fan', -0.50, 0.14, 20, {}), ('mug', 0.52, 0.16, 0, dict(color=CUP))], w=1.4, seed=6)
    d.hang('fwd', 2.0, 1.35, 'wall_shelf', w=1.3, seed=15, what='books')
    d.against('fwd', 4.55, 'shelving', w=1.8, d=0.42, load='books', seed=12)
    for i, y in enumerate((1.05, 1.58, 2.11)):
        d.against('aft', y, 'filing_cabinet', n=4 if i != 1 else 3, seed=30 + i)
    d.against('aft', 3.05, 'teleprinter', seed=5)
    k = d.against('aft', 4.45, 'cabinet', w=1.5, d=0.45, h=0.90, doors=3, drawers=3)
    d.lay(k, 0.90, [('carton', -0.46, 0.0, 6, dict(seed=5, w=0.34, h=0.22, label='box:4')), ('papers', -0.02, 0.0, 10, dict(n=6, seed=12)), ('carton', 0.44, 0.02, -8, dict(seed=6, w=0.30, h=0.24, label='box:9'))])
    d.hang('aft', 4.55, 1.25, 'noticeboard', w=1.6, h=0.9, seed=21)
    d.hang('stbd', 26.0, 1.32, 'whiteboard', w=1.5, h=0.9, pic='board:2')
    d.poster('stbd', 24.3, 1.28, 'poster:section', w=0.62)
    d.poster('stbd', 28.1, 1.28, 'poster:recruit', w=0.44, tilt=1.5)
    # Ship's time in the middle, and what the time is in two ports.
    for x, ahead in ((24.2, -5), (24.62, 0), (25.04, 7)):
        d.hang('port', x, 1.95, 'clock', r=0.13, ahead=ahead)
    d.poster('port', 28.0, 1.30, 'poster:orders', w=0.42)
    d.hang('port', 24.6, 0.0, 'coat_hooks', n=3, seed=23)
    d.at(28.35, 6.35, 'fwd').put('sack', 0, 0, 0, 0, seed=12, tint='#8b8874')
    d.at(27.85, 6.45, 'fwd').put('sack', 0, 0, 0, 40, seed=13, tint='#7d7a68', h=0.5)
    d.against('port', 23.6, 'bin')
    d.switch('port', 27.25)
    d.put('duffel', 23.75, 5.95, 'aft', seed=6)
    r.reflect_at = [(26.0, 4.6, 1.5)]
    d.check()
    return r


@room('galley')
def galley():
    """Hot, wet and loud: steel that has been scrubbed every day for thirty-eight years. Everything has a
    hook, and everything on the hooks gets used."""
    r = plan('galley')
    style = replace(HAB, low='#7b817b', high='#8b908b', rib='#6f7675', ceiling='#535a5a')
    shell(r, style, 151, lights=[(x, y, True, 1.3) for x in (47.8, 50.4, 53.0) for y in (2.4, 5.0)], strength=11, floor_mat='tile', floor_tint='#5f5148', checks='#6a6057', tile=0.6, low_mat='tile', high_mat='tile', dead=(4,))
    d = Dress(r)
    a = d.against('stbd', 49.55, 'range', w=1.5, seed=2)
    b = d.against('stbd', 51.10, 'range', w=1.5, seed=5)
    r.put('hood', 49.55, a.y + 0.02, 'port', z=1.95, w=1.55)
    r.put('hood', 51.10, b.y + 0.02, 'port', z=1.95, w=1.55)
    k = d.against('stbd', 47.55, 'cabinet', w=2.2, d=0.66, h=0.92, doors=4, drawers=2)
    d.lay(k, 0.92, [('mixer', -0.72, 0.05, 0, {}), ('dishes', -0.05, 0.02, 0, dict(seed=5, n=8)), ('dishes', 0.30, 0.05, 0, dict(seed=6, n=6)), ('radio', 0.80, 0.10, -10, {})])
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
    k = d.against('port', 48.2, 'cabinet', w=2.4, d=0.6, h=0.92, doors=4, drawers=0)
    d.lay(k, 0.92, [('urn', -0.95, 0.0, 0, dict(label='label:soup')), ('urn', -0.62, 0.0, 0, dict(label='label:coffee')), ('dishes', 0.35, 0.0, 0, dict(n=9, seed=17)), ('dishes', 0.68, 0.0, 0, dict(n=6, seed=18)), ('clipboard', 0.98, -0.08, 10, {})])
    d.hang('port', 47.4, 0.24, 'mug_rack', n=8, seed=9)
    d.hang('port', 49.0, 1.45, 'whiteboard', w=1.0, h=0.75, pic='board:menu')
    d.poster('port', 50.65, 1.30, 'label:hot', w=0.30, tape=False)
    d.against('aft', 2.95, 'shelving', w=1.7, d=0.48, load='food', seed=26)
    d.against('aft', 4.9, 'shelving', w=1.7, d=0.48, load='mixed', seed=27)
    d.put('tray_trolley', 53.95, 6.32, 'stbd', seed=5)
    d.at(47.05, 2.05, 'aft').put('crate', 0, 0, 0, 5, label='box:3', lid=0)
    d.hang('port', 51.2, 0.0, 'coat_hooks', n=2, seed=31, tints='#c9c9c0|#bfc2ba')
    d.against('port', 50.05, 'bin', r=0.21, h=0.65)
    d.switch('port', 53.45)
    d.hang('port', 52.4, 2.42, 'clock')
    d.services(5.7, seed=22)
    r.reflect_at = [(48.8, 2.2, 1.6), (52.4, 4.8, 1.6)]
    d.check()
    return r


def berthing(room_id, seed, stacks, lights, dead=()):
    """The bones of a berthing room: racks three high along the walls. `stacks`: (side, along)."""
    r = plan(room_id)
    shell(r, HAB, seed, lights=lights, strength=14.5, dead=dead, night=0.3)
    r.mood = 0.95
    d = Dress(r)
    for i, (side, along) in enumerate(stacks):
        d.against(side, along, 'bunk_stack', levels=3, seed=seed * 7 + i, tidy=(0.8, 0.5, 0.65, 0.35)[i % 4], blanket=(GREY, NAVY, DRAB)[(i + seed) % 3])
    return r, d


@room('po-berthing-a')
def po_berthing_a():
    r, d = berthing('po-berthing-a', 161, [('stbd', 56.32), ('stbd', 58.40), ('stbd', 60.48), ('fwd', 3.35)],
                    [(57.4, 4.3, True, 1.2), (60.9, 4.3, True, 1.2), (59.2, 6.1, True, 1.0)])
    d.against('aft', 2.0, 'lockers', n=6, seed=3)
    d.against('aft', 4.55, 'lockers', n=6, seed=4)
    d.against('port', 56.45, 'lockers', n=7, seed=5)
    d.put('mess_table', 59.9, 3.75, 'port', w=1.4, d=0.75)
    d.seats(59.9, 3.75, 'port', 'chair', at=(-0.38, 0.38), out=0.58, seed=5)
    d.lay(d.at(59.9, 3.75, 'port'), 0.742, [('cards', 0.0, 0.0, 0, dict(seed=12, r=0.24, hands=3)), ('mug', -0.55, 0.20, 0, {}), ('mug', 0.55, -0.18, 0, dict(color=CUP)), ('glass_tumbler', 0.50, 0.24, 0, dict(full=0))])
    d.hang('port', 61.2, 1.15, 'noticeboard', w=1.2, h=0.8, seed=24)
    d.hang('port', 62.65, 1.42, 'readiness', state=2)
    d.poster('fwd', 5.35, 1.25, 'poster:ranks', w=0.45, tilt=1)
    d.poster('fwd', 1.3, 1.30, 'poster:sleep', w=0.38)
    d.put('duffel', 62.75, 5.9, 'fwd', seed=8)
    d.put('foot_locker', 55.42, 5.35, 'aft', seed=9)
    d.at(57.35, 1.78, 'port').put('boots', 0, 0, 0, 5, seed=4)
    d.at(59.35, 1.76, 'port').put('boots', 0, 0, 0, -8, seed=5)
    d.at(61.80, 1.50, 'port').put('sack', 0, 0, 0, 0, seed=6, tint='#7d7a68', h=0.56)
    d.hang('port', 59.2, 2.42, 'clock')
    d.switch('port', 60.2)
    r.reflect_at = [(59.3, 4.4, 1.5)]
    d.check()
    return r


@room('po-berthing-b')
def po_berthing_b():
    r, d = berthing('po-berthing-b', 171, [('stbd', 64.82), ('stbd', 66.90), ('stbd', 68.98), ('aft', 3.35)],
                    [(66.0, 4.3, True, 1.2), (69.4, 4.3, True, 1.2), (68.0, 6.1, True, 1.0)], dead=(1,))
    r.mood = 1.15
    d.against('fwd', 2.05, 'lockers', n=6, seed=6)
    d.against('fwd', 4.6, 'lockers', n=6, seed=7)
    d.against('port', 70.7, 'lockers', n=6, seed=8)
    d.put('mess_table', 67.1, 3.95, 'port', w=1.6, d=0.75)
    for s, f in ((-0.62, 'port'), (0.62, 'stbd')):
        d.put('bench', 67.1, 3.95 + s, f, w=1.6)
    d.lay(d.at(67.1, 3.95, 'port'), 0.742, [('chess', 0.35, 0.0, 90, dict(seed=8)), ('mug', -0.12, 0.20, 0, {}), ('mug', -0.58, -0.18, 0, dict(color=CUP)), ('books', -0.42, 0.14, 20, dict(n=2, seed=9)), ('tools', -0.30, -0.14, 0, dict(n=3, seed=4))])
    d.hang('port', 66.2, 1.55, 'field_kit', n=3, seed=26)
    d.hang('port', 64.6, 1.18, 'noticeboard', w=0.9, h=0.8, seed=26)
    d.poster('aft', 5.35, 1.25, 'poster:signals', w=0.45)
    d.poster('fwd', 6.2, 1.25, 'poster:strap-it', w=0.40, tilt=-1.5)
    d.at(66.0, 1.76, 'port').put('boots', -0.4, 0.05, 0, 5, seed=9)
    d.at(68.0, 1.76, 'port').put('boots', 0, 0, 0, 12, seed=10)
    d.put('duffel', 64.2, 6.1, 'aft', seed=11)
    d.put('foot_locker', 71.45, 5.42, 'fwd', seed=47)
    d.switch('port', 69.0)
    d.hang('port', 68.0, 2.42, 'clock')
    r.reflect_at = [(67.4, 5.4, 1.5)]
    for x in (64.82, 66.90, 68.98):  # low red lights along the bunks, so nobody wakes the others
        d.strip_by('stbd', x, 0.90, 1.9, 0.272, HAB.strip, 5.0)
    d.strip_by('aft', 3.35, 0.90, 1.9, 0.272, HAB.strip, 5.0)
    d.check()
    return r


@room('chiefs-quarters')
def chiefs_quarters():
    """Six chiefs, two centuries of service, one dartboard. Nobody comes in without knocking."""
    r = plan('chiefs-quarters')
    shell(r, HAB, 181, lights=[(73.6, 4.0, True, 1.2), (76.2, 4.0, True, 1.2), (78.6, 4.0, True, 1.1), (76.0, 6.1, True, 1.1)], strength=7.5, dead=(3,))
    r.mood = 0.85
    d = Dress(r)
    for i, x in enumerate((73.30, 75.38, 77.46)):
        d.against('stbd', x, 'bunk_stack', levels=2, seed=181 + i, tidy=0.85, blanket=(DRAB, GREY, NAVY)[i])
    d.against('aft', 1.75, 'lockers', n=6, seed=11)
    d.at(73.05, 1.50, 'port').put('boots', 0, 0, 0, 6, seed=61)
    d.at(75.05, 1.48, 'port').put('boots', 0, 0, 0, -10, seed=62)
    d.at(77.25, 1.50, 'port').put('boots', 0, 0, 0, 12, seed=63)
    d.put('foot_locker', 79.45, 3.10, 'fwd', seed=64)
    d.against('aft', 4.60, 'sofa', w=1.95, seed=15)
    d.put('mess_table', 77.95, 4.60, 'aft', w=1.5, d=0.75)
    d.put('chair', 77.28, 4.25, 95)
    d.put('chair', 77.25, 4.95, 82)
    d.lay(d.at(77.95, 4.60, 'aft'), 0.742, [('mug', -0.45, 0.12, 0, {}), ('cards', 0.12, 0.0, 0, dict(seed=21, r=0.24, hands=3)), ('mug', 0.52, 0.18, 0, dict(color=CUP)), ('dishes', -0.52, -0.16, 0, dict(seed=3, n=1))])
    r.put('pendant', 77.95, 4.60, 'port', z=r.h, drop=0.95)
    d.hang('aft', 4.60, 1.42, 'picture', pic='art:ship', w=1.2, frame='#3d4446', mat='paint_worn')
    k = d.against('fwd', 2.75, 'cabinet', w=1.6, d=0.48, h=0.90, doors=3, drawers=3)
    d.lay(k, 0.90, [('urn', -0.55, 0.02, 0, dict(label='label:coffee')), ('mug', -0.24, -0.05, 0, dict(full=0)), ('mug', -0.12, 0.06, 0, dict(color=CUP, full=0)), ('radio', 0.50, 0.04, 0, {}), ('mug', 0.02, -0.04, 50, dict(full=0))])
    d.hang('fwd', 2.75, 1.42, 'wall_shelf', w=1.3, seed=37, what='mixed')
    d.hang('fwd', 5.0, 1.45, 'dartboard')
    d.poster('fwd', 6.1, 1.35, 'photo:6', w=0.2, tilt=2)
    d.poster('fwd', 6.38, 1.40, 'photo:8', w=0.2, tilt=-3)
    b = d.against('port', 74.0, 'bookcase', w=1.2, h=1.05, levels=3, seed=39)
    b.put('tv', 0.0, 0.0, 1.05, w=0.62, pic='tv:2')
    d.hang('port', 77.75, 1.15, 'noticeboard', w=1.0, h=0.8, seed=28)
    d.hang('port', 78.95, 0.0, 'coat_hooks', n=3, seed=33)
    d.hang('port', 76.0, 2.42, 'clock')
    d.switch('port', 75.05)
    d.hang('port', 72.7, 1.40, 'handset')
    r.reflect_at = [(76.2, 4.8, 1.5)]
    for x in (73.30, 75.38, 77.46):
        d.strip_by('stbd', x, 0.90, 1.9, 0.272, HAB.strip, 5.0)
    d.check()
    return r


@room('quiet-room')
def quiet_room():
    """The names of everyone the ship has lost, their photographs, a candle that is never out, and no
    talking."""
    r = plan('quiet-room')
    style = replace(HAB, low='#464c4e', high='#666e70', rib='#565e60', light='#fff0d8')
    shell(r, style, 191, lights=[(12.2, 15.2, True, 1.0), (14.6, 15.2, True, 1.0), (12.2, 11.4, True, 1.0), (14.6, 11.4, True, 1.0)], strength=6.5, dead=(2,))
    r.mood = 0.85
    d = Dress(r)
    d.hang('fwd', 13.2, 0.95, 'memorial', w=2.4, names=36)
    k = d.against('fwd', 13.2, 'cabinet', w=2.2, d=0.34, h=0.62, doors=0, drawers=0)
    d.lay(k, 0.62, [('candles', -0.78, 0.0, 0, dict(n=4, seed=6)), ('candles', 0.72, 0.0, 0, dict(n=3, seed=8)), ('candles', 0.05, 0.02, 0, dict(n=2, seed=11)), ('cap', 0.36, 0.0, 20, {}), ('mug', -0.32, 0.02, 0, dict(full=0))])
    d.hang('fwd', 11.35, 1.12, 'photo_wall', w=0.95, h=0.95, seed=5)
    d.hang('fwd', 15.1, 1.12, 'photo_wall', w=0.95, h=0.95, seed=6)
    for i, (x, y) in enumerate(((12.4, 12.55), (12.4, 13.85), (13.75, 12.55), (13.75, 13.85))):
        d.put('bench', x, y, 'fwd', w=1.15, pad='#33383a')
    d.hang('port', 13.0, 1.2, 'shrine', seed=2)
    d.poster('port', 14.9, 1.20, 'flag', w=1.0, tape=False)
    d.hang('port', 11.35, 1.12, 'photo_wall', w=1.1, h=0.8, seed=7)
    d.against('aft', 14.9, 'bookcase', w=1.3, h=1.55, levels=4, seed=44)
    d.against('aft', 12.95, 'bench', w=1.6, pad='#33383a')
    d.hang('aft', 12.95, 1.12, 'photo_wall', w=1.7, h=1.0, seed=8)
    d.hang('aft', 11.2, 1.62, 'bulkhead_lamp', strength=5.0)
    d.hang('fwd', 13.2, 2.34, 'bulkhead_lamp', strength=6.0)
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
    shell(r, HAB, 201, lights=[(17.6, 12.0, True, 1.2), (20.4, 12.0, True, 1.2), (17.6, 14.6, True, 1.2), (20.4, 14.6, True, 1.2)], strength=9, floor_mat='tile', floor_tint='#6a716f', checks='#5d6462', tile=0.5, dead=(1,))
    r.mood = 0.92
    d = Dress(r)
    for i, x in enumerate((16.65, 17.38, 18.11, 18.84)):
        d.against('port', x, 'washer', seed=i + 1, dryer=0, stacked=0, tint='#8d9491')
    for i, x in enumerate((19.75, 20.48, 21.21)):
        d.against('port', x, 'washer', seed=11 + i, dryer=1, stacked=1, tint='#8d9491')
    d.hang('port', 17.7, 1.35, 'wall_shelf', w=1.9, seed=46, what='mixed')
    d.lay(d.at(17.7, 16.0, 'stbd'), 0.89, [('folded', 0.35, 0.0, 0, dict(n=4, seed=13))])
    d.put('ironing_board', 20.40, 13.0, 'stbd', shirt='#59636a')
    d.at(20.40, 13.0, 'stbd').put('laundry_cart', -0.98, 0.15, 0, 10, seed=4, tint='#a9aca4')
    k = d.against('fwd', 13.0, 'cabinet', w=2.4, d=0.62, h=0.92, doors=4, drawers=0)
    d.lay(k, 0.92, [('folded', -0.9, 0.0, 0, dict(n=6, seed=14)), ('folded', -0.45, 0.02, 6, dict(n=4, seed=15)), ('folded', 0.05, 0.0, -4, dict(n=5, seed=16)), ('radio', 0.92, 0.12, -14, {}), ('folded', 0.50, 0.02, 5, dict(n=7, seed=17))])
    d.hang('fwd', 13.0, 1.45, 'wall_cupboard', w=1.6, tint='#646c6a', mat='paint_worn')
    d.put('laundry_cart', 16.75, 11.35, 'aft', seed=5, tint='#a9aca4')
    d.put('clothes_line', 20.1, 14.45, 'port', z=2.05, w=2.4, seed=3, solid=False)
    d.against('aft', 11.8, 'bench', w=1.6)
    for i, y in enumerate((13.15, 13.7)):
        d.at(21.50, y, 'fwd').put('sack', 0, 0, 0, 30 * i, seed=20 + i, tint=('#8b8874', '#7d7a68')[i], h=0.6)
    d.hang('aft', 11.75, 1.20, 'noticeboard', w=1.1, h=0.8, seed=31)
    d.poster('aft', 13.4, 1.30, 'poster:talk', w=0.42, tilt=-1)
    d.poster('stbd', 17.6, 1.30, 'label:outoforder', w=0.28, tilt=2)
    d.poster('stbd', 21.2, 1.25, 'poster:water', w=0.40)
    d.put('bucket', 16.55, 10.6, 'aft')
    d.switch('stbd', 18.55)
    d.services(15.4, seed=24)
    r.reflect_at = [(18.9, 12.4, 1.5)]
    d.check()
    return r


def washroom(room_id, seed, basins, benches, posters):
    """Toilets, showers and basins: old tile below, bare steel above; the arrangement differs fore and
    aft."""
    r = plan(room_id)
    xc = (r.x0 + r.x1) / 2
    style = replace(MEDICAL, low='#7f8d8a', high='#8f9995', rib='#788481', ceiling='#5e6866')
    shell(r, style, seed, lights=[(xc - 1.2, 11.6, True, 1.1), (xc + 1.2, 11.6, True, 1.1), (xc, 13.6, True, 1.2)], strength=9, floor_mat='tile', floor_tint='#6d7774', low_mat='tile', dead=(1,))
    r.mood = 0.92
    d = Dress(r)
    d.against('port', r.x0 + 1.48, 'stalls', n=3, seed=seed, tint='#707c79', gap=0.03, w=0.92)
    d.against('port', r.x1 - 1.05, 'stalls', n=2, kind='shower', seed=seed + 1, tint='#707c79', gap=0.03, w=0.98)
    d.against(basins, 12.35, 'washbasins', n=3, seed=seed + 2)
    d.hang(benches, 12.2, 0.0, 'coat_hooks', n=4, seed=seed + 3, tints='#a9aca4|#4c545a|#5a5c47|#a9aca4')
    d.against(benches, 12.2, 'bench', w=1.7)
    d.hang(benches, 13.75, 1.2, 'towel_shelf', w=0.8, seed=seed + 4)
    inner = 'aft' if benches == 'fwd' else 'fwd'
    bx = r.x0 + 0.42 if benches == 'fwd' else r.x1 - 0.42
    d.at(bx + (0.45 if benches == 'fwd' else -0.45), 11.7, inner).put('boots', 0, 0, 0, 15, seed=seed)
    d.at(bx, 13.1, inner).put('duffel', 0, 0, 0, 0, seed=seed, w=0.5)
    for side, along, z, pic, w in posters:
        d.poster(side, along, z, pic, w)
    d.services(14.65, seed=seed + 5)
    return r, d, xc


@room('heads-fwd')
def heads_fwd():
    r, d, xc = washroom('heads-fwd', 211, 'aft', 'fwd', [('stbd', 25.2, 1.30, 'poster:water', 0.38), ('aft', 10.75, 1.45, 'label:hot', 0.24)])
    d.switch('stbd', 28.0)
    r.reflect_at = [(xc, 12.2, 1.5)]
    d.check()
    return r


@room('heads-aft')
def heads_aft():
    r, d, xc = washroom('heads-aft', 221, 'fwd', 'aft', [('stbd', 41.7, 1.30, 'poster:hatch', 0.38), ('fwd', 10.75, 1.45, 'label:outoforder', 0.24)])
    d.switch('stbd', 44.6)
    r.reflect_at = [(xc, 12.2, 1.5)]
    d.check()
    return r


@room('junior-berthing-a')
def junior_berthing_a():
    """Twelve racks and two people for each of them. Somebody is always asleep."""
    r, d = berthing('junior-berthing-a', 231, [('port', 31.32), ('port', 33.40), ('port', 37.10), ('port', 39.18)],
                    [(32.4, 12.4, True, 1.2), (35.2, 12.4, True, 1.2), (38.2, 12.4, True, 1.2)], dead=(0,))
    d.against('port', 35.25, 'lockers', n=4, seed=12)
    d.against('fwd', 12.1, 'lockers', n=8, seed=13)
    d.against('aft', 12.1, 'lockers', n=8, seed=14)
    d.put('mess_table', 35.2, 12.75, 'port', w=1.4, d=0.75)
    d.seats(35.2, 12.75, 'port', 'chair', at=(-0.38, 0.38), out=0.58, seed=9)
    d.lay(d.at(35.2, 12.75, 'port'), 0.742, [('cards', -0.05, 0.0, 0, dict(seed=31, r=0.26, hands=4)), ('mug', 0.58, 0.20, 0, {}), ('mug', -0.58, -0.22, 0, dict(color=CUP)), ('dishes', 0.55, -0.20, 0, dict(seed=9, n=1))])
    d.hang('stbd', 33.4, 1.12, 'noticeboard', w=1.5, h=0.95, seed=33)
    d.poster('stbd', 31.3, 1.25, 'poster:ranks', w=0.45, tilt=1)
    d.poster('stbd', 32.0, 1.35, 'photo:5', w=0.18, tilt=-3)
    d.hang('stbd', 38.0, 1.55, 'field_kit', n=4, seed=14)
    d.poster('stbd', 39.75, 1.25, 'poster:suit', w=0.42, tilt=1)
    for i, (x, t) in enumerate(((32.4, 5), (33.9, -10), (38.1, 12))):
        d.at(x, 15.2, 'stbd').put('boots', 0, 0, 0, t, seed=14 + i)
    d.at(36.4, 15.02, 'stbd').put('sack', 0, 0, 0, 0, seed=19, tint='#7d7a68', h=0.54)
    d.put('duffel', 30.75, 14.2, 'aft', seed=13)
    d.put('duffel', 39.75, 14.3, 'fwd', seed=14)
    d.switch('stbd', 36.4)
    d.hang('stbd', 35.4, 2.42, 'clock')
    r.reflect_at = [(33.0, 12.8, 1.5), (37.6, 12.8, 1.5)]
    d.check()
    return r


@room('food-stores')
def food_stores():
    """Eighty days of dinners for a hundred people, and one locked drawer of chocolate."""
    r = plan('food-stores')
    shell(r, HAB, 241, lights=[(50.0, 13.2, False, 1.2), (53.4, 13.2, False, 1.2), (51.7, 11.2, True, 1.1)], strength=10)
    r.mood = 0.85
    d = Dress(r)
    d.against('fwd', 12.3, 'fridge', w=1.5, seed=14, h=2.1)
    d.against('fwd', 14.95, 'shelving', w=2.2, load='food', seed=41)
    d.against('aft', 12.0, 'shelving', w=2.2, load='food', seed=42)
    d.against('aft', 14.6, 'net_stow', w=2.0, h=1.7, d=0.62, seed=43)
    d.against('port', 51.55, 'shelving', w=2.2, load='food', seed=44)
    d.put('shelving', 51.35, 13.75, 'stbd', w=2.1, load='mixed', seed=45)
    d.at(49.0, 10.75, 'aft').put('drum', 0, 0, 0, 0, label='box:5')
    d.at(49.65, 10.65, 'aft').put('drum', 0, 0, 0, 0, tint='#5a5c47', label='box:6', h=0.7)
    d.at(53.95, 10.65 + 0.05, 'fwd').put('crate', 0, 0, 0, 4, label='box:3', w=0.62)
    d.at(53.95, 10.70, 'fwd').put('crate', 0, 0, 0.33, -6, label='box:8', w=0.60, tint='#6a6450')
    d.at(53.0, 15.75, 'stbd').put('sack', 0, 0, 0, 10, seed=8, tint='#8b8874')
    d.at(53.45, 15.7, 'stbd').put('sack', 0, 0, 0, -28, seed=10, tint='#7d7a68')
    d.poster('stbd', 50.2, 1.35, 'label:handsoff', w=0.32)
    d.switch('stbd', 52.75)
    d.services(15.9, seed=26)
    r.reflect_at = [(51.6, 11.7, 1.5)]
    d.night_lamps()
    d.check()
    return r


@room('gym')
def gym():
    """Two hours a day each, by order of the surgeon, on machines older than most of the crew."""
    r = plan('gym')
    shell(r, HAB, 251, lights=[(x, y, True, 1.2) for x in (56.8, 60.0, 63.6) for y in (11.8, 14.6)], strength=9, floor_mat='rubber', floor_tint='#3f4546', dead=(2,))
    r.mood = 0.92
    d = Dress(r)
    for i, x in enumerate((56.15, 57.35)):
        d.put('treadmill', x, 15.1, 'port', accent='#8a7a4a')
    for i, x in enumerate((58.75, 59.65)):
        d.put('exercise_bike', x, 15.35, 'port', accent='#6d7a78')
    d.put('rower', 60.95, 14.95, 'port', accent='#8a7a4a')
    d.hang('port', 58.6, 1.32, 'tv', w=0.95, pic='tv:2')
    d.put('bench_press', 63.9, 14.75, 'stbd', pad='#33302b')
    d.against('aft', 12.2, 'dumbbells', w=1.8, seed=3)
    d.hang('aft', 12.2, 1.12, 'mirror', w=1.9, h=1.15)
    d.put('punchbag', 56.35, 12.6, 'stbd')
    d.put('mat', 60.2, 12.35, 'port', w=1.9, d=0.7, tint='#55584a')
    d.put('mat', 62.35, 12.35, 'port', w=1.9, d=0.7, tint='#454c50')
    d.put('kettlebells', 63.55, 10.65, 'port', n=4)
    d.at(55.55, 11.6, 'aft').put('mat', 0, 0, 0, 90, rolled=1, tint='#55584a')
    d.against('fwd', 13.85, 'bench', w=1.6)
    d.hang('fwd', 13.85, 0.0, 'coat_hooks', n=4, seed=41)
    d.at(55.95, 14.35, 'aft').put('boots', 0, 0.12, 0, -8, seed=21)
    d.poster('fwd', 11.0, 1.25, 'poster:strap-it', w=0.42)
    d.hang('stbd', 57.6, 1.20, 'whiteboard', w=1.5, h=0.9, pic='board:1')
    d.label('stbd', 63.9, 1.45, 'stencil:cns', w=1.1)
    d.hang('stbd', 62.6, 1.1, 'towel_shelf', w=0.9, seed=9)
    d.against('stbd', 55.75, 'bin', r=0.18, h=0.6)
    d.against('port', 62.6, 'lockers', n=4, seed=17, h=1.75)
    d.switch('stbd', 61.95)
    d.hang('stbd', 61.0, 2.42, 'clock')
    d.services(10.9, seed=28)
    r.reflect_at = [(57.4, 13.2, 1.5), (62.6, 13.2, 1.5)]
    d.night_lamps()
    d.check()
    return r


@room('rec-room')
def rec_room():
    """Benches in front of a tube that shows one of eleven films, two card tables, one dartboard, and the
    sun through the window."""
    r = plan('rec-room')
    lights = [(70.2, 12.2, True, 1.2), (73.6, 11.6, True, 1.2), (76.8, 11.6, True, 1.2), (70.2, 14.8, True, 1.2), (74.0, 14.2, True, 1.1), (77.2, 14.2, True, 1.1)]
    shell(r, HAB, 261, lights=lights, strength=8, dead=(2, 5))
    outside(r, sun=0.4)
    r.mood = 0.9
    d = Dress(r)
    # Tonight's film: a settee for whoever got here first, benches for the rest.
    d.hang('aft', 13.25, 1.05, 'wall_screen', w=1.9, pic='tv:1')
    k = d.against('aft', 13.25, 'cabinet', w=2.0, d=0.42, h=0.62, doors=4, drawers=0)
    d.lay(k, 0.62, [('books', -0.72, 0.0, 0, dict(n=4, seed=22)), ('radio', 0.70, 0.02, 0, {})])
    d.put('sofa', 77.35, 12.25, 'aft', w=2.0, seed=21)
    d.put('sofa', 77.35, 14.35, 'aft', w=2.0, seed=22)
    for y in (12.25, 14.35):
        d.put('bench', 76.15, y, 'aft', w=1.9)
    d.put('coffee_table', 78.55, 13.25, 'aft', w=1.1)
    d.lay(d.at(78.55, 13.25, 'aft'), 0.40, [('mug', -0.35, 0.05, 0, {}), ('dishes', 0.10, 0.05, 0, dict(seed=12, n=1)), ('mug', 0.42, -0.10, 0, dict(color=CUP))])
    # Cards forward, under their own lamps.
    for i, (x, y) in enumerate(((70.3, 12.55), (70.3, 14.75))):
        d.put('mess_table', x, y, 'aft', w=1.35, d=0.85)
        d.seats(x, y, 'aft', 'chair', at=(-0.36, 0.36), out=0.62, seed=30 + i)
        r.put('pendant', x, y, 'port', z=r.h, drop=0.95)
        d.lay(d.at(x, y, 'aft'), 0.742, [[('cards', 0.0, 0.0, 0, dict(seed=41, r=0.28, hands=4)), ('mug', -0.55, 0.22, 0, {}), ('mug', 0.56, -0.24, 0, dict(color=CUP)), ('glass_tumbler', 0.54, 0.26, 0, {})], [('chess', -0.12, 0.0, 90, dict(seed=33)), ('mug', 0.44, -0.20, 0, {}), ('book_open', 0.42, 0.18, 170, {}), ('mug', -0.52, 0.26, 0, dict(full=0))]][i])
    d.against('fwd', 11.35, 'lockers', n=4, seed=18, h=1.75)
    d.hang('fwd', 13.65, 1.12, 'photo_wall', w=1.6, h=1.0, seed=15)
    d.poster('fwd', 15.55, 1.25, 'poster:recruit', w=0.46)
    # By the window: two small tables, a view, and the sun.
    for i, x in enumerate((74.1, 75.9)):
        d.put('side_table', x, 15.62, 'stbd', r=0.32, h=0.70)
        d.put('chair', x - 0.62, 15.58, 'aft')
        d.put('chair', x + 0.60, 15.66, 'fwd')
        d.lay(d.at(x, 15.62, 'stbd'), 0.70, [[('mug', 0.08, -0.06, 0, {}), ('papers', -0.08, 0.04, 20, dict(n=2, seed=8))], [('mug', -0.10, 0.08, 0, {}), ('book_open', 0.10, -0.04, 30, {})]][i])
    d.against('port', 71.0, 'bookcase', w=1.7, h=1.9, seed=48)
    d.put('football', 69.3, 15.95, 'aft')
    k = d.against('stbd', 69.6, 'cabinet', w=1.6, d=0.55, h=0.92, doors=3, drawers=3)
    d.lay(k, 0.92, [('urn', -0.55, 0.03, 0, dict(label='label:coffee')), ('mug', -0.20, -0.05, 0, dict(full=0)), ('mug', -0.09, 0.05, 0, dict(color=CUP, full=0)), ('dishes', 0.42, 0.0, 0, dict(seed=13, n=4))])
    d.hang('stbd', 69.6, 0.24, 'mug_rack', n=8, seed=12)
    d.hang('stbd', 74.4, 1.20, 'noticeboard', w=1.5, h=0.95, seed=35)
    d.poster('stbd', 75.9, 1.25, 'poster:talk', w=0.44, tilt=1)
    d.hang('stbd', 78.6, 1.45, 'dartboard')
    d.hang('stbd', 77.1, 1.42, 'readiness', state=2)
    d.switch('stbd', 73.35)
    r.reflect_at = [(70.6, 13.6, 1.5), (74.8, 13.4, 1.5), (77.2, 12.4, 1.5)]
    d.check()
    return r
