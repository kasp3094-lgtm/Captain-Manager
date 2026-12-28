/**
 * Every short sound aboard, as recipes of tones and noise for the desk: steps, doors, the lift,
 * what goes on in the rooms now and then, the interface. `any` gives a random number from 0 to 1.
 */
import type { ChanceSound } from '../content/sounds';
import type { Beat } from '../ship/loader';
import type { Burst, Strike, Tone } from './desk';

type Any = () => number;
const between = (any: Any, a: number, b: number) => a + (b - a) * any();
const pick = <T>(any: Any, list: readonly T[]): T => list[Math.floor(any() * list.length)]!;

/** Struck metal: notes that don't belong together, dying away one after the other. */
function metal(any: Any, freq: number, level: number, fall: number, notes = 5): Tone[] {
  const ratios = [1, 2.27, 3.64, 5.12, 7.13, 9.4];
  return ratios.slice(0, notes).map((ratio, i) => ({
    freq: freq * ratio * between(any, 0.97, 1.03),
    level: level / (1 + i * 0.7),
    fall: fall / (1 + i * 0.55),
    attack: 0.001,
  }));
}

function tick(freq: number, level: number, at = 0, fall = 0.012): Burst {
  return { noise: 'white', band: 'bandpass', freq, q: 1.4, level, at, fall, attack: 0.001 };
}

/** A foot put down: heel, then sole. */
export function step(any: Any, soft: boolean, hurry: boolean): Strike {
  const weight = (hurry ? 1.25 : 1) * between(any, 0.8, 1.1);
  if (soft)
    return {
      tones: [{ freq: 82, to: 48, level: 0.1 * weight, fall: 0.08 }],
      bursts: [
        { noise: 'pink', band: 'lowpass', freq: 700, level: 0.16 * weight, fall: 0.07 },
        { noise: 'pink', band: 'lowpass', freq: 900, level: 0.08 * weight, at: 0.07, fall: 0.06 },
      ],
    };
  return {
    tones: [
      { freq: between(any, 88, 104), to: 50, level: 0.22 * weight, fall: 0.1 },
      // The plate it lands on.
      { freq: between(any, 300, 350), level: 0.026 * weight, fall: 0.16 },
      { freq: between(any, 720, 840), level: 0.014 * weight, fall: 0.12 },
      { freq: between(any, 1500, 1750), level: 0.006 * weight, fall: 0.07 },
    ],
    bursts: [
      tick(between(any, 1500, 2100), 0.36 * weight, 0, 0.03),
      tick(between(any, 800, 1200), 0.26 * weight, between(any, 0.055, 0.075), 0.05),
    ],
  };
}

/** A hatch: the wheel spins, the bolts let go, and the leaf runs into the wall; or all that backwards. */
export function door(any: Any, opening: boolean): Strike {
  // When the leaf starts to run, when it stops, and when the bolts and the wheel move.
  const [run, stop] = opening ? [0.2, 0.74] : [0.02, 0.74];
  const [bolts, wheel] = opening ? [0.17, 0] : [0.8, 0.84];
  const ratchet = [0, 0.045, 0.085, 0.13].map((late, i) =>
    tick(between(any, 2100, 3000), 0.17 - i * 0.02, wheel + late, 0.016),
  );
  return {
    tones: [
      // The wheel's axle, and the rollers under the leaf.
      { freq: 520, to: 610, level: 0.02, at: wheel, attack: 0.04, fall: 0.14 },
      {
        freq: opening ? 58 : 76,
        to: opening ? 82 : 52,
        wave: 'sawtooth',
        cut: 330,
        level: 0.15,
        at: run,
        attack: 0.07,
        fall: stop - run,
      },
      // The leaf comes up against its stop.
      { freq: 74, to: 38, level: opening ? 0.3 : 0.46, at: stop, fall: 0.2 },
      ...metal(any, 168, 0.05, 0.42, 5).map((note) => ({ ...note, at: stop })),
      ...metal(any, 340, 0.045, 0.16, 4).map((note) => ({ ...note, at: bolts })),
    ],
    bursts: [
      ...ratchet,
      tick(1150, 0.34, bolts, 0.04),
      {
        noise: 'pink',
        band: 'bandpass',
        freq: opening ? 900 : 640,
        to: opening ? 640 : 900,
        q: 0.7,
        level: 0.26,
        at: run,
        attack: 0.08,
        fall: stop - run,
      },
      tick(520, 0.42, stop, 0.07),
    ],
  };
}

