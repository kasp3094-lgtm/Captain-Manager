/**
 * One room of the ship, ready to draw: its walls, decks and furniture merged into a mesh per
 * drawing pass, with its baked light and reflections.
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
} from 'three';
import { Air, type ProbeHead } from './air';
import { loadData, type PassName, type PropInfo, type PropLibrary } from './assets';
import { Pack, STRIDE, type MeshRef } from './pack';
import type { Use } from './crew/acts';
import type { ShipMaterials } from './shipMaterial';

interface PlacedProp {
  readonly p: string;
  /** Rows of a 3 x 4 matrix. */
  readonly m: readonly number[];
  /** Where its light starts on the sheet. */
  readonly l: readonly [number, number];
  readonly c?: readonly [number, number, number];
  readonly tag?: string;
}

export interface RoomHead {
  readonly id: string;
  readonly name: string;
  readonly centre: readonly [number, number, number];
  readonly scale: number;
  readonly parts: Partial<Record<PassName, MeshRef>>;
  readonly props: readonly PlacedProp[];
  /** Props only this room has; the others are in the shared library. */
  readonly lib: Readonly<Record<string, PropInfo>>;
  readonly probes: ProbeHead;
  readonly light: {
    readonly size: readonly [number, number];
    readonly top: readonly [number, number];
  };
  readonly box: readonly [number, number, number, number, number, number];
  /** Where people can be: seats, desks, sinks, bunks (acts.ts says what they do there). */
  readonly uses: readonly Use[];
  /** Boxes nobody walks through, in plan space: x0 y0 z0 x1 y1 z1. */
  readonly solids: readonly (readonly [number, number, number, number, number, number])[];
  /** Where the floor is, if it isn't simply all of the room: x0 y0 x1 y1 height above the deck. */
  readonly floors: readonly (readonly [number, number, number, number, number])[];
  /** Slopes and stairs: x0 y0 x1 y1 from, to, and the axis they run along. */
  readonly ramps: readonly (readonly [number, number, number, number, number, number, 'x' | 'y'])[];
  /** How far the eye opens in this room, by day and by night (1 = an evenly lit room). */
  readonly exposure: readonly [number, number];
  readonly reflect: {
    readonly at: readonly (readonly [number, number, number])[];
    readonly file: string;
    readonly res: number;
    readonly levels: number;
    readonly top: number;
  };
}

/** Corners and triangles being collected for one mesh. */
class Batch {
  readonly corners: Uint8Array;
  readonly index: Uint32Array;
  private nv = 0;
  private ni = 0;

  constructor(vertices: number, indices: number) {
    this.corners = new Uint8Array(vertices * STRIDE);
    this.index = new Uint32Array(indices);
  }

  /** Copies a mesh in as it is. */
  add(corners: Uint8Array, index: Uint32Array): void {
    this.corners.set(corners, this.nv * STRIDE);
    this.link(index, corners.length / STRIDE);
  }

  private link(index: Uint32Array, count: number): void {
    for (let k = 0; k < index.length; k++) this.index[this.ni + k] = index[k]! + this.nv;
    this.ni += index.length;
    this.nv += count;
  }

