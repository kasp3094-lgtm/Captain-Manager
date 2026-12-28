/** The railgun's automatic loader: nothing jumps, nothing is in two places, and it never stops. */
import { describe, expect, it } from 'vitest';
import { along, beats, DRILL, loaderAt, Picker, REST, type Stop } from '../../src/ship/loader';

const FRAME = 1 / 60;

describe('the loader', () => {
  it('moves smoothly from one place to the next', () => {
    const track = [[1, 0], [2, 1], [3, 1], [4, 0]] as const; // prettier-ignore
    expect(along(track, 0)).toBe(0);
    expect(along(track, 1.5)).toBeCloseTo(0.5);
    expect(along(track, 2.5)).toBe(1);
    expect(along(track, 9)).toBe(0);
  });

  it('only pushes a slug through an open breech, from a drum that stands still', () => {
    for (let t = 0; t < DRILL * 2; t += FRAME) {
      const { turn, breech, ram, reach } = loaderAt(t);
      if (ram > 0) expect([turn, reach, breech > 0.95]).toEqual([0, 1, true]);
      if (turn > 0) expect(reach).toBe(0);
    }
  });

  it('is heard once for every thing it does, however long a frame takes', () => {
    const count = (step: number) => {
      const heard: string[] = [];
      for (let t = 0; t < DRILL * 3 - 1e-9; t += step) heard.push(...beats(t, t + step));
      return heard;
    };
    expect(count(FRAME)).toEqual(count(0.5));
    expect(count(0.5)).toHaveLength(15);
    // Back from a break of a minute there isn't a minute's noise to catch up on.
    expect(beats(0, 60)).toEqual([]);
  });
});

describe('the picker', () => {
  const port: Stop = [-1.7, 1.05, 1.05];
  const homes: [Stop, Stop] = [[-0.5, 1, 0.68], [0.8, 1, 1.4]]; // prettier-ignore
  const picker = new Picker({ port, homes, looks: [[0, 1, 1.6], [1.4, 1, 0.2], [-0.9, 1, 0.9], [1, 1, 1.2]] }); // prettier-ignore

  it('never jumps, nor does the slug it carries', () => {
    let last = picker.at(picker.round - FRAME);
    for (let t = 0; t < picker.round * 2; t += FRAME) {
      const now = picker.at(t);
      expect(Math.abs(now.x - last.x)).toBeLessThan(0.04);
      expect(Math.abs(now.up - last.up)).toBeLessThan(0.04);
      expect(Math.abs(now.grip - last.grip)).toBeLessThan(0.02);
      expect(Math.abs(now.shutter - last.shutter)).toBeLessThan(0.05);
      now.slug.forEach((v, i) => expect(Math.abs(v - last.slug[i]!)).toBeLessThan(0.04));
      last = now;
    }
  });

  it('runs along its track with the arm in, and reaches into the port when the shutter is open', () => {
    let last = picker.at(0);
    for (let t = FRAME; t < picker.round; t += FRAME) {
      const now = picker.at(t);
      if (now.x !== last.x) expect(now.grip).toBeCloseTo(REST, 3);
      if (now.x === port[0] && now.grip > REST) expect(now.shutter).toBe(1);
      last = now;
    }
  });

  it('takes the slug to the hoist and puts it back in both places kept free for it', () => {
    const places = new Set<string>();
    for (let t = 0; t < picker.round; t += 0.1) {
      const { slug, grip, x } = picker.at(t);
      if (grip === REST && slug[0] !== x) places.add(slug.join());
    }
    expect([...places].sort()).toEqual([port, ...homes].map((stop) => stop.join()).sort());
  });
});
