"""What the service issues, stows and pins up: foot lockers, field kit, stretchers and shoring, clear
plotting boards, the lookout's glasses, the wall of photographs; and the plates and paint that say
where aboard you are."""
import math

import numpy as np

from kit.graphics import decal
from kit.mesh import Mesh, bar, box, cushion, cyl, extrude, lathe, pipe, rrect, sheet, slab, sweep, torus
from kit.parts import CLOTHES, OLIVE, coil, folded, front, grid, led, loft, oval, rivets, rng, stack, upright_handle, valve, wire, wobble
from kit.scene import lamp, prop

STEEL = '#5d6666'


# ---- Where am I ----------------------------------------------------------------------------------


@prop('stencil', solid=None)
def stencil(pic='stencil:cns', w=0.0, tint='#ffffff'):
    """Paint on something that isn't a wall: a frame, a locker, a tank."""
    return decal(pic, w=w or None, tint=tint)


@prop('blade', solid=None)
def blade(place='bridge', w=0.42, wall=-1):
    """A steel plate standing out from the wall beside a door, lettered on both sides, to be read from
    far down the passage. Its bottom is at Z = 0; the wall is at X = 0, at its left (-1) or right (1)."""
    h = w * 220 / 340
    a, b = 0.03, 0.05 + w
    m = slab(a, -0.005, 0, b, 0.005, h + 0.02, 0.002).mat('paint_worn', '#24282a')
    m += slab(0, -0.030, -0.02, 0.008, 0.030, h + 0.04, 0.002).mat('steel_dark')
    for z in (0.03, h - 0.03):
        m += slab(0.002, -0.004, z, a + 0.05, 0.010, z + 0.022, 0.002).mat('steel')
    m += rivets([(z, 0) for z in (0.0, h + 0.02)], 0.007, 0.004, '#9a9d9c', 'steel').rx(-90).ry(-90).rz(-90).at(0.008, 0, 0)
    # A bent rod stays it from above.
    m += pipe([(0.004, 0, h + 0.10), (w * 0.62, 0, h + 0.015)], 0.005, 0, 6).mat('steel_dark')
    q = Mesh()
    for turn in (0, 180):
        q += decal(f'blade:{place}', w=w).at(0, -0.0075, 0.01).rz(turn)
    if wall > 0:
        m = m.mirror('x')
    return m + q.at(-wall * (a + b) / 2, 0, 0)


@prop('readiness', solid=None)
def readiness(state=2):
    """The box that tells everyone how ready the ship is: three windows, one of them lit."""
    w, h = 0.40, 0.30
    m = box(w, 0.09, h, 0.010).at(0, -0.045, 0).mat('paint_worn', '#3a4145').worn(0.8)
    m += pipe([(0, -0.045, h), (0, -0.045, h + 0.30)], 0.012, 0, 7).mat('steel_dark')
    for i, c in enumerate(('#ff5a3c', '#ffc46a', '#9be0a8')):
        z = h - 0.095 - 0.088 * i
        m += slab(-w / 2 + 0.03, -0.098, z, w / 2 - 0.03, -0.088, z + 0.070, 0.003).mat('steel_dark')
        on = i + 1 == int(state)
        m += slab(-w / 2 + 0.038, -0.1005, z + 0.007, w / 2 - 0.038, -0.096, z + 0.063, 0).glow(c, 1.5 if on else 0.05, 'always')
        m += decal(f'stencil:state-{i + 1}', w=0.27).at(0, -0.1022, z + 0.017)
    return m


@prop('photo_wall', solid=None, spots=[{'x': 0.0, 'y': -0.75, 'z': None, 'turn': 180, 'pose': 'stand'}])
def photo_wall(w=1.8, h=1.2, seed=1, gaps=0.08):
    """The faces of everyone who is not here: photographs, notes and names taped to bare steel, edge to
    edge. It began with one."""
    g = rng(seed)
    m = Mesh()
    z = 0.0
    row = 0
    while z < h - 0.10:
        x = -w / 2 + g.uniform(0, 0.05)
        while x < w / 2 - 0.10:
            k = g.random()
            if k < 0.64:
                pic, pw, ph = f'photo:{int(g.integers(17, 41))}', 0.110, 0.150
            elif k < 0.84:
                pic, pw, ph = f'photo:{int(g.integers(1, 17))}', 0.150, 0.110
            elif k < 0.93:
                pic, pw, ph = f'name:{int(g.integers(1, 25))}', 0.17, 0.05
            elif k < 0.965:
                pic, pw, ph = f'paper:{int(g.integers(17, 25))}', 0.105, 0.150
            else:
                pic, pw, ph = f'drawing:{int(g.integers(1, 4))}', 0.17, 0.121
            q = decal(pic, w=pw, tint=['#ffffff', '#e8e2d4', '#d9d6cc'][int(g.integers(3))])
            if len(q.p) and g.random() > gaps and x + pw < w / 2 + 0.03:
                ph = float(np.ptp(q.p[:, 2]))
                # Each on its own depth, so that corners which overlap don't fight.
                y = -0.0025 - 0.0035 * ((row * 2 + int(x * 20)) % 3)
                m += q.at(0, 0, -ph / 2).ry(g.uniform(-6, 6)).at(x + pw / 2, y, z + 0.075 + g.uniform(-0.012, 0.012))
                if g.random() < 0.5:
                    m += slab(-0.016, -0.001, 0, 0.016, 0.001, 0.018, 0).ry(g.uniform(-20, 20)).at(x + pw / 2, y - 0.0012, z + 0.070 + ph / 2).mat('paper', '#cfc6a4')
            x += pw + g.uniform(-0.004, 0.016)
        z += 0.158
        row += 1
    return m


# ---- Stowage -------------------------------------------------------------------------------------


