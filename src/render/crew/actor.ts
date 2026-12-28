/**
 * Makes one person move: chooses among recorded movements for what they are doing, blends from one
 * to the next, keeps their feet where they stand and their hands on what they use, and gives them
 * breath, glances, blinks and speech. Where they are is decided elsewhere (`stance`).
 */
import { Rng } from '../../sim/rng';
import type { Colour } from './compose';
import {
  CLOSED,
  CURLS,
  HOLDS,
  type Curl,
  type Frame,
  type Grip,
  type Hold,
  type HoldName,
} from './holds';
import { sample, type Clip, type Moves } from './moves';
import type { Person } from './person';
import { BONE, LEFT, Pose, RIGHT, SIDES, cross, type Joints, type Side } from './skeleton';
import { about, from, mix, mul, rotate } from './turns';

/** What someone's body is doing. */
export interface Act {
  /** Family of recorded movements: stand, sit, walk, box … */
  readonly body: string;
  /** One of the family only. */
  readonly move?: string;
  readonly hands?: HoldName;
  /** Seat height above the floor. */
  readonly seat?: number;
  /** Leaning back into the seat, radians. */
  readonly recline?: number;
  /** Leaning forward, radians. */
  readonly lean?: number;
  /** The surface in front of them: how far its edge is, and how high. */
  readonly desk?: readonly [number, number];
  /** How far the wall or machine is that they stand at. */
  readonly wall?: number;
  /** What is in their hand (a name from CrewHead.items), and its colour. */
  readonly item?: string;
  readonly tint?: Colour;
  /** They have a tray in front of them, on the desk: the colour of the main dish. */
  readonly dish?: Colour;
  /** Pedalling: turns a second. */
  readonly pedal?: number;
  /** What their eyes are on, seen from where they stand: to their left, up, ahead (metres). */
  readonly eyes?: readonly [number, number, number];
  readonly asleep?: boolean;
}

/** A flight of stairs under someone's feet, in metres and steps (src/ship/map.ts, `onFlight`). */
export interface Climb {
  readonly step: number;
  readonly count: number;
  readonly rise: number;
  readonly going: number;
  /** 1 going up, -1 going down. */
  readonly way: 1 | -1;
  /** How high they are above the foot of the flight. */
  readonly above: number;
}

/** A nod: how long it takes (seconds) and how deep it is (radians, shared by back, neck and head). */
const NOD_LONG = 0.7;
const NOD_DEEP = 0.36;
/** Pelvis joint above the seat they sit on, on the average body. */
const CUSHION = 0.095;
const TAU = Math.PI * 2;

/** How much of a gesture each part of the body takes over. */
const GESTURE = (() => {
  const mask = new Float32Array(53);
  mask[BONE.spine1] = mask[BONE.spine2] = 0.25;
  mask[BONE.chest] = 0.4;
  mask[BONE.neck] = mask[BONE.head] = 0.3;
  for (const s of SIDES) for (const bone of [s.clavicle, s.upper, s.lower, s.hand]) mask[bone] = 1;
  return mask;
})();

/** One arm on its way to, or on, what it holds. */
class Arm {
  /** 0: moves with the body, 1: reaches for its place. */
  amount = 0;
  readonly at = new Float32Array(3);
  readonly aim = new Float32Array(4);
  readonly pole = new Float32Array(3);
  readonly curl = Float32Array.from(CURLS.loose);
  /** How each finger joint bends: its axis. */
  readonly axes: readonly (readonly [number, number, number])[];
  /** How far each finger (index, middle, little, ring, thumb) turns about the palm to lie beside the
   * middle one, and how much of that they do now. */
  readonly spread: readonly number[];
  closed = 0;

  constructor(
    readonly side: Side,
    rest: Joints,
    readonly palm: readonly [number, number, number],
  ) {
    const joint = (i: number) => [rest[i * 3]!, rest[i * 3 + 1]!, rest[i * 3 + 2]!] as const;
    const way = (a: number, b: number) => {
      const [p, q] = [joint(a), joint(b)];
      return [q[0] - p[0], q[1] - p[1], q[2] - p[2]];
    };
    const f = side.fingers;
    const across = way(f[0]!, f[6]!);
    this.axes = f.map((bone, i) => {
      const next = i % 3 < 2 ? way(bone, f[i + 1]!) : way(f[i - 1]!, bone);
      // The thumb folds across the palm, the fingers into it.
      const into =
        i < 12
          ? palm
          : [
              palm[0] * 0.5 + across[0]! * 14,
              palm[1] * 0.5 + across[1]! * 14,
              palm[2] * 0.5 + across[2]! * 14,
            ];
      return cross(next, into);
    });
    const middle = way(f[3]!, f[4]!);
    this.spread = [0, 1, 2, 3, 4].map((finger) => {
      const own = way(f[finger * 3]!, f[finger * 3 + 1]!);
      const over = cross(own, middle).reduce((sum, v, k) => sum + v * palm[k]!, 0);
      const along = own.reduce((sum, v, k) => sum + v * middle[k]!, 0);
      const angle = Math.acos(clamp(along / Math.hypot(...own) / Math.hypot(...middle), -1, 1));
      return Math.sign(over) * angle * (finger === 4 ? 0.6 : 1);
    });
  }
}

