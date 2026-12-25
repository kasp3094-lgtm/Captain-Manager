/**
 * The crew's recorded movements (public/assets/crew/moves.bin, written by art/people/moves.py):
 * unpacks them when first used, and poses a person at any moment of one.
 */
import { asset, patiently } from '../files';
import { Pack } from '../pack';
import { BONE, type Pose } from './skeleton';
import { normalise } from './turns';

export type MoveKind = 'stand' | 'sit' | 'gait' | 'talk' | 'lie';

/** The calmest way of standing, for having a picture taken: hands down, head straight. */
export const POSING = 'stand-2';

interface MoveRef {
  readonly kind: MoveKind;
  readonly frames: number;
  readonly fps: number;
  readonly turns: number;
  readonly hips: number;
  /** One cycle of steps goes this far, in hip heights. */
  readonly travel?: number;
  /** Hips above the resting height while seated, in hip heights. */
  readonly seat?: number;
}

interface MovesHead {
  readonly bones: { readonly whole: readonly number[]; readonly upper: readonly number[] };
  readonly moves: Readonly<Record<string, MoveRef>>;
}

export interface Clip {
  readonly name: string;
  readonly kind: MoveKind;
  readonly frames: number;
  readonly fps: number;
  /** Seconds. */
  readonly length: number;
  readonly travel: number;
  readonly seat: number;
  readonly bones: readonly number[];
  /** Per frame and bone x, y, z, w (/ 32767). */
  readonly turns: Int16Array;
  /** Per frame, from the rest pose, in 1/16384 of the hip height. */
  readonly hips: Int16Array;
}

export class Moves {
  private readonly ready = new Map<string, Clip>();
  private readonly families = new Map<string, string[]>();

  constructor(private readonly pack: Pack<MovesHead>) {
    for (const name of Object.keys(pack.head.moves)) {
      const family = name.slice(0, name.lastIndexOf('-'));
      this.families.set(family, [...(this.families.get(family) ?? []), name]);
    }
  }

  static async load(base: string): Promise<Moves> {
    return new Moves(await patiently(() => Pack.load<MovesHead>(asset(base, 'crew/moves.bin'))));
  }

  /** The moves that show the same thing. */
  family(name: string): readonly string[] {
    return this.families.get(name) ?? [];
  }

  get(name: string): Clip {
    let clip = this.ready.get(name);
    if (!clip) this.ready.set(name, (clip = this.unpack(name)));
    return clip;
  }

  private unpack(name: string): Clip {
    const ref = this.pack.head.moves[name];
    if (!ref) throw new Error(`moves.bin has no move "${name}"`);
    const bones = this.pack.head.bones[ref.kind === 'talk' ? 'upper' : 'whole'];
    const n = ref.frames;
    // Columns of steps from frame to frame.
    const columns = (block: number) => {
      const a = new Int16Array(this.pack.array(block).buffer);
      for (let i = 0; i < a.length; i++) if (i % n) a[i]! += a[i - 1]!;
      return a;
    };
    const q = columns(ref.turns);
    const h = columns(ref.hips);
    const turns = new Int16Array(n * bones.length * 4);
    const hips = new Int16Array(n * 3);
    for (let f = 0; f < n; f++) {
      for (let b = 0; b < bones.length; b++) {
        let sum = 0;
        for (let k = 0; k < 3; k++) {
          const v = q[(k * bones.length + b) * n + f]!;
          turns[(f * bones.length + b) * 4 + k] = v;
          sum += (v / 32767) ** 2;
        }
        turns[(f * bones.length + b) * 4 + 3] = Math.round(Math.sqrt(Math.max(0, 1 - sum)) * 32767);
      }
      for (let k = 0; k < 3; k++) hips[f * 3 + k] = h[k * n + f]!;
    }
    return {
      name,
      kind: ref.kind,
      frames: n,
      fps: ref.fps,
      length: n / ref.fps,
      travel: ref.travel ?? 0,
      seat: ref.seat ?? 0,
      bones,
      turns,
      hips,
    };
  }
}

/**
 * Poses someone as a move has it at `time` (seconds; it starts again after its end). `rest` is
 * where their hips are at rest.
 */
export function sample(clip: Clip, time: number, rest: ArrayLike<number>, pose: Pose): void {
  const { frames, bones, turns, hips } = clip;
  let f = (time * clip.fps) % frames;
  if (f < 0) f += frames;
  const a = Math.min(frames - 1, Math.floor(f));
  // Gestures end; everything else goes round.
  const b = clip.kind === 'talk' ? Math.min(frames - 1, a + 1) : (a + 1) % frames;
  const t = f - a;
  const n = bones.length;
  for (let i = 0; i < n; i++) {
    const p = (a * n + i) * 4;
    const q = (b * n + i) * 4;
    const o = bones[i]! * 4;
    let same = 0;
    for (let k = 0; k < 4; k++) same += turns[p + k]! * turns[q + k]!;
    const s = same < 0 ? -t : t;
    for (let k = 0; k < 4; k++) pose.turn[o + k] = turns[p + k]! * (1 - t) + turns[q + k]! * s;
    normalise(pose.turn, o);
  }
  const height = rest[BONE.pelvis * 3 + 1]!;
  for (let k = 0; k < 3; k++) {
    const v = hips[a * 3 + k]! * (1 - t) + hips[b * 3 + k]! * t;
    pose.hips[k] = rest[BONE.pelvis * 3 + k]! + (v / 16384) * height;
  }
}
