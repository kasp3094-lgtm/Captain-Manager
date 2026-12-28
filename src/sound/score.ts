/**
 * What is played under the opening film: a piece for each of its moods (`music` in content/film.yaml),
 * written down note by note. The band (src/sound/band.ts) plays it, from the moment the shot is there: a
 * piece that has to wait for the next one goes round its end again. All of it lies round D, where the
 * music of the title screen is at home, and begins and ends with the same four notes of the horn.
 */
import type { Mood } from '../content/film';

/** Who plays: held strings, a horn, short low strokes of a bow, a few plucked notes, the big drum, and
 * steel under strain. */
export type Voice = 'strings' | 'horn' | 'bow' | 'bell' | 'drum' | 'groan';

export interface Note {
  /** Seconds after the piece begins. */
  readonly at: number;
  readonly by: Voice;
  /** Semitones above A2 (110 Hz); the strings hold several at once. */
  readonly pitch: readonly number[];
  /** Seconds until it is let go. */
  readonly long: number;
  /** How loud, next to what is usual for that voice. */
  readonly loud: number;
}

export interface Piece {
  /** In the order they are played. */
  readonly notes: readonly Note[];
  /** Seconds: from where to where it goes round once it has come to its end. */
  readonly again: readonly [number, number];
}

const NAMES: Readonly<Record<string, number>> = { C: -9, D: -7, E: -5, F: -4, G: -2, A: 0, B: 2 };

