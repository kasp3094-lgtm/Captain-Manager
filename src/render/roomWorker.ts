/**
 * The worker that fetches rooms and puts them together (merge.ts) while the game runs on.
 */
import { loadProps, type PropLibrary } from './assets';
import { asset } from './files';
import { arraysOf, mergeRoom, type RoomData, type RoomHead } from './merge';
import { Pack } from './pack';

export interface RoomRequest {
  readonly id: number;
  /** Where the game's files are, as a full address. */
  readonly base: string;
  /** The room's own file. */
  readonly file: string;
}

export type RoomReply =
  | { readonly id: number; readonly data: RoomData }
  | { readonly id: number; readonly error: string };

/** What a worker's global scope has that a page's hasn't. */
const scope = globalThis as unknown as {
  onmessage: ((event: MessageEvent<RoomRequest>) => void) | null;
  postMessage(message: RoomReply, transfer?: Transferable[]): void;
};

let library: Promise<PropLibrary> | null = null;

scope.onmessage = ({ data: { id, base, file } }) => {
  library ??= loadProps(base);
  Promise.all([Pack.load<RoomHead>(asset(base, file)), library])
    .then(([pack, props]) => {
      const data = mergeRoom(pack, props);
      scope.postMessage({ id, data }, arraysOf(data));
    })
    .catch((error: unknown) => {
      library = null; // try the library again next time
      scope.postMessage({ id, error: String(error) });
    });
};
