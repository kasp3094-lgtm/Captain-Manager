"""Paints the seamless textures of every surface in kit/materials.py, and packs them.

Two images per surface, 1024 x 1024: colour (RGB) with a paint mask (alpha: where the part's own
tint applies), and surface: bump direction (red, green), roughness (blue), metal (alpha).
Everything is generated from seeded noise, so it is ours to share and the same every time.

    python art/textures/build.py [names…]      paint, and write a contact sheet
    python art/textures/build.py --pack        also pack into public/assets/ship/*.ktx2
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from kit.cloth import folds  # noqa: E402
from kit.materials import MATERIALS, NAMES, TEXTURED  # noqa: E402
from kit.paths import PUBLIC, WORK  # noqa: E402

N = 1024
OUT = os.path.join(WORK, 'textures')


def rng(seed):
    return np.random.default_rng(seed)


def _freq():
    f = np.fft.fftfreq(N) * N
    fx, fy = np.meshgrid(f, f)
    return fx, fy


FX, FY = _freq()
FR = np.hypot(FX, FY)


def noise(seed, lo=1, hi=512, beta=1.0, stretch=(1, 1)):
    """Seamless noise with waves between `lo` and `hi` per tile; higher beta is softer. 0 ± 1."""
    w = np.fft.fft2(rng(seed).standard_normal((N, N)))
    r = np.hypot(FX * stretch[0], FY * stretch[1])
    a = np.where((r >= lo) & (r <= hi), 1 / np.maximum(r, 1) ** beta, 0)
    z = np.real(np.fft.ifft2(w * a))
    return (z - z.mean()) / (z.std() + 1e-12)


def blur(a, px):
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * FR / N * px) ** 2)))


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lines(seed, count, length, width=1, curve=0.0, angle=None, spread=math.pi):
    """Anti-aliased scratches that wrap round the edges, 0..1."""
    g = rng(seed)
    k = 2
    im = Image.new('L', (N * k, N * k), 0)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = g.uniform(0, N * k, 2)
        a = (angle if angle is not None else 0) + g.uniform(-spread / 2, spread / 2)
        ln = g.uniform(*length) * k
        pts = []
        for i in range(9):
            pts.append((x, y))
            x += math.cos(a) * ln / 8
            y += math.sin(a) * ln / 8
            a += g.uniform(-curve, curve)
        v = int(g.uniform(90, 255))
        for ox in (-N * k, 0, N * k):
            for oy in (-N * k, 0, N * k):
                q = [(px + ox, py + oy) for px, py in pts]
                if max(p[0] for p in q) < 0 or min(p[0] for p in q) > N * k or max(p[1] for p in q) < 0 or min(p[1] for p in q) > N * k:
                    continue
                d.line(q, fill=v, width=max(1, int(round(width * k * g.uniform(0.6, 1.2)))))
    return np.asarray(im.resize((N, N), Image.LANCZOS), np.float64) / 255


def cells(seed, n, jitter=1.0):
    """Seamless cells: distance to the nearest and second nearest of n x n points (in cells)."""
    g = rng(seed)
    pts = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1) + 0.5 + (g.random((n, n, 2)) - 0.5) * jitter)
    ident = g.random((n, n))
    y, x = np.mgrid[0:N, 0:N] / N * n
    cx, cy = np.floor(x).astype(int), np.floor(y).astype(int)
    d1, d2 = np.full((N, N), 9.0), np.full((N, N), 9.0)
    who = np.zeros((N, N))
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            i, j = (cx + ox) % n, (cy + oy) % n
            q = pts[j, i]
            px = q[..., 0] + (cx + ox - i)
            py = q[..., 1] + (cy + oy - j)
            d = np.hypot(px - x, py - y)
            nearer = d < d1
            d2 = np.where(nearer, d1, np.minimum(d2, d))
            who = np.where(nearer, ident[j, i], who)
            d1 = np.minimum(d1, d)
    return d1, d2, who


def bumps(height_mm, tile):
    """Bump direction from a height map in millimetres."""
    k = N / (tile * 1000)
    gx = (np.roll(height_mm, -1, 1) - np.roll(height_mm, 1, 1)) * 0.5 * k
    gy = (np.roll(height_mm, -1, 0) - np.roll(height_mm, 1, 0)) * 0.5 * k
    n = np.stack([-gx, gy, np.ones_like(gx)], -1)  # image rows run down, texture v runs up
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def lin(h):
    c = np.array([int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def mix(a, b, k):
    k = np.asarray(k)[..., None] if np.ndim(k) == 2 else k
    return a * (1 - k) + b * k


def flat(c):
    return np.ones((N, N, 3)) * (lin(c) if isinstance(c, str) else np.array(c))


WHITE = '#ffffff'
Y, X = np.mgrid[0:N, 0:N] / N


# ---- One painter per surface: returns colour (linear), mask, height (mm), roughness, metal ------


def smudge(seed):
    """Where hands and cloths have been: soft blotches and wipes, 0..1."""
    a = noise(seed, 2, 40, 1.4)
    b = noise(seed + 1, 4, 160, 1.0, (1, 5))
    return ss(-0.6, 2.0, a * 0.8 + b * 0.6)


def paint(seed=1):
    peel = noise(seed, 60, 260, 0.4)
    fine = noise(seed + 1, 200, 512, 0.0)
    sm = smudge(seed + 2)
    scr = lines(seed + 5, 90, (20, 220), 1, 0.05)
    tone = 1 + 0.018 * noise(seed + 3, 1, 12, 1.2) + 0.012 * fine
    col = flat(WHITE) * (0.93 * tone)[..., None]
    col = mix(col, col * 0.86, scr * 0.5)
    h = peel * 0.006 + fine * 0.0015 - scr * 0.012
    r = 0.46 + 0.035 * sm + 0.015 * peel - 0.05 * scr
    return col, np.ones((N, N)), h, r, np.zeros((N, N))


class Coats:
    """Paint that takes a part's own colour, with things on it that keep theirs (rust, bare steel):
    kept apart until the end, so that where one half covers the other both come out right."""

    def __init__(self, paint_):
        self.t, self.f = paint_, np.zeros_like(paint_)

    def cover(self, colour, k):
        k = np.clip(k, 0, 1)[..., None]
        self.t = self.t * (1 - k)
        self.f = self.f * (1 - k) + colour * k

    def stain(self, by, k):
        k = 1 + (np.array(by) - 1) * np.clip(k, 0, 1)[..., None]
        self.t, self.f = self.t * k, self.f * k

    def done(self):
        col = self.t + self.f
        w = np.array([0.2126, 0.7152, 0.0722])
        return col, np.clip((self.t @ w) / np.maximum(col @ w, 1e-6), 0, 1)


def paint_worn(seed=20):
    col, _, h, r, _ = paint(seed)
    big = noise(seed + 9, 3, 90, 1.1) + 0.55 * noise(seed + 10, 60, 400, 0.6)
    chips = ss(2.85, 3.0, big)
    rim = ss(2.45, 2.85, big) * (1 - chips)
    # A few short scratches: long curved ones read as veins in marble on dark paint.
    scr = lines(seed + 11, 16, (16, 110), 1.2, 0.01)
    bare = np.clip(chips + ss(0.45, 0.8, scr) * 0.7, 0, 1)
    steel = flat('#54575a') * (1 + 0.08 * noise(seed + 12, 40, 400, 0.4))[..., None]
    grime = ss(0.2, 2.4, noise(seed + 13, 2, 30, 1.6))
    c = Coats(col)
    c.stain([0.72, 0.70, 0.66], grime * 0.55)
    c.stain([0.62, 0.52, 0.44], rim * 0.7)
    c.cover(steel, bare)
    col, mask = c.done()
    # Bare spots are dull: bright ones look like spilt milk from across the room.
    return col, mask, h - bare * 0.05, r * (1 - bare) + 0.50 * bare + grime * 0.10, bare * 0.6


def steel(seed=40):
    brush = noise(seed, 1, 512, 0.15, (0.02, 1))
    long = noise(seed + 1, 1, 200, 0.3, (0.01, 1))
    sm = smudge(seed + 2)
    scr = lines(seed + 3, 120, (30, 260), 1, 0.06)
    tone = 1 + 0.05 * long + 0.03 * brush
    col = flat('#b9bbbc') * tone[..., None]
    h = brush * 0.0022 + long * 0.0015 - scr * 0.006
    r = 0.30 + 0.035 * brush + 0.16 * sm + 0.06 * scr
    return col, np.zeros((N, N)), h, r, np.ones((N, N))


def mirror(seed=360):
    # Silvered glass, wiped now and then.
    sm = smudge(seed)
    return flat('#d3d8d8') * np.ones((N, N))[..., None], np.zeros((N, N)), np.zeros((N, N)), 0.035 + 0.05 * sm ** 2, np.ones((N, N))


def steel_dark(seed=60):
    cast = noise(seed, 30, 300, 0.7)
    sm = smudge(seed + 2)
    scr = lines(seed + 3, 150, (20, 240), 1, 0.08)
    col = flat('#4b4d50') * (1 + 0.05 * noise(seed + 4, 2, 60, 1))[..., None]
    col = mix(col, flat('#8b8d8f'), scr * 0.55)
    return col, np.zeros((N, N)), cast * 0.008 - scr * 0.01, 0.47 + 0.12 * sm + 0.03 * cast - 0.12 * scr, 0.85 * np.ones((N, N))


def galv(seed=80):
    d1, d2, who = cells(seed, 26, 1.0)
    fl = noise(seed + 1, 40, 400, 0.3)
    tone = 0.92 + 0.16 * who + 0.03 * fl
    col = flat('#9fa3a5') * tone[..., None]
    r = 0.40 + 0.16 * who + 0.08 * smudge(seed + 3)
    return col, np.zeros((N, N)), fl * 0.002, r, np.ones((N, N)) * 0.95


def plate(seed=100):
    # Tread plate: raised lozenges, alternately turned.
    n = 16
    u, v = X * n, Y * n
    i, j = np.floor(u), np.floor(v)
    a, b = u - i - 0.5, v - j - 0.5
    s = np.where((i + j) % 2 == 0, 1, -1)
    c = math.sqrt(0.5)
    p, q = (a * c + b * s * c), (-a * s * c + b * c)
    d = np.hypot(p / 0.46, q / 0.13)
    d = np.maximum(np.abs(p / 0.46) + 0.0, 0) ** 2.2 + np.abs(q / 0.13) ** 2.0
    bump = 1 - ss(0.45, 1.05, d)
    wear = ss(-0.4, 1.6, noise(seed, 2, 60, 1.2))
    grit = noise(seed + 1, 60, 512, 0.3)
    scr = lines(seed + 3, 160, (20, 200), 1, 0.1)
    col = flat('#6f7173') * (1 + 0.05 * grit)[..., None]
    col = mix(col, flat('#a9abac'), np.clip(bump * wear * 0.8 + scr * 0.3, 0, 1))
    col = mix(col, flat('#33302b'), (1 - bump) * ss(-0.8, 2.6, noise(seed + 5, 2, 50, 1.5)) * 0.55)
    return col, np.zeros((N, N)), bump * 1.1 + grit * 0.012, 0.52 - 0.18 * bump * wear + 0.05 * grit, np.ones((N, N)) * 0.9


def rubber(seed=120):
    # Studded rubber deck covering.
    n = 24
    u, v = X * n, Y * n
    d = np.hypot(u - np.floor(u) - 0.5, v - np.floor(v) - 0.5)
    stud = 1 - ss(0.27, 0.35, d)
    grit = noise(seed, 80, 512, 0.2)
    dust = ss(-1.0, 2.6, noise(seed + 1, 1, 24, 1.7)) * (0.75 + 0.25 * ss(-1, 1.5, noise(seed + 7, 30, 300, 0.6)))
    scuff = lines(seed + 2, 60, (40, 260), 3, 0.08)
    col = flat(WHITE) * 0.62 * (1 + 0.05 * grit)[..., None]
    col = mix(col, col * np.array([0.80, 0.76, 0.70]), dust * 0.55 * (1 - stud * 0.7))
    col = mix(col, np.minimum(col * 1.35, 1), stud * 0.30)
    col = mix(col, col * 0.6, scuff * 0.30 * stud)
    r = 0.52 - 0.16 * stud + 0.12 * dust + 0.02 * grit
    return col, np.ones((N, N)), stud * 0.6 + grit * 0.01, r, np.zeros((N, N))


def vinyl(seed=140):
    # Welded sheet flooring, speckled, polished by use.
    n = 2
    u, v = X * n, Y * n
    edge = np.minimum(np.minimum(u - np.floor(u), np.ceil(u) - u), np.minimum(v - np.floor(v), np.ceil(v) - v))
    seam = 1 - ss(0.0015, 0.004, edge)
    sp1 = ss(1.6, 2.0, noise(seed, 90, 420, 0.2))
    sp2 = ss(1.7, 2.1, noise(seed + 1, 90, 420, 0.2))
    sm = smudge(seed + 2)
    col = flat(WHITE) * 0.80
    col = mix(col, col * 0.55, sp1 * 0.65)
    col = mix(col, col * 1.22, sp2 * 0.7)
    dirt = ss(0.2, 2.5, noise(seed + 4, 2, 24, 1.5))
    col = mix(col, col * np.array([0.80, 0.77, 0.72]), dirt * 0.5)
    col = mix(col, col * 0.45, seam)
    scr = lines(seed + 5, 140, (20, 160), 1, 0.15)
    return col, np.ones((N, N)), -seam * 0.5 + noise(seed + 6, 4, 40, 1.2) * 0.02 - scr * 0.01, 0.30 + 0.18 * sm + 0.10 * dirt + 0.08 * scr, np.zeros((N, N))


def grain(seed, rings=26, wob=0.016):
    """Wood figure: long, gently wandering growth lines, some broad and some fine. Runs along X."""
    warp = noise(seed, 1, 5, 1.6, (2.5, 1)) * wob + noise(seed + 1, 1, 24, 1.6, (8, 1)) * wob * 0.25
    t = (Y + warp) * rings + 1.3 * noise(seed + 4, 1, 14, 0.8, (60, 1))
    f = t - np.floor(t)
    ring = np.where(f < 0.82, (f / 0.82) ** 2.2, 1 - (f - 0.82) / 0.18)
    ring = blur(ring, 0.8) * (0.55 + 0.25 * np.clip(noise(seed + 6, 1, 10, 0.9, (60, 1)) + 0.6, 0, 1.6))
    fib = noise(seed + 2, 1, 512, 0.25, (0.015, 1))
    pores = ss(1.5, 2.3, noise(seed + 3, 1, 512, 0.1, (0.03, 1)))
    return ring, fib, pores


def wood(seed=160):
    ring, fib, pores = grain(seed)
    # Drawn pale: the tint says which wood it is.
    k = np.clip(0.10 + 0.62 * ring + 0.09 * fib, 0, 1)
    col = mix(flat(WHITE) * 0.97, np.array([0.56, 0.47, 0.40]), k)
    col = mix(col, np.array([0.34, 0.25, 0.19]), pores * 0.40)
    col = np.clip(col * (1 + 0.06 * noise(seed + 8, 1, 6, 1.4))[..., None], 0, 1)
    return col, np.ones((N, N)), -pores * 0.02 + fib * 0.002, 0.34 + 0.05 * pores + 0.10 * smudge(seed + 5), np.zeros((N, N))


def runs(a, length):
    """Lets what is in `a` run down the wall: a streak below every spot, `length` pixels long.
    Rows of a texture go up a wall, so down is towards row 0."""
    y = np.arange(N)
    k = np.exp(-y / length)
    f = np.fft.fft(np.roll(k[::-1], 1) / k.sum())
    return np.real(np.fft.ifft(np.fft.fft(a, axis=0) * f[:, None], axis=0))


def hull(seed=170):
    """Ship's plate under many coats of paint: never quite flat, touched up with a roller, chipped
    down to primer and steel, with a little rust that has run and been wiped off."""
    col, _, h, r, _ = paint(seed)
    wave = noise(seed + 1, 1, 5, 1.2)
    dents = ss(1.5, 2.6, noise(seed + 2, 4, 22, 1.4)) - ss(1.7, 2.9, noise(seed + 3, 6, 30, 1.4))
    roller = noise(seed + 4, 1, 420, 0.35, (1, 0.05))
    # Touched up in patches, each coat a shade off the last.
    coat = ss(0.42, 0.52, noise(seed + 5, 2, 14, 1.5) + 0.05 * roller) - 0.8 * ss(0.62, 0.70, noise(seed + 6, 2, 16, 1.5) + 0.05 * roller)
    big = noise(seed + 9, 3, 80, 1.15) + 0.5 * noise(seed + 10, 60, 420, 0.6)
    chips = ss(2.85, 2.98, big)
    primer = ss(2.58, 2.70, big) * (1 - chips)
    nick = ss(0.45, 0.8, lines(seed + 11, 26, (20, 150), 1.2, 0.01))
    old = ss(2.9, 3.4, noise(seed + 14, 3, 70, 1.2) + 0.4 * noise(seed + 15, 60, 420, 0.6))
    streak = np.clip(runs(old + 0.35 * chips, 90) * 7, 0, 1) * (0.55 + 0.45 * ss(-1, 1, noise(seed + 16, 20, 400, 0.4, (1, 0.04))))
    grime = ss(0.0, 2.3, noise(seed + 13, 2, 26, 1.6)) * 0.6 + 0.4 * ss(0.3, 2.4, noise(seed + 17, 3, 200, 1.0, (1, 0.07)))
    rust = flat('#5d3a24') * (1 + 0.16 * noise(seed + 18, 20, 400, 0.6))[..., None]
    c = Coats(col * (1 + 0.075 * coat + 0.02 * roller + 0.02 * wave)[..., None])
    c.stain([0.66, 0.64, 0.60], grime * 0.6)
    c.stain([0.72, 0.52, 0.38], streak * 0.55)
    c.cover(flat('#4e3a30'), primer * 0.8)
    steel_ = flat('#4b4e50') * (1 + 0.10 * noise(seed + 12, 40, 400, 0.4))[..., None]
    bare = np.clip(chips + nick * 0.5, 0, 1)
    c.cover(mix(steel_, rust, ss(-0.2, 1.4, noise(seed + 19, 6, 120, 1.0)) * 0.6), bare)
    col, mask = c.done()
    bump = h + wave * 2.6 + dents * 1.5 + roller * 0.012 - bare * 0.10 - primer * 0.04
    return col, mask, bump, np.clip(r * 0.96 + 0.05 * grime + 0.10 * primer + 0.14 * streak + 0.06 * bare, 0.25, 0.9), bare * 0.45


def laminate(seed=180):
    sp = ss(1.5, 2.1, noise(seed, 120, 480, 0.1))
    sp2 = ss(1.6, 2.2, noise(seed + 1, 120, 480, 0.1))
    sm = smudge(seed + 2)
    scr = lines(seed + 3, 240, (15, 140), 1, 0.12)
    rings = np.zeros((N, N))
    g = rng(seed + 4)
    for _ in range(5):  # rings left by mugs
        cx, cy, r = g.random(), g.random(), g.uniform(0.036, 0.042)
        dx, dy = np.abs(X - cx), np.abs(Y - cy)
        d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy))
        rings += (1 - ss(0.0, 0.0022, np.abs(d - r))) * np.clip(noise(int(cx * 1e6), 2, 8, 1) + 0.8, 0, 1)
    col = flat(WHITE) * 0.88
    col = mix(col, col * 0.72, sp * 0.5)
    col = mix(col, col * 1.12, sp2 * 0.5)
    col = mix(col, col * np.array([0.72, 0.60, 0.46]), np.clip(rings, 0, 1) * 0.35)
    return col, np.ones((N, N)), noise(seed + 6, 40, 200, 0.5) * 0.002 - scr * 0.008, 0.36 + 0.14 * sm + 0.10 * scr, np.zeros((N, N))


def plastic(seed=200):
    d1, _, _ = cells(seed, 150, 0.9)
    peb = 1 - ss(0.0, 0.75, d1)
    sm = smudge(seed + 1)
    scr = lines(seed + 2, 70, (15, 130), 1, 0.1)
    col = flat(WHITE) * (0.94 + 0.02 * noise(seed + 3, 1, 20, 1))[..., None]
    col = mix(col, np.minimum(col * 1.3, 1), scr * 0.25)
    return col, np.ones((N, N)), peb * 0.05 - scr * 0.02, 0.50 + 0.10 * sm - 0.05 * peb, np.zeros((N, N))


def rubber_flat(seed=220):
    f = noise(seed, 60, 500, 0.4)
    dust = ss(-1.0, 2.6, noise(seed + 1, 1, 30, 1.7))
    col = mix(flat('#1d1e20'), flat('#4d4a46'), dust * 0.16)
    return col, np.zeros((N, N)), f * 0.012, 0.74 + 0.08 * dust, np.zeros((N, N))


def weave(n, seed, thick=0.5, fuzz=0.10):
    """Plain weave: threads over and under. Height 0..1 and the thread's own shade."""
    u, v = X * n, Y * n
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i - 0.5, v - j - 0.5
    over = (i + j) % 2 == 0
    warp = np.cos(a * math.pi) ** 0.8 * (0.55 + 0.45 * np.cos(b * math.pi))
    weft = np.cos(b * math.pi) ** 0.8 * (0.55 + 0.45 * np.cos(a * math.pi))
    h = np.where(over, warp, weft)
    g = rng(seed)
    tw, tf = g.normal(0, 1, n), g.normal(0, 1, n)
    shade = np.where(over, tw[i % n], tf[j % n])
    return h + fuzz * noise(seed + 1, 200, 512, 0), shade


