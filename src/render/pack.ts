/**
 * Reads the compact files the art pipeline writes (art/kit/export.py): a JSON header followed by
 * blocks of data, meshes among them compressed with meshoptimizer. Also turns a room's surfaces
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

/** Bytes per corner; the layout is described in art/kit/export.py. */
export const STRIDE = 24;

export class Pack<Head> {
  private constructor(
    readonly head: Head & { readonly blocks: readonly Block[] },
    private readonly bytes: Uint8Array,
  ) {}

  static async load<Head>(url: string, signal?: AbortSignal): Promise<Pack<Head>> {
    const response = await fetch(url, signal ? { signal } : {});
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    await MeshoptDecoder.ready;
    return Pack.parse<Head>(await response.arrayBuffer());
  }

  static parse<Head>(buffer: ArrayBuffer): Pack<Head> {
    const view = new DataView(buffer);
    if (view.getUint32(0, true) !== 0x31504d43) throw new Error('not a pack');
    const length = view.getUint32(4, true);
    const text = new TextDecoder().decode(new Uint8Array(buffer, 8, length));
    return new Pack(
      JSON.parse(text) as Head & { blocks: Block[] },
      new Uint8Array(buffer, 8 + length),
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
