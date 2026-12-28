# Credits and asset licences

Every third-party asset in this repository is listed here with its source and licence. The repository is public, so only assets whose licence allows redistribution (CC0, CC-BY, or our own work) may be committed.

| Asset | Source | Licence | Used for |
|---|---|---|---|
| Base body, its body and face shapes, joint weights | [MakeHuman / MPFB2](https://github.com/makehumancommunity/mpfb2), © the MakeHuman community | CC0 1.0 | The crew's bodies and faces (`public/assets/crew/`): shaped, dressed and painted by `art/people/` |
| Recorded movement | [Carnegie Mellon Graphics Lab motion capture database](http://mocap.cs.cmu.edu), in Bruce Hahne's BVH conversion (cgspeed.com) | Free for any use, worldwide | How the crew walk, stand, sit, work and talk (`public/assets/crew/moves.bin`), cut and fitted by `art/people/moves.py` |
| Barlow, Barlow Condensed | [The Barlow Project Authors](https://github.com/jpt/barlow) | SIL Open Font License 1.1 | The interface; signs, labels and displays aboard |
| Saira Stencil One | [The Saira Stencil Project Authors](https://github.com/Omnibus-Type/Saira), packaged by [Fontsource](https://fontsource.org) | SIL Open Font License 1.1 | Headings in the interface; everything stencilled aboard |
| Caveat, IBM Plex Mono, Playfair Display, VT323 | Their project authors, packaged by [Fontsource](https://fontsource.org) | SIL Open Font License 1.1 | Lettering on signs, posters, papers and displays (only the finished pictures are in this repository) |
| Permanent Marker (Font Diner), Special Elite (Astigmatic) | Packaged by [Fontsource](https://fontsource.org) | Apache License 2.0 | Handwriting on boards and notes; typewritten papers (as above) |

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

Everything else is our own, made by code in this repository: the ship, its rooms and everything in them, all surfaces, signs, posters, pictures and displays, the clothes and hair, the light, and every sound (synthesised in the browser by `src/sound/`).

## Software

The game is built on [Three.js](https://threejs.org/) (MIT) with its Basis Universal texture decoder (Apache-2.0, Binomial LLC), [meshoptimizer](https://github.com/zeux/meshoptimizer) (MIT), [React](https://react.dev/) (MIT), [inkjs](https://github.com/y-lohse/inkjs) (MIT) and [Zod](https://zod.dev/) (MIT). See `package.json` for the full list of dependencies.

The art tools use [Blender's Python module](https://www.blender.org/) (GPL), [Embree](https://www.embree.org/) (Apache-2.0), [Basis Universal](https://github.com/BinomialLLC/basis_universal) (Apache-2.0), NumPy, SciPy, Pillow and xatlas. None of them is part of the game or of this repository.
