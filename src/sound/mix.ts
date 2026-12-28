/**
 * What the captain hears, as numbers: how loud each of the ship's sounds is in a room
 * (content/ship/sounds.yaml), and how something sounds from over there. Pure: the sounds
 * themselves are made in the files next to this one.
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
