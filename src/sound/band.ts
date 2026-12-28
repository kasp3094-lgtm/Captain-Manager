/**
 * The band that plays the opening film's music (src/sound/score.ts): a few instruments made on the spot,
 * in a hall much larger than anything aboard. It begins a piece when it is told to, writes down what
 * comes next just before it is due, and lets the last piece die away under the new one.
 */
import type { Mood } from '../content/film';
import type { Desk } from './desk';
import { SCORE, type Note, type Piece, type Voice } from './score';

/** Seconds: notes are written down this long before they sound. */
const AHEAD = 0.35;
/** Seconds the hall rings for, and how much of it is heard. */
const HALL = { seconds: 3.6, level: 0.5 };
/** Next to the levels of the instruments. */
const LOUD = 1;

const hertz = (semitones: number): number => 110 * 2 ** (semitones / 12);

export class Band {
  private readonly level: GainNode;
  private readonly hall: ConvolverNode;
  /** The piece that is on, where it goes, when it began, the next of its notes and how often it has gone
   * round its end. */
  private now: { piece: Piece; out: GainNode; began: number; next: number; round: number } | null =
    null;

  constructor(
    private readonly desk: Desk,
    out: AudioNode,
  ) {
    const { context } = desk;
    this.level = new GainNode(context, { gain: LOUD });
    this.level.connect(out);
    this.hall = new ConvolverNode(context, { buffer: desk.hall(HALL.seconds) });
    this.hall.connect(new GainNode(context, { gain: HALL.level })).connect(this.level);
  }

  /** Begins a piece; what is on dies away under it. */
  play(mood: Mood): void {
    const { desk } = this;
    this.end(0.55);
    // It may have been told to stop before.
    this.level.gain.cancelScheduledValues(desk.now);
    this.level.gain.setTargetAtTime(LOUD, desk.now, 0.02);
    const out = new GainNode(desk.context, { gain: 1 });
    out.connect(this.level);
    out.connect(this.hall);
    this.now = { piece: SCORE[mood], out, began: desk.now + 0.03, next: 0, round: 0 };
    this.update();
  }

  /** One stroke of everything there is. */
  hit(): void {
    const { desk, now } = this;
    if (!now) return;
    drum(desk, now.out, desk.now, 1.25);
    for (const [pitch, level] of [
      [-19, 0.16],
      [-7, 0.12],
      [0, 0.08],
      [5, 0.06],
    ] as const)
      held(desk, now.out, desk.now, {
        pitch,
        level,
        long: 0.5,
        ...{ wave: 'sawtooth', detune: [-7, 6], attack: 0.012, fall: 1.1 },
        cut: [1500, 1500, 160],
      });
  }

  /** Once a frame: writes down what is due next. */
  update(): void {
    const { now, desk } = this;
    if (!now) return;
    const { piece } = now;
    const [from, to] = piece.again;
    for (;;) {
      let note = piece.notes[now.next];
      if (!note || note.at >= to) {
        // Round its end once more.
        now.next = piece.notes.findIndex(({ at }) => at >= from);
        now.round++;
        note = piece.notes[now.next]!;
      }
      const when = now.began + note.at + now.round * (to - from);
      if (when > desk.now + AHEAD) return;
      now.next++;
      // Nothing is made up for: after a pause the piece goes on where it would be by now.
      if (when > desk.now - 0.1) PLAY[note.by](desk, now.out, Math.max(when, desk.now), note);
    }
  }

  /** Enough: silent within so many seconds. */
  stop(seconds = 1): void {
    if (!this.now) return;
    const { now } = this.desk;
    this.end(seconds / 3);
    this.level.gain.cancelScheduledValues(now);
    this.level.gain.setTargetAtTime(0, now, seconds / 3);
  }

  private end(tau: number): void {
    this.now?.out.gain.setTargetAtTime(0, this.desk.now, tau);
    this.now = null;
  }
}

/** A note that is held: how it is made. */
interface Held {
  readonly pitch: number;
  readonly level: number;
  /** Seconds: until it is loudest, until it is let go, and until it has died away after that. */
  readonly attack: number;
  readonly long: number;
  readonly fall: number;
  readonly wave: OscillatorType;
  /** Cents beside the note, one voice for each. */
  readonly detune: readonly number[];
  /** Hertz above which it is softened: at first, when it is loudest, and at the end. */
  readonly cut: readonly [number, number, number];
  /** Cents it trembles by. */
  readonly tremble?: number;
}

