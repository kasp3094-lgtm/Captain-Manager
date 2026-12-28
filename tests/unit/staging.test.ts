/** Where people stand in a scene. */
import { describe, expect, it } from 'vitest';
import { events } from '../../src/content/gameContent';
import { councilFor, stageFor } from '../../src/crew/staging';
import { chairIn } from '../../src/ship/chair';
import { Routes } from '../../src/ship/routes';
import { clearBetween } from '../../src/ship/sight';
import { map } from './support/ship';

const routes = new Routes(map);

/** The rooms where scenes happen: every event's own, and the hangar for the boarding party. */
const rooms = new Set([...events.map((event) => event.trigger.room), 'hangar', 'ready-room']);

describe('staging a scene', () => {
  for (const room of rooms)
    for (const count of [1, 2, 3, 4])
      it(`finds a place for ${count} and the captain in ${room}`, () => {
        const place = map.place(room);
        const door = place.gates.find((gate) => gate.kind === 'door' || gate.kind === 'arch')!;
        const from = routes.inside(door, place);
        const grid = routes.grid(place);
        const stage = stageFor(place, grid, from, count, [])!;
        expect(stage).not.toBeNull();
        expect(stage.people).toHaveLength(count);
        const [x, y, z] = stage.at;
        expect(Math.hypot(x - from[0], y - from[1])).toBeLessThan(5);
        const eye = { x, y, z: z + 1.6 };
        const ahead = [
          Math.sin((stage.yaw * Math.PI) / 180),
          -Math.cos((stage.yaw * Math.PI) / 180),
        ];
        stage.people.forEach(([px, py, pz], i) => {
          expect(grid.node(px, py, pz)).toBeGreaterThanOrEqual(0);
          const far = Math.hypot(px - x, py - y);
          expect(far).toBeGreaterThan(1.5);
          expect(far).toBeLessThan(2.1);
          // In front of the captain, in plain view, and not in each other's way.
          expect(((px - x) * ahead[0]! + (py - y) * ahead[1]!) / far).toBeGreaterThan(0.6);
          expect(clearBetween(place, eye, { x: px, y: py, z: pz + 1.35 })).toBe(true);
          for (const [ox, oy] of stage.people.slice(i + 1))
            expect(Math.hypot(px - ox, py - oy)).toBeGreaterThan(0.7);
        });
      });

  it('keeps away from people already standing there', () => {
    const place = map.place('bridge');
    const grid = routes.grid(place);
    const from = routes.inside(
      place.gates.find((gate) => gate.kind === 'door')!,
      place,
    );
    const first = stageFor(place, grid, from, 2, [])!;
    const others = first.people.map(([x, y, z]) => ({ x, y, z }));
    const second = stageFor(place, grid, from, 2, others)!;
    for (const [x, y] of [second.at, ...second.people])
      for (const one of others) expect(Math.hypot(one.x - x, one.y - y)).toBeGreaterThan(0.7);
  });
});

describe('a scene led from the captain’s chair', () => {
  const place = map.place('bridge');
  const chair = chairIn(place)!;
  const grid = routes.grid(place);
  const door = place.gates.find((gate) => gate.kind === 'door')!;
  const spots = councilFor(chair, grid, routes.inside(door, place));
  /** Degrees off the captain's line ahead, to starboard or (minus) to port. */
  const aside = ([x, y]: readonly [number, number, number]) => {
    const yaw = (Math.atan2(x - chair.eye.x, -(y - chair.eye.y)) * 180) / Math.PI;
    return ((((yaw - chair.yaw) % 360) + 540) % 360) - 180;
  };

  it('has room for as many as any event calls there', () => {
    const most = Math.max(
      ...events.map(({ trigger, summon }) => (trigger.room === place.id ? summon.length : 0)),
    );
    expect(spots.length).toBeGreaterThanOrEqual(Math.max(6, most));
  });

  it('puts people where the captain sees them from the chair, to port and starboard in turn', () => {
    spots.forEach((spot, i) => {
      const [x, y, z] = spot;
      expect(clearBetween(place, chair.eye, { x, y, z: z + 1.55 }), `spot ${i}`).toBe(true);
      expect(grid.node(x, y, z)).toBeGreaterThanOrEqual(0);
      const far = Math.hypot(x - chair.eye.x, y - chair.eye.y);
      expect(far).toBeGreaterThan(1.6);
      expect(far).toBeLessThan(3.6);
      for (const [ox, oy] of spots.slice(i + 1))
        expect(Math.hypot(x - ox, y - oy)).toBeGreaterThan(0.7);
    });
    expect(Math.sign(aside(spots[0]!))).toBe(-Math.sign(aside(spots[1]!)));
  });

  it('leaves the captain a view of the large display ahead', () => {
    for (const spot of spots) expect(Math.abs(aside(spot))).toBeGreaterThan(17);
  });
});
