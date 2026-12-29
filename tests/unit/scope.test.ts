/**
 * The scope on the decision screen: src/render/displays/layout.ts, and scope.ts drawn on paper that only
 * notes which letters stand where.
 */
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { events, ship, vessels } from '../../src/content/gameContent';
import { readingsAt } from '../../src/play/readings';
import {
  apart,
  placeBlocks,
  ringsFor,
  share,
  spread,
  under,
  type Area,
  type Paper,
} from '../../src/render/displays/layout';
import type { Outline, ShipLines } from '../../src/render/merge';
import { Scope } from '../../src/render/displays/scope';
import { heldIn } from '../../src/sim/contacts';
import { expectClear, paper } from './support/paper';

describe('the rings of a scope', () => {
  it('stand at round figures, with the farthest contact well inside the last', () => {
    expect(ringsFor(17800)).toEqual({ step: 5000, count: 4 });
    expect(ringsFor(600)).toEqual({ step: 200, count: 4 });
    expect(ringsFor(160)).toEqual({ step: 50, count: 4 });
    expect(ringsFor(40)).toEqual({ step: 10, count: 5 });
    expect(ringsFor(1)).toEqual({ step: 0.5, count: 4 });
    for (let km = 0.3; km < 50000; km *= 1.13) {
      const { step, count } = ringsFor(km);
      expect(step * count).toBeGreaterThanOrEqual(km * 1.1);
      expect(step * count).toBeLessThan(km * 2.3);
    }
  });
});

describe('signs at the same place', () => {
  it('lie side by side, around where they belong', () => {
    const far = [300, 40] as const;
    const spots = spread([[100, 100], far, [104, 100]], 48);
    expect(spots[1]).toEqual(far);
    expect(spots[2]![0] - spots[0]![0]).toBeCloseTo(48);
    expect((spots[0]![0] + spots[2]![0]) / 2).toBeCloseTo(102);
  });
});

describe('names in a row', () => {
  const clear = (at: readonly number[], wide: readonly number[], gap: number) =>
    [...at.keys()]
      .sort((a, b) => at[a]! - at[b]!)
      .every((i, k, order) => {
        const next = order[k + 1];
        if (next === undefined) return true;
        return at[next]! - at[i]! - (wide[i]! + wide[next]!) / 2 >= gap - 1e-9;
      });

  it('stay where they belong as long as there is room', () => {
    const words = [
      { at: 100, wide: 60 },
      { at: 300, wide: 80 },
    ];
    expect(apart(words, [0, 400], 10)).toEqual([100, 300]);
  });

  it('make room for each other, and never leave the row', () => {
    const words = [380, 20, 390, 30, 200].map((at) => ({ at, wide: 70 }));
    const at = apart(words, [0, 400], 10);
    const wide = words.map((word) => word.wide);
    expect(clear(at, wide, 10)).toBe(true);
    expect(Math.min(...at)).toBeGreaterThanOrEqual(35);
    expect(Math.max(...at)).toBeLessThanOrEqual(365);
    expect(at[4]).toBe(200);
  });
});

describe('what is written beside a sign', () => {
  const page: Paper = {
    ...{ w: 700, h: 760, round: { x: 350, y: 380, r: 300 } },
    ...{ areas: [], lines: [] },
  };

  it('stands to its right, unless something is there or the scope ends', () => {
    const block = { w: 150, h: 60 };
    const [middle] = placeBlocks([{ ...block, at: [350, 380] }], page);
    expect(middle!.side).toBe('right');
    expect(middle!.area[0]).toBeGreaterThan(360);
    const [edge] = placeBlocks([{ ...block, at: [600, 380] }], page);
    expect(edge!.side).toBe('left');
    const areas: Area[] = [[380, 300, 560, 460]];
    const [other] = placeBlocks([{ ...block, at: [350, 380] }], { ...page, areas });
    expect(share(other!.area, areas[0]!)).toBe(0);
  });

  it('never covers what is written beside another', () => {
    const block = { w: 170, h: 80 };
    const signs = [
      [350, 380],
      [330, 330],
      [378, 330],
    ] as const;
    const areas = signs.map(([x, y]): Area => [x - 17, y - 17, x + 17, y + 17]);
    const places = placeBlocks(
      signs.map((at) => ({ ...block, at })),
      { ...page, areas },
    );
    places.forEach(({ area }, i) => {
      for (const other of [...places.slice(i + 1).map((one) => one.area), ...areas])
        expect(share(area, other)).toBe(0);
    });
  });

  it('keeps off lines', () => {
    const line = [
      [350, 380],
      [600, 380],
    ] as const;
    const [place] = placeBlocks([{ at: [350, 380], w: 150, h: 60 }], { ...page, lines: [line] });
    expect(under(place!.area, line)).toBe(0);
  });
});

/** As long, wide and high as the ships are. */
const SIZES: Readonly<Record<string, readonly [number, number, number]>> = {
  patrol: [131, 54, 22],
  'sable-wren': [74, 18, 11],
  runner: [29, 15, 6],
  cutter: [8, 3, 3],
};
const box = (long: number, across: number): Outline => [
  [0, 0],
  [long, 0],
  [long, across],
  [0, across],
];
const shapes = (model: string): ShipLines => {
  const [long, wide, high] = SIZES[model] ?? [90, 57, 40];
  return { side: box(long, high), above: box(long, wide) };
};

describe('the scope', () => {
  beforeAll(() => {
    vi.stubGlobal('document', { fonts: { load: () => Promise.resolve([]) } });
    vi.stubGlobal('devicePixelRatio', 1);
    vi.stubGlobal('getComputedStyle', () => ({ fontSize: '16px' }));
  });
  afterAll(() => {
    vi.unstubAllGlobals();
  });

  const situations = events.flatMap((event) =>
    Object.entries(event.situations).map(([name, situation]) => ({ name, situation })),
  );
  const about = { name: ship.name, vessels, readiness: 50 };
  const total = 8 * 60 + 12;

  it.each(situations)('says who is where: $name', ({ situation }) => {
    const met = { contacts: heldIn(situation, vessels), since: total };
    for (const [w, h] of [
      [640, 720],
      [844, 949],
    ] as const) {
      const { canvas, written } = paper(w, h);
      new Scope(canvas).draw(readingsAt(total, { ...about, met }), situation, 3, shapes);
      const texts = written.map(({ text }) => text);
      expect(texts).toContain(ship.name.toUpperCase());
      expect(texts).toContain(situation.ours.toUpperCase());
      for (const { ship: id, note } of situation.contacts) {
        expect(texts).toContain(vessels.others.find((one) => one.id === id)!.name.toUpperCase());
        expect(texts).toContain(note.toUpperCase());
      }
      for (const { text } of situation.lines) expect(texts).toContain(text.toUpperCase());
      expect(texts).toContain('0812');

      expectClear(written, w, h);
    }
  });

  it('shows the ordinary traffic when nothing is the matter', () => {
    const { canvas, written } = paper(640, 720);
    const now = readingsAt(total, about);
    new Scope(canvas).draw(now, null, 3, () => null);
    const texts = written.map(({ text }) => text);
    expect(now.contacts.length).toBeGreaterThan(0);
    for (const { name } of now.contacts) expect(texts).toContain(name.toUpperCase());
    expect(texts).toContain('40,000 KM');
  });

  it('waits for the page to give it room', () => {
    const { canvas, written } = paper(0, 0);
    new Scope(canvas).draw(readingsAt(total, about), null, 3, shapes);
    expect(written).toEqual([]);
  });
});