function held(
  desk: Desk,
  out: AudioNode,
  when: number,
  { pitch, level, attack, long, fall, wave, detune, cut, tremble = 0 }: Held,
): void {
  const { context } = desk;
  const end = when + Math.max(long, attack);
  const gone = end + fall;
  const gain = new GainNode(context, { gain: 0 });
  gain.gain.setValueAtTime(0, when);
  gain.gain.linearRampToValueAtTime(level / detune.length, when + attack);
  gain.gain.setTargetAtTime(0, end, fall / 4.5);
  const soft = new BiquadFilterNode(context, { type: 'lowpass', frequency: cut[0], Q: 0.6 });
  soft.frequency.setValueAtTime(cut[0], when);
  soft.frequency.linearRampToValueAtTime(cut[1], when + attack);
  soft.frequency.setTargetAtTime(cut[2], when + attack, Math.max(0.05, (gone - when - attack) / 2));
  soft.connect(gain).connect(out);
  let shake: GainNode | null = null;
  if (tremble > 0) {
    const slow = new OscillatorNode(context, { frequency: 4.7 });
    shake = new GainNode(context, { gain: 0 });
    shake.gain.setValueAtTime(0, when + attack);
    shake.gain.linearRampToValueAtTime(tremble, when + attack + 0.7);
    slow.connect(shake);
    slow.start(when);
    slow.stop(gone);
  }
  for (const cents of detune) {
    const osc = new OscillatorNode(context, { type: wave, frequency: hertz(pitch), detune: cents });
    shake?.connect(osc.detune);
    osc.connect(soft);
    osc.start(when);
    osc.stop(gone);
  }
}

function drum(desk: Desk, out: AudioNode, when: number, loud: number): void {
  desk.strike(
    {
      tones: [
        { freq: 104, to: 41, level: 0.5, attack: 0.004, fall: 0.75 },
        { freq: 168, to: 70, level: 0.14, attack: 0.002, fall: 0.2 },
      ],
      bursts: [
        { noise: 'pink', band: 'lowpass', freq: 950, to: 180, level: 0.4, fall: 0.16 },
        { noise: 'white', band: 'bandpass', freq: 1900, q: 0.8, level: 0.05, fall: 0.03 },
      ],
    },
    out,
    loud * 0.62,
    when,
  );
}

type Play = (desk: Desk, out: AudioNode, when: number, note: Note) => void;

const PLAY: Readonly<Record<Voice, Play>> = {
  strings: (desk, out, when, { pitch, long, loud }) =>
    pitch.forEach((one, i) => {
      const low = one < -10;
      held(desk, out, when + i * 0.05, {
        pitch: one,
        long,
        // The lowest carry the others.
        level: loud * (low ? 0.12 : one < 0 ? 0.075 : 0.052),
        wave: low ? 'triangle' : 'sawtooth',
        detune: low ? [0] : [-6, 5],
        attack: Math.min(1.5, long * 0.3),
        fall: 1.6,
        cut: [320, 980, 520],
      });
    }),
  horn: (desk, out, when, { pitch: [pitch = 0], long, loud }) =>
    held(desk, out, when, {
      pitch,
      long,
      level: loud * 0.085,
      ...{ wave: 'sawtooth', detune: [-3, 3], attack: 0.14, fall: 0.7, tremble: 7 },
      cut: [260, 1250, 700],
    }),
  bow: (desk, out, when, { pitch: [pitch = 0], long, loud }) => {
    for (const [up, level] of [
      [0, 0.15],
      [12, 0.07],
    ] as const)
      held(desk, out, when, {
        pitch: pitch + up,
        long: long * 0.5,
        level: loud * level,
        ...{ wave: 'sawtooth', detune: [-4, 5], attack: 0.014, fall: 0.2 },
        cut: [900, 780, 240],
      });
  },
  bell: (desk, out, when, { pitch: [pitch = 0], loud }) =>
    desk.strike(
      {
        tones: [
          { freq: hertz(pitch), level: 0.05, attack: 0.006, fall: 2.6 },
          { freq: hertz(pitch + 12), level: 0.016, attack: 0.004, fall: 1.3 },
          { freq: hertz(pitch + 24.1), level: 0.005, attack: 0.002, fall: 0.5 },
        ],
      },
      out,
      loud,
      when,
    ),
  drum: (desk, out, when, { loud }) => drum(desk, out, when, loud),
  // A bulkhead that gives: a breath of noise through a pipe, sinking.
  groan: (desk, out, when, { pitch: [pitch = 0], long, loud }) =>
    desk.strike(
      {
        tones: [
          { freq: hertz(pitch), to: hertz(pitch - 1.6), level: 0.05, attack: 0.9, fall: long },
        ],
        bursts: [2, 3.02, 5.3].map((up, i) => ({
          noise: 'pink',
          band: 'bandpass',
          freq: hertz(pitch) * up,
          to: hertz(pitch) * up * 0.86,
          q: 24,
          level: 0.34 / (i + 1),
          attack: 0.7 + i * 0.3,
          fall: long,
        })),
      },
      out,
      loud,
      when,
    ),
};
