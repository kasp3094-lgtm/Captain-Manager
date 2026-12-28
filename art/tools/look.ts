/**
 * Look test: draws one or more rooms from a given place, for judging the art while it is made.
 * art/tools/look.html?rooms=crew-mess&at=21,8.5,1.65&yaw=90&pitch=0&fov=60&night=0
 */
import {
  LinearSRGBColorSpace,
  NoToneMapping,
  PerspectiveCamera,
  Scene,
  WebGLRenderer,
} from 'three';
import { crew, ship, vessels } from '../../src/content/gameContent';
import type { Doing } from '../../src/content/crew';
import { readingsAt } from '../../src/play/readings';
import { loadCrewTextures, loadTextures } from '../../src/render/assets';
import { handMaterial } from '../../src/render/clocks';
import { actAt } from '../../src/render/crew/acts';
import { Actor, type Act } from '../../src/render/crew/actor';
import type { HoldName } from '../../src/render/crew/holds';
import { CrewMaterials } from '../../src/render/crew/material';
import { Moves } from '../../src/render/crew/moves';
import { CrewParts } from '../../src/render/crew/parts';
import { Person } from '../../src/render/crew/person';
import { portrait } from '../../src/render/crew/recipe';
import { Displays } from '../../src/render/displays/displays';
import { loadLetters } from '../../src/render/displays/pen';
import { Outside } from '../../src/render/outside';
import { GLINT, Post } from '../../src/render/post';
import { LightRefiner } from '../../src/render/refine';
import { RoomLoader, RoomView } from '../../src/render/room';
import { shipMaterials } from '../../src/render/shipMaterial';
import { Sky } from '../../src/render/sky';
import { buildRoster, hash } from '../../src/sim/crew';
import { outfitFor } from '../../src/sim/outfit';
import '../../src/ui/styles/base.css'; // the letters on the big displays

const q = new URLSearchParams(location.search);
const num = (name: string, fallback: number) => Number(q.get(name) ?? fallback);
const canvas = document.getElementById('view') as HTMLCanvasElement;