/** Semitones above A2, from a name such as D3, Bb1 or F#4. */
export function pitchOf(name: string): number {
  const [, letter, sign, octave] = /^([A-G])([#b]?)(\d)$/.exec(name) ?? [];
  if (!letter) throw new Error(`"${name}" is no note`);
  const bent = sign === '#' ? 1 : sign === 'b' ? -1 : 0;
  return NAMES[letter]! + bent + (Number(octave) - 2) * 12;
}

/** `names`: one note, or several with spaces between them. */
const note = (at: number, by: Voice, names: string, long: number, loud = 1): Note => ({
  at,
  by,
  pitch: names.split(' ').filter(Boolean).map(pitchOf),
  long,
  loud,
});
const strings = (at: number, names: string, long: number, loud = 1): Note =>
  note(at, 'strings', names, long, loud);
const horn = (at: number, name: string, long: number, loud = 1): Note =>
  note(at, 'horn', name, long, loud);
const bell = (at: number, name: string, loud = 1): Note => note(at, 'bell', name, 1, loud);
const drum = (at: number, loud = 1): Note => note(at, 'drum', '', 1, loud);

const piece = (again: readonly [number, number], ...notes: readonly (Note | Note[])[]): Piece => ({
  notes: notes.flat().sort((a, b) => a.at - b.at),
  again,
});

/** The bow's eighths under a bar of two seconds: how loud each of them is. */
const EIGHTHS = [1, 0.45, 0.6, 0.45, 0.85, 0.45, 0.65, 0.5];
/** Bars of the bow on one string, with a step up just before each comes round again. */
const bars = (from: number, many: number, name: string, up: string, loud = 1): Note[] =>
  Array.from({ length: many * 8 }, (_, i) =>
    note(from + i / 4, 'bow', i % 8 === 6 ? up : name, 0.2, EIGHTHS[i % 8]! * loud),
  );
/** The drum under them. */
const march = (from: number, many: number, loud = 1): Note[] =>
  Array.from({ length: many }, (_, i) => [
    drum(from + i * 2, 0.8 * loud),
    drum(from + i * 2 + 0.75, 0.35 * loud),
    drum(from + i * 2 + 1, 0.55 * loud),
    drum(from + i * 2 + 1.75, 0.3 * loud),
  ]).flat();
/** Plucked notes, one after the other. */
const run = (from: number, step: number, names: string, loud = 1): Note[] =>
  names.split(' ').map((name, i) => bell(from + i * step, name, loud));

export const SCORE: Readonly<Record<Mood, Piece>> = {
  // The sun comes up: one long low fifth, then the whole chord, and the horn's four notes.
  dawn: piece(
    [6, 12],
    strings(0, 'D1 D2 A2', 12, 0.9),
    horn(1.6, 'A3', 1, 0.7),
    horn(2.7, 'D4', 2.5, 0.9),
    strings(3.4, 'D3 F#3 A3 E4', 8.6, 0.9),
    horn(5.4, 'E4', 1.1, 0.9),
    horn(6.6, 'F#4', 3, 1),
    drum(3.4, 0.5),
  ),

  // Room, and far too much of it.
  wide: piece(
    [7, 14],
    run(0.35, 0.29, 'D5 A4 F#5 E5 B4 D5 A5 F#5', 0.6),
    strings(0, 'B1 F#2 D3 F#3', 3.9, 0.75),
    strings(3.5, 'G1 D2 B2 D3', 3.9, 0.75),
    bell(4.4, 'B4', 0.7),
    bell(5.6, 'F#5', 0.6),
    strings(7, 'A1 E2 D3 E3', 3.9, 0.75),
    bell(7.6, 'E5', 0.7),
    bell(8.8, 'D5', 0.6),
    // Beyond the line.
    strings(10.4, 'Bb1 F2 D3 A3', 4, 0.8),
    bell(10.8, 'A4', 0.7),
    bell(12.2, 'E5', 0.5),
    drum(10.4, 0.4),
  ),

  // The wreck, and then who is still there: half a step too low, and a heart that beats faster.
  cold: piece(
    [13, 17],
    strings(0, 'D2 A2 F3', 9.4, 0.75),
    note(0.6, 'groan', 'D2', 3),
    bell(1.4, 'D5', 0.8),
    bell(2.7, 'F5', 0.7),
    bell(4, 'E5', 0.8),
    note(4.8, 'groan', 'A2', 3, 0.7),
    drum(5.7, 0.7),
    bell(5.8, 'A4', 0.8),
    strings(9, 'C#2 G#2 E3', 4.4, 1),
    drum(9, 0.7),
    drum(11, 0.6),
    note(10.4, 'groan', 'C#2', 3),
    strings(13, 'D1 D2 A2 F3', 4.4, 1.1),
    horn(13, 'D3', 3.2, 1),
    drum(13, 1),
    drum(14, 0.5),
    drum(15, 0.6),
    drum(16, 0.7),
  ),

  // Our ship: she isn't pretty, but she goes.
  pulse: piece(
    [30.5, 34.5],
    bars(0, 4, 'D2', 'F2', 0.9),
    bars(8, 1, 'Bb1', 'D2'),
    bars(10, 1, 'C2', 'E2'),
    bars(12, 3, 'D2', 'F2'),
    bars(18, 2, 'Bb1', 'D2'),
    bars(22, 1, 'F2', 'A2'),
    bars(24, 1, 'C2', 'E2'),
    bars(26, 1, 'G1', 'B1', 0.9),
    bars(28, 1, 'A1', 'C#2', 0.8),
    march(0, 7, 0.8),
    march(14, 6, 1),
    march(26, 2, 0.7),
    strings(0, 'D2 A2 F3 A3', 8.2, 0.7),
    strings(8, 'Bb1 F2 D3 F3', 2.2, 0.8),
    strings(10, 'C2 G2 E3 G3', 2.2, 0.8),
    strings(12, 'D2 A2 F3 A3', 6.2, 0.8),
    strings(18, 'Bb1 F2 D3 F3', 4.2, 0.8),
    strings(22, 'F2 C3 F3 A3', 2.2, 0.8),
    strings(24, 'C2 G2 E3 G3', 2.2, 0.8),
    strings(26, 'G1 D2 B2 G3', 2.3, 0.9),
    strings(28, 'A1 E2 D3 A3', 2.7, 0.9),
    // Home.
    strings(30.5, 'D1 D2 A2 D3 F#3', 4.6, 1),
    drum(30.5, 0.8),
    horn(1, 'A3', 0.45, 0.8),
    horn(1.5, 'D4', 1.4, 0.9),
    horn(3, 'E4', 0.45, 0.8),
    horn(3.5, 'F4', 1.4, 0.9),
    horn(5, 'A4', 2.4, 0.9),
    horn(8, 'F4', 1.4, 0.9),
    horn(9.5, 'D4', 0.45, 0.8),
    horn(10, 'E4', 1.8, 0.9),
    horn(12, 'D4', 1.8, 0.9),
    horn(22, 'A3', 0.9, 0.7),
    horn(23, 'C4', 0.9, 0.7),
    horn(24, 'E4', 1.6, 0.8),
    horn(26, 'D4', 1.8, 0.9),
    horn(28, 'E4', 2.2, 0.9),
    horn(30.5, 'F#4', 2.6, 1),
  ),

  // An empty chair.
  still: piece(
    [8.6, 14],
    strings(0, 'D2 A2', 8.8, 0.5),
    bell(1, 'A4', 1),
    bell(2.4, 'D5', 0.9),
    bell(3.8, 'C#5', 1),
    bell(5.6, 'A4', 0.8),
    bell(7, 'F#4', 0.9),
    // Who will sit in it.
    strings(8.6, 'G1 D2 B2 F#3', 5.6, 0.6),
    bell(9.4, 'B4', 0.9),
    bell(10.6, 'D5', 0.9),
    bell(11.8, 'F#5', 1),
  ),

  // Orders, letter by letter.
  orders: piece(
    [8, 16],
    strings(0, 'D2 A2', 8.2, 0.55),
    strings(4, 'D3 E3', 4.2, 0.45),
    strings(8, 'C2 G2 D3 E3', 4.2, 0.65),
    strings(12, 'Bb1 F2 D3 A3', 4.2, 0.75),
    Array.from({ length: 16 }, (_, i) => drum(i, i % 4 === 0 ? 0.42 : 0.2)),
    bell(12.2, 'A4', 0.8),
    bell(13.6, 'D5', 0.7),
  ),

  // Out, and on our own: the horn's four notes once more.
  away: piece(
    [7, 14],
    strings(0, 'B1 F#2 D3 F#3', 3.8, 0.9),
    horn(0.6, 'F#3', 0.9, 0.7),
    horn(1.6, 'B3', 1.7, 0.8),
    drum(0, 0.6),
    strings(3.5, 'G1 D2 B2 D3 G3', 3.8, 1),
    horn(3.6, 'D4', 1.3, 0.9),
    horn(5, 'B3', 1.8, 0.8),
    drum(3.5, 0.6),
    strings(7, 'D1 D2 A2 D3 F#3 A3', 5.6, 1.15),
    drum(7, 1),
    horn(7.2, 'A3', 0.9, 0.9),
    horn(8.2, 'D4', 1.6, 1),
    horn(10, 'E4', 0.9, 1),
    horn(11, 'F#4', 3, 1.05),
    strings(12.4, 'D1 D2 A2 E3', 3.4, 0.7),
    drum(13.6, 0.5),
  ),
};
