/**
 * The way for the captain from wherever they are to a room: how far it still is, the next doorway
 * to go through (which the marker on screen points at), and a word on how to change decks.
 */
import type { Spot3 } from './grid';
import type { Gate, Place, ShipMap } from './map';
import type { Routes } from './routes';

export interface Way {
  /** What to make for next; null once in the room, or when there is nothing to point at. */
  readonly next: Gate | null;
  /** Metres left on foot; null in the lift. */
  readonly metres: number | null;
  /** How to get to the right deck, if it isn't this one. */
  readonly hint: string | null;
}

/** A doorway this close has been reached: point at the one after it. */
const REACHED = 0.9;

export function wayTo(
  map: ShipMap,
  routes: Routes,
  from: Place,
  at: Spot3,
  room: string,
): Way | null {
  const to = map.places.get(room);
  if (!to) return null;
  if (from.id === room) return { next: null, metres: 0, hint: null };
  if (from.kind === 'lift')
    return { next: null, metres: null, hint: `Take the lift to deck ${to.deck}` };
  const door = to.gates.find((gate) => gate.kind === 'door' || gate.kind === 'arch');
  if (!door) return null;
  const start = routes.grid(from).nearest(...at, 1.5) ?? at;
  const route = routes.find({ place: from, at: start }, { place: to, at: routes.inside(door, to) });
  if (!route) return null;
  const gates = [...route.gates.entries()].sort((a, b) => a[0] - b[0]).map(([, gate]) => gate);
  const next =
    gates.find((gate) => Math.hypot(gate.x - at[0], gate.y - at[1], gate.z - at[2]) > REACHED) ??
    gates[gates.length - 1] ??
    null;
  const deck = map.deckAt(at[2]);
  const hint =
    deck === to.deck
      ? null
      : from.kind === 'stairs'
        ? `${to.deck < deck ? 'Up' : 'Down'} to deck ${to.deck}`
        : `Take the stairs or the lift ${to.deck < deck ? 'up' : 'down'} to deck ${to.deck}`;
  return { next, metres: route.length, hint };
}