def canvas(seed=240):
    h, shade = weave(256, seed)
    fold = noise(seed + 3, 1, 8, 1.7)
    col = flat(WHITE) * (0.70 + 0.22 * h + 0.03 * shade + 0.02 * fold)[..., None]
    dirt = ss(0.4, 2.6, noise(seed + 4, 2, 20, 1.5))
    col = mix(col, col * np.array([0.78, 0.74, 0.68]), dirt * 0.4)
    return col, np.ones((N, N)), h * 0.16 + fold * 0.10, 0.86 - 0.04 * h, np.zeros((N, N))


def cloth(seed=260):
    h, shade = weave(512, seed, fuzz=0.06)
    creased = 1000 * folds((N, N), 1 / N, seed + 2, 36, (0.18, 0.50), (0.010, 0.022), (0.07, 0.20))
    soft = noise(seed + 5, 1, 9, 1.8)
    col = flat(WHITE) * (0.86 + 0.06 * h + 0.012 * shade)[..., None]
    return col, np.ones((N, N)), h * 0.03 + creased + soft * 1.3, 0.88 * np.ones((N, N)), np.zeros((N, N))


def wool(seed=280):
    h, shade = weave(150, seed, fuzz=0.35)
    fz = noise(seed + 1, 80, 512, 0.1) + 0.8 * noise(seed + 2, 30, 200, 0.5)
    soft = noise(seed + 3, 1, 7, 1.8)
    col = flat(WHITE) * np.clip(0.66 + 0.16 * h + 0.05 * fz + 0.04 * shade, 0, 1)[..., None]
    return col, np.ones((N, N)), h * 0.30 + fz * 0.10 + soft * 0.9, 0.95 * np.ones((N, N)), np.zeros((N, N))


