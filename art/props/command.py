"""The bridge, combat centre, comms and control rooms: chairs, consoles, plotting tables, picture tubes."""
import math

import numpy as np

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, box, circle, cushion, cyl, extrude, lathe, pipe, rrect, slab, sphere, sweep, torus
from kit.parts import cable, crt, front, gauge, keyboard, knob, led, rng, screwhead, stack, switches
from kit.scene import lamp, prop


def cheek(outline, t, bevel=0.008):
    """A side panel: an outline in (y, z) given `t` thickness in x, centred on x = 0."""
    q = extrude(outline, t, bevel)
    p, n = q.p.copy(), q.n.copy()
    q.p = np.stack([p[:, 2] - t / 2, p[:, 0], p[:, 1]], 1)
    q.n = np.stack([n[:, 2], n[:, 0], n[:, 1]], 1)
    return q


def screen(pic, w, h=None, strength=1.4, tint='#23282a', bezel=0.016):
    """A picture tube for a sloping panel, standing on Z = 0, facing -Y, centred; `w` and `h` are what it
    shows and a little more, the case adds `bezel` round it."""
    h = h or w * 0.625
    return crt(pic, w + 2 * bezel, h + 2 * bezel, strength, tint, 0.036, knobs=h > 0.16).at(0, -0.030, 0)


@prop('captains_chair', solid=[[-0.45, -0.45, 0, 0.45, 0.45, 1.3]], spots=[{'x': 0.0, 'y': -0.06, 'pose': 'sit', 'seat': 0.56}])
def captains_chair(pad='#232527', shell='#3d4447'):
    """The captain's chair: cracked black leather on a cast steel frame that turns on a post, a handset on
    one arm, a tube on the other, and the paint gone where five captains have put their hands."""
    m = lathe([(0, 0), (0.40, 0), (0.40, 0.018), (0.36, 0.030), (0.15, 0.040), (0.12, 0.07), (0.105, 0.33), (0.18, 0.375), (0, 0.375)], 24, 40).mat('paint_worn', shell).worn(1.0)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        m += cyl(0.013, 0.012, 6, 0.002).at(0.33 * math.cos(a), 0.33 * math.sin(a), 0.032).mat('steel')
    m += slab(-0.30, -0.27, 0.365, 0.30, 0.26, 0.415, 0.014).mat('paint_worn', shell).worn(1.0)
    # Seat: a broad cushion with side bolsters and stitched channels.
    m += cushion(0.52, 0.54, 0.12, 0.24, 10, 0.18).at(0, -0.01, 0.415).mat('leather', pad)
    for s in (-1, 1):
        m += cushion(0.10, 0.52, 0.16, 0.5, 8, 0.3).at(s * 0.265, -0.01, 0.42).mat('leather', pad)
    # A tall back: a flat steel frame, padded in three blocks, straps across behind.
    back = Mesh()
    back += pipe([(-0.27, 0.11, 0.0), (-0.27, 0.13, 0.62), (-0.20, 0.13, 0.90), (0.20, 0.13, 0.90), (0.27, 0.13, 0.62), (0.27, 0.11, 0.0)], 0.020, 0.10, 9).mat('paint_worn', shell).worn(1.0)
    back += slab(-0.245, 0.112, 0.02, 0.245, 0.124, 0.84, 0.004).mat('paint_worn', shell).worn(0.8)
    for z in (0.16, 0.36, 0.56, 0.74):
        back += slab(-0.262, 0.122, z - 0.022, 0.262, 0.131, z + 0.022, 0.003).mat('canvas', '#4a4b3e')
        for s in (-1, 1):
            back += slab(s * 0.10 - 0.03, 0.128, z - 0.028, s * 0.10 + 0.03, 0.136, z + 0.028, 0.003).mat('steel')
    back += decal('plate:1', w=0.12).rz(180).at(0, 0.1258, 0.438)
    for z, h, w, t in ((0.02, 0.29, 0.47, 0.115), (0.32, 0.31, 0.47, 0.095), (0.655, 0.20, 0.36, 0.10)):
        back += cushion(w, h, t, 0.24, 9, 0.10).rx(90).at(0, 0.112, z + h / 2).mat('leather', pad)
    m += back.rx(-9).at(0, 0.20, 0.43)
    # Arms: steel, a pad each; a small tube on the left, switches and a handset on the right.
    for s in (-1, 1):
        m += slab(s * 0.375 - 0.05, -0.30, 0.655, s * 0.375 + 0.05, 0.24, 0.695, 0.012).mat('paint_worn', shell).worn(1.0)
        m += cushion(0.095, 0.27, 0.030, 0.35, 7, 0.2).at(s * 0.375, 0.10, 0.692).mat('leather', pad)
        m += bar([(s * 0.29, 0.08, 0.395), (s * 0.375, 0.08, 0.41), (s * 0.375, 0.10, 0.66)], 0.09, 0.022, 0.05).mat('paint_worn', shell).worn(1.0)
    m += crt('nav', 0.20, 0.145, 1.4, '#23282a', 0.05).rx(-38).at(0.375, -0.255, 0.700)
    m += switches(3, 4, 0.085, 0.115, 4, 0.2).rx(-90).at(-0.375, -0.170, 0.696)
    q = box(0.040, 0.055, 0.032, 0.012).at(0, -0.080, 0) + box(0.040, 0.055, 0.032, 0.012).at(0, 0.080, 0) + box(0.030, 0.18, 0.024, 0.011).at(0, 0, 0.018)
    m += q.rx(90).rz(-90).at(-0.442, -0.03, 0.60).mat('plastic', '#17181a')
    m += pipe([(-0.446, -0.03, 0.51), (-0.45, -0.05, 0.40), (-0.36, -0.06, 0.34), (-0.29, 0.0, 0.40)], 0.0055, 0.05, 6).mat('rubber_flat')
    # Foot rest.
    for s in (-1, 1):
        m += bar([(s * 0.17, -0.24, 0.365), (s * 0.17, -0.44, 0.14)], 0.03, 0.012).mat('paint_worn', shell).worn(1.0)
    m += slab(-0.21, -0.54, 0.115, 0.21, -0.36, 0.135, 0.006).mat('plate').worn(1.0)
    return m


