/**
 * How the crew treat the captain in passing: whether the two are about to run into each other, where to
 * step aside to, and who salutes and who nods. Pure geometry and rules; life.ts moves the people.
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

/** Slower than this, the captain isn't going anywhere (metres a second). */
export const STANDING = 0.5;
/** People look this many seconds ahead. */
const FORESIGHT = 1.8;
/** Nearer than this to the captain's middle, as they pass, and they'd brush shoulders. */
const BRUSH = 0.88;
/** How far from the captain's line people like to stand while they pass: the first there is room for. */
const ROOM = [1.0, 0.84, 0.7] as const;

/** Ahead of somebody on the move, and to the right of their line, in metres. */
export function fromWay(from: Moving, x: number, y: number): [ahead: number, right: number] {
  const speed = Math.hypot(from.vx, from.vy) || 1;
  const [fx, fy] = [from.vx / speed, from.vy / speed];
  const [dx, dy] = [x - from.x, y - from.y];
  return [dx * fx + dy * fy, dy * fx - dx * fy];
}

/** Whether the captain, walking on like this, is about to brush past someone. */
export function inTheWay(captain: Moving, who: Moving): boolean {
  if (Math.hypot(captain.vx, captain.vy) < STANDING) return false;
  if (fromWay(captain, who.x, who.y)[0] < 0) return false;
  const [dx, dy] = [who.x - captain.x, who.y - captain.y];
  const [vx, vy] = [who.vx - captain.vx, who.vy - captain.vy];
  const closing = vx * vx + vy * vy;
  const when = closing > 1e-6 ? -(dx * vx + dy * vy) / closing : 0;
  if (when < 0 || when > FORESIGHT) return false;
  return Math.hypot(dx + vx * when, dy + vy * when) < BRUSH;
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
      if (side !== near && ahead < speed * 0.8) continue;
      const step = side * room - right;
      const clear = [0.35, 0.7, 1].every((part) =>
        floor(who.x + rx * step * part, who.y + ry * step * part),
      );
      if (clear) return [rx * step, ry * step];
    }
  }
  return null;
}

/** Low ranks salute, everybody else nods; so does whoever sits, works or eats. */
export function greetingOf(member: CrewMember, { salute }: Routine, free: boolean): Greeting {
  return free && salute.includes(member.group) ? 'salute' : 'nod';
}