  /** Copies a prop in, moved to its place in the room. */
  place(
    corners: Uint8Array,
    index: Uint32Array,
    scale: number,
    prop: PlacedProp,
    head: RoomHead,
  ): void {
    const count = corners.length / STRIDE;
    const at = this.nv * STRIDE;
    this.corners.set(corners, at);
    const from = new DataView(corners.buffer, corners.byteOffset, corners.byteLength);
    const to = new DataView(this.corners.buffer, at);
    const [a, b, c, tx, d, e, f, ty, g, h, i, tz] = prop.m as [
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
    ];
    const k = scale / head.scale;
    const [cx, cy, cz] = head.centre;
    const ox = (tx - cx) / head.scale;
    const oy = (ty - cy) / head.scale;
    const oz = (tz - cz) / head.scale;
    const size = Math.hypot(a, d, g);
    for (let n = 0, o = 0; n < count; n++, o += STRIDE) {
      const x = from.getInt16(o, true);
      const y = from.getInt16(o + 2, true);
      const z = from.getInt16(o + 4, true);
      to.setInt16(o, Math.round((a * x + b * y + c * z) * k + ox), true);
      to.setInt16(o + 2, Math.round((d * x + e * y + f * z) * k + oy), true);
      to.setInt16(o + 4, Math.round((g * x + h * y + i * z) * k + oz), true);
      let u = from.getInt8(o + 8) / 127;
      let v = from.getInt8(o + 9) / 127;
      let w = 1 - Math.abs(u) - Math.abs(v);
      if (w < 0) {
        const u0 = u;
        u = (1 - Math.abs(v)) * (u0 >= 0 ? 1 : -1);
        v = (1 - Math.abs(u0)) * (v >= 0 ? 1 : -1);
      }
      const nx = (a * u + b * v + c * w) / size;
      const ny = (d * u + e * v + f * w) / size;
      const nz = (g * u + h * v + i * w) / size;
      const s = 1 / (Math.abs(nx) + Math.abs(ny) + Math.abs(nz) || 1);
      u = nx * s;
      v = ny * s;
      w = nz * s;
      if (w < 0) {
        const u0 = u;
        u = (1 - Math.abs(v)) * (u0 >= 0 ? 1 : -1);
        v = (1 - Math.abs(u0)) * (v >= 0 ? 1 : -1);
      }
      to.setInt8(o + 8, Math.round(u * 127));
      to.setInt8(o + 9, Math.round(v * 127));
      to.setUint16(o + 16, from.getUint16(o + 16, true) + prop.l[0] * 16, true);
      to.setUint16(o + 18, from.getUint16(o + 18, true) + prop.l[1] * 16, true);
      if (prop.c) {
        for (let q = 0; q < 3; q++)
          to.setUint8(o + 20 + q, (from.getUint8(o + 20 + q) * prop.c[q]!) / 255);
      }
    }
    this.link(index, count);
  }

  /** The finished mesh, its corners split into the streams the shader reads. */
  geometry(): BufferGeometry {
    const n = this.nv;
    const words = new Int16Array(this.corners.buffer, 0, (n * STRIDE) / 2);
    const place = new Int16Array(n * 4);
    const normal = new Int8Array(n * 4);
    const uv = new Int16Array(n * 2);
    const light = new Uint16Array(n * 2);
    const tint = new Uint8Array(n * 4);
    for (let k = 0; k < n; k++) {
      const w = (k * STRIDE) / 2;
      const b = k * STRIDE;
      place[k * 4] = words[w]!;
      place[k * 4 + 1] = words[w + 1]!;
      place[k * 4 + 2] = words[w + 2]!;
      place[k * 4 + 3] = words[w + 3]!;
      for (let q = 0; q < 4; q++) {
        normal[k * 4 + q] = this.corners[b + 8 + q]!;
        tint[k * 4 + q] = this.corners[b + 20 + q]!;
      }
      uv[k * 2] = words[w + 6]!;
      uv[k * 2 + 1] = words[w + 7]!;
      light[k * 2] = words[w + 8]!;
      light[k * 2 + 1] = words[w + 9]!;
    }
    const out = new BufferGeometry();
    out.setAttribute('position', new BufferAttribute(place, 4));
    out.setAttribute('aNormal', new BufferAttribute(normal, 4));
    out.setAttribute('aUv', new BufferAttribute(uv, 2));
    out.setAttribute('aLight', new BufferAttribute(light, 2));
    out.setAttribute('aTint', new BufferAttribute(tint, 4, true));
    out.setIndex(new BufferAttribute(n < 65536 ? Uint16Array.from(this.index) : this.index, 1));
    return out;
  }
}

/** The passes in the order they are drawn. */
const PASSES: readonly PassName[] = ['solid', 'grating', 'decal', 'screen', 'glass'];

