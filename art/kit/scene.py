"""Props, rooms, and how a room is put together.

A prop is a function that returns a Mesh, registered with @prop. A Room collects props and
surfaces; kit/bake.py lights it and kit/export.py writes it for the game.

Positions in a room use the deck plan: x metres from the bow, y metres from the starboard side,
z metres above the deck. `face` says which way a thing's front looks: 'fwd', 'aft', 'stbd',
'port', or degrees clockwise on the plan from 'stbd'.
"""
from __future__ import annotations

import hashlib
import inspect
import math
from dataclasses import dataclass, field

import numpy as np

from .mesh import Mesh, srgb

PROPS: dict[str, dict] = {}
_built: dict[tuple, 'Prop'] = {}


@dataclass
class Lamp:
    """A rectangle that gives light: centre, half-width, half-height (all vectors), colour."""

    c: np.ndarray
    u: np.ndarray
    v: np.ndarray
    rgb: np.ndarray
    group: int = 0
    two_sided: bool = False


# Which way a prop's lamp shines, in the prop's own space (its front looks along -Y).
WAYS = {'front': (0, -1, 0), 'back': (0, 1, 0), 'up': (0, 0, 1), 'down': (0, 0, -1), 'left': (-1, 0, 0), 'right': (1, 0, 0)}


def lamp(c, u, v, colour, strength, group=2, way=None, two=False) -> Lamp:
    """The light a prop gives: a rectangle with its middle at `c` and half-sides `u` and `v`. It shines
    straight out of the rectangle, on the side nearest to `way`; without `way`, along u × v. With
    `two`, on both sides. `python art/tools/lamps.py` finds the ones that shine into their own shade."""
    c, u, v = (np.array(q, float) for q in (c, u, v))
    if way and np.cross(u, v) @ np.array(WAYS[way]) < 0:
        v = -v
    return Lamp(c, u, v, srgb(colour) * strength, group, two)


def screen(id, c, w, h, turn=0.0) -> dict:
    """A display the captain can look at closely (content/ship/displays.yaml): the middle of its picture
    in the prop's own space, its size, and how far it is turned from facing -Y (as a spot's `turn`)."""
    return {'id': id, 'c': c, 'w': w, 'h': h, 'turn': turn}


@dataclass
class Prop:
    name: str
    mesh: Mesh
    lit: str = 'vertex'  # 'vertex' (small, detailed things) or 'atlas' (big flat ones)
    density: float = 20  # light texels per metre, for 'atlas'
    solid: list = field(default_factory=list)  # boxes the captain bumps into: x0 y0 z0 x1 y1 z1
    spots: list = field(default_factory=list)  # places people use it from
    lamps: list = field(default_factory=list)
    clock: tuple | None = None  # a clock's dial: how far it stands out, its radius, hours ahead
    shows: list = field(default_factory=list)  # displays the captain can look at closely: see screen()
    uv2: np.ndarray | None = None
    tile: tuple = (0, 0)


def prop(name, lit='vertex', density=20, solid='box', spots=(), lamps=None):
    """Registers a prop. `solid`: 'box' for its bounding box, None, or a list of boxes."""

    def wrap(fn):
        PROPS[name] = {'fn': fn, 'lit': lit, 'density': density, 'solid': solid, 'spots': list(spots), 'lamps': lamps}
        return fn

    return wrap


def build_prop(name: str, **kw) -> Prop:
    key = (name, tuple(sorted((k, str(v)) for k, v in kw.items())))
    if key in _built:
        return _built[key]
    if name not in PROPS:
        raise KeyError(f'no prop called {name!r}')
    d = PROPS[name]
    out = d['fn'](**kw)
    extra = {}
    if isinstance(out, tuple):
        out, extra = out
    lo, hi = out.bounds()
    solid = extra.get('solid', d['solid'])
    if solid == 'box':
        solid = [[*lo.tolist(), *hi.tolist()]]
    p = Prop(
        name if not kw else f'{name}~{hashlib.md5(repr(key).encode()).hexdigest()[:7]}',
        out, extra.get('lit', d['lit']), extra.get('density', d['density']), solid or [],
        extra.get('spots', d['spots']), extra.get('lamps', d['lamps'] or []), extra.get('clock'), extra.get('shows', []),
    )
    if p.lit == 'atlas':
        unwrap(p)
    else:
        p.mesh = p.mesh.copy().split()
        corner_tiles(p)
    _built[key] = p
    return p


