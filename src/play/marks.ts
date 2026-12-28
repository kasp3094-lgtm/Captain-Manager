/**
 * Places aboard to start from or jump to by name (`?cam=`, tests and screenshots): every room by
 * its id, the stairs and the lift as `<shaft>-deck<N>`, `chair`, in the captain's chair, and `spawn`,
 * where a new game begins.
 */
import { chairIn, type Chair } from '../ship/chair';
import type { Place, ShipMap } from '../ship/map';
import type { Routes } from '../ship/routes';
import { heading } from '../crew/spots';

export interface Mark {
  readonly place: Place;
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Degrees: clockwise on the plan from starboard; and downwards. */
  readonly yaw: number;
  readonly pitch: number;
  /** To sit in. */
  readonly chair?: Chair;
}

export function marksOf(map: ShipMap, routes: Routes): Map<string, Mark> {
  const out = new Map<string, Mark>();
  for (const place of map.places.values()) {
    const [x0, y0, z0, x1, y1] = place.box;
    const middle = [(x0 + x1) / 2, (y0 + y1) / 2] as const;
    if (place.kind === 'passage') {
      out.set(place.id, { place, x: x0 + 2, y: middle[1], z: z0, yaw: 90, pitch: 0 });
      continue;
    }
    const chair = chairIn(place);
    if (chair) {
      const { x, y } = chair.eye;
      const at = routes.grid(place).nearest(x, y, chair.z, 2) ?? [x, y, chair.z];
      const [bx, by, z] = at;
      out.set('chair', { place, x: bx, y: by, z, yaw: chair.yaw, pitch: 0, chair });
    }
    for (const gate of place.gates) {
      if (gate.kind === 'pane') continue;
      const shaft = place.kind !== 'room';
      const name = shaft ? `${place.id}-deck${gate.deck}` : place.id;
      if (out.has(name)) continue;
      // In a shaft: on the way out. In a room: just inside its door, looking in.
      const out_ = gate.a === place.id ? 1 : -1;
      if (shaft) {
        const [x, y] = place.kind === 'lift' ? middle : routes.inside(gate, place);
        const yaw = heading(0, 0, gate.nx * out_, gate.ny * out_);
        out.set(name, { place, x, y, z: gate.z, yaw, pitch: 0 });
      } else {
        const [x, y, z] = routes.inside(gate, place);
        // Across the room, and from a gallery down into it. A long hall is seen along its length.
        const long = x1 - x0 > (y1 - y0) * 1.5 && Math.abs(x - middle[0]) < (x1 - x0) * 0.2;
        const at = [middle[0] + (long ? (x1 - x0) * 0.26 : 0), middle[1]] as const;
        const far = Math.hypot(at[0] - x, at[1] - y);
        const down = (Math.atan2(z - z0, far) * 180) / Math.PI;
        out.set(name, { place, x, y, z, yaw: heading(x, y, ...at), pitch: 4 + down * 0.6 });
      }
    }
  }
  const { startRoom, start } = map.ship;
  const place = map.place(startRoom);
  const [x, y] = start.at;
  out.set('spawn', { place, x, y, z: place.box[2], yaw: start.yaw, pitch: start.pitch });
  return out;
}
