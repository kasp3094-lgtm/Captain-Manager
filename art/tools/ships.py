"""Builds the ships as they look from outside (art/ships/) for the game: the tablet's model, what the
bridge's displays show, the decision screen.

    python art/tools/ships.py                     # all of them, at 'good' quality
    python art/tools/ships.py patrol --q draft   # this one
"""
import argparse
import os
import sys
import time

ART = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ART)
from kit.bake import bake  # noqa: E402
from kit.export import write_room  # noqa: E402
from kit.paths import PUBLIC  # noqa: E402
from ships import SHIPS  # noqa: E402
from ships.outline import outline  # noqa: E402

if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('names', nargs='*')
    a.add_argument('--q', default='good')
    a.add_argument('--stop', action='store_true', help='only model, and say how big it is')
    o = a.parse_args()
    folder = f'{PUBLIC}/ship/outside'
    for name in o.names or SHIPS:
        t = time.time()
        r = SHIPS[name]()
        m = r.placed[0].prop.mesh
        print(f'{name}: {" x ".join(f"{v:.1f}" for v in r.size)} m, {len(m.t)} triangles, {len(m.p)} corners ({time.time() - t:.0f} s)', flush=True)
        if o.stop:
            continue
        size = write_room(r, bake(r, o.q, keep=True), folder=folder, meta={'size': r.size, 'boxes': r.boxes, 'outline': outline(r)}, shared=frozenset())
        maps = sum(os.path.getsize(f'{folder}/{name}_{s}.avif') for s in 'abdr')
        print(f'  {size / 1024:.0f} KB shapes, {maps / 1024:.0f} KB light, {time.time() - t:.0f} s', flush=True)
