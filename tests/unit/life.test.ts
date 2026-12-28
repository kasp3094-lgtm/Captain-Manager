/** The crew's day on the real ship: who is where and when, and how they get there. */
import { describe, expect, it } from 'vitest';
import { minutes } from '../../src/content/crew';
import { balance, crew, ship } from '../../src/content/gameContent';
import { CrewLife, type CaptainAt, type CrewView } from '../../src/crew/life';
import { heading } from '../../src/crew/spots';
import { Routes } from '../../src/ship/routes';
import { buildRoster } from '../../src/sim/crew';
import { DAY, blockAt, dayPlan } from '../../src/sim/schedule';
import { map } from './support/ship';

const routes = new Routes(map);
const roster = buildRoster(crew, ship);
const RATE = balance.time.minutesPerSecond;
const tuning = { ...balance.crew, minutesPerSecond: RATE };

function startAt(time: string, seed = 7, onDoor?: (gate: { id: string }) => void) {
  const now = minutes(time);
  const life = new CrewLife(map, routes, roster.members, crew.routine, tuning, now, seed, onDoor);
  return { life, now };
}

/** Steps of crew time, in seconds: a few frames' worth. */
const STEP = 0.1;

/** Runs the crew for `span` ship minutes; calls `each` after every step. */
function run(
  life: CrewLife,
  from: number,
  span: number,
  each?: (now: number) => void,
  captain: CaptainAt | null | (() => CaptainAt) = null,
): number {
  let now = from;
  for (let t = 0; t < span / (RATE * STEP) - 1e-9; t++) {
    now += RATE * STEP;
    life.update(STEP, now, typeof captain === 'function' ? captain() : captain);
    each?.(now);
  }
  return now;
}

function blockOf(person: CrewView, now: number) {
  const day = Math.floor(now / DAY);
  return blockAt(dayPlan(person.member, crew.routine, day), now - day * DAY);
}

describe('spots', () => {
  const { life } = startAt('07:50');

  it('has every post there is a billet for', () => {
    const missing = roster.members
      .filter(({ post, station }) => post && !life.spots.in(station).some((s) => s.kind === post))
      .map(({ billet, post, station }) => `${billet}: no ${post} in ${station}`);
    expect([...new Set(missing)]).toEqual([]);
  });

  it('has a bunk for everyone', () => {
    const missing = roster.members
      .filter(
        ({ berth }) => berth && !life.spots.in(berth.room).some((spot) => spot.bunk === berth.rack),
      )
      .map(({ id, berth }) => `${id}: ${berth!.room} ${berth!.rack}`);
    expect(missing).toEqual([]);
  });

  it('has room to eat, wash and relax wherever the routine sends people', () => {
    const { routine } = crew;
    const count = (room: string, job: 'eat' | 'wash' | 'leisure') =>
      life.spots.in(room).filter((spot) => spot.jobs.has(job)).length;
    for (const room of new Set(Object.values(routine.mess)))
      expect(count(room, 'eat'), room).toBeGreaterThan(3);
    for (const room of new Set(Object.values(routine.heads)))
      expect(count(room, 'wash'), room).toBeGreaterThan(1);
    for (const rooms of Object.values(routine.leisure))
      for (const room of Object.keys(rooms))
        if (room !== 'berthing') expect(count(room, 'leisure'), room).toBeGreaterThan(0);
  });
});

