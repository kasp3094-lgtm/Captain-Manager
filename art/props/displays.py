"""The big displays on the bridge and in the combat centre: sensors where another ship would have windows.
Armoured glass over lit plates in bolted frames, and banks of equipment under them to work them from. What
they show is drawn while the game runs (src/render/displays/); content/ship/displays.yaml lists them. And
the directors the lookouts aim the lenses on the mast with."""
import math

from kit.graphics import decal, display
from kit.mesh import Mesh, bar, cyl, extrude, lathe, pipe, rrect, slab
from kit.parts import cable, crt, front, gauge, keyboard, knob, led, rng, switches
from kit.scene import lamp, prop, screen
from props.command import cheek

FRAME = 0.085  # how wide the frame round a picture is
RECESS = 0.046  # how far behind the frame's face the glass lies
# The light each gives the room: the colour of its picture, and how much of it.
GLOW = {
    'view': ('#a3b6c8', 0.62), 'plot': ('#86bcd6', 0.34), 'contact': ('#94bccb', 0.34),
    'array': ('#86d2b2', 0.34), 'course': ('#8ab8dc', 0.32), 'ship': ('#b2cac4', 0.36),
}


def bolts(m: Mesh, points, y=0.0, r=0.0105) -> None:
    for x, z in points:
        m += cyl(r, 0.009, 6, 0, r * 0.86).rx(90).at(x, y, z).mat('steel')


def louvre(w, h, tint, n=None) -> Mesh:
    """A vent in a plate, `w` by `h`, its lower left corner at the origin, facing -Y."""
    n = n or max(3, int(h / 0.042))
    m = slab(0, -0.004, 0, w, 0.0, h, 0.002).mat('steel_dark')
    for i in range(n):
        z = h * (i + 0.5) / n
        m += slab(0.012, -0.016, -0.007, w - 0.012, -0.002, 0.007, 0).rx(-28).at(0, 0, z).mat('paint_worn', tint)
    for a in (slab(-0.012, -0.014, -0.012, w + 0.012, 0, 0.006, 0.003), slab(-0.012, -0.014, h - 0.006, w + 0.012, 0, h + 0.012, 0.003), slab(-0.012, -0.014, 0, 0.006, 0, h, 0.003), slab(w - 0.006, -0.014, 0, w + 0.012, 0, h, 0.003)):
        m += a.mat('paint_worn', tint).worn(1.0)
    return m


