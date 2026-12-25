/**
 * Unit tests for putting people together (src/render/crew/compose.ts): hair goes under hats and over
 * collars, beards move with the face, and arms turn without wringing their sleeves.
 */
import { describe, expect, it } from 'vitest';
import { compose, drape, make, tuck } from '../../src/render/crew/compose';
import { UNIT, type Slot } from '../../src/render/crew/parts';
import { LEFT, Pose, RIGHT, ROLLS, SIDES } from '../../src/render/crew/skeleton';
import { about } from '../../src/render/crew/turns';
import { bones, parts, rest } from './support/crew';

const SKULL = [0, 1.6 * UNIT, 0] as const;

/** Everything in the same grey. */
const plain = Object.fromEntries(
  parts.head.slots.map((slot) => [slot, [128, 128, 128]]),
) as unknown as Record<Slot, readonly [number, number, number]>;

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
  const strands = [at(0.3, 0.9, 0.125), at(2, 0.5, 0.104), at(1, 0.12, 0.125), at(4, 0, 0.13)];
  const p = Float32Array.from([...hat, ...strands].flat());
  tuck(p, { from: 0, count: hat.length }, [{ from: hat.length, count: strands.length }], SKULL);
  const [through, inside, atRim, below] = strands.map((_, i) => reach(p, hat.length + i));

  it('never sticks through it', () => {
    for (const far of [through, atRim]) {
      expect(far).toBeLessThan(0.108);
      expect(far).toBeGreaterThan(0.1);
    }
  });

  it('stays as it is where nothing covers it', () => {
    expect(inside).toBeCloseTo(0.104, 4);
    expect(below).toBeCloseTo(0.13, 4);
  });

  it('leaves the hat alone', () => {
    for (let i = 0; i < hat.length; i++) expect(reach(p, i)).toBeCloseTo(0.11, 4);
  });
});

const cross = (a: number[], b: number[]) =>
  [0, 1, 2].map((k) => a[(k + 1) % 3]! * b[(k + 2) % 3]! - a[(k + 2) % 3]! * b[(k + 1) % 3]!);

describe('every hairstyle under every hat', () => {
  // (The tops of most of them are left off under a hat.)
  const styles = Object.keys(parts.head.parts).filter((name) => /^hair-(?!.*-top$)/.test(name));
  const middle = [0, 1.575, 0.04].map((v) => v * UNIT);

  /** How many corners of the hair are outside the hat's faces, seen from the middle of the skull. */
  function through(hat: string, style: string): number {
    const pieces = [{ part: hat }, { part: style }];
    const { place, looks } = make(parts, { shapes: {}, pieces, tint: plain });
    const { count, levels } = parts.get(hat);
    // What moves with the face, as a beard does, comes before everything else.
    const start = looks.length > 0 ? parts.get(style).count : 0;
    const seen = Float32Array.from(
      { length: (place.length / 4) * 3 },
      (_, i) => place[Math.floor(i / 3) * 4 + (i % 3)]! - middle[i % 3]!,
    );
    // Per face what tells how much of each of its corners a place has in it. If none is negative
    // the place is seen through that face, and if they add up to more than 1 it is farther out.
    const faces: number[] = [];
    for (let f = 0; f < levels[0]!.length; f += 3) {
      const [a, b, c] = [0, 1, 2].map((k) => {
        const from = (start + levels[0]![f + k]!) * 3;
        return Array.from(seen.subarray(from, from + 3));
      }) as [number[], number[], number[]];
      const rows = [cross(b, c), cross(c, a), cross(a, b)];
      const size = a.reduce((sum, v, k) => sum + v * rows[0]![k]!, 0);
      if (Math.abs(size) > 1) faces.push(...rows.flat().map((v) => v / size));
    }
    const row = Float64Array.from(faces);
    let out = 0;
    for (let i = 0; i < seen.length; i += 3) {
      if (i >= start * 3 && i < (start + count) * 3) continue;
      const [x, y, z] = [seen[i]!, seen[i + 1]!, seen[i + 2]!];
      let farthest = Infinity;
      for (let f = 0; f < row.length; f += 9) {
        const a = row[f]! * x + row[f + 1]! * y + row[f + 2]! * z;
        if (a < 0) continue;
        const b = row[f + 3]! * x + row[f + 4]! * y + row[f + 5]! * z;
        if (b < 0) continue;
        const c = row[f + 6]! * x + row[f + 7]! * y + row[f + 8]! * z;
        if (c >= 0) farthest = Math.min(farthest, a + b + c);
      }
      if (farthest < Infinity && farthest > 1) out++;
    }
    return out;
  }

  it.each(['cap', 'beret', 'galley-cap'])(
    'stays inside: %s',
    (hat) => {
      const out = Object.fromEntries(styles.map((style) => [style, through(hat, style)]));
      expect(out).toEqual(Object.fromEntries(styles.map((style) => [style, 0])));
    },
    30_000,
  );
});