def leather(seed=300):
    d1, d2, who = cells(seed, 90, 1.0)
    d3, d4, _ = cells(seed + 1, 200, 1.0)
    peb = ss(0.02, 0.32, d2 - d1) * 0.8 + ss(0.02, 0.35, d4 - d3) * 0.2
    cr = lines(seed + 2, 60, (40, 260), 1.6, 0.25)
    sm = smudge(seed + 3)
    col = flat(WHITE) * (0.62 + 0.30 * peb + 0.04 * who)[..., None]
    rub = ss(0.4, 2.4, noise(seed + 4, 2, 14, 1.6))
    col = mix(col, np.minimum(col * 1.35, 1), rub * 0.35)
    col = mix(col, col * 0.55, cr * 0.6)
    return col, np.ones((N, N)), peb * 0.16 - cr * 0.12, 0.44 + 0.14 * sm - 0.06 * rub, np.zeros((N, N))


def foam(seed=320):
    # Acoustic wall panel: felt with a fine drilled pattern.
    n = 64
    u, v = X * n, Y * n
    d = np.hypot(u - np.floor(u) - 0.5, v - np.floor(v) - 0.5)
    hole = 1 - ss(0.13, 0.19, d)
    f = noise(seed, 100, 512, 0.2)
    col = flat(WHITE) * (0.84 + 0.035 * f)[..., None]
    col = mix(col, col * 0.16, hole)
    return col, np.ones((N, N)), -hole * 0.7 + f * 0.05, 0.92 * np.ones((N, N)), np.zeros((N, N))


