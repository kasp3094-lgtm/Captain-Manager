/**
 * The whole ship as it is drawn. Rooms near the captain are loaded ahead of time and those far
 * away let go again; each frame only the places that show through open doors, arches and windows
 * are drawn. Also keeps the picture's exposure right for the room the captain is in.
 */
import {
  Group,
  Matrix4,
  OrthographicCamera,
  Scene,
  WebGLRenderTarget,
  type PerspectiveCamera,
  type RawShaderMaterial,
  type WebGLRenderer,
} from 'three';
import type { Gate, Place, ShipMap } from '../ship/map';
import { byNearness, inSight, type Eye, type Frame } from '../ship/sight';
import type { PropLibrary } from './assets';
import { handMaterial } from './clocks';
import { DoorViews, type DoorPaint, type Ways } from './doors';
import { MachineViews } from './machines';
import { LightRefiner } from './refine';
import { Outside } from './outside';
import { RoomLoader, RoomView } from './room';
import { shipMaterials, type ShipMaterials, type ShipTextures } from './shipMaterial';
import { Sky } from './sky';

export interface ShipQuality {
  /** How much of the ship is kept ready: light texels, in millions. */
  readonly keep: number;
  /** Smooths the light sheets: no faint steps on plain walls. */
  readonly refine: boolean;
  readonly soft: boolean;
}

interface Slot {
  readonly id: string;
  readonly texels: number;
  room: RoomView | null;
  /** What is left to hand to the graphics card. */
  steps: Generator<void> | null;
  /** Failed to load: when to try again. */
  again: number;
}

/** Rooms being fetched at the same time. */
const AT_ONCE = 3;
/** As much as this is kept ready, whatever the quality, while places are wanted ahead of time. */
const AHEAD = 13.5;
/** Overall brightness of the picture. */
const EXPOSURE = 1.9;
/** Milliseconds a frame may spend on handing over rooms. */
const SHARE = 3;
/** Any will do for a picture nobody sees. */
const CAMERA = new OrthographicCamera();

export class ShipView {
  readonly scene = new Scene();
  readonly sky: Sky;
  readonly materials: ShipMaterials;
  readonly doors: DoorViews;
  /** What moves in the rooms by itself. */
  readonly machines: MachineViews;
  /** What shows, and which part of the picture it takes up. */
  seen: ReadonlyMap<string, Frame> = new Map();
  /** For the finished picture (post.ts). */
  exposure = EXPOSURE;
  /** How much of the day and night lamps are on. */
  readonly lamps: [number, number] = [1, 0];
  /** The time of day for the clocks on the walls, minutes. */
  minute = 0;
  /** Places to keep ready before any others, the most urgent first: where the film goes next. */
  also: readonly string[] = [];

