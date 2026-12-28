/**
 * What the bridge's displays show (src/render/displays/pictures.ts), drawn on paper that only notes which
 * letters stand where: through a whole day of ordinary traffic, and with everybody an event brings.
 */
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import type { DisplayId } from '../../src/content/displays';
import { events, ship as plan, vessels } from '../../src/content/gameContent';
import { readingsAt, type Met } from '../../src/play/readings';
import { SHEETS } from '../../src/render/displays/displays';
import { Pen } from '../../src/render/displays/pen';
import { array, contact, course, plot, ship } from '../../src/render/displays/pictures';
import { heldIn } from '../../src/sim/contacts';
import { DAY } from '../../src/sim/schedule';
import { expectClear, paper } from './support/paper';

const DRAWN = { plot, contact, array, course, ship } as const;
/** Its letters, with the room between them: a little wider than they are. */
const LETTER = 0.42;

const drawn = (id: DisplayId & keyof typeof DRAWN, total: number, met: Met | null = null) => {
  const [w, h] = SHEETS[id].size;
  const { pen, written } = paper(w, h, LETTER);
  const now = readingsAt(total, { name: plan.name, vessels, readiness: 52, met });
  DRAWN[id](new Pen(pen, w, h), now, 3, () => null);
  return { now, written, w, h };
};
const ids = Object.keys(DRAWN) as (keyof typeof DRAWN)[];
const clock = (total: number) =>
  `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;

describe('the bridge’s displays', () => {
  beforeAll(() => {
    vi.stubGlobal('document', { createElement: () => paper(0, 0).canvas });
  });
  afterAll(() => {
    vi.unstubAllGlobals();
  });

  it.each(ids)('%s: nothing is cut off or lies over anything else, all day long', (id) => {
    for (let total = 0; total < DAY; total += 10) {
      const { written, w, h } = drawn(id, total);
      expect(written.length).toBeGreaterThan(0);
      expectClear(written, w, h, `at ${clock(total)}`);
    }
  });

  it.each(ids)('%s: nor with those whom an event brings', (id) => {
    const total = 8 * 60 + 12;
    for (const event of events)
      for (const [name, situation] of Object.entries(event.situations)) {
        const met = { contacts: heldIn(situation, vessels), since: total };
        const { written, w, h } = drawn(id, total, met);
        expectClear(written, w, h, `in ${event.id}, ${name}`);
      }
  });

  it('the plot names everyone in range beside their sign and in its list', () => {
    const total = 20 * 60;
    const { now, written } = drawn('plot', total);
    expect(now.contacts.length).toBeGreaterThan(1);
    for (const { name } of now.contacts)
      expect(written.filter(({ text }) => text === name)).toHaveLength(2);
  });
});