/** The railgun's loader: each movement (src/ship/loader.ts), from its start to where it stops. */
export function machine(any: Any, beat: Beat): Strike {
  /** A motor or a pump that runs up, and something heavy that arrives. */
  const run = (from: number, to: number, long: number, level: number): Tone => ({
    freq: from,
    to,
    wave: 'sawtooth',
    cut: 420,
    level,
    attack: long * 0.3,
    fall: long * 0.7,
  });
  const arrive = (at: number, weight: number, ring: number): Tone[] => [
    { freq: 78, to: 36, level: 0.42 * weight, at, fall: 0.2 },
    ...metal(any, ring, 0.05 * weight, 0.5, 5).map((note) => ({ ...note, at })),
  ];
  const oil = (from: number, to: number, long: number, level: number): Burst => ({
    noise: 'pink',
    band: 'bandpass',
    freq: from,
    to,
    q: 0.8,
    level,
    attack: long * 0.2,
    fall: long * 0.8,
  });
  switch (beat) {
    case 'drum':
      return {
        tones: [run(92, 128, 1.3, 0.09), ...arrive(1.34, 0.45, 240)],
        bursts: [tick(1900, 0.2, 0, 0.02), ...[0.4, 0.75, 1.05].map((at) => tick(2500, 0.05, at))],
      };
    case 'open':
      return {
        tones: [...arrive(0, 0.35, 210), ...arrive(0.86, 0.5, 180)],
        bursts: [oil(1700, 2600, 0.9, 0.16), tick(900, 0.3, 0.86, 0.05)],
      };
    case 'home':
      return {
        tones: [run(58, 96, 1.4, 0.13), ...arrive(1.38, 1, 142)],
        bursts: [oil(480, 1100, 1.4, 0.3), tick(620, 0.5, 1.38, 0.08)],
      };
    case 'back':
      return {
        tones: [run(88, 60, 1.3, 0.09), ...arrive(1.28, 0.4, 260)],
        bursts: [oil(1000, 520, 1.3, 0.2)],
      };
    case 'shut':
      return {
        tones: arrive(0.88, 1.15, 118),
        bursts: [oil(2400, 1300, 0.9, 0.14), tick(480, 0.6, 0.88, 0.1)],
      };
  }
}

/** The lift arriving: the brake bites, and a bell that has been painted over more than once. */
export const ARRIVED: Strike = {
  tones: [
    { freq: 66, to: 40, level: 0.26, fall: 0.18 },
    { freq: 183, level: 0.05, fall: 0.4 },
    { freq: 417, level: 0.03, fall: 0.25 },
    { freq: 1175, level: 0.045, at: 0.24, attack: 0.001, fall: 0.5 },
    { freq: 2780, level: 0.02, at: 0.24, attack: 0.001, fall: 0.22 },
    { freq: 4460, level: 0.01, at: 0.24, attack: 0.001, fall: 0.12 },
  ],
  bursts: [tick(620, 0.3, 0, 0.06), tick(3200, 0.12, 0.24, 0.01)],
};

/** The boatswain's pipe before a ship-wide call. */
export const PIPE: Strike = {
  tones: [
    { freq: 1180, to: 1220, level: 0.07, attack: 0.03, fall: 0.3 },
    { freq: 1220, to: 1860, level: 0.09, at: 0.2, attack: 0.09, fall: 0.35 },
    { freq: 1850, to: 1835, level: 0.1, at: 0.42, attack: 0.05, fall: 1.1 },
    { freq: 3700, to: 3670, level: 0.015, at: 0.42, attack: 0.05, fall: 0.8 },
    { freq: 1835, to: 1190, level: 0.07, at: 1.05, attack: 0.05, fall: 0.35 },
  ],
  bursts: [
    { noise: 'white', band: 'bandpass', freq: 1840, q: 3, level: 0.09, attack: 0.1, fall: 1.2 },
  ],
};