def panel(shows, w, h, cols=4, rows=2, strength=1.2, tint='#3b4542', deep=0.20):
    """A display: lit plates behind armoured glass, `cols` by `rows` of them with a narrow seam between, in a
    bolted frame under a visor. Its face is at Y = 0 and its back at Y = `deep`; its picture is `w` by `h`,
    centred, from Z = 0 up. Returns it with its lamp and its place for screen()."""
    b = FRAME
    W, H = w + 2 * b, h + 2 * b
    m = extrude(rrect(W, H, 0.030, 3), deep, 0.014, holes=[rrect(w, h, 0.016, 3)]).rx(90).at(0, deep, h / 2).mat('paint_worn', tint).worn(1.0)
    m += slab(-W / 2 + 0.03, RECESS + 0.004, -b + 0.03, W / 2 - 0.03, RECESS + 0.014, h + b - 0.03, 0).mat('steel_dark')
    m += display(f'live:{shows}', w + 0.004, h + 0.004, strength).at(0, RECESS, -0.002)
    for i in range(1, cols):
        x = -w / 2 + w * i / cols
        m += slab(x - 0.0045, RECESS - 0.007, 0, x + 0.0045, RECESS + 0.002, h, 0.001).mat('rubber_flat', '#101314')
    for j in range(1, rows):
        m += slab(-w / 2, RECESS - 0.006, h * j / rows - 0.0045, w / 2, RECESS + 0.002, h * j / rows + 0.0045, 0.001).mat('rubber_flat', '#101314')
    # Bolts along the frame, a plate over every corner, and clamps on the seams' ends.
    nx, nz = max(3, round(W / 0.34)), max(3, round(H / 0.34))
    row = [(-W / 2 + b / 2 + (W - b) * i / nx, z) for i in range(1, nx) for z in (-b / 2, h + b / 2)]
    row += [(x, -b / 2 + (H - b) * j / nz) for j in range(1, nz) for x in (-W / 2 + b / 2, W / 2 - b / 2)]
    bolts(m, row)
    for sx in (-1, 1):
        for z, sz in ((-b, 1), (h + b, -1)):
            q = extrude([(0, 0), (0.24, 0), (0.24, 0.068), (0.092, 0.074), (0.074, 0.092), (0.068, 0.24), (0, 0.24)], 0.011, 0.003).rx(90).mat('paint_worn', '#2f3735').worn(1.0)
            bolts(q, ((0.036, 0.036), (0.205, 0.034), (0.034, 0.205)), -0.011, 0.009)
            m += _flip(q, sx, sz).at(-sx * (W / 2 - 0.006), 0, z + sz * 0.006)
    for i in range(1, cols):
        x = -w / 2 + w * i / cols
        for z0, z1 in ((-0.050, 0.012), (h - 0.012, h + 0.050)):
            m += slab(x - 0.026, -0.010, z0, x + 0.026, RECESS - 0.004, z1, 0.004).mat('steel_dark')
    # The visor keeps the lamps overhead off the glass.
    m += cheek([(deep, h + b - 0.004), (deep, h + b + 0.040), (-0.150, h + b + 0.012), (-0.152, h + b - 0.014), (-0.020, h + b - 0.004)], W - 0.02, 0.004).mat('paint_worn', '#2f3735').worn(0.9)
    # Its number and name on the frame, a lamp that says it is alive, and grips to pull a plate out by.
    m += decal(f'stencil:display-{shows}', h=0.036).at(-W / 2 + 0.44, -0.0015, -b + 0.026)
    m += led(W / 2 - 0.26, -0.001, -b / 2, '#59e38a', 0.0055) + led(W / 2 - 0.29, -0.001, -b / 2, '#ffb040', 0.0045, 1.2)
    for i in range(cols):
        x = -w / 2 + w * (i + 0.5) / cols
        if abs(x + W / 2 - 0.44) > 0.30:
            m += pipe([(x - 0.055, 0, -b * 0.45), (x - 0.055, -0.026, -b * 0.45), (x + 0.055, -0.026, -b * 0.45), (x + 0.055, 0, -b * 0.45)], 0.0055, 0.012, 6).mat('steel')
    colour, much = GLOW[shows]
    light = ((0, -0.10, h * 0.5), (w * 0.46, 0, 0), (0, 0, h * 0.42), colour, much * strength)
    return m, light, {'c': (0, RECESS, h / 2), 'w': w, 'h': h}


def _flip(q: Mesh, sx, sz) -> Mesh:
    """Mirrors a corner plate into its corner: `sx`, `sz` say which way it reaches from there."""
    q = q.copy()
    if sx < 0:
        q.p[:, 0] *= -1
        q.n[:, 0] *= -1
    if sz < 0:
        q.p[:, 2] *= -1
        q.n[:, 2] *= -1
    if sx * sz < 0:
        q.t = q.t[:, ::-1]
    return q


BANK = 0.46  # how deep a bank of equipment is
LOW, HIGH = 0.90, 1.10  # its slope, from the front edge to the display
SECTION = [(0, 0), (-BANK + 0.07, 0), (-BANK + 0.07, 0.10), (-BANK, 0.10), (-BANK, LOW), (0, HIGH)]