const smooth = (t: number) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};
/** Share of the way gone after `dt` when closing in at `rate` a second. */
const close = (rate: number, dt: number) => 1 - Math.exp(-rate * dt);
const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));

const STRIKES = new Map<Clip, readonly [number, number]>();
const P3 = new Float32Array(3);
const P6 = new Float32Array(6);
const Q4 = new Float32Array(8);
const THERE = new Float32Array(3);
const THEN = new Float32Array(3);
const AIM = new Float32Array(8);

export class Actor {
  private act: Act = { body: 'stand' };
  private clip: Clip;
  private time: number;
  private rate = 1;
  /** Blending from how they were. */
  private fade = 1;
  private fadeTime = 0.4;
  private readonly before: Pose;
  private readonly beforeFeet = new Float32Array(6);
  private readonly feet = new Float32Array(6);
  private readonly gesturePose: Pose;
  private gesture: { clip: Clip; time: number; strength: number } | null = null;
  private readonly arms: readonly [Arm, Arm];
  /** The stairs they are on, or were on last; and how much their feet are on them (0 to 1). */
  private stairs: Climb | null = null;
  private onStairs = false;
  private climbing = 0;
  private clock: number;
  private stay = 8;
  private readonly rng: Rng;
  // Looking: where to, and how far the head has turned.
  private readonly target = new Float32Array(3);
  private looking = 0;
  private yaw = 0;
  private pitch = 0;
  private lean = 0;
  private glance: [number, number, number] = [0, 0, 0];
  private blink = 1.5;
  /** How wide awake they look, and brows raised for a word that matters. */
  private eager = 0;
  private stress = 0;
  private stressTo = 0;
  private talking = 0;
  private mouth = 0;
  private mouthTo = 0;
  private round = 0;
  private syllable = 0;
  /** How friendly they look when nothing is the matter. */
  private readonly content: number;
  /** Where the head wanders when there is nothing to look at: left, up, seconds left. */
  private wander: [number, number, number] = [0, 0, 1];
  /** Expression worn on top: smile, frown … */
  mood: Readonly<Record<string, number>> = {};
  /** 0 to 1: a mug on its way to the lips, a fork, a page. */
  private busy = 0;
  private busyTo = 0;
  private busyFor: number;
  private chewing = 0;
  private leaning = 0;
  /** How far along a nod is, 0 to 1: below 0 they are still turning to whom it is for. */
  private nodding = 1;

  constructor(
    readonly person: Person,
    private readonly moves: Moves,
    seed: number,
    /** The average body's joints: the recordings were fitted to it. */
    private readonly average: Joints,
  ) {
    this.rng = Rng.fromSeed(seed ^ 0x5bd1e995);
    this.clock = this.rng.next() * 100;
    this.time = this.rng.next() * 10;
    this.busyFor = this.rng.next() * 9;
    this.content = 0.1 + this.habit('smile') * 0.25;
    const { bones, pose } = person;
    this.before = new Pose(pose.bones);
    this.gesturePose = new Pose(pose.bones);
    this.arms = [
      new Arm(LEFT, bones.rest, bones.palm(LEFT)),
      new Arm(RIGHT, bones.rest, bones.palm(RIGHT)),
    ];
    this.clip = this.choose('stand');
  }

  /** A move of a family: always the same few for the same person. */
  private choose(family: string, not?: Clip): Clip {
    const names = this.moves.family(family);
    if (names.length === 0) throw new Error(`no moves called "${family}"`);
    // Everyone has one way of walking, and a few of standing and sitting.
    if (family === 'walk' || family === 'stroll' || family === 'hurry' || family === 'run') {
      return this.moves.get(names[Math.floor(this.habit(family) * names.length)]!);
    }
    for (;;) {
      const clip = this.moves.get(names[Math.floor(this.rng.next() * names.length)]!);
      if (clip !== not || names.length === 1) return clip;
    }
  }

  /** A number from 0 to 1 that belongs to this person and one topic. */
  private habit(topic: string): number {
    let h = 2166136261;
    for (const c of topic + this.person.id) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return (h >>> 0) / 4294967296;
  }