@prop('foot_locker', solid='box')
def foot_locker(tint=OLIVE, seed=1, w=0.80, open=0):
    """A steel trunk for everything one person owns."""
    g = rng(seed)
    d, h, k = 0.40, 0.36, 0.25
    m = slab(-w / 2, -d / 2, 0.012, w / 2, d / 2, k, 0.006).mat('paint_worn', tint).worn(0.9)
    lid = slab(-w / 2 - 0.004, -d - 0.004, 0, w / 2 + 0.004, 0.004, h - k, 0.008).mat('paint_worn', tint).worn(0.9)
    for x in (-w / 2 + 0.03, 0, w / 2 - 0.03):
        lid += slab(x - 0.016, -d - 0.007, 0.002, x + 0.016, 0.006, h - k + 0.003, 0.002).mat('steel_dark')
        m += slab(x - 0.016, -d / 2 - 0.003, 0.014, x + 0.016, d / 2 + 0.003, k - 0.006, 0.002).mat('steel_dark')
    lid += decal(f'name:{int(g.integers(1, 25))}', w=0.20).at(-w * 0.24, -d - 0.0062, 0.035)
    m += lid.rx(-62 if open else 0).at(0, d / 2, k)
    for s in (-1, 1):  # corners, handles and the two catches
        for t in (-1, 1):
            m += slab(s * w / 2 - 0.02, t * d / 2 - 0.02, 0, s * w / 2 + 0.02, t * d / 2 + 0.02, 0.035, 0.004).at(-s * 0.014, -t * 0.014, 0).mat('steel')
        m += pipe([(s * (w / 2 + 0.002), -0.06, 0.17), (s * (w / 2 + 0.022), -0.06, 0.13), (s * (w / 2 + 0.022), 0.06, 0.13), (s * (w / 2 + 0.002), 0.06, 0.17)], 0.005, 0.01, 6).mat('steel')
        m += slab(s * w * 0.25 - 0.02, -d / 2 - 0.014, k - 0.055, s * w * 0.25 + 0.02, -d / 2 - 0.004, k + 0.030, 0.003).mat('steel')
    if open:
        m += slab(-w / 2 + 0.014, -d / 2 + 0.014, k - 0.01, w / 2 - 0.014, d / 2 - 0.014, k + 0.001, 0).mat('steel_dark')
        m += folded(0.34, 0.30, 2, seed, CLOTHES, each=0.03).at(-w * 0.22, 0, k - 0.004) + folded(0.30, 0.28, 2, seed + 1, '#5b5b52', 'wool', 0.035).at(w * 0.20, 0, k - 0.006)
    m += slab(-0.02, -d / 2 - 0.022, k - 0.085, 0.02, -d / 2 - 0.004, k - 0.035, 0.005).mat('brass')
    return m


@prop('repair_locker', solid='box')
def repair_locker(n=1, w=1.25, h=1.95, tint=STEEL):
    """A damage control locker: axes, plugs, wedges and lamps behind two dogged doors."""
    d = 0.46
    m = slab(-w / 2, -d / 2 + 0.02, 0.06, w / 2, d / 2, h, 0.008).mat('paint_worn', tint).worn(0.8)
    m += slab(-w / 2 + 0.02, -d / 2 + 0.05, 0, w / 2 - 0.02, d / 2, 0.06, 0).mat('steel_dark')
    for s in (-1, 1):
        f = front(w / 2 - 0.012, h - 0.30, tint, 'paint_worn', 0.022, None, 0.006, n=s + 3 + n)
        m += f.at(-w / 2 + 0.006 if s < 0 else 0.006, -d / 2 + 0.02, 0.08)
        x = s * 0.075
        for z in (0.45, 1.30):  # dogs
            m += cyl(0.020, 0.024, 12, 0.004).rx(90).at(x, -d / 2 - 0.002, z).mat('steel')
            m += bar([(x, -d / 2 - 0.032, z), (x - s * 0.13, -d / 2 - 0.032, z - 0.03)], 0.022, 0.010).mat('steel')
        for z in (0.30, 0.90, 1.50):
            m += cyl(0.011, 0.09, 8, 0.002).at(s * (w / 2 - 0.008), -d / 2 - 0.006, z).mat('steel_dark')
        for i in range(4):  # louvres low down
            m += slab(s * w / 4 - 0.14, -d / 2 - 0.010, 0.17 + 0.035 * i, s * w / 4 + 0.14, -d / 2 + 0.002, 0.178 + 0.035 * i, 0.002).rx(0).mat('steel_dark')
    m += slab(-w / 2 + 0.006, -d / 2 - 0.002, h - 0.20, w / 2 - 0.006, -d / 2 + 0.02, h - 0.015, 0.004).mat('paint_worn', '#3d4446')
    m += decal(f'stencil:repair-{int(n)}', w=w * 0.82).at(0, -d / 2 - 0.0035, h - 0.158)
    # On top: a canvas bundle and a coil of line.
    m += wobble(loft([np.stack([np.full(14, x), q[:, 0], h + 0.085 + q[:, 1]], 1) for x, q in ((x, oval(0.12 * k, 0.085 * k, 14, 2.4)) for x, k in ((-w * 0.42, 0.75), (-w * 0.38, 1), (-w * 0.05, 1), (0.0, 0.8)))], True, 70), 5, 0.006, 9).mat('canvas', '#6a6450')
    m += coil(0.13, 0.010, 5, '#a3926a', 'canvas', 3).at(w * 0.27, 0, h)
    return m


