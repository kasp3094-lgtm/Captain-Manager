/**
 * Checks that the finished 3D rooms (public/assets/ship/plan.json) still match the deck plans
 * and the crew: every room built and where the plan has it, a bunk for every rack, a place at
 * every post. Run by `npm run validate` and the unit tests, so a change to a plan without a
 * rebuilt room doesn't go unnoticed.
 */
import type { CrewContent } from '../content/crew';
import type { Ship } from '../content/ship';
import { Spots } from '../crew/spots';
import { buildRoster } from '../sim/crew';
import { isWalkable } from '../sim/ship';
import { ShipMap, WALL, type ShipPlan } from './map';
import { Routes } from './routes';

/** Metres: what rounding in plan.json allows. */
const SLACK = 0.02;

export function checkBuilt(ship: Ship, plan: ShipPlan, crew: CrewContent): string[] {
  const problems: string[] = [];
  const stale = (id: string) =>
    `build it again: python art/tools/build.py ${id} && python art/tools/plan.py`;
  const rooms = ship.decks.flatMap(({ rooms }) => rooms);
  for (const { id, rect, type } of rooms.filter((room) => isWalkable(room) && !room.partOf)) {
    const built = plan.rooms[id];
    if (!built) {
      problems.push(`${id}: has no 3D room yet; ${stale(id)}`);
      continue;
    }
    const [x, y, width, depth] = rect;
    const side = type === 'passage' ? 0 : WALL;
    const wanted = [x + WALL, y + side, x + width - WALL, y + depth - side];
    const [x0, y0, , x1, y1] = built.box;
    if ([x0, y0, x1, y1].some((at, i) => Math.abs(at - wanted[i]!) > SLACK))
      problems.push(`${id}: the plan has changed since its 3D room was made; ${stale(id)}`);
  }
  for (const { id } of ship.shafts)
    if (!plan.rooms[id]) problems.push(`${id}: has no 3D room yet; ${stale(id)}`);
  if (problems.length > 0) return problems;

  const map = new ShipMap(ship, plan);
  const routes = new Routes(map);
  const spots = new Spots(map, routes, crew.routine);
  for (const { id, racks } of rooms) {
    if (!racks) continue;
    const beds = map.places.get(id)?.uses.filter((use) => use.pose === 'lie').length ?? 0;
    if (beds !== racks)
      problems.push(`${id}: the plan says ${racks} racks, its 3D room has ${beds}`);
  }
  const missing = new Set<string>();
  for (const { billet, post, station, berth } of buildRoster(crew, ship).members) {
    if (post && !spots.in(station).some((spot) => spot.kind === post))
      missing.add(`${station}: has no ${post} for the ${billet}`);
    if (berth && !spots.in(berth.room).some((spot) => spot.bunk === berth.rack))
      missing.add(`${berth.room}: nobody can get into rack ${berth.rack + 1}`);
  }
  problems.push(...missing);

  const { startRoom, start, title } = ship;
  const at = map.place(startRoom);
  if (!routes.grid(at).nearest(start.at[0], start.at[1], at.box[2], 0.05))
    problems.push(`ship.yaml: start [${start.at}] is not on open floor in ${startRoom}`);
  const [x0, y0, , x1, y1] = map.place(title.room).box;
  if ([title.from, title.to].some(([x, y]) => x < x0 || x > x1 || y < y0 || y > y1))
    problems.push(`ship.yaml: the title view leaves ${title.room}`);
  return problems;
}