  /** Starts doing something, over `seconds`. */
  do(act: Act, seconds = 0.45): void {
    const same =
      act.body === this.act.body && act.move === this.act.move && act.seat === this.act.seat;
    if (act.hands !== this.act.hands) this.busyTo = 0;
    this.act = act;
    this.person.hold(act.item ?? null, act.tint);
    this.person.serve((act.dish && act.desk) ?? null, act.dish);
    if (same) return;
    this.switch(act.move ? this.moves.get(act.move) : this.choose(act.body), seconds);
  }

  private switch(clip: Clip, seconds: number, time?: number): void {
    this.before.copy(this.person.pose);
    this.beforeFeet.set(this.feet);
    this.fade = 0;
    this.fadeTime = seconds;
    this.clip = clip;
    this.time = time ?? this.rng.next() * clip.length;
    this.stay = clip.length * (1 + Math.floor(this.rng.next() * 2)) + this.rng.next() * 3;
  }

  /** Walks on the spot at a speed (metres a second): the feet keep pace with the floor. */
  walk(speed: number): void {
    const family = speed > 2.1 ? 'run' : speed > 1.55 ? 'hurry' : speed < 0.75 ? 'stroll' : 'walk';
    if (this.act.body !== family) {
      const phase = this.clip.kind === 'gait' ? this.time / this.clip.length : this.rng.next();
      const clip = this.choose(family);
      this.act = { body: family };
      this.person.hold(null);
      this.person.serve(null);
      this.switch(clip, 0.28, phase * clip.length);
    }
    const natural =
      (this.clip.travel * this.person.bones.rest[4]! * this.person.stance.scale) / this.clip.length;
    const short = this.onStairs ? this.shorter(this.stairs!) : 1;
    this.rate = clamp(speed / (natural * short), 0.5, 1.6);
  }

  /** On a flight of stairs: a foot on every step. Null on level ground. */
  climb(stairs: Climb | null): void {
    this.onStairs = stairs !== null;
    if (stairs) this.stairs = stairs;
  }

  /** Makes one gesture with the arms: a move of kind 'talk'. */
  gesticulate(family = 'talk', strength = 0.85): void {
    if (this.gesture) return;
    const names = this.moves.family(family);
    const clip = this.moves.get(names[Math.floor(this.rng.next() * names.length)]!);
    this.gesture = { clip, time: 0, strength };
  }

  /** Looks at a place in the game's space; null: wherever their eyes wander. */
  look(at: readonly [number, number, number] | null): void {
    if (!at) {
      this.looking = 0;
      return;
    }
    this.toOwn(at[0], at[1], at[2], this.target);
    this.looking = 1;
  }

  /** Nods once to whomever they look at. */
  nod(): void {
    this.nodding = -0.2;
  }

  /** From the game's space to the person's own. */
  private toOwn(x: number, y: number, z: number, out: Float32Array): void {
    const s = this.person.stance;
    const dx = x - s.x;
    const dz = z - s.z;
    const c = Math.cos(s.facing);
    const n = Math.sin(s.facing);
    out[0] = (dx * c - dz * n) / s.scale;
    out[1] = (y - s.y) / s.scale;
    out[2] = (dx * n + dz * c) / s.scale;
  }

  /** Speaks for a while (seconds); 0 stops. */
  speak(seconds: number): void {
    this.talking = seconds;
  }

  get speaking(): boolean {
    return this.talking > 0;
  }

  /** Moves everything on by `dt` seconds. `near` people also get faces and fingers. */
  update(dt: number, near = true): void {
    const { person, act } = this;
    const { pose, bones } = person;
    const lying = this.clip.kind === 'lie';
    this.clock += dt;
    this.climbing += ((this.onStairs ? 1 : 0) - this.climbing) * close(7, dt);
    this.time += dt * (this.clip.kind === 'gait' ? this.rate : 1);
    if (this.onStairs && this.clip.kind === 'gait') this.inStep(dt);
    // Every so often, another way of standing or sitting.
    if (this.clip.kind !== 'gait' && !lying && !act.move) {
      this.stay -= dt;
      if (this.stay < 0) this.switch(this.choose(act.body, this.clip), 1.1);
    }
    this.base(dt);
    if (!lying) this.gestures(dt);
    this.breathe();
    bones.solve(pose);
    if (!lying) {
      this.legs();
      this.gaze(dt);
      bones.solve(pose, BONE.spine1);
    }
    this.reach(dt);
    this.fingers(near);
    bones.solve(pose, BONE.spine1);
    // Whoever rubs their chin does it on the outside.
    if (near && !lying)
      for (const arm of this.arms) if (arm.amount < 0.5) bones.clear(pose, arm.side);
    if (near) this.face(dt);
  }