  private readonly slots = new Map<string, Slot>();
  private readonly loader: RoomLoader;
  private readonly refiner: LightRefiner;
  private readonly hands: RawShaderMaterial;
  private readonly rooms = new Group();
  private readonly warm = new WebGLRenderTarget(4, 4);
  private wanted: readonly string[] = [];
  private look = 0;
  private adapted = 0;
  private fetching = 0;
  private readonly matrix = new Matrix4();
  private space: Outside | null = null;

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly map: ShipMap,
    base: string,
    private readonly textures: ShipTextures,
    moving: PropLibrary,
    paints: ReadonlyMap<string, DoorPaint>,
    public quality: ShipQuality,
  ) {
    this.loader = new RoomLoader(base);
    this.materials = shipMaterials(textures, { soft: quality.soft });
    this.refiner = new LightRefiner(renderer, quality.refine);
    this.hands = handMaterial(this.materials.shared.uLamps);
    this.sky = new Sky(textures.noise);
    this.doors = new DoorViews(moving, this.materials, map, paints);
    this.machines = new MachineViews(moving, this.materials);
    this.scene.add(this.sky.mesh, this.rooms, this.doors.group, this.machines.group);
  }

  /** Our ship and others as they look from outside; made when first asked for. */
  get outside(): Outside {
    const { renderer, loader, materials, refiner, hands, textures } = this;
    this.space ??= new Outside(renderer, loader, materials, refiner, hands, textures.noise);
    return this.space;
  }

  /** A place's room if it is loaded and ready to draw. */
  room(id: string): RoomView | null {
    const slot = this.slots.get(id);
    return slot && !slot.steps ? slot.room : null;
  }

  ready(id: string): boolean {
    return this.room(id) !== null;
  }

  /**
   * How many of the places within reach on foot (metres) are ready, for the loading screen: of
   * those that fit in what we keep, and one that can't be had doesn't hold up the rest.
   */
  progress(from: Place, eye: Eye, reach: number): number {
    const near = new Map(byNearness(this.map, from, eye));
    const wanted = this.choose(from, eye).filter((id) => near.get(id)! <= reach);
    const done = wanted.filter((id) => this.ready(id) || this.slots.get(id)?.again);
    return done.length / Math.max(1, wanted.length);
  }

  /**
   * Once a frame: loads and lets go of rooms, and works out what shows. `hurry` hands rooms over
   * as fast as it can, for the loading screen.
   */
  update(
    from: Place,
    eye: Eye,
    camera: PerspectiveCamera,
    ways: Ways,
    dt: number,
    hurry = false,
  ): void {
    this.stream(from, eye, dt, hurry);
    this.matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    const share = (gate: Gate) => (this.passes(gate) ? ways.share(gate) : 0);
    this.seen = inSight(this.map, from, eye, this.matrix.elements, share);
    const shown: RoomView[] = [];
    for (const { id, room } of this.slots.values()) {
      if (!room) continue;
      room.group.visible = this.seen.has(id) && this.ready(id);
      if (room.group.visible) {
        room.clocks?.show(this.minute);
        shown.push(room);
      }
      if (this.map.place(id).kind === 'lift') room.raise(ways.car.z - room.head.box[2]);
    }
    this.materials.shared.uLamps.value.set(...this.lamps);
    const doors = { share, wheel: (gate: Gate) => ways.wheel(gate), car: ways.car };
    this.doors.update(this.seen, eye, (id) => this.room(id), doors, this.lamps);
    this.machines.update(shown, this.lamps);
    this.adapt(from, dt);
  }

  /** Nothing shows through a door while the room beyond isn't there yet. */
  private passes(gate: Gate): boolean {
    return this.ready(gate.a) && this.ready(gate.b);
  }

  /** The eye gets used to a brighter or darker room within half a second or so. */
  private adapt(from: Place, dt: number): void {
    const [day, night] = from.plan.exposure;
    const share = this.lamps[1] / Math.max(1e-3, this.lamps[0] + this.lamps[1]);
    const goal = Math.log(day + (night - day) * share);
    this.adapted = this.adapted === 0 ? goal : this.adapted;
    this.adapted += (goal - this.adapted) * (1 - Math.exp(-dt * 3.2));
    this.exposure = EXPOSURE * Math.exp(this.adapted);
    this.sky.shown = 1 / Math.exp(this.adapted);
  }

  /** Straight to the brightness of a place, when the captain hasn't walked there. */
  settle(): void {
    this.adapted = 0;
  }

  private stream(from: Place, eye: Eye, dt: number, hurry: boolean): void {
    this.look -= dt;
    if (this.look <= 0 || !this.wanted.includes(from.id)) {
      this.look = 0.25;
      this.wanted = this.choose(from, eye);
      for (const id of [...this.slots.keys()])
        if (!this.wanted.includes(id)) {
          this.drop(id);
          if (!hurry) break; // one at a time: letting go takes a moment too
        }
    }
    for (const id of this.wanted) {
      if (this.fetching >= AT_ONCE) break;
      const slot = this.slots.get(id);
      if (!slot || (slot.again > 0 && slot.again < performance.now())) this.fetch(id);
    }
    // The nearest first, a little each frame.
    const start = performance.now();
    for (const id of this.wanted) {
      const slot = this.slots.get(id);
      while (slot?.steps) {
        if (slot.steps.next().done) {
          slot.steps = null;
          this.rooms.add(slot.room!.group);
        }
        if (!hurry && performance.now() - start > SHARE) return;
      }
    }
  }

  /** Where the captain is, `also`, and the nearest places, as many as fit in what we keep. */
  private choose(from: Place, eye: Eye): string[] {
    let left = Math.max(this.quality.keep, this.also.length > 0 ? AHEAD : 0) * 1e6;
    const out: string[] = [];
    const near = Array.from(byNearness(this.map, from, eye), ([id]) => id);
    for (const id of new Set([from.id, ...this.also, ...near])) {
      left -= this.map.place(id).plan.texels;
      if (left < 0 && out.length > 3) break;
      out.push(id);
    }
    return out;
  }

  private fetch(id: string): void {
    const slot: Slot = {
      id,
      texels: this.map.place(id).plan.texels,
      room: null,
      steps: null,
      again: 0,
    };
    this.slots.set(id, slot);
    this.fetching++;
    this.loader
      .load(id)
      .then((files) => {
        if (this.slots.get(id) !== slot) {
          RoomView.discard(files);
          return;
        }
        slot.room = new RoomView(files);
        slot.steps = this.prepare(slot.room);
      })
      .catch((error: unknown) => {
        console.warn(error);
        slot.again = performance.now() + 4000;
      })
      .finally(() => this.fetching--);
  }

  /** Everything a room needs before it can be drawn without a hitch. */
  private *prepare(room: RoomView): Generator<void> {
    yield* room.prepare(this.renderer, this.materials, this.refiner, this.hands);
    // Drawn once, small and out of sight, so the graphics card has it all.
    const before = this.renderer.getRenderTarget();
    for (const mesh of [...room.group.children]) {
      this.renderer.setRenderTarget(this.warm);
      this.renderer.render(mesh, CAMERA);
      this.renderer.setRenderTarget(before);
      yield;
    }
  }

  private drop(id: string): void {
    const slot = this.slots.get(id)!;
    this.slots.delete(id);
    if (!slot.room) return;
    this.rooms.remove(slot.room.group);
    slot.room.dispose();
  }
}
