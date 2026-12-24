/** The real ship for tests: its deck plans and what was measured on the finished rooms. */
import { readFileSync } from 'node:fs';
import { ship } from '../../../src/content/gameContent';
import { ShipMap, type ShipPlan } from '../../../src/ship/map';

export const plan = JSON.parse(
  readFileSync(new URL('../../../public/assets/ship/plan.json', import.meta.url), 'utf8'),
) as ShipPlan;

export const map = new ShipMap(ship, plan);
