"""Deck 4: the machines that keep everyone alive, and the people who listen to them all day."""
import math
from dataclasses import replace

from kit.mesh import Mesh, cyl, pipe, slab
from rooms.base import plan, shell
from rooms.dress import Dress
from rooms.kit import ENGINE
from rooms.registry import room

WARM = replace(ENGINE, low='#66705f', high='#c9c5ad', rib='#c08a2c', ceiling='#aeb0a4', light='#ffecd0')


@room('aux-machinery')
def aux_machinery():
    """Air and water. Also tomatoes."""
    r = plan('aux-machinery')
    style = replace(WARM, low='#5f7f78', high='#ccd0c4', rib='#9aa59c')
    shell(r, style, 401, lights=[(x, y, True, 1.4) for x in (12.2, 15.6, 19.0, 21.0) for y in (2.3, 5.3)], strength=11, floor_mat='plate')
    d = Dress(r)
    d.against('stbd', 11.45, 'scrubber')
    d.against('stbd', 13.65, 'scrubber')
    d.against('stbd', 15.35, 'tank', tint='#d5d8d2', label='stencil:oxygen')
    d.against('stbd', 16.60, 'tank', tint='#d5d8d2', label='stencil:oxygen')
    d.against('stbd', 18.35, 'manifold', seed=3)
    d.against('stbd', 19.95, 'tank', tint='#7fa0b4', label='stencil:water')
    d.against('stbd', 21.20, 'tank', tint='#7fa0b4', label='stencil:water')
    d.against('fwd', 2.55, 'fan_unit', seed=4)
    d.put('pump', 18.4, 3.55, 'port', tint='#5f8fa8', seed=5)
    d.put('pump', 18.4, 4.75, 'port', tint='#5f8fa8', seed=6)
    d.hazard(17.2, 3.0, 19.5, 5.3)
    d.against('aft', 3.4, 'heat_exchanger')
    d.desk('port', 13.2, [('monitor', 0.0, 0.12, 0, dict(pic='air')), ('keyboard', 0.0, -0.14, 0, {}), ('mug', 0.48, 0.0, 0, dict(color='#4f7a55')), ('clipboard', -0.45, -0.05, 12, {})], w=1.5, seed=41, chair_tint='#5f7f78')
    # The tomato shelf, with its own lamp.
    d.hang('port', 11.35, 1.0, 'wall_shelf', w=1.5, seed=3, wood='#a88a63', what='plants')
    d.hang('port', 11.35, 1.55, 'wall_shelf', w=1.5, seed=9, wood='#a88a63', what='plants')
    for i, (x, s) in enumerate(((10.65, 0.85), (11.25, 1.05), (11.85, 0.8))):
        d.put('plant', x, 6.45, 'stbd', size=s, seed=61 + i, kind='broad')
    d.strip(10.6, 6.62, 12.1, 6.66, 2.16, '#ffd9f0', 7.0, 2)
    d.poster('port', 14.35, 1.35, 'drawing:2', w=0.24, tilt=2)
    d.against('port', 18.3, 'lockers', n=4, seed=45, tint='#5f7f78')
    d.against('port', 20.3, 'workbench', w=1.7, seed=17)
    d.label('port', 17.15, 1.5, 'label:breathing', w=0.30)
    d.hang('aft', 5.55, 0.0, 'oxygen_mask', seed=7)
    d.at(21.35, 6.3, 'fwd').put('bucket', 0, 0, 0, 20)
    d.at(21.45, 5.0, 'fwd').put('jerrycan', 0, 0, 0, 0, tint='#4d6f86')
    d.put('floor_drain', 19.9, 4.2, 'port', solid=False)
    d.switch('port', 15.1)
    d.services(5.95, 14.9, seed=61, tints=('#6fa0b8', '#c4c8c4'))
    d.services(1.15, seed=62, tints=('#6fa0b8', '#8fb39a'))
    r.reflect_at = [(13.0, 4.0, 1.5), (16.2, 4.2, 1.5), (20.4, 4.8, 1.5)]
    d.night_lamps('#ffb566')
    d.check()
    return r


