"""What a ship looks like from its port side, as a line round it: for the bridge's displays, which draw it."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from .hull import SCALE

# Metres to a pixel of the drawing the line is taken from, and how far it may cut a corner.
FINE, LOOSE = 0.10, 0.16
# The eight ways round a pixel, clockwise from the left.
ROUND = [(0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1)]


def _trace(solid):
    """The pixels along the edge of the one solid thing in a picture, in order (Moore's way round it)."""
    rows, cols = np.nonzero(solid)
    i = np.lexsort((cols, rows))[0]
    start = here = (int(rows[i]), int(cols[i]))
    back, line = 0, [start]
    for _ in range(solid.size):
        for k in range(1, 9):
            r, c = ROUND[(back + k) % 8]
            to = (here[0] + r, here[1] + c)
            if solid[to]:
                back = (back + k + 5) % 8  # look on from just behind where we came from
                here = to
                break
        if here == start:
            return line
        line.append(here)
    return line


def _straighten(p, loose):
    """Leaves out the points that lie within `loose` of a straight line between others."""
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        way = p[b] - p[a]
        off = p[a + 1 : b] - p[a]
        long = np.hypot(*way)
        far = np.abs(way[0] * off[:, 1] - way[1] * off[:, 0]) / long if long > 1e-6 else np.hypot(*off.T)
        k = int(np.argmax(far))
        if far[k] > loose:
            keep[a + 1 + k] = True
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[keep]


def outline(room, loose=LOOSE):
    """[[metres aft of the bow, metres above the lowest deck], …], once round."""
    one = room.placed[0]
    mesh = one.prop.mesh
    p = (mesh.p @ one.m[:3, :3].T + one.m[:3, 3])[:, [0, 2]] / SCALE
    low = p.min(0) - 6 * FINE
    size = np.ceil((p.max(0) - low) / FINE).astype(int) + 8
    picture = Image.new('L', (int(size[0]), int(size[1])))
    draw = ImageDraw.Draw(picture)
    for t in np.asarray(mesh.t):
        draw.polygon([tuple(q) for q in (p[t] - low) / FINE], fill=1, outline=1)
    # Aerials thinner than a hand go; what they leave behind in one piece is the ship.
    solid = ndimage.binary_opening(np.array(picture) > 0, iterations=1)
    solid = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(solid, 6), iterations=4))
    parts, n = ndimage.label(solid)
    solid = parts == 1 + int(np.argmax(ndimage.sum(solid, parts, range(1, n + 1))))
    line = np.array(_trace(solid), float)[:, ::-1] - 6 + 0.5
    line = _straighten(np.vstack([line, line[:1]]) * FINE + low, loose)[:-1]
    return [[round(float(x), 1), round(float(z), 1)] for x, z in line]