describe('a beard', () => {
  it('goes down with the skin under it when the mouth opens', () => {
    const pieces = [{ part: 'head' }, { part: 'hair-beard' }];
    const { solid, face } = compose(parts, { shapes: {}, pieces, tint: plain });
    const place = solid.getAttribute('position').array;
    const before = Float32Array.from(place, (v) => v / UNIT);
    face.show({ open: 0.5 });
    const skin = parts.get('head').count;
    /** How far corner `i` goes down, metres. */
    const fall = (i: number) => before[i * 4 + 1]! - place[i * 4 + 1]! / UNIT;
    const far = (i: number, k: number) =>
      Math.hypot(...[0, 1, 2].map((d) => before[i * 4 + d]! - before[k * 4 + d]!));
    const falls: number[] = [];
    const apart: number[] = [];
    for (let i = skin; i < before.length / 4; i += 7) {
      let under = 0;
      for (let k = 1; k < skin; k++) if (far(i, k) < far(i, under)) under = k;
      falls.push(fall(under));
      apart.push(Math.abs(fall(i) - fall(under)));
    }
    // (The skin's corners are some millimetres apart.)
    expect(Math.max(...falls)).toBeGreaterThan(0.01);
    expect(Math.max(...apart)).toBeLessThan(0.005);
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

describe('an arm that turns about itself', () => {
  const real = rest.length / 3;
  const made = make(parts, {
    shapes: {},
    pieces: [{ part: 'tee' }, { part: 'arms' }],
    tint: plain,
  });
  const corners = made.joints.length / 4;
  /** How far down the left upper arm a corner is at rest: 0 at the shoulder, 1 at the elbow. */
  const from = [0, 1, 2].map((k) => rest[LEFT.upper * 3 + k]!);
  const way = from.map((v, k) => rest[LEFT.lower * 3 + k]! - v);
  const long = Math.hypot(...way);
  const down = (i: number) =>
    way.reduce((sum, v, k) => sum + v * (made.place[i * 4 + k]! / UNIT - from[k]!), 0) / long ** 2;
  /** The bones a corner hangs on, and how much on each. */
  const hangs = (i: number) =>
    [0, 1, 2, 3]
      .map((k) => [made.joints[i * 4 + k]!, made.weights[i * 4 + k]!] as const)
      .filter(([, w]) => w > 0);

  /** Where a corner goes when the left arm is turned about itself, in a turn about that arm. */
  function turned(i: number, angle: number): number {
    const pose = new Pose(real);
    const [x, y, z] = way.map((v) => v / long) as [number, number, number];
    about(pose.turn, LEFT.upper * 4, x, y, z, angle);
    pose.hips.set(rest.subarray(3, 6));
    bones.solve(pose);
    bones.place({ x: 0, y: 0, z: 0, facing: 0, scale: 1 });
    const p = [0, 1, 2].map((k) => made.place[i * 4 + k]! / UNIT);
    const at = [0, 1, 2].map((r) =>
      hangs(i).reduce((sum, [bone, w]) => {
        const row = bones.rows.subarray((bone * 3 + r) * 4, (bone * 3 + r) * 4 + 4);
        return sum + (w / 255) * (row[0]! * p[0]! + row[1]! * p[1]! + row[2]! * p[2]! + row[3]!);
      }, 0),
    );
    const out = (q: number[]) => {
      const d = q.map((v, k) => v - from[k]!);
      const a = d[0]! * x + d[1]! * y + d[2]! * z;
      return [d[0]! - a * x, d[1]! - a * y, d[2]! - a * z] as const;
    };
    const [a, b] = [out(p), out(at)];
    const c = [
      a[1] * b[2] - a[2] * b[1],
      a[2] * b[0] - a[0] * b[2],
      a[0] * b[1] - a[1] * b[0],
    ] as const;
    return Math.atan2(c[0] * x + c[1] * y + c[2] * z, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]);
  }

  it('keeps every corner whole: its shares still add up', () => {
    for (let i = 0; i < corners; i++) {
      const sum = hangs(i).reduce((all, [, w]) => all + w, 0);
      expect(Math.abs(sum - 255), `corner ${i}`).toBeLessThanOrEqual(2);
      for (const [bone] of hangs(i)) expect(bone).toBeLessThan(real + ROLLS * SIDES.length);
    }
  });

  it('turns more and more from the shoulder to the elbow', () => {
    const arm = [LEFT.upper, real, real + 1];
    let [least, most, seen] = [1, 0, 0];
    for (let i = 0; i < corners; i++) {
      // Only what hangs on the arm nearly alone: the chest and the forearm hold back the rest.
      const share = hangs(i).reduce((sum, [bone, w]) => sum + (arm.includes(bone) ? w : 0), 0);
      if (share < 0.95 * 255) continue;
      const t = down(i);
      const far = turned(i, Math.PI / 2) / (Math.PI / 2);
      expect(Math.abs(far - Math.min(1, Math.max(0, t / 0.85))), `corner ${i}`).toBeLessThan(0.1);
      least = Math.min(least, t);
      most = Math.max(most, t);
      seen++;
    }
    expect(seen).toBeGreaterThan(50);
    expect(least).toBeLessThan(0.3);
    expect(most).toBeGreaterThan(0.75);
  });

  it('does the same on the right', () => {
    const helpers = new Set(made.joints.filter((_, k) => made.weights[k]! > 0));
    for (const bone of [RIGHT.upper, real + ROLLS, real + ROLLS + 1])
      expect(helpers).toContain(bone);
  });
});