@room('workshop')
def workshop():
    """If it's broken, it comes here. If it's really broken, it stays here."""
    r = plan('workshop')
    shell(r, replace(WARM, low='#5f6f7c', high='#cfccba', rib='#8d959a'), 411, lights=[(x, y, True, 1.4) for x in (23.8, 26.6, 29.4) for y in (2.4, 5.2)], strength=12, floor_mat='plate')
    d = Dress(r)
    d.against('stbd', 23.45, 'workbench', w=2.2, seed=19)
    d.hang('stbd', 23.45, 0.0, 'tool_wall', w=2.0, seed=11)
    d.against('stbd', 25.95, 'workbench', w=2.2, seed=23, vise=0)
    d.hang('stbd', 25.95, 0.0, 'tool_wall', w=2.0, seed=15)
    d.at(23.0, 1.75, 'stbd').put('stool', 0, 0)
    d.at(26.4, 1.80, 'stbd').put('stool', 0, 0, seat='#4a5a66')
    d.against('stbd', 28.35, 'drill_press')
    d.against('stbd', 29.95, 'shelving', w=1.7, d=0.5, load='parts', seed=74, h=2.2)
    d.put('lathe', 24.35, 3.95, 'port')
    d.hazard(23.05, 3.1, 25.65, 4.45)
    d.against('aft', 3.05, 'fabricator')
    d.against('aft', 4.65, 'shelving', w=1.5, d=0.45, load='parts', seed=77, h=2.0)
    # Somebody's own project, under the good lamp.
    t = d.at(27.85, 4.15, 'port')
    d.put('mess_table', 27.85, 4.15, 'port', w=1.5, d=0.8, top='#a98a5f')
    r.put('pendant', 27.85, 4.15, 'port', z=r.h, tint='#4f7a55', drop=0.8, r=0.22)
    d.lay(t, 0.742, [('ship_model', -0.05, 0.05, 8, dict(w=0.62)), ('tools', 0.50, -0.05, 20, dict(n=4, seed=9)), ('mug', -0.60, -0.22, 0, dict(color='#c9992e')), ('papers', -0.45, 0.18, -8, dict(n=3, seed=61))])
    d.at(27.7, 4.95, 'stbd').put('stool', 0, 0, seat='#8a3d35')
    d.against('fwd', 3.1, 'welding_cart')
    d.against('fwd', 4.05, 'gas_bottles', n=3, seed=5)
    d.against('fwd', 5.6, 'lockers', n=5, seed=47, tint='#5f6f7c')
    d.against('port', 24.2, 'cabinet', w=1.6, d=0.45, h=0.9, tint='#5f6f7c', doors=2, drawers=3)
    d.lay(d.at(24.2, 6.6, 'stbd'), 0.90, [('radio', -0.55, 0.0, 0, {}), ('urn', 0.0, 0.02, 0, dict(label='label:tea')), ('mug', 0.25, -0.05, 0, dict(color='#3f6f8f')), ('mug', 0.36, 0.06, 0, dict(color='#a8332a', full=0)), ('tin', 0.60, 0.0, 0, {})][:4])
    d.hang('port', 24.2, 1.30, 'noticeboard', w=1.2, h=0.8, seed=49)
    d.against('port', 29.1, 'sofa', w=1.8, tint='#7a5a40', seed=51, cushion_tint='#a8553a')
    d.poster('port', 29.1, 1.30, 'poster:band', w=0.48, tilt=-1)
    d.poster('port', 28.2, 1.35, 'photo:6', w=0.2, tilt=3)
    d.poster('aft', 5.75, 1.30, 'poster:strap-it', w=0.42)
    d.put('bin', 25.35, 6.45, 'stbd', tint='#5f6f7c')
    d.label('stbd', 27.45, 1.55, 'label:eyes', w=0.30)
    d.hang('port', 26.5, 2.42, 'clock')
    d.switch('port', 25.55)
    d.services(3.3, seed=63, tints=('#b3482f', '#c4c8c4'))
    r.reflect_at = [(24.4, 5.4, 1.5), (28.6, 2.8, 1.5)]
    d.night_lamps('#ffb566')
    d.check()
    return r


