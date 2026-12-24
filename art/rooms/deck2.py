"""Deck 2: where the crew eats, sleeps, washes and spends its evenings."""
from dataclasses import replace

from kit.parts import rng
from rooms.base import plan, shell
from rooms.dress import Dress
from rooms.kit import HAB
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
    d.put('armchair', 31.55, 0.98, 'port', tint='#b87440', seed=2)
    d.put('coffee_table', 30.95, 1.85, 'aft', w=0.95)
    c = d.at(30.95, 1.85, 'aft', 0.40)
    c.put('books', -0.25, 0.05, 0, 20, n=3, seed=5)
    c.put('mug', 0.12, -0.1, color='#c9992e')
    c.put('dishes', 0.32, 0.08, n=1, seed=2)
    d.put('floor_lamp', 29.42, 0.92, 'aft')
    d.against('fwd', 3.42, 'bookcase', w=0.95, h=1.75, seed=9, wood='#a07650')
    d.put('guitar', 29.62, 2.94, 'aft')
    d.put('plant', 32.35, 0.92, 'port', size=1.15, seed=4, kind='tall')

    d.against('fwd', 5.05, 'counter', w=1.9, d=0.62, tint='#8f6a58', seed=4)
    b = d.at(29.14 + 0.32, 5.05, 'aft', 0.92)
    b.put('coffee_machine', 0.42, 0.02, tint='#8a2f26')
    b.put('urn', -0.10, 0.04, label='label:tea')
    b.put('urn', -0.42, 0.04, tint='#8f9a9c', label='label:coffee')
    for k in range(4):
        b.put('mug', 0.05 + 0.10 * (k % 2) + 0.02, -0.20 + 0.10 * (k // 2) - 0.03, color=('#e8e4d8', '#4a7a8c', '#a8473a', '#d9a13b')[k], full=0)
    b.put('dishes', -0.78, 0.0, n=4, seed=5)
    d.hang('fwd', 5.45, 0.18, 'mug_rack', n=8, seed=6, w=0.8)
    d.poster('fwd', 5.45, 1.88, 'label:mug', w=0.36, tilt=-1.5)
    d.poster('fwd', 4.35, 1.42, 'poster:quiz', w=0.36)
    d.poster('fwd', 1.68, 1.36, 'map:reach', w=1.15)
    d.poster('fwd', 2.45, 1.42, 'drawing:1', tilt=2)

    # Aft end: the hot counter, a tray stack, the galley's hatch and the menu.
    d.put('serving_counter', 44.42, 2.95, 'fwd', w=3.7, d=0.78, seed=5)
    d.against('aft', 1.35, 'fridge', w=0.95, h=1.95, d=0.62, doors=1, seed=4)
    d.against('aft', 3.75, 'counter', w=1.9, d=0.42, tint='#8a938f', seed=8, mat='steel', top_mat='steel', top='#c9ccc8')
    k = d.at(45.86 - 0.22, 3.75, 'fwd', 0.92)
    k.put('dishes', -0.7, 0.0, n=6, seed=11)
    k.put('dishes', -0.4, 0.0, n=8, seed=12)
    k.put('urn', 0.55, 0.0, tint='#8f9a9c', label='label:soup')
    k.put('mixer', 0.12, 0.0)
    d.hang('aft', 3.75, 1.50, 'whiteboard', w=1.5, h=1.0, pic='board:menu')
    d.hang('aft', 5.35, 0.0, 'utensils', w=0.7, seed=3)
    d.hang('aft', 2.25, 0.0, 'wall_shelf', w=0.7, seed=4)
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
