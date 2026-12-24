/** The way to the objective, whom the captain looks at, and what shows through doors. */
import { describe, expect, it } from 'vitest';
import { lookedAt } from '../../src/play/target';
import { Routes } from '../../src/ship/routes';
import type { Spot3 } from '../../src/ship/grid';
import { clearBetween, byNearness } from '../../src/ship/sight';
import { wayTo } from '../../src/ship/wayfinding';
import type { CrewView } from '../../src/crew/life';
import { map } from './support/ship';

const routes = new Routes(map);
/** Just inside the first door of a place. */
const inside = (id: string): Spot3 => {
  const place = map.place(id);
  return routes.inside(
    place.gates.find((gate) => gate.kind !== 'pane')!,
    place,
  );
};
const way = (from: string, to: string, at = inside(from)) =>
  wayTo(map, routes, map.place(from), at, to);

describe('the way to a room', () => {
  it('leads through the doors on the way, the next one first', () => {
    const { ship } = map;
    const [x, y] = ship.start.at;
    const found = way(ship.startRoom, 'bridge', [x, y, map.place(ship.startRoom).box[2]])!;
    expect(found.next!.a).toBe(ship.startRoom);
    expect(found.metres).toBeGreaterThan(10);
    expect(found.metres).toBeLessThan(60);
    expect(found.hint).toBeNull();
    // Out in the passage, the bridge's own door is next.
    expect(way('passage-1', 'bridge')!.next!.a).toBe('bridge');
  });

  it('says how to change decks', () => {
    expect(way('crew-mess', 'bridge')!.hint).toBe('Take the stairs or the lift up to deck 1');
    expect(way('bridge', 'main-engineering')!.hint).toMatch(/down to deck 4$/);
    const stairs = map.place('ladder-fwd');
    const below = stairs.gates.find((gate) => gate.deck === 2)!;
    expect(way('ladder-fwd', 'bridge', routes.inside(below, stairs))!.hint).toBe('Up to deck 1');
    expect(way('lift', 'bridge')).toEqual({
      next: null,
      metres: null,
      hint: 'Take the lift to deck 1',
    });
  });

  it('is over in the room itself, and exists from every room to every other', () => {
    expect(way('bridge', 'bridge')).toEqual({ next: null, metres: 0, hint: null });
    expect(way('bridge', 'no-such-room')).toBeNull();
    for (const place of map.places.values())
      if (place.kind === 'room') expect(way(place.id, 'hangar'), place.id).not.toBeNull();
  });
});

describe('what is near', () => {
  it('puts the room next door before one across the ship', () => {
    const at = inside('crew-mess');
    const order = byNearness(map, map.place('crew-mess'), { x: at[0], y: at[1], z: at[2] + 1.6 });
    const rank = (id: string) => order.findIndex(([one]) => one === id);
    expect(rank('crew-mess')).toBe(0);
    expect(rank('passage-2')).toBeLessThan(rank('galley'));
    expect(rank('galley')).toBeLessThan(rank('main-engineering'));
  });
});

describe('whom the captain looks at', () => {
  const [x, y, z] = inside('crew-mess');
  const eye = { x, y, z: z + 1.65 };
  const person = (patch: Partial<CrewView>) =>
    ({
      x: x + 1.5,
      y,
      z,
      pose: 'stand',
      activity: 'eat',
      space: 'crew-mess',
      ...patch,
    }) as CrewView;

  it('is someone near, in the middle of the picture', () => {
    const one = person({});
    expect(lookedAt([one], map, eye, 90, 0)).toBe(one);
    expect(lookedAt([one], map, eye, 60, 0)).toBeNull();
    expect(lookedAt([one], map, eye, 270, 0)).toBeNull();
    expect(lookedAt([person({ x: x + 4 })], map, eye, 90, 0)).toBeNull();
  });

  it('is the one looked at most directly, and never a sleeper', () => {
    const near = person({ y: y - 0.25 });
    const straight = person({ x: x + 2 });
    expect(lookedAt([near, straight], map, eye, 90, 0)).toBe(straight);
    expect(lookedAt([person({ activity: 'sleep', pose: 'lie' })], map, eye, 90, 30)).toBeNull();
  });
});

describe('a clear line', () => {
  it('is broken by furniture taller than it', () => {
    const place = map.place('crew-mess');
    const [x0, y0, z0, x1, y1] = place.box;
    const tall = place.solids.find(([, , , , , top]) => top - z0 > 1.8)!;
    const cx = (tall[0] + tall[3]) / 2;
    const cy = (tall[1] + tall[4]) / 2;
    const z = z0 + 1.2;
    const from = { x: Math.max(x0, tall[0] - 1), y: cy, z };
    const to = { x: Math.min(x1, tall[3] + 1), y: cy, z };
    expect(clearBetween(place, from, to)).toBe(false);
    expect(
      clearBetween(place, { x: x0 + 0.5, y: y1 - 0.4, z }, { x: x0 + 1, y: y1 - 0.4, z }),
    ).toBe(true);
    expect(cx).toBeGreaterThan(y0);
  });
});
