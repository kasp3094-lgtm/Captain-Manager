/**
 * The crew on screen. People near the captain are put together ahead of time, those in sight are
 * drawn, and each acts out what src/crew/life.ts says they are doing: walks at their pace, sits
 * down, works, looks at whoever they talk to. Those far away move in coarser steps.
 */
import { Group, Vector4, type PerspectiveCamera, type WebGLRenderer } from 'three';
import type { Doing, Uniforms } from '../content/crew';
import type { Greeting } from '../crew/courtesy';
import type { CrewView } from '../crew/life';
import type { Eye, Frame } from '../ship/sight';
import { onFlight, type ShipMap } from '../ship/map';
import { hash } from '../sim/crew';
import { outfitFor } from '../sim/outfit';
import { loadCrewTextures } from './assets';
import { actAt, perched, standing } from './crew/acts';
import { Actor, type Climb } from './crew/actor';
import type { BodyReply, BodyRequest } from './crew/bodyWorker';
import type { Made, Recipe } from './crew/compose';
import { CrewMaterials, type CrewTextures } from './crew/material';
import { Moves, POSING } from './crew/moves';
import { CrewParts } from './crew/parts';
import { Person } from './crew/person';
import { portrait, type Portrait } from './crew/recipe';
import { FloorShadows } from './crew/shadows';
import { BONE } from './crew/skeleton';
import type { ShipView } from './ship';
import { Studio } from './studio';
import type { ShipTextures } from './shipMaterial';

export interface CrewFiles {
  readonly parts: CrewParts;
  readonly maps: CrewTextures;
  readonly moves: Moves;
}

export async function loadCrew(renderer: WebGLRenderer, base: string): Promise<CrewFiles> {
  const [parts, maps, moves] = await Promise.all([
    CrewParts.load(base),
    loadCrewTextures(renderer, base),
    Moves.load(base),
  ]);
  return { parts, maps, moves };
}

export interface CrowdQuality {
  /** How many people are drawn at once, and up to how far away (metres). */
  readonly people: number;
  readonly crowd: number;
  /** Anti-aliasing samples: hair needs several for smooth edges. */
  readonly samples: number;
}

interface Body {
  readonly view: CrewView;
  readonly person: Person;
  readonly actor: Actor;
  /** Which clothes they have on. */
  readonly outfit: string;
  /** What they were doing when last told (CrewView.stint), and how they greeted the captain. */
  stint: number;
  greeting: Greeting | null;
  shown: boolean;
  /** Whether the light of a room has reached them yet. */
  lit: boolean;
  /** Seconds since their body last moved, and since they were last wanted. */
  owed: number;
  idle: number;
  /** Seconds until they may glance at the captain again, and how long they still do. */
  rest: number;
  glance: number;
  /** Until they next talk with their hands. */
  gesture: number;
}

/** People kept ready besides those drawn, for when a door opens. */
const SPARE = 10;
/** Bodies made at the same time. */
const AT_ONCE = 2;
/** Metres: more than any two people aboard are away from each other. */
const AFTER = 1000;
const MIDDLE = 0.9;
/** Someone all in, wherever their arms are. */
const RADIUS = 1.05;

