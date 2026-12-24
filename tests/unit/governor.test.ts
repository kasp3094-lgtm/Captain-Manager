/** Keeping the picture smooth, and the player's settings. */
import { describe, expect, it } from 'vitest';
import { Governor } from '../../src/play/governor';
import { DEFAULTS, readSettings } from '../../src/play/settings';

/** A graphics card that needs this many milliseconds for a picture at scale 1. */
function play(governor: Governor, cost: number, seconds: number) {
  const scales = [governor.scale];
  for (let t = 0; t < seconds * 1000;) {
    // It waits for the screen: never less than a sixtieth of a second.
    const ms = Math.max(1000 / 60, cost * governor.scale ** 2);
    t += ms;
    if (governor.frame(ms)) scales.push(governor.scale);
  }
  return scales;
}

describe('the governor', () => {
  it('leaves a fast graphics card alone', () => {
    expect(play(new Governor(1.5, 0.55, 1.5), 4, 30)).toEqual([1.5]);
  });

  it('draws fewer pixels until it runs smoothly, and then stays there', () => {
    const governor = new Governor(1.5, 0.55, 1.5);
    play(governor, 24, 20);
    expect(24 * governor.scale ** 2).toBeLessThan(1000 / 47);
    expect(governor.scale).toBeGreaterThan(0.7);
    // Settled: hardly a change in the next minute.
    expect(play(governor, 24, 60).length).toBeLessThan(4);
  });

  it('goes back up when there is time again, and never below its least', () => {
    const governor = new Governor(1, 0.55, 1);
    play(governor, 200, 20);
    expect(governor.scale).toBe(0.55);
    play(governor, 5, 240);
    expect(governor.scale).toBe(1);
  });

  it('says when even the fewest pixels are too many', () => {
    const governor = new Governor(1, 0.75, 1);
    play(governor, 24, 20);
    expect(governor.tooSlow).toBeNull();
    const slower = new Governor(1, 0.75, 1);
    play(slower, 90, 20);
    expect([slower.scale, slower.tooSlow]).toEqual([0.75, 'pixels']);
  });

  it('acts within seconds even when there are only two or three pictures a second', () => {
    const governor = new Governor(1, 0.55, 1);
    play(governor, 400, 12);
    expect(governor.scale).toBe(0.55);
  });

  it('keeps the picture sharp when pixels are not what makes it slow', () => {
    // A browser that saves power draws thirty pictures a second, however small they are.
    const governor = new Governor(1, 0.55, 1);
    for (let i = 0; i < 30 * 60; i++) governor.frame(1000 / 30);
    expect([governor.scale, governor.tooSlow]).toEqual([1, 'other']);
  });

  it('takes no notice of a single long pause', () => {
    const governor = new Governor(1, 0.55, 1);
    for (let i = 0; i < 300; i++) governor.frame(i % 40 === 0 ? 900 : 1000 / 60);
    expect(governor.scale).toBe(1);
  });
});

describe('settings', () => {
  it('are the defaults when nothing sensible is stored', () => {
    for (const text of [null, '', 'not json', '[1]', '"high"', 'null'])
      expect(readSettings(text)).toEqual(DEFAULTS);
  });

  it('keep what makes sense and mend the rest', () => {
    const text = JSON.stringify({
      quality: 'low',
      view: 500,
      volume: -1,
      map: false,
      mouse: 'x',
      q: 1,
    });
    expect(readSettings(text)).toEqual({
      ...DEFAULTS,
      quality: 'low',
      view: 75,
      volume: 0,
      map: false,
    });
    expect(readSettings('{"quality":"ultra"}').quality).toBe('auto');
  });
});