  /** The recorded movement, blended from what they did before; and where their feet belong. */
  private base(dt: number): void {
    const { person, clip, act, feet } = this;
    const { pose, bones } = person;
    const { rest } = bones;
    pose.rest();
    sample(clip, this.time, rest, pose);
    this.ankles(feet);
    if (this.climbing > 0.01 && clip.kind === 'gait') this.treads();
    if (clip.kind === 'sit') {
      const height = rest[4]!;
      const seat = (act.seat ?? 0.45) / person.stance.scale;
      const down = seat + CUSHION * (height / this.average[4]!) - height * (1 + clip.seat);
      pose.hips[1]! += down;
      const back = act.recline ?? 0;
      if (back) {
        pose.add(BONE.pelvis, 1, 0, 0, -back * 0.75);
        pose.add(BONE.spine1, 1, 0, 0, -back * 0.25);
        pose.add(BONE.neck, 1, 0, 0, back * 0.45);
        feet[2]! += back * 0.35;
        feet[5]! += back * 0.35;
      }
      if (act.pedal) {
        // Round and round, one foot down while the other is up.
        const turn = this.clock * TAU * act.pedal;
        SIDES.forEach((s, i) => {
          const a = turn + i * Math.PI;
          feet[i * 3] = s.sign * 0.105;
          feet[i * 3 + 1] = 0.36 + 0.165 * Math.cos(a);
          feet[i * 3 + 2] = 0.13 + 0.165 * Math.sin(a);
        });
      }
    }
    if (this.fade < 1) {
      this.fade = Math.min(1, this.fade + dt / this.fadeTime);
      const t = 1 - smooth(this.fade);
      pose.blend(this.before, t);
      for (let k = 0; k < 6; k++) feet[k]! += (this.beforeFeet[k]! - feet[k]!) * t;
    }
    // Leaning over a desk or a rail: from the hips and a little in the back.
    this.leaning += ((act.lean ?? 0) - this.leaning) * close(4, dt);
    if (this.leaning > 0.002) {
      const l = this.leaning;
      pose.add(BONE.pelvis, 1, 0, 0, l * 0.5);
      pose.add(BONE.spine1, 1, 0, 0, l * 0.2);
      pose.add(BONE.spine2, 1, 0, 0, l * 0.3);
      pose.add(BONE.neck, 1, 0, 0, -l * 0.5);
      if (clip.kind !== 'sit') pose.hips[2]! -= l * 0.22;
    }
  }

  /** Where the ankles are when the average body makes this pose, for this person's size. */
  private ankles(out: Float32Array): void {
    const { average } = this;
    const { pose, bones } = this.person;
    const rest = bones.rest;
    const size = rest[4]! / average[4]!;
    SIDES.forEach((s, i) => {
      for (let k = 0; k < 3; k++) {
        out[i * 3 + k] = average[3 + k]! + (pose.hips[k]! - rest[3 + k]!) / size;
      }
      Q4.set(pose.turn.subarray(4, 8), 0);
      let last: number = BONE.pelvis;
      for (const bone of [s.thigh, s.calf, s.foot]) {
        rotate(
          P3,
          0,
          Q4,
          0,
          average[bone * 3]! - average[last * 3]!,
          average[bone * 3 + 1]! - average[last * 3 + 1]!,
          average[bone * 3 + 2]! - average[last * 3 + 2]!,
        );
        for (let k = 0; k < 3; k++) out[i * 3 + k]! += P3[k]!;
        mul(Q4, 0, Q4, 0, pose.turn, bone * 4);
        last = bone;
      }
      out[i * 3]! *= size;
      out[i * 3 + 1] = rest[s.foot * 3 + 1]! + (out[i * 3 + 1]! - average[s.foot * 3 + 1]!) * size;
      out[i * 3 + 2]! *= size;
    });
  }

  /** How much shorter than on the level a step is on these stairs. */
  private shorter({ going }: Climb): number {
    const { person, clip } = this;
    const step = (clip.travel * person.bones.rest[4]! * person.stance.scale) / 2;
    return going / step;
  }

  /** When in its cycle a way of walking puts the left foot down, and how far ahead of them. */
  private strike(clip: Clip): readonly [number, number] {
    let found = STRIKES.get(clip);
    if (!found) {
      const { pose, bones } = this.person;
      found = [0, -1];
      for (let i = 0; i < 32; i++) {
        pose.rest();
        sample(clip, (i / 32) * clip.length, bones.rest, pose);
        this.ankles(P6);
        if (P6[2]! > found[1]) found = [i / 32, P6[2]!];
      }
      STRIKES.set(clip, found);
    }
    return found;
  }