@prop('helm', solid=[[-1.35, -0.75, 0, 1.35, 0.45, 1.1]], lit='atlas', density=22, spots=[{'x': -0.62, 'y': -0.92, 'turn': 180, 'pose': 'type', 'seat': 0.48}, {'x': 0.62, 'y': -0.92, 'turn': 180, 'pose': 'type', 'seat': 0.48}])
def helm(body='#525c5f', accent='#8a7432'):
    """The two-place helm and navigation console, curved round its crew, low enough to see over."""
    m = Mesh()
    n = 14
    R = 2.1
    # Everything follows an arc; f(t) gives a frame along it.
    ang = lambda t: math.radians(-36 + 72 * t)

    def ring(r, z):
        return [np.array([r * math.sin(ang(i / n)), r * math.cos(ang(i / n)) - R + 0.15, z]) for i in range(n + 1)]

    def band(a, b, mat, tint, wear=0.0):
        """A strip between two arcs given as (radius, height), facing whichever way a->b turns left."""
        A, B = ring(*a), ring(*b)
        p = np.array(A + B)
        L = np.r_[0, np.cumsum([np.linalg.norm(A[i + 1] - A[i]) for i in range(n)])]
        w = math.hypot(a[0] - b[0], a[1] - b[1])
        uv = np.r_[np.c_[L, np.zeros(n + 1)], np.c_[L, np.full(n + 1, w)]]
        t = [q for i in range(n) for q in ((i, i + 1, n + 2 + i), (i, n + 2 + i, n + 1 + i))]
        return Mesh(p, None, uv, np.array(t)).smooth(30).mat(mat, tint)

    # Section, from the crew's side round to the back: desk, sloped panel, hood, back, kick.
    pts = [(R - 0.62, 0.70), (R - 0.62, 0.745), (R - 0.60, 0.758), (R - 0.16, 0.80), (R + 0.02, 1.02), (R + 0.05, 1.035), (R + 0.25, 1.01), (R + 0.27, 0.99), (R + 0.30, 0.06)]
    mats = [('steel', '#ffffff'), ('steel', '#ffffff'), ('paint_worn', '#3d4446'), ('paint_worn', '#454d50'), ('steel', '#ffffff'), ('paint_worn', body), ('paint_worn', body), ('paint_worn', body)]
    for a, b, (mm, tt) in zip(pts, pts[1:], mats):
        m += band(a, b, mm, tt)
    m += band((R - 0.10, 0.06), (R - 0.62 + 0.3, 0.70), 'steel_dark', '#ffffff')
    m += band((R - 0.32, 0.70), (R - 0.62, 0.70), 'steel_dark', '#ffffff')
    # End cheeks.
    side = [(-0.63, 0.69), (-0.63, 0.77), (-0.15, 0.82), (0.03, 1.05), (0.26, 1.03), (0.31, 0.98), (0.31, 0.0), (-0.12, 0.0), (-0.30, 0.66)]
    for t, s in ((0, -1), (1, 1)):
        a = ang(t)
        q = cheek([(y, z) for y, z in side], 0.05).mat('paint_worn', body).worn(1.0)
        m += q.at(s * 0.02, R, 0).rz(-math.degrees(a)).at(0, -R + 0.15, 0)

    def on(t, r, z, mesh, tilt=0):
        """Sets something on the console: t along it, facing the crew."""
        return mesh.rx(tilt).at(0, r, z).rz(-math.degrees(ang(t))).at(0, -R + 0.15, 0)

    slope = -math.degrees(math.atan2(0.18, 0.22))
    for t, pic in ((0.10, 'status'), (0.27, 'nav'), (0.44, 'tactical'), (0.59, 'engines'), (0.76, 'nav2'), (0.92, 'scope')):
        q = screen(pic, 0.345, 0.225, 1.5)
        m += on(t, R - 0.150, 0.806, q, slope)
    for t in (0.22, 0.78):
        m += on(t, R - 0.44, 0.776, keyboard(0.40, 0.13).rx(0), 5)
        q = cyl(0.045, 0.012, 18, 0.004).mat('plastic', '#25282a') + sphere(0.022, 12).at(0, 0, 0.012).mat('plastic', accent)
        m += on(t + 0.105, R - 0.44, 0.774, q, 5)
    # The helm's hand controls: a yoke and two throttles.
    yoke = stack([(0, 0.05, 0.05), (0.02, 0.045, 0.045), (0.05, 0.02, 0.02), (0.16, 0.017, 0.017)], 12).mat('plastic', '#1d1f21')
    yoke += pipe([(-0.10, -0.02, 0.23), (-0.09, 0, 0.17), (0.09, 0, 0.17), (0.10, -0.02, 0.23)], 0.014, 0.03, 8).mat('rubber_flat')
    yoke += sphere(0.012, 8).at(-0.10, -0.022, 0.24).mat('plastic', '#6b2a20') + sphere(0.012, 8).at(0.10, -0.022, 0.24).mat('plastic', '#d9d6cc')
    m += on(0.36, R - 0.42, 0.775, yoke, 14)
    q = slab(-0.09, -0.11, 0, 0.09, 0.11, 0.03, 0.008).mat('steel_dark')
    for x, a in ((-0.045, 24), (0.045, 10)):
        q += slab(x - 0.006, -0.085, 0.03, x + 0.006, 0.085, 0.032, 0).mat('plastic', '#0f1011')
        q += (pipe([(0, 0, 0), (0, 0, 0.11)], 0.006, 0, 6).mat('steel') + box(0.055, 0.03, 0.035, 0.008).at(0, 0, 0.10).mat('plastic', accent if x < 0 else '#d9d6cc')).rx(a).at(x, 0, 0.02)
    m += on(0.50, R - 0.42, 0.778, q, 5)
    for t, seed in ((0.02, 3), (0.62, 5), (0.985, 7)):
        m += on(t, R - 0.42, 0.782, switches(4, 5, 0.12, 0.16, seed, 0.3).rx(-90).at(0, -0.08, 0), 5)
    # A grab rail along the top.
    rail = [p + [0, 0, 0] for p in ring(R + 0.10, 1.095)]
    m += pipe([tuple(p) for p in rail], 0.014, 0, 8).mat('steel').worn(1.0)
    for i in range(0, n + 1, 2):
        a, b = ring(R + 0.10, 1.03)[i], rail[i]
        m += pipe([tuple(a), tuple(b)], 0.009, 0, 6).mat('steel')
    spots = []
    for t in (0.22, 0.78):
        a = ang(t)
        r = R - 0.98
        spots.append({'x': r * math.sin(a), 'y': r * math.cos(a) - R + 0.15, 'turn': 180 - math.degrees(a), 'pose': 'type', 'seat': 0.48})
    return m, {'spots': spots, 'solid': [[-1.55, -0.55, 0, -0.75, 0.30, 1.1], [0.75, -0.55, 0, 1.55, 0.30, 1.1], [-0.9, -0.42, 0, 0.9, 0.46, 1.1]]}


