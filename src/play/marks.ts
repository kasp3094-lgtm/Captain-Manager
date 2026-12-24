/**
 * Places aboard to start from or jump to by name (`?cam=`, tests and screenshots): every room by
 * its id, the stairs and the lift as `<shaft>-deck<N>`, and `spawn`, where a new game begins.
 */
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
        out.set(name, { place, x, y, z, yaw: heading(x, y, ...middle), pitch: 4 });
      }
    }
  }
  const { startRoom, start } = map.ship;
  const place = map.place(startRoom);
  const [x, y] = start.at;
  out.set('spawn', { place, x, y, z: place.box[2], yaw: start.yaw, pitch: start.pitch });
  return out;
}