  /** Brings their walk in time with the stairs, so that every footfall is in the middle of a step. */
  private inStep(dt: number): void {
    const { clip, person } = this;
    const { step, going, way } = this.stairs!;
    const [when, ahead] = this.strike(clip);
    const reach = (ahead * this.shorter(this.stairs!) * person.stance.scale) / going;
    // One step is half a cycle; where the foot comes down is at a half: the middle of a step.
    const wanted = when + (way * step + reach - way * 0.5) / 2;
    const off = (wanted - this.time / clip.length) * 2;
    this.time += ((off - Math.round(off)) / 2) * clip.length * close(9, dt);
  }

  /** Feet on the steps instead of on the level, and the body carried up or down with them. */
  private treads(): void {
    const { person, feet } = this;
    const { pose, bones, stance } = person;
    const { step, count, rise, going, way, above } = this.stairs!;
    const w = this.climbing;
    const short = 1 + (this.shorter(this.stairs!) - 1) * w;
    // A line through the middles of the steps: a foot on its way to the next follows it.
    const height = (at: number) => clamp(at + 0.5, 0, count) * rise - above;
    SIDES.forEach((s, i) => {
      const ankle = bones.rest[s.foot * 3 + 1]!;
      const z = feet[i * 3 + 2]! * short;
      const up = feet[i * 3 + 1]! - ankle;
      const ground = height(step + (way * z * stance.scale) / going) / stance.scale;
      feet[i * 3 + 1] = ankle + up * (1 + (way > 0 ? 0.6 : 0.15) * w) + ground * w;
      feet[i * 3 + 2] = z;
    });
    pose.hips[1]! += ((height(step) - (way > 0 ? 0.03 : 0.045)) / stance.scale) * w;
    pose.add(BONE.pelvis, 1, 0, 0, (way > 0 ? 0.09 : -0.02) * w);
    pose.add(BONE.neck, 1, 0, 0, (way > 0 ? -0.02 : 0.16) * w);
  }

  private legs(): void {
    const { pose, bones } = this.person;
    bones.stand(pose, LEFT, this.feet[0]!, this.feet[1]!, this.feet[2]!);
    bones.stand(pose, RIGHT, this.feet[3]!, this.feet[4]!, this.feet[5]!);
    bones.solve(pose, BONE.spine1);
  }

  private gestures(dt: number): void {
    const g = this.gesture;
    if (!g) return;
    g.time += dt;
    const { length } = g.clip;
    if (g.time >= length) {
      this.gesture = null;
      return;
    }
    const w = smooth(g.time / 0.45) * smooth((length - g.time) / 0.55) * g.strength;
    this.gesturePose.copy(this.person.pose);
    sample(g.clip, g.time, this.person.bones.rest, this.gesturePose);
    this.gesturePose.hips.set(this.person.pose.hips);
    this.person.pose.blend(this.gesturePose, w, GESTURE);
  }

  private breathe(): void {
    const { pose } = this.person;
    const breath = Math.sin(this.clock * TAU * (this.act.asleep ? 0.2 : 0.27));
    pose.add(BONE.spine2, 1, 0, 0, -0.008 * breath);
    pose.add(BONE.chest, 1, 0, 0, -0.012 * breath);
    pose.add(BONE.neck, 1, 0, 0, 0.014 * breath);
    pose.add(LEFT.clavicle, 0, 0, 1, 0.013 * breath);
    pose.add(RIGHT.clavicle, 0, 0, 1, -0.013 * breath);
  }