/** What is heard now and then, and seconds between two of them at level 1. */
export const CHANCES: Readonly<Record<ChanceSound, { every: number; make: (any: Any) => Strike }>> =
  {
    consoles: {
      every: 2.6,
      make: (any) => {
        const kind = any();
        const freq = pick(any, [1046.5, 1318.5, 1568, 1760]);
        const beep = (at: number, up = 1): Tone => ({
          freq: freq * up,
          wave: 'triangle',
          level: 0.035,
          attack: 0.004,
          fall: 0.11,
          at,
        });
        if (kind < 0.25) return { tones: [beep(0)] };
        if (kind < 0.42) return { tones: [beep(0), beep(0.13, pick(any, [1, 1.335, 0.75]))] };
        if (kind < 0.55) return { bursts: [tick(2400, 0.1), tick(1500, 0.08, 0.03)] };
        // Someone typing.
        let at = 0;
        return {
          bursts: Array.from({ length: 4 + Math.floor(any() * 7) }, () => {
            at += between(any, 0.07, 0.19);
            return tick(between(any, 1700, 3300), between(any, 0.05, 0.1), at, 0.014);
          }),
        };
      },
    },
    tools: {
      every: 6.5,
      make: (any) => {
        if (any() < 0.4) {
          const pace = between(any, 0.035, 0.06);
          const clicks = 5 + Math.floor(any() * 8);
          return {
            bursts: Array.from({ length: clicks }, (_, i) => tick(2900, 0.13, i * pace, 0.01)),
            tones: Array.from({ length: clicks }, (_, i) => ({
              freq: 1900,
              level: 0.012,
              at: i * pace,
              fall: 0.02,
            })),
          };
        }
        const freq = between(any, 420, 980);
        const again = any() < 0.5 ? between(any, 0.16, 0.4) : 0;
        return {
          tones: [
            ...metal(any, freq, 0.07, between(any, 0.25, 0.7)),
            ...(again ? metal(any, freq, 0.05, 0.3).map((note) => ({ ...note, at: again })) : []),
          ],
          bursts: [tick(2200, 0.2, 0, 0.02)],
        };
      },
    },
    dishes: {
      every: 1.5,
      make: (any) => {
        const freq = between(any, 1900, 3600);
        const cup = any() < 0.3;
        return {
          tones: [
            ...metal(any, cup ? freq * 0.45 : freq, 0.035, cup ? 0.14 : 0.24, 3),
            ...(any() < 0.4
              ? metal(any, freq * 1.1, 0.02, 0.15, 3).map((note) => ({ ...note, at: 0.09 }))
              : []),
          ],
          bursts: [tick(cup ? 900 : 4200, 0.07, 0, 0.012)],
        };
      },
    },
    weights: {
      every: 4,
      make: (any) => ({
        tones: [
          { freq: 72, to: 44, level: 0.26, fall: 0.16 },
          ...metal(any, between(any, 260, 420), 0.07, 0.4, 5),
          ...metal(any, 340, 0.03, 0.25, 4).map((note) => ({ ...note, at: 0.11 })),
        ],
        bursts: [tick(900, 0.18, 0, 0.03)],
      }),
    },
    steam: {
      every: 11,
      make: (any) => ({
        bursts: [
          {
            noise: 'white',
            band: 'highpass',
            freq: between(any, 2200, 3400),
            to: 5200,
            level: 0.09,
            attack: 0.05,
            fall: between(any, 0.5, 1.3),
          },
          tick(700, 0.12, 0, 0.03),
        ],
      }),
    },
    water: {
      every: 9,
      make: (any) => {
        const drops = 4 + Math.floor(any() * 6);
        return {
          tones: Array.from({ length: drops }, (_, i) => {
            const freq = between(any, 700, 1500);
            return {
              freq,
              to: freq * 1.7,
              level: 0.02,
              at: i * between(any, 0.1, 0.16),
              fall: 0.05,
            };
          }),
          bursts: [
            {
              noise: 'pink',
              band: 'bandpass',
              freq: 1900,
              q: 0.6,
              level: 0.12,
              attack: 0.12,
              fall: between(any, 0.8, 2),
            },
          ],
        };
      },
    },
    monitor: {
      every: 1.25,
      make: () => ({ tones: [{ freq: 988, level: 0.03, attack: 0.006, fall: 0.12 }] }),
    },
    creak: {
      every: 22,
      make: (any) => {
        const freq = between(any, 70, 130);
        return {
          tones: [
            {
              freq,
              to: freq * between(any, 0.7, 1.35),
              wave: 'sawtooth',
              cut: 330,
              level: 0.09,
              attack: between(any, 0.2, 0.5),
              fall: between(any, 0.7, 1.6),
            },
            ...metal(any, freq * 3.1, 0.02, 1.1, 3),
          ],
        };
      },
    },
    knocks: {
      every: 13,
      make: (any) => {
        if (any() < 0.35)
          // A hatch, two compartments off: only the thump and its ring get through.
          return {
            tones: [
              { freq: 62, to: 34, level: 0.34, fall: 0.3 },
              { freq: 71, to: 40, level: 0.2, at: 0.16, fall: 0.24 },
              ...metal(any, between(any, 120, 150), 0.05, 1.2, 3),
            ],
            bursts: [{ noise: 'brown', band: 'lowpass', freq: 260, level: 0.4, fall: 0.25 }],
          };
        const freq = between(any, 210, 420);
        const pace = between(any, 0.13, 0.4);
        const knocks = 2 + Math.floor(any() * 4);
        return {
          tones: Array.from({ length: knocks }, (_, i) =>
            metal(any, freq, 0.05 * between(any, 0.5, 1), 0.3, 3).map((note) => ({
              ...note,
              at: i * pace * between(any, 0.95, 1.05),
            })),
          ).flat(),
        };
      },
    },
  };

