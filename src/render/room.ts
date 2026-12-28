/**
 * One room of the ship, ready to draw: a mesh per drawing pass, its baked light, its reflections
 * and the light in its air. Loading comes in steps, so that handing it all to the graphics card
 * never holds up a frame for long.
 */
import {
  BufferAttribute,
  BufferGeometry,
  Group,
  Mesh,
  Sphere,
  Vector3,
  type RawShaderMaterial,
  type Texture,
  type WebGLRenderer,
  type WebGLRenderTarget,
} from 'three';
import { Air } from './air';
import { loadData } from './assets';
import { Clocks } from './clocks';
import { asset } from './files';
import { PASSES, type RoomData, type RoomInfo, type RoomPart } from './merge';
import type { LightRefiner } from './refine';
import type { RoomReply, RoomRequest } from './roomWorker';
import type { ShipMaterials } from './shipMaterial';

/** What a material needs to mirror a room (glsl.ts). */
const MIRROR = [
  'uRefl',
  'uReflInfo',
  'uReflTop',
  'uReflCount',
  'uReflAt',
  'uBoxMin',
  'uBoxMax',
] as const;

/** A room's files, fetched and unpacked. */
export interface RoomFiles {
  readonly data: RoomData;
  readonly day: Texture;
  readonly night: Texture;
  readonly direction: Texture;
  readonly mirror: Texture;
}

/** Fetches rooms; the heavy work is done in a worker. */
export class RoomLoader {
  private readonly worker = new Worker(new URL('./roomWorker.ts', import.meta.url), {
    type: 'module',
  });
  private readonly waiting = new Map<number, (reply: RoomReply) => void>();
  private readonly base: string;
  private next = 0;

  constructor(base: string) {
    // A worker resolves addresses against its own script, so it gets the full one.
    this.base = new URL(base, document.baseURI).href;
    this.worker.onmessage = ({ data }: MessageEvent<RoomReply>) => {
      this.waiting.get(data.id)?.(data);
      this.waiting.delete(data.id);
    };
  }

  /** `folder`: the rooms, or the ships as they look from `outside`. */
  async load(room: string, folder: 'rooms' | 'outside' = 'rooms'): Promise<RoomFiles> {
    const file = `ship/${folder}/${room}`;
    const sheet = (name: string) => loadData(asset(this.base, `${file}_${name}.avif`));
    const [data, day, night, direction, mirror] = await Promise.all([
      this.merge(room, `${file}.bin`),
      sheet('a'),
      sheet('b'),
      sheet('d'),
      sheet('r'),
    ]);
    return { data, day, night, direction, mirror };
  }

  private merge(room: string, file: string): Promise<RoomData> {
    const id = this.next++;
    const request: RoomRequest = { id, base: this.base, file };
    return new Promise((resolve, reject) => {
      this.waiting.set(id, (reply) =>
        'data' in reply ? resolve(reply.data) : reject(new Error(`${room}: ${reply.error}`)),
      );
      this.worker.postMessage(request);
    });
  }
}

/** The light sheets as colours, ready for the shaders. */
interface Sheets {
  readonly day: Texture;
  readonly night: Texture;
  readonly mirror: Texture;
}

export class RoomView {
  readonly group = new Group();
  readonly materials: RawShaderMaterial[] = [];
  readonly head: RoomInfo;
  triangles = 0;
  /** The light in the air, for people. */
  readonly air: Air;
  /** The hands of its clocks. */
  clocks: Clocks | null = null;
  private readonly held: { dispose(): void }[] = [];
  private readonly mirrorSize: readonly [number, number];

  constructor(private readonly files: RoomFiles) {
    this.head = files.data.head;
    const { width, height } = files.mirror.image as ImageBitmap;
    this.mirrorSize = [width, height / 3];
    this.air = new Air(this.head.probes, files.data.air, this.head.box);
    this.group.name = this.head.id;
  }

