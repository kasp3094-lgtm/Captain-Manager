"""Packs the parts of the ship that move by themselves: python art/tools/moving.py

    public/assets/ship/moving.bin   the hatches, their wheels and the lift's leaves (art/props/doors.py),
                                    and the railgun's loader (art/props/loader.py)
"""
import os
import sys

ART = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ART)
import props.doors  # noqa: E402, F401
import props.loader  # noqa: E402
from kit.export import write_props  # noqa: E402
from kit.paths import PUBLIC  # noqa: E402
from kit.scene import build_prop  # noqa: E402

if __name__ == '__main__':
    parts = [build_prop(name) for name in ('hatch', 'hatch_wheel', 'door_leaf', *props.loader.MOVING)]
    size = write_props(parts, f'{PUBLIC}/ship/moving.bin')
    print(f'moving.bin: {size / 1024:.0f} KB', ', '.join(f'{p.name} {len(p.mesh.t)} triangles' for p in parts))
