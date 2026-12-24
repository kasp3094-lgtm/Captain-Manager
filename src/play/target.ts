/** Whom the captain is looking at, close enough to talk to. */
import type { CrewView } from '../crew/life';
import type { ShipMap } from '../ship/map';
import { clearBetween, type Eye } from '../ship/sight';

/** Metres, from eye to eye; and how far beside someone one may look. */
const REACH = 2.7;
const BESIDE = 0.34;

/** `yaw` and `pitch` as the captain's: degrees, down positive. Sleepers are left in peace. */
export function lookedAt(
  people: readonly CrewView[],
  map: ShipMap,
  eye: Eye,
  yaw: number,
  pitch: number,
): CrewView | null {
  const a = (yaw * Math.PI) / 180;
  const b = (pitch * Math.PI) / 180;
  const way = [Math.sin(a) * Math.cos(b), -Math.cos(a) * Math.cos(b), -Math.sin(b)] as const;
  let best: CrewView | null = null;
  let least = BESIDE;
  for (const one of people) {
    if (one.activity === 'sleep') continue;
    const far = Math.hypot(one.x - eye.x, one.y - eye.y);
    if (far > REACH || Math.abs(one.z + 1.6 - eye.z) > 1.3) continue;
    const top = one.pose === 'sit' ? 1.25 : one.pose === 'lie' ? 0.35 : 1.75;
    for (const up of [0.95, 0.8, 0.6, 0.35]) {
      const [dx, dy, dz] = [one.x - eye.x, one.y - eye.y, one.z + top * up - eye.z];
      const along = dx * way[0] + dy * way[1] + dz * way[2];
      if (along < 0.2) continue;
      const beside = Math.hypot(dx - way[0] * along, dy - way[1] * along, dz - way[2] * along);
      if (beside >= least) continue;
      const place = map.places.get(one.space);
      const head = { x: one.x, y: one.y, z: one.z + top * 0.92 };
      if (!place || !clearBetween(place, eye, head)) break;
      least = beside;
      best = one;
    }
  }
  return best;
}