describe('crew life', () => {
  it('starts everyone in the room their plan of the day says, at a spot of their own', () => {
    const { life, now } = startAt('07:50');
    for (const person of life.people) {
      expect(person.settled, person.member.id).toBe(true);
      expect(person.space, person.member.id).toBe(blockOf(person, now).room);
    }
    // Nobody stands, sits or lies where someone else is.
    const crowded: string[] = [];
    life.people.forEach((a, i) => {
      for (const b of life.people.slice(i + 1))
        if (Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) < 0.3)
          crowded.push(`${a.member.id} and ${b.member.id} in ${a.space}`);
    });
    expect(crowded).toEqual([]);
  });

  it('puts whoever has a post at it', () => {
    const { life } = startAt('09:30');
    const elsewhere = life.people
      .filter((person) => person.activity === 'duty' && person.member.post)
      .filter((person) => person.spot?.kind !== person.member.post)
      .map((person) => `${person.member.billet} at ${person.spot?.kind}`);
    expect(elsewhere).toEqual([]);
  });

  it('starts the day over for a loaded game, with whoever an event needs where it needs them', () => {
    const { life, now } = startAt('07:50');
    run(life, now, 20);
    const loaded = minutes('13:20');
    const id = roster.members.find((member) => member.named)!.id;
    life.restart(loaded, new Map([[id, 'hangar']]));
    for (const person of life.people) {
      expect(person.settled, person.member.id).toBe(true);
      const room = person.member.id === id ? 'hangar' : blockOf(person, loaded).room;
      expect(person.space, person.member.id).toBe(room);
    }
    // Waiting there until let go.
    run(life, loaded, 15);
    expect(life.person(id)!.space).toBe('hangar');
    life.dismiss(id);
    const later = run(life, loaded + 15, 40);
    expect(life.person(id)!.space).toBe(blockOf(life.person(id)!, later).room);
  });

  /** What everyone does between two times, one line for every pose they take. */
  function poses(from: string, span: number) {
    const { life, now } = startAt(from);
    const seen = new Map<
      string,
      { pose: string; x: number; y: number; z: number; perch: number }[]
    >();
    run(life, now, span, () => {
      for (const { member, pose, x, y, z, perch } of life.people) {
        const past = seen.get(member.id) ?? [];
        const next = { pose: perch === null ? pose : 'edge', x, y, z, perch: perch ?? 0 };
        if (past.at(-1)?.pose === next.pose) past[past.length - 1] = next;
        else seen.set(member.id, [...past, next]);
      }
    });
    return [...seen.values()];
  }

  it('gets people out of their bunks by way of the edge, not standing on the mattress', () => {
    const risers = poses('05:30', 60).filter(([first]) => first!.pose === 'lie');
    const up = risers.filter((past) => past.length > 1);
    expect(up.length).toBeGreaterThan(8);
    for (const [, edge, stand] of up) {
      expect(edge!.pose).toBe('edge');
      expect(['stand', 'walk']).toContain(stand?.pose ?? 'stand');
    }
  });

  it('gets them into their bunks the same way, sitting at the height of the mattress', () => {
    const down = poses('21:30', 100).filter(
      (past) => past.at(-1)!.pose === 'lie' && past.length > 1,
    );
    expect(down.length).toBeGreaterThan(8);
    for (const past of down) {
      const [edge, bed] = past.slice(-2);
      expect(edge!.pose).toBe('edge');
      expect(Math.hypot(edge!.x - bed!.x, edge!.y - bed!.y)).toBeCloseTo(0.28, 1);
      expect(edge!.z + edge!.perch).toBeCloseTo(bed!.z, 1);
    }
  });

  it('lets bunkmates take turns: nobody climbs in or out through somebody else', () => {
    // The end of the night, bedtime, and a watch that gets up for midnight.
    for (const [from, span] of [
      ['05:30', 60],
      ['21:30', 100],
      ['23:15', 30],
    ] as const) {
      const { life, now } = startAt(from);
      let climbs = 0;
      const through: string[] = [];
      run(life, now, span, () => {
        const edge = life.people.filter((person) => person.perch !== null);
        climbs += edge.length;
        for (const one of edge)
          for (const other of life.people) {
            if (other === one || other.space !== one.space || other.pose === 'lie') continue;
            if (Math.hypot(other.x - one.x, other.y - one.y) < 0.35)
              through.push(`${one.member.id} ${other.member.id} ${other.pose} in ${one.space}`);
          }
      });
      expect(climbs, from).toBeGreaterThan(10);
      expect([...new Set(through)], from).toEqual([]);
    }
  });

  it('changes the watch at 0800: the new watch takes over the bridge', () => {
    const { life, now } = startAt('07:50');
    const onBridge = () =>
      life.people.filter(
        (person) => person.settled && person.space === 'bridge' && person.activity === 'duty',
      );
    expect(onBridge().some((person) => person.member.watch === 'A')).toBe(true);
    // An hour on: later, those off watch are between one pastime and the next.
    const later = run(life, now, 60);
    const watch = onBridge();
    expect(watch.length).toBeGreaterThan(2);
    for (const person of watch)
      expect(['C', 'day'], person.member.id).toContain(person.member.watch);
    // Most are where their plan says; the rest are on their way there, or to what comes next.
    const there = life.people.filter(
      (person) => person.settled && person.space === blockOf(person, later).room,
    );
    expect(there.length / life.people.length).toBeGreaterThan(0.8);
  });

  it('walks on clear floor, through doors that were asked to open', () => {
    let asked = new Set<string>();
    const { life, now } = startAt('07:50', 7, (gate) => asked.add(gate.id));
    let samples = 0;
    let clear = 0;
    let stairs = 0;
    const spaces = new Map(life.people.map((person) => [person.member.id, person.space]));
    const shut: string[] = [];
    let before = new Set<string>();
    run(life, now, 40, () => {
      for (const person of life.people) {
        if (person.pose !== 'walk') continue;
        const place = map.place(person.space);
        const grid = routes.grid(place);
        samples++;
        if (grid.nearest(person.x, person.y, person.z, 0.3)) clear++;
        if (place.kind === 'stairs') stairs++;
        const was = spaces.get(person.member.id)!;
        if (was !== person.space) {
          const gate = map.gates.find(
            (one) =>
              ((one.a === was && one.b === person.space) ||
                (one.b === was && one.a === person.space)) &&
              Math.hypot(one.x - person.x, one.y - person.y) < 1.5,
          );
          if (!gate) shut.push(`${person.member.id}: ${was} to ${person.space}`);
          else if (gate.kind === 'door' && !before.has(gate.id) && !asked.has(gate.id))
            shut.push(gate.id);
        }
        spaces.set(person.member.id, person.space);
      }
      before = asked;
      asked = new Set();
    });
    expect(samples).toBeGreaterThan(2000);
    expect(stairs).toBeGreaterThan(50);
    expect(clear / samples).toBeGreaterThan(0.9);
    expect(shut).toEqual([]);
  });

  it('never jumps: nobody moves faster than they can walk', () => {
    const { life, now } = startAt('15:50');
    const at = new Map(life.people.map((p) => [p, [p.x, p.y, p.z] as const]));
    const jumps: string[] = [];
    run(life, now, 30, () => {
      for (const person of life.people) {
        const [x, y, z] = at.get(person)!;
        const gone = Math.hypot(person.x - x, person.y - y, person.z - z);
        if (gone > 0.42)
          jumps.push(`${person.member.id} ${gone.toFixed(2)} m, ${person.pose} in ${person.space}`);
        at.set(person, [person.x, person.y, person.z]);
      }
    });
    expect(jumps).toEqual([]);
  });

  it('turns to whoever they talk to', () => {
    const { life, now } = startAt('09:30');
    // Someone standing who stays put for the next while.
    const person = life.people.find(
      (p) => p.pose === 'stand' && blockOf(p, now).to > (now % DAY) + 30,
    )!;
    const point = { x: person.x - 2, y: person.y + 0.5 };
    life.attend(person.member.id, point, 5, true);
    run(life, now, 1);
    expect(person.attention?.speaking).toBe(true);
    const off = person.yaw - heading(person.x, person.y, point.x, point.y);
    expect(Math.abs(((off + 540) % 360) - 180)).toBeLessThan(2);
    run(life, now + 1, 2.2);
    expect(person.attention?.speaking).not.toBe(true);
  });

  it('is the same every time for the same seed', () => {
    const a = startAt('11:20', 3);
    const b = startAt('11:20', 3);
    run(a.life, a.now, 20);
    run(b.life, b.now, 20);
    expect(a.life.people.map((p) => [p.space, p.x, p.y])).toEqual(
      b.life.people.map((p) => [p.space, p.x, p.y]),
    );
  });
});