def bank(w, seed=1, pics='optics|heat', body='#4d5759', top='#3b4346'):
    """Stands under a display, its back at Y = 0: what feeds it below, behind doors and louvres, and on the
    slope what it is worked with: small tubes, switches, gauges, a set of keys."""
    g = rng(seed)
    m = Mesh()
    for s in (-1, 1):
        m += cheek(SECTION, 0.028, 0.005).mat('paint_worn', body).worn(1.0).at(s * (w / 2 - 0.014), 0, 0)
    a, b = -w / 2 + 0.028, w / 2 - 0.028
    m += slab(a, -BANK + 0.07, 0, b, -BANK + 0.09, 0.10, 0).mat('steel_dark')
    m += slab(a, -BANK + 0.004, 0.10, b, -BANK + 0.03, LOW, 0).mat('paint_worn', body)
    slope = math.degrees(math.atan2(HIGH - LOW, BANK))
    long = math.hypot(HIGH - LOW, BANK)
    m += slab(a, 0, 0, b, 0.02, long, 0.002).rx(slope - 90).at(0, -BANK, LOW).mat('paint_worn', top).worn(0.8)
    m += pipe([(a, -BANK - 0.004, LOW - 0.004), (b, -BANK - 0.004, LOW - 0.004)], 0.012, 0, 8).mat('steel').worn(1.0)

    def on(x, up, q):
        """Lays something built upright, facing -Y, on the slope, its foot `up` from the front edge."""
        return q.rx(slope - 90).at(x, -BANK + up * math.cos(math.radians(slope)), LOW + up * math.sin(math.radians(slope)))

    names = pics.split('|')
    n = max(2, round(w / 0.66))
    tubes = sorted({round((i + 0.5) * n / len(names) - 0.5): name for i, name in enumerate(names)}.items())
    tubes = dict(tubes)
    k = w / n
    for i in range(n):
        x = -w / 2 + k * (i + 0.5)
        # On the slope.
        if i in tubes:
            m += on(x - k * 0.14, 0.13, crt(tubes[i], k * 0.62, 0.30, 1.5, '#23282a', 0.05).at(0, -0.026, 0))
            m += on(x + k * 0.34, 0.15, switches(3, 6, 0.13, 0.27, seed * 7 + i, 0.3, plain=True).at(0, -0.002, 0))
            m += on(x - k * 0.14, 0.035, switches(10, 1, k * 0.56, 0.05, seed * 3 + i, 0.2, plain=True).at(0, -0.002, 0))
        elif i % 3 == 0:
            m += on(x, 0.17, slab(-k * 0.42, -0.006, 0, k * 0.42, 0, 0.27, 0.003).mat('paint_worn', '#454d50'))
            for j in range(3):
                m += on(x - 0.17 + 0.17 * j, 0.33, gauge(0.050, f'dial:{1 + (i + j) % 4}').at(0, -0.006, 0))
                m += on(x - 0.17 + 0.17 * j, 0.215, knob(0.016, 0.022).at(0, -0.006, 0))
            q = keyboard(0.36, 0.11).rx(slope).at(x, -BANK + 0.088, LOW + 0.040)
            m += q
        else:
            m += on(x, 0.20, switches(9, 5, k * 0.80, 0.24, seed * 11 + i, 0.28, plain=True).at(0, -0.002, 0))
            m += on(x, 0.055, switches(7, 2, k * 0.62, 0.085, seed * 13 + i, 0.15, ('#ffb040',), plain=True).at(0, -0.002, 0))
        if i:
            m += on(-w / 2 + k * i, 0.02, slab(-0.003, -0.004, 0, 0.003, 0, long - 0.04, 0).mat('steel_dark'))
        # Below: doors, louvres and drawers.
        kind = int(g.integers(3)) if i not in tubes else 1
        if kind == 1:
            m += louvre(k - 0.12, 0.30, body).at(x - k / 2 + 0.06, -BANK + 0.004, 0.50)
            m += front(k - 0.06, 0.28, body, 'paint_worn', n=i).at(x - k / 2 + 0.03, -BANK + 0.004, 0.14)
        elif kind == 2:
            for j in range(3):
                m += front(k - 0.06, 0.22, body, 'paint_worn', n=i + j).at(x - k / 2 + 0.03, -BANK + 0.004, 0.14 + 0.24 * j)
        else:
            m += front(k - 0.06, 0.68, body, 'paint_worn', n=i).at(x - k / 2 + 0.03, -BANK + 0.004, 0.14)
    return m


