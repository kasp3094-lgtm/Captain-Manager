/** The opening film as a matter of time, and what `npm run validate` finds wrong with one. */
import { describe, expect, it } from 'vitest';
import { FilmSchema, type Film, type Shot } from '../../src/content/film';
import { crew, film, vessels } from '../../src/content/gameContent';
import {
  checkFilm,
  cueAt,
  cuesOf,
  fillFilm,
  lightAt,
  lineAt,
  moodAt,
  readingTime,
  typedBy,
  typingTime,
  viewIn,
  wayAlong,
  type FilmSetting,
} from '../../src/sim/film';
import { plan } from './support/ship';

const setting: FilmSetting = {
  models: new Set([vessels.ours.model, ...vessels.others.map(({ id }) => id)]),
  characters: new Set(crew.characters.characters.map(({ id }) => id)),
  plan,
  words: { ship: ['RNS Test'], captain: ['Commander A B'], past: ['You were there.'] },
};
const chart = {
  names: { all: 'All', ours: 'Ours', theirs: 'Theirs' },
  worlds: 9,
  closer: 1,
};

/** Shots as they come out of the file, from what is said about them there. */
const shots = (...raw: object[]): Shot[] =>
  FilmSchema.parse({
    time: '12:30',
    shots: raw.map((shot, i) => ({ id: `s${i}`, chart, ...shot })),
  }).shots;
/** What is wrong with a film that lasts long enough and has these shots in it. */
const wrong = (...raw: object[]): string[] =>
  checkFilm(
    { time: '12:30', shots: [...shots(...raw), ...filler(raw.length)] } satisfies Film,
    setting,
  );
const filler = (from: number): Shot[] =>
  shots(...[0, 1, 2, 3].map((i) => ({ id: `rest${from + i}`, seconds: 20 })));

const EYE = { eye: [12, 8, 1.6], look: [14, 8, 1.6] };

describe('from shot to shot', () => {
  const cues = cuesOf({
    time: '12:30',
    shots: shots({ seconds: 4 }, { seconds: 2 }, { seconds: 3 }),
  });

  it('goes from one to the next, and stays with the last', () => {
    expect(cues.map(({ from, to }) => [from, to])).toEqual([
      [0, 4],
      [4, 6],
      [6, 9],
    ]);
    expect([0, 3.99, 4, 5.9, 6, 8.9, 9, 100].map((t) => cueAt(cues, t))).toEqual([
      ...[0, 0, 1, 1, 2, 2, 2, 2],
    ]);
  });

  it('keeps the music that was asked for last', () => {
    const played = shots({ seconds: 1 }, { seconds: 1, music: 'cold' }, { seconds: 1 });
    expect([0, 1, 2].map((n) => moodAt(played, n))).toEqual([null, 'cold', 'cold']);
  });
});

describe('the camera', () => {
  it('goes its way evenly, or starts and stops gently', () => {
    expect([-1, 0, 2, 4, 9].map((t) => wayAlong({ seconds: 4, gentle: false }, t))).toEqual([
      ...[0, 0, 0.5, 1, 1],
    ]);
    const gentle = (t: number) => wayAlong({ seconds: 4, gentle: true }, t);
    expect([0, 2, 4].map(gentle)).toEqual([0, 0.5, 1]);
    expect(gentle(0.4)).toBeLessThan(0.1);
    expect(gentle(3.6)).toBeGreaterThan(0.9);
  });

  it('sees as much from side to side in a narrow window', () => {
    const across = (view: number, aspect: number) => Math.tan((view * Math.PI) / 360) * aspect;
    expect(viewIn(40, 16 / 9)).toBe(40);
    expect(viewIn(40, 3)).toBe(40);
    for (const aspect of [4 / 3, 1, 0.5])
      expect(across(viewIn(40, aspect), aspect)).toBeCloseTo(across(40, 16 / 9));
  });
});

describe('light', () => {
  it('comes up out of the dark and goes back into it', () => {
    const at = (t: number) => lightAt({ seconds: 10, fade: [2, 1] }, t);
    expect([0, 1, 2, 5, 9, 9.5, 10].map(at)).toEqual([0, 0.5, 1, 1, 1, 0.5, 0]);
  });

  it('is there at once where a shot is cut hard', () => {
    expect(lightAt({ seconds: 3, fade: [0, 0] }, 0)).toBe(1);
    expect(lightAt({ seconds: 3, fade: [0, 0] }, 3)).toBe(1);
  });
});

describe('what is written', () => {
  it('comes and goes', () => {
    const [shot] = shots({ seconds: 9, say: [{ from: 1, to: 4, text: 'One' }] });
    expect([0, 1, 3.9, 4].map((t) => lineAt(shot!, t)?.text ?? null)).toEqual([
      ...[null, 'One', 'One', null],
    ]);
  });

  it('gets its names, and leaves nothing behind where there is none', () => {
    const words = { ship: 'RNS Test', captain: 'Commander A B', past: '' };
    expect(fillFilm('To {captain} of {ship}.', words)).toBe('To Commander A B of RNS Test.');
    expect(fillFilm('{past}', words)).toBe('');
    expect(fillFilm('{sir}', words)).toBe('{sir}');
  });

  it('is typed line by line', () => {
    const lines = ['First', '', 'Second line'];
    expect(typedBy(lines, 0)).toEqual([]);
    expect(typedBy(lines, typingTime(lines) + 0.01)).toEqual(lines);
    let before = '';
    for (let t = 0; t < typingTime(lines); t += 0.05) {
      const now = typedBy(lines, t);
      // One line after the other, and nothing that was there goes away.
      now.slice(0, -1).forEach((line, i) => expect(line).toBe(lines[i]));
      expect(now.join('\n').startsWith(before)).toBe(true);
      before = now.join('\n');
    }
  });
});

