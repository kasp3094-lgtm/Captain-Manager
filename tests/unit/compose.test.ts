/** Unit tests for putting people together (src/render/crew/compose.ts): hair goes under hats. */
import { describe, expect, it } from 'vitest';
import { tuck } from '../../src/render/crew/compose';
import { UNIT } from '../../src/render/crew/parts';

const SKULL = [0, 1.6 * UNIT, 0] as const;

/** A point `far` metres from the middle of the skull, `up` radians above its level. */
const at = (round: number, up: number, far: number) =>
  [Math.sin(round) * Math.cos(up), Math.sin(up), Math.cos(round) * Math.cos(up)].map(
    (v, k) => SKULL[k]! + v * far * UNIT,
  );

/** How far from the middle of the skull corner `i` is, metres. */
const reach = (p: Float32Array, i: number) =>
  Math.hypot(...SKULL.map((v, k) => p[i * 3 + k]! - v)) / UNIT;

describe('hair under a hat', () => {
  // A round hat of 11 cm, from its rim 0.1 radians above the middle of the skull to the top.
  const hat = [0.1, 0.25, 0.45, 0.65, 0.85, 1.05, 1.25, 1.45].flatMap((up) =>
    Array.from({ length: 30 }, (_, i) => at((i / 30) * 2 * Math.PI, up, 0.11)),
  );
  const strands = [at(0.3, 0.9, 0.125), at(2, 0.5, 0.104), at(1, 0.12, 0.125), at(4, -0.5, 0.14)];
  const p = Float32Array.from([...hat, ...strands].flat());
  tuck(p, { from: 0, count: hat.length }, [{ from: hat.length, count: strands.length }], SKULL);
  const [through, inside, atRim, below] = strands.map((_, i) => reach(p, hat.length + i));

  it('never sticks through it', () => {
    expect(through).toBeLessThan(0.11);
    expect(through).toBeGreaterThan(0.1);
  });

  it('stays as it is where nothing covers it', () => {
    expect(inside).toBeCloseTo(0.104, 4);
    expect(atRim).toBeGreaterThan(0.12);
    expect(below).toBeCloseTo(0.14, 4);
  });

  it('leaves the hat alone', () => {
    for (let i = 0; i < hat.length; i++) expect(reach(p, i)).toBeCloseTo(0.11, 4);
  });
});