def perf(seed=340):
    # Perforated sheet metal, painted: staggered round holes.
    n = 40
    v = Y * n * 1.0
    j = np.floor(v)
    u = X * n + 0.5 * (j % 2)
    d = np.hypot(u - np.floor(u) - 0.5, v - j - 0.5)
    hole = 1 - ss(0.24, 0.29, d)
    sm = smudge(seed)
    col = flat(WHITE) * 0.9
    col = mix(col, flat('#08090a'), hole)
    return col, 1 - hole, -hole * 1.2, 0.45 + 0.12 * sm + hole * 0.4, 0.0 * hole


def tile_(seed=360):
    n = 8  # 12.5 cm tiles
    u, v = X * n, Y * n
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    e = np.minimum(np.minimum(u - i, 1 - (u - i)), np.minimum(v - j, 1 - (v - j)))
    grout = 1 - ss(0.012, 0.024, e)
    pillow = ss(0.0, 0.10, e)
    g = rng(seed)
    tone = g.uniform(0.94, 1.03, (n, n))[j, i]
    dirt = ss(-0.2, 2.0, noise(seed + 1, 2, 40, 1.3))
    col = flat(WHITE) * (0.90 * tone)[..., None]
    gc = mix(flat('#8d8b85'), flat('#57524a'), dirt)
    col = mix(col, gc, grout)
    tilt = (g.normal(0, 0.05, (n, n))[j, i] * (u - i - 0.5) + g.normal(0, 0.05, (n, n))[j, i] * (v - j - 0.5)) * 3
    return col, 1 - grout, pillow * 0.9 - grout * 0.6 + tilt, 0.13 + 0.10 * smudge(seed + 2) + grout * 0.65, np.zeros((N, N))