export class RoomView {
  readonly group = new Group();
  readonly materials: RawShaderMaterial[] = [];
  triangles = 0;
  /** The light in the air, for people. */
  readonly air: Air;

  private constructor(
    readonly head: RoomHead,
    pack: Pack<RoomHead>,
    private readonly maps: readonly Texture[],
  ) {
    this.air = new Air(pack, head.box);
  }

  static async load(
    base: string,
    id: string,
    props: PropLibrary,
    materials: ShipMaterials,
  ): Promise<RoomView> {
    const folder = `${base}assets/ship/rooms/`;
    const [pack, day, night, direction, mirror] = await Promise.all([
      Pack.load<RoomHead>(`${folder}${id}.bin`),
      loadData(`${folder}${id}_a.webp`),
      loadData(`${folder}${id}_b.webp`),
      loadData(`${folder}${id}_d.webp`),
      loadData(`${folder}${id}_r.webp`),
    ]);
    const head = pack.head;
    const room = new RoomView(head, pack, [day, night, direction, mirror]);
    const library = new Map<MeshRef, { corners: Uint8Array; index: Uint32Array }>();
    const find = (name: string) => head.lib[name] ?? props.head.props[name];
    const take = (name: string, ref: MeshRef) => {
      let mesh = library.get(ref);
      if (!mesh) library.set(ref, (mesh = (name in head.lib ? pack : props).mesh(ref)));
      return mesh;
    };
    for (const pass of PASSES) {
      const own = head.parts[pass];
      const here = head.props.filter((placed) => find(placed.p)?.parts[pass]);
      if (!own && here.length === 0) continue;
      let nv = own?.nv ?? 0;
      let ni = own?.ni ?? 0;
      for (const placed of here) {
        const ref = find(placed.p)!.parts[pass]!;
        nv += ref.nv;
        ni += ref.ni;
      }
      const batch = new Batch(nv, ni);
      if (own) {
        const { corners, index } = pack.mesh(own);
        batch.add(corners, index);
      }
      for (const placed of here) {
        const info = find(placed.p)!;
        const { corners, index } = take(placed.p, info.parts[pass]!);
        batch.place(corners, index, info.scale, placed, head);
      }
      const material = materials.make(pass);
      const u = material.uniforms;
      u['uLightA']!.value = day;
      u['uLightB']!.value = night;
      u['uLightD']!.value = direction;
      u['uLightTop']!.value.set(...head.light.top);
      u['uLightSize']!.value.set(1 / head.light.size[0], 1 / head.light.size[1]);
      const image = mirror.image as ImageBitmap;
      u['uRefl']!.value = mirror;
      u['uReflInfo']!.value.set(
        head.reflect.res,
        head.reflect.levels,
        1 / image.width,
        1 / image.height,
      );
      u['uReflTop']!.value = head.reflect.top;
      u['uReflCount']!.value = head.reflect.at.length;
      head.reflect.at.forEach((p, i) => (u['uReflAt']!.value as Vector3[])[i]?.set(...p));
      const [x0, y0, z0, x1, y1, z1] = head.box;
      u['uBoxMin']!.value.set(x0, z0, y0);
      u['uBoxMax']!.value.set(x1, z1, y1);
      const mesh = new Mesh(batch.geometry(), material);
      mesh.geometry.boundingSphere = new Sphere(new Vector3(), 32000);
      mesh.position.set(...head.centre);
      mesh.scale.setScalar(head.scale);
      mesh.renderOrder = PASSES.indexOf(pass);
      mesh.matrixAutoUpdate = false;
      mesh.updateMatrix();
      room.group.add(mesh);
      room.materials.push(material);
      room.triangles += ni / 3;
    }
    room.group.updateMatrixWorld(true);
    return room;
  }

  dispose(): void {
    for (const child of this.group.children) if (child instanceof Mesh) child.geometry.dispose();
    for (const material of this.materials) material.dispose();
    for (const map of this.maps) map.dispose();
  }
}