@room('engineering-stores')
def engineering_stores():
    """Everything the workshop will need tomorrow, if anyone can find it."""
    r = plan('engineering-stores')
    shell(r, replace(WARM, low='#77705a', high='#cfccba', rib='#8d959a'), 421, lights=[(32.6, 2.4, True, 1.3), (35.4, 2.4, True, 1.3), (32.6, 5.2, True, 1.3), (35.4, 5.2, True, 1.3)], strength=11, floor_mat='plate')
    d = Dress(r)
    d.against('stbd', 32.4, 'shelving', w=2.3, d=0.5, load='parts', seed=81, h=2.2)
    d.against('stbd', 35.4, 'shelving', w=2.3, d=0.5, load='parts', seed=82, h=2.2)
    d.against('fwd', 2.9, 'shelving', w=2.0, d=0.5, load='mixed', seed=83, h=2.2)
    d.against('aft', 2.9, 'shelving', w=2.0, d=0.5, load='parts', seed=84, h=2.2)
    d.put('shelving', 34.0, 3.35, 'port', w=2.4, d=0.5, load='boxes', seed=85, h=2.0)
    d.at(31.75, 5.0, 'aft').put('cable_reel', 0, 0, 0, 0)
    d.at(31.75, 6.1, 'aft').put('cable_reel', 0, 0, 0, 25)
    for i, (x, y) in enumerate(((36.35, 4.65), (36.4, 5.3), (35.75, 5.0))):
        d.at(x, y, 'fwd').put('drum', 0, 0, 0, 25 * i, tint=('#a8553a', '#c99a2e', '#3f6f8f')[i], label=f'box:{3 + i}')
    d.at(35.9, 6.35, 'stbd').put('carton', 0, 0, 0, 7, seed=19)
    d.hang('port', 32.2, 1.25, 'whiteboard', w=0.9, h=0.65, pic='board:2')
    d.poster('port', 35.35, 1.30, 'poster:match', w=0.42, tilt=1.5)
    d.switch('port', 33.05)
    d.services(4.5, seed=65)
    r.reflect_at = [(34.0, 4.9, 1.5), (33.0, 2.2, 1.5)]
    d.night_lamps('#ffb566')
    d.check()
    return r