@prop('litter', solid=None)
def litter(seed=1):
    """A wire stretcher lashed flat to the bulkhead, its hollow outwards. Put it at z = 1.0 or so."""
    L, w, d = 2.02, 0.56, 0.19
    rim = [(x, -d, z + w / 2) for x, z in rrect(L, w, 0.20, 6)]
    m = pipe([*rim, rim[0]], 0.0125, 0, 7, False).mat('steel')
    a, b = -L / 2 + 0.20, L / 2 - 0.20
    for x in np.linspace(a, b, 6):
        m += pipe([(x, -d, 0.0), (x, -0.045, 0.06), (x, -0.028, w / 2), (x, -0.045, w - 0.06), (x, -d, w)], 0.007, 0.05, 6).mat('steel')
    for s in (-1, 1):
        m += pipe([(s * L / 2, -d, w / 2), (s * (L / 2 - 0.07), -0.05, w / 2), (s * (L / 2 - 0.22), -0.028, w / 2)], 0.007, 0.05, 6).mat('steel')
    for z in np.linspace(0.03, w - 0.03, 13):
        y = -0.030 - 0.10 * abs(2 * z / w - 1) ** 5
        # The ends are round, so the outer wires are shorter.
        e = min(z, w - z)
        e = 0.13 - 0.20 + math.sqrt(max(0.0, 0.04 - (0.20 - e) ** 2)) if e < 0.20 else 0.13
        m += wire([(a - e, y - 0.02, z), (a + 0.05, y, z), (b - 0.05, y, z), (b + e, y - 0.02, z)], 0.0018)
    for x in np.linspace(a - 0.02, b + 0.02, 23):
        m += wire([(x, -0.095, 0.022), (x, -0.036, 0.075), (x, -0.026, w / 2), (x, -0.036, w - 0.075), (x, -0.095, w - 0.022)], 0.0016)
    for x in (-0.55, 0.02, 0.58):  # straps, buckled across
        m += grid(lambda u, v, x=x: (x + (u - 0.5) * 0.05, -d - 0.013 - 0.010 * np.sin(v * math.pi), v * w), 2, 8, thick=0.003).mat('canvas', '#5d5a44')
        m += slab(x - 0.032, -d - 0.030, w * 0.42, x + 0.032, -d - 0.018, w * 0.42 + 0.05, 0.004).mat('steel_dark')
    for x in (-0.72, 0.72):  # hooks on the wall
        for z in (-0.028, w + 0.004):
            m += slab(x - 0.02, -d - 0.02, z, x + 0.02, 0, z + 0.022, 0.003).mat('steel_dark')
    return m


@prop('shoring', solid=None)
def shoring(n=6, L=2.1, seed=1):
    """Timbers to hold up what is trying to come in, on brackets. Put it at z = 0.35 or so."""
    g = rng(seed)
    m = Mesh()
    rows = int(math.ceil(n / 2))
    for i in range(int(n)):
        r, c = divmod(i, 2)
        l = L * g.uniform(0.86, 1.0)
        q = slab(-l / 2, -0.045, 0, l / 2, 0.045, 0.09, 0.005).uvs(shift=(g.uniform(0, 2), g.uniform(0, 2)))
        m += q.mat('wood', ['#75705f', '#807a69', '#696354'][int(g.integers(3))]).at((L - l) / 2 * (1 if i % 3 else -1), -0.062 - 0.098 * c, 0.03 + 0.10 * r)
        for s in (-1, 1):
            m += slab(-0.0025, -0.046, -0.001, 0.0025, 0.046, 0.091, 0).at((L - l) / 2 * (1 if i % 3 else -1) + s * l / 2, -0.062 - 0.098 * c, 0.03 + 0.10 * r).mat('paint_worn', '#8a7a3a')
    h = 0.10 * rows + 0.06
    for x in (-L * 0.32, L * 0.32):
        m += slab(x - 0.025, -0.012, -0.02, x + 0.025, 0, h, 0.002).mat('steel_dark')
        m += slab(x - 0.025, -0.225, 0.012, x + 0.025, 0, 0.026, 0.002).mat('steel_dark')
        m += slab(x - 0.025, -0.225, 0.012, x + 0.025, -0.213, h, 0.002).mat('steel_dark')
    return m


@prop('uprights', solid='box')
def uprights(n=5, seed=1, kind='timber'):
    """A rack against the wall for what is too long to lie anywhere: timbers and screw shores to prop up
    a bulkhead with ('timber'), or lengths of pipe and bar ('pipe'). `n`: how many timbers, or pipes."""
    g = rng(seed)
    n = int(n)
    m, x = Mesh(), 0.03
    if kind == 'timber':
        for _ in range(n):
            l = g.uniform(1.62, 1.92)
            q = slab(0, -0.045, -0.045, l, 0.045, 0.045, 0.005).uvs(shift=(g.uniform(0, 2), g.uniform(0, 2))).mat('wood', ['#75705f', '#807a69', '#696354'][int(g.integers(3))])
            q += slab(l - 0.10, -0.0462, -0.0462, l + 0.0012, 0.0462, 0.0462, 0.005).mat('paint_worn', '#8a7a3a').worn(1.0)
            m += q.ry(-90).ry(g.uniform(-0.5, 0.5)).at(x + 0.047, -0.075 - g.uniform(0, 0.012), 0.03)
            x += 0.103
        for _ in range(2):  # screw shores: a tube in a tube, a plate at either end
            x += 0.012
            a, b = g.uniform(1.05, 1.2), g.uniform(1.45, 1.7)
            q = cyl(0.032, a, 14).mat('paint_worn', '#5c625f').worn(1.0) + cyl(0.024, b, 12).mat('steel') + cyl(0.045, 0.06, 14, 0.006).at(0, 0, a - 0.02).mat('steel_dark')
            q += slab(-0.055, -0.055, 0, 0.055, 0.055, 0.010, 0.002).mat('steel_dark') + slab(-0.055, -0.055, b, 0.055, 0.055, b + 0.010, 0.002).mat('steel_dark')
            q += cyl(0.006, 0.16, 6).ry(90).at(-0.08, 0, a + 0.01).mat('steel')
            m += q.rz(g.uniform(-8, 8)).at(x + 0.058, -0.085, 0.03)
            x += 0.118
    else:
        for _ in range(n):
            r, l = g.uniform(0.011, 0.032), g.uniform(1.45, 1.95)
            if g.random() < 0.3:  # angle bar
                q = slab(-r, -r, 0, r, -r + 0.005, l, 0.001) + slab(-r, -r, 0, -r + 0.005, r, l, 0.001)
                q = q.mat('paint_worn', '#4f5350').worn(0.8)
            else:
                q = lathe([(r - 0.003, 0), (r, 0), (r, l), (r - 0.003, l), (r - 0.003, l - 0.05)], 12, 40)
                q = q.mat(['steel', 'steel_dark', 'paint_worn'][int(g.integers(3))], ['#8a8f8c', '#5c625f', '#70828f'][int(g.integers(3))])
            m += q.ry(g.uniform(-0.8, 0.8)).at(x + r + 0.004, -0.075 + g.uniform(-0.03, 0.03), 0.03)
            x += 2 * r + 0.010
    w = x + 0.03
    # A tray with a lip to stand in, and two bars across to hold them.
    m += slab(0, -0.165, 0, w, 0, 0.028, 0.003).mat('paint_worn', '#4a4f4d').worn(1.0) + slab(0, -0.170, 0, w, -0.160, 0.085, 0.003).mat('paint_worn', '#4a4f4d').worn(1.0)
    for z in (0.52, 1.30):
        m += bar([(0.008, 0, z), (0.008, -0.158, z), (w - 0.008, -0.158, z), (w - 0.008, 0, z)], 0.038, 0.005, 0.02).mat('steel_dark')
    return m.at(-w / 2, 0, 0)


