/**
 * The ship's hatches as they are drawn: one steel leaf with a wheel that turns before it slides into
 * the wall, lit by the air of the room the captain sees it from. The lift has a pair of plain leaves
 * on every landing and one on its car.
 */
import {
  Group,
  Mesh,
  Vector3,
  type BufferGeometry,
  type RawShaderMaterial,
  type Vector4,
} from 'three';
import type { Eye, Frame } from '../ship/sight';
import type { Gate, ShipMap } from '../ship/map';
import type { PropLibrary } from './assets';
import { loosePart } from './merge';
import { geometryOf, type RoomView } from './room';
import type { ShipMaterials } from './shipMaterial';

/** How far leaves reach from X = 0, and how high, as art/props/doors.py makes them. */
const LEAF = { width: 0.57, height: 2.1 };
/** How far a hatch slides, and each of the lift's leaves. */
const HATCH = 1.125;
const SLIDE = 0.552;
/** The height of a hatch's wheel, and how far it turns: two thirds of the way round. */
const HUB = 1.06;
const TURN = (4 / 3) * Math.PI;
/** Heights above the floor at which the light on a door is taken. */
const LOW = 0.5;
const HIGH = 1.7;

/** What doors are painted, and the stripe across them. */
export interface DoorPaint {
  readonly paint: string;
  readonly accent: string;
}

interface Door {
  readonly group: Group;
  /** What slides, and how far along X when the door is open. */
  readonly leaves: readonly { readonly mesh: Mesh; readonly way: number }[];
  readonly wheel: Mesh | null;
  readonly material: RawShaderMaterial;
}

/** How the ways stand at the moment. */
export interface Ways {
  /** How far a door, arch or lift door is open: 0 to 1. */
  share(gate: Gate): number;
  /** How far a hatch's wheel is turned: 0 locked, 1 free. */
  wheel(gate: Gate): number;
  /** Where the lift's car is, and how far its own doors are open. */
  readonly car: { readonly z: number; readonly open: number };
}

/** How far a door is open and its wheel turned, each from 0 to 1. */
interface Stand {
  readonly open: number;
  readonly wheel: number;
}

export class DoorViews {
  readonly group = new Group();
  private readonly doors = new Map<string, Door>();
  private readonly parts;
  private readonly air = new Float32Array(24);

  constructor(
    parts: PropLibrary,
    private readonly materials: ShipMaterials,
    private readonly map: ShipMap,
    /** By deck; the lift's car has its own, under `lift`. */
    private readonly paints: ReadonlyMap<string, DoorPaint>,
  ) {
    const load = (name: string) => {
      const { part, scale } = loosePart(parts, name);
      return { geometry: geometryOf(part), scale };
    };
    this.parts = { hatch: load('hatch'), wheel: load('hatch_wheel'), leaf: load('door_leaf') };
  }

  /**
   * Shows the doors of the places in sight, each as it stands.
   */
  update(
    seen: ReadonlyMap<string, Frame>,
    eye: Eye,
    room: (place: string) => RoomView | null,
    { share, wheel, car }: Ways,
    lamps: readonly [number, number],
  ): void {
    for (const door of this.doors.values()) door.group.visible = false;
    const done = new Set<Gate>();
    for (const id of seen.keys()) {
      for (const gate of this.map.place(id).gates) {
        if (done.has(gate) || (gate.kind !== 'door' && gate.kind !== 'lift')) continue;
        done.add(gate);
        const past = (eye.x - gate.x) * gate.nx + (eye.y - gate.y) * gate.ny > 0;
        // Seen from the place on the eye's side, unless only the other one shows.
        const near = past ? gate.b : gate.a;
        const side = seen.has(near) ? near : past ? gate.a : gate.b;
        const from = room(side);
        if (!from) continue;
        const stand = { open: share(gate), wheel: wheel(gate) };
        if (gate.kind === 'door') {
          this.show(gate.id, `${gate.deck}`, gate, 0, gate.z, stand, from, lamps);
        } else {
          this.show(gate.id, `${gate.deck}`, gate, 0.036, gate.z, stand, from, lamps);
          if (seen.has(gate.a) && Math.abs(car.z - gate.z) < this.map.storey / 2) {
            const own = { open: car.open, wheel: 0 };
            this.show(`${gate.a}:car`, 'lift', gate, -0.036, car.z, own, from, lamps);
          }
        }
      }
    }
  }