@room('main-engineering')
def main_engineering():
    """The other bridge. The view is better here: it's the reactor."""
    r = plan('main-engineering')
    style = replace(WARM, low='#5a6a62', high='#c9c7b2', rib='#c08a2c', ceiling='#a5a89c')
    lights = [(x, 5.0, True, 1.5) for x in (38.9, 41.6, 45.0, 47.8)] + [(x, 2.5, True, 1.2) for x in (40.2, 43.5, 46.8)]
    shell(r, style, 431, lights=lights, strength=9.5, floor_mat='rubber', floor_tint='#8a8f88')
    d = Dress(r)
    # The wall everyone watches.
    d.hang('stbd', 43.5, 1.22, 'status_board', w=3.2, h=1.25)
    for x, pic in ((38.35, 'engines'), (40.55, 'reactor'), (46.45, 'power'), (48.65, 'pumps')):
        d.hang('stbd', x, 1.26, 'wall_screen', w=1.75, pic=pic)
    d.strip(37.6, 0.86, 49.4, 0.90, 2.50, '#ffc98a', 2.2, 2)
    for i, (x, a, b, c) in enumerate(((39.6, 'engines', 'reactor', 'temp'), (42.2, 'power', 'engines', 'pumps'), (44.8, 'reactor', 'engines', 'power'), (47.4, 'pumps', 'temp', 'air'))):
        q = d.at(x, 2.35, 'port')
        q.put('console', left=a, middle=b, right=c, body='#6f7b72', accent='#c08a2c')
        d.crew(q, pad='#7a5a35', shell='#8b938c')
        q.put('mug', 0.67, 0.04, 1.0, 0, color=('#d9a13b', '#a8332a', '#e8e4d8', '#3f6f8f')[i])
    # Where the officer of the watch stands.
    d.put('chart_table', 43.5, 4.75, 'port', w=1.8, d=0.95, pic='status')
    d.lay(d.at(43.5, 4.75, 'port'), 0.905, [('papers', -0.55, 0.10, -10, dict(n=4, seed=71)), ('tablet', 0.55, -0.12, 12, dict(pic='engines')), ('mug', 0.72, 0.28, 0, dict(color='#5a3a55'))])
    # The chief engineer's corner: a real desk, a real plant.
    d.desk('fwd', 4.6, [('monitor', 0.0, 0.12, 0, dict(pic='engines')), ('keyboard', 0.0, -0.14, 0, {}), ('desk_lamp', -0.52, 0.16, 30, dict(tint='#c99a2e')), ('books', 0.50, 0.12, 0, dict(n=6, seed=33)), ('photo', 0, 0, 0, {})][:4], w=1.5, seed=53, chair_tint='#7a5a35')
    d.hang('fwd', 4.6, 1.40, 'noticeboard', w=1.2, h=0.8, seed=55)
    d.put('plant', 37.55, 6.35, 'aft', size=1.15, seed=73, kind='tall')
    d.against('fwd', 2.6, 'bookcase', w=1.0, h=1.9, seed=57, levels=5)
    d.poster('fwd', 6.05, 1.35, 'drawing:3', w=0.26, tilt=-2)
    # Coffee, because of the night watch.
    k = d.against('port', 40.3, 'cabinet', w=2.2, d=0.5, h=0.9, tint='#5a6a62', doors=4, drawers=0)
    d.lay(k, 0.90, [('coffee_machine', -0.55, 0.02, 0, {}), ('urn', 0.12, 0.05, 0, dict(label='label:tea')), ('dishes', 0.50, 0.02, 0, dict(seed=33, n=2)), ('small_plant', 0.90, 0.05, 0, dict(seed=53))])
    d.hang('port', 40.3, 0.28, 'mug_rack', n=10, seed=21, w=1.0)
    d.against('port', 46.0, 'sofa', w=2.0, tint='#8a5a35', seed=59, cushion_tint='#4f7a7c', throw='#c9b48a')
    d.poster('port', 46.0, 1.30, 'poster:sleep', w=0.46, tilt=1)
    d.poster('port', 45.0, 1.35, 'photo:3', w=0.18, tilt=-3)
    d.poster('port', 46.95, 1.35, 'photo:9', w=0.18, tilt=4)
    d.against('port', 48.6, 'rack', seed=101, w=0.62, d=0.6)
    d.against('port', 49.3, 'rack', seed=102, w=0.62, d=0.6)
    d.hang('port', 43.5, 2.42, 'clock', r=0.18)
    d.hang('port', 42.35, 1.35, 'intercom')
    d.switch('port', 44.45)
    # The reactor's own light through the glass.
    r.lamp((r.x1 - 0.02, 3.5, 1.65), (0, 1.9, 0), (0, 0, 0.62), '#8fe0e6', 1.5, 2)
    d.services(6.35, 37.2, 49.8, seed=67, tints=('#c08a2c', '#6fa0b8'))
    r.reflect_at = [(40.0, 3.6, 1.5), (43.5, 3.7, 1.5), (47.4, 3.7, 1.5)]
    d.check()
    return r