@prop('field_kit', solid=None)
def field_kit(n=3, seed=1, tint='#545643|#5a5c47', pack=1):
    """Fighting kit on hooks: helmet above, vest with its pouches below. Put it at z = 1.55."""
    from props.clutter import helmet

    g = rng(seed)
    n = int(n)
    pitch = 0.52
    m = slab(-n * pitch / 2, -0.022, -0.05, n * pitch / 2, 0, 0.03, 0.004).mat('steel').worn(0.6)
    cs = tint.split('|')
    for i in range(n):
        x = (i - (n - 1) / 2) * pitch
        c = cs[i % len(cs)]
        m += pipe([(x, -0.02, 0.0), (x, -0.16, 0.0), (x, -0.17, 0.05)], 0.008, 0.02, 6).mat('steel')
        if g.random() < 0.9:
            m += helmet(c, 0).rx(16).at(x, -0.165, 0.035)
        # The vest: front and back plates, joined at the shoulders and hanging from the hook.
        for y, t in ((-0.175, 1), (-0.045, 0)):
            q = stack([(-0.56, 0.170, 0.030), (-0.50, 0.185, 0.040), (-0.34, 0.192, 0.045), (-0.20, 0.172, 0.043), (-0.13, 0.125, 0.034), (-0.10, 0.110, 0.022)], 20, True, 65)
            m += wobble(q, i * 7 + t + int(seed), 0.006, 8).at(x, y, 0).mat('canvas', c)
        for s in (-1, 1):
            m += slab(x + s * 0.085 - 0.032, -0.205, -0.125, x + s * 0.085 + 0.032, -0.015, -0.055, 0.016, 2).mat('canvas', c)
        for k in range(3):  # pouches, and whatever is clipped above them
            m += box(0.092, 0.052, 0.125, 0.012).at(x + (k - 1) * 0.105, -0.235, -0.515).mat('canvas', c)
            m += box(0.096, 0.056, 0.040, 0.010).at(x + (k - 1) * 0.105, -0.236, -0.425).mat('canvas', c)
        m += box(0.085, 0.038, 0.085, 0.010).at(x - 0.075, -0.232, -0.320).mat('canvas', c)
        m += box(0.042, 0.030, 0.115, 0.008).at(x + 0.085, -0.232, -0.325).mat('plastic', '#1f2223') + cyl(0.004, 0.10, 6, 0).at(x + 0.097, -0.232, -0.210).mat('rubber_flat')
        if pack and g.random() < 0.7:
            q = loft([np.stack([a[:, 0], a[:, 1], np.full(16, z)], 1) for z, a in ((z, oval(rx, ry, 16, 3)) for z, rx, ry in ((-1.10, 0.13, 0.075), (-1.06, 0.150, 0.095), (-0.80, 0.150, 0.095), (-0.70, 0.120, 0.075), (-0.67, 0.05, 0.04)))], True, 60)
            m += wobble(q, i + 31 + int(seed), 0.008, 8).at(x + g.uniform(-0.03, 0.03), -0.115, 0).mat('canvas', c)
            m += slab(x - 0.075, -0.235, -1.03, x + 0.075, -0.19, -0.87, 0.012).mat('canvas', c)
    return m


# ---- For looking and for plotting ----------------------------------------------------------------


@prop('plot_board', solid=[[-0.74, -0.24, 0, 0.74, 0.24, 1.95]], spots=[{'x': -0.25, 'y': -0.66, 'turn': 180, 'pose': 'stand', 'item': 'pen'}, {'x': 0.35, 'y': 0.66, 'turn': 0, 'pose': 'stand', 'item': 'pen'}])
def plot_board(pic='plot:range', w=1.36, light='#cfe8dc', back=1):
    """A clear plate in a steel frame, written on from both sides and lit along its foot. `back=0`: it
    stands too close to something for anybody to get behind it."""
    h = w * 800 / 1300
    z0, t = 1.92 - h, 0.045
    m = Mesh()
    for s in (-1, 1):
        x = s * (w / 2 + t / 2)
        m += slab(x - t / 2, -t / 2, 0.075, x + t / 2, t / 2, 1.92 + t, 0.005).mat('paint_worn', '#3d4447').worn(0.8)
        m += slab(x - t / 2, -0.24, 0.055, x + t / 2, 0.24, 0.095, 0.005).mat('paint_worn', '#3d4447').worn(0.8)
        for y in (-0.21, 0.21):
            m += cyl(0.030, 0.026, 12, 0.004).ry(90).at(x - 0.013, y, 0.030).mat('rubber_flat')
    for z in (z0 - t, 1.92):
        m += slab(-w / 2, -t / 2, z, w / 2, t / 2, z + t, 0.004).mat('paint_worn', '#3d4447').worn(0.8)
    m += slab(-w / 2, -0.10, z0 - t - 0.012, w / 2, 0.10, z0 - t, 0.002).mat('steel_dark')
    q = decal(pic, w=w, lit=0.42)
    m += q.copy().at(0, -0.0060, z0)
    rear = q.copy().at(0, 0.0060, z0)
    rear.t, rear.n = rear.t[:, ::-1], -rear.n
    m += rear
    pane = sheet(w, h).at(0, -0.0035, z0).mat('glass', '#a9bcb6')
    m += pane
    m += slab(-w / 2 + 0.01, -0.012, z0 - 0.002, w / 2 - 0.01, 0.012, z0 + 0.006, 0).glow(light, 2.4, 'always')
    # Grease pencils, a rag, and tape on the shelf.
    for i, c in enumerate(('#c9a84a', '#cfccbd', '#a8503a', '#cfccbd')):
        m += cyl(0.0055, 0.13, 8, 0.001).ry(90).rz(8 * (i - 1.5)).at(-w * 0.3 + 0.16 * i, -0.062 - 0.008 * (i % 2), z0 - t + 0.006).mat('plastic', c)
    m += grid(lambda u, v: (w * 0.28 + (u - 0.5) * 0.20, -0.085 + 0.02 * np.sin(u * 7), z0 - t + 0.004 - 0.13 * v), 10, 5).mat('cloth', '#8d8a7c')
    spots = [{'x': -0.25, 'y': -0.66, 'turn': 180, 'pose': 'stand', 'item': 'pen'}, {'x': 0.35, 'y': 0.66, 'turn': 0, 'pose': 'stand', 'item': 'pen'}]
    return m, {'spots': spots[: 1 + bool(back)], 'lamps': [lamp((0, s * 0.02, z0 + 0.03), (w / 2 - 0.05, 0, 0), (0, 0.012, 0), light, 4.0, 2, way='up') for s in (-1, 1)]}