  private show(
    id: string,
    paint: string,
    gate: Gate,
    along: number,
    z: number,
    stand: Stand,
    from: RoomView,
    lamps: readonly [number, number],
  ): void {
    if (stand.open > 0.998) return;
    let door = this.doors.get(id);
    if (!door) this.doors.set(id, (door = this.make(gate, this.paints.get(paint))));
    const { group, leaves, wheel, material } = door;
    group.visible = true;
    // In a passage's wall the leaves hang half a wall in; between two rooms, on the line itself.
    const deep = this.inset(gate) + along;
    group.position.set(gate.x + gate.nx * deep, z, gate.y + gate.ny * deep);
    for (const { mesh, way } of leaves) mesh.position.x = stand.open * way;
    if (wheel) {
      wheel.position.x = leaves[0]!.mesh.position.x;
      wheel.rotation.z = stand.wheel * TURN;
    }
    group.updateMatrixWorld(true);
    const u = material.uniforms;
    this.air.fill(0);
    const [, , floor] = from.head.box;
    // The light half a step in front of the door, on the side it is seen from.
    const side = from.head.id === gate.a ? -1 : 1;
    const x = gate.x + gate.nx * 0.45 * side;
    const y = gate.y + gate.ny * 0.45 * side;
    const height = Math.max(0, gate.z - floor);
    from.air.between(x, y, height + LOW, lamps[0], lamps[1], this.air, 0);
    from.air.between(x, y, height + HIGH, lamps[0], lamps[1], this.air, 12);
    const light = u['uAirLight']!.value as Vector3[];
    const way = u['uAirWay']!.value as Vector3[];
    for (const k of [0, 1]) {
      const a = this.air.subarray(k * 12, k * 12 + 12);
      light[k]!.set(a[0]!, a[1]!, a[2]!);
      const even = 2 * Math.max(1e-4, luminance(a, 0));
      way[k]!.set(luminance(a, 3) / even, luminance(a, 6) / even, luminance(a, 9) / even);
    }
    (u['uSpan']!.value as Vector4).set(z + LOW, z + HIGH, LEAF.width, LEAF.height);
    from.mirrorInto(material);
  }

  /** Doors in a passage's wall sit past the passage's edge, in the thickness of the wall. */
  private inset(gate: Gate): number {
    const passage = (id: string) => this.map.places.get(id)?.kind === 'passage';
    if (gate.ny === 0 || !(passage(gate.a) || passage(gate.b))) return 0;
    return passage(gate.b) ? -0.07 : 0.07;
  }

  private make(gate: Gate, paint: DoorPaint | undefined): Door {
    const material = this.materials.makeMoving();
    if (paint) {
      colour(material.uniforms['uPaint']!.value as Vector3, paint.paint);
      colour(material.uniforms['uAccent']!.value as Vector3, paint.accent);
    }
    const group = new Group();
    // A leaf is modelled across the way through: X along the wall.
    group.rotation.y = gate.nx !== 0 ? Math.PI / 2 : 0;
    const add = ({ geometry, scale }: { geometry: BufferGeometry; scale: number }) => {
      const mesh = new Mesh(geometry, material);
      mesh.scale.setScalar(scale);
      group.add(mesh);
      return mesh;
    };
    this.group.add(group);
    if (gate.slide !== 0) {
      const leaf = add(this.parts.hatch);
      const wheel = add(this.parts.wheel);
      wheel.position.y = HUB;
      // On the plan the leaf slides along (-ny, nx) or against it; X here points one way or the other.
      const way = -(gate.nx + gate.ny) * gate.slide * HATCH;
      return { group, leaves: [{ mesh: leaf, way }], wheel, material };
    }
    const [one, two] = [add(this.parts.leaf), add(this.parts.leaf)];
    two.rotation.y = Math.PI;
    const leaves = [
      { mesh: one, way: SLIDE },
      { mesh: two, way: -SLIDE },
    ];
    return { group, leaves, wheel: null, material };
  }
}

const luminance = (a: Float32Array, k: number) =>
  a[k]! * 0.2126 + a[k + 1]! * 0.7152 + a[k + 2]! * 0.0722;

function colour(into: Vector3, hex: string): void {
  const n = parseInt(hex.slice(1), 16);
  into.set(
    (((n >> 16) & 255) / 255) ** 2.2,
    (((n >> 8) & 255) / 255) ** 2.2,
    ((n & 255) / 255) ** 2.2,
  );
}
