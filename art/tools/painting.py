"""Paints a picture over in oil: each stroke takes the colour of the calmest corner round it, and years of
varnish lie on top. The one of our own ship that hangs aboard was made this way:

    node art/tools/look.mjs ship.png "ships=patrol&yaw=50&pitch=14&far=172&fov=30&burn=1&fill=0.35&to=-4,-6,6"
    python art/tools/painting.py ship.png art/graphics/kestrel.jpg     # then: node art/graphics/build.mjs --pack
"""
import sys

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy import ndimage

SIZE = 1040, 500
BRUSH = 5  # pixels


def strokes(a):
    grey = a.mean(2)
    calmest, picked = np.full(grey.shape, np.inf), np.zeros_like(a)
    for up in (-1, 1):
        for left in (-1, 1):

            def corner(x, at=(up * (BRUSH // 2), left * (BRUSH // 2))):
                return ndimage.uniform_filter(x, BRUSH + 1, origin=at, mode='nearest')

            mean = corner(grey)
            unrest = corner(grey * grey) - mean * mean
            colour = np.stack([corner(a[..., k]) for k in range(3)], -1)
            calmer = unrest < calmest
            calmest = np.where(calmer, unrest, calmest)
            picked = np.where(calmer[..., None], colour, picked)
    return picked


if __name__ == '__main__':
    source, out = sys.argv[1:3]
    im = Image.open(source).convert('RGB').resize(SIZE, Image.LANCZOS)
    im = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(1.35)).enhance(1.12)
    a = strokes(np.asarray(im, float))
    bristles = ndimage.gaussian_filter(np.random.default_rng(5).normal(size=a.shape[:2]), (0.7, 5))
    a = a * (1 + 0.035 * (bristles / bristles.std())[..., None]) * (1.03, 0.99, 0.88) + (9, 7, 3)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.filter(ImageFilter.UnsharpMask(1.2, 60, 0)).save(out, quality=88)