@room('reactor')
def reactor():
    """A small sun, in a bottle, two decks high."""
    r = plan('reactor')
    style = replace(WARM, low='#5a5f58', high='#b5b29c', rib='#c08a2c', ceiling='#8f9187', light='#ffe8c8')
    lights = [(x, y, True, 1.5) for x in (51.6, 60.4) for y in (1.9, 5.7)] + [(54.0, 6.2, True, 1.5), (58.0, 6.2, True, 1.5)]
    shell(r, style, 441, lights=lights, strength=15, floor_mat='plate')
    d = Dress(r)
    X0, X1, Y0, Y1 = r.x0, r.x1, r.y0, r.y1
    d.put('reactor', 56.0, 3.3, 'port')
    for a in range(24):  # the ring nobody steps over
        t = math.radians(a * 15)
        x, y = 56 + 2.45 * math.cos(t), 3.3 + 2.45 * math.sin(t)
        if Y0 + 0.1 < y < Y1 - 0.1:
            d.deck('stripe:hazard', x, y, w=0.62, h=0.12, face=(a * 15 - 90) % 360)
    d.against('stbd', 51.6, 'heat_exchanger')
    d.against('aft', 5.55, 'heat_exchanger')
    d.against('aft', 2.9, 'manifold', seed=13)
    d.against('stbd', 60.8, 'pump', seed=15, tint='#7f9a86')
    a = d.against('port', 58.6, 'bench_console', w=2.0, seed=71, pics='reactor|temp', body='#6f7b72')
    d.crew(a, pad='#7a5a35')
    d.against('port', 53.2, 'lockers', n=5, seed=61, tint='#c99a2e')
    d.label('port', 54.75, 1.45, 'label:radiation', w=0.34)
    d.label('port', 57.3, 1.5, 'label:hot', w=0.28)
    d.poster('port', 60.2, 1.35, 'stencil:reactor', w=0.62, tape=False)
    d.switch('port', 55.05)
    # A catwalk round three sides, reached by a ladder with a chain across it.
    z, w = 3.15, 0.85
    m = Mesh()
    for x0, y0, x1, y1 in ((X0, Y1 - w, X1, Y1), (X0, Y0, X0 + w, Y1 - w), (X1 - w, Y0, X1, Y1 - w)):
        nx, ny = max(1, round((x1 - x0) / 0.85)), max(1, round((y1 - y0) / 0.85))
        for i in range(nx):
            for j in range(ny):
                a0, b0 = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                m += slab(a0 + 0.003, -(b0 + (y1 - y0) / ny) + 0.003, z - 0.035, a0 + (x1 - x0) / nx - 0.003, -b0 - 0.003, z, 0.002).mat('plate')
    for x0, y0, x1, y1 in ((X0 + w, Y1 - w - 0.03, X1 - w, Y1 - w + 0.03), (X0 + w - 0.03, Y0, X0 + w + 0.03, Y1 - w), (X1 - w - 0.03, Y0, X1 - w + 0.03, Y1 - w)):
        m += slab(x0, -y1, z - 0.20, x1, -y0, z - 0.02, 0.006).mat('paint_worn', '#c08a2c').worn(0.9)
    for i in range(9):  # brackets
        x = X0 + 0.7 + (X1 - X0 - 1.4) * i / 8
        m += slab(x - 0.03, -Y1, z - 0.18, x + 0.03, -(Y1 - w), z - 0.035, 0.005).mat('paint_worn', '#8d959a')
    r.add(m.at(0, 0, r.z0), lit='atlas', density=14)
    e = w - 0.02
    d.rail([(X0 + e, Y0 + 0.03), (X0 + e, Y1 - e), (X1 - e, Y1 - e), (X1 - e, Y0 + 0.03)], z, mat='steel', bars=2, solid=False)
    lx = X0 + e + 0.45
    s = Mesh()
    for dx in (-0.22, 0.22):
        s += pipe([(lx + dx, -(Y1 - e - 0.10), 0.0), (lx + dx, -(Y1 - e - 0.10), z + 1.0), (lx + dx, -(Y1 - e + 0.12), z + 1.0)], 0.018, 0.08, 8).mat('steel')
    for i in range(1, 11):
        s += pipe([(lx - 0.22, -(Y1 - e - 0.10), i * 0.285), (lx + 0.22, -(Y1 - e - 0.10), i * 0.285)], 0.012, 0, 7).mat('steel')
    s += pipe([(lx - 0.22, -(Y1 - e - 0.14), 1.25), (lx, -(Y1 - e - 0.18), 1.12), (lx + 0.22, -(Y1 - e - 0.14), 1.25)], 0.009, 0.1, 6).mat('paint', '#d8b02a')
    r.add(s.at(0, 0, r.z0))
    for i, x in enumerate((51.2, 57.0, 60.6)):  # strips under and over the catwalk
        d.strip(x, Y1 - 0.45, x + 1.4, Y1 - 0.41, z - 0.05, '#ffdcaa', 4.0, 2)
    d.strip(X0 + 0.14, 1.2, X0 + 0.17, 5.4, 5.0, '#7fe0e8', 3.0, 2)
    d.strip(X1 - 0.17, 1.2, X1 - 0.14, 5.4, 5.0, '#7fe0e8', 3.0, 2)
    r.reflect_at = [(52.4, 5.0, 1.6), (56.0, 6.2, 1.6), (59.6, 5.0, 1.6)]
    d.check()
    return r


