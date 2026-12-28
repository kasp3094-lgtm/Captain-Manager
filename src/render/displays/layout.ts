/**
 * Where things go on the decision screen's scope (scope.ts): how far it reaches, signs that would lie on
 * top of each other, and what is written beside each. Plain sums, without a canvas.
 */
import type { At } from './pen';

/** The rings of a scope: how many, and how far apart. */
export interface Rings {
  readonly step: number;
  readonly count: number;
}

/** Rings at round figures, so that the farthest thing is well inside the last. */
export function ringsFor(farthest: number): Rings {
  for (let unit = 10 ** Math.floor(Math.log10(farthest) - 1); ; unit *= 10)
    for (const step of [unit, unit * 2, unit * 5])
      for (const count of [4, 5]) if (step * count >= farthest * 1.1) return { step, count };
}

/** Moves signs that are too close together to tell apart: side by side, around where they belong. */
export function spread(spots: readonly At[], gap: number): At[] {
  const groups: number[][] = [];
  spots.forEach(([x, y], i) => {
    const near = groups.find((group) =>
      group.some((k) => Math.hypot(spots[k]![0] - x, spots[k]![1] - y) < gap * 0.7),
    );
    if (near) near.push(i);
    else groups.push([i]);
  });
  const out = [...spots];
  for (const group of groups) {
    if (group.length === 1) continue;
    const x = group.reduce((sum, i) => sum + spots[i]![0], 0) / group.length;
    const y = group.reduce((sum, i) => sum + spots[i]![1], 0) / group.length;
    group.forEach((i, k) => (out[i] = [x + (k - (group.length - 1) / 2) * gap, y]));
  }
  return out;
}

/** Left, top, right and bottom. */
export type Area = readonly [number, number, number, number];
export type Line = readonly [At, At];

/** What is written beside a sign: where the sign is, and how much room the writing takes. */
export interface Block {
  readonly at: At;
  readonly w: number;
  readonly h: number;
}

export interface Place {
  readonly area: Area;
  /** Which side of its sign it is on; its lines are flush on the side of the sign. */
  readonly side: 'left' | 'right';
}

export interface Paper {
  readonly w: number;
  readonly h: number;
  /** The scope itself: writing should stay inside it. */
  readonly round: { readonly x: number; readonly y: number; readonly r: number };
  /** What is there already: signs, words, figures; and lines. */
  readonly areas: readonly Area[];
  readonly lines: readonly Line[];
}

/** From a sign to what is written beside it. */
const GAP = 22;
/** How bad it is to cover another block, something else, and a line; to leave the scope, and the paper. */
const BAD = { block: 6, area: 4, line: 1 / 60, scope: 1 / 40, paper: 9 };

/** Where each block goes: of all the ways to put them beside their signs, the clearest one. */
export function placeBlocks(blocks: readonly Block[], paper: Paper): Place[] {
  const ways = blocks.map((block) => waysFor(block, paper));
  let best: Place[] = [];
  let least = Infinity;
  const go = (taken: Place[], cost: number): void => {
    if (cost >= least) return;
    const next = ways[taken.length];
    if (!next) {
      [best, least] = [taken, cost];
      return;
    }
    for (const way of next) {
      const clash = taken.reduce((sum, { area }) => sum + share(way.area, area), 0);
      go([...taken, way], cost + way.cost + clash * BAD.block);
    }
  };
  go([], 0);
  return best.map(({ area, side }) => ({ area, side }));
}

/** Beside its sign: level with it, in the middle, below, above; to the right rather than the left. */
function waysFor({ at: [x, y], w, h }: Block, paper: Paper): (Place & { cost: number })[] {
  const tops = [
    [y - 13, 0],
    [y - h / 2, 0.03],
    [y + 9, 0.05],
    [y - h - 6, 0.1],
    [y + 26, 0.12],
  ] as const;
  const out: (Place & { cost: number })[] = [];
  for (const side of ['right', 'left'] as const)
    for (const [top, much] of tops) {
      const left = side === 'right' ? x + GAP : x - GAP - w;
      const area: Area = [left, top, left + w, top + h];
      const cost = much + (side === 'left' ? 0.04 : 0) + badness(area, paper);
      out.push({ area, side, cost });
    }
  return out.sort((a, b) => a.cost - b.cost);
}

function badness(area: Area, { w, h, round, areas, lines }: Paper): number {
  const [left, top, right, bottom] = area;
  let cost = 0;
  for (const other of areas) cost += share(area, other) * BAD.area;
  for (const line of lines) cost += under(area, line) * BAD.line;
  const corners = [left, right].flatMap((x) => [top, bottom].map((y) => [x, y] as const));
  const far = Math.max(...corners.map(([x, y]) => Math.hypot(x - round.x, y - round.y)));
  cost += Math.max(0, far - round.r + 6) * BAD.scope;
  if (left < 8 || top < 8 || right > w - 8 || bottom > h - 8) cost += BAD.paper;
  return cost;
}

/** How much of the smaller of two areas is covered by the other, 0 to 1. */
export function share(a: Area, b: Area): number {
  const wide = Math.min(a[2], b[2]) - Math.max(a[0], b[0]);
  const high = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
  if (wide <= 0 || high <= 0) return 0;
  const [one, other] = [a, b].map(([left, top, right, bottom]) => (right - left) * (bottom - top));
  return (wide * high) / Math.min(one!, other!);
}

/** How long a piece of a line an area covers. */
export function under([left, top, right, bottom]: Area, [a, b]: Line): number {
  const steps = 40;
  let n = 0;
  for (let i = 0; i <= steps; i++) {
    const x = a[0] + ((b[0] - a[0]) * i) / steps;
    const y = a[1] + ((b[1] - a[1]) * i) / steps;
    if (x > left && x < right && y > top && y < bottom) n++;
  }
  return (n / (steps + 1)) * Math.hypot(b[0] - a[0], b[1] - a[1]);
}
