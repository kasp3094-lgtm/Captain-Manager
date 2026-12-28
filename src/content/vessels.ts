/**
 * Schema for `content/vessels.yaml`: ships as they are seen from outside. The models are built by
 * art/ships/; the tablet's ship page (src/ui/pad/ShipPage.tsx) shows our own with what each part of
 * it is, and the bridge's displays and the decision screen show whom we meet.
 */
import { z } from 'zod';
import type { Ship } from './ship';

const Id = z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/, 'lower-case words joined by dashes');

/** On a model, metres: aft of the bow, above the lowest deck, to port of the middle. */
const PlaceSchema = z.tuple([z.number(), z.number(), z.number()]);

/** The tablet's buttons, in their order. */
export const PART_GROUPS = ['weapons', 'sensors', 'drive', 'boats'] as const;
export type PartGroup = (typeof PART_GROUPS)[number];

const PartSchema = z.strictObject({
  id: Id,
  name: z.string().min(1),
  group: z.enum(PART_GROUPS),
  at: PlaceSchema,
  /** The room it is worked from. */
  room: Id,
  /** How it stands, in a word or three. */
  state: z.string().min(1).max(24),
  /** What it needs and how much of it is left. */
  stock: z
    .strictObject({
      name: z.string().min(1),
      have: z.number().int().min(0),
      of: z.number().int().positive(),
    })
    .refine(({ have, of }) => have <= of, 'more than there is room for')
    .optional(),
  /** What it does, in a sentence or two. */
  about: z.string().min(1).max(260),
});

/** How a plot shows them: ours are blue circles, the hostile red diamonds, the rest yellow squares. */
export const SIDES = ['friendly', 'unknown', 'hostile'] as const;
export type Side = (typeof SIDES)[number];

/** Somebody we meet out here, or something. */
const VesselSchema = z.strictObject({
  /** The model has the same name: public/assets/ship/outside/<id>.bin. */
  id: Id,
  /** How it is built: HULLS in art/ships/others.py. */
  hull: Id,
  name: z.string().min(1).max(24),
  /** Where she is registered; then her name and this are painted on her. */
  port: z.string().min(1).optional(),
  kind: z.string().min(1).max(40),
  /** Left out for a thing that is on nobody's side. */
  side: z.enum(SIDES).optional(),
});

export const VesselsSchema = z.strictObject({
  ours: z.strictObject({
    /** The model's name (art/ships/): public/assets/ship/outside/<model>.bin. */
    model: Id,
    facts: z.array(z.tuple([z.string().min(1), z.string().min(1)])),
    parts: z.array(PartSchema).min(1),
  }),
  others: z.array(VesselSchema),
  orders: z.strictObject({
    title: z.string().min(1),
    text: z.string().min(1),
    next: z.string().min(1),
  }),
});

export type Vessels = z.infer<typeof VesselsSchema>;
export type ShipPart = z.infer<typeof PartSchema>;
export type Vessel = z.infer<typeof VesselSchema>;

/** Every part is worked from a room there is, and every part and every ship has a name of its own. */
export function checkVessels({ ours, others }: Vessels, ship: Ship): string[] {
  const rooms = new Set(ship.decks.flatMap((deck) => deck.rooms.map((room) => room.id)));
  const seen = new Set<string>();
  const problems: string[] = [];
  for (const { id, room } of ours.parts) {
    if (seen.has(id)) problems.push(`ours.parts: there are two called "${id}"`);
    seen.add(id);
    if (!rooms.has(room))
      problems.push(`ours.parts: ${id}: there is no room "${room}" in the deck plans`);
  }
  const models = new Set([ours.model]);
  for (const { id } of others) {
    if (models.has(id)) problems.push(`others: there are two called "${id}"`);
    models.add(id);
  }
  return problems;
}
