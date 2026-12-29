"""Builds the ships as they look from outside (art/ships/) for the game: the tablet's model, what the
bridge's displays show, the decision screen.

    python art/tools/ships.py                     # all of them, at 'good' quality
    python art/tools/ships.py patrol --q draft   # this one
    python art/tools/ships.py --decks            # our hull round every deck, for content/ship/deck*.yaml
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
from ships.outline import around, lines  # noqa: E402
from ships.patrol import cut  # noqa: E402

MIDDLE = 8.5  # the ship's middle on the deck plans

if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('names', nargs='*')
    a.add_argument('--q', default='good')
    a.add_argument('--stop', action='store_true', help='only model, and say how big it is')
    a.add_argument('--decks', action='store_true', help='only say where our hull is at the height of every deck')
    o = a.parse_args()
    if o.decks:
        for deck in (1, 2, 3, 4):  # at the height of a hip; a plan counts from starboard to port
            line = around(cut((4 - deck) * 3.5 + 1.2), 0.3)
            print(f'deck {deck}\nhull: [{", ".join(f"[{x:g}, {round(MIDDLE - y, 1):g}]" for x, y in line)}]')
        sys.exit()
    folder = f'{PUBLIC}/ship/outside'
    for name in o.names or SHIPS:
        t = time.time()
        r = SHIPS[name]()
        m = r.placed[0].prop.mesh
        print(f'{name}: {" x ".join(f"{v:.1f}" for v in r.size)} m, {len(m.t)} triangles, {len(m.p)} corners ({time.time() - t:.0f} s)', flush=True)
        if o.stop:
            continue
        size = write_room(r, bake(r, o.q, keep=True), folder=folder, meta={'size': r.size, 'boxes': r.boxes, 'lines': lines(r)}, shared=frozenset())
        maps = sum(os.path.getsize(f'{folder}/{name}_{s}.avif') for s in 'abdr')
        print(f'  {size / 1024:.0f} KB shapes, {maps / 1024:.0f} KB light, {time.time() - t:.0f} s', flush=True)
