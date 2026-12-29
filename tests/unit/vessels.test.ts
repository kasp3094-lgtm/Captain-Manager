/** Our ship as she looks from outside: content/vessels.yaml, its models, and the way they are looked at. */
import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { ship, vessels } from '../../src/content/gameContent';
import { checkVessels } from '../../src/content/vessels';
import { viewOf } from '../../src/play/showcase';
import { mission } from '../../src/play/pad';
import type { GameEvent } from '../../src/sim/events';

describe('the ship from outside', () => {
  it('points out parts that are worked from rooms aboard', () => {
    expect(checkVessels(vessels, ship)).toEqual([]);
    const wrong = structuredClone(vessels);
    wrong.ours.parts[0]!.room = 'ballroom';
    wrong.ours.parts[1]!.id = wrong.ours.parts[0]!.id;
    expect(checkVessels(wrong, ship)).toHaveLength(2);
  });

  it('gives everybody we meet a name of their own', () => {
    const wrong = structuredClone(vessels);
    wrong.others[0]!.id = wrong.ours.model;
    expect(checkVessels(wrong, ship)).toHaveLength(1);
  });

  it('knows the model of every ship that passes by, and when she does', () => {
    const wrong = structuredClone(vessels);
    const [first, second, third] = wrong.traffic;
    first!.id = second!.id;
    second!.model = 'a-ship-nobody-made';
    third!.track[1][0] = third!.track[0][0];
    expect(checkVessels(wrong, ship)).toHaveLength(3);
  });

  it('has a course that starts today and goes on from stop to stop', () => {
    const { stops } = vessels.orders.leg;
    const late = structuredClone(vessels);
    late.orders.leg.stops[0]![1] = 0.5;
    expect(checkVessels(late, ship)).toHaveLength(1);
    const back = structuredClone(vessels);
    back.orders.leg.stops[stops.length - 1]![1] = 0.1;
    expect(checkVessels(back, ship)).toHaveLength(1);
  });

  it.each([vessels.ours.model, ...vessels.others.map((one) => one.id)])(
    'has a finished model of %s, with its light',
    (model) => {
      for (const end of ['.bin', '_a.avif', '_b.avif', '_d.avif', '_r.avif'])
        expect(existsSync(`public/assets/ship/outside/${model}${end}`), end).toBe(true);
    },
  );

  it('shows a part from the side it is on', () => {
    const middle = [47, 9, 0] as const;
    const look = (at: readonly [number, number, number], from?: readonly [number, number]) =>
      viewOf({ at, from }, middle, [-1, 13.5], 50, (yaw) => yaw);
    expect(look([45, 5, -10]).yaw).toBeGreaterThan(90); // starboard
    expect(look([35, 3, 10]).yaw).toBeLessThan(90); // port
    expect(look([44, 17, 0]).pitch).toBeGreaterThan(15); // on the roof
    expect(look([57, -4, 0]).pitch).toBeLessThan(0); // underneath
    expect(look([45, 5, -10], [80, 33])).toMatchObject({ yaw: 80, pitch: 33 }); // where it says
  });
});

describe('the current mission', () => {
  const event = { id: 'one', title: 'One', brief: 'What it is about.' } as GameEvent;
  const active = (status: 'called') =>
    ({ event, status, room: ship.startRoom }) as unknown as Parameters<typeof mission>[0]['active'];

  it('is what the captain is wanted for, then what was settled last', () => {
    expect(mission({ active: null, finished: new Set() }, [event], ship)).toBeNull();
    const now = mission({ active: active('called'), finished: new Set() }, [event], ship);
    expect(now).toMatchObject({ title: 'One', brief: 'What it is about.', done: false });
    expect(now!.state).toContain('wanted');
    const after = mission({ active: null, finished: new Set(['one']) }, [event], ship);
    expect(after).toMatchObject({ title: 'One', state: 'Settled', done: true });
  });
});
