/** The labels on the picture of the ships: src/ui/pad/callouts.ts. */
import { describe, expect, it } from 'vitest';
import { placeLabels, type Anchor, type Box } from '../../src/ui/pad/callouts';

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