# The wall across the bow: a wide display in the middle and one either side, turned towards the captain.
MIDDLE, WING, TURN, FOOT = (5.2, 1.98), (2.95, 1.98), 20.0, 1.22
FACE = -0.42  # how far the middle one's face stands off the bulkhead


@prop('display_wall', lit='atlas', density=18)
def display_wall(body='#4d5759', tint='#3b4542'):
    """Three big displays side by side across the bow, optics between plot and contact, their equipment in a
    bank under them with a rail along it. Its back is at Y = 0, on the bulkhead; Z = 0 is the deck. Racks go
    in the bays at its ends, 1.35 m wide."""
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    half = WING[0] / 2 + FRAME
    joint = MIDDLE[0] / 2 + FRAME + 0.055
    wing = (joint + half * c, FACE - half * s)  # the middle of the right one's face
    m, lamps, shows, solid = Mesh(), [], [], []

    def place(q, side):
        """From a display's own space (X along it, face at Y = 0) to the wall's."""
        return q.at(0, FACE, 0) if not side else q.rz(-side * TURN).at(side * wing[0], wing[1], 0)

    def point(x, y, z, side):
        if not side:
            return x, FACE + y, z
        return side * wing[0] + x * c + y * side * s, wing[1] - side * x * s + y * c, z

    for side, id, (w, h), cols, pics in ((0, 'view', MIDDLE, 4, 'optics|heat|ladar|gravity'), (-1, 'plot', WING, 2, 'tactical|plot'), (1, 'contact', WING, 2, 'trace|scope')):
        q, (at, u, v, colour, much), seen = panel(id, w, h, cols, 2, tint=tint)
        m += place(q.at(0, 0, FOOT), side)
        t = math.radians(-side * TURN)
        lamps.append(lamp(point(at[0], at[1], at[2] + FOOT, side), (u[0] * math.cos(t), u[0] * math.sin(t), 0), v, colour, much, way='front'))
        x, y, z = seen['c']
        shows.append(screen(id, point(x, y, z + FOOT, side), w, h, -side * TURN))
        # The bank under it; a wing's is cut short where it meets the middle one.
        wide = w + 2 * FRAME - (0.17 if side else 0.02)
        m += place(bank(wide, 3 + side, pics, body).at(side * 0.075, 0, 0), side)
        # Between bank and frame: a kick plate with a louvre.
        m += place(slab(-w / 2 - FRAME, 0.02, 1.0, w / 2 + FRAME, 0.05, FOOT - FRAME + 0.01, 0).mat('steel_dark'), side)
    # Piers where they meet, from the deck to the ceiling, with the bank's end between them.
    for side in (-1, 1):
        q = slab(-0.075, -0.060, 0, 0.075, 0.16, 3.46, 0.010).mat('paint_worn', body).worn(1.0)
        q += slab(-0.050, -0.068, 1.25, 0.050, -0.058, 3.2, 0.004).mat('paint_worn', '#2f3735').worn(0.9)
        for k in range(7):
            q += cyl(0.010, 0.010, 6, 0.002).rx(90).at(0, -0.068, 1.35 + 0.29 * k).mat('steel')
        q += cheek([(y - 0.028 if y < 0 else y, z + (0.012 if z > 0.5 else 0)) for y, z in SECTION], 0.21, 0.006).mat('paint_worn', body).worn(1.0)
        for k in range(3):
            q += cyl(0.011, 0.010, 6, 0.002).rx(90).at(0, -BANK - 0.028, 0.24 + 0.27 * k).mat('steel')
        m += q.rz(-side * TURN / 2).at(side * (joint - 0.01), FACE - 0.008, 0)
    # The bays at the ends: the side of the wing, and a plate with a louvre over the racks.
    end = point(half, 0, 0, 1)
    for side in (-1, 1):
        x = side * end[0]
        m += slab(min(x, x + side * 0.03), end[1], 0, max(x, x + side * 0.03), 0, 3.40, 0.006).mat('paint_worn', body).worn(0.8)
        x0, x1 = sorted((x, side * 6.985))
        m += slab(x0, end[1] + 0.06, 2.10, x1, end[1] + 0.09, 3.46, 0.006).mat('paint_worn', body).worn(0.8)
        m += louvre(0.86, 0.52, body).at((x0 + x1) / 2 - 0.43, end[1] + 0.06, 2.52)
        m += slab(x0, end[1], 2.075, x1, end[1] + 0.09, 2.11, 0.004).mat('steel_dark')
        bolts(m, [(x0 + 0.07 + (x1 - x0 - 0.14) * i / 4, z) for i in range(5) for z in (2.20, 3.36)], end[1] + 0.06)
    # A lid over it all, and the cables that come down into it.
    lid = [(-6.985, 0), (6.985, 0), (6.985, end[1] + 0.06), (end[0], end[1] + 0.02), (joint, FACE + 0.02), (-joint, FACE + 0.02), (-end[0], end[1] + 0.02), (-6.985, end[1] + 0.06)]
    m += extrude(lid, 0.025, 0.004).at(0, 0, 3.375).mat('steel_dark')
    g = rng(4)
    for i in range(16):
        x = -5.2 + 10.4 * (i + g.uniform(0.2, 0.8)) / 16
        y = FACE - max(0.0, abs(x) - joint) * s / c + 0.12
        r = g.uniform(0.010, 0.024)
        m += pipe([(x, y, 3.38), (x, y, 3.47), (x + g.uniform(-0.1, 0.1), y + 0.05, 3.60)], r, 0.03, 7).mat('rubber_flat' if i % 3 else 'steel_dark')
        m += cyl(r + 0.010, 0.03, 10, 0.004).at(x, y, 3.395).mat('steel')
    # The rail to hold on to when she turns, in one piece from end to end.
    off = -BANK - 0.075
    meet = point((wing[1] + off * c - FACE - off) / s, off, 0, 1)[0]  # where the wing's rail meets the middle's
    ends = [point(half - 0.06, off, 0.955, 1), point(half - 0.06, off + 0.07, 0.955, 1)]
    path = [(-ends[1][0], *ends[1][1:]), (-ends[0][0], *ends[0][1:]), (-meet, FACE + off, 0.955), (meet, FACE + off, 0.955), ends[0], ends[1]]
    m += pipe(path, 0.017, 0.06, 10).mat('steel').worn(1.0)
    feet = [(x, 0) for x in (-2.2, -1.1, 0, 1.1, 2.2)] + [(x, side) for side in (-1, 1) for x in (-0.95, 0.0, 0.95)]
    for x, side in feet:
        m += bar([point(x, off, 0.955, side), point(x, -BANK, 0.885, side)], 0.030, 0.012).mat('steel_dark')
    # What people walk into: the middle, and the wings in steps.
    solid.append([-joint, FACE - BANK - 0.02, 0, joint, 0, 3.4])
    for side in (-1, 1):
        for i in range(6):
            t0, t1 = -half + 2 * half * i / 6, -half + 2 * half * (i + 1) / 6
            a, b = point(side * t0, 0, 0, side), point(side * t1, -BANK - 0.02, 0, side)
            solid.append([min(a[0], b[0]), b[1], 0, max(a[0], b[0]), 0, 3.4])
    # Places to stand and read them, a hand on the rail.
    spots = []
    for x, side in ((-0.55, -1), (0.65, -1), (-0.65, 1), (0.55, 1)):
        px, py, _ = point(x, off - 0.33, 0, side)
        spots.append({'x': px, 'y': py, 'turn': 180 - side * TURN, 'pose': 'lean'})
    return m, {'lamps': lamps, 'shows': shows, 'solid': solid, 'spots': spots}