def quilt(seed=380):
    n = 5
    u, v = X * n, Y * n
    a, b = np.abs(np.sin(u * math.pi)), np.abs(np.sin(v * math.pi))
    pad = (a * b) ** 0.45
    seam = 1 - ss(0.0, 0.05, np.minimum(a, b))
    st = seam * (np.sin((X + Y) * N * 0.42) > 0)
    pucker = noise(seed, 8, 90, 1.0) * (1 - pad)
    h, _ = weave(256, seed + 1)
    dirt = ss(0.0, 2.2, noise(seed + 2, 2, 24, 1.5))
    col = flat(WHITE) * (0.80 + 0.08 * h)[..., None]
    col = mix(col, col * np.array([0.70, 0.65, 0.56]), dirt * 0.5)
    col = mix(col, col * 0.55, st * 0.6)
    return col, np.ones((N, N)), pad * 14 + pucker * 1.6 + h * 0.06, 0.72 - 0.05 * h, np.zeros((N, N))


def cardboard(seed=400):
    flute = np.sin(X * 2 * math.pi * 150)
    f = noise(seed, 30, 512, 0.4)
    fib = ss(1.8, 2.4, noise(seed + 1, 60, 400, 0.2))
    col = flat('#a5835a') * (1 + 0.03 * flute * 0.4 + 0.035 * f)[..., None]
    col = mix(col, col * 0.72, fib * 0.5)
    col = mix(col, col * 0.8, ss(0.6, 2.4, noise(seed + 2, 2, 16, 1.5)) * 0.4)
    return col, np.zeros((N, N)), flute * 0.02 + f * 0.01 + noise(seed + 3, 2, 10, 1.6) * 0.12, 0.86 * np.ones((N, N)), np.zeros((N, N))


