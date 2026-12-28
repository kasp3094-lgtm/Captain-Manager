/** The rules of making way: who is in the captain's way, where they step to, and who salutes. */
import { describe, expect, it } from 'vitest';
import { crew, ship } from '../../src/content/gameContent';
import { asideFrom, fromWay, greetingOf, inTheWay, passing } from '../../src/crew/courtesy';
import { buildRoster } from '../../src/sim/crew';

/** Heading for higher x, at a brisk walk. */
const captain = { x: 0, y: 0, vx: 3, vy: 0 };
const still = (x: number, y: number) => ({ x, y, vx: 0, vy: 0 });

describe('courtesy', () => {
  it('knows how far ahead someone is, and on which side', () => {
    // y runs to port, so for somebody going aft (higher x) it is to their right.
    expect(fromWay(captain, 4, 1)).toEqual([4, 1]);
    expect(fromWay({ ...captain, vx: -3 }, 4, 1)).toEqual([-4, -1]);
  });

  it('works out how close two people pass', () => {
    expect(passing(captain, still(6, 0.5))).toEqual({ when: 2, gap: 0.5 });
    const towards = passing(captain, { x: 9, y: 0, vx: -1.5, vy: 0 })!;
    expect(towards.when).toBeCloseTo(2);
    expect(towards.gap).toBeCloseTo(0);
    expect(passing(still(0, 0), still(1, 0))).toBeNull();
  });

  it('only counts whoever the captain is about to walk into', () => {
    expect(inTheWay(captain, still(3, 0.3))).toBe(true);
    expect(inTheWay(captain, still(3, 1.4)), 'to the side').toBe(false);
    expect(inTheWay(captain, still(-1, 0)), 'behind').toBe(false);
    expect(inTheWay(captain, still(9, 0)), 'far off').toBe(false);
    expect(inTheWay({ ...captain, vx: 0.1 }, still(1, 0)), 'standing').toBe(false);
  });

  it('steps to the nearer side, else to the other while there is time, else nowhere', () => {
    const anywhere = () => true;
    expect(asideFrom(captain, { x: 4, y: 0.2 }, anywhere)![1]).toBeCloseTo(0.85);
    expect(asideFrom(captain, { x: 4, y: -0.2 }, anywhere)![1]).toBeCloseTo(-0.85);
    // A wall on that side.
    const wall = (_: number, y: number) => y < 0.4;
    expect(asideFrom(captain, { x: 4, y: 0.2 }, wall)![1]).toBeCloseTo(-1.25);
    expect(asideFrom(captain, { x: 1, y: 0.2 }, wall)).toBeNull();
    // Where it is narrow, a little less room will do.
    const narrow = (_: number, y: number) => Math.abs(y) < 0.8;
    expect(asideFrom(captain, { x: 4, y: 0.2 }, narrow)![1]).toBeCloseTo(0.52);
    expect(asideFrom(captain, { x: 4, y: 1.2 }, anywhere)).toEqual([0, 0]);
  });

  it('has low ranks salute, and officers, chiefs and whoever is busy nod', () => {
    const { members } = buildRoster(crew, ship);
    const of = (group: string) => members.find((one) => one.group === group)!;
    for (const group of ['junior', 'marine', 'petty-officer'])
      expect(greetingOf(of(group), crew.routine, true), group).toBe('salute');
    for (const group of ['officer', 'chief'])
      expect(greetingOf(of(group), crew.routine, true), group).toBe('nod');
    expect(greetingOf(of('junior'), crew.routine, false)).toBe('nod');
  });
});
