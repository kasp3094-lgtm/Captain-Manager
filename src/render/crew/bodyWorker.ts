/**
 * The worker that puts people together (compose.ts) while the game runs on.
 */
import { listsOf, make, type Made, type Recipe } from './compose';
import { CrewParts } from './parts';

export interface BodyRequest {
  readonly id: number;
  /** Where the game's files are, as a full address. */
  readonly base: string;
  readonly recipe: Recipe;
}

export type BodyReply =
  { readonly id: number; readonly made: Made } | { readonly id: number; readonly error: string };

/** What a worker's global scope has that a page's hasn't. */
const scope = globalThis as unknown as {
  onmessage: ((event: MessageEvent<BodyRequest>) => void) | null;
  postMessage(message: BodyReply, transfer?: Transferable[]): void;
};

let loading: Promise<CrewParts> | null = null;

scope.onmessage = ({ data: { id, base, recipe } }) => {
  loading ??= CrewParts.load(base);
  loading
    .then((parts) => {
      const made = make(parts, recipe);
      scope.postMessage({ id, made }, listsOf(made));
    })
    .catch((error: unknown) => {
      loading = null; // try the file again next time
      scope.postMessage({ id, error: String(error) });
    });
};