@prop('big_eyes', solid=[[-0.26, -0.26, 0, 0.26, 0.26, 1.5]], spots=[{'x': 0.0, 'y': 0.62, 'turn': 0, 'pose': 'stand'}])
def big_eyes(tilt=4.0, tint='#4a5356'):
    """The lookout's glasses: big binoculars in a yoke on a post. They look out along -Y."""
    m = lathe([(0, 0), (0.19, 0), (0.19, 0.014), (0.075, 0.030), (0.062, 0.05), (0.055, 0.98), (0.075, 1.00), (0.075, 1.05), (0, 1.05)], 22, 40).mat('paint_worn', tint).worn(0.9)
    for i in range(6):
        a = math.radians(60 * i + 15)
        m += cyl(0.012, 0.012, 6, 0.002).at(0.155 * math.cos(a), 0.155 * math.sin(a), 0.014).mat('steel')
    m += cyl(0.095, 0.022, 22, 0.004).at(0, 0, 1.05).mat('steel')
    m += valve(0.045, 3, '#23282a', 0.05).rz(90).at(0.070, 0, 0.92)
    for s in (-1, 1):  # yoke
        m += bar([(s * 0.03, 0, 1.075), (s * 0.19, 0, 1.09), (s * 0.19, 0, 1.28)], 0.045, 0.014, 0.03).mat('paint_worn', tint).worn(0.9)
        m += cyl(0.028, 0.030, 14, 0.004).ry(90).at(s * 0.19 - 0.015 + s * 0.012, 0, 1.27).mat('steel_dark')
    q = Mesh()
    for s in (-1, 1):
        tube = lathe([(0, -0.24), (0.026, -0.24), (0.030, -0.20), (0.030, -0.16), (0.046, -0.13), (0.050, 0.02), (0.052, 0.10), (0.075, 0.26), (0.080, 0.28), (0.080, 0.40), (0.074, 0.40), (0.072, 0.36), (0, 0.36)], 22, 38)
        q += tube.mat('paint_worn', '#3d4446').rx(90).at(s * 0.092, 0, 0)
        q += lathe([(0, 0), (0.072, 0), (0.0, 0.010)], 22).rx(90).at(s * 0.092, -0.352, 0).mat('screen', '#1a2430')
        q += lathe([(0.024, 0), (0.037, 0.004), (0.039, 0.030), (0.030, 0.034)], 16).rx(-90).at(s * 0.092, 0.225, 0).mat('rubber_flat')
        q += torus(0.066, 0.004, 20, 5).rx(90).at(s * 0.092, -0.20, 0).mat('steel')
    q += slab(-0.165, -0.07, -0.020, 0.165, 0.05, 0.020, 0.008).mat('paint_worn', '#3d4446')
    q += slab(-0.02, -0.30, 0.052, 0.02, 0.06, 0.062, 0.002).mat('steel_dark')
    for s in (-1, 1):  # hand grips
        q += pipe([(s * 0.12, 0.16, -0.03), (s * 0.20, 0.17, -0.07), (s * 0.21, 0.17, -0.17)], 0.014, 0.03, 8).mat('rubber_flat')
    return m + q.rx(-tilt).at(0, 0, 1.275)


# ---- On the bulkheads ----------------------------------------------------------------------------


@prop('horn', solid=None)
def horn(tint='#8b918f', seed=1):
    """A loudspeaker of the ship's address system. Put it at z = 2.1 or so."""
    m = slab(-0.055, -0.014, -0.06, 0.055, 0, 0.06, 0.004).mat('steel_dark')
    m += bar([(0, -0.01, 0), (0, -0.09, 0.0)], 0.03, 0.012).mat('steel_dark')
    q = lathe([(0, 0), (0.040, 0), (0.044, 0.05), (0.030, 0.07), (0.034, 0.12), (0.055, 0.17), (0.100, 0.215), (0.104, 0.215), (0.104, 0.206), (0.098, 0.206), (0.05, 0.165), (0.0, 0.10)], 22, 45).mat('paint_worn', tint).worn(0.6)
    m += q.rx(90 + 14).at(0, -0.055, 0.01)
    m += pipe([(0.0, -0.05, 0.05), (0.05, -0.03, 0.12), (0.05, -0.012, 0.42)], 0.006, 0.05, 6).mat('rubber_flat')
    return m


