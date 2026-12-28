/**
 * Machines that move by themselves: the railgun's loader and the picker that serves its racks. What
 * of them stands still is part of the room, and the room's file says where they are; the parts that
 * move travel with the doors (art/tools/moving.py) and are lit by the air round them, like the doors.
 */
import { Group, Mesh, Vector3, type RawShaderMaterial, type Vector4 } from 'three';
import { beats, loaderAt, Picker, type Beat, type PickerPlaces, type Stop } from '../ship/loader';
import type { PropLibrary } from './assets';
import { loosePart } from './merge';
import { geometryOf, type RoomView } from './room';
import type { ShipMaterials } from './shipMaterial';

/** Where a machine stands: its origin (x, height, y) and degrees it is turned from facing port. */
interface Standing {
  readonly at: readonly [number, number, number];
  readonly turn: number;
}

/** The railgun's loader, with its lengths (LOADER in art/props/loader.py). */
interface LoaderPlan extends Standing {
  readonly kind: 'loader';
  /** Height of the bore. */
  readonly bore: number;
  /** Along the bore from the face of the breech: the drum, and the base of the slug that lies ready. */
  readonly drum: number;
  readonly ready: number;
  /** How far beside the bore the drum's axle is, and how many slugs it holds. */
  readonly axle: number;
  readonly slots: number;
  /** How far the rammer pushes, and the breech rises. */
  readonly stroke: number;
  readonly lift: number;
}

interface PickerPlan extends Standing, PickerPlaces {
  readonly kind: 'picker';
  readonly shutter: Stop;
}

/** As the room's file lists them (`Room.machine` in art/kit/scene.py). */
export type MachinePlan = LoaderPlan | PickerPlan;

/** Something a machine is heard doing, and where. */
export interface MachineNoise {
  readonly beat: Beat;
  readonly room: string;
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

type Parts = Record<string, Mesh>;
interface Machine {
  readonly room: string;
  readonly group: Group;
  readonly material: RawShaderMaterial;
  /** Puts the parts where they are at a time, and says where along X the light on it counts. */
  readonly pose: (time: number) => number;
}

/** The breech block's middle when it is shut, and how far the rammer rests behind the slug. */
const SHUT = 0.085;
const CLEAR = 0.1;
/** A slug's length, how far the port's shutter rises, and heights the light is taken at. */
const LONG = 0.78;
const RISE = 0.3;
const [LOW, HIGH] = [0.6, 1.8];

export class MachineViews {
  readonly group = new Group();
  /** Seconds they have been running; on a still picture they stand as they do now. */
  private time = 3.7;
  private readonly machines = new Map<MachinePlan, Machine>();
  private readonly air = new Float32Array(24);

  constructor(
    private readonly library: PropLibrary,
    private readonly materials: ShipMaterials,
  ) {}

  /** Lets them run on, and tells what is heard of it. */
  run(dt: number): MachineNoise[] {
    const heard = beats(this.time, this.time + dt);
    this.time += dt;
    return heard.flatMap((beat) =>
      [...this.machines]
        .filter(([{ kind }]) => kind === 'loader')
        .map(([{ at }, { room }]) => ({ beat, room, x: at[0], y: at[2], z: at[1] + 1 })),
    );
  }

  /** Shows the machines of the rooms in sight as they stand now. */
  update(rooms: Iterable<RoomView>, lamps: readonly [number, number]): void {
    for (const { group } of this.machines.values()) group.visible = false;
    for (const room of rooms)
      for (const plan of room.head.machines ?? []) {
        let machine = this.machines.get(plan);
        if (!machine) {
          this.drop(room.head.id);
          this.machines.set(plan, (machine = this.make(room.head.id, plan)));
        }
        machine.group.visible = true;
        this.light(machine, room, machine.pose(this.time), plan, lamps);
      }
  }

  /** A room that was let go and loaded again brings its own lists. */
  private drop(room: string): void {
    for (const [plan, machine] of this.machines)
      if (machine.room === room && !machine.group.visible) {
        this.group.remove(machine.group);
        machine.material.dispose();
        this.machines.delete(plan);
      }
  }