@prop('plot_table', solid=[[-1.0, -1.0, 0, 1.0, 1.0, 0.95]], lit='atlas', density=22,
      spots=[{'x': x, 'y': y, 'turn': t, 'pose': 'lean'} for x, y, t in ((0, -1.32, 180), (0, 1.32, 0), (-1.32, 0, 90), (1.32, 0, -90))])
def plot_table(R=0.98, body='#525c5f', pic='live:plot', crop=(0.0719, 0.6156, 0.0326, 0.8432)):
    """The combat centre's plotting table: eight sides of plate round a display lying flat, an elbow rail
    worn bright, a handset and switches at every other side. The top of its picture is at +Y. `crop`: the
    circle of the plot, without what stands round it (src/render/displays/pictures.ts)."""
    eight = lambda r, z: [(r * math.cos(math.pi * (i + 0.5) / 4), r * math.sin(math.pi * (i + 0.5) / 4), z) for i in range(9)]  # noqa: E731
    flat = lambda r: [p[:2] for p in eight(r, 0)[:8]]  # noqa: E731
    m = lathe([(0, 0), (R * 0.70, 0), (R * 0.70, 0.10), (R * 0.62, 0.12), (R * 0.62, 0.62), (R * 0.98, 0.80), (R * 1.02, 0.82), (R * 1.02, 0.895), (0, 0.895)], 8, 20).rz(22.5).mat('paint_worn', body).worn(1.0)
    m += extrude(flat(R * 1.0), 0.016, 0.005, holes=[flat(R * 0.845)]).at(0, 0, 0.892).mat('steel').worn(1.0)
    w = 2 * R * 0.845 * math.cos(math.pi / 8)
    m += display(pic, w, w, 0.95, shape=[(x, y + w / 2) for x, y in flat(R * 0.845)], crop=crop).rx(-90).at(0, -w / 2, 0.8985)
    m += sweep(eight(R * 1.075, 0.862), circle(0.017, 8), caps=False, up=(0, 0, 1), angle=60).mat('steel').worn(1.0)
    for i in range(8):
        a = math.pi * (i + 0.5) / 4
        c, s = math.cos(a), math.sin(a)
        m += bar([(R * 1.0 * c, R * 1.0 * s, 0.858), (R * 1.075 * c, R * 1.075 * s, 0.862)], 0.05, 0.014).mat('steel_dark')
        q = Mesh()  # what each side carries, drawn for the side that faces -Y
        q += slab(-0.26, -0.006, 0.20, 0.26, 0.004, 0.52, 0.003).mat('paint_worn', '#3a4245')
        for x in (-0.235, 0.235):
            for z in (0.225, 0.495):
                q += cyl(0.009, 0.007, 6, 0.0015).rx(90).at(x, -0.006, z).mat('steel')
        if i % 2:
            q += switches(8, 3, 0.36, 0.13, i + 3, 0.3).at(0, -0.008, 0.30)
        elif i % 4 == 0:
            q += slab(-0.17, -0.03, 0.25, 0.17, 0, 0.47, 0.008).mat('perf', '#4a5255')
        m += q.at(0, -R * 0.62 * math.cos(math.pi / 8) - 0.002, 0).rz(45 * i)
    for i in (1, 3, 5, 7):  # handsets under the rail
        q = box(0.045, 0.055, 0.030, 0.012).at(0, -0.078, 0) + box(0.045, 0.055, 0.030, 0.012).at(0, 0.078, 0) + box(0.032, 0.175, 0.022, 0.010).at(0, 0, 0.018)
        q = q.rz(90).rx(54).at(0.10, 0, 0).mat('plastic', '#17181a')
        q += pipe([(0.18, 0.0, -0.01), (0.22, 0.03, -0.12), (0.10, 0.08, -0.16), (0.0, 0.10, -0.06)], 0.0052, 0.05, 6).mat('rubber_flat')
        m += q.at(0, -R * 0.84, 0.700).rz(45 * i)
    return m, {'lamps': [lamp((0, 0, 0.93), (R * 0.55, 0, 0), (0, R * 0.55, 0), '#a5cfe0', 1.1, way='up')]}


