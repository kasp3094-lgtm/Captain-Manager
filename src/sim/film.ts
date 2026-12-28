/**
 * The opening film as a matter of time: which shot is on, what is written over it, how far its camera
 * has come, how dark it is, how much of the orders has been typed. And what is wrong with one: a line
 * nobody could read in time, a camera outside its room.
 *
 * Pure: `npm run validate`, the unit tests and the game all use it.
 */
import {
  FILM_WORDS,
  type Film,
  type FilmLine,
  type FilmWord,
  type Mood,
  type Shot,
} from '../content/film';
import type { ShipPlan } from '../ship/map';

/** A shot and when it is on, in seconds from the start of the film. */
export interface Cue {
  readonly shot: Shot;
  readonly from: number;
  readonly to: number;
}

/** What stands for the words in braces. */
export type FilmWords = Readonly<Record<FilmWord, string>>;

export function cuesOf(film: Film): Cue[] {
  let from = 0;
  return film.shots.map((shot) => {
    const cue = { shot, from, to: from + shot.seconds };
    from = cue.to;
    return cue;
  });
}

/** The number of the shot that is on at a time; the last one once it is over. */
export function cueAt(cues: readonly Cue[], time: number): number {
  const n = cues.findIndex(({ to }) => time < to);
  return n < 0 ? cues.length - 1 : n;
}

/** How far a shot's camera has come, 0 to 1, so many seconds into it. */
export function wayAlong({ seconds, gentle }: Pick<Shot, 'seconds' | 'gentle'>, t: number): number {
  const k = Math.min(1, Math.max(0, t / seconds));
  return gentle ? k * k * (3 - 2 * k) : k;
}

export const mix = (a: number, b: number, k: number): number => a + (b - a) * k;

type Triple = readonly [number, number, number];
export const mix3 = (a: Triple, b: Triple, k: number): [number, number, number] => [
  mix(a[0], b[0], k),
  mix(a[1], b[1], k),
  mix(a[2], b[2], k),
];

/** The shape of window the shots are composed for, width against height. */
const SHAPE = 16 / 9;

/**
 * The camera's view from top to bottom, degrees, in a window of this shape: in a narrower one than the
 * shots are made for it is larger, so that as much shows from side to side.
 */
export function viewIn(view: number, aspect: number): number {
  if (aspect >= SHAPE) return view;
  const half = (view * Math.PI) / 360;
  return (Math.atan((Math.tan(half) * SHAPE) / aspect) * 360) / Math.PI;
}

/** How much shows of the picture: 0 is dark, 1 all of it. */
export function lightAt({ seconds, fade }: Pick<Shot, 'seconds' | 'fade'>, t: number): number {
  const up = fade[0] > 0 ? t / fade[0] : 1;
  const down = fade[1] > 0 ? (seconds - t) / fade[1] : 1;
  const k = Math.min(1, Math.max(0, Math.min(up, down)));
  return k * k * (3 - 2 * k);
}

/** What is written over the picture so many seconds into the shot. */
export function lineAt({ say }: Pick<Shot, 'say'>, t: number): FilmLine | null {
  return say.find(({ from, to }) => t >= from && t < to) ?? null;
}

/** Puts names in place of the words in braces. */
export function fillFilm(text: string, words: FilmWords): string {
  return text
    .replace(/\{(\w+)\}/g, (whole, word: string) =>
      Object.hasOwn(words, word) ? words[word as FilmWord] : whole,
    )
    .trim();
}

/** Letters a second the orders come in, and the seconds they rest at the end of a line. */
const TYPING = 34;
const REST = 0.34;
/** They begin this long into their shot. */
const START = 0.7;

/** What has been typed of the orders so many seconds into their shot, line by line. */
export function typedBy(lines: readonly string[], t: number): string[] {
  let left = t - START;
  const out: string[] = [];
  for (const line of lines) {
    if (left < 0) break;
    out.push(line.slice(0, Math.floor(left * TYPING)));
    left -= line.length / TYPING + REST;
  }
  return out;
}

/** Seconds until all of the orders are there. */
export const typingTime = (lines: readonly string[]): number =>
  START + lines.reduce((sum, line) => sum + line.length / TYPING + REST, 0) - REST;

