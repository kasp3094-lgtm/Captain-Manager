"""Gathers what the game must know about every room before it is loaded: its walls, floors, stairs,
furniture nobody can walk through, and the places people sit, stand and work; and the colours of each
deck's doors. One small file for the whole ship, public/assets/ship/plan.json, made from the headers of the built rooms.

    python art/tools/plan.py
"""
import glob
import gzip
import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from kit.paths import PUBLIC  # noqa: E402
from props.doors import PAINT  # noqa: E402


def head(path):
    raw = gzip.decompress(open(path, 'rb').read()[4:])
    n = struct.unpack('<I', raw[:4])[0]
    return json.loads(raw[4 : 4 + n])


def tidy(x):
    """Millimetres are enough."""
    if isinstance(x, float):
        return round(x, 3) + 0.0
    if isinstance(x, list):
        return [tidy(v) for v in x]
    if isinstance(x, dict):
        return {k: tidy(v) for k, v in x.items()}
    return x


def main():
    rooms = {}
    for path in sorted(glob.glob(f'{PUBLIC}/ship/rooms/*.bin')):
        h = head(path)
        size = sum(os.path.getsize(f) for f in glob.glob(path[:-4] + '[._]*') if os.path.basename(f)[: len(h['id'])] == h['id'])
        rooms[h['id']] = tidy(
            {
                'box': h['box'],
                **{k: h[k] for k in ('floors', 'ramps', 'solids', 'uses', 'screens') if h.get(k)},
                'exposure': h['exposure'],
                'texels': h['light']['size'][0] * h['light']['size'][1],
                'bytes': size,
            }
        )
    out = f'{PUBLIC}/ship/plan.json'
    doors = {deck: {'paint': paint, 'accent': accent} for deck, (paint, accent) in PAINT.items()}
    text = json.dumps({'rooms': rooms, 'doors': doors}, separators=(',', ':'))
    open(out, 'w').write(text + '\n')
    print(f'plan.json: {len(rooms)} rooms, {len(text) // 1024} KB ({len(gzip.compress(text.encode())) // 1024} KB packed)')


if __name__ == '__main__':
    main()
