/**
 * Unit tests for eyes and lids (src/render/crew/eyes.ts), on the faces of the real crew: everybody
 * shuts their eyes all the way, and nobody looks half asleep or startled.
 */
import { describe, expect, it } from 'vitest';
import { crew, ship } from '../../src/content/gameContent';
import { make } from '../../src/render/crew/compose';
import { lidsFor, ringOf, type Eyes } from '../../src/render/crew/eyes';
import { UNIT } from '../../src/render/crew/parts';
import { portrait } from '../../src/render/crew/recipe';
import { buildRoster, hash } from '../../src/sim/crew';
import { parts } from './support/crew';

const head = parts.get('head');
const has = (name: string) => parts.has(name);

/** Everybody's own eyes, from what their face is blended from; clothes make no difference. */
const everyone = buildRoster(crew, ship).members.map((member): { id: string; eyes: Eyes } => {
  const figure = { seed: hash(member.id), ...member.look };
  const { recipe } = portrait(figure, { pieces: [], colours: {} }, { has, face: parts.head.face });
  const pieces = [{ part: 'head' }, { part: 'face' }];
  return { id: member.id, eyes: make(parts, { ...recipe, pieces }).eyes! };
});

/** Between the lids, millimetres. */
const between = (eyes: Eyes, shut: number, up = 0, wide = 0) =>
  (lidsFor(head, eyes, shut, wide, up).top - eyes.lower) * 1000;

describe('the eyes of the crew', () => {
  it('are found between the lids', () => {
    for (const { id, eyes } of everyone) {
      expect(eyes.ball, id).toBeGreaterThan(0.012);
      expect(eyes.ball, id).toBeLessThan(0.017);
      expect(eyes.upper, id).toBeGreaterThan(eyes.lower);
    }
  });

  it('stand open about equally wide, whatever the face', () => {
    const own = everyone.map(({ eyes }) => (eyes.upper - eyes.lower) * 1000);
    const shown = everyone.map(({ eyes }) => between(eyes, 0));
    expect(Math.max(...own) - Math.min(...own)).toBeGreaterThan(4);
    expect(Math.max(...shown) - Math.min(...shown)).toBeLessThan(2.5);
    expect(Math.min(...shown)).toBeGreaterThan(8);
    expect(Math.max(...shown)).toBeLessThan(11);
  });

  it('shut all the way, and the lid moves on without a jump', () => {
    for (const { id, eyes } of everyone) {
      expect(between(eyes, 1), id).toBeLessThan(0.01);
      expect(between(eyes, 1), id).toBeGreaterThan(-0.5);
      let last = between(eyes, 0);
      for (let shut = 0.05; shut <= 1; shut += 0.05) {
        const now = between(eyes, shut);
        expect(now, id).toBeLessThan(last);
        expect(last - now, id).toBeLessThan(1);
        last = now;
      }
    }
  });

  it('show the whole pupil and the lower edge of the ring when they look straight ahead', () => {
    for (const { id, eyes } of everyone) {
      const middle = eyes.ball * Math.sin(ringOf(head, eyes));
      const above = lidsFor(head, eyes, 0, 0, 0).top - middle;
      expect(above, id).toBeGreaterThan(eyes.ball * 0.165 + 0.0005);
      expect(middle - eyes.lower, id).toBeGreaterThan(0.003);
      expect(middle - eyes.lower, id).toBeLessThan(0.0065);
    }
  });

  it('take the upper lid along when they look up or down, but never shut by that', () => {
    for (const { id, eyes } of everyone) {
      expect(between(eyes, 0, 0.2), id).toBeGreaterThan(between(eyes, 0) + 0.5);
      expect(between(eyes, 0, -0.3), id).toBeLessThan(between(eyes, 0) - 1.5);
      expect(between(eyes, 0, -0.6), id).toBeGreaterThan(2);
    }
  });

  it('are what the face really shows', () => {
    // The shapes that move the lids do to the finished face what the sums above say.
    const [{ eyes }] = [everyone[0]!];
    const lids = lidsFor(head, eyes, 1, 0, 0);
    const blink = head.moves.get('blink-left')!;
    let most = 0;
    for (let i = 0; i < blink.count; i++) most = Math.min(most, blink.p[blink.count + i]! / UNIT);
    expect(eyes.upper + most * lids.blink).toBeCloseTo(lids.top, 5);
  });
});