@prop('scopes', solid=None, lit='atlas', density=20)
def scopes(drop=1.10, w=0.52, pics='tactical|scope|sensors|nav|status|trace|scope|weapons'):
    """Eight picture tubes in two tiers on a frame hung from the overhead, facing all round, for the people
    at the table under them. z = the ceiling's height; `drop`: how far down the lower edge is."""
    names = pics.split('|')
    m = Mesh()
    for a in range(4):  # the frame: four angle irons from the deckhead, two square rings
        q = slab(-0.022, -0.022, -drop + 0.06, 0.022, 0.022, 0, 0.003).mat('paint_worn', '#3a4245').worn(1.0)
        q += slab(-0.07, -0.07, -0.014, 0.07, 0.07, 0, 0.003).mat('paint_worn', '#3a4245').worn(1.0)
        m += q.at(0.20, 0.20, 0).rz(90 * a)
        for z in (-0.12, -drop + 0.44, -drop + 0.07):
            m += slab(-0.20, -0.216, z - 0.018, 0.20, -0.186, z + 0.018, 0.003).rz(90 * a).mat('paint_worn', '#3a4245').worn(1.0)
    m += slab(-0.17, -0.17, -drop + 0.10, 0.17, 0.17, -drop + 0.40, 0.01).mat('steel_dark')
    h = w * 0.76
    for i in range(4):
        q = crt(names[i % len(names)], w, h, 1.5, '#343a3c', 0.16).at(0, -0.31, 0).rx(13).at(0, -0.05, -drop - 0.03)
        q += bar([(-w * 0.3, -0.20, -drop + 0.36), (-w * 0.3, -0.33, -drop + 0.30)], 0.03, 0.008).mat('steel') + bar([(w * 0.3, -0.20, -drop + 0.36), (w * 0.3, -0.33, -drop + 0.30)], 0.03, 0.008).mat('steel')
        m += q.rz(90 * i)
        u = crt(names[(i + 4) % len(names)], w * 0.66, h * 0.62, 1.5, '#343a3c', 0.13).at(0, -0.36, 0).rx(17).at(0, 0.0, -drop + 0.47)
        m += u.rz(90 * i + 45)
    # Cables: down the middle from the deckhead and out to every tube.
    g = rng(5)
    for i in range(12):
        a = g.uniform(0, 6.28)
        b = math.radians(45 * (i % 8))
        z = -drop + (0.62 if i % 2 else 0.30)
        m += cable([(0.07 * math.cos(a), 0.07 * math.sin(a), 0), (0.08 * math.cos(a), 0.08 * math.sin(a), -drop * 0.4), (0.16 * math.sin(b), -0.16 * math.cos(b), z + 0.10), (0.22 * math.sin(b), -0.22 * math.cos(b), z)], g.uniform(0.006, 0.011), '#17191a', 0.10)

    return m


@prop('wall_screen', solid=None, lit='atlas', density=18)
def wall_screen(pic='tactical', w=1.6, strength=1.3, tint='#3d4446', ratio=0.625):
    """A display on a wall: a picture tube in its case, or, wider than a tube can be, a back-lit plate
    behind armoured glass with a bolted frame. Its bottom edge is at z = 0."""
    h = w * ratio
    W, H = w + 0.07, h + 0.07
    if w <= 0.95:
        m = crt(pic, W, H, strength, tint, 0.085).at(0, -0.115, 0)
        m += slab(-W * 0.32, -0.035, H * 0.15, W * 0.32, 0, H * 0.85, 0.005).mat('steel_dark')
    else:
        b = 0.062
        m = extrude(rrect(W, H, 0.028, 3), 0.085, 0.012, holes=[rrect(W - 2 * b, H - 2 * b, 0.022, 3)]).rx(90).at(0, 0, H / 2).mat('paint_worn', tint).worn(1.0)
        m += display(pic, W - 2 * b + 0.004, H - 2 * b + 0.004, strength).at(0, -0.046, b - 0.002)
        m += slab(-W / 2 + 0.02, -0.040, 0.02, W / 2 - 0.02, -0.030, H - 0.02, 0).mat('steel_dark')
        nx, nz = max(2, round(W / 0.30)), max(2, round(H / 0.30))
        for i in range(nx + 1):
            for z in (b / 2, H - b / 2):
                m += cyl(0.0105, 0.009, 6, 0.002).rx(90).at(-W / 2 + b / 2 + (W - b) * i / nx, -0.085, z).mat('steel')
        for i in range(1, nz):
            for x in (-W / 2 + b / 2, W / 2 - b / 2):
                m += cyl(0.0105, 0.009, 6, 0.002).rx(90).at(x, -0.085, b / 2 + (H - b) * i / nz).mat('steel')
    return m, {'lamps': [lamp((0, -0.13, h / 2), (w * 0.42, 0, 0), (0, 0, h * 0.4), '#b9dccb', 0.55 * strength, way='front')]}