export class Crowd {
  readonly group = new Group();
  private readonly bodies = new Map<string, Body>();
  private readonly making = new Set<string>();
  private readonly outfits = new Map<string, { name: string; look: Portrait }>();
  private readonly shadows: FloorShadows;
  private readonly worker = new Worker(new URL('./crew/bodyWorker.ts', import.meta.url), {
    type: 'module',
  });
  private readonly waiting = new Map<number, (reply: BodyReply) => void>();
  private readonly base: string;
  readonly materials: CrewMaterials;
  /** Whoever isn't to be drawn, though they'd show: they stand in the way of a closer look at a display. */
  hidden: ((view: CrewView) => boolean) | null = null;
  /** Whether they look up now and then when the captain passes by. */
  glances = true;
  /** Rooms that will be seen next, the soonest first, and from where: those in them come before all others. */
  also: readonly (Eye & { readonly place: string })[] = [];
  private readonly average: Float32Array;
  private next = 0;
  private look = 0;
  private near: readonly CrewView[] = [];
  private studio: Studio | null = null;
  private queue: Promise<unknown> = Promise.resolve();

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly ship: ShipView,
    private readonly map: ShipMap,
    private readonly people: readonly CrewView[],
    private readonly files: CrewFiles,
    textures: ShipTextures,
    private readonly uniforms: Uniforms,
    base: string,
    public quality: CrowdQuality,
  ) {
    this.base = new URL(base, document.baseURI).href;
    const { shared } = ship.materials;
    this.materials = new CrewMaterials(
      files.maps,
      textures.surface,
      textures.list,
      shared,
      quality.samples > 1,
    );
    this.average = Float32Array.from(files.parts.head.joints.flat());
    this.shadows = new FloorShadows(quality.people);
    this.group.add(this.shadows.mesh);
    this.worker.onmessage = ({ data }: MessageEvent<BodyReply>) => {
      this.waiting.get(data.id)?.(data);
      this.waiting.delete(data.id);
    };
  }

  /** How many of the people near the captain are ready, for the loading screen. */
  progress(): number {
    const wanted = this.near.slice(0, this.quality.people);
    if (wanted.length === 0) return 1;
    return wanted.filter((view) => this.bodies.has(view.member.id)).length / wanted.length;
  }

  /** Whether those in a room who are to be seen soon are ready. */
  ready(room: string): boolean {
    const wanted = this.near.slice(0, this.quality.people).filter((view) => view.space === room);
    const some = wanted.length > 0 || !this.people.some((view) => view.space === room);
    return some && wanted.every((view) => this.bodies.has(view.member.id));
  }

  /** The picture for someone's file, in their working clothes. One is taken at a time. */
  picture(view: CrewView): Promise<string | null> {
    const taken = this.queue.then(async () => {
      const { id } = view.member;
      const { look } = this.outfit(view, 'duty');
      const person = new Person(
        id,
        this.files.parts,
        this.materials,
        look,
        await this.make(look.recipe),
      );
      const actor = new Actor(person, this.files.moves, hash(id), this.average);
      actor.do({ body: 'stand', move: POSING }, 0.01);
      this.studio ??= new Studio(this.renderer, this.materials);
      try {
        return await this.studio.take(person, actor, look.recipe.tint.skin);
      } finally {
        person.dispose();
      }
    });
    this.queue = taken.catch(() => null);
    return taken;
  }

  /** Whether someone is on screen now. */
  shows(id: string): boolean {
    return this.bodies.get(id)?.shown ?? false;
  }

  /** Where someone's mouth is in the game's space (x, height, y); false if they aren't drawn. */
  mouth(id: string, out: Float32Array): boolean {
    const body = this.bodies.get(id);
    if (!body?.shown) return false;
    body.person.bones.where(body.person.stance, BONE.head, out);
    out[1]! += 0.06;
    return true;
  }

  /**
   * Once a frame, after the ship knows what shows (ShipView.update). `dt` is how far the crew
   * have moved on; `captain` is where the captain's eyes are; `height` is the picture's, in pixels.
   * `hurry`: behind the loading screen.
   */
  update(dt: number, camera: PerspectiveCamera, captain: Eye, height: number, hurry = false): void {
    this.look -= dt;
    if (hurry || this.look <= 0) {
      this.look = 0.3;
      this.choose(captain);
    }
    this.fetch(hurry ? 6 : AT_ONCE);
    const eye = { x: camera.position.x, y: camera.position.z, z: camera.position.y };
    const shown = this.inSight(camera, eye, height);
    const [day, night] = this.ship.lamps;
    this.shadows.start();
    for (const body of this.bodies.values()) {
      const pixels = shown.get(body.view);
      const was = body.shown;
      body.shown = pixels !== undefined;
      body.person.group.visible = body.shown;
      body.owed = Math.min(body.owed + dt, 0.6);
      body.idle += dt;
      if (pixels === undefined) continue;
      body.idle = 0;
      const { person, actor, view } = body;
      const { stance } = person;
      stance.x = view.x;
      stance.y = view.z;
      stance.z = view.y;
      stance.facing = Math.PI - (view.yaw * Math.PI) / 180;
      person.detail(pixels > 520 ? 0 : pixels > 170 ? 1 : 2);
      const hand = body.greeting === 'salute' || view.greeting === 'salute';
      if (body.stint !== view.stint) this.act(body, was ? undefined : 0.01);
      else if (body.greeting !== view.greeting && hand) this.act(body, 0.35);
      if (view.greeting === 'nod' && body.greeting !== 'nod') actor.nod();
      body.greeting = view.greeting;
      actor.climb(this.stairs(view));
      if (view.pose === 'walk') actor.walk(Math.max(0.35, view.speed));
      this.attend(body, dt, captain);
      // The smaller on screen, the coarser the steps they move in.
      const step = pixels > 260 ? 0 : pixels > 110 ? 1 / 32 : 1 / 16;
      if (body.owed >= step || !was) {
        actor.update(body.owed, pixels > 130);
        body.owed = 0;
      }
      person.place();
      const room = this.ship.room(view.space);
      if (room) {
        const { box, exposure } = room.head;
        const open = exposure[0] * day + exposure[1] * night;
        const around = { air: room.air, mirror: room.mirror, deck: box[2], open };
        person.light(around, day, night, was && body.lit ? 1 - Math.exp(-7 * dt) : 1);
        body.lit = true;
      }
      if (view.pose !== 'lie' && pixels > 90 && this.onFlat(view))
        this.shadows.add(person, Math.min(1, (pixels - 90) / 60));
    }
    this.shadows.finish();
  }

  // ---- Who ----------------------------------------------------------------------------------

  /** The people worth having ready: nearest first, those on other decks last. */
  private choose(from: Eye): void {
    const far = (view: CrewView) => {
      const soon = this.also.findIndex(({ place }) => place === view.space);
      const eye = this.also[soon] ?? from;
      const away = Math.hypot(view.x - eye.x, view.y - eye.y) + Math.abs(view.z + 1.65 - eye.z) * 6;
      return soon < 0 ? away : away - (this.also.length - soon) * AFTER;
    };
    this.near = this.people
      .filter((view) => this.ship.ready(view.space))
      .map((view) => [far(view), view] as const)
      .sort((a, b) => a[0] - b[0])
      .slice(0, this.quality.people + SPARE)
      .map(([, view]) => view);
    // Let go of whoever has been out of sight longest.
    const spare = [...this.bodies.values()]
      .filter((body) => !this.near.includes(body.view) && body.idle > 2)
      .sort((a, b) => b.idle - a.idle);
    const over = this.bodies.size + this.making.size - this.quality.people - SPARE;
    for (const body of spare.slice(0, Math.max(0, over))) this.drop(body);
  }

  private drop(body: Body): void {
    this.bodies.delete(body.view.member.id);
    this.group.remove(body.person.group);
    body.person.dispose();
  }

  /** Who shows in the picture, and how tall they are in it (pixels). */
  private inSight(camera: PerspectiveCamera, eye: Eye, height: number): Map<CrewView, number> {
    const m = camera.matrixWorldInverse;
    const p = camera.projectionMatrix.elements;
    const tall = height * p[5]! * 0.5 * 1.75;
    const seen: (readonly [CrewView, number])[] = [];
    for (const view of this.people) {
      const far = Math.hypot(view.x - eye.x, view.y - eye.y, view.z + 1 - eye.z);
      if (far > this.quality.crowd) continue;
      const frame = this.frameOf(view);
      if (!frame || this.hidden?.(view)) continue;
      AT.set(view.x, view.z + MIDDLE, view.y, 1).applyMatrix4(m);
      const ahead = -AT.z;
      if (ahead < -RADIUS) continue;
      if (ahead > RADIUS) {
        const x = (AT.x * p[0]!) / ahead;
        const y = (AT.y * p[5]!) / ahead;
        const rx = (RADIUS * 1.15 * p[0]!) / ahead;
        const ry = (RADIUS * 1.15 * p[5]!) / ahead;
        if (x + rx < frame[0] || x - rx > frame[2] || y + ry < frame[1] || y - ry > frame[3])
          continue;
      }
      seen.push([view, tall / Math.max(0.3, ahead)]);
    }
    seen.sort((a, b) => b[1] - a[1]);
    return new Map(seen.slice(0, this.quality.people));
  }

  /** The part of the picture the place someone is in takes up, or the one they are leaving. */
  private frameOf(view: CrewView): Frame | undefined {
    const { seen } = this.ship;
    const frame = seen.get(view.space);
    if (frame || view.pose !== 'walk') return frame;
    for (const gate of this.map.place(view.space).gates) {
      if (Math.hypot(gate.x - view.x, gate.y - view.y) > 0.7) continue;
      const other = seen.get(gate.a === view.space ? gate.b : gate.a);
      if (other) return other;
    }
    return undefined;
  }

  private onFlat(view: CrewView): boolean {
    return view.pose !== 'walk' || this.map.place(view.space).kind !== 'stairs';
  }

  // ---- Making them --------------------------------------------------------------------------

  private fetch(atOnce: number): void {
    for (const view of this.near) {
      if (this.making.size >= atOnce) return;
      const { id } = view.member;
      if (this.making.has(id)) continue;
      const body = this.bodies.get(id);
      const outfit = this.outfit(view);
      // Nobody changes clothes in front of the captain.
      if (body && (body.outfit === outfit.name || body.shown)) continue;
      this.making.add(id);
      this.make(outfit.look.recipe)
        .then((made) => {
          const now = this.bodies.get(id);
          if (now?.shown) return;
          if (now) this.drop(now);
          this.enter(view, outfit.name, outfit.look, made);
        })
        .catch((error: unknown) => console.warn(error))
        .finally(() => this.making.delete(id));
    }
  }

  private make(recipe: Recipe): Promise<Made> {
    const id = this.next++;
    const request: BodyRequest = { id, base: this.base, recipe };
    return new Promise((resolve, reject) => {
      this.waiting.set(id, (reply) =>
        'made' in reply ? resolve(reply.made) : reject(new Error(reply.error)),
      );
      this.worker.postMessage(request);
    });
  }

  private outfit(view: CrewView, doing = doingOf(view)): { name: string; look: Portrait } {
    const { member } = view;
    const key = `${member.id}:${doing}`;
    let out = this.outfits.get(key);
    if (!out) {
      const outfit = outfitFor(member, doing, this.uniforms);
      const { parts } = this.files;
      const look = portrait({ seed: hash(member.id), ...member.look }, outfit, {
        has: (name) => parts.has(name),
        face: parts.head.face,
      });
      this.outfits.set(key, (out = { name: outfit.name, look }));
    }
    return out;
  }

  private enter(view: CrewView, outfit: string, look: Portrait, made: Made): void {
    const { id } = view.member;
    const person = new Person(id, this.files.parts, this.materials, look, made);
    person.group.visible = false;
    this.group.add(person.group);
    this.bodies.set(id, {
      view,
      person,
      actor: new Actor(person, this.files.moves, hash(id), this.average),
      outfit,
      stint: -1,
      greeting: null,
      shown: false,
      lit: false,
      owed: 0.5,
      idle: 0,
      rest: random(id, 'glance') * 6,
      glance: 0,
      gesture: 1,
    });
  }

  // ---- What they do -------------------------------------------------------------------------

  private act(body: Body, seconds?: number): void {
    const { view, actor } = body;
    body.stint = view.stint;
    if (view.pose === 'walk') return;
    const pick = (topic: string) => random(view.member.id, `${topic}:${view.stint}`);
    const { spot } = view;
    const doing = doingOf(view);
    if (view.greeting === 'salute') {
      actor.do({ body: 'stand', hands: 'salute' }, seconds);
    } else if (view.pose === 'run') {
      actor.walk(2.5);
    } else if (view.perch !== null) {
      actor.do(perched(view.perch), seconds ?? 1.2);
    } else if (spot?.use && (view.pose !== 'stand' || view.settled)) {
      actor.do(actAt(spot.use, doing, pick), seconds ?? (view.pose === 'lie' ? 1.5 : 0.9));
    } else if (view.settled) {
      actor.do(standing(pick, view.activity === 'duty' || view.activity === 'patrol'), seconds);
    } else actor.do({ body: 'stand' }, seconds);
  }

  /** The stairs under someone's feet, if they are on any. */
  private stairs(view: CrewView): Climb | null {
    const place = this.map.places.get(view.space);
    const flight = place && onFlight(place, view.x, view.y, view.z);
    if (!flight) return null;
    const { step, count, rise, going, foot, ux, uy } = flight;
    const a = (view.yaw * Math.PI) / 180;
    const way = Math.sin(a) * ux - Math.cos(a) * uy >= 0 ? 1 : -1;
    return { step, count, rise, going, way, above: view.z - foot };
  }

  /** Eyes and voice: on whoever they talk to, or now and then on the captain passing by. */
  private attend(body: Body, dt: number, captain: Eye): void {
    const { view, actor } = body;
    const { attention } = view;
    body.rest -= dt;
    body.glance -= dt;
    if (attention) {
      body.glance = 0;
      actor.look([attention.x, attention.z ?? view.z + 1.58, attention.y]);
      if (attention.speaking) {
        if (!actor.speaking) actor.speak(60);
        body.gesture -= dt;
        if (body.gesture < 0) {
          body.gesture = 2.5 + random(view.member.id, String(body.rest)) * 4;
          if (view.pose === 'stand' || view.pose === 'sit') actor.gesticulate('talk', 0.8);
        }
      } else actor.speak(0);
      return;
    }
    actor.speak(0);
    if (this.glances && body.glance <= 0 && body.rest <= 0 && view.pose !== 'lie') {
      const dx = captain.x - view.x;
      const dy = captain.y - view.y;
      const far = Math.hypot(dx, dy);
      const a = (view.yaw * Math.PI) / 180;
      const ahead = (Math.sin(a) * dx - Math.cos(a) * dy) / Math.max(far, 1e-3);
      if (far < 3.2 && ahead > 0.2 && Math.abs(captain.z - view.z - 1.6) < 1) {
        body.glance = 0.9 + random(view.member.id, String(body.rest)) * 1.4;
        body.rest = 7 + random(view.member.id, 'rest') * 14;
      }
    }
    actor.look(body.glance > 0 ? [captain.x, captain.z - 0.04, captain.y] : null);
  }
}

const AT = new Vector4();

/** What they are dressed for. */
function doingOf(view: CrewView): Doing {
  const kind = view.spot?.use?.pose;
  if (kind === 'run' || kind === 'cycle' || kind === 'stretch') return 'exercise';
  return view.activity === 'leisure' && view.spot?.place.id === 'gym' ? 'exercise' : view.activity;
}

/** A number from 0 to 1 that belongs to a person and a topic. */
function random(id: string, topic: string): number {
  return (hash(`${id}:${topic}`) >>> 0) / 4294967296;
}
