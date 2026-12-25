/** Unit tests for the clocks on the walls (src/render/clocks.ts): their hands show the ship's time. */
import { describe, expect, it } from 'vitest';
import { HANDS, point, type WallClock } from '../../src/render/clocks';

const RADIUS = 0.15;
/** A clock on the starboard wall: it looks to port, and who looks at it has the stern to their right. */
const clock = (ahead = 0): WallClock => [30, 2.4, 1, 180, RADIUS, ahead];

/** Where the tip of a hand is as seen from in front of the clock: right and up, in shares of the radius. */
function tip(hand: 'hour' | 'minute', time: number, dial = clock()): [number, number] {
  const out = new Float32Array(12);
  point(dial, HANDS[hand], time, out);
  const mid = (k: number) => (out[6 + k]! + out[9 + k]!) / 2;
  const long = HANDS[hand].corners[2]![1] * RADIUS;
  return [(mid(0) - dial[0]) / long, (mid(1) - dial[1]) / long];
}
const at = (hours: number, minutes = 0) => hours * 60 + minutes;

function points([right, up]: [number, number], where: [number, number]): void {
  expect(right).toBeCloseTo(where[0], 3);
  expect(up).toBeCloseTo(where[1], 3);
}

describe('a clock on the wall', () => {
  it('goes round once a day: midnight on top, noon at the bottom', () => {
    points(tip('hour', at(0)), [0, 1]);
    points(tip('hour', at(6)), [1, 0]);
    points(tip('hour', at(12)), [0, -1]);
    points(tip('hour', at(18)), [-1, 0]);
  });

  it('shows the minutes with its long hand', () => {
    points(tip('minute', at(7)), [0, 1]);
    points(tip('minute', at(7, 15)), [1, 0]);
    points(tip('minute', at(7, 30)), [0, -1]);
    points(tip('minute', at(7, 45)), [-1, 0]);
  });

  it("can show a port's time: other hours, the same minutes", () => {
    points(tip('hour', at(5), clock(7)), [0, -1]);
    points(tip('minute', at(5, 15), clock(7)), [1, 0]);
  });

  it('reads the same whichever wall it hangs on', () => {
    // On the port wall it looks to starboard, and to the right is the bow.
    const dial: WallClock = [30, 2.4, 6.9, 0, RADIUS, 0];
    points(tip('hour', at(6), dial), [-1, 0]);
    // On the bow wall it looks aft, and to the right is starboard.
    const out = new Float32Array(12);
    point([10, 2.4, 5, 90, RADIUS, 0], HANDS.hour, at(6), out);
    expect((out[8]! + out[11]!) / 2).toBeLessThan(5);
  });

  it('has its hands in front of the dial, not in the wall', () => {
    const out = new Float32Array(12);
    for (const [facing, axis, sign] of [
      [0, 2, -1],
      [90, 0, 1],
      [180, 2, 1],
      [270, 0, -1],
    ] as const) {
      const dial: WallClock = [30, 2.4, 5, facing, RADIUS, 0];
      point(dial, HANDS.minute, at(0), out);
      expect((out[axis]! - dial[axis]) * sign).toBeCloseTo(HANDS.minute.out, 4);
    }
  });
});
