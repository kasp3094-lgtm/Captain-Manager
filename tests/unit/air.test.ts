/** The light on people: what kindToSkin does to it, and what it leaves alone. */
import { describe, expect, it } from 'vitest';
import { AIR, kindToSkin } from '../../src/render/air';

/** One lookup: an even part, and slopes along x, y and z that are shares of it. */
const light = (r: number, g: number, b: number): Float32Array =>
  Float32Array.from([1, 0.4, -0.3, 0.2].flatMap((share) => [r * share, g * share, b * share]));
const brightness = (c: ArrayLike<number>) => 0.2126 * c[0]! + 0.7152 * c[1]! + 0.0722 * c[2]!;
const COLOURS: readonly (readonly [number, number, number])[] = [
  [1, 1, 1],
  [0.9, 1, 1.12],
  [1, 0.75, 0.45],
  [0.8, 0.1, 0.05],
];

describe('light on people', () => {
  it('leaves daylight, lamps and red light as they are', () => {
    for (const colour of COLOURS) {
      const air = light(...colour);
      kindToSkin(air);
      expect(Array.from(air)).toEqual(Array.from(light(...colour)));
    }
  });

  it('gives the light of screens some red, and keeps how bright it is', () => {
    const air = light(0.1, 0.5, 0.8);
    kindToSkin(air);
    const before = brightness([0.1, 0.5, 0.8]);
    expect(brightness(air)).toBeCloseTo(before, 5);
    expect(air[0]! / before).toBeCloseTo(0.78, 5);
    // Still blue, only less so; and the same from every side.
    expect(air[2]).toBeGreaterThan(air[1]!);
    expect(air[1]).toBeGreaterThan(air[0]!);
    for (let i = 3; i < AIR; i++)
      expect(air[i]! / air[i % 3]!).toBeCloseTo([1, 0.4, -0.3, 0.2][Math.floor(i / 3)]!, 5);
  });

  it('works on the part of a longer list it is told to', () => {
    const air = Float32Array.from([...light(0.1, 0.5, 0.8), ...light(0.1, 0.5, 0.8)]);
    kindToSkin(air, AIR);
    expect(air[0]).toBeCloseTo(0.1, 5);
    expect(air[AIR]).toBeGreaterThan(0.3);
  });

  it('can stand darkness', () => {
    const air = light(0, 0, 0);
    kindToSkin(air);
    expect(Array.from(air).every((x) => x === 0 || Object.is(x, -0))).toBe(true);
  });
});
