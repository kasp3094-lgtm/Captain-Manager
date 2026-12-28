"""Builds the whole ship, or some of its rooms, for the game: shapes, light, reflections.

    python art/tools/build.py                        # every room, at 'good' quality
    python art/tools/build.py bridge crew-mess       # these rooms, and the shared props
    options: --q draft|good|final   --jobs 2
             --keep-props                            # the shared props haven't changed: leave them

Rooms whose shapes, colours and lamps haven't changed keep the light they have (artifacts/art/baked),
so building again after a small change is quick. Props used in two rooms or more go into one shared
file (props.bin); the rest travel with their room.
"""
import argparse
import gzip
import json
import multiprocessing as mp
import os
import sys
import time
import traceback
from collections import Counter

ART = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ART)
sys.path.insert(0, os.path.join(ART, 'tools'))
from kit.bake import bake  # noqa: E402
from kit.export import write_props, write_room  # noqa: E402
from kit.paths import PUBLIC  # noqa: E402
from kit.scene import _built  # noqa: E402


def load():
    import importlib
    import pkgutil

    import rooms
    from preview import load_all
    from rooms.registry import ROOMS

    load_all()
    for m in pkgutil.iter_modules(rooms.__path__):
        if m.name.startswith('deck') or m.name in ('passages', 'shafts'):
            importlib.import_module(f'rooms.{m.name}')
    return ROOMS


def quiet(fn, *a):
    """Runs a room's builder without its notes."""
    import contextlib
    import io

    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a)


def survey(room_id):
    """Which props a room uses."""
    r = quiet(load()[room_id])
    return room_id, sorted({q.prop.name for q in r.placed if '.' not in q.prop.name and q.tag != 'ghost'})


def make(job):
    room_id, quality, shared, threads = job
    t = time.time()
    try:
        r = quiet(load()[room_id])
        out = bake(r, quality, threads=threads, keep=True)
        size = write_room(r, out, shared=shared)
        folder = f'{PUBLIC}/ship/rooms'
        maps = sum(os.path.getsize(f'{folder}/{room_id}_{s}.avif') for s in 'abdr')
        return f'{room_id}: {size / 1024:.0f} KB shapes, {maps / 1024:.0f} KB light, {time.time() - t:.0f} s'
    except Exception:
        return f'{room_id}: FAILED\n{traceback.format_exc()}'


def library(names):
    """Builds the shared props again (in one process) and writes them."""
    for room_id, fn in load().items():
        if all(any(p.name == n for p in _built.values()) for n in names):
            break
        quiet(fn)
    return write_props([p for p in _built.values() if p.name in names], f'{PUBLIC}/ship/props.bin')


def names_in(path):
    """The props a packed file holds."""
    with open(path, 'rb') as f:
        raw = gzip.decompress(f.read()[4:])
    n = int.from_bytes(raw[:4], 'little')
    return frozenset(json.loads(raw[4:4 + n])['props'])


def main():
    a = argparse.ArgumentParser()
    a.add_argument('rooms', nargs='*')
    a.add_argument('--q', default='good')
    a.add_argument('--jobs', type=int, default=2)
    a.add_argument('--keep-props', action='store_true')
    o = a.parse_args()
    t = time.time()
    ids = list(load())
    todo = o.rooms or ids
    for r in todo:
        if r not in ids:
            sys.exit(f'no room called {r}; there are: {" ".join(ids)}')
    with mp.Pool(4, maxtasksperchild=4) as pool:
        used = dict(pool.imap_unordered(survey, ids, 1))
    count = Counter(n for v in used.values() for n in v)
    shared = frozenset(n for n, k in count.items() if k > 1)
    print(f'{len(ids)} rooms, {len(count)} different props, {len(shared)} of them shared ({time.time() - t:.0f} s)', flush=True)
    # A prop that was shared and no longer is has to travel with the one room that still uses it.
    if os.path.exists(f'{PUBLIC}/ship/props.bin'):
        lost = names_in(f'{PUBLIC}/ship/props.bin') - shared
        also = [r for r in ids if r not in todo and lost & set(used[r])]
        if also and not o.keep_props:
            print('also, for props that are theirs alone now:', ' '.join(also), flush=True)
            todo = [*todo, *also]
    failed = 0
    if o.keep_props and names_in(f'{PUBLIC}/ship/props.bin') != shared:
        sys.exit('other props are shared now: build without --keep-props')
    with mp.Pool(1) as aside, mp.Pool(o.jobs, maxtasksperchild=1) as pool:
        props = None if o.keep_props else aside.apply_async(library, (shared,))
        for note in pool.imap_unordered(make, [(r, o.q, shared, max(1, 4 // o.jobs + 1)) for r in todo], 1):
            failed += 'FAILED' in note
            print(note, flush=True)
        if props:
            print(f'props.bin: {props.get() / 1024 / 1024:.1f} MB ({time.time() - t:.0f} s)', flush=True)
    folder = f'{PUBLIC}/ship/rooms'
    for f in os.listdir(folder):  # rooms that no longer exist
        if not f.startswith('_') and f.rsplit('.', 1)[0].removesuffix('_a').removesuffix('_b').removesuffix('_d').removesuffix('_r') not in ids:
            os.remove(f'{folder}/{f}')
    total = sum(os.path.getsize(f'{folder}/{f}') for f in os.listdir(folder))
    print(f'all rooms: {total / 1024 / 1024:.1f} MB, {time.time() - t:.0f} s{f", {failed} FAILED" if failed else ""}')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