def corner_tiles(p: Prop) -> None:
    """One light texel per corner, in a near-square block."""
    k = len(p.mesh.p)
    w = int(math.ceil(math.sqrt(k)))
    p.tile = (w, int(math.ceil(k / w)))
    i = np.arange(k)
    p.uv2 = np.stack([i % w + 0.5, i // w + 0.5], 1)


def unwrap(p: Prop) -> None:
    """Gives every surface of a prop its own patch of light texels."""
    import xatlas

    m = p.mesh
    a = xatlas.Atlas()
    a.add_mesh(m.p.astype(np.float32), m.t.astype(np.uint32), m.n.astype(np.float32))
    co = xatlas.ChartOptions()
    co.normal_deviation_weight = 1.0
    co.max_cost = 3.0
    po = xatlas.PackOptions()
    po.texels_per_unit = p.density
    po.padding = 1
    po.bilinear = True
    po.rotate_charts = True
    po.create_image = False
    a.generate(chart_options=co, pack_options=po)
    vm, tri, uv = a[0]
    p.mesh = Mesh(m.p[vm], m.n[vm], m.uv[vm], tri.astype(np.int64), m.m[vm], m.c[vm], m.e[vm], m.g[vm])
    p.tile = (a.width, a.height)
    p.uv2 = uv.astype(np.float64) * np.array([a.width, a.height])


FACES = {'port': 0.0, 'aft': 90.0, 'stbd': 180.0, 'fwd': -90.0}


def turn(face) -> float:
    """Degrees to rotate a prop (whose front is -Y) so it faces that way on the plan."""
    if isinstance(face, str):
        return FACES[face]
    return 180.0 - face


def matrix(x, y, z, face, scale=1.0) -> np.ndarray:
    """Prop space to ship space. Ship space here is X = plan x, Y = -plan y, Z = up."""
    a = math.radians(turn(face))
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[:3, :3] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) * scale
    m[:3, 3] = (x, -y, z)
    return m


@dataclass
class Placed:
    prop: Prop
    m: np.ndarray
    tint: np.ndarray | None = None
    solid: bool = True
    tag: str = ''


@dataclass
class Flat:
    """Walls, floors, ceilings and what's fixed to them: lit by projecting onto one plane."""

    mesh: Mesh
    o: np.ndarray
    u: np.ndarray
    v: np.ndarray
    n: np.ndarray
    density: float


class Room:
    """One lighting unit: a room (or several that share light), its things and its lamps."""

    def __init__(self, id: str, x0, y0, x1, y1, z0=0.0, h=2.8, name=''):
        self.id, self.name = id, name
        self.x0, self.y0, self.x1, self.y1, self.z0, self.h = x0, y0, x1, y1, z0, h
        self.placed: list[Placed] = []
        self.flats: list[Flat] = []
        self.loose: list[Mesh] = []  # unlit extras: glows, glass, screens
        self.lamps: list[Lamp] = []
        self.spots: list[tuple] = []
        self.discs: list[tuple] = []  # light from outside: (direction, angular radius, rgb, group)
        self.env = [np.zeros(3), np.zeros(3)]
        self.solids: list[tuple] = []  # boxes in plan space: x0 y0 z0 x1 y1 z1
        self.uses: list[dict] = []
        self.probes_at: list[tuple] | None = None
        self.reflect_at: list[tuple] = []
        self.screens: list[dict] = []
        self.clocks: list[list] = []  # the middle of each dial (x, height, y), its facing, radius, hours ahead
        self.machines: list[dict] = []  # what moves by itself in the game: see machine()
        self.doors: list[dict] = []
        self.dusk = '#a9b9e2'  # what the ceiling's lamps still glow like at night
        self.mood = 1.0  # how bright the eye makes it: below 1 for a room that is meant to be dark
        # Where people walk, if it isn't simply the whole floor: flat pieces x0 y0 x1 y1 z, and
        # slopes x0 y0 x1 y1 z_from z_to axis (heights above z0; the slope runs along x or y).
        self.floors: list[tuple] = []
        self.ramps: list[tuple] = []

    # ---- Things

    def options(self, name, kw, z=0.0) -> dict:
        """A prop's options. Those that reach up to the ceiling are told how high it is above them."""
        if isinstance(name, str) and 'ceil' in inspect.signature(PROPS[name]['fn']).parameters:
            return {'ceil': round(self.h - z, 3), **kw}
        return kw

    def put(self, name, x, y, face='port', z=0.0, tint=None, solid=True, scale=1.0, tag='', use=True, post='', **kw) -> Placed:
        """Stands a prop at (x, y) on the plan, its front looking towards `face`. `tint` is the prop's
        own colour if it has that option, else it multiplies all its colours; `use=False` keeps
        people from using it (a chair that belongs to a console); `post` is what billets.yaml calls
        this one, where there are several alike. Other keywords are the prop's own options."""
        if tint is not None and isinstance(name, str) and 'tint' in inspect.signature(PROPS[name]['fn']).parameters:
            kw['tint'], tint = tint, None
        kw = self.options(name, kw, z)
        p = build_prop(name, **kw) if isinstance(name, str) else name
        q = Placed(p, matrix(x, y, self.z0 + z, face, scale), None if tint is None else srgb(tint), solid, tag)
        self.placed.append(q)
        if solid:
            for b in p.solid:
                self.solids.append(self._box(b, q.m))
        for l in p.lamps:
            self.lamps.append(Lamp(*[self._pt(q.m, l.c)], q.m[:3, :3] @ l.u, q.m[:3, :3] @ l.v, l.rgb, l.group, l.two_sided))
        if p.clock:
            out, r, ahead = p.clock
            c, d = self._pt(q.m, (0, -out, 0)), q.m[:3, :3] @ (0, -1, 0)
            yaw = math.degrees(math.atan2(d[0], d[1])) % 360
            self.clocks.append([round(float(v), 4) for v in (c[0], c[2], -c[1], yaw, r * scale, ahead)])
        for s in p.shows:
            c = self._pt(q.m, s['c'])
            self.screens.append({'id': s['id'], 'x': round(float(c[0]), 3), 'y': round(float(-c[1]), 3), 'z': round(float(c[2] - self.z0), 3),
                                 'yaw': round((180 - (turn(face) + s['turn'])) % 360, 2), 'w': s['w'] * scale, 'h': s['h'] * scale})
        for s in p.spots if use else []:
            # 'z': None is the deck, however high the thing hangs.
            up = s.get('z', 0.0)
            at = self._pt(q.m, np.array([s['x'], s['y'], up or 0.0]))
            t = turn(face)
            # A person's facing on the plan, degrees clockwise from starboard.
            self.uses.append({**{k: v for k, v in s.items() if k not in 'xyz'}, 'x': at[0], 'y': -at[1], 'z': 0.0 if up is None else at[2] - self.z0,
                              'yaw': (180 - (t + s.get('turn', 0))) % 360, 'prop': p.name, **({'post': post} if post else {})})
        return q

    @staticmethod
    def _pt(m, p):
        return m[:3, :3] @ np.asarray(p, float) + m[:3, 3]

    @staticmethod
    def _box(b, m):
        c = np.array([[b[i], b[j], b[k]] for i in (0, 3) for j in (1, 4) for k in (2, 5)])
        q = c @ m[:3, :3].T + m[:3, 3]
        lo, hi = q.min(0), q.max(0)
        return (lo[0], -hi[1], lo[2], hi[0], -lo[1], hi[2])

    def add(self, mesh: Mesh, lit='vertex', density=20, solid=None) -> Placed:
        """A one-off piece already in ship space, with light of its own."""
        c = np.array([(self.x0 + self.x1) / 2, -(self.y0 + self.y1) / 2, self.z0])
        m = mesh.copy()
        m.p = m.p - c
        k = sum(1 for q in self.placed if q.prop.name.startswith(f'{self.id}.'))
        p = Prop(f'{self.id}.{k}', m, lit, density, solid or [])
        if lit == 'atlas':
            unwrap(p)
        else:
            p.mesh.split()
            corner_tiles(p)
        e = np.eye(4)
        e[:3, 3] = c
        q = Placed(p, e)
        self.placed.append(q)
        for b in p.solid:
            self.solids.append(self._box(b, e))
        return q

    def machine(self, kind, x, y, face='port', z=0.0, **how) -> None:
        """Something that moves by itself in the game, where a prop put there would have its origin.
        The room holds what of it stands still; `how` is what the game has to know to move the rest."""
        c = matrix(x, y, self.z0 + z, face)[:3, 3]
        self.machines.append({'kind': kind, 'at': [round(float(v), 4) for v in (c[0], c[2], -c[1])], 'turn': turn(face), **how})

    # ---- Surfaces

    def flat(self, mesh: Mesh, o, u, v, n, density=30) -> None:
        self.flats.append(Flat(mesh, np.array(o, float), np.array(u, float), np.array(v, float), np.array(n, float), density))

    def wall(self, mesh: Mesh, x, y, face, z=0.0, density=30) -> None:
        """A wall built along +X with its room side facing -Y; (x, y) is its left end as seen
        from the room."""
        m = matrix(x, y, self.z0 + z, face)
        q = mesh.copy()
        q._rot(m[:3, :3]).at(*m[:3, 3])
        self.flat(q, m[:3, 3], m[:3, 0], (0, 0, 1), -m[:3, 1], density)

    def fix(self, mesh: Mesh, x, y, face, z=0.0) -> None:
        """Something thin on a wall that is already built: it reads the wall's own light."""
        m = matrix(x, y, self.z0 + z, face)
        q = mesh.copy()
        q._rot(m[:3, :3]).at(*m[:3, 3])
        n = -m[:3, 1]
        mid = q.p.mean(0)
        best = None
        for f in self.flats:
            if f.n @ n < 0.99 or abs((mid - f.o) @ f.n) > 0.6:
                continue
            lo, hi = f.mesh.p.min(0) - 0.01, f.mesh.p.max(0) + 0.01
            if ((mid - n * ((mid - f.o) @ f.n)) >= lo - 0.5).all() and ((mid - n * ((mid - f.o) @ f.n)) <= hi + 0.5).all():
                a = (f.mesh.p @ f.u).min(), (f.mesh.p @ f.u).max()
                if a[0] - 0.02 <= mid @ f.u <= a[1] + 0.02 and (best is None or len(f.mesh.p) > len(best.mesh.p)):
                    best = f
        if best is None:
            self.flat(q, m[:3, 3], m[:3, 0], (0, 0, 1), n, 30)
        else:
            best.mesh += q

    def ghost(self, mesh: Mesh) -> None:
        """Blocks and bounces light in the bake, but isn't part of the room (closed doors)."""
        self.add(mesh.mat('paint', '#7a7d78')).tag = 'ghost'

    def floor(self, mesh: Mesh, density=30) -> None:
        self.flat(mesh, (0, 0, self.z0), (1, 0, 0), (0, 1, 0), (0, 0, 1), density)

    def ceiling(self, mesh: Mesh, density=24) -> None:
        self.flat(mesh, (0, 0, self.z0 + self.h), (1, 0, 0), (0, -1, 0), (0, 0, -1), density)

    def lamp(self, c, u, v, color, strength, group=0, two_sided=False) -> None:
        """Light from a rectangle: centre and half-sides in plan space (x, y, z)."""
        f = lambda q: np.array([q[0], -q[1], q[2]], float)
        cc = f(c)
        cc[2] += self.z0
        self.lamps.append(Lamp(cc, f(u), f(v), srgb(color) * strength, group, two_sided))

    def block(self, x0, y0, x1, y1, z0=0.0, z1=3.0) -> None:
        self.solids.append((x0, y0, self.z0 + z0, x1, y1, self.z0 + z1))
