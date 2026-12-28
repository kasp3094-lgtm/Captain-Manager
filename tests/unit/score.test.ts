/** The opening film's music, as it is written down: src/sound/band.ts plays whatever stands here. */
import { describe, expect, it } from 'vitest';
import { MOODS } from '../../src/content/film';
import { film } from '../../src/content/gameContent';
import { cuesOf, moodAt } from '../../src/sim/film';
import { pitchOf, SCORE } from '../../src/sound/score';

describe('the names of notes', () => {
  it('count from A2', () => {
    expect(['A2', 'A4', 'D3', 'Bb1', 'F#4', 'C3', 'B2'].map(pitchOf)).toEqual([
      ...[0, 24, 5, -11, 21, 3, 2],
    ]);
  });

  it('have to be notes', () => {
    expect(() => pitchOf('H2')).toThrow('no note');
    expect(() => pitchOf('D')).toThrow('no note');
  });
});

describe.each(MOODS)('the piece for "%s"', (mood) => {
  const { notes, again } = SCORE[mood];

  it('has its notes in order, and each can be played', () => {
    expect(notes[0]!.at).toBeLessThan(1.5);
    notes.forEach(({ at, long, loud, by, pitch }, i) => {
      expect(at).toBeGreaterThanOrEqual(notes[i - 1]?.at ?? 0);
      expect(long).toBeGreaterThan(0);
      expect(loud).toBeGreaterThan(0);
      expect(loud).toBeLessThanOrEqual(1.2);
      if (by === 'strings') expect(pitch.length).toBeGreaterThan(1);
      else expect(pitch).toHaveLength(by === 'drum' ? 0 : 1);
    });
  });

  it('can go round its end for as long as it has to', () => {
    const [from, to] = again;
    expect(to - from).toBeGreaterThan(2);
    expect(notes.some(({ at }) => at >= from && at < to)).toBe(true);
    // Nothing is written down that would never be heard.
    expect(notes.at(-1)!.at).toBeLessThan(to);
  });

  it('is played in the film', () => {
    expect(film.shots.some((_, n) => moodAt(film.shots, n) === mood)).toBe(true);
  });
});

describe('music and film', () => {
  it('there is music from the first shot to the last', () => {
    film.shots.forEach((shot, n) => expect(moodAt(film.shots, n), shot.id).not.toBeNull());
  });

  it('strokes fall on the beat of the piece they belong to', () => {
    // 120 beats a minute; the piece begins with the shot that asks for it.
    let began = 0;
    for (const { shot, from } of cuesOf(film)) {
      if (shot.music) began = from;
      if (shot.hit) expect(((from - began) * 2) % 1, shot.id).toBeCloseTo(0);
    }
  });
});