@prop('ship_bell', solid=None)
def ship_bell(R=0.13):
    """The ship's bell on its bracket, the one thing aboard that is always polished. Put it at z = 1.45."""
    m = slab(-0.06, -0.016, 0.02, 0.06, 0, 0.42, 0.004).mat('steel_dark')
    m += pipe([(0, -0.01, 0.38), (0, -R - 0.075, 0.38), (0, -R - 0.075, 0.33)], 0.013, 0.05, 8).mat('steel_dark')
    m += pipe([(0, -0.01, 0.16), (0, -R * 0.6, 0.37)], 0.008, 0, 6).mat('steel_dark')
    b = lathe([(0.0, 0.225), (0.045, 0.222), (0.066, 0.205), (0.078, 0.16), (0.088, 0.10), (0.104, 0.045), (R, 0.0), (R + 0.002, -0.008), (R - 0.008, -0.010), (0.090, 0.06), (0.0, 0.18)][::-1], 30, 40).mat('brass')
    m += b.at(0, -R - 0.075, 0.085) + torus(0.020, 0.006, 14, 6).rx(90).at(0, -R - 0.075, 0.325).mat('brass')
    # The clapper's rope, worked by somebody with time on their hands.
    x, y = 0, -R - 0.075
    m += cyl(0.017, 0.05, 10, 0.006).at(x, y, 0.055).mat('steel_dark')
    m += pipe([(x, y, 0.06), (x, y, -0.02), (x + 0.004, y, -0.20)], 0.010, 0.02, 8).mat('canvas', '#c4b894')
    for z in (-0.04, -0.09, -0.14, -0.19):
        m += torus(0.012, 0.007, 10, 5).at(x + 0.002, y, z).mat('canvas', '#8a8064')
    m += lathe([(0, -0.045), (0.016, -0.035), (0.020, -0.010), (0.012, 0.006), (0, 0.008)], 10, 60).at(x + 0.004, y, -0.21).mat('canvas', '#c4b894')
    return m


@prop('scuttlebutt', solid='box', spots=[{'x': 0.0, 'y': -0.60, 'turn': 180, 'pose': 'stand'}])
def scuttlebutt(tint=STEEL):
    """A drinking fountain, and so the place where every rumour starts."""
    w, d, h = 0.42, 0.34, 0.92
    m = slab(-w / 2, -d, 0.05, w / 2, 0, h - 0.10, 0.008).mat('paint_worn', tint).worn(0.8)
    m += slab(-w / 2 + 0.02, -d + 0.03, 0, w / 2 - 0.02, 0, 0.05, 0).mat('steel_dark')
    m += slab(-w / 2 - 0.006, -d - 0.02, h - 0.10, w / 2 + 0.006, 0, h - 0.055, 0.010).mat('steel')
    m += extrude(rrect(w + 0.012, d + 0.02, 0.03, 3), 0.055, 0.006, [rrect(w - 0.05, d - 0.05, 0.05, 4)]).at(0, -d / 2 - 0.01, h - 0.055).mat('steel')
    m += slab(-w / 2 - 0.006, -0.03, h - 0.02, w / 2 + 0.006, 0, h + 0.16, 0.008).mat('steel')
    m += pipe([(0.09, -0.10, h - 0.055), (0.09, -0.10, h + 0.035), (0.07, -0.12, h + 0.05)], 0.010, 0.015, 8).mat('steel')
    m += cyl(0.020, 0.024, 14, 0.004).rx(90).at(-0.10, -d - 0.02, h - 0.078).mat('steel_dark')
    for i in range(5):
        m += slab(-0.12, -d - 0.004, 0.14 + 0.03 * i, 0.12, -d + 0.004, 0.147 + 0.03 * i, 0.001).mat('steel_dark')
    m += decal('pipe:potable', w=0.20).at(0, -d - 0.0015, 0.60)
    m += pipe([(-w / 2 + 0.06, -0.035, h + 0.10), (-w / 2 + 0.06, -0.035, h + 0.9)], 0.011, 0, 7).mat('steel')
    return m


@prop('teleprinter', solid=[[-0.34, -0.32, 0, 0.34, 0.30, 1.15]], spots=[{'x': 0.0, 'y': -0.68, 'turn': 180, 'pose': 'stand'}])
def teleprinter(tint='#4a5356', seed=1):
    """A printing telegraph on its pedestal, with the last hour's signals hanging out of it."""
    from kit.parts import keyboard

    w, d = 0.60, 0.52
    m = slab(-w / 2, -d / 2 + 0.05, 0.04, w / 2, d / 2, 0.76, 0.008).mat('paint_worn', tint).worn(0.8)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.09, 0, w / 2 - 0.03, d / 2 - 0.02, 0.04, 0).mat('steel_dark')
    m += front(w - 0.05, 0.58, tint, 'paint_worn', handle='right', n=int(seed)).at(-w / 2 + 0.025, -d / 2 + 0.05, 0.10)
    # The machine: a sloped hood with a window, the keys on a shelf in front.
    side = [(-d / 2 - 0.02, 0.76), (d / 2, 0.76), (d / 2, 1.06), (0.05, 1.10), (-0.08, 0.98), (-0.12, 0.84), (-d / 2 - 0.02, 0.80)]
    m += extrude(side, w, 0.008).rx(90).rz(90).at(-w / 2, 0, 0).mat('paint_worn', '#3a4145').worn(0.7)
    m += keyboard(0.42, 0.13).rx(8).at(0, -0.195, 0.810)
    m += slab(-0.22, -0.010, 0, 0.22, 0.0, 0.10, 0.002).rx(-42).at(0, -0.030, 1.012).mat('steel_dark')
    # Paper: up out of the slot, over the back rail and down behind; and a tail over the front.
    q = decal('paper:21', w=0.24)
    if len(q.p):
        hh = float(np.ptp(q.p[:, 2]))
        for k in range(2):
            m += decal(f'paper:{[21, 17][k]}', w=0.24).rx(-14 - 10 * k).at(0, 0.012 + 0.058 * k, 1.075 + (hh - 0.02) * k)
        back = slab(-0.121, 0.0006, 0, 0.121, 0.0012, hh * 2 - 0.02, 0).mat('paper', '#d8d5c7')
        m += back.rx(-18).at(0, 0.014, 1.075)
    m += pipe([(-0.16, 0.14, 1.09), (-0.16, 0.19, 1.42), (0.16, 0.19, 1.42), (0.16, 0.14, 1.09)], 0.006, 0.03, 6).mat('steel')
    for i, c in enumerate(('#ffb040', '#6fe08a')):
        m += led(0.20 + 0.035 * i, -0.105, 0.90, c, 0.006, 2.4)
    m += upright_handle(0.10).at(-w / 2 + 0.05, -0.1, 0.86)
    m += cyl(0.055, 0.25, 16, 0.003).ry(90).at(-0.125, 0.20, 1.115).mat('paper', '#d8d5c7')
    return m


