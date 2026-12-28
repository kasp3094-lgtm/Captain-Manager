/**
 * The captain's chair on the bridge: where it stands, where the captain's eyes are in it, and when it is
 * near enough to sit down. Its place comes from the finished room (plan.json).
 */
import type { Place, Use } from './map';
import type { Eye } from './sight';

export interface Chair {
  readonly place: Place;
  /** Which way it faces: degrees clockwise on the plan from starboard. */
  readonly yaw: number;
  /** The captain's eyes when they sit in it. */
  readonly eye: Eye;
  /** The floor it stands on, above the lowest deck. */
  readonly z: number;
}

/** The furniture it is, and nobody else's. */
export const CHAIR = 'captains_chair';
/** The eyes: this far above the seat, and this far before its middle (metres). */
const EYES = { up: 0.77, ahead: 0.06 };
/** It can be taken from this close, looking at it give or take so many degrees; or from right beside it. */
const REACH = { far: 2.1, near: 1.05, aside: 32, about: 80 };
const TURN = Math.PI / 180;

export const isChair = ({ prop }: Pick<Use, 'prop'>): boolean => prop.split('~')[0] === CHAIR;

/** The captain's chair in a room, if there is one. */
export function chairIn(place: Place): Chair | null {
  const use = place.uses.find(isChair);
  if (!use) return null;
  const z = place.box[2] + use.z;
  return {
    place,
    yaw: use.yaw,
    eye: {
      x: use.x + Math.sin(use.yaw * TURN) * EYES.ahead,
      y: use.y - Math.cos(use.yaw * TURN) * EYES.ahead,
      z: z + (use.seat ?? 0.5) + EYES.up,
    },
    z,
  };
}

/** Whether somebody standing here and looking that way could sit down in it. */
export function canTake(chair: Chair, eye: Eye, yaw: number): boolean {
  const [dx, dy] = [chair.eye.x - eye.x, chair.eye.y - eye.y];
  const far = Math.hypot(dx, dy);
  if (far > REACH.far || Math.abs(eye.z - chair.eye.z) > 0.8) return false;
  const off = Math.abs(((((Math.atan2(dx, -dy) / TURN - yaw) % 360) + 540) % 360) - 180);
  return off < (far < REACH.near ? REACH.about : REACH.aside);
}
