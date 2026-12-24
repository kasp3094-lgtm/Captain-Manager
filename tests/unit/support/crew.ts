/** The crew's parts, bones and recorded movements as the game loads them, read from disk. */
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { Moves } from '../../../src/render/crew/moves';
import { CrewParts, type CrewHead } from '../../../src/render/crew/parts';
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
const crew = open<CrewHead>('crew.bin');
const { bones: list, joints } = crew.head;

await MeshoptDecoder.ready;
/** Everything people are put together from. (In the game only CrewParts.load() makes one.) */
export const parts = Reflect.construct(CrewParts, [crew]) as CrewParts;
export const moves = new Moves(pack);
export const moveNames = Object.keys(pack.head.moves);
/** Where every joint of the average person is at rest. */
export const rest = new Float32Array(joints.flat());
export const bones = new Bones(
  list.map((b) => b.parent),
  rest,
);
