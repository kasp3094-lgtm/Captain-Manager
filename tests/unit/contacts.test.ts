/** Who is out there, and what the bridge's displays are told about them: src/sim/contacts.ts, src/play/readings.ts. */
import { describe, expect, it } from 'vitest';
import type { Traffic } from '../../src/content/vessels';
import { vessels } from '../../src/content/gameContent';
import { readingsAt } from '../../src/play/readings';
import {
  bearingOf,
  closing,
  placeAt,
  placeThen,
  rangeOf,
  spokenBearing,
  trafficAt,
  watched,
  type Contact,
} from '../../src/sim/contacts';

const tug = (track: Traffic['track']): Traffic => ({
  id: 'tug',
  name: 'Tug',
  kind: 'Tug',
  track,
  loud: 0.5,
  seen: [],
});
const near = (contact: Contact | undefined, ahead: number, right: number) => {
  expect(contact!.ahead).toBeCloseTo(ahead);
  expect(contact!.right).toBeCloseTo(right);
};

describe('contacts', () => {
  it('lie clockwise off the bow', () => {
    const [ahead, right] = placeAt(90, 1000);
    expect(right).toBeCloseTo(1000); // to starboard
    expect(ahead).toBeCloseTo(0);
    for (const bearing of [0, 45, 135, 270, 359]) {
      const [a, r] = placeAt(bearing, 12000);
      expect(bearingOf({ ahead: a, right: r })).toBeCloseTo(bearing);
      expect(rangeOf({ ahead: a, right: r })).toBeCloseTo(12000);
    }
    expect(spokenBearing({ ahead: 100, right: 4 })).toBe('002');
    expect(spokenBearing({ ahead: 100, right: -0.1 })).toBe('000'); // not 360
  });

  it('go from one fix to the next by the clock, and are gone before and after', () => {
    const track: Traffic['track'] = [
      ['08:00', 0, 20000],
      ['10:00', 90, 20000],
    ];
    const at = (minute: number) => trafficAt([tug(track)], minute)[0];
    expect(at(7 * 60)).toBeUndefined();
    near(at(8 * 60), 20000, 0);
    near(at(9 * 60), 10000, 10000); // straight across, not round in a circle
    near(at(10 * 60), 0, 20000);
    expect(at(10 * 60 + 1)).toBeUndefined();
    // Ten thousand kilometres an hour back and to starboard.
    expect(at(9 * 60)!.drift[0]).toBeCloseTo(-10000);
    expect(at(9 * 60)!.drift[1]).toBeCloseTo(10000);
  });

  it('may pass by at midnight', () => {
    const track: Traffic['track'] = [
      ['23:00', 0, 4000],
      ['01:00', 180, 4000],
    ];
    const at = (minute: number) => trafficAt([tug(track)], minute)[0];
    near(at(23.5 * 60), 2000, 0);
    near(at(30), -2000, 0);
    expect(at(12 * 60)).toBeUndefined();
  });

  it('come closer until they have passed', () => {
    const track: Traffic['track'] = [
      ['08:00', 0, 7200],
      ['10:00', 180, 7200],
    ];
    const at = (minute: number) => trafficAt([tug(track)], minute)[0]!;
    expect(closing(at(8.5 * 60))).toBeCloseTo(2); // 7200 km an hour are 2 km/s
    expect(closing(at(9.5 * 60))).toBeCloseTo(-2);
    near(placeThen(at(9.5 * 60), 1), 3600, 0); // an hour ago it was as far ahead as it is astern
    near(placeThen(at(8.5 * 60), -1), -3600, 0); // and in an hour it will be
  });

  it('are watched when they are the nearest, or when they matter', () => {
    const contact = (id: string, ahead: number) =>
      ({ id, ahead, right: 0 }) as unknown as Contact;
    const all = [contact('far', 9000), contact('near', -3000), contact('middle', 5000)];
    expect(watched(all, null)!.id).toBe('near');
    expect(watched(all, 'far')!.id).toBe('far');
    expect(watched(all, 'nobody')!.id).toBe('near');
    expect(watched([], null)).toBeNull();
  });
});

describe('what the displays are told', () => {
  const about = { name: 'Ours', vessels, readiness: 50 };
  const wren: Contact = {
    id: 'wren',
    name: 'Wren',
    kind: 'Trader',
    side: 'unknown',
    model: null,
    ahead: 11000,
    right: 0,
    drift: [-600, 0],
    loud: 0,
    seen: [],
  };

  it('is the ordinary traffic, the same every day', () => {
    const names = (total: number) => readingsAt(total, about).contacts.map(({ name }) => name);
    expect(names(8 * 60).length).toBeGreaterThan(0);
    expect(names(8 * 60)).toEqual(names(8 * 60 + 3 * 24 * 60));
  });

  it('never leaves them empty', () => {
    for (let minute = 0; minute < 24 * 60; minute += 10)
      expect(readingsAt(minute, about).watched, `at minute ${minute}`).not.toBeNull();
  });

  it('is first of all whom an event has brought, moving as time goes by', () => {
    const met = { contact: wren, at: 500 };
    const now = readingsAt(530, { ...about, met });
    expect(now.watched!.id).toBe('wren');
    near(now.watched!, 10700, 0); // half an hour closer
    near(now.before(60)[0], 11300, 0);
  });
});
