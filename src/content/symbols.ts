/**
 * Schema for `content/ship/symbols.yaml`: the small drawing that stands for each room, on the lit
 * signs by the doors aboard (art/graphics/signs.mjs) and on the ship map.
 */
import { z } from 'zod';
import type { Ship } from './ship';

/** SVG path data in a box of 24 by 24. */
const PathSchema = z.string().regex(/^M[\d\sa-zA-Z.,-]+$/, 'expected SVG path data');

const SymbolSchema = z
  .strictObject({
    /** Drawn with a thick pen. */
    line: PathSchema.optional(),
    /** Filled in. */
    fill: PathSchema.optional(),
  })
  .refine(({ line, fill }) => line ?? fill, 'needs a `line`, a `fill` or both');

export const SymbolsSchema = z.strictObject({
  /** Room or stairwell id: the name of its drawing. */
  rooms: z.record(z.string(), z.string()),
  symbols: z.record(z.string(), SymbolSchema),
});

export type RoomSymbol = z.infer<typeof SymbolSchema>;
export type Symbols = z.infer<typeof SymbolsSchema>;

/** Every place people go must have a symbol, and every symbol named must be drawn. */
export function checkSymbols({ rooms, symbols }: Symbols, ship: Ship): string[] {
  const places = [
    ...ship.decks.flatMap((deck) =>
      deck.rooms
        .filter((room) => !['passage', 'tank'].includes(room.type) && !room.partOf)
        .map((room) => room.id),
    ),
    ...ship.shafts.map((shaft) => shaft.id),
  ];
  const known = new Set([
    ...ship.shafts.map((shaft) => shaft.id),
    ...ship.decks.flatMap((deck) => deck.rooms.map((room) => room.id)),
  ]);
  const used = new Set(Object.values(rooms));
  return [
    ...places.filter((id) => !(id in rooms)).map((id) => `rooms: "${id}" has no symbol`),
    ...Object.keys(rooms)
      .filter((id) => !known.has(id))
      .map((id) => `rooms: there is no room or shaft "${id}" in the deck plans`),
    ...[...used].filter((name) => !(name in symbols)).map((name) => `symbols: no "${name}"`),
    ...Object.keys(symbols)
      .filter((name) => !used.has(name))
      .map((name) => `symbols: no room uses "${name}"`),
  ];
}
