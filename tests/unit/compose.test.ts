/** Unit tests for putting people together (src/render/crew/compose.ts): hair goes under hats and over collars. */
import { describe, expect, it } from 'vitest';
import { drape, tuck } from '../../src/render/crew/compose';
import { UNIT } from '../../src/render/crew/parts';
import { parts } from './support/crew';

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

describe('hair on clothes', () => {
  const tops = {
    shirt: ['suit-long', 'shirt-collar'],
    overall: ['suit', 'stand-collar'],
    coat: ['jacket', 'coat-collar'],
    jacket: ['jacket', 'jacket-collar'],
    'T-shirt': ['tee', 'rib-collar'],
  };

  /** The share of the hair (every 11th corner) that is over 2 mm behind the outside of the clothes. */
  const hidden = (p: Float32Array, n: Float32Array, clothes: number): number => {
    const chest = [0, 1.36 * UNIT, 0];
    const outside: number[] = [];
    let top = 0;
    for (let c = 0; c < clothes * 3; c += 3)
      if (chest.reduce((sum, v, k) => sum + n[c + k]! * (p[c + k]! - v), 0) > 0) {
        outside.push(c);
        top = Math.max(top, p[c + 1]!);
      }
    let count = 0;
    let all = 0;
    for (let h = clothes * 3; h < p.length; h += 33) {
      all++;
      if (p[h + 1]! > top - 0.005 * UNIT) continue;
      let least = (0.03 * UNIT) ** 2;
      let deep = 0;
      for (const c of outside) {
        const [x, y, z] = [p[h]! - p[c]!, p[h + 1]! - p[c + 1]!, p[h + 2]! - p[c + 2]!];
        const d = x * x + y * y + z * z;
        if (d >= least) continue;
        least = d;
        deep = -(x * n[c]! + y * n[c + 1]! + z * n[c + 2]!) / UNIT;
      }
      if (deep > 0.002) count++;
    }
    return count / all;
  };

  for (const [name, worn] of Object.entries(tops))
    for (const style of ['hair-long', 'hair-bob', 'hair-tail'])
      it(`lies on a ${name} (${style})`, () => {
        const pieces = [...worn, style].map((part) => parts.get(part));
        const p = Float32Array.from(pieces.flatMap((part) => Array.from(part.p)));
        const n = Float32Array.from(pieces.flatMap((part) => Array.from(part.n, (v) => v / 127)));
        const { count } = pieces.at(-1)!;
        const clothes = p.length / 3 - count;
        const before = hidden(p, n, clothes);
        drape(p, n, [{ from: 0, count: clothes }], [{ from: clothes, count }]);
        if (style === 'hair-long') expect(before).toBeGreaterThan(0.15);
        expect(hidden(p, n, clothes)).toBeLessThan(0.002);
      });
});
