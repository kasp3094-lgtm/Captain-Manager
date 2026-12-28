/**
 * The ship with the captain in it: what is there to walk through, its doors and lift, the camera
 * and the finished picture. Runs every frame whatever the game is doing; knows nothing of crew,
 * story or interface.
 */
import {
  LinearSRGBColorSpace,
  NoToneMapping,
  PerspectiveCamera,
  WebGLRenderer,
  type Vector2,
} from 'three';
import type { PlayerTuning } from '../content/balance';
import type { Ship } from '../content/ship';
import { loadProps, loadTextures, type PropLibrary } from '../render/assets';
import { Displays } from '../render/displays/displays';
import { asset, fetchJson, patiently } from '../render/files';
import { GLINT, Post } from '../render/post';
import type { ShipTextures } from '../render/shipMaterial';
import type { MachineNoise } from '../render/machines';
import { ShipView } from '../render/ship';
import { Doors } from '../ship/doors';
import { Ground, type Round } from '../ship/ground';
import { Lift } from '../ship/lift';
import { ShipMap, type Gate, type ShipPlan } from '../ship/map';
import { Captain } from './captain';
import type { Input } from './input';
import type { Quality } from './quality';

/** Things that make a noise. */
export interface Noises {
  door?(gate: Gate, opening: boolean): void;
  step?(hurry: boolean): void;
  lift?(moving: boolean): void;
  machine?(noise: MachineNoise): void;
}

/** The files every room needs. */
export interface WorldFiles {
  readonly plan: ShipPlan;
  readonly textures: ShipTextures;
  readonly moving: PropLibrary;
}

export function makeRenderer(canvas: HTMLCanvasElement): WebGLRenderer {
  const renderer = new WebGLRenderer({
    canvas,
    antialias: false,
    powerPreference: 'high-performance',
  });
  renderer.toneMapping = NoToneMapping;
  renderer.outputColorSpace = LinearSRGBColorSpace;
  return renderer;
}

export async function loadWorld(renderer: WebGLRenderer, base: string): Promise<WorldFiles> {
  const [plan, textures, moving] = await Promise.all([
    patiently(() => fetchJson<ShipPlan>(asset(base, 'ship/plan.json'))),
    loadTextures(renderer, base),
    loadProps(base, 'moving'),
  ]);
  return { plan, textures, moving };
}

export class World {
  readonly map: ShipMap;
  readonly view: ShipView;
  /** What the big displays on the bridge show. */
  readonly displays: Displays;
  readonly captain: Captain;
  readonly doors: Doors;
  readonly lift: Lift | null;
  readonly ground: Ground;
  readonly camera: PerspectiveCamera;
  post: Post;
  /** Set by the player: 1 is as intended. */
  brightness = 1;
  /** The captain isn't really there: doors don't open for them. The film's camera goes its own way. */
  ghost = false;
  /** How much wider than the room asks the eye opens: other than 1 behind the title and in the film. */
  open = 1;
  noises: Noises = {};
  /** Round things in the captain's way: the people near them. */
  others: readonly Round[] = [];

  constructor(
    readonly renderer: WebGLRenderer,
    files: WorldFiles,
    ship: Ship,
    tuning: PlayerTuning,
    base: string,
    quality: Quality,
  ) {
    const map = new ShipMap(ship, files.plan);
    this.map = map;
    this.doors = new Doors(
      map,
      (gate) => this.view.ready(gate.a) && this.view.ready(gate.b),
      (gate, opening) => this.noises.door?.(gate, opening),
    );
    const car = [...map.places.values()].find((place) => place.kind === 'lift');
    this.lift = car
      ? new Lift(map, car.id, {
          slide: (opening) => {
            const gate = map.gates.find(
              (one) => one.kind === 'lift' && one.deck === this.lift!.deck,
            );
            if (gate) this.noises.door?.(gate, opening);
          },
          travel: (moving) => this.noises.lift?.(moving),
        })
      : null;
    this.ground = new Ground(map, (gate) =>
      gate.kind === 'lift'
        ? (this.lift?.passable(gate) ?? false)
        : gate.kind !== 'door' || this.doors.passable(gate),
    );
    this.captain = new Captain(this.ground, tuning, map.place(ship.startRoom), (hurry) =>
      this.noises.step?.(hurry),
    );
    this.view = new ShipView(
      renderer,
      map,
      base,
      files.textures,
      files.moving,
      new Map(Object.entries(files.plan.doors)),
      quality,
    );
    this.displays = new Displays(
      renderer,
      () => this.view.outside,
      this.view.materials.shared,
      quality.displays,
    );
    this.camera = new PerspectiveCamera(tuning.fieldOfView, 1, 0.05, 200);
    this.post = finish(renderer, quality);
  }

