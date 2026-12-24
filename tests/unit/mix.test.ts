/** What the captain hears, as numbers: each room's sounds, near and far, and a line's syllables. */
import { describe, expect, it } from 'vitest';
import { ship, sounds } from '../../src/content/gameContent';
import { EARSHOT, hear, mixOf, syllables } from '../../src/sound/mix';
import { map } from './support/ship';

const ear = { x: 10, y: 10, z: 1.7 };

describe('the sounds of a room', () => {
  it('are known for every place aboard, and none is silent', () => {
    for (const place of map.places.values()) {
      const { steady, size } = mixOf(place, sounds);
      expect(steady.air + steady.hum, place.id).toBeGreaterThan(0);
      expect(size, place.id).toBeGreaterThan(0);
    }
  });

  it('come from the room first, then its type, then the whole ship', () => {
    const levels = {
      everywhere: { hum: 0.1, air: 0.2, size: 0.3 },
      types: { command: { air: 0.5 } },
      rooms: { bridge: { size: 0.9, soft: true } },
    };
    const mix = mixOf(map.place('bridge'), levels);
    expect(mix.steady.hum).toBe(0.1);
    expect(mix.steady.air).toBe(0.5);
    expect(mix.size).toBe(0.9);
    expect(mix.soft).toBe(true);
    expect(mix.chance.dishes).toBe(0);
  });

  it('the reactor is only heard deep in the ship', () => {
    const loud = ship.decks.flatMap(({ deck, rooms }) =>
      rooms
        .filter(({ id }) => map.places.has(id) && mixOf(map.place(id), sounds).steady.reactor > 0)
        .map(() => deck),
    );
    expect(new Set(loud)).toEqual(new Set([4]));
  });
});

describe('something over there', () => {
  it('is fainter further off, and not heard at all beyond earshot', () => {
    const at = (x: number) => hear(ear, 0, { ...ear, x }, true).gain;
    expect(at(10.5)).toBe(1);
    expect(at(12)).toBeLessThan(1);
    expect(at(16)).toBeLessThan(at(12));
    expect(at(10 + EARSHOT + 0.1)).toBe(0);
  });

  it('is on the side it is on, whichever way the captain looks', () => {
    // Looking to starboard (yaw 0), aft (more x) is on the right hand.
    const aft = { ...ear, x: 14 };
    expect(hear(ear, 0, aft, true).pan).toBeGreaterThan(0.5);
    expect(hear(ear, 180, aft, true).pan).toBeLessThan(-0.5);
    expect(hear(ear, 90, aft, true).pan).toBeCloseTo(0);
  });

  it('is dull and faint through a bulkhead', () => {
    const source = { ...ear, x: 13 };
    const [inside, outside] = [true, false].map((same) => hear(ear, 0, source, same));
    expect(outside!.gain).toBeLessThan(inside!.gain / 2);
    expect(outside!.cut).toBeLessThan(1000);
    expect(inside!.cut).toBeGreaterThan(8000);
  });
});

describe('syllables', () => {
  const count = (text: string) => syllables(text, 2).length;

  it('counts them about as people do', () => {
    expect(count('Captain on the bridge!')).toBe(5);
    expect(count('engineering')).toBe(4);
    expect(count('fire')).toBe(1);
    expect(count('Hmm.')).toBe(1);
    expect(count('')).toBe(0);
  });

  it('never overlap, and take about as long as the line shows', () => {
    const parts = syllables('We have a distress call, sir. A trader, the Sable Wren. Orders?', 4);
    for (let i = 1; i < parts.length; i++)
      expect(parts[i]!.at).toBeGreaterThanOrEqual(parts[i - 1]!.at + parts[i - 1]!.long - 1e-9);
    const end = parts.at(-1)!.at + parts.at(-1)!.long;
    expect(end).toBeGreaterThan(3);
    expect(end).toBeLessThan(5);
  });

  it('sink towards the end of a sentence, and rise in a question', () => {
    const said = syllables('They are waiting for us at the station.', 3);
    const asked = syllables('Are they waiting for us at the station?', 3);
    expect(said.at(-1)!.tune).toBeLessThan(said[0]!.tune);
    expect(asked.at(-1)!.tune).toBeGreaterThan(said.at(-1)!.tune);
  });
});
