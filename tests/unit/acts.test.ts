/** What people do at a table while they eat (src/render/crew/acts.ts), and the tray they eat from. */
import { describe, expect, it } from 'vitest';
import { crew } from '../../src/content/gameContent';
import { actAt } from '../../src/render/crew/acts';
import { carry } from '../../src/render/crew/compose';
import { UNIT } from '../../src/render/crew/parts';
import type { Use } from '../../src/ship/map';
import { parts, rest } from './support/crew';
import { map } from './support/ship';

const seat: Use = { pose: 'sit', prop: 'bench', x: 0, y: 0, z: 0, yaw: 0, desk: [0.2, 0.75] };
/** Everything `actAt` can come up with at a seat. */
const acts = (use: Use) =>
  Array.from({ length: 200 }, (_, i) =>
    actAt(use, 'eat', (topic) => (i * 0.618 + topic.length * 0.37) % 1),
  );

describe('eating', () => {
  it('is done from a tray, where there is room for one', () => {
    const eating = acts({ ...seat, clear: 1 });
    expect(eating.every((act) => act.dish && act.desk)).toBe(true);
    expect(eating.some((act) => act.item === 'fork')).toBe(true);
  });

  it('never with a fork from a bare table', () => {
    for (const use of [seat, { ...seat, desk: undefined }])
      for (const act of acts(use)) {
        expect(act.dish).toBeUndefined();
        expect(act.item).not.toBe('fork');
      }
  });

  it('has room for a tray at most places in every mess', () => {
    for (const room of new Set(Object.values(crew.routine.mess))) {
      const tables = map.place(room).uses.filter((use) => use.pose === 'sit' && use.desk);
      const clear = tables.filter((use) => use.clear);
      expect(clear.length / tables.length, room).toBeGreaterThan(0.6);
    }
  });
});

describe('the tray', () => {
  const at = carry(parts, 'tray', rest, [104, 62, 34], [0, 0.75, 0.4]).getAttribute('position');
  const along = (k: number) =>
    Array.from({ length: at.count }, (_, i) => at.array[i * 4 + k]! / UNIT);

  it('stands on the table where it is put', () => {
    expect(Math.min(...along(1))).toBeCloseTo(0.75, 3);
    expect((Math.min(...along(2)) + Math.max(...along(2))) / 2).toBeCloseTo(0.4, 2);
    expect((Math.min(...along(0)) + Math.max(...along(0))) / 2).toBeCloseTo(0, 2);
  });
});