  /** Another quality of picture, chosen while the game runs. */
  change(quality: Quality): void {
    this.post.dispose();
    this.post = finish(this.renderer, quality);
    this.view.quality = quality;
    this.displays.change(quality.displays);
  }

  /** How far each way is open, for whoever looks through it. */
  readonly share = (gate: Gate): number => {
    // Behind a door to a room that is no longer there would be nothing but stars.
    if (gate.kind === 'door')
      return this.view.ready(gate.a) && this.view.ready(gate.b) ? this.doors.share(gate) : 0;
    if (gate.kind === 'lift') return this.lift?.share(gate) ?? 0;
    return 1;
  };

  /** How far each hatch's wheel is turned. */
  readonly wheel = (gate: Gate): number => this.doors.wheel(gate);

  /** One frame of the ship; `input` moves the captain, if they have control. */
  update(dt: number, input: Input | null): void {
    const { captain, doors, lift } = this;
    if (input) captain.update(dt, input, this.others);
    else captain.speed = 0;
    const { place, x, y, z } = captain.at;
    if (!this.ghost)
      doors.approach(place.gates, { x, y, z, yaw: captain.yaw, speed: captain.speed });
    doors.update(dt);
    if (lift) {
      const inside = place.kind === 'lift';
      const before = lift.z;
      for (const gate of place.gates)
        if (gate.kind === 'lift' && !inside && Math.hypot(gate.x - x, gate.y - y) < 1.5)
          lift.call(gate.deck);
      lift.update(dt);
      if (inside) captain.ride(lift.z - before);
    }
  }

  /** The ship's machines, which go on by themselves. */
  work(dt: number): void {
    for (const noise of this.view.machines.run(dt)) this.noises.machine?.(noise);
  }

  /** Aims the camera and decides what shows. */
  look(dt: number, hurry = false): void {
    const { captain, camera } = this;
    captain.aim(camera);
    this.see(dt, hurry);
  }

  /** Decides what shows from wherever the camera is, near the captain; `screens`: whether the displays
   * aboard may be drawn, which takes the outside view for a moment. */
  see(dt: number, hurry = false, screens = true): void {
    const { camera, view, lift } = this;
    const eye = { x: camera.position.x, y: camera.position.z, z: camera.position.y };
    const place = this.map.at(eye.x, eye.y, this.captain.at.z) ?? this.captain.at.place;
    view.update(
      place,
      eye,
      camera,
      {
        share: this.share,
        wheel: this.wheel,
        car: { z: lift?.z ?? 0, open: lift?.doors ?? 0 },
      },
      dt,
      hurry,
    );
    if (screens && [...view.seen.keys()].some((id) => this.map.place(id).screens.length > 0))
      this.displays.update(dt, hurry);
  }

  draw(time: number): void {
    const { view, post } = this;
    view.materials.shared.uTime.value = time;
    view.sky.update(time);
    post.exposure = view.exposure * this.brightness * this.open;
    view.materials.shared.uGlint.value = GLINT / post.exposure;
    post.render(view.scene, this.camera, time);
  }

  /** The ships outside instead of the inside of ours: for the tablet and the film; `light`: how wide the
   * eye opens. */
  drawOutside(time: number, light = 1): void {
    const { view, post } = this;
    const { outside, materials } = view;
    materials.shared.uTime.value = time;
    outside.sky.update(time);
    post.exposure = this.brightness * light;
    post.blur = 0;
    materials.shared.uGlint.value = GLINT / post.exposure;
    outside.cast();
    post.render(outside.scene, outside.camera, time);
  }

  /** No picture at all: black. */
  blank(): void {
    this.renderer.setRenderTarget(null);
    this.renderer.setClearColor(0x000000, 1);
    this.renderer.clear();
  }

  /** Fits the picture to the window, `scale` pixels to each of the page's. */
  resize(width: number, height: number, scale: number): void {
    const { renderer, camera } = this;
    renderer.setPixelRatio(scale);
    renderer.setSize(width, height, false);
    camera.aspect = width / Math.max(1, height);
    camera.updateProjectionMatrix();
    this.post.resize();
  }

  /** The size of the picture in pixels. */
  size(into: Vector2): Vector2 {
    return this.renderer.getDrawingBufferSize(into);
  }
}

function finish(renderer: WebGLRenderer, quality: Quality): Post {
  return new Post(renderer, {
    samples: quality.samples,
    occlusion: quality.shadows,
    bloom: true,
    smooth: true,
  });
}