  /** Turns the head, and then the eyes, to what they look at. */
  private gaze(dt: number): void {
    const { person, act, target, glance, wander } = this;
    const { at, turn } = person.bones;
    const h = BONE.head;
    // Which way the head points already.
    rotate(P3, 0, turn, h * 4, 0, 0, 1);
    const yaw = Math.atan2(P3[0]!, P3[2]!);
    const pitch = Math.asin(clamp(P3[1]!, -1, 1));
    // How far it leans to one side: eyes meet more upright than most movements have it.
    rotate(P3, 0, turn, h * 4, 1, 0, 0);
    const lean = Math.asin(clamp(P3[1]!, -1, 1));
    const toLean = this.looking ? clamp(lean, -0.05, 0.05) - lean : 0;
    // The eyes jump a little even when looking at one thing.
    glance[2] -= dt;
    if (glance[2] < 0) {
      const wide = this.looking || act.eyes ? 0.03 : 0.11;
      glance[0] = (this.rng.next() - 0.5) * 2 * wide;
      glance[1] = (this.rng.next() - 0.5) * wide * 0.7;
      glance[2] = 0.5 + this.rng.next() * 2.4;
    }
    // Now and then they look up from what they do, or round the room.
    wander[2] -= dt;
    if (wander[2] < 0) {
      const away = this.rng.next() < (act.eyes ? 0.3 : 0.7);
      wander[0] = away ? (this.rng.next() - 0.5) * 1.5 : 0;
      wander[1] = away ? 0.02 + this.rng.next() * 0.1 : 0;
      wander[2] = away ? 1 + this.rng.next() * 2.5 : 3 + this.rng.next() * 9;
    }
    let toYaw = 0;
    let toPitch = 0;
    // Idle eyes stay about level, whatever the head does.
    let eyeYaw = glance[0];
    let eyePitch = glance[1];
    const eyes = this.looking ? target : wander[0] === 0 ? act.eyes : undefined;
    if (eyes) {
      const dx = eyes[0]! - at[h * 3]!;
      const dy = eyes[1]! - at[h * 3 + 1]! - 0.09;
      const dz = eyes[2]! - at[h * 3 + 2]!;
      const wantYaw = Math.atan2(dx, dz);
      const wantPitch = Math.atan2(dy, Math.hypot(dx, dz));
      rotate(P3, 0, turn, BONE.chest * 4, 0, 0, 1);
      const body = Math.atan2(P3[0]!, P3[2]!);
      const off = turnTo(wantYaw - body);
      // Not over their shoulder.
      const held = body + clamp(off, -1.15, 1.15);
      if (Math.abs(off) < 2.3) {
        toYaw = turnTo(held - yaw) * 0.86;
        toPitch = (clamp(wantPitch, -0.85, 0.6) - pitch) * (this.looking ? 0.8 : 0.62);
        eyeYaw += clamp(turnTo(wantYaw - yaw - this.yaw), -0.42, 0.42);
        eyePitch += clamp(wantPitch - pitch - this.pitch, -0.3, 0.25);
      }
    } else {
      toYaw = wander[0];
      toPitch = wander[1] - pitch * 0.5;
      eyePitch -= clamp((pitch + this.pitch) * 0.6, -0.12, 0.16) + 0.03;
    }
    const k = close(5.5, dt);
    this.yaw += (toYaw - this.yaw) * k;
    this.pitch += (toPitch - this.pitch) * k;
    this.lean += (toLean - this.lean) * k;
    person.gaze(eyeYaw, eyePitch);
    // A nod goes down faster than it comes up.
    this.nodding = Math.min(1, this.nodding + dt / NOD_LONG);
    const nod = NOD_DEEP * Math.sin(Math.PI * Math.max(0, this.nodding) ** 0.7);
    const bow = this.busy * (this.hold?.then?.bow ?? 0) + nod;
    for (const [bone, share] of NOD)
      this.steer(bone, this.yaw * share, (this.pitch - bow) * share, yaw, this.lean * share);
  }

  /** Turns a bone (and all it carries) about the upright, up or down, and to the side. */
  private steer(bone: number, yaw: number, pitch: number, heading: number, lean = 0): void {
    const { pose, bones } = this.person;
    if (Math.abs(yaw) + Math.abs(pitch) + Math.abs(lean) < 1e-4) return;
    // Up and down about the axis from ear to ear.
    about(Q4, 0, Math.cos(heading), 0, -Math.sin(heading), -pitch);
    about(Q4, 4, Math.sin(heading), 0, Math.cos(heading), lean);
    mul(Q4, 0, Q4, 4, Q4, 0);
    about(Q4, 4, 0, 1, 0, yaw);
    mul(Q4, 0, Q4, 4, Q4, 0);
    const parent = bones.parent(bone);
    // As a turn relative to the parent.
    mul(Q4, 0, Q4, 0, bones.turn, parent * 4);
    from(Q4, 0, bones.turn, parent * 4, Q4, 0);
    mul(pose.turn, bone * 4, Q4, 0, pose.turn, bone * 4);
  }

  private get hold(): Hold | undefined {
    return this.act.hands ? HOLDS[this.act.hands] : undefined;
  }

  /** Hands go to what they hold or use. */
  private reach(dt: number): void {
    const { person, hold } = this;
    const { bones, pose } = person;
    this.rhythm(dt, hold);
    const rest: Curl = this.act.body === 'box' ? 'fist' : 'loose';
    this.arms.forEach((arm, i) => {
      const which = i === 0 ? 'left' : 'right';
      let grip = hold?.[which];
      // Whoever talks with their hands lets go, unless something would fall.
      if (this.gesture && !this.act.item) grip = undefined;
      const { hand } = arm.side;
      if (arm.amount < 0.02) {
        // Starts from where the hand is.
        for (let k = 0; k < 3; k++) arm.at[k] = bones.at[hand * 3 + k]!;
        bones.aim(arm.side, arm.aim);
      }
      arm.amount += ((grip ? 1 : 0) - arm.amount) * close(grip ? 9 : 6, dt);
      if (grip) {
        this.spot(hold!.on, grip, THERE, AIM, 0);
        this.motion(i, THERE);
        const then = hold!.then?.[which];
        if (then && this.busy > 0.002) {
          this.spot(hold!.then!.on, then, THEN, AIM, 4);
          const t = smooth(this.busy);
          for (let k = 0; k < 3; k++) THERE[k]! += (THEN[k]! - THERE[k]!) * t;
          mix(AIM, 0, AIM, 0, AIM, 4, t);
        }
        const k = close(13, dt);
        for (let c = 0; c < 3; c++) {
          arm.at[c]! += (THERE[c]! - arm.at[c]!) * k;
          arm.pole[c] = grip.pole[c]!;
        }
        mix(arm.aim, 0, arm.aim, 0, AIM, 0, k);
        this.curl(arm, grip.curl, dt);
      } else this.curl(arm, rest, dt);
      if (arm.amount > 0.01) bones.grab(pose, arm.side, arm.at, arm.aim, arm.pole, arm.amount);
    });
  }

