"""The surfaces everything is made of. The game and the light baker read the same list
(public/assets/ship/materials.json, written by art/textures/build.py).

`layer` is the surface's page in the texture arrays; `tile` how many metres one repeat covers;
`tint` the colour used when a part doesn't give one (tintable surfaces are painted white in the
texture); `edge` what shows where a bevel is worn: bare metal, a lighter or darker shade, or
nothing.
"""
_LIST = [
    # name, tile, default tint, edge
    ('glow', 1.0, '#ffffff', 'none'),
    ('paint', 2.0, '#c9ccc8', 'metal'),
    ('paint_worn', 2.0, '#c9ccc8', 'metal'),
    ('steel', 1.0, '#ffffff', 'light'),
    ('steel_dark', 1.0, '#ffffff', 'light'),
    ('galv', 1.5, '#ffffff', 'light'),
    ('plate', 1.0, '#ffffff', 'light'),
    ('rubber', 1.0, '#8d9698', 'none'),
    ('vinyl', 2.0, '#b9b4a6', 'none'),
    ('wood', 1.2, '#a07650', 'light'),
    ('laminate', 1.0, '#cfc6b2', 'light'),
    ('plastic', 1.0, '#3a3d40', 'light'),
    ('rubber_flat', 1.0, '#ffffff', 'none'),
    ('canvas', 0.5, '#6b6f5c', 'none'),
    ('cloth', 1.0, '#d9dcdf', 'none'),
    ('wool', 0.6, '#5b6675', 'none'),
    ('leather', 0.6, '#5a4030', 'light'),
    ('foam', 1.0, '#b7b9b4', 'none'),
    ('perf', 0.6, '#d5d7d3', 'none'),
    ('tile', 1.0, '#e6e8e4', 'none'),
    ('quilt', 1.0, '#c9c3b2', 'none'),
    ('cardboard', 1.0, '#ffffff', 'none'),
    ('paper', 0.5, '#ffffff', 'none'),
    ('carpet', 0.6, '#4b5562', 'none'),
    ('brass', 0.8, '#ffffff', 'light'),
    ('planks', 2.0, '#a87a52', 'none'),
    ('mirror', 1.0, '#ffffff', 'none'),
    # Drawn in their own pass, not from the texture arrays:
    ('glass', 1.0, '#e8f2f2', 'none'),
    ('screen', 1.0, '#ffffff', 'none'),
    ('decal', 1.0, '#ffffff', 'none'),
    ('grating', 1.0, '#ffffff', 'none'),
]

MATERIALS = {
    name: {'index': i, 'layer': i, 'tile': tile, 'tint': tint, 'edge': edge}
    for i, (name, tile, tint, edge) in enumerate(_LIST)
}
NAMES = [row[0] for row in _LIST]
# Surfaces with a page in the texture arrays.
TEXTURED = [n for n in NAMES if n not in ('glow', 'glass', 'screen', 'decal', 'grating')]