def paper(seed=420):
    f = noise(seed, 40, 512, 0.5)
    return flat(WHITE) * (0.90 + 0.012 * f)[..., None], np.ones((N, N)), f * 0.006 + noise(seed + 1, 1, 6, 1.7) * 0.15, 0.80 * np.ones((N, N)), np.zeros((N, N))


def nonskid(seed=440):
    """Grit in thick dark paint, so that boots hold on a wet deck; polished where everybody walks."""
    grit = noise(seed, 130, 512, 0.0)
    lumps = noise(seed + 1, 40, 200, 0.5)
    grain = ss(0.15, 1.5, grit + 0.45 * lumps)
    walked = ss(-0.3, 1.9, noise(seed + 2, 1, 26, 1.3) + 0.25 * noise(seed + 3, 30, 300, 0.7))
    scuffs = lines(seed + 5, 46, (30, 170), 3.0, 0.03)
    scr = lines(seed + 6, 90, (15, 160), 1.0, 0.04)
    dirt = ss(0.0, 2.6, noise(seed + 7, 3, 60, 1.1))
    c = Coats(flat(WHITE) * ((0.78 + 0.15 * grain + 0.02 * noise(seed + 4, 2, 60, 1.2)) * (1 + 0.11 * walked * grain))[..., None])
    c.stain([0.6, 0.6, 0.6], blur(scuffs, 1.2) * 0.7)
    c.stain([0.72, 0.68, 0.62], dirt * 0.6)
    chips = ss(2.85, 3.0, noise(seed + 8, 4, 100, 1.1) + 0.45 * noise(seed + 9, 80, 420, 0.5))
    bare = np.clip(chips * 0.8 + ss(0.5, 0.85, scr) * 0.35, 0, 1)
    c.cover(flat('#5f6163'), bare)
    col, mask = c.done()
    h = (grain * 0.55 * (1 - 0.55 * walked) + lumps * 0.02) * (1 - chips)
    return col, mask, h, np.clip(0.80 - 0.10 * walked + 0.05 * dirt - 0.3 * bare, 0.3, 0.95), bare * 0.85