describe('making way for the captain', () => {
  const PACE = balance.player.walkSpeed;
  const SPOT = { x: 0, y: 0 };
  const far = (a: { x: number; y: number }, b: { x: number; y: number }) =>
    Math.hypot(a.x - b.x, a.y - b.y);

  /** A captain in a space who walks straight on, a step every time they are asked where they are. */
  function strider(space: string, x: number, y: number, z: number, way: number) {
    const a = (way * Math.PI) / 180;
    const at = { place: { id: space }, x, y, z };
    return {
      at,
      next: () => {
        at.x += Math.sin(a) * PACE * STEP;
        at.y -= Math.cos(a) * PACE * STEP;
        return { ...at };
      },
    };
  }

  /** The first person who fits, however long it takes. */
  function wait(life: CrewLife, from: number, fits: (person: CrewView) => boolean) {
    let at = from;
    for (let i = 0; i < 900; i++) {
      const person = life.people.find(fits);
      if (person) return { person, at };
      at = run(life, at, RATE * STEP);
    }
    throw new Error('nobody like that');
  }

  /** On their way along a passage, with room to spare on every side and nobody else about. */
  const strolls = (life: CrewLife) => (person: CrewView) =>
    person.pose === 'walk' &&
    person.speed > 1 &&
    map.place(person.space).kind === 'passage' &&
    person.x > 34 &&
    person.x < 60 &&
    Math.abs(person.y - 8.5) < 0.9 &&
    Math.abs(Math.sin((person.yaw * Math.PI) / 180)) > 0.99 &&
    !life.people.some(
      (one) => one !== person && one.space === person.space && far(one, person) < 5,
    );

  it('steps out of the way when the captain walks towards them, and then walks on', () => {
    for (const seed of [1, 2, 3, 4, 5]) {
      const { life, now } = startAt('07:55', seed);
      const { person, at } = wait(life, now, strolls(life));
      // Head on, from eight metres away.
      const { x, y, z, yaw } = person;
      const a = (yaw * Math.PI) / 180;
      const from = [x + Math.sin(a) * 8, y - Math.cos(a) * 8] as const;
      const captain = strider(person.space, from[0], from[1], z, yaw + 180);
      let least = Infinity;
      let greeting: string | null = null;
      const later = run(
        life,
        at,
        4 * RATE,
        () => {
          least = Math.min(least, far(person, captain.at));
          greeting ??= person.greeting;
        },
        captain.next,
      );
      expect(least, person.member.id).toBeGreaterThan(0.7);
      expect(greeting, person.member.id).toBe(
        crew.routine.salute.includes(person.member.group) ? 'salute' : 'nod',
      );
      const { x: stood } = person;
      run(life, later, 3 * RATE);
      expect(Math.abs(person.x - stood), person.member.id).toBeGreaterThan(2);
      expect(person.greeting).toBeNull();
    }
  });

  it('turns to the captain to salute, and stands still for it', () => {
    const { life, now } = startAt('07:55', 3);
    const { person, at } = wait(
      life,
      now,
      (one) => strolls(life)(one) && crew.routine.salute.includes(one.member.group),
    );
    const { x, y, z, yaw } = person;
    const a = (yaw * Math.PI) / 180;
    const captain = strider(person.space, x + Math.sin(a) * 8, y - Math.cos(a) * 8, z, yaw + 180);
    let saluted = 0;
    let where = SPOT;
    run(
      life,
      at,
      4 * RATE,
      () => {
        if (person.greeting !== 'salute') return;
        if (saluted > 0) expect(far(person, where)).toBeLessThan(0.2);
        where = { x: person.x, y: person.y };
        saluted++;
        const off = person.yaw - heading(person.x, person.y, captain.at.x, captain.at.y);
        if (far(person, captain.at) > 1.5)
          expect(Math.abs(((off + 540) % 360) - 180)).toBeLessThan(60);
      },
      captain.next,
    );
    expect(saluted * STEP).toBeGreaterThan(1);
    expect(saluted * STEP).toBeLessThan(3);
  });

  it('walks round a captain who just stands there', () => {
    const { life, now } = startAt('07:50');
    const { person, at } = wait(life, now, strolls(life));
    const { x, y, z, yaw, space } = person;
    const a = (yaw * Math.PI) / 180;
    const captain = { place: { id: space }, x: x + Math.sin(a) * 4, y: y - Math.cos(a) * 4, z };
    let least = Infinity;
    run(life, at, 8 * RATE, () => (least = Math.min(least, far(person, captain))), captain);
    expect(least).toBeGreaterThan(0.6);
    // Past them, whatever greeting that took.
    expect((person.x - captain.x) * Math.sin(a)).toBeGreaterThan(0.5);
  });

  it('has those standing about take a step aside, and go back when the captain has passed', () => {
    const { life, now } = startAt('19:40', 2);
    // Which way the captain could walk right through where someone stands; there is room beside it.
    const through = (one: CrewView) => {
      const { x, y, z } = one;
      const grid = routes.grid(map.place(one.space));
      return [0, 90, 180, 270].find((way) => {
        const [fx, fy] = [Math.sin((way * Math.PI) / 180), -Math.cos((way * Math.PI) / 180)];
        const side = [1, -1].some((s) => {
          const [ax, ay] = [x - fy * 1.05 * s, y + fx * 1.05 * s];
          const free = life.people.every((o) => o === one || far(o, { x: ax, y: ay }) > 0.6);
          return free && grid.clear([x, y, z], [ax, ay, z]);
        });
        return side && grid.clear([x - fx * 4.5, y - fy * 4.5, z], [x + fx * 2, y + fy * 2, z]);
      });
    };
    const { person, at } = wait(
      life,
      now,
      (one) =>
        one.settled &&
        one.pose === 'stand' &&
        one.spot?.kind === 'floor' &&
        blockOf(one, now).to > (now % DAY) + 10 &&
        through(one) !== undefined,
    );
    const { x, y, z } = person;
    const way = through(person)!;
    const a = (way * Math.PI) / 180;
    const captain = strider(person.space, x - Math.sin(a) * 4.5, y + Math.cos(a) * 4.5, z, way);
    let least = Infinity;
    const later = run(
      life,
      at,
      2.2 * RATE,
      () => (least = Math.min(least, far(person, captain.at))),
      captain.next,
    );
    expect(least).toBeGreaterThan(0.65);
    run(life, later, 2.5 * RATE);
    expect(far(person, { x, y })).toBeLessThan(0.05);
    expect(person.pose).toBe('stand');
  });

  it('greets through a door that is open, not through a shut one', () => {
    /** How many greet a captain who walks along the passage, from behind its doors. */
    const behindDoors = (open: boolean) => {
      let greeted = 0;
      for (const [time, deck] of [
        ['07:52', 1],
        ['11:35', 2],
        ['15:55', 2],
        ['15:55', 3],
      ] as const) {
        const { life, now } = startAt(time, deck);
        life.open = () => open;
        const passage = map.place(`passage-${deck}`);
        const captain = strider(passage.id, 25, 8.5, passage.box[2], 90);
        const doors = passage.gates.filter((gate) => gate.kind === 'door');
        const rooms = new Set(doors.flatMap((gate) => [gate.a, gate.b]));
        rooms.delete(passage.id);
        const before = new Set<CrewView>();
        const look = () => {
          for (const person of life.people)
            if (!person.greeting) before.delete(person);
            else if (!before.has(person)) {
              before.add(person);
              if (rooms.has(person.space)) greeted++;
            }
        };
        run(life, now, 11 * RATE, look, captain.next);
      }
      return greeted;
    };
    expect(behindDoors(false)).toBe(0);
    expect(behindDoors(true)).toBeGreaterThan(0);
  });

  it('greets once, not every time the captain comes by', () => {
    const { life, now } = startAt('12:05', 4);
    // Round and round in the mess, at lunch.
    const { box } = map.place('crew-mess');
    const [cx, cy] = [(box[0] + box[3]) / 2, (box[1] + box[4]) / 2];
    let t = 0;
    const captain = () => {
      t += STEP;
      const a = t * 1.2;
      return {
        place: { id: 'crew-mess' },
        x: cx + Math.cos(a) * 2.5,
        y: cy + Math.sin(a) * 2.5,
        z: box[2],
      };
    };
    const times = new Map<string, number>();
    const greets = new Set<string>();
    run(
      life,
      now,
      40 * RATE,
      () => {
        for (const { member, greeting } of life.people) {
          if (greeting && !greets.has(member.id))
            times.set(member.id, (times.get(member.id) ?? 0) + 1);
          if (greeting) greets.add(member.id);
          else greets.delete(member.id);
        }
      },
      captain,
    );
    expect(times.size).toBeGreaterThan(4);
    expect([...times].filter(([, n]) => n > 1)).toEqual([]);
  });

  it('leaves people be in a scene, and those asleep always', () => {
    const { life, now } = startAt('07:55', 1);
    life.courteous = false;
    const { person, at } = wait(life, now, strolls(life));
    const { x, y, z, yaw } = person;
    const a = (yaw * Math.PI) / 180;
    const captain = strider(person.space, x + Math.sin(a) * 8, y - Math.cos(a) * 8, z, yaw + 180);
    run(life, at, 4 * RATE, () => expect(person.greeting).toBeNull(), captain.next);

    const night = startAt('03:00', 1);
    const asleep = night.life.people.find((one) => one.pose === 'lie')!;
    const by = { place: { id: asleep.space }, x: asleep.x + 1.2, y: asleep.y, z: asleep.z };
    let step = 0;
    run(
      night.life,
      night.now,
      4 * RATE,
      () => expect(asleep.greeting).toBeNull(),
      () => ({ ...by, y: by.y + Math.sin((step += 0.1)) }),
    );
  });
});
