/**
 * What the captain hears, as numbers: how loud each of the ship's sounds is in a room
 * (content/ship/sounds.yaml), how something sounds from over there, and how a line of dialog
 * breaks up into syllables. Pure: the sounds themselves are made in the files next to this one.
 */
import {
  CHANCE,
  STEADY,
  type ChanceSound,
  type SoundLevels,
  type Sounds,
  type SteadySound,
} from '../content/sounds';
import type { Place } from '../ship/map';

export interface Mix {
  readonly steady: Readonly<Record<SteadySound, number>>;
  readonly chance: Readonly<Record<ChanceSound, number>>;
  readonly size: number;
  readonly soft: boolean;
}

/** The sounds of a room, a passage, the stairs or the lift. */
export function mixOf(place: Pick<Place, 'id' | 'kind' | 'room'>, sounds: Sounds): Mix {
  const type = place.room?.type ?? (place.kind === 'room' ? undefined : 'passage');
  const levels: SoundLevels = {
    ...sounds.everywhere,
    ...(type && sounds.types[type]),
    ...sounds.rooms[place.id],
  };
  const pick = <Name extends keyof SoundLevels>(names: readonly Name[]) =>
    Object.fromEntries(names.map((name) => [name, levels[name] ?? 0])) as Record<Name, number>;
  return {
    steady: pick(STEADY),
    chance: pick(CHANCE),
    size: levels.size ?? 0,
    soft: levels.soft ?? false,
  };
}

/** A point on the plan: metres from the bow, from starboard, and up. */
export interface At {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

export interface Heard {
  /** 1 at arm's length. */
  readonly gain: number;
  /** -1 left, 1 right. */
  readonly pan: number;
  /** Above this nothing comes through, in hertz: bulkheads swallow the high notes. */
  readonly cut: number;
}

/** Beyond this nobody hears it. */
export const EARSHOT = 16;

/** How something sounds to the captain; `yaw` is where they look, `inside` whether the source is in the same room. */
export function hear(ear: At, yaw: number, source: At, inside: boolean): Heard {
  const [dx, dy, dz] = [source.x - ear.x, source.y - ear.y, source.z - ear.z];
  const flat = Math.hypot(dx, dy);
  const far = Math.hypot(flat, dz);
  if (far > EARSHOT) return { gain: 0, pan: 0, cut: 400 };
  const a = (yaw * Math.PI) / 180;
  const side = flat < 0.05 ? 0 : (dx * Math.cos(a) + dy * Math.sin(a)) / flat;
  // Close by, both ears hear it all the same.
  const pan = side * 0.85 * Math.min(1, flat / 1.2);
  const near = 1 / (1 + Math.max(0, far - 0.8) * 0.75);
  const edge = Math.min(1, (EARSHOT - far) / 4);
  return inside
    ? { gain: near * edge, pan, cut: 16000 / (1 + far * 0.12) }
    : { gain: near * edge * 0.3, pan: pan * 0.6, cut: 650 };
}

/** A syllable of somebody's murmur. Times in seconds. */
export interface Syllable {
  readonly vowel: Vowel;
  readonly at: number;
  readonly long: number;
  readonly stress: boolean;
  /** Starts with a hiss or a stop (s, f, t, k): how much of one. */
  readonly hiss: number;
  /** How the voice goes over the sentence: 1 at its start, sinking; up again in a question. */
  readonly tune: number;
}

export type Vowel = 'a' | 'e' | 'i' | 'o' | 'u';

const PACE = { syllable: 0.15, long: 0.045, word: 0.035, comma: 0.17, stop: 0.3 };

/** Breaks a line into syllables spread over about `seconds`. */
export function syllables(text: string, seconds: number): Syllable[] {
  const out: Syllable[] = [];
  let at = 0;
  for (const sentence of text.match(/[^.!?…]+[.!?…]*/g) ?? []) {
    const asks = sentence.includes('?');
    const words = sentence.match(/[\p{L}\d'’]+[^\p{L}\d'’]*/gu) ?? [];
    const first = out.length;
    for (const word of words) {
      const letters = word.toLowerCase().replace(/[^\p{L}\d]/gu, '');
      const parts = split(letters);
      parts.forEach(({ vowel, hiss, long }, i) => {
        const stress = parts.length > 1 ? i === (parts.length > 3 ? 1 : 0) : letters.length > 3;
        const time = PACE.syllable + (long || stress ? PACE.long : 0);
        out.push({ vowel, hiss, stress, at, long: time, tune: 1 });
        at += time;
      });
      at += /[,;:—–]/.test(word) ? PACE.comma : PACE.word;
    }
    const last = out.length - 1;
    for (let i = first; i <= last; i++) {
      const along = (i - first) / Math.max(1, last - first);
      const rise = asks && along > 0.7 ? (along - 0.7) * 0.9 : 0;
      out[i] = { ...out[i]!, tune: 1.07 - 0.17 * along + rise };
    }
    at += PACE.stop;
  }
  if (out.length === 0) return [];
  const whole = at - PACE.stop;
  const pace = Math.min(1.35, Math.max(0.75, seconds / whole));
  return out.map((one) => ({ ...one, at: one.at * pace, long: one.long * pace }));
}

/** The syllables of one word, by its groups of vowels; a silent e at the end doesn't count. */
function split(letters: string): { vowel: Vowel; hiss: number; long: boolean }[] {
  if (/^\d+$/.test(letters))
    return [...letters].map(() => ({ vowel: 'e', hiss: 0.4, long: false }));
  const groups = [...letters.matchAll(/([^aeiouy]*)([aeiouy]+)/g)];
  if (groups.length > 1 && /[^aeiouy]e$/.test(letters)) groups.pop();
  if (groups.length === 0) return [{ vowel: 'e', hiss: 0.3, long: false }];
  return groups.map(([, before = '', vowels = 'e']) => {
    const main = vowels[0] === 'y' ? 'i' : (vowels[0] as Vowel);
    const hiss = /(s|z|x|sh|ch|c)$/.test(before) ? 1 : /[ftkpqh]$/.test(before) ? 0.55 : 0;
    return { vowel: main, hiss, long: vowels.length > 1 };
  });
}
