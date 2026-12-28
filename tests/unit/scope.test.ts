/**
 * The scope on the decision screen: src/render/displays/layout.ts, and scope.ts drawn on paper that only
 * notes which letters stand where.
 */
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { events, ship, vessels } from '../../src/content/gameContent';
import { readingsAt } from '../../src/play/readings';
import {
  placeBlocks,
  ringsFor,
  share,
  spread,
  under,
  type Area,
  type Paper,
} from '../../src/render/displays/layout';
import type { Outline } from '../../src/render/displays/readings';
import { Scope } from '../../src/render/displays/scope';
import { heldIn } from '../../src/sim/contacts';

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

describe('what is written beside a sign', () => {
  const paper: Paper = {
    ...{ w: 700, h: 760, round: { x: 350, y: 380, r: 300 } },
    ...{ areas: [], lines: [] },
  };

  it('stands to its right, unless something is there or the scope ends', () => {
    const block = { w: 150, h: 60 };
    const [middle] = placeBlocks([{ ...block, at: [350, 380] }], paper);
    expect(middle!.side).toBe('right');
    expect(middle!.area[0]).toBeGreaterThan(360);
    const [edge] = placeBlocks([{ ...block, at: [600, 380] }], paper);
    expect(edge!.side).toBe('left');
    const areas: Area[] = [[380, 300, 560, 460]];
    const [other] = placeBlocks([{ ...block, at: [350, 380] }], { ...paper, areas });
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
      { ...paper, areas },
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
    const [place] = placeBlocks([{ at: [350, 380], w: 150, h: 60 }], { ...paper, lines: [line] });
    expect(under(place!.area, line)).toBe(0);
  });
});

/** A canvas that only notes the letters put on it and the area they take up. */
function sheet(clientWidth: number, clientHeight: number) {
  const written: { text: string; area: Area }[] = [];
  const state: Record<string, unknown> = {};
  const size = () => Number(/([\d.]+)px/.exec(String(state['font']))![1]);
  // About as wide as the display's letters are.
  const wide = (text: string) => text.length * size() * 0.46;
  const write = (text: string, x: number, y: number) => {
    const { textAlign } = state;
    const back = textAlign === 'right' ? 1 : textAlign === 'center' ? 0.5 : 0;
    const left = x - wide(text) * back;
    written.push({ text, area: [left, y - size() * 0.72, left + wide(text), y] });
  };
  const pen = new Proxy(state, {
    get: (_, key: string) => {
      if (key === 'measureText') return (text: string) => ({ width: wide(text) });
      if (key === 'fillText') return write;
      if (key.startsWith('create')) return () => ({ addColorStop: () => undefined });
      return state[key] ?? (() => undefined);
    },
  });
  const canvas = { clientWidth, clientHeight, width: 0, height: 0, getContext: () => pen };
  return { canvas: canvas as unknown as HTMLCanvasElement, written };
}

/** As long and as high as the ships are. */
const SIZES: Readonly<Record<string, readonly [number, number]>> = {
  patrol: [112, 32],
  'sable-wren': [75, 14],
  runner: [28, 6],
  cutter: [8, 3],
};
const shapes = (model: string): Outline => {
  const [long, high] = SIZES[model] ?? [90, 57];
  return [
    [0, 0],
    [long, 0],
    [long, high],
    [0, high],
  ];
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
      const { canvas, written } = sheet(w, h);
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

      // Everything on the paper, and nothing over anything else.
      written.forEach(({ text, area }, i) => {
        const [left, top, right, bottom] = area;
        expect(left, text).toBeGreaterThanOrEqual(0);
        expect(top, text).toBeGreaterThanOrEqual(0);
        expect(right, text).toBeLessThanOrEqual(w);
        expect(bottom, text).toBeLessThanOrEqual(h);
        for (const other of written.slice(i + 1))
          expect(share(area, other.area), `${text} / ${other.text}`).toBeLessThan(0.08);
      });
    }
  });

  it('shows the ordinary traffic when nothing is the matter', () => {
    const { canvas, written } = sheet(640, 720);
    const now = readingsAt(total, about);
    new Scope(canvas).draw(now, null, 3, () => null);
    const texts = written.map(({ text }) => text);
    expect(now.contacts.length).toBeGreaterThan(0);
    for (const { name } of now.contacts) expect(texts).toContain(name.toUpperCase());
    expect(texts).toContain('40,000 KM');
  });

  it('waits for the page to give it room', () => {
    const { canvas, written } = sheet(0, 0);
    new Scope(canvas).draw(readingsAt(total, about), null, 3, shapes);
    expect(written).toEqual([]);
  });
});