@room('jump-drive')
def jump_drive():
    """Nobody aboard fully understands it. The people in here are the closest."""
    r = plan('jump-drive')
    style = replace(WARM, low='#4f5870', high='#aeb2bb', rib='#7f8798', ceiling='#8f939c', light='#e4e6ff')
    shell(r, style, 451, lights=[(63.2, 5.6, True, 1.1), (66.8, 5.6, True, 1.1), (63.0, 1.7, False, 1.1), (67.0, 1.7, False, 1.1)], strength=10, floor_mat='rubber', floor_tint='#7f8490')
    d = Dress(r)
    d.put('jump_core', 65.0, 3.05, 'port')
    for a in range(20):
        t = math.radians(a * 18)
        x, y = 65 + 1.95 * math.cos(t), 3.05 + 1.95 * math.sin(t)
        d.deck('stripe:hazard', x, y, w=0.60, h=0.11, face=(a * 18 - 90) % 360)
    a = d.against('aft', 4.6, 'bench_console', w=1.6, seed=75, pics='jump|power', body='#6a7080')
    d.crew(a, pad='#5a4f7a')
    d.against('aft', 6.2, 'rack', seed=105, w=0.62, d=0.6)
    d.against('fwd', 5.45, 'rack', seed=103, w=0.62, d=0.6)
    d.against('fwd', 6.15, 'rack', seed=104, w=0.62, d=0.6)
    d.hang('fwd', 4.15, 1.2, 'whiteboard', w=1.3, h=0.9, pic='board:3')
    d.label('port', 63.5, 1.45, 'label:handsoff', w=0.34)
    d.poster('port', 66.5, 1.35, 'poster:quiz', w=0.42, tilt=-1)
    d.at(66.9, 6.45, 'stbd').put('stool', 0, 0)
    d.at(66.95, 6.45, 'stbd').put('book_open', 0, 0, 0.62, 15, tint='#5a3a55')
    d.switch('port', 64.05)
    d.services(6.4, seed=69, tints=('#6a7080', '#8fb3c9'))
    r.reflect_at = [(65.0, 5.7, 1.5)]
    d.check()
    return r


@room('electrical')
def electrical():
    """It hums. If it stops humming, run."""
    r = plan('electrical')
    style = replace(WARM, low='#6b7078', high='#c4c6c2', rib='#8d959a', light='#f0f2ff')
    shell(r, style, 461, lights=[(49.9, 11.6, True, 1.4), (54.2, 11.6, True, 1.4), (52.0, 12.6, True, 1.2)], strength=11, floor_mat='rubber', floor_tint='#7f8482')
    d = Dress(r)
    d.against('port', 50.35, 'switchboard', seed=1)
    d.against('port', 53.65, 'switchboard', seed=5)
    d.hazard(48.75, 12.55, 55.4, 13.6)
    d.against('fwd', 11.45, 'transformer', seed=2)
    d.against('aft', 11.3, 'transformer', seed=3)
    d.hang('stbd', 49.4, 0.0, 'breakers')
    d.hang('stbd', 50.15, 0.0, 'breakers')
    d.hang('stbd', 53.6, 0.0, 'breakers')
    d.at(54.7, 10.6, 'port').put('cable_reel', 0, 0, 0, 10)
    d.at(49.6, 10.55, 'port').put('stool', 0, 0, seat='#c99a2e')
    d.label('fwd', 13.3, 1.5, 'label:danger-hv', w=0.36)
    d.label('aft', 13.2, 1.5, 'label:danger-hv', w=0.36)
    d.label('stbd', 54.4, 1.45, 'label:handsoff', w=0.32)
    d.switch('stbd', 51.05)
    d.services(11.0, seed=71, tints=('#c99a2e', '#c4c8c4'))
    r.reflect_at = [(52.0, 11.8, 1.5)]
    d.night_lamps('#ffb566')
    d.check()
    return r


