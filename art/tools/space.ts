/**
 * Look test for ships seen from outside: art/tools/space.html?ships=patrol&yaw=40&pitch=18&far=190
 * Several: ships=patrol@0,0,0,0|other@-120,20,60,35 (metres aft, up, to port; heading).
 */
import { LinearSRGBColorSpace, NoToneMapping, WebGLRenderer } from 'three';
import { loadTextures } from '../../src/render/assets';
import { handMaterial } from '../../src/render/clocks';
import { Outside, type Placed } from '../../src/render/outside';
import { GLINT, Post } from '../../src/render/post';
import { LightRefiner } from '../../src/render/refine';
import { RoomLoader } from '../../src/render/room';
import { shipMaterials } from '../../src/render/shipMaterial';

const canvas = document.getElementById('view') as HTMLCanvasElement;

async function main() {
  const renderer = new WebGLRenderer({
    canvas,
    antialias: false,
    powerPreference: 'high-performance',
  });
  renderer.toneMapping = NoToneMapping;
  renderer.outputColorSpace = LinearSRGBColorSpace;
  renderer.setSize(innerWidth, innerHeight, false);
  const base = import.meta.env.BASE_URL;
  const textures = await loadTextures(renderer, base);
  const materials = shipMaterials(textures, {});
  const outside = new Outside(
    renderer,
    new RoomLoader(base),
    materials,
    new LightRefiner(renderer, true),
    handMaterial(materials.shared.uLamps),
    textures.noise,
  );
  const post = new Post(renderer, { samples: 4, occlusion: true, bloom: true, smooth: true });
  const show = async (query: string) => {
    const v = new URLSearchParams(query);
    const get = (name: string, fallback: number) => Number(v.get(name) ?? fallback);
    const ships = (v.get('ships') ?? 'patrol').split('|').map((one): Placed => {
      const [model = '', at = ''] = one.split('@');
      const [x = 0, y = 0, z = 0, yaw = 0, pitch = 0, roll = 0] = at.split(',').map(Number);
      return {
        model,
        at: [x, y, z],
        yaw,
        pitch,
        roll,
        burn: get('burn', 0),
        lamps: get('lamps', 1),
      };
    });
    outside.compose(ships);
    while (!outside.complete) await new Promise((next) => setTimeout(next, 50));
    const [x = 0, y = 0, z = 0] = (v.get('to') ?? '0,0,0').split(',').map(Number);
    Object.assign(outside.orbit, {
      yaw: get('yaw', 40),
      pitch: get('pitch', 18),
      far: get('far', 190),
      view: get('fov', 30),
    });
    outside.orbit.at.splice(0, 3, x, y, z);
    outside.fill = get('fill', 0.35);
    outside.aim(innerWidth / innerHeight);
    outside.cast();
    post.exposure = get('ev', 1);
    materials.shared.uGlint.value = GLINT / post.exposure;
    post.render(outside.scene, outside.camera, 0);
    post.render(outside.scene, outside.camera, 0);
    console.log(`${renderer.info.render.calls} calls, ${renderer.info.render.triangles} triangles`);
  };
  await show(location.search);
  Object.assign(globalThis, { show });
  document.body.dataset['ready'] = 'true';
}

main().catch((error: unknown) => {
  console.error(error);
  document.body.dataset['ready'] = 'error';
});
