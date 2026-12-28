/**
 * Look test for the pictures on the bridge's big displays, side by side:
 * art/tools/displays.html?displays=all&time=490&wait=0 (minutes since the first day began, and how many
 * seconds they have been on); displays=plot shows one of them as large as it goes. scale=0.6: as drawn on
 * slow computers.
 */
import {
  LinearSRGBColorSpace,
  Mesh,
  MeshBasicMaterial,
  NoToneMapping,
  OrthographicCamera,
  PlaneGeometry,
  WebGLRenderer,
} from 'three';
import { DISPLAYS, type DisplayId } from '../../src/content/displays';
import { ship, vessels } from '../../src/content/gameContent';
import { readingsAt } from '../../src/play/readings';
import { loadTextures } from '../../src/render/assets';
import { handMaterial } from '../../src/render/clocks';
import { Displays } from '../../src/render/displays/displays';
import { loadLetters } from '../../src/render/displays/pen';
import { Outside } from '../../src/render/outside';
import { LightRefiner } from '../../src/render/refine';
import { RoomLoader } from '../../src/render/room';
import { shipMaterials } from '../../src/render/shipMaterial';
import '../../src/ui/styles/base.css'; // for its letters

const canvas = document.getElementById('view') as HTMLCanvasElement;

async function main() {
  const drawing = document.createElement('canvas');
  const renderer = new WebGLRenderer({ canvas: drawing, preserveDrawingBuffer: true });
  renderer.toneMapping = NoToneMapping;
  renderer.outputColorSpace = LinearSRGBColorSpace;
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
  await loadLetters();
  const flat = new Mesh(new PlaneGeometry(2, 2), new MeshBasicMaterial({ toneMapped: false }));
  const camera = new OrthographicCamera(-1, 1, 1, -1, -1, 1);
  let displays: Displays | null = null;
  const show = async (query: string) => {
    const v = new URLSearchParams(query);
    const get = (name: string, fallback: number) => Number(v.get(name) ?? fallback);
    const scale = get('scale', 1);
    displays?.dispose();
    displays = new Displays(renderer, () => outside, materials.shared, { scale, samples: 4 });
    const about = { name: ship.name, vessels, readiness: get('readiness', 52) };
    displays.tell = () => readingsAt(get('time', 490), about);
    // Until the letters and the models are there.
    await new Promise((next) => setTimeout(next, 200));
    const models = [vessels.ours.model, ...vessels.others.map(({ id }) => id)];
    while (!outside.prepare(models)) await new Promise((next) => setTimeout(next, 50));
    displays.update(get('wait', 1), true);
    displays.refresh();
    const only = v.get('displays') ?? 'all';
    const ids = only === 'all' ? DISPLAYS : ([only] as DisplayId[]);
    const pen = canvas.getContext('2d')!;
    canvas.width = innerWidth;
    canvas.height = innerHeight;
    const columns = ids.length > 1 ? 2 : 1;
    const wide = innerWidth / columns;
    let [x, y, tall] = [0, 0, 0];
    for (const id of ids) {
      let from = displays.canvas(id);
      if (!from) {
        const map = materials.shared.uLive.value[0]!;
        const { width, height } = map.image as { width: number; height: number };
        renderer.setSize(width, height, false);
        (flat.material as MeshBasicMaterial).map = map;
        renderer.setRenderTarget(null);
        renderer.render(flat, camera);
        from = drawing;
      }
      const high = (wide * from.height) / from.width;
      pen.drawImage(from, x, y, wide - 6, high - 6);
      tall = Math.max(tall, high);
      x += wide;
      if (x > innerWidth - 10) [x, y, tall] = [0, y + tall, 0];
    }
  };
  await show(location.search);
  Object.assign(globalThis, { show });
  document.body.dataset['ready'] = 'true';
}

main().catch((error: unknown) => {
  console.error(error);
  document.body.dataset['ready'] = 'error';
});