@room('coolant-pumps')
def coolant_pumps():
    """Four pumps. Number three knocks. Everyone says it has always knocked."""
    r = plan('coolant-pumps')
    style = replace(WARM, low='#4f7280', high='#bfc8c4', rib='#8d9a9c', light='#f0f4f4')
    shell(r, style, 471, lights=[(57.6, 11.2, True, 1.3), (60.9, 11.2, True, 1.3), (64.2, 11.2, True, 1.3), (59.2, 13.2, True, 1.3), (62.6, 13.2, True, 1.3)], strength=10.5, floor_mat='plate')
    d = Dress(r)
    for i, x in enumerate((57.4, 59.7, 62.0, 64.3)):
        d.put('pump', x, 12.75, 'stbd', seed=20 + i, tint=('#5f8fa8', '#5f8fa8', '#c9772a', '#5f8fa8')[i])
        d.deck(f'number:{i + 1}', x - 0.55, 11.95, w=0.24, face='port')
    d.hazard(56.4, 12.25, 65.4, 13.3)
    d.against('port', 58.2, 'heat_exchanger')
    d.against('port', 60.6, 'heat_exchanger')
    d.against('aft', 12.0, 'manifold', seed=33)
    d.against('fwd', 11.7, 'manifold', seed=34)
    a = d.against('stbd', 58.3, 'bench_console', w=1.9, seed=77, pics='pumps|temp', body='#6f7f86')
    d.crew(a, pad='#4f7280')
    d.poster('stbd', 59.75, 1.40, 'label:outoforder', w=0.22, tilt=3)
    d.at(62.55, 11.75, 'port').put('bucket', 0, 0, 0, 15, mop=0)
    d.poster('stbd', 63.0, 1.25, 'paper:7', w=0.2, tilt=-3)
    d.hang('stbd', 63.9, 0.0, 'oxygen_mask', seed=9)
    d.at(65.2, 10.75, 'port').put('toolbox', 0, 0, 0, 30, seed=11, open=1)
    d.put('floor_drain', 60.9, 11.7, 'port', solid=False)
    d.switch('stbd', 60.05)
    d.services(10.8, 56.2, 65.6, seed=73, tints=('#6fa0b8', '#6fa0b8', '#8fb39a'))
    r.reflect_at = [(58.6, 11.4, 1.5), (62.8, 11.4, 1.5)]
    d.night_lamps('#ffb566')
    d.check()
    return r


@room('shaft-alley')
def shaft_alley():
    """A long low tunnel past the drive shaft. At the far end: something that isn't on the plans."""
    r = plan('shaft-alley')
    style = replace(WARM, low='#5f6257', high='#a9a894', rib='#8d8a78', light='#ffd9a0')
    shell(r, style, 481, lights=[(x, 15.25, True, 0.9) for x in (51.2, 54.8, 58.4, 62.0, 65.8)], strength=7, floor_mat='plate')
    d = Dress(r)
    for i in range(4):
        d.put('shaft_run', 52.6 + i * 4.0, 16.0, 'port')
    d.rail([(50.5, 15.62), (67.7, 15.62)], 0.0, h=0.95, mat='steel', bars=1)
    # The still, behind a curtain of cable reels.
    d.at(48.95, 15.95, 'aft').put('drum', 0, 0, 0, 10, tint='#8a4f3a', label='box:11')
    d.at(49.75, 16.0, 'aft').put('jerrycan', 0, 0, 0, 5)
    d.at(48.65, 15.1, 'aft').put('crate', 0, 0, 0, 90, label='box:6')
    d.lay(d.at(48.65, 15.1, 'aft'), 0.335, [('glass_tumbler', 0.05, 0.02, 0, dict(full=0.4)), ('glass_tumbler', -0.10, 0.05, 0, dict(full=0.0))])
    d.at(49.45, 15.15, 'aft').put('stool', 0, 0, seat='#7a5a40')
    m = cyl(0.17, 0.42, 20, 0.04).at(0, 0, 0.88).mat('brass') + pipe([(0, 0, 1.30), (0, 0, 1.48), (0.24, 0, 1.52), (0.30, 0, 1.2), (0.34, 0, 0.55), (0.42, 0, 0.30)], 0.014, 0.06, 8).mat('brass')
    r.add(m.at(48.95, -15.95, r.z0))
    d.poster('fwd', 15.35, 1.15, 'poster:arcade', w=0.36, tilt=2)
    d.r.put('string_lights', 49.6, 15.6, 'port', z=2.02, w=2.3, n=10, drop=0.10, seed=97)
    d.label('stbd', 62.3, 1.35, 'stencil:drive', w=0.5)
    d.label('stbd', 60.0, 1.35, 'label:rotating', w=0.30)
    d.label('stbd', 65.7, 1.35, 'label:hearing', w=0.26)
    d.hang('stbd', 66.6, 0.0, 'oxygen_mask', seed=11)
    for x in (53.6, 57.6, 61.6, 65.6):
        d.hang('stbd', x, 1.80, 'wall_light', tint='#ffb566', strength=1.6, power=16.0, w=0.30, group='night')
    d.services(14.98, 50.6, 67.6, seed=79, drop=0.10, tints=('#c99a2e', '#6fa0b8'))
    r.reflect_at = [(52.0, 15.2, 1.4), (58.0, 15.2, 1.4), (64.0, 15.2, 1.4)]
    d.check()
    return r