@prop('hammock', solid=None)
def hammock(L=2.0, seed=1, tint='#6a6450'):
    """A canvas hammock lashed up and stowed: rolled, tied seven times."""
    rings = []
    for i in range(11):
        f = i / 10
        k = min(1.0, 0.45 + 2.2 * min(f, 1 - f))
        q = oval(0.10 * k, 0.085 * k, 14, 2.2)
        rings.append(np.stack([np.full(14, (f - 0.5) * L), q[:, 0], q[:, 1] + 0.09], 1))
    m = wobble(loft(rings, True, 75), int(seed), 0.008, 10).mat('canvas', tint)
    for i in range(7):
        m += torus(0.098, 0.006, 14, 5).scale(1, 0.90, 1).ry(90).at((i - 3) * L * 0.125, 0, 0.09).mat('canvas', '#a3926a')
    return m


@prop('net_stow', solid='box')
def net_stow(w=1.6, h=1.5, d=0.62, seed=1, paper=0.4):
    """Boxes stacked against a bulkhead under a cargo net that is hooked to rings. `paper`: how many of
    them are cardboard, which glares beside a lamp."""
    from kit.parts import CRATES, carton, crate

    g = rng(seed)
    m = Mesh()
    z = 0.0
    while z < h - 0.2:
        x = -w / 2
        tall = 0.0
        while x < w / 2 - 0.25:
            ww = min(g.uniform(0.36, 0.62), w / 2 - x)
            hh = min(g.uniform(0.26, 0.40), h - z)
            dd = g.uniform(0.40, d - 0.10)
            k = g.random()
            label = f'box:{int(g.integers(1, 13))}'
            if k < 1 - paper:
                q = crate(ww - 0.02, dd, hh - 0.01, CRATES[int(g.integers(len(CRATES)))], True, 'paint_worn', label)
            else:
                q = carton(ww - 0.02, dd, hh - 0.01, int(g.integers(99)), label)
            m += q.at(x + ww / 2, -dd / 2 - 0.02, z)
            tall = max(tall, hh)
            x += ww
        z += tall
    # The net bellies over them.
    def f(u, v):
        x = (u - 0.5) * (w + 0.10)
        edge = np.minimum(1, 5 * np.minimum(u, 1 - u)) * np.minimum(1, 4 * np.minimum(v, 1 - v) + 0.25)
        return x, -0.03 - (d - 0.03) * edge, 0.03 + (z + 0.10) * v

    n1, n2 = max(4, round(w / 0.16)), max(4, round(z / 0.16))
    for i in range(n1 + 1):
        v = np.linspace(0, 1, 13)
        x, y, zz = f(np.full(13, i / n1), v)
        m += wire(list(zip(np.broadcast_to(x, v.shape), y, zz)), 0.0042, 4).mat('canvas', '#8a8064')
    for j in range(n2 + 1):
        u = np.linspace(0, 1, 15)
        x, y, zz = f(u, np.full(15, j / n2))
        m += wire(list(zip(x, y, np.broadcast_to(zz, u.shape))), 0.0042, 4).mat('canvas', '#8a8064')
    return m


# ---- Rooms of command ----------------------------------------------------------------------------


@prop('briefing_seat', lit='atlas', density=16, solid=[[-0.31, -0.34, 0, 0.31, 0.36, 1.08]], spots=[{'x': 0.0, 'y': -0.03, 'pose': 'sit', 'seat': 0.45}])
def briefing_seat(pad='#33291f', seed=1, number=0):
    """A ready room seat: split leather on a bolted steel frame, a writing arm, a net underneath for whatever
    its owner is not supposed to bring. Row by row they came out of an older ship."""
    g = rng(seed)
    tone = '#464e51'
    m = Mesh()
    for s in (-1, 1):  # two frames of flat bar, bolted to the deck
        m += bar([(s * 0.235, -0.24, 0.012), (s * 0.235, -0.22, 0.36), (s * 0.235, 0.20, 0.33), (s * 0.235, 0.26, 0.012)], 0.045, 0.010).mat('paint_worn', tone).worn(1.0)
        m += slab(s * 0.235 - 0.035, -0.29, 0, s * 0.235 + 0.035, 0.31, 0.012, 0.003).mat('steel_dark')
        for y in (-0.25, 0.27):
            m += cyl(0.010, 0.010, 6, 0.002).at(s * 0.235, y, 0.012).mat('steel')
    m += slab(-0.25, -0.24, 0.335, 0.25, 0.22, 0.362, 0.006).mat('paint_worn', tone).worn(1.0)
    m += cushion(0.50, 0.49, 0.115, 0.26, 10, 0.16).at(0, -0.02, 0.36).mat('leather', pad)
    back = slab(-0.245, 0.045, 0.02, 0.245, 0.060, 0.66, 0.006).mat('paint_worn', tone).worn(1.0)
    for x0 in (-0.125, 0.125):  # two upright pads and a head rest, the seams gone white
        back += cushion(0.245, 0.46, 0.095, 0.26, 8, 0.10).rx(90).at(x0, 0.045, 0.25).mat('leather', pad)
    back += cushion(0.36, 0.17, 0.085, 0.30, 8, 0.10).rx(90).at(0, 0.045, 0.565).mat('leather', '#3b3026')
    back += slab(-0.16, 0.061, 0.10, 0.16, 0.068, 0.36, 0.003).mat('paint_worn', '#454d50')
    if number:
        back += decal(f'number:{int(number)}', h=0.075, tint='#c9c9b9').rz(180).at(0, 0.0695, 0.45)
    m += back.rx(-11 - g.uniform(0, 1.5)).at(0, 0.215, 0.40)
    for s in (-1, 1):
        m += bar([(s * 0.265, -0.18, 0.37), (s * 0.275, -0.18, 0.60), (s * 0.275, 0.20, 0.61)], 0.045, 0.010).mat('paint_worn', tone).worn(1.0)
    m += cushion(0.060, 0.30, 0.026, 0.4, 6, 0.2).at(-0.275, 0.02, 0.612).mat('leather', pad)
    # The writing arm: up beside the seat, or left down across it.
    top = slab(-0.115, -0.21, 0, 0.115, 0.15, 0.012, 0.004).mat('laminate', '#4b4a42').worn(1.0) + slab(-0.12, -0.215, -0.004, 0.12, 0.155, 0.006, 0.003).mat('steel')
    m += (top.at(-0.13, -0.08, 0) if g.random() < 0.35 else top.at(-0.115, 0, 0).ry(82).at(0.02, 0.0, 0)).at(0.285, -0.02, 0.622)
    m += grid(lambda u, v: (-0.20 + 0.40 * u, -0.17 + 0.34 * v, 0.25 - 0.07 * np.sin(math.pi * u) * np.sin(math.pi * v)), 6, 6).mat('canvas', '#4a4b3e')
    return m


