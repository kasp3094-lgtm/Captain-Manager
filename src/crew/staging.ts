/**
 * Who stands where in a scene: the captain on open floor with some depth to look into, and those
 * with something to say in an arc in front of them, as people stand when they talk. When the captain
 * leads it from their chair, the others stand to either side of what the captain looks at.
 */
import type { Chair } from '../ship/chair';
import type { Grid, Spot3 } from '../ship/grid';
import type { Place } from '../ship/map';
import { clearBetween, type Eye } from '../ship/sight';

export interface Stage {
  readonly at: Spot3;
  /** Where the captain faces: degrees clockwise on the plan from starboard. */
  readonly yaw: number;
  /** A place for each of the others, the middle of the arc first. */
  readonly people: readonly Spot3[];
}

/** The captain is moved at most this far. */
const REACH = 5;
/** How far away people stand to talk, and how far apart, seen from the captain (degrees). */
const TALK = [1.75, 1.95, 1.6];
const APART = 27;
/** Nobody stands closer to anyone else than this, or in a doorway. */
const ELBOWS = 0.72;
const DOORWAY = 0.95;
const TURN = Math.PI / 180;
/** Before the captain's chair: degrees off its line to either side, and metres away. The first two frame the
 * large display ahead without hiding it; the next two show beside them. */
const COUNCIL = [
  [26, 2.2],
  [38, 3.1],
  [58, 2.35],
  [84, 2.2],
] as const;
/** The nearest floor may be this far from there. */
const GIVE = 0.45;

/**
 * Places to stand before the captain's chair, the best first: to port and to starboard in turn, wherever
 * there is floor and the captain can see whoever stands there.
 */
export function councilFor({ place, eye, yaw }: Chair, grid: Grid, from: Spot3): Spot3[] {
  const reach = grid.reachable(from);
  const out: Spot3[] = [];
  for (const [aside, far] of COUNCIL)
    for (const side of [-1, 1]) {
      const a = (yaw + side * aside) * TURN;
      const at = [eye.x + Math.sin(a) * far, eye.y - Math.cos(a) * far] as const;
      const spot = grid.nearest(at[0], at[1], from[2], GIVE, (x, y) => reach(x, y, from[2]));
      if (!spot || out.some((one) => Math.hypot(one[0] - spot[0], one[1] - spot[1]) < ELBOWS))
        continue;
      if (clearBetween(place, eye, { x: spot[0], y: spot[1], z: spot[2] + 1.55 })) out.push(spot);
    }
  return out;
}

/** Where to put `count` people and the captain, who is at `from`; null if there is no room. */
export function stageFor(
  place: Place,
  grid: Grid,
  from: Spot3,
  count: number,
  others: readonly Eye[],
): Stage | null {
  const start = grid.nearest(...from, 1.5) ?? from;
  const reach = grid.reachable(start);
  const spots = [...grid.squares()].filter(
    ([x, y, z]) =>
      Math.abs(z - start[2]) < 0.3 &&
      Math.hypot(x - from[0], y - from[1]) < REACH &&
      reach(x, y, z) &&
      !place.gates.some(
        (gate) =>
          gate.kind !== 'pane' &&
          Math.abs(gate.z - z) < 1 &&
          Math.hypot(gate.x - x, gate.y - y) < DOORWAY,
      ),
  );
  const free = (x: number, y: number, z: number, taken: readonly Spot3[]) =>
    others.every((one) => Math.abs(one.z - z) > 1 || Math.hypot(one.x - x, one.y - y) > ELBOWS) &&
    taken.every((one) => Math.hypot(one[0] - x, one[1] - y) > ELBOWS);
  let best: Stage | null = null;
  let most = -Infinity;
  const every = Math.max(1, Math.floor(spots.length / 160));
  for (let i = 0; i < spots.length; i += every) {
    const at = spots[i]!;
    if (!free(...at, [])) continue;
    const eye = { x: at[0], y: at[1], z: at[2] + 1.6 };
    for (let yaw = 0; yaw < 360; yaw += 22.5) {
      const people: Spot3[] = [];
      for (let k = 0; k < count; k++) {
        // The middle first, then to either side in turn.
        const side = count % 2 === 0 ? k + 1 : k;
        const step = Math.ceil(side / 2) * (side % 2 === 0 ? -1 : 1);
        const a = (yaw + (step - (count % 2 === 0 ? Math.sign(step) * 0.5 : 0)) * APART) * TURN;
        for (const far of TALK) {
          const x = at[0] + Math.sin(a) * far;
          const y = at[1] - Math.cos(a) * far;
          if (grid.node(x, y, at[2]) < 0 || !free(x, y, at[2], people)) continue;
          if (!clearBetween(place, eye, { x, y, z: at[2] + 1.35 })) continue;
          people.push([x, y, at[2]]);
          break;
        }
      }
      const moved = Math.hypot(at[0] - from[0], at[1] - from[1]);
      const score = people.length * 10 + Math.min(6, depth(place, at, yaw)) * 0.5 - moved * 0.35;
      if (score > most) {
        most = score;
        best = { at, yaw, people };
      }
    }
  }
  return best && best.people.length === count ? best : null;
}

/** How far it is from someone to the wall they face. */
function depth({ box: [x0, y0, , x1, y1] }: Place, [x, y]: Spot3, yaw: number): number {
  const dx = Math.sin(yaw * TURN);
  const dy = -Math.cos(yaw * TURN);
  const tx = dx > 0 ? (x1 - x) / dx : dx < 0 ? (x0 - x) / dx : Infinity;
  const ty = dy > 0 ? (y1 - y) / dy : dy < 0 ? (y0 - y) / dy : Infinity;
  return Math.min(tx, ty);
}
