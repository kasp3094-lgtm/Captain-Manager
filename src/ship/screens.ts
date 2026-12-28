/**
 * The bridge's big displays as things the captain can look at: which one is in front of their eyes, and
 * from where it fills the view. Places come from the finished rooms (plan.json).
 */
import type { Eye } from './sight';

/** A display on a wall: the middle of its picture on the plan, z above the room's floor. */
export interface Screen {
  readonly id: string;
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Which way it faces: degrees on the plan (0 starboard, 90 aft). */
  readonly yaw: number;
  readonly w: number;
  readonly h: number;
}

const TURN = Math.PI / 180;
/** How far away it can be offered for a closer look: so many times its width, and a little more. */
const REACH = { times: 0.62, more: 1.7 };

/** Where the eyes look at a display: how far off, and where on it (metres from its middle, right and up). */
function hit(screen: Screen, floor: number, eye: Eye, yaw: number, pitch: number) {
  const nx = Math.sin(screen.yaw * TURN);
  const ny = -Math.cos(screen.yaw * TURN);
  const flat = Math.cos(pitch * TURN);
  const dx = Math.sin(yaw * TURN) * flat;
  const dy = -Math.cos(yaw * TURN) * flat;
  const dz = -Math.sin(pitch * TURN);
  const to = [screen.x - eye.x, screen.y - eye.y, floor + screen.z - eye.z] as const;
  const facing = dx * nx + dy * ny;
  if (facing > -0.05) return null; // from behind, or along it
  const far = (to[0] * nx + to[1] * ny) / facing;
  if (far <= 0) return null;
  const x = dx * far - to[0];
  const y = dy * far - to[1];
  return { far, across: Math.abs(x * ny - y * nx), up: Math.abs(dz * far - to[2]) };
}

/**
 * The display the captain looks at from near enough; `pitch` is positive looking down. Null when there is
 * none.
 */
export function screenAhead(
  screens: readonly Screen[],
  floor: number,
  eye: Eye,
  yaw: number,
  pitch: number,
): Screen | null {
  let best: Screen | null = null;
  let least = Infinity;
  for (const screen of screens) {
    const at = hit(screen, floor, eye, yaw, pitch);
    if (!at || at.far > screen.w * REACH.times + REACH.more || at.far > least) continue;
    if (at.across > screen.w / 2 + 0.1 || at.up > screen.h / 2 + 0.3) continue;
    best = screen;
    least = at.far;
  }
  return best;
}

/**
 * How far from its middle, straight out, the eye has to be for a display to fill `share` of a picture with
 * this vertical field of view (degrees) and shape (width against height).
 */
export function closeUp(screen: Screen, view: number, aspect: number, share: number): number {
  const high = Math.tan((view / 2) * TURN) * share;
  return Math.max(screen.h / 2 / high, screen.w / 2 / (high * aspect));
}