async function main() {
  const renderer = new WebGLRenderer({
    canvas,
    antialias: false,
    powerPreference: 'high-performance',
  });
  renderer.toneMapping = NoToneMapping;
  renderer.outputColorSpace = LinearSRGBColorSpace;
  renderer.setPixelRatio(num('dpr', 1));
  renderer.setSize(innerWidth, innerHeight, false);
  const base = import.meta.env.BASE_URL;
  const t0 = performance.now();
  const textures = await loadTextures(renderer, base);
  const materials = shipMaterials(textures, { soft: q.get('soft') !== '0' });
  const scene = new Scene();
  const sky = new Sky(textures.noise);
  scene.add(sky.mesh);
  let triangles = 0;
  const rooms: RoomView[] = [];
  const loader = new RoomLoader(base);
  const refiner = new LightRefiner(renderer, q.get('refine') !== '0');
  const hands = handMaterial(materials.shared.uLamps);
  for (const id of (q.get('rooms') ?? 'slice').split(',')) {
    const room = new RoomView(await loader.load(id));
    const steps = room.prepare(renderer, materials, refiner, hands);
    while (!steps.next().done);
    scene.add(room.group);
    rooms.push(room);
    triangles += room.triangles;
  }
  // The big displays show a morning's readings: time=490 (minutes since midnight).
  if (rooms.some(({ head }) => head.screens?.length)) {
    const args = [renderer, loader, materials, refiner, hands, textures.noise] as const;
    const outside = new Outside(...args);
    const displays = new Displays(renderer, () => outside, materials.shared, {
      scale: 1,
      samples: 4,
    });
    displays.tell = () =>
      readingsAt(num('time', 490), { name: ship.name, vessels, readiness: 52 });
    await loadLetters();
    while (!outside.prepare([vessels.ours.model, 'belt-rock']))
      await new Promise((next) => setTimeout(next, 50));
    displays.refresh();
  }
  // People to judge: people=okafor:duty@21,8.5,90|body=sit|seat=0.45;crew-07:leisure@22,8,270
  // (who, doing what, x, y, yaw). A third word after the second colon picks another hairstyle.
  // uses=eat (or duty, sleep …) puts someone at every seat, desk and bunk of the rooms instead;
  // every=2 fills every second one.
  const people: Person[] = [];
  const actors: Actor[] = [];
  if (q.get('people') || q.get('uses')) {
    const [parts, maps, moves] = await Promise.all([
      CrewParts.load(base),
      loadCrewTextures(renderer, base),
      Moves.load(base),
    ]);
    const make = new CrewMaterials(
      maps,
      textures.surface,
      textures.list,
      materials.shared,
      num('msaa', 4) > 0,
    );
    const { members } = buildRoster(crew, ship);
    const average = Float32Array.from(parts.head.joints.flat());
    const enter = (
      who: string,
      doing: Doing,
      style: string | undefined,
      place: { x: number; y: number; z: number; yaw: number },
      level: number,
    ) => {
      const member = members.find((one) => one.id === who) ?? members[Number(who) || 0]!;
      const start = performance.now();
      const look = portrait(
        { seed: hash(member.id), ...member.look, ...(style ? { style } : {}) },
        outfitFor(member, doing, crew.uniforms),
        { has: (n) => parts.has(n), face: parts.head.face },
      );
      const person = new Person(member.id, parts, make, look);
      Object.assign(person.stance, {
        x: place.x,
        y: place.z,
        z: place.y,
        facing: Math.PI - (place.yaw * Math.PI) / 180,
      });
      person.detail(level);
      const actor = new Actor(person, moves, hash(member.id), average);
      scene.add(person.group);
      people.push(person);
      actors.push(actor);
      if (people.length < 9)
        console.log(
          member.id,
          member.title,
          look.recipe.pieces.map((p) => p.part).join(' '),
          person.triangles,
          `${Math.round(performance.now() - start)} ms`,
        );
      return actor;
    };
    for (const wanted of q.get('people')?.split(';') ?? []) {
      const [who = '', ...wants] = wanted.split('|');
      const [, id = '', doing = 'duty', style, at = ''] =
        /^([^:@]+):?([a-z]*):?([a-z-]*)@(.*)$/.exec(who) ?? [];
      const [x = 0, y = 0, yaw = 0, level = 0] = at.split(',').map(Number);
      const here = rooms.find(
        ({ head: { box } }) => x > box[0] && y > box[1] && x < box[3] && y < box[4],
      )!;
      const want = new Map(wants.map((w) => w.split('=') as [string, string]));
      const z = here.head.box[2] + Number(want.get('z') ?? 0);
      act(enter(id, (doing || 'duty') as Doing, style, { x, y, z, yaw }, level), want);
    }
    if (q.get('uses')) {
      const doing = q.get('uses') as Doing;
      let n = num('first', 0);
      let k = 0;
      for (const { head } of rooms) {
        for (const use of head.uses) {
          if (k++ % num('every', 1) || (q.get('pose') && !q.get('pose')!.includes(use.pose)))
            continue;
          const id = String((n += 7) % members.length);
          const actor = enter(id, doing, undefined, { ...use, z: head.box[2] + use.z }, 0);
          const part = actAt(
            use,
            doing,
            (topic) => (hash(`${id}:${topic}:${k}`) >>> 0) / 4294967296,
          );
          if (part.body === 'run') actor.walk(2.5);
          else actor.do(part, 0.01);
          for (let t = 0; t < 4 + (k % 5); t += 1 / 30) actor.update(1 / 30);
        }
      }
    }
  }
  // For finding faults: refl=0 leaves out reflections, plain=1 textures.
  for (const room of rooms)
    for (const material of room.materials) {
      if (q.get('refl') === '0') material.uniforms['uReflTop']!.value = 0;
      if (q.has('plain')) material.defines['PLAIN'] = q.get('plain')!;
    }
  const camera = new PerspectiveCamera(62, innerWidth / innerHeight, 0.05, 200);
  camera.rotation.order = 'YXZ';
  const post = new Post(renderer, {
    samples: num('msaa', 4),
    occlusion: q.get('ao') !== '0',
    bloom: q.get('bloom') !== '0',
    smooth: true,
  });
  /** Draws the view a query describes; art/tools/look.mjs calls it for each picture. */
  const show = (query: string) => {
    const v = new URLSearchParams(query);
    const get = (name: string, fallback: number) => Number(v.get(name) ?? fallback);
    const night = get('night', 0);
    materials.shared.uLamps.value.set(1 - night, night);
    const [x = 0, y = 0, z = 1.65] = (v.get('at') ?? '21,8.5,1.65').split(',').map(Number);
    camera.fov = get('fov', 62);
    camera.updateProjectionMatrix();
    camera.position.set(x, z, y);
    // Yaw: degrees clockwise on the plan from starboard (-y).
    camera.rotation.y = (-get('yaw', 90) * Math.PI) / 180;
    camera.rotation.x = (-get('pitch', 0) * Math.PI) / 180;
    camera.updateMatrixWorld();
    const here = rooms.find(
      ({ head: { box } }) =>
        x > box[0] &&
        y > box[1] &&
        z > box[2] - 0.2 &&
        x < box[3] &&
        y < box[4] &&
        z < box[5] + 0.2,
    );
    const [day, dark] = here?.head.exposure ?? [1, 1];
    const open = day + (dark - day) * night;
    // Time goes on: t=2 shows everyone two seconds later.
    for (let t = get('t', 0); t > 0; t -= 1 / 30) for (const actor of actors) actor.update(1 / 30);
    for (const person of people) person.place();
    for (const person of people) {
      const { x: px, z: pz } = person.stance;
      const room = rooms.find(
        ({ head: { box } }) => px > box[0] && pz > box[1] && px < box[3] && pz < box[4],
      )!;
      person.light(
        { air: room.air, mirror: room.materials[0]!.uniforms, deck: room.head.box[2], open },
        1 - night,
        night,
      );
    }
    post.exposure = get('ev', 1.9) * open;
    materials.shared.uGlint.value = GLINT / post.exposure;
    sky.shown = 1 / open;
    post.render(scene, camera, 0);
    post.render(scene, camera, 0);
  };
  show(location.search);
  Object.assign(globalThis, { show });
  console.log(
    `ready in ${Math.round(performance.now() - t0)} ms, ${triangles} triangles, ${renderer.info.render.calls} calls`,
  );
  document.body.dataset['ready'] = 'true';
}
/** Gives someone their part, described in the address: body=sit|seat=0.45|hands=keys|desk=0.3,0.76|t=3 */
function act(actor: Actor, want: ReadonlyMap<string, string>) {
  const number = (key: string) => (want.has(key) ? { [key]: Number(want.get(key)) } : {});
  const list = (key: string) => want.get(key)?.split(',').map(Number);
  const speed = Number(want.get('walk') ?? 0);
  const part: Act = {
    body: want.get('body') ?? want.get('move')?.replace(/-\d+$/, '') ?? 'stand',
    ...(want.has('move') ? { move: want.get('move')! } : {}),
    ...(want.has('hands') ? { hands: want.get('hands') as HoldName } : {}),
    ...(want.has('desk') ? { desk: list('desk') as [number, number] } : {}),
    ...(want.has('item') ? { item: want.get('item')! } : {}),
    ...(want.has('eyes') ? { eyes: list('eyes') as [number, number, number] } : {}),
    ...(want.has('asleep') ? { asleep: true } : {}),
    ...number('wall'),
    ...number('pedal'),
    ...number('seat'),
    ...number('recline'),
    ...number('lean'),
  };
  if (speed) actor.walk(speed);
  else actor.do(part, 0.01);
  if (want.has('look')) actor.look(list('look') as [number, number, number]);
  if (want.has('say')) actor.speak(99);
  if (want.has('mood')) actor.mood = { [want.get('mood')!]: 0.8 };
  for (let t = Number(want.get('t') ?? 2); t > 0; t -= 1 / 30) {
    actor.update(1 / 30);
    if (want.has('talk')) actor.gesticulate(want.get('talk'), 0.9);
  }
}

main().catch((error: unknown) => {
  console.error(error);
  document.body.dataset['ready'] = 'error';
});