@prop('big_display', solid=None, lit='atlas', density=18)
def big_display(shows='array', w=3.3, h=1.75, cols=3, rows=2, tint='#3b4542'):
    """A big display on a wall. Z = 0 is the lower edge of its picture."""
    m, (at, u, v, colour, much), seen = panel(shows, w, h, cols, rows, tint=tint, deep=0.15)
    back = 0.17
    for x in (-w * 0.32, w * 0.32):  # what it hangs on
        m += slab(x - 0.06, 0.14, -0.02, x + 0.06, back + 0.02, h + 0.02, 0.006).mat('steel_dark')
    for i, x in enumerate((-w * 0.41, -w * 0.39, w * 0.37)):
        m += cable([(x, 0.07, h + FRAME - 0.02), (x, 0.08, h + FRAME + 0.10), (x + 0.02, back - 0.01, h + FRAME + 0.16), (x + 0.02, back - 0.01, h + FRAME + 0.42)], 0.011 - 0.002 * (i % 2), '#17191a', 0.05)
    x, y, z = seen['c']
    out = lambda p: (p[0], p[1] - back, p[2])  # noqa: E731
    return m.at(0, -back, 0), {
        'lamps': [lamp(out(at), u, v, colour, much, way='front')],
        'shows': [screen(shows, out((x, y, z)), w, h)],
    }