@room('drive-room')
def drive_room():
    """Three main drives across the whole stern, and the only football pitch on the ship."""
    r = plan('drive-room')
    style = replace(WARM, low='#5a5f58', high='#bdb9a0', rib='#c08a2c', light='#ffe9c9')
    lights = [(x, y, True, 1.6) for x in (70.2, 74.2, 78.2) for y in (1.6, 5.8, 11.2, 15.4)] + [(70.4, 8.5, True, 1.5)]
    shell(r, style, 491, lights=lights, strength=15, floor_mat='plate')
    d = Dress(r)
    for i, y in enumerate((3.1, 8.5, 13.9)):
        d.put('main_drive', 77.15, y, 'port')
        d.hazard(73.2, y - 1.55, 80.7, y + 1.55)
        d.deck(f'number:{i + 1}', 72.6, y, w=0.42, face='fwd')
    d.deck('stencil:drive', 71.3, 9.75, w=1.5, face='fwd')
    a = d.against('fwd', 5.2, 'bench_console', w=2.6, seed=81, pics='engines|temp|power', body='#6f7b72')
    d.crew(a, dx=-0.5, pad='#7a5a35')
    d.hang('fwd', 5.2, 1.72, 'wall_screen', w=1.5, pic='engines', ratio=0.45)
    d.against('fwd', 2.25, 'switchboard', seed=9)
    d.against('fwd', 11.3, 'workbench', w=2.2, seed=29)
    d.hang('fwd', 11.3, 0.0, 'tool_wall', w=2.0, seed=19)
    d.against('stbd', 70.7, 'compressor')
    d.against('stbd', 72.2, 'gas_bottles', n=4, seed=7)
    d.at(72.1, 5.8, 200).put('tool_cart', 0, 0, seed=8)
    # Two goalposts painted on the wall, the ball, and the score.
    g = Mesh()
    for y0, z0, y1, z1 in ((13.0, 0, 13.07, 1.9), (15.5, 0, 15.57, 1.9), (13.0, 1.83, 15.57, 1.9)):
        g += slab(-y1, -0.003, z0, -y0, 0.0, z1, 0).mat('paint', '#e8e4d8').worn(1)
    r.wall(g.at(r.y1 + 0.0, 0.012, 0).at(0, 0, 0), r.x0, r.y1, 'aft')
    d.at(71.0, 13.9, 'fwd').put('football', 0, 0)
    d.hang('port', 70.3, 1.25, 'whiteboard', w=1.2, h=0.8, pic='board:1')
    d.against('port', 72.4, 'bench', w=1.7, pad='#8a5a35')
    d.poster('port', 72.4, 1.30, 'poster:match', w=0.46, tilt=-1)
    d.against('port', 69.0, 'lockers', n=3, seed=63, tint='#5a5f58')
    r.put('crane_hook', 75.0, 5.8, 'aft', z=r.h, w=5.0, drop=0.9)
    d.hang('fwd', 9.75, 0.0, 'intercom')
    d.hang('fwd', 8.5, 2.55, 'clock', r=0.2)
    d.poster('fwd', 7.2, 1.35, 'label:hearing', w=0.34)
    d.switch('fwd', 7.55)
    d.services(6.9, 68.4, 80.6, seed=83, tints=('#c99a2e', '#b3482f', '#6fa0b8'))
    d.services(10.1, 68.4, 80.6, seed=84, tints=('#6fa0b8', '#c4c8c4'))
    r.reflect_at = [(70.8, 3.6, 1.6), (71.0, 8.5, 1.6), (70.8, 13.4, 1.6), (76.6, 5.8, 1.6), (76.6, 11.2, 1.6)]
    d.check()
    return r