describe('checking a film', () => {
  it('has nothing to say about ours, whoever the captain is', () => {
    const words = {
      ship: ['RNS Kestrel'],
      captain: ['Commander Wilhelmina-Alexandra Oyelaran-Featherston'],
      past: crew.captain.backgrounds.map((one) => one.film),
    };
    expect(checkFilm(film, { ...setting, words })).toEqual([]);
  });

  it('knows how long a film may be', () => {
    const lasts = (seconds: number, many: number) =>
      checkFilm({ time: '12:30', shots: shots(...Array(many).fill({ seconds })) }, setting);
    expect(lasts(10, 2)).toEqual([expect.stringContaining('it lasts 20 seconds')]);
    expect(lasts(10, 9)).toEqual([]);
    expect(lasts(20, 9)).toEqual([expect.stringContaining('it lasts 180 seconds')]);
  });

  it('finds two shots of the same name', () => {
    expect(wrong({ id: 'twice', seconds: 5 }, { id: 'twice', seconds: 5 })).toEqual([
      'twice: there are two shots of this name',
    ]);
  });

  it('finds lines that are gone before they can be read', () => {
    const text = 'Twenty-four letters here';
    expect(readingTime(text)).toBeCloseTo(2.1);
    const said = (from: number, to: number) => wrong({ seconds: 8, say: [{ from, to, text }] });
    expect(said(1, 3.2)).toEqual([]);
    expect(said(1, 3)).toEqual([expect.stringContaining('takes 2.1 s to read')]);
    expect(said(5.9, 8.5)).toEqual([expect.stringContaining('when the shot is over')]);
  });

  it('counts the longest that can stand for a word', () => {
    const words = { ...setting.words, past: ['Short.', 'A much longer line about the past.'] };
    const [shot] = shots({ seconds: 8, say: [{ from: 1, to: 3, text: '{past}' }] });
    const problems = checkFilm(
      { time: '12:30', shots: [shot!, ...filler(1)] },
      { ...setting, words },
    );
    expect(problems).toEqual([expect.stringContaining('takes 2.7 s to read')]);
  });

  it('finds lines on top of each other, and words that stand for nothing', () => {
    const say = [
      { from: 1, to: 4, text: 'One {sir}' },
      { from: 3, to: 6, text: 'Two' },
    ];
    expect(wrong({ seconds: 8, say })).toEqual([
      's0: there is no word {sir}: use {ship}, {captain}, {past}',
      's0: "Two" comes while the line before it is still there',
    ]);
  });

  it('finds models, rooms and people there are not', () => {
    const from = { yaw: 0, pitch: 0, far: 100 };
    const none = { chart: undefined };
    expect(wrong({ ...none, seconds: 5, outside: { ships: [{ model: 'nobody' }], from } })).toEqual(
      ['s0: there is no model "nobody" in vessels.yaml'],
    );
    expect(wrong({ ...none, seconds: 5, inside: { room: 'attic', from: EYE } })).toEqual([
      's0: there is no room "attic"',
    ]);
    const people = [{ who: 'nobody', at: [12, 8], yaw: 0 }];
    expect(wrong({ ...none, seconds: 5, inside: { room: 'bridge', from: EYE, people } })).toEqual([
      's0: "nobody" is nobody in crew/characters.yaml',
    ]);
  });

  it('finds a camera or people outside their room', () => {
    const none = { chart: undefined };
    const to = { ...EYE, eye: [12, 8, 9] };
    expect(wrong({ ...none, seconds: 5, inside: { room: 'bridge', from: EYE, to } })).toEqual([
      's0: the camera at [12, 8, 9] is outside the room',
    ]);
    const { id } = crew.characters.characters[0]!;
    const people = [{ who: id, at: [80, 8], yaw: 0 }];
    expect(wrong({ ...none, seconds: 5, inside: { room: 'bridge', from: EYE, people } })).toEqual([
      `s0: ${id} would stand outside the room`,
    ]);
  });

  it('finds orders that are over before they have been read, and a chart that never goes closer', () => {
    const orders = ['From: nobody', '', 'Go there and come back.'];
    const none = { chart: undefined };
    expect(wrong({ ...none, seconds: 9, orders })).toEqual([]);
    expect(wrong({ ...none, seconds: 4, orders })).toEqual([
      expect.stringMatching(/^s0: the orders take 4\.\d s, but the shot is 4 s long$/),
    ]);
    expect(wrong({ ...none, seconds: 9, orders: ['To {whom}'] })).toEqual([
      's0: there is no word {whom}: use {ship}, {captain}, {past}',
    ]);
    expect(wrong({ seconds: 1 })).toEqual(['s0: it is over before the chart goes closer']);
  });

  it('wants exactly one thing to be seen, and not in the dark all the time', () => {
    const shot = (changes: object) => () => shots({ seconds: 5, ...changes });
    expect(shot({})).not.toThrow();
    expect(shot({ orders: ['Go.'] })).toThrow(/shows exactly one of these/);
    expect(shot({ chart: undefined })).toThrow(/shows exactly one of these/);
    expect(shot({ fade: [3, 3] })).toThrow(/dark all the time/);
  });
});