  /** Sips, bites and pages in turn, with pauses between. */
  private rhythm(dt: number, hold?: Hold): void {
    const then = hold?.then;
    this.chewing -= dt;
    if (!then || this.talking > 0) this.busyTo = 0;
    else {
      this.busyFor -= dt;
      if (this.busyFor < 0) {
        if (this.busyTo && this.act.hands === 'eat') this.chewing = 2 + this.rng.next() * 1.5;
        this.busyTo = this.busyTo ? 0 : 1;
        const [least, most] = this.busyTo ? then.stay : then.every;
        this.busyFor = least + this.rng.next() * (most - least);
      }
    }
    this.busy += clamp(this.busyTo - this.busy, -1.5 * dt, 1.7 * dt);
  }

  /** Where a grip is right now in the person's own space, and which way the hand points. */
  private spot(on: Frame, grip: Grip, out: Float32Array, aim: Float32Array, o: number): void {
    const { act } = this;
    const { bones, stance } = this.person;
    const [x, y, z] = grip.at;
    const own = bones.rest[4]! / this.average[4]!;
    if (on === 'hips' || on === 'chest' || on === 'head') {
      const bone = on === 'hips' ? BONE.pelvis : BONE[on];
      const c = bone * 3;
      const { at, turn } = bones;
      rotate(
        out,
        0,
        turn,
        bone * 4,
        (x - this.average[c]!) * own,
        (y - this.average[c + 1]!) * own,
        (z - this.average[c + 2]!) * own,
      );
      for (let k = 0; k < 3; k++) out[k]! += at[c + k]!;
      mul(aim, o, turn, bone * 4, grip.aim, 0);
      return;
    }
    out[0] = x * own;
    out[1] = y;
    out[2] = z * own;
    if (on === 'desk') {
      const [edge, top] = act.desk ?? [0.32, 0.76];
      out[1] = top / stance.scale + y;
      out[2] = edge / stance.scale + z;
    } else if (act.hands === 'panel' && act.wall) {
      out[2] = (act.wall - 0.17) / stance.scale;
    }
    aim.set(grip.aim, o);
  }

  /** What hands do while they are there: keys, strokes, stirring. */
  private motion(i: number, out: Float32Array): void {
    const { act, clock } = this;
    const s = i === 0 ? 1 : -1;
    switch (act.hands) {
      case 'keys': {
        // From key to key, with pauses.
        const t = clock * 1.7 + i * 7.3;
        const hop = Math.floor(t);
        const part = smooth((t - hop) * 2.2);
        const spot = (n: number, k: number) => wobble(n * 3.1 + k * 17.7 + i * 5.3);
        out[0]! += 0.045 * (spot(hop, 0) + (spot(hop + 1, 0) - spot(hop, 0)) * part);
        out[2]! += 0.03 * (spot(hop, 1) + (spot(hop + 1, 1) - spot(hop, 1)) * part);
        out[1]! += 0.012 * Math.sin(part * Math.PI);
        break;
      }
      case 'bench':
        if (i === 1) {
          // Strokes of the tool.
          const at = Math.sin(clock * 0.31 + 2 * Math.sin(clock * 0.13));
          out[2]! += 0.03 * Math.sin(clock * 5.2) * clamp(at * 3, 0.15, 1);
          out[0]! += 0.012 * Math.sin(clock * 5.2 + 0.6) + 0.04 * Math.sin(clock * 0.21);
        }
        break;
      case 'iron':
        if (i === 1) {
          out[0]! += 0.16 * Math.sin(clock * 1.5) - 0.03;
          out[2]! += 0.05 * Math.sin(clock * 0.75);
        }
        break;
      case 'broom': {
        // Strokes along the floor, both hands together.
        const a = clock * 2.6;
        out[2]! += 0.1 * Math.sin(a) + 0.02;
        out[0]! += 0.05 * Math.sin(a) + 0.05 * Math.sin(clock * 0.5);
        break;
      }
      case 'wash': {
        const a = clock * 6.5 + i * Math.PI;
        out[0]! += s * 0.012 * Math.sin(a * 0.5);
        out[2]! += 0.03 * Math.sin(a);
        out[1]! += 0.01 * Math.cos(a);
        break;
      }
      case 'stir':
        if (i === 1) {
          out[0]! += 0.045 * Math.cos(clock * 3.4);
          out[2]! += 0.045 * Math.sin(clock * 3.4);
        }
        break;
      case 'tablet':
        if (i === 1) {
          out[0]! += 0.03 * wobble(Math.floor(clock * 0.9));
          out[1]! += 0.02 * Math.max(0, Math.sin(clock * 2.1)) - 0.01;
        }
        break;
      case 'panel':
        out[0]! += 0.09 * wobble(Math.floor(clock * 0.45 + i * 0.5) + i * 9);
        out[1]! += 0.11 * wobble(Math.floor(clock * 0.45 + i * 0.5) + 40 + i * 9);
        break;
      default:
        break;
    }
  }