@prop('rack', lit='atlas', density=20)
def rack(seed=1, w=0.62, d=0.80, h=2.05, tint='#3d4446', door=0, lights=1.0):
    """An equipment rack full of modules, lamps and patch leads."""
    g = rng(seed)
    m = Mesh()
    for s in (-1, 1):
        m += slab(s * w / 2 - 0.022, -d / 2, 0, s * w / 2 + 0.022, d / 2, h, 0.006).mat('paint_worn', tint).worn(1.0)
    m += slab(-w / 2, -d / 2, h - 0.05, w / 2, d / 2, h, 0.006).mat('paint', tint)
    m += slab(-w / 2, -d / 2, 0, w / 2, d / 2, 0.08, 0.006).mat('paint', tint)
    m += slab(-w / 2, d / 2 - 0.02, 0.05, w / 2, d / 2, h - 0.04, 0).mat('paint', tint)
    ww = w - 0.05
    z = 0.09
    sockets = []
    while z < h - 0.10:
        k = g.choice(['blank', 'drives', 'switch', 'meter', 'patch', 'fan', 'amp'], p=[0.12, 0.22, 0.2, 0.12, 0.14, 0.1, 0.1])
        u = {'blank': 1, 'drives': 2, 'switch': 1, 'meter': 3, 'patch': 1, 'fan': 2, 'amp': 3}[k] * 0.0445
        if z + u > h - 0.06:
            k, u = 'blank', h - 0.055 - z
        y = -d / 2 + 0.03
        m += slab(-ww / 2, y, z + 0.0015, ww / 2, y + (0.02 if k == 'blank' else 0.35), z + u - 0.0015, 0.0025).mat('paint_worn', ['#3f464b', '#4d5559', '#2a2e31', '#5b6365'][int(g.integers(4))])
        if k == 'drives':
            n = 8
            for i in range(n):
                x = -ww / 2 + 0.03 + (ww - 0.06) * i / n
                m += slab(x + 0.003, y - 0.006, z + 0.008, x + (ww - 0.06) / n - 0.003, y, z + u - 0.008, 0.002).mat('plastic', '#1d2022')
                if g.random() < 0.8 * lights:
                    m += slab(x + 0.010, y - 0.0075, z + u - 0.022, x + 0.020, y - 0.005, z + u - 0.016, 0).glow(['#59e38a', '#7fc8ff', '#ffb040'][int(g.choice(3, p=[0.6, 0.3, 0.1]))], 2.4, 'always')
        elif k == 'switch':
            for i in range(16):
                x = -ww / 2 + 0.05 + (ww - 0.1) * i / 15
                m += slab(x - 0.010, y - 0.002, z + 0.010, x + 0.010, y + 0.001, z + 0.026, 0).mat('plastic', '#0f1011')
                if g.random() < 0.6 * lights:
                    m += slab(x - 0.006, y - 0.0025, z + 0.031, x + 0.002, y, z + 0.035, 0).glow('#59e38a' if g.random() < 0.8 else '#ffb040', 2.4, 'always')
                if g.random() < 0.3:
                    sockets.append((x, y, z + 0.018))
        elif k == 'patch':
            for i in range(12):
                x = -ww / 2 + 0.05 + (ww - 0.1) * i / 11
                m += cyl(0.009, 0.006, 8, 0).rx(90).at(x, y, z + u / 2).mat('steel')
                if g.random() < 0.55:
                    sockets.append((x, y, z + u / 2))
        elif k == 'meter':
            m += gauge(0.034, 'dial:2').at(-ww * 0.32, y, z + u / 2) + gauge(0.034, 'dial:3').at(-ww * 0.15, y, z + u / 2)
            m += display('trace', 0.15, 0.085, 1.5 * lights).at(ww * 0.09, y - 0.002, z + 0.024)
            for i in range(3):
                m += knob(0.011, 0.016).at(ww * 0.30 + 0.035 * i, y, z + u * 0.6)
        elif k == 'fan':
            for x in (-ww * 0.25, ww * 0.25):
                m += torus(0.032, 0.004, 16, 5).rx(90).at(x, y - 0.001, z + u / 2).mat('steel_dark')
                for i in range(4):
                    m += torus(0.007 + 0.007 * i, 0.0011, 12, 3).rx(90).at(x, y - 0.002, z + u / 2).mat('steel').thin()
        elif k == 'amp':
            m += slab(-ww / 2 + 0.04, y - 0.004, z + 0.014, ww / 2 - 0.16, y, z + u - 0.014, 0).mat('perf', '#4a5055')
            m += knob(0.022, 0.025).at(ww / 2 - 0.08, y, z + u * 0.45) + led(ww / 2 - 0.08, y - 0.002, z + u * 0.82, '#ffb040')
        for x in (-ww / 2 + 0.012, ww / 2 - 0.012):
            m += screwhead(0.0045).at(x, y, z + min(u / 2, 0.022))
        z += u
    g.shuffle(sockets)
    for a, b in zip(sockets[::2], sockets[1::2]):
        c = ['#8a743a', '#1c1e20', '#4a4f52', '#1c1e20', '#8f979a'][int(g.integers(5))]
        sag = min(a[2], b[2]) - 0.05 - 0.2 * abs(a[0] - b[0])
        m += pipe([(a[0], a[1] - 0.004, a[2]), (a[0], a[1] - 0.035, a[2] - 0.01), ((a[0] + b[0]) / 2, a[1] - 0.05, sag), (b[0], b[1] - 0.035, b[2] - 0.01), (b[0], b[1] - 0.004, b[2])], 0.0032, 0.05, 5, False).mat('plastic', c)
    if door:
        q = slab(0, -0.012, 0.06, w - 0.01, 0, h - 0.03, 0.004).mat('glass', '#9fb0b4')
        m += q.rz(-78).at(-w / 2, -d / 2, 0)
    return m


