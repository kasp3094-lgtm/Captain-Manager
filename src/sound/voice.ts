/**
 * How people sound when they talk: not words but the tune of them, a murmur in each person's own
 * voice, syllable by syllable along with the line on screen. A buzz (the vocal cords) goes
 * through three narrow bands (the mouth), which move from vowel to vowel.
 */
import { hash, type Look } from '../sim/crew';
import type { Desk } from './desk';
import type { Syllable, Vowel } from './mix';

export interface Throat {
  /** Hertz. */
  readonly pitch: number;
  /** How much higher than a tall man's the bands are. */
  readonly small: number;
}

/** Someone's voice, from how they are built; `name` sets apart two people built alike. */
export function throatOf(
  { frame, height, age }: Pick<Look, 'frame' | 'height' | 'age'>,
  name: string,
): Throat {
  const own = ((hash(name) % 997) / 997) * 2 - 1;
  return {
    pitch: 150 * 2 ** (-0.42 * frame + 0.13 * own - (age > 50 ? 0.06 : 0)),
    small: (1.09 - 0.085 * frame) / height,
  };
}

/** The first three bands of each vowel, in hertz. */
const VOWELS: Readonly<Record<Vowel, readonly [number, number, number]>> = {
  a: [710, 1120, 2440],
  e: [540, 1780, 2480],
  i: [320, 2150, 2900],
  o: [500, 910, 2400],
  u: [340, 900, 2260],
};
const BANDS = [
  { q: 7, level: 1 },
  { q: 10, level: 0.5 },
  { q: 11, level: 0.2 },
] as const;

/** Someone talking now; they can be cut short. */
export interface Talk {
  readonly until: number;
  stop(): void;
}

export function murmur(
  desk: Desk,
  { pitch, small }: Throat,
  parts: readonly Syllable[],
  to: AudioNode,
  level = 1,
): Talk {
  const { context } = desk;
  const start = desk.now + 0.03;
  const last = parts.at(-1);
  const until = start + (last ? last.at + last.long : 0) + 0.15;
  const all = new GainNode(context, { gain: level });
  all.connect(to);

  const cords = new OscillatorNode(context, { type: 'sawtooth', frequency: pitch });
  const loud = new GainNode(context, { gain: 0 });
  const mouth = BANDS.map(({ q, level: share }, i) => {
    const frequency = VOWELS.e[i]! * small;
    const band = new BiquadFilterNode(context, { type: 'bandpass', frequency, Q: q });
    cords
      .connect(band)
      .connect(new GainNode(context, { gain: share }))
      .connect(loud);
    return band;
  });
  loud
    .connect(new BiquadFilterNode(context, { type: 'lowpass', frequency: 2300, Q: 0.4 }))
    .connect(all);

  const breath = desk.hiss('white');
  const teeth = new BiquadFilterNode(context, { type: 'bandpass', frequency: 4300, Q: 0.8 });
  const puff = new GainNode(context, { gain: 0 });
  breath.connect(teeth).connect(puff).connect(all);

  parts.forEach(({ vowel, at, long, stress, hiss, tune }, k) => {
    const t = start + at;
    const note = pitch * tune * (stress ? 1.09 : 0.98) * (0.98 + Math.random() * 0.04);
    cords.frequency.setTargetAtTime(note, t, 0.035);
    mouth.forEach((band, i) => {
      band.frequency.setTargetAtTime(VOWELS[vowel][i]! * small, t, 0.03);
    });
    // Open for the vowel, nearly closed before the next one, and shut for a pause.
    const open = stress ? 1 : 0.7;
    const next = parts[k + 1];
    const pause = !next || next.at - at - long > 0.07;
    loud.gain.setTargetAtTime(open, t + (hiss > 0 ? 0.03 : 0), 0.018);
    loud.gain.setTargetAtTime(pause ? 0 : 0.1, t + long * (pause ? 0.85 : 0.74), 0.024);
    if (hiss > 0) {
      puff.gain.setTargetAtTime(0.05 * hiss, t - 0.02, 0.008);
      puff.gain.setTargetAtTime(0, t + 0.025, 0.014);
    }
  });

  cords.start(start);
  breath.start(start, Math.random() * 3);
  cords.stop(until);
  breath.stop(until);
  return {
    until,
    stop: () => {
      if (desk.now >= until) return;
      all.gain.setTargetAtTime(0, desk.now, 0.03);
      cords.stop(desk.now + 0.2);
      breath.stop(desk.now + 0.2);
    },
  };
}

/** Over the intercom or the radio: a narrow, slightly torn sound. */
export function radio(desk: Desk, to: AudioNode): AudioNode {
  const { context } = desk;
  const low = new BiquadFilterNode(context, { type: 'highpass', frequency: 480, Q: 0.7 });
  const torn = new WaveShaperNode(context, {
    curve: Float32Array.from({ length: 257 }, (_, i) => Math.tanh((i / 128 - 1) * 5) * 0.4),
  });
  const high = new BiquadFilterNode(context, { type: 'lowpass', frequency: 2700, Q: 1.1 });
  low.connect(torn).connect(high).connect(to);
  return low;
}

/** A few syllables of nothing in particular, for people talking among themselves. */
export function chat(any: () => number): Syllable[] {
  const vowels: readonly Vowel[] = ['a', 'e', 'e', 'i', 'o', 'u'];
  let at = 0;
  const count = 3 + Math.floor(any() * 9);
  return Array.from({ length: count }, (_, i) => {
    const long = 0.12 + any() * 0.09;
    const one: Syllable = {
      vowel: vowels[Math.floor(any() * vowels.length)]!,
      at,
      long,
      stress: any() < 0.35,
      hiss: any() < 0.3 ? 0.7 : 0,
      tune: 1.06 - (0.15 * i) / count,
    };
    at += long + (any() < 0.3 ? 0.05 : 0.01);
    return one;
  });
}