  /** Hands the room to the graphics card, a step at a time; done when it has nothing more. */
  *prepare(
    renderer: WebGLRenderer,
    materials: ShipMaterials,
    refiner: LightRefiner,
    hands: RawShaderMaterial,
  ): Generator<void> {
    const { data, day, night, direction, mirror } = this.files;
    const keep = (sheet: WebGLRenderTarget) => {
      this.held.push(sheet);
      return sheet.texture;
    };
    const lit = keep(refiner.light(day));
    yield;
    const dim = keep(refiner.light(night));
    yield;
    const sheets: Sheets = { day: lit, night: dim, mirror: keep(refiner.mirror(mirror)) };
    this.held.push(direction);
    renderer.initTexture(direction);
    // The graphics card has its own copies now.
    for (const map of [day, night, direction, mirror]) (map.image as ImageBitmap).close();
    yield;
    for (const part of data.parts) {
      const material = materials.make(part.pass);
      this.dress(material, sheets);
      this.show(part, material);
    }
    const { clocks, box } = this.head;
    if (clocks) {
      this.clocks = new Clocks(clocks, this.air, box[2], hands);
      this.group.add(this.clocks.mesh);
    }
    this.group.updateMatrixWorld(true);
  }

  /** Points a material at this room's light and reflections. */
  private dress(material: RawShaderMaterial, { day, night, mirror }: Sheets): void {
    const { head, files } = this;
    const u = material.uniforms;
    u['uLightA']!.value = day;
    u['uLightB']!.value = night;
    u['uLightD']!.value = files.direction;
    u['uLightTop']!.value.set(...head.light.top);
    u['uLightSize']!.value.set(1 / head.light.size[0], 1 / head.light.size[1]);
    const [width, height] = this.mirrorSize;
    u['uRefl']!.value = mirror;
    u['uReflInfo']!.value.set(head.reflect.res, head.reflect.levels, 1 / width, 1 / height);
    u['uReflTop']!.value = head.reflect.top;
    u['uReflCount']!.value = head.reflect.at.length;
    if (head.dusk) u['uDusk']!.value.set(...head.dusk);
    this.place(material, 0);
  }

  private place(material: RawShaderMaterial, up: number): void {
    const u = material.uniforms;
    const at = u['uReflAt']!.value as Vector3[];
    this.head.reflect.at.forEach(([x, y, z], i) => at[i]?.set(x, y + up, z));
    const [x0, y0, z0, x1, y1, z1] = this.head.box;
    u['uBoxMin']!.value.set(x0, z0 + up, y0);
    u['uBoxMax']!.value.set(x1, z1 + up, y1);
  }

  private show(part: RoomPart, material: RawShaderMaterial): void {
    const mesh = new Mesh(geometryOf(part), material);
    mesh.position.set(...this.head.centre);
    mesh.scale.setScalar(this.head.scale);
    mesh.renderOrder = PASSES.indexOf(part.pass);
    mesh.matrixAutoUpdate = false;
    mesh.updateMatrix();
    this.group.add(mesh);
    this.materials.push(material);
    this.triangles += part.index.length / 3;
  }

  /** What people in the room need to mirror it (Person.light). */
  get mirror(): RawShaderMaterial['uniforms'] {
    return this.materials[0]!.uniforms;
  }

  /** Lets something else in the room (a door) mirror it as the room itself does. */
  mirrorInto(material: RawShaderMaterial): void {
    const from = this.materials[0]!.uniforms;
    for (const name of MIRROR) material.uniforms[name]!.value = from[name]!.value;
  }

  /** Moves the whole room up or down from where it was built: the lift's car. */
  raise(up: number): void {
    if (this.group.position.y === up) return;
    this.group.position.y = up;
    this.group.updateMatrixWorld(true);
    for (const material of this.materials) this.place(material, up);
  }

  /** Lets go of files that aren't wanted any more. */
  static discard({ day, night, direction, mirror }: RoomFiles): void {
    for (const map of [day, night, direction, mirror]) release(map);
  }

  dispose(): void {
    for (const child of this.group.children) if (child instanceof Mesh) child.geometry.dispose();
    for (const material of this.materials) material.dispose();
    for (const map of this.held) map.dispose();
  }
}

/** Frees a picture, on the graphics card and off it. */
function release(map: Texture): void {
  map.dispose();
  (map.image as ImageBitmap).close();
}

/** A drawing pass as three.js takes it. */
export function geometryOf(part: RoomPart): BufferGeometry {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(part.place, 4));
  geometry.setAttribute('aNormal', new BufferAttribute(part.normal, 4));
  geometry.setAttribute('aUv', new BufferAttribute(part.uv, 2));
  geometry.setAttribute('aLight', new BufferAttribute(part.light, 2));
  geometry.setAttribute('aTint', new BufferAttribute(part.tint, 4, true));
  geometry.setIndex(new BufferAttribute(part.index, 1));
  geometry.boundingSphere = new Sphere(new Vector3(), 32000);
  return geometry;
}
