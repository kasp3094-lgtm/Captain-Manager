/** The big displays: the list of them, where they hang, and looking at one closely. */
import { describe, expect, it } from 'vitest';
import { DISPLAYS, DisplaysSchema, checkDisplays } from '../../src/content/displays';
import { displays } from '../../src/content/gameContent';
import type { ShipPlan } from '../../src/ship/map';
import { closeUp, screenAhead, type Screen } from '../../src/ship/screens';

/** On the forward bulkhead, looking aft; its middle is 2 m above a deck that lies 10 m up. */
const FLOOR = 10;
const EYE = 11.65;
const ahead: Screen = { id: 'view', x: 8, y: 8, z: 2, yaw: 90, w: 5, h: 2 };
/** On the starboard bulkhead, looking to port. */
const beside: Screen = { id: 'array', x: 12, y: 2, z: 2, yaw: 180, w: 3, h: 1.6 };
const look = (x: number, y: number, yaw: number, pitch = 0) =>
  screenAhead([ahead, beside], FLOOR, { x, y, z: EYE }, yaw, pitch)?.id ?? null;

describe('a closer look', () => {
  it('is offered at the display before the captain’s eyes', () => {
    expect(look(11, 8, 270)).toBe('view'); // looking forward
    expect(look(12, 4, 0)).toBe('array'); // looking to starboard
    expect(look(11, 8, 90)).toBeNull(); // looking aft
    expect(look(11, 8, 270, 60)).toBeNull(); // at the deck
    expect(look(11, 8, 270, -50)).toBeNull(); // at the ceiling
  });

  it('is offered from near by, the farther the larger the display is', () => {
    expect(look(12.7, 8, 270)).toBe('view');
    expect(look(13.5, 8, 270)).toBeNull();
    expect(look(12, 5.4, 0)).toBe('array');
    expect(look(12, 6, 0)).toBeNull();
  });

  it('is never offered from behind', () => {
    expect(look(6, 8, 90)).toBeNull();
    expect(look(12, 1, 180)).toBeNull();
  });

  it('chooses the nearest when one hangs before the other', () => {
    const before: Screen = { ...ahead, id: 'plot', x: 9.5 };
    const one = screenAhead([ahead, before], FLOOR, { x: 11, y: 8, z: EYE }, 270, 0);
    expect(one!.id).toBe('plot');
  });

  it('fits the whole display into the picture, whatever its shape', () => {
    const share = 0.8;
    for (const aspect of [16 / 9, 4 / 3, 2.4]) {
      const far = closeUp(ahead, 50, aspect, share);
      const high = 2 * far * Math.tan((25 * Math.PI) / 180);
      expect(ahead.h / high).toBeLessThanOrEqual(share + 1e-9);
      expect(ahead.w / (high * aspect)).toBeLessThanOrEqual(share + 1e-9);
      // One of the two is what decides.
      expect(Math.max(ahead.h / high, ahead.w / (high * aspect))).toBeCloseTo(share);
    }
  });
});

describe('the list of displays', () => {
  const plan = (...rooms: string[][]) =>
    ({
      rooms: Object.fromEntries(
        rooms.map((ids, i) => [`room-${i}`, { screens: ids.map((id) => ({ ...ahead, id })) }]),
      ),
    }) as unknown as ShipPlan;

  it('has every display once, in the order of its number', () => {
    expect(displays.map(({ id }) => id)).toEqual([...DISPLAYS]);
    expect(DisplaysSchema.safeParse([...displays].reverse()).success).toBe(false);
    expect(DisplaysSchema.safeParse(displays.slice(1)).success).toBe(false);
  });

  it('knows of every one that hangs aboard, and finds a place for each', () => {
    expect(checkDisplays(plan([...DISPLAYS]))).toEqual([]);
    expect(checkDisplays(plan(DISPLAYS.slice(0, 3), DISPLAYS.slice(3)))).toEqual([]);
    expect(checkDisplays(plan(DISPLAYS.slice(1)))).toHaveLength(1);
    expect(checkDisplays(plan([...DISPLAYS, 'cinema']))).toHaveLength(1);
  });
});
