/**
 * Look test: draws one or more rooms from a given place, for judging the art while it is made.
 * next.html?rooms=crew-mess&at=21,8.5,1.65&yaw=90&pitch=0&fov=60&night=0
 */
import {
  LinearSRGBColorSpace,
  NoToneMapping,
  PerspectiveCamera,
  Scene,
  WebGLRenderer,
} from 'three';
import { crew, ship } from './content/gameContent';
import type { Doing } from './content/crew';
import { loadCrewTextures, loadProps, loadTextures } from './render/assets';
import { CrewMaterials } from './render/crew/material';
import { CrewParts } from './render/crew/parts';
import { Person } from './render/crew/person';
import { portrait } from './render/crew/recipe';
import { Post } from './render/post';
import { RoomView } from './render/room';
import { shipMaterials } from './render/shipMaterial';
import { Sky } from './render/sky';
import { buildRoster, hash } from './sim/crew';
import { outfitFor } from './sim/outfit';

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
  const [textures, props] = await Promise.all([
    loadTextures(renderer, base),
    loadProps(base, q.get('lib') ?? 'props'),
  ]);
  const materials = shipMaterials(textures);
  const scene = new Scene();
  const sky = new Sky(textures.noise);
  scene.add(sky.mesh);
  let triangles = 0;
  const rooms: RoomView[] = [];
  for (const id of (q.get('rooms') ?? 'slice').split(',')) {
    const room = await RoomView.load(base, id, props, materials);
    scene.add(room.group);
    rooms.push(room);
    triangles += room.triangles;
  }
  // People to judge: people=okafor:duty@21,8.5,90;crew-07:leisure@22,8,270 (who, doing what, x, y, yaw). A third word after the second colon picks another hairstyle.
  const people: Person[] = [];
  if (q.get('people')) {
    const [parts, maps] = await Promise.all([
      CrewParts.load(base),
      loadCrewTextures(renderer, base),
    ]);
    const make = new CrewMaterials(
      maps,
      textures.surface,
      textures.list,
      materials.shared.uLamps,
      materials.shared.uTime,
      num('msaa', 4) > 0,
    );
    const { members } = buildRoster(crew, ship);
    for (const wanted of q.get('people')!.split(';')) {
      const [, id = '', doing = 'duty', style, at = ''] =
        /^([^:@]+):?([a-z]*):?([a-z-]*)@(.*)$/.exec(wanted) ?? [];
      const member = members.find((one) => one.id === id) ?? members[Number(id) || 0]!;
      const start = performance.now();
      const look = portrait(
        { seed: hash(member.id), ...member.look, ...(style ? { style } : {}) },
        outfitFor(member, (doing || 'duty') as Doing, crew.uniforms),
        { has: (n) => parts.has(n), face: parts.head.face },
      );
      const person = new Person(parts, make, look);
      const [x = 0, y = 0, yaw = 0, level = 0] = at.split(',').map(Number);
      const here = rooms.find(
        ({ head: { box } }) => x > box[0] && y > box[1] && x < box[3] && y < box[4],
      )!;
      Object.assign(person.stance, {
        x,
        y: here.head.box[2],
        z: y,
        facing: Math.PI - (yaw * Math.PI) / 180,
      });
      person.detail(level);
      stand(
        person,
        parts.head.bones.map((bone) => bone.name),
      );
      person.follow();
      scene.add(person.group);
      people.push(person);
      console.log(
        member.id,
        member.title,
        look.recipe.pieces.map((p) => p.part).join(' '),
        person.triangles,
        `${Math.round(performance.now() - start)} ms`,
      );
    }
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
    for (const person of people) {
      const { x: px, z: pz } = person.stance;
      const room = rooms.find(
        ({ head: { box } }) => px > box[0] && pz > box[1] && px < box[3] && pz < box[4],
      )!;
      person.light(
        { air: room.air, mirror: room.materials[0]!.uniforms, deck: room.head.box[2] },
        1 - night,
        night,
      );
    }
    const open = day + (dark - day) * night;
    post.exposure = get('ev', 1.6) * open;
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
/** Arms down, weight on both feet. */
function stand(person: Person, names: readonly string[]) {
  const bone = (name: string) => names.indexOf(name);
  const { pose } = person;
  for (const [side, s] of [
    ['l', 1],
    ['r', -1],
  ] as const) {
    pose.set(bone(`upperarm_${side}`), 0.1, -0.1 * s, -0.62 * s);
    pose.set(bone(`lowerarm_${side}`), 0.3, 0.0, -0.02 * s);
    pose.set(bone(`thigh_${side}`), 0, 0.05 * s, -0.085 * s);
    pose.set(bone(`calf_${side}`), 0, 0, 0);
  }
}

main().catch((error: unknown) => {
  console.error(error);
  document.body.dataset['ready'] = 'error';
});