@prop('bench_console', lit='atlas', density=20, spots=[{'x': 0.0, 'y': -0.62, 'turn': 180, 'pose': 'type', 'seat': 0.46}])
def bench_console(w=2.0, seed=1, pics='comms|trace|status', body='#525c5f', top='#3d4446'):
    """A desk with stacked equipment above it: radio, plotting, damage control."""
    names = pics.split('|')
    d = 0.78
    m = slab(-w / 2, -d / 2, 0.715, w / 2, d / 2, 0.75, 0.007).mat('paint_worn', top).worn(1.0)
    for s in (-1, 1):
        m += cheek([(-d / 2 + 0.06, 0), (d / 2, 0), (d / 2, 1.50), (0.12, 1.50), (0.04, 0.75), (-d / 2 + 0.02, 0.715)], 0.04).mat('paint_worn', body).worn(1.0).at(s * (w / 2 - 0.02), 0, 0)
    m += slab(-w / 2 + 0.04, d / 2 - 0.025, 0.05, w / 2 - 0.04, d / 2, 1.48, 0).mat('paint_worn', body)
    m += slab(-w / 2 + 0.02, 0.10, 1.47, w / 2 - 0.02, d / 2, 1.50, 0.006).mat('paint_worn', body).worn(1.0)
    # Face of the equipment, leaning back a little.
    face = Mesh()
    ww = w - 0.09
    face += slab(-ww / 2, 0, 0, ww / 2, 0.02, 0.72, 0.003).mat('paint_worn', '#454d50')
    n = len(names)
    pw = min(0.46, ww / n - 0.10)
    for i, pic in enumerate(names):
        x = -ww / 2 + ww * (i + 0.5) / n
        face += screen(pic, pw, pw * 0.625, 1.5).at(x, -0.010, 0.34)
        face += slab(x - ww / n / 2 + 0.012, -0.012, 0.035, x + ww / n / 2 - 0.012, 0.002, 0.30, 0.004).mat('paint_worn', ['#3d4446', '#454d50'][i % 2])
        if i % 2 == 0:
            face += switches(9, 4, ww / n - 0.06, 0.19, seed * 5 + i, 0.3).at(x, -0.012, 0.08)
        else:
            for k in range(3):
                face += gauge(0.032, f'dial:{1 + k}').at(x - 0.10 + 0.10 * k, -0.012, 0.22)
                face += knob(0.018, 0.022).at(x - 0.10 + 0.10 * k, -0.012, 0.10)
        if i:
            face += slab(x - ww / n / 2 - 0.003, -0.004, 0.02, x - ww / n / 2 + 0.003, 0.0, 0.70, 0).mat('steel_dark')
    m += face.rx(-7).at(0, 0.055, 0.752)
    for i in range(max(1, int(w / 1.1))):
        x = (i - (max(1, int(w / 1.1)) - 1) / 2) * 1.05
        m += keyboard(0.42, 0.13).at(x, -0.20, 0.75)
    # A gooseneck lamp, a handset on its cradle, under-shelf light.
    m += pipe([(w / 2 - 0.10, 0.02, 0.75), (w / 2 - 0.10, 0.02, 0.95), (w / 2 - 0.16, -0.10, 1.06), (w / 2 - 0.22, -0.18, 1.0)], 0.007, 0.08, 7).mat('steel_dark')
    m += lathe([(0.012, 0.05), (0.03, 0.03), (0.042, 0.0), (0.038, 0.0), (0.012, 0.035)], 12, 40).rx(-24).ry(20).at(w / 2 - 0.235, -0.195, 0.965).mat('steel_dark')
    m += sphere(0.018, 8).at(w / 2 - 0.235, -0.195, 0.968).glow('#ffd9a0', 7, 'always')
    q = slab(-0.035, -0.10, 0, 0.035, 0.10, 0.03, 0.008).mat('plastic', '#25282a') + box(0.045, 0.06, 0.028, 0.012).at(0, -0.075, 0.03).mat('plastic', '#17181a') + box(0.045, 0.06, 0.028, 0.012).at(0, 0.075, 0.03).mat('plastic', '#17181a') + box(0.032, 0.17, 0.022, 0.010).at(0, 0, 0.046).mat('plastic', '#17181a')
    m += q.at(-w / 2 + 0.12, -0.15, 0.75)
    return m, {'lamps': [lamp((w / 2 - 0.235, -0.195, 0.955), (0.03, 0, 0), (0, 0.03, 0), '#ffd9a0', 26, way='down')]}


