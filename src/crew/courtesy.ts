/**
 * How the crew treat the captain in passing: how the two will pass each other, where to step aside to, and
 * who salutes and who nods. Pure geometry and rules; life.ts moves the people.
 */
import type { Routine } from '../content/crew';
import type { CrewMember } from '../sim/crew';

export type Greeting = 'salute' | 'nod';

/** Somebody on the move: where they are on the plan, and how fast they go (metres a second). */
export interface Moving {
  readonly x: number;
  readonly y: number;
  readonly vx: number;
  readonly vy: number;
}

/** Slower than this, nobody is going anywhere (metres a second). */
export const STANDING = 0.5;
/** People look this many seconds ahead. */
const FORESIGHT = 1.8;
/** Nearer than this to the captain's middle as they pass, and they'd brush shoulders. */
const BRUSH = 0.88;
/** How far from the captain's line people like to stand while they pass: the first there is floor for. */
const ROOM = [1.05, 0.88, 0.72] as const;
/** The least time it takes to get across in front of the captain, in seconds. */
const ACROSS = 0.8;

/** How far ahead of somebody on the move a point is, and how far to the right of their line. */
export function fromWay(
  from: Moving,
  x: number,
  y: number,
): readonly [ahead: number, right: number] {
  const speed = Math.hypot(from.vx, from.vy) || 1;
  const [fx, fy] = [from.vx / speed, from.vy / speed];
  const [dx, dy] = [x - from.x, y - from.y];
  return [dx * fx + dy * fy, dy * fx - dx * fy];
}

/**
 * How two people pass each other if both keep going as they do: in how many seconds, and how close they
 * come. Null if neither moves, as the other sees it.
 */
export function passing(a: Moving, b: Moving): { when: number; gap: number } | null {
  const [dx, dy] = [b.x - a.x, b.y - a.y];
  const [vx, vy] = [b.vx - a.vx, b.vy - a.vy];
  const speed = Math.hypot(vx, vy);
  if (speed < STANDING) return null;
  const when = -(dx * vx + dy * vy) / speed ** 2;
  return { when, gap: Math.hypot(dx + vx * when, dy + vy * when) };
}

/** Whether the captain, walking on like this, is about to brush past someone. */
export function inTheWay(captain: Moving, who: Moving): boolean {
  if (Math.hypot(captain.vx, captain.vy) < STANDING) return false;
  if (fromWay(captain, who.x, who.y)[0] < 0) return false;
  const pass = passing(captain, who);
  return pass !== null && pass.when > 0 && pass.when < FORESIGHT && pass.gap < BRUSH;
}

/**
 * How far someone has to step, and which way, to leave the captain room to pass: to the side they are on
 * already, if there is `floor`; else across, while there is time. Null: nowhere to go.
 */
export function asideFrom(
  captain: Moving,
  who: { readonly x: number; readonly y: number },
  floor: (x: number, y: number) => boolean,
): readonly [number, number] | null {
  const speed = Math.hypot(captain.vx, captain.vy) || 1;
  const [rx, ry] = [-captain.vy / speed, captain.vx / speed];
  const [ahead, right] = fromWay(captain, who.x, who.y);
  const near = right < 0 ? -1 : 1;
  for (const room of ROOM) {
    if (Math.abs(right) >= room) return [0, 0];
    for (const side of [near, -near]) {
      if (side !== near && ahead < speed * ACROSS) continue;
      const step = side * room - right;
      const clear = [0.35, 0.7, 1].every((part) =>
        floor(who.x + rx * step * part, who.y + ry * step * part),
      );
      if (clear) return [rx * step, ry * step];
    }
  }
  return null;
}

/** Low ranks salute, everybody else nods; and so does whoever has their hands full. */
export function greetingOf(member: CrewMember, { salute }: Routine, free: boolean): Greeting {
  return free && salute.includes(member.group) ? 'salute' : 'nod';
}
