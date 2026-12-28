/**
 * What the railgun's automatic loader does, and when: the drum turns to the next slug, the breech
 * opens, the rammer pushes the slug home and, since this is only a drill, fetches it back. Beside it
 * a picker takes slugs out of the racks to the hoist and back. Plain maths: src/render/machines.ts
 * draws it, and the parts are made in art/props/loader.py, which says what the lengths are.
 */

/** Where something is at certain seconds; in between it starts and stops smoothly. */
type Track = readonly (readonly [second: number, value: number])[];

export function along(track: Track, t: number): number {
  let [before, from] = track[0]!;
  if (t <= before) return from;
  for (const [after, to] of track) {
    if (t < after) {
      const k = (t - before) / (after - before);
      return from + (to - from) * k * k * (3 - 2 * k);
    }
    [before, from] = [after, to];
  }
  return from;
}

// ---- Drum, breech and rammer

/** Seconds from one drill to the next, and how the parts move in it: 0 at rest, 1 all the way. */
export const DRILL = 20;
const TURN: Track = [[0, 0], [1.4, 1]]; // prettier-ignore
const BREECH: Track = [[1.7, 0], [2.6, 1], [7.4, 1], [8.3, 0]]; // prettier-ignore
const REACH: Track = [[2.4, 0], [2.8, 1], [7.0, 1], [7.4, 0]]; // prettier-ignore
const RAM: Track = [[2.8, 0], [4.2, 1], [5.7, 1], [7.0, 0]]; // prettier-ignore

export interface LoaderPose {
  /** How far the drum is on its way to the next slug. At 1 it looks as it does at 0. */
  readonly turn: number;
  /** How far the breech is open. */
  readonly breech: number;
  /** How near the rammer's head is to the slug before it pushes. */
  readonly reach: number;
  /** How far the slug has been pushed from the drum into the gun. */
  readonly ram: number;
}

export function loaderAt(time: number): LoaderPose {
  const t = time % DRILL;
  return {
    turn: along(TURN, t) % 1,
    breech: along(BREECH, t),
    reach: along(REACH, t),
    ram: along(RAM, t),
  };
}

export type Beat = 'drum' | 'open' | 'home' | 'back' | 'shut';
/** When in a drill each movement starts that can be heard (its sound is in src/sound/strikes.ts). */
const BEATS: readonly (readonly [number, Beat])[] = [
  [0.02, 'drum'],
  [BREECH[0]![0], 'open'],
  [RAM[0]![0], 'home'],
  [RAM[2]![0], 'back'],
  [BREECH[2]![0], 'shut'],
];

/** What is heard of the loader between two moments (the later one included). */
export function beats(from: number, to: number): Beat[] {
  const heard: Beat[] = [];
  if (to - from > DRILL) return heard;
  for (let round = Math.floor(from / DRILL); round * DRILL <= to; round++)
    for (const [at, beat] of BEATS) {
      const when = round * DRILL + at;
      if (when > from && when <= to) heard.push(beat);
    }
  return heard;
}

// ---- The picker

/** A place as the picker sees it: along its track, out from it, and up from the deck. */
export type Stop = readonly [along: number, out: number, up: number];

/** The places the picker goes to (art/rooms/deck3.py says where they are). */
export interface PickerPlaces {
  /** Where slugs go into the hoist, and come out again. */
  readonly port: Stop;
  /** Two places in the racks that are kept free. */
  readonly homes: readonly [Stop, Stop];
  /** Slugs it only looks at. */
  readonly looks: readonly Stop[];
}

export interface PickerPose {
  readonly x: number;
  readonly up: number;
  /** How far out the tip of the grip is, and the middle of the stage before it. */
  readonly grip: number;
  readonly arm: number;
  /** How far the port's shutter is open. */
  readonly shutter: number;
  /** Where the nose of the slug is that it carries about. */
  readonly slug: Stop;
}

type Doing = 'take' | 'give' | 'look';

/** How far out the grip is when the arm is in: enough to clear the noses with a slug in it. */
export const REST = 0.16;
/** How far the arm's first stage goes for every metre of the grip. */
const STAGE = 0.5;
/** Metres a second along the track and up the mast, and seconds to start and stop. */
const PACE = { along: 0.75, up: 0.45, start: 0.7 };
const OUT = 1.5;
const HOLD = 0.6;
const LOOK = 1.7;

interface Step {
  readonly from: number;
  readonly until: number;
  /** When it has got there. */
  readonly there: number;
  readonly doing: Doing;
  readonly before: Stop;
  readonly at: Stop;
  readonly port: boolean;
  /** Where the slug is before the step. */
  readonly slug: Stop | 'grip';
}

/** One slug goes round for ever: out of the racks, into the hoist, out of it, back into the racks. */
export class Picker {
  /** Seconds until it all begins again. */
  readonly round: number;
  private readonly port: Stop;
  private readonly steps: Step[] = [];

  constructor({ port, homes: [a, b], looks }: PickerPlaces) {
    this.port = port;
    const look = (i: number): [Doing, Stop] => ['look', looks[i % Math.max(1, looks.length)] ?? a];
    const plan: [Doing, Stop][] = [
      ['take', a],
      ['give', port],
      look(0),
      look(1),
      ['take', port],
      ['give', b],
      look(2),
      look(0),
      ['take', b],
      ['give', port],
      look(3),
      ['take', port],
      ['give', a],
      look(2),
      look(1),
    ];
    let time = 0;
    let before = plan.at(-1)![1];
    let slug: Stop | 'grip' = a;
    for (const [doing, at] of plan) {
      const there = time + travel(before, at);
      const until = there + (doing === 'look' ? LOOK : 2 * OUT + HOLD);
      this.steps.push({ from: time, there, until, doing, before, at, port: at === port, slug });
      if (doing === 'take') slug = 'grip';
      if (doing === 'give') slug = at;
      [time, before] = [until, at];
    }
    this.round = time;
  }

  at(time: number): PickerPose {
    const t = time % this.round;
    const step = this.steps.find(({ until }) => t < until) ?? this.steps.at(-1)!;
    const { from, there, until, doing, before, at, port } = step;
    const way = along([[from, 0], [there, 1]], t); // prettier-ignore
    const x = before[0] + (at[0] - before[0]) * way;
    const up = before[2] + (at[2] - before[2]) * way;
    const out =
      doing === 'look'
        ? 0
        : along([[there, 0], [there + OUT, 1], [there + OUT + HOLD, 1], [until, 0]], t); // prettier-ignore
    const grip = REST + (at[1] - REST) * out;
    // The shutter is up before the arm gets to the port, and comes down when the arm has gone.
    const shutter = port
      ? along([[there - 0.7, 0], [there, 1]], t) // prettier-ignore
      : before === this.port
        ? along([[from, 1], [from + 0.7, 0]], t) // prettier-ignore
        : 0;
    const done = doing !== 'look' && t > there + OUT + HOLD / 2;
    const slug = !done ? step.slug : doing === 'take' ? 'grip' : at;
    return {
      x,
      up,
      grip,
      arm: STAGE * (grip - REST),
      shutter,
      slug: slug === 'grip' ? [x, grip, up] : slug,
    };
  }
}

function travel(from: Stop, to: Stop): number {
  const far = Math.max(Math.abs(to[0] - from[0]) / PACE.along, Math.abs(to[2] - from[2]) / PACE.up);
  return far < 1e-6 ? 0.2 : PACE.start + far;
}
