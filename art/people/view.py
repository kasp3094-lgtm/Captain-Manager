"""Clay pictures of meshes, for checking shapes while making people (Blender's Cycles renderer).

    from people.view import clay
    clay([(vertices, faces, '#c9a58a'), …], 'out.png', at=(yaw, height, distance), …)
"""
from __future__ import annotations

import math

import numpy as np


def clay(meshes, out, views=((0, 0.9, 3.2),), size=(500, 900), lens=60, samples=24, smooth=True):
    """Each view is (yaw in degrees around the figure, height looked at, distance[, x])."""
    import bpy
    from PIL import Image

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = size
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.8, 0.9, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.45
    for k, (v, f, c) in enumerate(meshes):
        v = np.asarray(v)
        me = bpy.data.meshes.new(f'm{k}')
        # Game space (Y up, facing +Z) to Blender's (Z up, facing -Y).
        me.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], [list(map(int, dict.fromkeys(map(int, q)))) for q in f])
        me.update()
        if smooth:
            me.shade_smooth()
        ob = bpy.data.objects.new(f'm{k}', me)
        mat = bpy.data.materials.new(f'c{k}')
        mat.use_nodes = True
        b = mat.node_tree.nodes['Principled BSDF']
        s = c.lstrip('#')
        b.inputs['Base Color'].default_value = (*[(int(s[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1)
        b.inputs['Roughness'].default_value = 0.62
        me.materials.append(mat)
        sc.collection.objects.link(ob)
    for at, size_, power, col in (((-1.6, -2.4, 3.0), 1.4, 130, (1, 0.95, 0.88)), ((2.4, -1.2, 1.6), 2.0, 45, (0.8, 0.88, 1)), ((0.5, 2.5, 2.6), 1.2, 90, (1, 1, 1))):
        L = bpy.data.lights.new('l', 'AREA')
        L.size, L.energy, L.color = size_, power, col
        o = bpy.data.objects.new('l', L)
        o.location = at
        d = np.array((0, 0, 1.0)) - at
        o.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(d[1], d[0]) - math.pi / 2)
        sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('cam')
    cam.lens = lens
    co = bpy.data.objects.new('cam', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    shots = []
    for i, (yaw, h, dist, *x) in enumerate(views):
        a = math.radians(yaw)
        px = x[0] if x else 0
        co.location = (px + math.sin(a) * dist, -math.cos(a) * dist, h)
        co.rotation_euler = (math.pi / 2, 0, a)
        sc.render.filepath = f'{out}.{i}.png'
        bpy.ops.render.render(write_still=True)
        shots.append(Image.open(f'{out}.{i}.png').convert('RGB'))
    sheet = Image.new('RGB', (sum(s.size[0] for s in shots), max(s.size[1] for s in shots)))
    at = 0
    import os

    for i, s in enumerate(shots):
        sheet.paste(s, (at, 0))
        at += s.size[0]
        os.remove(f'{out}.{i}.png')
    sheet.save(out)