@prop('display_bank', lit='atlas', density=20)
def display_bank(w=3.4, seed=1, pics='sensors|trace', body='#4d5759'):
    """The bank of equipment under a display on a wall, with its rail."""
    m = bank(w, seed, pics, body).at(0, BANK / 2, 0)
    off = -BANK / 2 - 0.075
    m += pipe([(-w / 2 + 0.05, off + 0.07, 0.955), (-w / 2 + 0.05, off, 0.955), (w / 2 - 0.05, off, 0.955), (w / 2 - 0.05, off + 0.07, 0.955)], 0.017, 0.05, 10).mat('steel').worn(1.0)
    n = max(2, round(w / 1.1))
    for i in range(n + 1):
        x = -w / 2 + 0.10 + (w - 0.20) * i / n
        m += bar([(x, off, 0.955), (x, -BANK / 2, 0.885)], 0.030, 0.012).mat('steel_dark')
    m += slab(-w / 2, BANK / 2 - 0.02, HIGH - 0.02, w / 2, BANK / 2, HIGH + 0.012, 0.004).mat('steel_dark')
    return m, {'solid': [[-w / 2, -BANK / 2 - 0.05, 0, w / 2, BANK / 2, HIGH]]}


@prop('optic_director', solid=[[-0.32, -0.26, 0, 0.32, 0.20, 1.5]], spots=[{'x': 0.0, 'y': -0.62, 'turn': 180, 'pose': 'stand'}])
def optic_director(pic='optics', seed=1, tilt=20.0, tint='#4a5356'):
    """Where a lookout works one of the lenses on the mast: a hooded display in a yoke on a post, turned
    with two grips, and the switches for lens, filter and heat under it."""
    post = [(0, 0), (0.21, 0), (0.21, 0.014), (0.085, 0.034), (0.066, 0.06), (0.058, 0.80), (0.082, 0.82), (0.082, 0.88), (0, 0.88)]
    m = lathe(post, 20, 40).mat('paint_worn', tint).worn(0.9)
    for i in range(6):
        a = math.radians(60 * i + 15)
        m += cyl(0.012, 0.012, 6, 0).at(0.172 * math.cos(a), 0.172 * math.sin(a), 0.014).mat('steel')
    m += cyl(0.100, 0.026, 20, 0.004).at(0, 0, 0.88).mat('steel').worn(1.0)
    # What holds the head: a cross piece on the bearing and an arm either side.
    m += slab(-0.335, -0.055, 0.906, 0.335, 0.055, 0.945, 0.008).mat('paint_worn', '#3a4245').worn(1.0)
    for s in (-1, 1):
        m += cheek([(-0.052, 0.945), (0.052, 0.945), (0.040, 1.300), (-0.040, 1.300)], 0.030, 0.006).at(s * 0.320, 0, 0).mat('paint_worn', '#3a4245').worn(1.0)
        m += cyl(0.030, 0.022, 14, 0.004).ry(90 * s).at(s * 0.335, 0, 1.245).mat('steel')
    # The head: a picture tube deep in its hood, its works behind.
    w, h = 0.585, 0.420
    q = crt(pic, w, h, 1.5, '#2e3638', 0.10).at(0, -0.05, -h / 2)
    q += slab(-w / 2 + 0.05, 0.05, -h / 2 + 0.05, w / 2 - 0.05, 0.155, h / 2 - 0.04, 0.02).mat('paint_worn', tint).worn(0.9)
    for s in (-1, 1):
        q += cheek([(-0.05, -h / 2 + 0.03), (-0.05, h / 2), (-0.190, h / 2 + 0.006), (-0.165, h / 2 - 0.10)], 0.010, 0.002).at(s * (w / 2 - 0.005), 0, 0).mat('paint_worn', '#2e3638').worn(0.8)
    q += slab(-w / 2, -0.190, h / 2 - 0.004, w / 2, -0.04, h / 2 + 0.008, 0.003).mat('paint_worn', '#2e3638').worn(1.0)
    q += slab(-w / 2 + 0.004, -0.196, h / 2 - 0.010, w / 2 - 0.004, -0.184, h / 2 + 0.013, 0.004).mat('rubber_flat')
    m += q.rx(-tilt).at(0, 0, 1.245)
    # Under it a plate of switches, leaning towards whoever works it, and the grips to turn it with.
    m += slab(-0.275, -0.012, 0, 0.275, 0.012, 0.125, 0.004).rx(-38).at(0, -0.150, 0.935).mat('paint_worn', '#3a4245').worn(1.0)
    k = switches(9, 2, 0.30, 0.075, seed + 20, 0.35, plain=True).at(-0.09, -0.014, 0.026) + led(0.100, -0.013, 0.094, '#59e38a') + led(0.125, -0.013, 0.094, '#ffb040')
    for i in range(3):
        k += knob(0.015, 0.020).at(0.110 + 0.060 * i, -0.012, 0.052)
    m += k.rx(-38).at(0, -0.150, 0.935)
    for s in (-1, 1):
        m += bar([(s * 0.12, -0.04, 0.925), (s * 0.12, -0.225, 0.965), (s * 0.14, -0.225, 1.000)], 0.030, 0.012).mat('steel_dark')
        m += pipe([(s * 0.12, -0.222, 1.000), (s * 0.335, -0.222, 1.010)], 0.0125, 0, 8).mat('steel')
        m += pipe([(s * 0.165, -0.222, 1.002), (s * 0.330, -0.222, 1.0095)], 0.0185, 0, 10).mat('rubber_flat')
        m += slab(s * 0.145 - 0.012, -0.240, 1.004, s * 0.145 + 0.012, -0.205, 1.030, 0.005).mat('plastic', '#1d1f21')
        m += cable([(s * 0.10, 0.10, 1.20), (s * 0.11, 0.17, 1.04), (s * 0.05, 0.10, 0.80), (s * 0.03, 0.068, 0.55), (s * 0.03, 0.074, 0.06), (s * 0.06, 0.20, 0.012)], 0.0075, '#17191a', 0.05)
    a = math.radians(tilt)
    face = (0, -0.13 * math.cos(a), 1.245 + 0.13 * math.sin(a))
    light = lamp(face, (w * 0.42, 0, 0), (0, h * 0.36 * math.sin(a), h * 0.36 * math.cos(a)), '#a8d8c2', 0.55, way='front')
    return m, {'lamps': [light]}
