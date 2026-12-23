/**
 * Look test: draws one or more rooms from a given place, for judging the art while it is made.
 * next.html?rooms=slice&at=21,8.5,1.65&yaw=90&pitch=0&fov=60&night=0
 */
import { LinearSRGBColorSpace, NoToneMapping, PerspectiveCamera, Scene, WebGLRenderer } from 'three';
import { loadProps, loadTextures } from './render/assets';
import { Post } from './render/post';
import { RoomView } from './render/room';
import { shipMaterials } from './render/shipMaterial';

const q = new URLSearchParams(location.search);
const num = (name: string, fallback: number) => Number(q.get(name) ?? fallback);
const canvas = document.getElementById('view') as HTMLCanvasElement;

async function main() {
  const renderer = new WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
  renderer.toneMapping = NoToneMapping;
  renderer.outputColorSpace = LinearSRGBColorSpace;
  renderer.setPixelRatio(num('dpr', 1));
  renderer.setSize(innerWidth, innerHeight, false);
  const base = import.meta.env.BASE_URL;
  const t0 = performance.now();
  const [textures, props] = await Promise.all([loadTextures(renderer, base), loadProps(base, q.get("lib") ?? "props")]);
  const materials = shipMaterials(textures);
  const night = num('night', 0);
  materials.shared.uLamps.value.set(1 - night, night);
  const scene = new Scene();
  let triangles = 0;
  for (const id of (q.get('rooms') ?? 'slice').split(',')) {
    const room = await RoomView.load(base, id, props, materials);
    scene.add(room.group);
    triangles += room.triangles;
  }
  const camera = new PerspectiveCamera(num('fov', 62), innerWidth / innerHeight, 0.05, 200);
  const [x = 0, y = 0, z = 1.65] = (q.get('at') ?? '21,8.5,1.65').split(',').map(Number);
  camera.position.set(x, z, y);
  // Yaw: degrees clockwise on the plan from starboard (-y).
  camera.rotation.order = 'YXZ';
  camera.rotation.y = (-num('yaw', 90) * Math.PI) / 180;
  camera.rotation.x = (-num('pitch', 0) * Math.PI) / 180;
  camera.updateMatrixWorld();
  const post = new Post(renderer, { samples: num('msaa', 4), occlusion: q.get('ao') !== '0', bloom: q.get('bloom') !== '0', smooth: true });
  post.exposure = num('ev', 1.6);
  post.render(scene, camera, 0);
  post.render(scene, camera, 0);
  console.log(`ready in ${Math.round(performance.now() - t0)} ms, ${triangles} triangles, ${renderer.info.render.calls} calls`);
  document.body.dataset['ready'] = 'true';
}
main().catch((error: unknown) => {
  console.error(error);
  document.body.dataset['ready'] = 'error';
});
