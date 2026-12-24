/** The crew's bones and recorded movements as the game loads them, read from disk. */
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { Moves } from '../../../src/render/crew/moves';
import type { CrewHead } from '../../../src/render/crew/parts';
import { Bones } from '../../../src/render/crew/skeleton';
import { Pack } from '../../../src/render/pack';

function open<Head>(name: string): Pack<Head> {
  const file = new URL(`../../../public/assets/crew/${name}`, import.meta.url);
  // After the mark that says what kind of file it is.
  const plain = gunzipSync(readFileSync(file).subarray(4));
  return Pack.parse<Head>(new Uint8Array(plain).buffer);
}

type MovesPack = ConstructorParameters<typeof Moves>[0];

const pack = open('moves.bin') as MovesPack;
const { bones: list, joints } = open<CrewHead>('crew.bin').head;

export const moves = new Moves(pack);
export const moveNames = Object.keys(pack.head.moves);
/** Where every joint of the average person is at rest. */
export const rest = new Float32Array(joints.flat());
export const bones = new Bones(
  list.map((b) => b.parent),
  rest,
);
