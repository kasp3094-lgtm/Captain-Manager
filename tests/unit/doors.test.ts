/** The ship's doors and its lift: when they open, shut and move. */
import { describe, expect, it } from 'vitest';
import { Doors } from '../../src/ship/doors';
import { Lift } from '../../src/ship/lift';
import { besides, ShipMap } from '../../src/ship/map';
import { ship } from '../../src/content/gameContent';
import { map, plan } from './support/ship';

const bridge = map.gates.find((gate) => gate.kind === 'door' && gate.a === 'bridge')!;

function wait(thing: { update(dt: number): void }, seconds: number) {
  for (let t = 0; t < seconds; t += 1 / 60) thing.update(1 / 60);
}

describe('hatches', () => {
  const walker = { x: bridge.x, y: bridge.y, z: bridge.z, yaw: 0, speed: 2 };
  /** Someone in front of the bridge door, `far` metres out, walking `toward` it or along the wall. */
  const outside = (far: number, toward: boolean) => {
    const out = toward ? -1 : 1;
    const [fx, fy] = toward ? [bridge.nx * out, bridge.ny * out] : [bridge.ny, bridge.nx];
    const yaw = (Math.atan2(fx, -fy) * 180) / Math.PI;
    return { ...walker, x: bridge.x + bridge.nx * far, y: bridge.y + bridge.ny * far, yaw };
  };

  it('open for someone walking up, and shut behind them', () => {
    const doors = new Doors(map);
    expect(doors.passable(bridge)).toBe(false);
    doors.approach([bridge], outside(1.4, true));
    wait(doors, 0.9);
    expect(doors.passable(bridge)).toBe(true);
    expect(doors.share(bridge)).toBe(1);
    wait(doors, 3);
    expect(doors.share(bridge)).toBe(0);
  });

  it('turn their wheel before they slide, and lock again', () => {
    const doors = new Doors(map);
    expect(doors.wheel(bridge)).toBe(0);
    doors.ask(bridge);
    wait(doors, 0.15);
    expect(doors.wheel(bridge)).toBeGreaterThan(0.5);
    expect(doors.share(bridge)).toBe(0);
    wait(doors, 0.75);
    expect(doors.wheel(bridge)).toBe(1);
    wait(doors, 3);
    expect(doors.wheel(bridge)).toBe(0);
  });

  it('have room in the wall to slide into, clear of the next opening', () => {
    // A leaf is as wide as its opening and moves over by all but 2 cm of that.
    const tight = map.gates
      .filter((gate) => gate.kind === 'door')
      .map((gate) => ({ gate, room: besides(gate, map.gates)[gate.slide < 0 ? 0 : 1] }))
      .filter(({ gate, room }) => room < gate.width);
    expect(tight.map(({ gate, room }) => `${gate.a}/${gate.b} ${room.toFixed(2)}`)).toEqual([]);
  });

  it('stay shut for someone walking past, or on another deck', () => {
    const doors = new Doors(map);
    doors.approach([bridge], outside(1.4, false));
    doors.approach([bridge], { ...outside(0.5, true), z: bridge.z - 3.5 });
    wait(doors, 0.6);
    expect(doors.share(bridge)).toBe(0);
  });

  it('stay shut while the room behind is not there yet, and say when they slide', () => {
    const slid: string[] = [];
    let ready = false;
    const doors = new Doors(
      map,
      () => ready,
      (gate, opening) => slid.push(`${gate.a} ${opening ? 'opens' : 'shuts'}`),
    );
    doors.ask(bridge);
    wait(doors, 0.5);
    expect(slid).toEqual([]);
    ready = true;
    doors.ask(bridge);
    wait(doors, 4);
    expect(slid).toEqual(['bridge opens', 'bridge shuts']);
  });

  it('are always open where there is no door', () => {
    const arch = map.gates.find((gate) => gate.kind === 'arch')!;
    expect(new Doors(map).passable(arch)).toBe(true);
  });
});

describe('the lift', () => {
  /** On a ship of its own: the car moves its place on the map. */
  const aboard = () => {
    const own = new ShipMap(ship, plan);
    const events: string[] = [];
    const lift = new Lift(own, 'lift', {
      travel: (moving) => events.push(moving ? 'sets off' : 'stops'),
    });
    const door = (deck: number) => own.gates.find((g) => g.a === 'lift' && g.deck === deck)!;
    return { own, lift, door, events };
  };

  it('comes when called, opens there, and shuts again', () => {
    const { lift, door, events } = aboard();
    lift.put(4);
    lift.call(1);
    wait(lift, 1);
    expect(lift.moving).toBe(true);
    expect(lift.passable(door(1))).toBe(false);
    for (let t = 0; t < 10 && lift.moving; t += 1 / 60) lift.update(1 / 60);
    wait(lift, 1);
    expect(lift.moving).toBe(false);
    expect(events).toEqual(['sets off', 'stops']);
    expect(lift.passable(door(1))).toBe(true);
    expect(lift.passable(door(2))).toBe(false);
    wait(lift, 4);
    expect(lift.share(door(1))).toBe(0);
  });

  it('takes its place on the map along, and never moves with its doors open', () => {
    const { own, lift, door } = aboard();
    lift.put(4);
    lift.call(4);
    wait(lift, 1);
    expect(lift.passable(door(4))).toBe(true);
    lift.go(2);
    for (let t = 0; t < 10 && (lift.moving || lift.doors < 1); t += 1 / 60) {
      lift.update(1 / 60);
      expect(own.place('lift').box[2]).toBeCloseTo(lift.z, 6);
      if (lift.z !== own.floorOf(4) && lift.moving) expect(lift.doors).toBe(0);
    }
    expect(own.deckAt(lift.z)).toBe(2);
    expect(lift.passable(door(2))).toBe(true);
  });

  it('does not turn back for a call on the way', () => {
    const { lift } = aboard();
    lift.put(4);
    lift.go(1);
    wait(lift, 1);
    lift.call(4);
    wait(lift, 8);
    expect(lift.deck).toBe(1);
  });
});
