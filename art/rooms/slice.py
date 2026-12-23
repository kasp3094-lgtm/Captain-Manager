"""The first test piece: a stretch of the habitation deck's passage."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from kit.bake import bake  # noqa: E402
from kit.export import write_props, write_room  # noqa: E402
from kit.mesh import Mesh, sheet  # noqa: E402
from kit.paths import PUBLIC  # noqa: E402
from kit.scene import Room, _built  # noqa: E402
from rooms.kit import HAB, passage  # noqa: E402

t = time.time()
r = Room('slice', 20, 7, 34, 10, 0, 2.72, 'Passage')
passage(r, HAB, [(23, 'stbd', 1.1, 'door'), (29.6, 'stbd', 1.1, 'door'), (25.6, 'port', 1.1, 'door'), (31.4, 'port', 1.1, 'door')], 7, 10, 3)
for x, f in ((20, 'aft'), (34, 'fwd')):
    r.wall(sheet(3.0, 2.8).at(1.5, 0, 0).mat('paint', '#9a9d98'), x, 7 if f == 'aft' else 10, f)
# Closed doors behind the frames.
for x, y, f in ((23, 7, 'port'), (29.6, 7, 'port'), (25.6, 10, 'stbd'), (31.4, 10, 'stbd')):
    s = 1 if f == 'port' else -1
    r.wall(sheet(1.2, 2.1).at(0.6, 0, 0).mat('paint_worn', '#8c5a34'), x - s * 0.6, y - s * 0.09, f)
r.reflect_at = [(x, 8.5, 1.5) for x in (22, 27, 32)]
print('built', round(time.time() - t, 1), 's', sum(len(f.mesh.t) for f in r.flats), 'triangles')
out = bake(r, sys.argv[1] if len(sys.argv) > 1 else 'draft')
print('room file', round(write_room(r, out) / 1024), 'KB')
write_props(list(_built.values()), f'{PUBLIC}/ship/props.bin')
print('total', round(time.time() - t, 1), 's')
