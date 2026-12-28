/**
 * Schemas and types for the ship's layout: content/ship/ship.yaml (the ship as a whole, with its
 * ladders and lift) and content/ship/deck*.yaml (one deck plan each).
 *
 * The deck plans are the single source for the ship map and the 3D ship: the art pipeline
 * (art/rooms/) builds every room from them. Positions are metres on a top-down plan: x from the
 * bow towards the stern, y from starboard to port. The rules that span files (rooms inside the
 * hull, doors that lead somewhere, every room reachable) live in src/sim/ship.ts.
 */
import { z } from 'zod';

/** [x, y] in metres. */
const PointSchema = z.tuple([z.number(), z.number()]);

/** [x, y] of a door's middle, and how wide the opening is if it isn't the usual 1.1 m. */
const DoorSchema = z.tuple([z.number(), z.number(), z.number().positive().optional()]);

/** A point in a room: [x, y, height above the floor]. */
const Point3Schema = z.tuple([z.number(), z.number(), z.number()]);

/** [x, y, width, depth] in metres. */
const RectSchema = z.tuple([z.number(), z.number(), z.number().positive(), z.number().positive()]);

/** What a room is for; sets its colour on the map. `tank` covers tanks and voids: no one goes in. */
export const ROOM_TYPES = [
  'command',
  'habitation',
  'berthing',
  'medical',
  'weapons',
  'engineering',
  'stores',
  'passage',
  'tank',
] as const;

const RoomSchema = z.strictObject({
  id: z.string().regex(/^[a-z0-9-]+$/, 'use lower-case letters, digits and dashes'),
  name: z.string().min(1),
  /** Shorter name for map labels; defaults to `name`. */
  short: z.string().min(1).optional(),
  /** As people say it in a sentence, if not "the" and the short name: "sickbay", "stateroom 1". */
  spoken: z.string().min(1).optional(),
  /** Naval compartment number, deck-frame-position-use, e.g. 2-30-2-L. */
  code: z.string().regex(/^\d-\d+-\d+-[A-Z]$/, 'expected deck-frame-position-use, e.g. 2-30-2-L'),
  type: z.enum(ROOM_TYPES),
  rect: RectSchema,
  /** Floor to ceiling, metres. */
  height: z.number().min(2).max(8).default(2.8),
  /** Door centres, each on the room's edge. */
  doors: z.array(DoorSchema).default([]),
  /** Windows in the hull: [from, to] along the ship. */
  windows: z.array(z.tuple([z.number(), z.number()])).default([]),
  /** Glass in the wall to the next room: [x, y of its middle, width]. */
  panes: z.array(z.tuple([z.number(), z.number(), z.number().positive()])).default([]),
  /** The room this space belongs to: the machines seen from there; not a place of its own. */
  partOf: z.string().optional(),
  /** The part of the room whose floor lies one deck lower, reached by stairs inside it. */
  sunken: RectSchema.optional(),
  /** Bunks in the room. */
  racks: z.number().int().positive().optional(),
  /** True when two sailors on different watches share each rack. */
  hotRacked: z.boolean().optional(),
  /** What stands out in it, named on the ship map. */
  has: z.array(z.string().min(1)).default([]),
});

export const DeckSchema = z.strictObject({
  deck: z.number().int().min(1),
  name: z.string().min(1),
  /** Outline of the deck, for the map. Every room must fit inside it. */
  hull: z.array(PointSchema).min(3),
  rooms: z.array(RoomSchema).min(1),
});

const ShaftSchema = z.strictObject({
  id: z.string().regex(/^[a-z0-9-]+$/, 'use lower-case letters, digits and dashes'),
  name: z.string().min(1),
  type: z.enum(['ladder', 'lift']),
  rect: RectSchema,
  /** Where you step on and off: a point on the shaft's edge, the same on every deck. */
  opening: PointSchema,
  decks: z.array(z.number().int().min(1)).min(2),
});

export const ShipInfoSchema = z.strictObject({
  name: z.string().min(1),
  class: z.string().min(1),
  /** The room every day starts in; every room must be reachable from it. */
  startRoom: z.string().min(1),
  /** Where the captain stands when a new game begins, and which way they look (degrees). */
  start: z.strictObject({ at: PointSchema, yaw: z.number(), pitch: z.number().default(0) }),
  /**
   * The view behind the title screen: it glides between two places, looking at a moving point,
   * sharpest `focus` metres away.
   */
  title: z.strictObject({
    room: z.string().min(1),
    from: Point3Schema,
    to: Point3Schema,
    look: z.tuple([Point3Schema, Point3Schema]),
    focus: z.number().positive(),
    /** A soft lamp for the people within `reach` metres of `on`; `way` points from them to it. */
    lamp: z.strictObject({ on: Point3Schema, way: Point3Schema, reach: z.number().positive() }),
    /** How much wider the eye opens than the room asks: 1 is as when walking about. */
    open: z.number().min(0.5).max(2),
  }),
  /** Metres from one deck's floor to the next. */
  deckHeight: z.number().positive(),
  shafts: z.array(ShaftSchema),
});

export type Point = z.infer<typeof PointSchema>;
export type Door = z.infer<typeof DoorSchema>;
export type Rect = z.infer<typeof RectSchema>;
export type Room = z.infer<typeof RoomSchema>;
export type Deck = z.infer<typeof DeckSchema>;
export type Shaft = z.infer<typeof ShaftSchema>;
export type ShipInfo = z.infer<typeof ShipInfoSchema>;

/** The whole ship: ship.yaml plus every deck plan, decks ordered from the top (deck 1) down. */
export interface Ship extends ShipInfo {
  readonly decks: readonly Deck[];
}

export function assembleShip(info: ShipInfo, decks: readonly Deck[]): Ship {
  return { ...info, decks: [...decks].sort((a, b) => a.deck - b.deck) };
}