export type Ui =
  | 'tap'
  | 'type'
  | 'open'
  | 'shut'
  | 'order'
  | 'radio'
  | 'saved'
  | 'good'
  | 'bad'
  | 'known'
  | 'ready'
  | 'outcome';

const note = (freq: number, at: number, fall: number, level = 0.06): Tone => ({
  freq,
  at,
  fall,
  level,
  wave: 'triangle',
  attack: 0.006,
});

/** The interface. */
export const UI: Readonly<Record<Ui, Strike>> = {
  // A switch: down, and up again.
  tap: { bursts: [tick(1900, 0.2, 0, 0.012), tick(3100, 0.09, 0.045, 0.01)] },
  // A letter comes up on a console.
  type: { bursts: [tick(2400, 0.07, 0, 0.007), tick(5200, 0.02, 0, 0.004)] },
  // The catches of the tablet's case.
  open: {
    tones: [note(392, 0.12, 0.14, 0.03)],
    bursts: [tick(1100, 0.24, 0, 0.02), tick(1500, 0.18, 0.06, 0.02), tick(2600, 0.06, 0.12)],
  },
  shut: {
    tones: [{ freq: 130, to: 80, level: 0.08, fall: 0.07 }],
    bursts: [tick(800, 0.3, 0, 0.03), tick(1700, 0.16, 0.07, 0.015)],
  },
  order: { tones: [note(587.3, 0, 0.12), note(880, 0.07, 0.24)], bursts: [tick(1800, 0.08)] },
  // Somebody presses the key of an intercom: a click and a breath of static.
  radio: {
    bursts: [
      tick(1300, 0.16, 0, 0.02),
      { noise: 'white', band: 'bandpass', freq: 2100, q: 0.8, level: 0.035, at: 0.02, fall: 0.11 },
      tick(1700, 0.07, 0.15, 0.015),
    ],
  },
  saved: { tones: [note(659.3, 0, 0.1, 0.035), note(880, 0.09, 0.2, 0.035)] },
  good: { tones: [note(659.3, 0, 0.3, 0.05), note(987.8, 0.09, 0.45, 0.045)] },
  bad: { tones: [note(392, 0, 0.3, 0.06), note(369.9, 0.1, 0.5, 0.055)] },
  known: { tones: [note(587.3, 0, 0.3, 0.045)] },
  ready: { tones: [note(440, 0, 0.18, 0.025), note(659.3, 0.06, 0.24, 0.02)] },
  outcome: {
    tones: [
      note(293.7, 0, 1.6, 0.06),
      note(440, 0.06, 1.6, 0.05),
      note(587.3, 0.12, 1.8, 0.045),
      note(740, 0.2, 2, 0.035),
    ],
  },
};
