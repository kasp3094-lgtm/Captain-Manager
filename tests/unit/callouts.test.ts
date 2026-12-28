/** The labels on the picture of the ships: src/ui/outside/callouts.ts. */
import { describe, expect, it } from 'vitest';
import {
  between,
  placeAround,
  placeLabels,
  type Anchor,
  type Box,
  type Framed,
  type Line,
} from '../../src/ui/outside/callouts';

const free: Box = { left: 200, top: 20, right: 1100, bottom: 700 };
const label = (id: string, x: number, y: number, w = 100, h = 28): Anchor => ({ id, x, y, w, h });

function overlap(a: Anchor, at: { left: number; top: number }, b: Anchor, bt: typeof at): boolean {
  return (
    at.left < bt.left + b.w &&
    bt.left < at.left + a.w &&
    at.top < bt.top + b.h &&
    bt.top < at.top + a.h
  );
}

describe('labels on the ship', () => {
  it('keep clear of each other, even when they point at the same spot', () => {
    const anchors = Array.from({ length: 8 }, (_, i) =>
      label(`p${i}`, 600 + (i % 3) * 14, 300 + i),
    );
    const places = placeLabels(anchors, free);
    for (let i = 0; i < places.length; i++)
      for (let k = i + 1; k < places.length; k++)
        expect(overlap(anchors[i]!, places[i]!, anchors[k]!, places[k]!), `${i} and ${k}`).toBe(
          false,
        );
  });

  it('stay inside the free part of the page', () => {
    const anchors = [label('a', 201, 21), label('b', 1099, 699), label('c', 640, 21)];
    placeLabels(anchors, free).forEach(({ left, top }, i) => {
      expect(left).toBeGreaterThanOrEqual(free.left);
      expect(top).toBeGreaterThanOrEqual(free.top);
      expect(left + anchors[i]!.w).toBeLessThanOrEqual(free.right);
      expect(top + anchors[i]!.h).toBeLessThanOrEqual(free.bottom);
    });
  });

  it('move only a little when the ship turns a little', () => {
    const anchors = [label('a', 500, 300), label('b', 640, 340), label('c', 760, 280)];
    const before = placeLabels(anchors, free);
    const after = placeLabels(
      anchors.map((one) => ({ ...one, x: one.x + 1.5 })),
      free,
    );
    before.forEach(({ left, top }, i) => {
      expect(Math.hypot(after[i]!.left - left, after[i]!.top - top)).toBeLessThan(6);
    });
  });
});

describe('labels of whole ships', () => {
  const box = (left: number, top: number, w = 200, h = 60): Box => ({
    ...{ left, top, right: left + w, bottom: top + h },
  });
  const ship = (id: string, at: Box): Framed => ({ id, box: at, w: 150, h: 50 });
  const covered = (at: { left: number; top: number }, b: Box) =>
    at.left < b.right && b.left < at.left + 150 && at.top < b.bottom && b.top < at.top + 50;

  it('go right above their ship, or below it where there is no room', () => {
    const [high, low] = placeAround(
      [ship('high', box(500, 24)), ship('low', box(500, 500))],
      [],
      free,
    );
    expect(high!.top).toBeGreaterThan(84); // under a ship at the top edge
    expect(low!.top).toBeLessThan(450);
    expect(Math.abs(low!.left + 75 - 600)).toBeLessThan(1); // in the middle of it
  });

  it('keep off other ships, each other and the lines between them', () => {
    const [ours, theirs] = [box(300, 400), box(320, 325)];
    const places = placeAround([ship('ours', ours), ship('theirs', theirs)], [], free);
    for (const at of places) for (const one of [ours, theirs]) expect(covered(at, one)).toBe(false);
    expect(covered(places[0]!, { ...box(places[1]!.left, places[1]!.top, 150, 50) })).toBe(false);
    // A line that comes from above has the label go below.
    const line: Line = [
      [400, 40],
      [400, 390],
    ];
    expect(placeAround([ship('ours', ours)], [line], free)[0]!.top).toBeGreaterThan(460);
  });

  it('have a line between them that leaves the ships free', () => {
    const [[x1, y1], [x2, y2]] = between(box(0, 0, 200, 100), box(600, 0, 200, 100))!;
    expect([x1, y1, x2, y2]).toEqual([200, 50, 600, 50]);
    expect(between(box(0, 0), box(100, 20))).toBeNull(); // one before the other
  });
});