def brass(seed=460):
    brush = noise(seed, 1, 512, 0.15, (0.02, 1))
    tar = ss(-1.2, 2.8, noise(seed + 1, 1, 60, 1.5))
    sm = smudge(seed + 2)
    col = flat('#c29a55') * (1 + 0.04 * brush)[..., None]
    col = mix(col, flat('#6b4a24'), tar * 0.55)
    return col, np.zeros((N, N)), brush * 0.002, 0.27 + 0.15 * sm + 0.14 * tar, np.ones((N, N))


PAINTERS = {n: globals().get(n) or globals()[n + '_'] for n in TEXTURED}


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def build(name):
    col, mask, h, r, m = PAINTERS[name]()
    n = bumps(h, MATERIALS[name]['tile'])
    # Bumps this faint show in nothing but the reflection of a lamp, as grain: rather smooth, then.
    if float(np.sqrt((n[..., :2] ** 2).sum(-1).mean())) < 0.005:
        n = bumps(blur(h, 3), MATERIALS[name]['tile'])
    a = np.concatenate([to_srgb(col), np.clip(mask, 0, 1)[..., None]], -1)
    # The relief is stretched over the whole range of a colour, and the game turns it down again
    # ('relief'), on the ship and on the crew's clothes: rounded off, faint waves in smooth paint
    # break a lamp's reflection up into squares.
    relief = float(np.clip(np.percentile(np.abs(n[..., :2]).max(-1), 99.9), 0.12, 1))
    x, y = (np.clip(n[..., i] / relief, -1, 1) * 0.5 + 0.5 for i in (0, 1))
    s = np.stack([x, y, np.clip(r, 0.04, 1), np.clip(m, 0, 1)], -1)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(f'{OUT}/{name}_c.png')
    Image.fromarray((s * 255 + 0.5).astype(np.uint8)).save(f'{OUT}/{name}_s.png')
    mean = np.clip(col, 0, 1)
    k = np.clip(mask, 0, 1)[..., None]
    # Average colour, split into the part a tint multiplies and the part it doesn't.
    return name, {
        'tinted': (mean * k).mean((0, 1)).tolist(),
        'fixed': (mean * (1 - k)).mean((0, 1)).tolist(),
        'rough': float(np.clip(r, 0, 1).mean()),
        'metal': float(m.mean()),
        'relief': round(relief, 4),
    }