@prop('status_board', solid=None, lit='atlas', density=18)
def status_board(w=2.6, h=1.35, seed=2):
    """The damage board: the ship in section, bow to the left, with a lamp in every compartment on her port side."""
    from rooms.base import deck_z, ship
    from ships.patrol import BODY, END, FORK, pod_hull

    g = rng(seed)
    m = slab(-w / 2, -0.10, 0, w / 2, 0, h, 0.012).mat('paint_worn', '#3f474a').worn(1.0)
    m += slab(-w / 2 + 0.04, -0.104, 0.04, w / 2 - 0.04, -0.098, h - 0.16, 0).mat('paint', '#16201f')
    m += decal('sign:board-damage', h=0.07).at(0, -0.1015, h - 0.115)
    x0, x1, z0, z1 = -w / 2 + 0.12, w / 2 - 0.12, 0.13, h - 0.20
    ink, faint = '#8f9a90', '#56605a'
    hull = [(x, BODY.ring(x)[:, 2]) for x in BODY.xs]
    top, foot = [(x, q.max()) for x, q in hull], [(x, q.min()) for x, q in hull]
    pod = [(one[0], one[3], one[2]) for one in pod_hull(-1).st]  # how far aft, its top, its foot
    bow, stern = hull[0][0], pod[-1][0]
    low, high = min(z for _, z in foot), max(z for _, z in top)

    def across(aft):
        return x0 + (x1 - x0) * (aft - bow) / (stern - bow)

    def height(up):
        return z0 + (z1 - z0) * (up - low) / (high - low)

    def line(a, b, c, d, y=-0.1052, colour=ink):
        return slab(min(a, c), y, min(b, d), max(a, c), -0.1035, max(b, d), 0).mat('paint', colour)

    def stroke(points, colour=ink):
        out = Mesh()
        points = [(across(x), height(z)) for x, z in points]
        for (a, b), (c, d) in zip(points, points[1:]):
            L = math.hypot(c - a, d - b)
            out += slab(0, -0.1052, -0.002, L, -0.1035, 0.002, 0).ry(-math.degrees(math.atan2(d - b, c - a))).at(a, 0, b).mat('paint', colour)
        return out

    m += stroke([*top, *foot[::-1], top[0]])
    m += stroke([(FORK, np.interp(FORK, *zip(*top))), (FORK, np.interp(FORK, *zip(*foot)))], faint)  # where the bow forks
    m += stroke([(END, pod[-2][1]), (stern, pod[-1][1]), (stern, pod[-1][2]), (END, pod[-2][2])])  # a drive pod
    # Every compartment an outline with its number and a lamp: green when all is well; a few are
    # being looked at, and a few have a card hung over them.
    how, decks = ship()
    dh = height(how['deckHeight']) - height(0)
    for deck, plan in decks.items():
        floor, taken = height(deck_z(deck)), []
        port = [q['rect'] for q in plan['rooms'] if q['rect'][1] + q['rect'][3] > 10.5]
        for x, y, long, deep in sorted(port, key=lambda q: -q[1] - q[3]):
            if any(x < b and x + long > a for a, b in taken):
                continue  # it lies further in, behind another one
            taken.append((x, x + long))
            a, b = across(x), across(x + long)
            m += line(a, floor - 0.0016, b, floor + 0.0016) + line(a, floor + dh - 0.0016, b, floor + dh + 0.0016)
            m += line(a - 0.0014, floor, a + 0.0014, floor + dh) + line(b - 0.0014, floor, b + 0.0014, floor + dh)
            mid, wide = (a + b) / 2, min(0.040, (b - a) * 0.3)
            m += line(mid - wide, floor + dh * 0.24, mid + wide, floor + dh * 0.30)
            m += line(mid - wide * 0.55, floor + dh * 0.12, mid + wide * 0.55, floor + dh * 0.16)
            r = g.random()
            col, s = ('#ff9a2c', 2.4) if r < 0.07 else ('#1c2a26', 0.3) if r < 0.15 else ('#58d894', g.uniform(0.7, 1.2))
            z = floor + dh * 0.62
            m += cyl(0.0135, 0.006, 12, 0.002).rx(90).at(mid, -0.103, z).mat('steel_dark')
            m += cyl(0.0095, 0.004, 12, 0).rx(90).at(mid, -0.1085, z).glow(col, s, 'always')
            if g.random() < 0.05:
                m += slab(mid - 0.026, -0.112, z - 0.075, mid + 0.026, -0.1105, z + 0.002, 0.001).mat('plastic', '#a8872f')
    # Phones and valves tags hung along the bottom.
    for i in range(6):
        x = -w / 2 + 0.35 + i * 0.09
        m += cyl(0.004, 0.02, 6, 0).rx(90).at(x, -0.10, 0.085).mat('steel') + slab(x - 0.016, -0.114, 0.035, x + 0.016, -0.111, 0.08, 0.001).mat('plastic', ['#8a743a', '#5b6365', '#c9c9c0'][i % 3])
    return m, {'lamps': [lamp((0, -0.13, h * 0.45), (w * 0.4, 0, 0), (0, 0, h * 0.3), '#8fe6c4', 0.22, way='front')]}


@prop('overhead', solid=None, lit='vertex')
def overhead(w=1.6, seed=1, pics='status|trace'):
    """Displays and switches hung from the ceiling, tilted down. z = the ceiling's height."""
    m = Mesh()
    for s in (-1, 1):
        m += pipe([(s * w * 0.36, 0.05, 0), (s * w * 0.36, 0.05, -0.32)], 0.018, 0, 8).mat('steel')
    q = slab(-w / 2, -0.02, -0.46, w / 2, 0.16, 0, 0.012).mat('paint_worn', '#3f474a').worn(1.0)
    names = pics.split('|')
    n = len(names) + 1
    for i in range(n):
        x = -w / 2 + w * (i + 0.5) / n
        if i < len(names):
            q += screen(names[i], w / n - 0.09, None, 1.4).at(x, -0.030, -0.40)
        else:
            q += switches(8, 6, w / n - 0.08, 0.36, seed, 0.3).at(x, -0.022, -0.41)
    m += q.rx(-16).at(0, 0, -0.14)
    m += cable([(w * 0.2, 0.10, -0.2), (w * 0.22, 0.20, -0.1), (w * 0.22, 0.2, 0)], 0.008)
    return m


