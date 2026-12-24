/** Walking test: the ship and the captain only, for judging how it looks and moves (play.html). */
import { balance, ship } from '../content/gameContent';
import { Input } from './input';
import { QUALITY, type QualityName } from './quality';
import { loadWorld, makeRenderer, World } from './world';

const q = new URLSearchParams(location.search);
const canvas = document.getElementById('view') as HTMLCanvasElement;

async function main() {
  const base = import.meta.env.BASE_URL;
  const renderer = makeRenderer(canvas);
  const quality = QUALITY[(q.get('quality') ?? 'high') as QualityName];
  const files = await loadWorld(renderer, base);
  const world = new World(renderer, files, ship, balance.player, base, quality);
  const { captain, map } = world;
  const input = new Input(canvas);
  const put = (at: string, yaw = 90, pitch = 0) => {
    const [x = 30, y = 8.5, z = 7] = at.split(',').map(Number);
    captain.place(map.at(x, y, z) ?? captain.at.place, x, y, z, yaw, pitch);
  };
  put(q.get('at') ?? '30,8.5,7', Number(q.get('yaw') ?? 90), Number(q.get('pitch') ?? 0));
  const fit = () =>
    world.resize(innerWidth, innerHeight, Math.min(devicePixelRatio, quality.scale));
  fit();
  addEventListener('resize', fit);
  canvas.addEventListener('click', () => void canvas.requestPointerLock());
  input.enable(true);
  const loaded = async (reach: number) => {
    while (world.view.progress(captain.at.place, captain.eye, reach) < 1) {
      world.look(1 / 60, true);
      await new Promise((done) => setTimeout(done, 5));
    }
  };
  await loaded(Number(q.get('reach') ?? 12));
  let time = 0;
  const frame = (dt: number) => {
    time += dt;
    world.update(dt, input);
    world.look(dt);
  };
  Object.assign(globalThis, {
    world,
    put,
    loaded,
    /** Walks for some seconds without drawing: ahead and aside as the keys would. */
    go(seconds: number, ahead = 0, aside = 0) {
      for (let t = 0; t < seconds; t += 1 / 60) {
        world.update(1 / 60, null);
        captain.walk(1 / 60, { ahead, aside, hurry: false });
        world.look(1 / 60);
      }
      world.draw(time);
    },
  });
  if (q.has('still')) {
    frame(1 / 60);
    world.draw(time);
  } else {
    let last = performance.now();
    const loop = (now: number) => {
      frame(Math.min(0.1, (now - last) / 1000));
      last = now;
      world.draw(time);
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }
  document.body.dataset['ready'] = 'true';
}

main().catch((error: unknown) => {
  console.error(error);
  document.body.dataset['ready'] = 'error';
});
