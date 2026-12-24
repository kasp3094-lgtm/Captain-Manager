/**
 * Reads the compact files the art pipeline writes (art/kit/export.py): gzipped, a JSON header
 * followed by blocks of data, meshes among them compressed with meshoptimizer. Also turns a room's surfaces
 * and the props standing in it into one mesh per drawing pass.
 */
import { MeshoptDecoder } from 'meshoptimizer/decoder';

interface Block {
  readonly at: number;
  readonly size: number;
  readonly type?: string;
}

/** A mesh inside a pack: which blocks hold it, and how many corners and indices it has. */
export interface MeshRef {
  readonly v: number;
  readonly i: number;
  readonly nv: number;
  readonly ni: number;
}

/** 'CMPZ', read as a number. */
const MAGIC = 0x5a504d43;

/** Bytes per corner; the layout is described in art/kit/export.py. */
export const STRIDE = 24;

export class Pack<Head> {
  private constructor(
    readonly head: Head & { readonly blocks: readonly Block[] },
    private readonly bytes: Uint8Array,
  ) {}

  static async load<Head>(url: string, signal?: AbortSignal): Promise<Pack<Head>> {
    const response = await fetch(url, signal ? { signal } : {});
    if (!response.ok || !response.body) throw new Error(`${url}: ${response.status}`);
    const [bytes] = await Promise.all([response.arrayBuffer(), MeshoptDecoder.ready]);
    if (new DataView(bytes).getUint32(0, true) !== MAGIC) throw new Error(`${url}: not a pack`);
    const packed = new Blob([new Uint8Array(bytes, 4)]).stream();
    const plain = packed.pipeThrough(new DecompressionStream('gzip'));
    return Pack.parse<Head>(await new Response(plain).arrayBuffer());
  }

  /** Reads the unpacked contents: the length of the header, the header, the blocks. */
  static parse<Head>(buffer: ArrayBuffer): Pack<Head> {
    const length = new DataView(buffer).getUint32(0, true);
    const text = new TextDecoder().decode(new Uint8Array(buffer, 4, length));
    return new Pack(
      JSON.parse(text) as Head & { blocks: Block[] },
      new Uint8Array(buffer, 4 + length),
    );
  }

  private block(i: number): Uint8Array {
    const { at, size } = this.head.blocks[i]!;
    return this.bytes.subarray(at, at + size);
  }

  /** A plain array of numbers, copied so it is aligned. */
  array(i: number): Uint8Array {
    return this.block(i).slice();
  }

  mesh(ref: MeshRef): { corners: Uint8Array; index: Uint32Array } {
    const corners = new Uint8Array(ref.nv * STRIDE);
    MeshoptDecoder.decodeVertexBuffer(corners, ref.nv, STRIDE, this.block(ref.v));
    const index = new Uint32Array(ref.ni);
    MeshoptDecoder.decodeIndexBuffer(
      new Uint8Array(index.buffer),
      ref.ni,
      4,
      this.block(ref.i),
    );
    return { corners, index };
  }
}
