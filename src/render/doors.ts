/**
 * The door leaves as they are drawn: two to a door, sliding apart, lit by the air of the room the
 * captain sees them from. The lift has a pair on every landing and one on its car.
 */
import { Group, Mesh, Vector3, type RawShaderMaterial, type Vector4 } from 'three';
import type { Eye, Frame } from '../ship/sight';
import type { Gate, ShipMap } from '../ship/map';
import type { PropLibrary } from './assets';
import { loosePart } from './merge';
import { geometryOf, type RoomView } from './room';
import type { ShipMaterials } from './shipMaterial';

/** The leaf's size, as art/props/doors.py makes it. */
const LEAF = { width: 0.57, height: 2.1 };
/** How far each leaf slides. */
const SLIDE = 0.552;
/** Heights above the floor at which the light on a door is taken. */
const LOW = 0.5;
const HIGH = 1.7;

/** What doors are painted, and the stripe across them. */
export interface DoorPaint {
  readonly paint: string;
  readonly accent: string;
}

interface Pair {
  readonly group: Group;
  readonly leaves: readonly [Mesh, Mesh];
  readonly material: RawShaderMaterial;
}

export class DoorViews {
  readonly group = new Group();
  private readonly pairs = new Map<string, Pair>();
  private readonly geometry;
  private readonly scale: number;
  private readonly air = new Float32Array(24);

  constructor(
    parts: PropLibrary,
    private readonly materials: ShipMaterials,
    private readonly map: ShipMap,
    /** By deck; the lift's car has its own, under `lift`. */
    private readonly paints: ReadonlyMap<string, DoorPaint>,
  ) {
    const { part, scale } = loosePart(parts, 'door_leaf');
    this.geometry = geometryOf(part);
    this.scale = scale;
  }

  /**
   * Shows the doors of the places in sight. `share` says how far each is open; `car` is where
   * the lift's car is, and how far its own doors are open.
   */
  update(
    seen: ReadonlyMap<string, Frame>,
    eye: Eye,
    room: (place: string) => RoomView | null,
    share: (gate: Gate) => number,
    car: { readonly z: number; readonly open: number },
    lamps: readonly [number, number],
  ): void {
    for (const pair of this.pairs.values()) pair.group.visible = false;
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
        if (gate.kind === 'door') {
          this.show(gate.id, `${gate.deck}`, gate, 0, gate.z, share(gate), from, lamps);
        } else {
          this.show(gate.id, `${gate.deck}`, gate, 0.036, gate.z, share(gate), from, lamps);
          if (seen.has(gate.a) && Math.abs(car.z - gate.z) < this.map.storey / 2)
            this.show(`${gate.a}:car`, 'lift', gate, -0.036, car.z, car.open, from, lamps);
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
    open: number,
    from: RoomView,
    lamps: readonly [number, number],
  ): void {
    if (open > 0.995) return;
    let pair = this.pairs.get(id);
    if (!pair) this.pairs.set(id, (pair = this.make(gate, this.paints.get(paint))));
    const { group, leaves, material } = pair;
    group.visible = true;
    // In a passage's wall the leaves hang half a wall in; between two rooms, on the line itself.
    const deep = this.inset(gate) + along;
    group.position.set(gate.x + gate.nx * deep, z, gate.y + gate.ny * deep);
    leaves[0].position.x = open * SLIDE;
    leaves[1].position.x = -open * SLIDE;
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

  private make(gate: Gate, paint: DoorPaint | undefined): Pair {
    const material = this.materials.makeMoving();
    if (paint) {
      colour(material.uniforms['uPaint']!.value as Vector3, paint.paint);
      colour(material.uniforms['uAccent']!.value as Vector3, paint.accent);
    }
    const leaf = () => {
      const mesh = new Mesh(this.geometry, material);
      mesh.scale.setScalar(this.scale);
      return mesh;
    };
    const leaves = [leaf(), leaf()] as const;
    leaves[1].rotation.y = Math.PI;
    const group = new Group();
    group.add(...leaves);
    // The leaf is modelled across the way through: X along the wall.
    group.rotation.y = gate.nx !== 0 ? Math.PI / 2 : 0;
    this.group.add(group);
    return { group, leaves, material };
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
