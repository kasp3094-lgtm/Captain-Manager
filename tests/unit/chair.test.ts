/** The captain's chair: src/ship/chair.ts, and sitting in it: src/play/captain.ts. */
import { describe, expect, it } from 'vitest';
import { balance, events } from '../../src/content/gameContent';
import { Captain } from '../../src/play/captain';
import { canTake, chairIn } from '../../src/ship/chair';
import { Ground } from '../../src/ship/ground';
import { Routes } from '../../src/ship/routes';
import { map } from './support/ship';

const routes = new Routes(map);
const chairs = [...map.places.values()].flatMap((place) => chairIn(place) ?? []);

describe('the captain’s chair', () => {
  it('stands wherever an event is led from it, and nowhere twice', () => {
    expect(chairs.length).toBeGreaterThan(0);
    const rooms = chairs.map(({ place }) => place.id);
    for (const { trigger } of events) if (trigger.chair) expect(rooms).toContain(trigger.room);
    expect(chairIn(map.place('galley'))).toBeNull();
  });

  for (const chair of chairs) {
    const { place, eye, yaw, z } = chair;
    const looking = (x: number, y: number) => (Math.atan2(eye.x - x, -(eye.y - y)) * 180) / Math.PI;

    it(`can be taken from the floor round it in ${place.id}, by whoever looks at it`, () => {
      const beside = routes.grid(place).nearest(eye.x, eye.y, z, 1.5)!;
      expect(beside).not.toBeNull();
      const [x, y, floor] = beside;
      const at = { x, y, z: floor + 1.65 };
      expect(canTake(chair, at, looking(x, y))).toBe(true);
      expect(canTake(chair, at, looking(x, y) + 180)).toBe(false);
      const far = { x: eye.x + 4, y: eye.y, z: at.z };
      expect(canTake(chair, far, looking(far.x, far.y))).toBe(false);
      const below = { ...at, z: at.z - 3.5 };
      expect(canTake(chair, below, looking(x, y))).toBe(false);
    });

    it(`has the captain look ahead from it in ${place.id}, and get up beside it`, () => {
      const captain = new Captain(new Ground(map), balance.player, map.place(map.ship.startRoom));
      const beside = routes.grid(place).nearest(eye.x, eye.y, z, 1.5)!;
      captain.place(place, ...beside, 90);
      captain.sit(chair, beside);
      expect(captain.chair).toBe(chair);
      expect(captain.eye).toEqual(eye);
      expect(captain.yaw).toBe(yaw);
      expect(captain.footing).toMatchObject({ x: beside[0], y: beside[1], place });

      // They can look about, but not behind them.
      captain.turn(1e5, 1e5);
      const off = ((((captain.yaw - yaw) % 360) + 540) % 360) - 180;
      expect(Math.abs(off)).toBeLessThan(120);
      expect(captain.pitch).toBeLessThan(60);

      captain.rise();
      expect(captain.chair).toBeNull();
      expect(captain.at).toMatchObject({ x: beside[0], y: beside[1], place });
      // From there they can walk away: nothing holds them.
      const from = { ...captain.at };
      for (let turn = 0; turn < 4; turn++) {
        captain.yaw = turn * 90;
        for (let i = 0; i < 60; i++) captain.walk(1 / 60, { ahead: 1, aside: 0, hurry: false });
      }
      expect(Math.hypot(captain.at.x - from.x, captain.at.y - from.y)).toBeGreaterThan(0.2);
    });
  }
});
