"""Compresses the drawn sheets (called by build.mjs --pack)."""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

work, out, pages = sys.argv[1], sys.argv[2], int(sys.argv[3])
basisu = os.environ.get('BASISU', '/home/user/binomialllc/basis_universal/bin/basisu')


def run(args):
    r = subprocess.run([basisu, *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-2000:] + r.stderr[-2000:])


files = []
for i in range(max(2, pages)):  # an array texture needs at least two pages
    src = f'{work}/page{i}.png'
    a = np.asarray(Image.open(src).convert('RGBA') if i < pages else Image.new('RGBA', (2048, 2048)), np.float64) / 255
    # Colour times coverage, in linear light, so soft edges stay clean when sampled small.
    c = np.where(a[..., :3] <= 0.04045, a[..., :3] / 12.92, ((a[..., :3] + 0.055) / 1.055) ** 2.4) * a[..., 3:]
    c = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    f = f'{work}/pre{i}.png'
    Image.fromarray(np.round(np.concatenate([c, a[..., 3:]], -1) * 255).astype(np.uint8)).save(f)
    files += ['-file', f]
run(['-ktx2', '-tex_type', '2darray', '-mipmap', '-uastc', '-uastc_level', '1', '-uastc_rdo_l', '1.0', *files, '-output_file', f'{out}/pictures.ktx2'])
# Screens are looked up by square root of brightness: store them that way.
Image.open(f'{work}/screens.png').convert('RGB').save(f'{work}/screens_rgb.png')
run(['-ktx2', '-mipmap', '-uastc', '-uastc_level', '1', '-uastc_rdo_l', '1.0', '-linear', '-file', f'{work}/screens_rgb.png', '-output_file', f'{out}/screens.ktx2'])
for n in ('pictures', 'screens'):
    print(n, os.path.getsize(f'{out}/{n}.ktx2') // 1024, 'KB')
