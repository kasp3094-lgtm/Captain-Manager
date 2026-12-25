"""Builds rooms or single props and takes their picture with the game's own renderer.

    python art/tools/preview.py prop chair mug --out /tmp/a.png        # props side by side in a plain room
    python art/tools/preview.py room crew-mess --at 31,5.5,1.65,40,5 [--at …] --out /tmp/b.png
    options: --q draft|good   --night 1   --ev 1.6   --size 1280x720   --fov 62   --sheet (all views in one picture)

`--at` is x,y,height,yaw,pitch: metres on the deck plan, yaw in degrees clockwise from starboard
(90 looks aft, 180 to port, 270 forward), pitch down; a sixth value of 1 takes that one by night.
Several --at make several pictures (…-2.png). A room's own options go as for props: slice~deck=3.
Previews are written under public/assets/ship/rooms/_*.bin, which is never committed.
"""
import argparse
import importlib
import os
import pkgutil
import socket
import subprocess
import sys
import time

ART = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ART)
from kit.bake import bake  # noqa: E402
from kit.export import exposure, write_room  # noqa: E402
from kit.paths import PUBLIC, ROOT  # noqa: E402
from kit.scene import PROPS, Room, build_prop  # noqa: E402


def load_all():
    import props

    for m in pkgutil.iter_modules(props.__path__):
        try:
            importlib.import_module(f'props.{m.name}')
        except Exception as e:  # someone else's file may be half written
            print(f'  (skipping props/{m.name}.py: {type(e).__name__}: {e})')


def studio(names):
    """A plain, softly lit corner with the props standing in a row."""
    import numpy as np

    from kit.mesh import plane, sheet, slab

    built = []
    for n in names:
        kw = {}
        if '~' in n:
            n, args = n.split('~', 1)
            kw = dict(a.split('=', 1) for a in args.split(','))
            kw = {k: (float(v) if v.replace('.', '', 1).lstrip('-').isdigit() else v) for k, v in kw.items()}
        built.append((n, kw, build_prop(n, **kw)))
    gap = max(0.08, 0.16 * max(p.mesh.size.max() for *_, p in built))
    total = sum(p.mesh.size[0] for *_, p in built) + gap * (len(built) + 1)
    deep = max(p.mesh.size[1] for *_, p in built)
    tall = max(p.mesh.bounds()[1][2] for *_, p in built)
    W, D, H = max(total, 0.8), deep + 1.6 + tall * 0.8, max(tall * 1.5, 1.2)
    r = Room(f'_props{os.getpid()}', 0, 0, W, D, 0, H)
    r.floor(plane(W, D, 8, 8).at(W / 2, -D / 2, 0).mat('vinyl', '#a9aaa6'))
    r.wall(sheet(W, H, 6, 4).at(W / 2, 0, 0).mat('paint', '#b9bab4'), 0, 0, 'port')
    for x, f, y in ((0, 'aft', D), (W, 'fwd', 0)):
        r.wall(sheet(D, H, 4, 4).at(D / 2, 0, 0).mat('paint', '#b9bab4'), x, y, f)
    s = max(0.2, H * 0.35)
    r.lamp((W * 0.3, D * 0.7, H - 0.02), (s, 0, 0), (0, s, 0), '#fff1dd', 7 if H < 2 else 6)
    r.lamp((W * 0.85, D * 0.35, H - 0.02), (s * 0.4, 0, 0), (0, s * 0.4, 0), '#dfeaff', 6)
    r.env = [np.array([0.12, 0.12, 0.13])] * 2
    x = gap
    for n, kw, p in built:
        lo, hi = p.mesh.bounds()
        r.put(n, x - lo[0], 0.12 + hi[1], 'port', z=-min(0, lo[2]), **kw)
        x += p.mesh.size[0] + gap
    # A wide, low picture: the row fills it.
    dist = max(W / 2 / 0.80, tall / 2 / 0.215) + deep / 2
    return r, f'{W * 0.5:.3f},{0.12 + deep / 2 + dist:.3f},{tall * 0.5 + dist * 0.25:.3f},0,{14}'


