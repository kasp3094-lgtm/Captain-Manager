/**
 * Eyes and lids. Every face is shaped differently, and with it how far its eyes stand open. This
 * measures someone's own, and works out how far their lids have to move so that everybody looks
 * awake, nobody looks startled, and every eye shuts all the way. Plain maths.
 */
import { MATERIAL, UNIT, type PartData } from './parts';

/** The lids of the average face, and what moves them. Lengths in metres, up is positive. */
interface Lids {
  /** The corner in the middle of an upper lid's edge, and the one it meets when the eye shuts. */
  readonly upper: number;
  readonly lower: number;
  /** How far the looks "blink" and "wide" move the upper lid. */
  readonly blink: number;
  readonly wide: number;
  /** Between the lids, when nothing moves them. */
  readonly usual: number;
}

/** Someone's own eyes: heights above the middle of the ball, metres. */
export interface Eyes {
  readonly upper: number;
  readonly lower: number;
  /** Half the ball's height. */
  readonly ball: number;
}

/** How much of the difference between their eyes and usual ones is taken away. */
const EVEN = 0.6;
/** An upper lid covers more of the coloured ring than a lower one: its middle is this much up. */
const LIFT = 0.0007;
/** Lids that meet press together a little. */
const PRESS = 0.0003;
/** Upper lids go along when the eyes look up or down: this share of the way, and no further than. */
const ALONG = 0.6;
const LOWEST = -0.0035;
const HIGHEST = 0.0015;
/** Lids move in steps of this, so that a face isn't blended again for nothing. */
const STEP = 0.00025;

const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));

const measured = new WeakMap<PartData, Lids>();

/** Finds the lids by what the look "blink" does to them. */
function lidsOf(head: PartData): Lids {
  const known = measured.get(head);
  if (known) return known;
  const moved = (look: string): Float32Array => {
    const out = new Float32Array(head.count * 3);
    const move = head.moves.get(look);
    for (let i = 0; move && i < move.count; i++)
      for (let k = 0; k < 3; k++)
        out[(move.at ? move.at[i]! : i) * 3 + k] = move.p[k * move.count + i]!;
    return out;
  };
  const blink = moved('blink-left');
  let upper = 0;
  for (let i = 0; i < head.count; i++) if (blink[i * 3 + 1]! < blink[upper * 3 + 1]!) upper = i;
  const down = blink[upper * 3 + 1]!;
  let lower = upper;
  let nearest = Infinity;
  for (let i = 0; i < head.count; i++) {
    let move = 0;
    let far = 0;
    for (let k = 0; k < 3; k++) {
      move += blink[i * 3 + k]! ** 2;
      far += (head.p[i * 3 + k]! - head.p[upper * 3 + k]! - blink[upper * 3 + k]!) ** 2;
    }
    if (move < (0.15 * down) ** 2 && far < nearest) [nearest, lower] = [far, i];
  }
  const lids = {
    upper,
    lower,
    blink: down / UNIT,
    wide: moved('wide')[upper * 3 + 1]! / UNIT,
    usual: (head.p[upper * 3 + 1]! - head.p[lower * 3 + 1]!) / UNIT,
  };
  measured.set(head, lids);
  return lids;
}

/**
 * Measures the eyes of a finished face. `p` holds the corners of everything someone is made of;
 * those of the head and of what is inside it (eyeballs, teeth) start at `headAt` and `insideAt`.
 */
export function eyesOf(
  p: Float32Array,
  head: PartData,
  headAt: number,
  inside: PartData,
  insideAt: number,
): Eyes {
  const { upper, lower } = lidsOf(head);
  const side = Math.sign(head.p[upper * 3]!);
  let top = -Infinity;
  let bottom = Infinity;
  for (let i = 0; i < inside.count; i++) {
    if (inside.material[i] !== MATERIAL.eye || inside.p[i * 3]! * side < 0) continue;
    const y = p[(insideAt + i) * 3 + 1]!;
    top = Math.max(top, y);
    bottom = Math.min(bottom, y);
  }
  const middle = (top + bottom) / 2;
  return {
    upper: (p[(headAt + upper) * 3 + 1]! - middle) / UNIT,
    lower: (p[(headAt + lower) * 3 + 1]! - middle) / UNIT,
    ball: (top - bottom) / 2 / UNIT,
  };
}

export interface LidLook {
  /** How much of the looks "blink" and "wide" to show. */
  readonly blink: number;
  readonly wide: number;
  /** Where the upper lid's edge then is, above the middle of the ball, metres. */
  readonly top: number;
}

/**
 * Where the lids go. `shut`: 0 (open) to 1 (closed); `wide`: how far they are opened on purpose;
 * `up`: how far the eyes look up, radians.
 */
export function lidsFor(
  head: PartData,
  eyes: Eyes,
  shut: number,
  wide: number,
  up: number,
): LidLook {
  const lids = lidsOf(head);
  const own = eyes.upper - eyes.lower;
  const along = clamp(up * eyes.ball * ALONG, LOWEST, HIGHEST);
  const most = Math.round(((lids.usual - own) * EVEN + along + wide * lids.wide) / STEP) * STEP;
  // Never quite shut by looking down alone.
  const raised = Math.max(most, -0.7 * own);
  const lowered = Math.max(0, -raised);
  const blink = lowered + (own + PRESS - lowered) * shut;
  const lift = Math.max(0, raised) * (1 - shut);
  return { blink: -blink / lids.blink, wide: lift / lids.wide, top: eyes.upper + lift - blink };
}

/** How far up the coloured ring sits when they look straight ahead, radians: between their lids. */
export function ringOf(head: PartData, eyes: Eyes): number {
  const top = eyes.upper + (lidsOf(head).usual - (eyes.upper - eyes.lower)) * EVEN;
  return Math.asin(clamp(((top + eyes.lower) / 2 + LIFT) / eyes.ball, -0.5, 0.5));
}