  private curl(arm: Arm, to: Curl, dt: number): void {
    const k = close(9, dt);
    const wanted = CURLS[to];
    for (let i = 0; i < 15; i++) arm.curl[i]! += (wanted[i]! - arm.curl[i]!) * k;
    arm.closed += ((CLOSED[to] ?? 0) - arm.closed) * k;
  }

  private fingers(near: boolean): void {
    const { pose } = this.person;
    const typing = this.act.hands === 'keys';
    this.arms.forEach((arm, side) => {
      arm.side.fingers.forEach((bone, i) => {
        const [x, y, z] = arm.axes[i]!;
        let a = arm.curl[i]!;
        if (typing && near && i < 12 && i % 3 === 0) {
          a += 0.22 * Math.max(0, Math.sin(this.clock * (9 + i * 0.7) + i * 2.1 + side * 4)) ** 3;
        }
        about(pose.turn, bone * 4, x, y, z, a);
        if (i % 3 === 0 && arm.closed > 0.01) {
          about(Q4, 0, ...arm.palm, arm.spread[i / 3]! * arm.closed);
          mul(pose.turn, bone * 4, pose.turn, bone * 4, Q4, 0);
        }
      });
    });
  }

  /** Lids, lips and mood. */
  private face(dt: number): void {
    const { person } = this;
    this.blink -= dt;
    if (this.blink < -0.17)
      this.blink = this.rng.next() < 0.15 ? 0.12 : 1.6 + this.rng.next() * 4.5;
    const shut = this.act.asleep
      ? 1
      : this.blink < 0
        ? Math.sin((-this.blink / 0.17) * Math.PI)
        : 0;
    // Eyes open up a little for whoever they look at; much more, and they would look startled.
    this.eager += ((this.looking || this.talking > 0 ? 1 : 0) - this.eager) * close(4, dt);
    if (this.talking > 0) {
      this.talking -= dt;
      this.syllable -= dt;
      if (this.syllable < 0) {
        this.syllable = 0.07 + this.rng.next() * 0.1;
        this.mouthTo = this.rng.next() < 0.16 ? 0.02 : 0.12 + this.rng.next() * 0.5;
        this.round = this.rng.next();
        if (this.rng.next() < 0.12) this.stressTo = this.rng.next();
        else if (this.rng.next() < 0.3) this.stressTo = 0;
      }
    } else if (this.chewing > 0) this.mouthTo = 0.05 + 0.05 * Math.sin(this.clock * 9);
    else this.mouthTo = this.act.hands === 'eat' && this.busy > 0.7 && this.busyTo ? 0.4 : 0;
    if (this.talking <= 0) this.stressTo = 0;
    this.stress += (this.stressTo - this.stress) * close(9, dt);
    this.mouth += (this.mouthTo - this.mouth) * close(22, dt);
    const m = this.mouth;
    person.show(
      {
        smile: this.content,
        ...this.mood,
        'blink-left': shut,
        'blink-right': shut,
        wide: 0.04 + 0.12 * this.eager,
        'brow-up': (this.mood['brow-up'] ?? 0) + 0.3 * this.stress,
        open: m * 0.62,
        forward: this.round > 0.6 ? m * 0.8 : 0,
        stretch: this.round < 0.3 ? m * 0.28 : 0,
      },
      m,
    );
  }

  /** After `update`: puts the bones where the person stands. */
  place(): void {
    this.person.place();
  }
}

const NOD = [
  [BONE.chest, 0.12],
  [BONE.neck, 0.38],
  [BONE.head, 0.5],
] as const;

const turnTo = (a: number) => a - TAU * Math.round(a / TAU);
/** A number from -1 to 1 that looks random but is always the same. */
const wobble = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return (x - Math.floor(x)) * 2 - 1;
};