/** What is played during shot `n`: what the last shot to ask for something else asked for. */
export function moodAt(shots: readonly Shot[], n: number): Mood | null {
  for (let i = n; i >= 0; i--) {
    const { music } = shots[i]!;
    if (music) return music;
  }
  return null;
}

/** Seconds it takes to read something that comes and goes by itself, at an easy pace. */
export const readingTime = (text: string): number => 0.6 + text.length / 16;

/** What a film may last altogether, seconds. */
const LENGTH = [60, 150] as const;
/** All of the orders are there for at least this long. */
const ORDERS_STAY = 2.5;

export interface FilmSetting {
  readonly models: ReadonlySet<string>;
  readonly characters: ReadonlySet<string>;
  /** The finished rooms: where a camera can be. */
  readonly plan: ShipPlan;
  /** Everything a word in braces can stand for: the longest counts. */
  readonly words: Readonly<Record<FilmWord, readonly string[]>>;
}

/** What is wrong with a film, a line each. */
export function checkFilm(film: Film, { models, characters, plan, words }: FilmSetting): string[] {
  const problems: string[] = [];
  const ids = new Set<string>();
  const longest = Object.fromEntries(
    FILM_WORDS.map((word) => [word, [...words[word]].sort((a, b) => b.length - a.length)[0] ?? '']),
  ) as Record<FilmWord, string>;
  const total = film.shots.reduce((sum, { seconds }) => sum + seconds, 0);
  if (total < LENGTH[0] || total > LENGTH[1])
    problems.push(
      `it lasts ${Math.round(total)} seconds: it should be ${LENGTH[0]} to ${LENGTH[1]}`,
    );
  for (const shot of film.shots) {
    const say = (what: string) => problems.push(`${shot.id}: ${what}`);
    if (ids.has(shot.id)) say('there are two shots of this name');
    ids.add(shot.id);

    let before = 0;
    for (const { from, to, text } of shot.say) {
      const full = fillFilm(text, longest);
      const unknown = /\{(\w*)\}/.exec(full);
      if (unknown) say(`there is no word ${unknown[0]}: use ${braced(FILM_WORDS)}`);
      if (to > shot.seconds) say(`"${text}" is still there when the shot is over`);
      if (from < before) say(`"${text}" comes while the line before it is still there`);
      before = to;
      const needs = readingTime(full);
      if (to - from < needs)
        say(
          `"${text}" is there for ${(to - from).toFixed(1)} s, but takes ${needs.toFixed(1)} s to read`,
        );
    }

    for (const { model } of shot.outside?.ships ?? [])
      if (!models.has(model)) say(`there is no model "${model}" in vessels.yaml`);

    if (shot.inside) {
      const { room, from, to, people } = shot.inside;
      const box = plan.rooms[room]?.box;
      if (!box) say(`there is no room "${room}"`);
      else {
        const [x0, y0, z0, x1, y1, z1] = box;
        const within = ([x, y, up]: Triple) =>
          x > x0 && x < x1 && y > y0 && y < y1 && up > 0 && up < z1 - z0;
        for (const at of [from, to])
          if (at && !within(at.eye))
            say(`the camera at [${at.eye.join(', ')}] is outside the room`);
        for (const { who, at } of people)
          if (!within([...at, 1])) say(`${who} would stand outside the room`);
      }
      for (const { who } of people)
        if (!characters.has(who)) say(`"${who}" is nobody in crew/characters.yaml`);
    }

    if (shot.orders) {
      const full = shot.orders.map((line) => fillFilm(line, longest));
      const unknown = /\{(\w*)\}/.exec(full.join(' '));
      if (unknown) say(`there is no word ${unknown[0]}: use ${braced(FILM_WORDS)}`);
      const needs = typingTime(full) + ORDERS_STAY;
      if (needs > shot.seconds)
        say(`the orders take ${needs.toFixed(1)} s, but the shot is ${shot.seconds} s long`);
    }
    if (shot.chart && shot.chart.closer >= shot.seconds)
      say('it is over before the chart goes closer');
  }
  return problems;
}

const braced = (words: readonly string[]): string => words.map((word) => `{${word}}`).join(', ');