@prop('safe', solid='box', lit='atlas', density=18)
def safe(tint='#3b4346', seed=1):
    """The confidential books: a steel box welded to the deck, a wheel and a dial, and the paint worn off
    round both."""
    m = slab(-0.29, -0.26, 0.05, 0.29, 0.26, 0.78, 0.014).mat('paint_worn', tint).worn(1.0)
    m += slab(-0.31, -0.24, 0, 0.31, 0.27, 0.05, 0.006).mat('steel_dark')
    m += slab(-0.235, -0.288, 0.11, 0.235, -0.255, 0.72, 0.010).mat('paint_worn', tint).worn(1.0)
    for z in (0.22, 0.60):
        m += cyl(0.018, 0.10, 12, 0.003).at(-0.262, -0.275, z).mat('steel')
    m += lathe([(0, 0), (0.050, 0), (0.050, 0.008), (0.040, 0.014), (0.020, 0.018), (0.020, 0.034), (0, 0.034)], 24, 30).rx(90).at(-0.04, -0.288, 0.52).mat('steel')
    m += torus(0.075, 0.008, 24, 7).rx(90).at(0.06, -0.335, 0.37).mat('steel').worn(1.0)
    for a in (0, 60, 120):
        m += bar([(-0.075, 0, 0), (0.075, 0, 0)], 0.012, 0.006).ry(a).at(0.06, -0.335, 0.37).mat('steel')
    m += cyl(0.014, 0.055, 10, 0.003).rx(90).at(0.06, -0.285, 0.37).mat('steel')
    m += decal('sign:restricted', w=0.20).at(-0.03, -0.2885, 0.60)
    return m


@prop('plan_chest', solid='box', lit='atlas', density=18)
def plan_chest(w=1.15, d=0.78, h=0.92, tint='#515b5e', seed=1):
    """Charts lie flat: eight shallow drawers of them, one never quite shut."""
    g = rng(seed)
    m = slab(-w / 2, -d / 2 + 0.02, 0.07, w / 2, d / 2, h - 0.035, 0.005).mat('paint_worn', tint).worn(0.9)
    m += slab(-w / 2 + 0.03, -d / 2 + 0.07, 0, w / 2 - 0.03, d / 2, 0.07, 0).mat('steel_dark')
    m += slab(-w / 2 - 0.012, -d / 2 - 0.012, h - 0.035, w / 2 + 0.012, d / 2 + 0.004, h, 0.006).mat('rubber', '#2c3432')
    m += slab(-w / 2 - 0.014, -d / 2 - 0.018, h - 0.030, w / 2 + 0.014, -d / 2 - 0.010, h - 0.004, 0.002).mat('steel')
    n = 8
    dh = (h - 0.12) / n
    stuck = int(g.integers(1, n - 1))
    for i in range(n):
        z, out = 0.078 + dh * i, 0.05 if i == stuck else 0.0
        m += slab(-w / 2 + 0.014, -d / 2 + 0.004 - out, z + 0.004, w / 2 - 0.014, -d / 2 + 0.05, z + dh - 0.004, 0.004).mat('paint_worn', tint).worn(1.0)
        for x in (-w * 0.30, w * 0.30):
            m += slab(x - 0.055, -d / 2 - 0.012 - out, z + dh * 0.30, x + 0.055, -d / 2 + 0.006 - out, z + dh * 0.44, 0.003).mat('steel').worn(1.0)
            m += slab(x - 0.040, -d / 2 + 0.002 - out, z + dh * 0.54, x + 0.040, -d / 2 + 0.0045 - out, z + dh * 0.84, 0).mat('paper', '#cfc9b4')
        if i == stuck:
            m += sheet(w * 0.5, 0.05).rx(-90).at(0.06, -d / 2 - 0.02, z + dh - 0.006).mat('paper', '#d8d3c0')
    return m


@prop('sabre', solid=None, lit='vertex')
def sabre(L=0.92):
    """Somebody's grandmother's sword, on two hooks. It is nearly horizontal."""
    m = Mesh()
    blade_ = [(x, 0.022 * math.sin(math.pi * x / L * 0.8), 0) for x in np.linspace(0.13, L, 9)]
    scabbard = sweep(blade_, oval(0.018, 0.0085, 10)[:, :2], caps=True, up=(0, 0, 1), angle=60).rx(90).mat('leather', '#1f1c1a')
    for a, b in ((0.13, 0.20), (0.36, 0.39), (L - 0.10, L)):
        q = [(x, 0.022 * math.sin(math.pi * x / L * 0.8), 0) for x in np.linspace(a, b, 3)]
        scabbard += sweep(q, oval(0.0195, 0.010, 10)[:, :2], caps=True, up=(0, 0, 1), angle=60).rx(90).mat('brass')
    m += scabbard
    m += pipe([(0.12, 0, 0), (0.06, 0, -0.004), (0.0, 0, 0.006)], 0.0125, 0.02, 9).mat('leather', '#2a211b')
    m += pipe([(0.125, 0, -0.018), (0.07, 0, -0.062), (0.0, 0, -0.040), (-0.010, 0, 0.004)], 0.0045, 0.03, 7).mat('brass')
    m += slab(0.116, -0.012, -0.040, 0.128, 0.012, 0.030, 0.003).mat('brass')
    m = m.at(-L / 2, -0.045, 0)
    for x in (-L * 0.28, L * 0.30):
        m += pipe([(x, 0, 0.02), (x, -0.030, -0.012), (x, -0.062, -0.012), (x, -0.066, 0.016)], 0.0045, 0.012, 6).mat('steel_dark')
        m += slab(x - 0.014, -0.004, 0.0, x + 0.014, 0.0, 0.045, 0.002).mat('steel_dark')
    return m
