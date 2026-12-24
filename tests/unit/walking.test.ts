/** Getting about the real ship: the crew's paths, and the captain's feet on the same ground. */
import { describe, expect, it } from 'vitest';
import { Ground, type Stand } from '../../src/ship/ground';
import { Routes, type End } from '../../src/ship/routes';
import { map } from './support/ship';

const routes = new Routes(map);
const start = map.place(map.ship.startRoom);
const home: End = {
  place: start,
  at: routes.inside(
    start.gates.find((gate) => gate.kind === 'door')!,
    start,
  ),
};

describe('the ship as a map', () => {
  it('has a place for every room anyone can enter', () => {
    const missing = map.ship.decks
      .flatMap((deck) => deck.rooms)
      .filter((room) => room.type !== 'tank' && !map.places.has(room.id))
      .map((room) => room.id);
    expect(missing).toEqual([]);
  });

  it('has a doorway at both ends of every way', () => {
    for (const gate of map.gates) {
      expect(map.places.has(gate.a), gate.id).toBe(true);
      expect(map.places.has(gate.b), gate.id).toBe(true);
    }
  });

  it('knows which place a point is in', () => {
    for (const place of map.places.values()) {
      if (place.kind === 'lift') continue;
      const gate = place.gates.find((one) => one.kind !== 'pane' && one.kind !== 'lift')!;
      const [x, y, z] = routes.inside(gate, place);
      expect(map.at(x, y, z)?.id).toBe(place.id);
    }
  });
});

describe('paths', () => {
  it('lead from the captain’s door to every room, through its doorway', () => {
    const lost: string[] = [];
    for (const place of map.places.values()) {
      if (place.kind === 'lift') continue;
      const gate = place.gates.find((one) => one.kind === 'door' || one.kind === 'arch');
      if (!gate) continue;
      if (!routes.find(home, { place, at: routes.inside(gate, place) })) lost.push(place.id);
    }
    expect(lost).toEqual([]);
  });

  it('reach every seat, desk and bunk', () => {
    const lost: string[] = [];
    for (const place of map.places.values()) {
      const gate = place.gates.find((one) => one.kind === 'door' || one.kind === 'arch');
      if (!gate || place.kind === 'lift') continue;
      const grid = routes.grid(place);
      const reachable = grid.reachable(routes.inside(gate, place));
      for (const use of place.uses) {
        const z = place.box[2] + (use.pose === 'lie' ? 0 : use.z);
        const at = grid.nearest(use.x, use.y, z, 1.4, (x, y) => reachable(x, y, z));
        if (!at) lost.push(`${place.id} ${use.pose}@${use.prop} ${use.x},${use.y}`);
      }
    }
    expect(lost).toEqual([]);
  });

  it('lead back out of a room from wherever its door leads', () => {
    const stuck: string[] = [];
    for (const place of map.places.values()) {
      const gate = place.gates.find((one) => one.kind === 'door' || one.kind === 'arch');
      if (!gate || place.kind !== 'room') continue;
      const grid = routes.grid(place);
      const door = routes.inside(gate, place);
      const reachable = grid.reachable(door);
      const inside = [...grid.squares()].filter((at) => reachable(...at));
      for (let i = 0; i < 12; i++) {
        const at = inside[Math.floor((inside.length * (i + 0.5)) / 12)]!;
        if (!grid.path(at, door)) stuck.push(`${place.id} ${at.join()}`);
      }
    }
    expect(stuck).toEqual([]);
  });

  it('go all the way up and down the stairs', () => {
    for (const id of ['ladder-fwd', 'ladder-aft']) {
      const place = map.place(id);
      const [top, ...rest] = place.gates;
      for (const gate of rest) {
        const path = routes
          .grid(place)
          .path(routes.inside(top!, place), routes.inside(gate, place));
        expect(path, gate.id).not.toBeNull();
      }
    }
  });
});

describe('the captain’s feet', () => {
  /** Walks a route with the captain's own movement; how far off it they end. */
  const follow = (route: readonly (readonly [number, number, number])[], from: Stand): number => {
    const ground = new Ground(map);
    const radius = 0.24;
    for (const [x, y] of route.slice(1)) {
      for (let i = 0; i < 2000; i++) {
        const dx = x - from.x;
        const dy = y - from.y;
        const far = Math.hypot(dx, dy);
        if (far < 0.08) break;
        const step = Math.min(far, 0.05);
        ground.walk(from, (dx / far) * step, (dy / far) * step, radius);
      }
    }
    const [x, y, z] = route[route.length - 1]!;
    return Math.hypot(from.x - x, from.y - y, from.z - z);
  };

  it('can walk from the captain’s cabin into every room and back out', () => {
    const stuck: string[] = [];
    for (const place of map.places.values()) {
      if (place.kind === 'lift' || place === start) continue;
      const gate = place.gates.find((one) => one.kind === 'door' || one.kind === 'arch')!;
      const to: End = { place, at: routes.inside(gate, place) };
      const route = routes.find(home, to)!;
      const at: Stand = { x: home.at[0], y: home.at[1], z: home.at[2], place: start };
      const off = follow(route.points, at);
      if (off > 0.35 || at.place !== place) stuck.push(`${place.id}: ${off.toFixed(2)} m off`);
    }
    expect(stuck).toEqual([]);
  });

  it('never leaves the ship, whatever keys are pressed', () => {
    const ground = new Ground(map);
    const at: Stand = { x: home.at[0], y: home.at[1], z: home.at[2], place: start };
    let seed = 7;
    const next = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const seen = new Set<string>();
    let heading = 0;
    for (let i = 0; i < 60000; i++) {
      if (i % 40 === 0) heading = next() * Math.PI * 2;
      ground.walk(at, Math.cos(heading) * 0.06, Math.sin(heading) * 0.06, 0.24);
      const [x0, y0, z0, x1, y1, z1] = at.place.box;
      seen.add(at.place.id);
      expect(at.x > x0 - 0.7 && at.x < x1 + 0.7 && at.y > y0 - 0.7 && at.y < y1 + 0.7).toBe(true);
      expect(at.z > z0 - 0.1 && at.z < z1).toBe(true);
    }
    expect(seen.size).toBeGreaterThan(1);
  });
});
