/**
 * Reads the crew's parts (public/assets/crew/crew.bin, written by art/people/build.py): skin,
 * clothes, hair and gear, each with the joints that move it and the shapes that blend it. The
 * parts are unpacked when first worn.
 */
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { asset, patiently } from '../files';
import { Pack } from '../pack';

/** What a corner is made of; the same list as in art/people/parts.py. */
export const MATERIAL = {
  skin: 0,
  cloth: 1,
  leather: 2,
  metal: 3,
  eye: 4,
  mouth: 5,
  fur: 6,
  cards: 7,
  felt: 8,
  rubber: 9,
  lens: 10,
  screen: 11,
} as const;

export type Slot =
  | 'skin'
  | 'hair'
  | 'main'
  | 'trim'
  | 'second'
  | 'legs'
  | 'boots'
  | 'metal'
  | 'white'
  | 'dark'
  | 'eyes';

type Vec3 = readonly [number, number, number];

interface PartRef {
  readonly nv: number;
  readonly v: number;
  /** Per level of detail: the block with its triangles, and how many indices. */
  readonly levels: readonly (readonly [number, number])[];
  /** Per shape: which corners it moves (-1: all), places, normals, how many. */
  readonly moves: Readonly<Record<string, readonly [number, number, number, number]>>;
}

export interface CrewHead {
  readonly bones: readonly { readonly name: string; readonly parent: number }[];
  readonly joints: readonly Vec3[];
  readonly jointMoves: Readonly<Record<string, readonly Vec3[]>>;
  readonly body: readonly string[];
  readonly face: readonly string[];
  readonly look: readonly string[];
  readonly slots: readonly Slot[];
  /** The outfits' sheets, in the order of the picture stack. */
  readonly wear: readonly string[];
  readonly parts: Readonly<Record<string, PartRef>>;
  /** Things people hold: the bone they hang on, and their colours; who holds it picks the first. */
  readonly items: Readonly<
    Record<string, { readonly bone: number; readonly colours: readonly Vec3[] }>
  >;
}

/** What one shape does to a part. */
export interface Move {
  readonly at: Uint16Array | null;
  /** x of every corner, then y, then z; metres x UNIT. */
  readonly p: Int16Array;
  /** The same for normals, x 64. */
  readonly n: Int8Array;
  readonly count: number;
}

export interface PartData {
  readonly count: number;
  readonly p: Int16Array;
  readonly n: Int8Array;
  readonly material: Uint8Array;
  readonly uv: Int16Array;
  readonly joints: Uint8Array;
  readonly weights: Uint8Array;
  readonly slot: Uint8Array;
  readonly open: Uint8Array;
  readonly levels: readonly Uint32Array[];
  readonly moves: ReadonlyMap<string, Move>;
}

/** Places are stored in 1/16384 m. */
export const UNIT = 16384;
const CORNER = 24;

export class CrewParts {
  private readonly ready = new Map<string, PartData>();

  private constructor(private readonly pack: Pack<CrewHead>) {}

  static async load(base: string): Promise<CrewParts> {
    return new CrewParts(await patiently(() => Pack.load<CrewHead>(asset(base, 'crew/crew.bin'))));
  }

  get head(): CrewHead {
    return this.pack.head;
  }

  has(name: string): boolean {
    return name in this.pack.head.parts;
  }

  get(name: string): PartData {
    let part = this.ready.get(name);
    if (!part) this.ready.set(name, (part = this.unpack(name)));
    return part;
  }

  private unpack(name: string): PartData {
    const ref = this.pack.head.parts[name];
    if (!ref) throw new Error(`crew.bin has no part "${name}"`);
    const n = ref.nv;
    const raw = new Uint8Array(n * CORNER);
    MeshoptDecoder.decodeVertexBuffer(raw, n, CORNER, this.pack.array(ref.v));
    const view = new DataView(raw.buffer);
    const part = {
      count: n,
      p: new Int16Array(n * 3),
      n: new Int8Array(n * 3),
      material: new Uint8Array(n),
      uv: new Int16Array(n * 2),
      joints: new Uint8Array(n * 4),
      weights: new Uint8Array(n * 4),
      slot: new Uint8Array(n),
      open: new Uint8Array(n),
    };
    for (let i = 0, o = 0; i < n; i++, o += CORNER) {
      for (let k = 0; k < 3; k++) {
        part.p[i * 3 + k] = view.getInt16(o + k * 2, true);
        part.n[i * 3 + k] = view.getInt8(o + 6 + k);
      }
      part.material[i] = raw[o + 9]!;
      part.uv[i * 2] = view.getInt16(o + 10, true);
      part.uv[i * 2 + 1] = view.getInt16(o + 12, true);
      for (let k = 0; k < 4; k++) {
        part.joints[i * 4 + k] = raw[o + 14 + k]!;
        part.weights[i * 4 + k] = raw[o + 18 + k]!;
      }
      part.slot[i] = raw[o + 22]!;
      part.open[i] = raw[o + 23]!;
    }
    const levels = ref.levels.map(([block, count]) => {
      const index = new Uint32Array(count);
      if (count > 0)
        MeshoptDecoder.decodeIndexBuffer(
          new Uint8Array(index.buffer),
          count,
          4,
          this.pack.array(block),
        );
      return index;
    });
    const moves = new Map<string, Move>();
    for (const [shape, [at, p, q, count]] of Object.entries(ref.moves)) {
      moves.set(shape, {
        at: at < 0 ? null : new Uint16Array(this.pack.array(at).buffer, 0, count),
        p: undoSteps(new Int16Array(this.pack.array(p).buffer, 0, count * 3), count),
        n: undoSteps(new Int8Array(this.pack.array(q).buffer, 0, count * 3), count),
        count,
      });
    }
    return { ...part, levels, moves };
  }
}

/** Columns are stored as steps from one row to the next. */
function undoSteps<T extends Int16Array | Int8Array>(a: T, count: number): T {
  for (let k = 0; k < 3; k++)
    for (let i = 1; i < count; i++) a[k * count + i]! += a[k * count + i - 1]!;
  return a;
}