def contact(names, means):
    """Every surface lit from the upper left, to look at."""
    size, cols = 300, 7
    rows = math.ceil(len(names) / cols)
    sheet = Image.new('RGB', (cols * size, rows * (size + 18)), '#202020')
    d = ImageDraw.Draw(sheet)
    lx = np.array([-0.45, 0.55, 0.70])
    lx /= np.linalg.norm(lx)
    hv = lx + np.array([0, 0, 1.0])
    hv /= np.linalg.norm(hv)
    for i, n in enumerate(names):
        c = np.asarray(Image.open(f'{OUT}/{n}_c.png'), np.float64)[: N // 2, : N // 2] / 255
        s = np.asarray(Image.open(f'{OUT}/{n}_s.png'), np.float64)[: N // 2, : N // 2] / 255
        alb = np.where(c[..., :3] <= 0.04045, c[..., :3] / 12.92, ((c[..., :3] + 0.055) / 1.055) ** 2.4)
        alb = alb * (1 + (lin(MATERIALS[n]['tint']) - 1) * c[..., 3:])
        nx, ny = ((s[..., i] * 2 - 1) * means[n]['relief'] for i in (0, 1))
        nz = np.sqrt(np.clip(1 - nx**2 - ny**2, 0, 1))
        nl = np.clip(nx * lx[0] + ny * lx[1] + nz * lx[2], 0, 1)
        nh = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1)
        a2 = np.maximum(s[..., 2], 0.05) ** 4
        spec = a2 / (math.pi * (nh**2 * (a2 - 1) + 1) ** 2)
        m = s[..., 3:]
        f0 = 0.04 * (1 - m) + alb * m
        out = alb * (1 - m) * (0.35 + 1.1 * nl[..., None]) + f0 * (np.minimum(spec, 20) * nl)[..., None] * 0.5 + f0 * 0.9 * m
        im = Image.fromarray((to_srgb(out) * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
        x, y = i % cols * size, i // cols * (size + 18)
        sheet.paste(im, (x, y))
        d.text((x + 4, y + size + 3), f"{n}  {MATERIALS[n]['tile']} m", fill='#ddd')
    sheet.save(f'{OUT}/contact.png')


def pack():
    """Packs the pages into two texture arrays the graphics card can read directly."""
    os.makedirs(f'{PUBLIC}/ship', exist_ok=True)
    blank = f'{OUT}/_blank.png'
    Image.new('RGBA', (N, N), (128, 128, 128, 0)).save(blank)
    last = max(MATERIALS[n]['layer'] for n in TEXTURED)
    by_layer = {MATERIALS[n]['layer']: n for n in TEXTURED}
    basisu = os.environ.get('BASISU', '/home/user/binomialllc/basis_universal/bin/basisu')
    jobs = []
    # Bumps need the better of the two formats; the last three options are what keep it small (4 minutes).
    fine = ['-uastc', '-uastc_level', '2', '-linear', '-mip_linear', '-uastc_rdo_l', '2.5', '-uastc_rdo_d', '16384', '-ktx2_zstandard_level', '22']
    for kind, opts in (('c', ['-q', '220']), ('s', fine)):
        files = [f'{OUT}/{by_layer[i]}_{kind}.png' if i in by_layer else blank for i in range(last + 1)]
        args = [basisu, '-ktx2', '-tex_type', '2darray', '-mipmap', *opts, '-output_file', f'{PUBLIC}/ship/surfaces_{kind}.ktx2']
        for f in files:
            args += ['-file', f]
        jobs.append(subprocess.run(args, capture_output=True, text=True))
    for j in jobs:
        print(j.stdout.strip().splitlines()[-1] if j.returncode == 0 else j.stdout[-1500:] + j.stderr[-1500:])


if __name__ == '__main__':
    wanted = [a for a in sys.argv[1:] if not a.startswith('--')] or TEXTURED
    with ProcessPoolExecutor(4) as ex:
        means = dict(ex.map(build, wanted))
    path = f'{OUT}/means.json'
    if os.path.exists(path):
        means = {**json.load(open(path)), **means}
    json.dump(means, open(path, 'w'), indent=1)
    contact([n for n in TEXTURED if os.path.exists(f'{OUT}/{n}_c.png')], means)
    if '--pack' in sys.argv:
        pack()
        os.makedirs(f'{PUBLIC}/ship', exist_ok=True)
        rows = [{'name': n, **MATERIALS[n], **means.get(n, {})} for n in NAMES]
        json.dump(rows, open(f'{PUBLIC}/ship/materials.json', 'w'), indent=1)