def overview(r):
    """Four views when none is asked for: from the door, and back from two corners, each from the
    nearest place a person could stand."""
    import math

    cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
    up = getattr(r, 'door_z', 0.0)
    x, y = r.plan['doors'][0][:2] if r.plan.get('doors') else (r.x0 + 0.6, cy)

    def clear(x, y, z):
        return r.x0 + 0.3 < x < r.x1 - 0.3 and r.y0 + 0.3 < y < r.y1 - 0.3 and not any(
            s[0] - 0.25 < x < s[3] + 0.25 and s[1] - 0.25 < y < s[4] + 0.25 and s[2] < r.z0 + z + 1.8 and s[5] > r.z0 + z + 0.5 for s in r.solids)

    def near(x, y, z=0.0):
        n = 24
        at = [(r.x0 + (r.x1 - r.x0) * i / n, r.y0 + (r.y1 - r.y0) * j / n) for i in range(n + 1) for j in range(n + 1)]
        at = sorted(at, key=lambda p: math.dist(p, (x, y)))
        return next((p for p in at if clear(*p, z)), (cx, cy))

    door = near(x, y, up)
    a = near(r.x0 if x > cx else r.x1, r.y0 if y > cy else r.y1)
    b = near(r.x1 if x > cx else r.x0, r.y0 if y > cy else r.y1)

    def look(p, q, z=0.0, pitch=9):
        return f'{p[0]:.2f},{p[1]:.2f},{z + 1.65:.2f},{math.degrees(math.atan2(q[0] - p[0], -(q[1] - p[1]))) % 360:.0f},{pitch}'

    return [look(door, (r.x0, cy), up, 9 + 12 * (up > 0)), look(a, (x, y)), look(door, (r.x1, cy), up, 9 + 12 * (up > 0)), look(b, (cx, cy + (y - cy) * 0.6))]


def server():
    port = int(os.environ.get('PORT', 5199))
    with socket.socket() as s:
        if s.connect_ex(('localhost', port)) == 0:
            return
    subprocess.Popen(['npx', 'vite', '--port', str(port), '--strictPort'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(60):
        time.sleep(0.25)
        with socket.socket() as s:
            if s.connect_ex(('localhost', port)) == 0:
                return


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('kind', choices=['prop', 'room'])
    a.add_argument('names', nargs='+')
    a.add_argument('--at', action='append')
    a.add_argument('--out', default='/tmp/preview.png')
    a.add_argument('--q', default='draft')
    a.add_argument('--night', default='0')
    a.add_argument('--ev', default='1.6')
    a.add_argument('--fov', default='62')
    a.add_argument('--size', default='1280x720')
    a.add_argument('--sheet', action='store_true')
    o = a.parse_args()
    load_all()
    t = time.time()
    if o.kind == 'prop':
        room, view = studio(o.names)
        views = o.at or [view]
        if not o.at:
            o.fov, o.size = '28', '1600x520' if o.size == '1280x720' else o.size
    else:
        import rooms

        for m in pkgutil.iter_modules(rooms.__path__):
            if m.name.startswith('deck') or m.name in ('passages', 'shafts', 'slice'):
                importlib.import_module(f'rooms.{m.name}')
        from rooms.registry import ROOMS

        name, _, args = o.names[0].partition('~')
        room = ROOMS[name](**dict(a.split('=', 1) for a in args.split(',') if a))
        room.id = f'_{room.id}{os.getpid()}'
        for q in room.placed:
            q.prop.name = q.prop.name.replace(name + '.', room.id + '.')
        views = o.at or overview(room)
    tris = sum(len(f.mesh.t) for f in room.flats) + sum(len(q.prop.mesh.t) for q in room.placed)
    out = bake(room, o.q)
    write_room(room, out, shared=set())  # its props travel with it
    print(f'{tris} triangles, {out["size"][0]}x{out["size"][1]} light sheet, eye {exposure(out, 0):.1f}, built in {time.time() - t:.1f} s')
    server()
    args = []
    base, ext = os.path.splitext(o.out)
    for i, v in enumerate(views):
        x, y, z, yaw, pitch, *night = v.split(',')
        night = night[0] if night else o.night
        z = float(z) + room.z0
        f = o.out if i == 0 else f'{base}-{i + 1}{ext}'
        args += [f, f'rooms={room.id}&at={x},{y},{z}&yaw={yaw}&pitch={pitch}&night={night}&ev={o.ev}&fov={o.fov}']
    subprocess.run(['node', f'{ART}/tools/look.mjs', *args], cwd=ROOT, env={**os.environ, 'SIZE': o.size}, check=True)
    folder = f'{PUBLIC}/ship/rooms'
    for f in os.listdir(folder):
        if f.startswith(room.id):
            os.remove(f'{folder}/{f}')
    if o.sheet and len(views) > 1:
        from PIL import Image

        shots = [Image.open(f).convert('RGB') for f in args[::2]]
        w, h = shots[0].size
        cols = 2 if len(shots) <= 4 else 3
        sheet = Image.new('RGB', (w * cols, h * -(-len(shots) // cols)))
        for i, s in enumerate(shots):
            sheet.paste(s, (i % cols * w, i // cols * h))
        sheet.save(o.out)
        for f in args[2::2]:
            os.remove(f)
    print('wrote', o.out if o.sheet else ', '.join(args[::2]))