  private make(room: string, plan: MachinePlan): Machine {
    const material = this.materials.makeMoving();
    (material.uniforms['uSpan']!.value as Vector4).set(plan.at[1] + LOW, plan.at[1] + HIGH, 99, 99);
    const group = new Group();
    group.position.set(...plan.at);
    group.rotation.y = (plan.turn * Math.PI) / 180;
    this.group.add(group);
    const parts: Parts = {};
    const add = (name: string, prop: string) => {
      const { part, scale } = loosePart(this.library, prop);
      const mesh = new Mesh(geometryOf(part), material);
      mesh.scale.setScalar(scale);
      group.add(mesh);
      parts[name] = mesh;
    };
    if (plan.kind === 'loader') {
      for (const name of ['drum', 'slug', 'ram', 'breech']) add(name, `loader_${name}`);
      return { room, group, material, pose: (time) => poseLoader(parts, plan, time) };
    }
    for (const name of ['mast', 'carriage', 'arm', 'grip']) add(name, `picker_${name}`);
    add('shutter', 'feed_shutter');
    add('slug', 'loader_slug');
    // It lies across the track, its nose to the picker.
    parts['slug']!.rotation.y = Math.PI / 2;
    const picker = new Picker(plan);
    return { room, group, material, pose: (time) => posePicker(parts, plan, picker, time) };
  }

  private light(
    { group, material }: Machine,
    room: RoomView,
    along: number,
    { at, turn }: MachinePlan,
    lamps: readonly [number, number],
  ): void {
    group.updateMatrixWorld(true);
    const u = material.uniforms;
    const way = (turn * Math.PI) / 180;
    const [x, y] = [at[0] + along * Math.cos(way), at[2] - along * Math.sin(way)];
    const floor = at[1] - room.head.box[2];
    this.air.fill(0);
    room.air.between(x, y, floor + LOW, lamps[0], lamps[1], this.air, 0);
    room.air.between(x, y, floor + HIGH, lamps[0], lamps[1], this.air, 12);
    lightMoving(u, this.air);
    room.mirrorInto(material);
  }
}

/** Hands the light of the air at two heights to the material of something that moves. */
export function lightMoving(u: RawShaderMaterial['uniforms'], air: Float32Array): void {
  const light = u['uAirLight']!.value as Vector3[];
  const way = u['uAirWay']!.value as Vector3[];
  for (const k of [0, 1]) {
    const a = air.subarray(k * 12, k * 12 + 12);
    light[k]!.set(a[0]!, a[1]!, a[2]!);
    const even = 2 * Math.max(1e-4, luminance(a, 0));
    way[k]!.set(luminance(a, 3) / even, luminance(a, 6) / even, luminance(a, 9) / even);
  }
}

const luminance = (a: Float32Array, k: number) =>
  a[k]! * 0.2126 + a[k + 1]! * 0.7152 + a[k + 2]! * 0.0722;

/** Prop space is X, Y to the back, Z up; here height comes second and the back is -Z. */
const put = (mesh: Mesh, x: number, y: number, z: number) => mesh.position.set(x, z, -y);

function poseLoader({ drum, slug, ram, breech }: Parts, plan: LoaderPlan, time: number): number {
  const { turn, breech: open, reach, ram: pushed } = loaderAt(time);
  const angle = (turn * 2 * Math.PI) / plan.slots;
  put(drum!, plan.drum, plan.axle, plan.bore);
  drum!.rotation.x = -angle;
  // The slug on the bore rides along when the drum turns, and goes where the rammer pushes it.
  const base = plan.ready - plan.stroke * pushed;
  put(
    slug!,
    base,
    plan.axle - plan.axle * Math.cos(angle),
    plan.bore + plan.axle * Math.sin(angle),
  );
  put(ram!, base + CLEAR * (1 - reach) + 0.002, 0, plan.bore);
  put(breech!, SHUT, 0, plan.bore + plan.lift * open);
  return plan.drum;
}

function posePicker(
  { mast, carriage, arm, grip, shutter, slug }: Parts,
  plan: PickerPlan,
  picker: Picker,
  time: number,
): number {
  const now = picker.at(time);
  put(mast!, now.x, 0, 0);
  put(carriage!, now.x, 0, now.up);
  put(arm!, now.x, now.arm, now.up);
  put(grip!, now.x, now.grip, now.up);
  const [x, y, z] = plan.shutter;
  put(shutter!, x, y, z + RISE * now.shutter);
  put(slug!, now.slug[0], now.slug[1] + LONG, now.slug[2]);
  return now.x;
}