@prop('chart_table', lit='atlas', density=22, spots=[{'x': -0.35, 'y': -0.75, 'turn': 180, 'pose': 'lean'}, {'x': 0.35, 'y': 0.75, 'turn': 0, 'pose': 'lean'}])
def chart_table(w=1.7, d=1.0, pic='nav', body='#4a5356'):
    """A chart table: a display lying flat under armoured glass, with rails to lean on."""
    m = slab(-w / 2 + 0.12, -d / 2 + 0.12, 0, w / 2 - 0.12, d / 2 - 0.12, 0.10, 0.01).mat('steel_dark')
    m += slab(-w / 2 + 0.08, -d / 2 + 0.08, 0.10, w / 2 - 0.08, d / 2 - 0.08, 0.80, 0.014).mat('paint_worn', body).worn(0.9)
    m += slab(-w / 2, -d / 2, 0.80, w / 2, d / 2, 0.90, 0.014).mat('paint_worn', body).worn(1.0)
    m += display(pic, w - 0.16, d - 0.16, 0.95).rx(-90).at(0, -(d - 0.16) / 2, 0.9015)
    for i in range(3):
        x = -w / 2 + 0.10 + (w - 0.2) * (i + 0.5) / 3
        m += front(w / 3 - 0.10, 0.22, body, 'paint_worn', n=i).at(x - w / 6 + 0.05, -d / 2 + 0.08, 0.50)
        m += front(w / 3 - 0.10, 0.22, body, 'paint_worn', n=i + 4).at(x - w / 6 + 0.05, -d / 2 + 0.08, 0.24)
    m += sweep([(x, y, 0.93) for x, y in rrect(w + 0.08, d + 0.08, 0.08, 4)] + [(w / 2 + 0.04, d / 2 - 0.04, 0.93)], circle(0.013, 8), caps=False, angle=100).mat('steel').worn(1.0)
    for x in (-w * 0.36, 0, w * 0.36):
        for s in (-1, 1):
            m += pipe([(x, s * d / 2, 0.86), (x, s * (d / 2 + 0.04), 0.93)], 0.008, 0, 6).mat('steel')
    return m, {'lamps': [lamp((0, 0, 0.92), (w * 0.4, 0, 0), (0, d * 0.4, 0), '#a9d6ea', 0.6, way='up')]}


@prop('podium', lit='atlas', density=20, spots=[{'x': 0.0, 'y': 0.45, 'turn': 0, 'pose': 'stand'}])
def podium(tint='#4a5356', mat='paint_worn'):
    """A briefing lectern of plate. The speaker stands behind it (+Y)."""
    m = slab(-0.30, -0.22, 0, 0.30, 0.22, 0.05, 0.008).mat('steel_dark')
    m += slab(-0.26, -0.18, 0.05, 0.26, -0.155, 1.05, 0.005).mat(mat, tint).worn(1.0)
    for s in (-1, 1):
        m += cheek([(-0.18, 0.05), (0.18, 0.05), (0.18, 1.0), (-0.18, 1.12)], 0.022, 0.004).mat(mat, tint).worn(1.0).at(s * 0.25, 0, 0)
    m += slab(-0.30, -0.24, 0, 0.30, 0.24, 0.025, 0.006).rx(-16).at(0, 0, 1.06).mat(mat, tint).worn(1.0)
    m += pipe([(0.2, -0.1, 1.1), (0.2, -0.08, 1.28), (0.12, 0.06, 1.34)], 0.006, 0.08, 6).mat('steel_dark')
    m += decal('sign:crest', h=0.24).at(0, -0.1812, 0.55)
    return m


@prop('intercom', solid=None)
def intercom(tint='#565f61'):
    """A wall handset with a call lamp. Put it at z = 1.35."""
    m = slab(-0.09, -0.045, 0, 0.09, 0, 0.26, 0.010).mat('paint_worn', tint).worn(1.0)
    m += slab(-0.07, -0.05, 0.14, 0.005, -0.043, 0.235, 0.002).mat('perf', '#2a2d30')
    m += box(0.05, 0.05, 0.06, 0.014).at(0.05, -0.065, 0.185).mat('plastic', '#17181a') + box(0.05, 0.05, 0.06, 0.014).at(0.05, -0.065, 0.02).mat('plastic', '#17181a') + box(0.036, 0.028, 0.20, 0.012).at(0.05, -0.080, 0.03).mat('plastic', '#17181a')
    for i in range(3):
        m += cyl(0.009, 0.008, 10, 0.002).rx(90).at(-0.055 + 0.028 * i, -0.045, 0.10).mat('plastic', ['#b9b9b0', '#8a7432', '#5f666b'][i])
    m += led(-0.055, -0.045, 0.06, '#59e38a', 0.006)
    m += pipe([(0.05, -0.07, 0.015), (0.05, -0.08, -0.06), (-0.02, -0.05, -0.10), (-0.04, -0.02, 0.0)], 0.005, 0.04, 6).mat('plastic', '#17181a')
    return m


@prop('desk_phone', solid=None)
def desk_phone(tint='#1d2021'):
    """A black desk telephone with a dial."""
    m = stack([(0, 0.105, 0.090, 0, 0, 4), (0.012, 0.105, 0.090, 0, 0, 4), (0.050, 0.075, 0.062, 0, 0.012, 3.5), (0.075, 0.060, 0.040, 0, 0.022, 3)], 20).mat('plastic', tint)
    m += lathe([(0, 0.010), (0.030, 0.010), (0.036, 0.007), (0.038, 0)], 20).rx(28).at(0, -0.030, 0.044).mat('steel')
    for i in range(10):
        a = math.radians(40 + 28 * i)
        m += cyl(0.0042, 0.0012, 8, 0).at(0.026 * math.cos(a), 0.026 * math.sin(a), 0.0102).rx(28).at(0, -0.030, 0.044).mat('plastic', '#0f1011')
    q = box(0.050, 0.055, 0.034, 0.014).at(-0.088, 0, 0) + box(0.050, 0.055, 0.034, 0.014).at(0.088, 0, 0) + box(0.19, 0.030, 0.026, 0.012).at(0, 0, 0.022)
    m += q.rx(-6).at(0, 0.028, 0.072).mat('plastic', tint)
    m += pipe([(-0.10, 0.03, 0.075), (-0.15, 0.02, 0.012), (-0.13, 0.08, 0.008), (-0.06, 0.085, 0.012)], 0.0038, 0.03, 6).mat('rubber_flat')
    return m
