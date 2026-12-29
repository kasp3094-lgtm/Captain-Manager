/**
 * Schema for `content/vessels.yaml`: ships as they are seen from outside. The models are built by
 * art/ships/; the tablet's ship page (src/ui/pad/ShipPage.tsx) shows our own with what each part of
 * it is, and the bridge's displays and the decision screen show whom we meet.
 */
import { z } from 'zod';
import { CLOCK_TIME } from './balance';
import { minutes } from './crew';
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
  /** Where the tablet shows it from, if its own side won't do: degrees round the ship (0 from port, 90 from
   * ahead, 180 from starboard, 270 from astern) and up. */
  from: z.tuple([z.number().min(0).max(360), z.number().min(-80).max(80)]).optional(),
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

/** What the sensors make of something, line by line: what is looked at, and what it says. */
export const SeenSchema = z
  .array(z.tuple([z.string().min(1).max(20), z.string().min(1).max(34)]))
  .min(1)
  .max(6);

/** Where a contact is at one time of the day: degrees clockwise off our bow, and kilometres. */
const FixSchema = z.tuple([CLOCK_TIME, z.number().min(0).max(360), z.number().positive()]);

/** Somebody who goes about their business where we can see them. */
const TrafficSchema = z.strictObject({
  id: Id,
  name: z.string().min(1).max(24),
  kind: z.string().min(1).max(40),
  side: z.enum(SIDES).optional(),
  model: Id.optional(),
  /** It goes straight from the first place to the second, and isn't seen before and after. */
  track: z.tuple([FixSchema, FixSchema]),
  /** How loud its drive is, 0 to 1, for the array that listens. */
  loud: z.number().min(0).max(1),
  seen: SeenSchema,
});

/** A place on the chart: shares of its width and height, which may lie a little beyond its edge. */
const Share = z.number().min(-0.2).max(1.2);

/** The leg of the patrol we are on, and the chart it is shown on. */
const LegSchema = z.strictObject({
  number: z.number().int().positive(),
  name: z.string().min(1).max(30),
  /** Kilometres a second. */
  speed: z.number().positive(),
  /** Where we go: name, days after the start of the leg, and where that is. */
  stops: z.array(z.tuple([z.string().min(1).max(20), z.number().min(0), Share, Share])).min(2),
  /** Where the Belt lies, and how wide it is there. */
  belt: z.array(z.tuple([Share, Share, z.number().positive().max(0.3)])).min(2),
  /** The border. */
  line: z.array(z.tuple([Share, Share])).min(2),
});

export const VesselsSchema = z.strictObject({
  ours: z.strictObject({
    /** The model's name (art/ships/): public/assets/ship/outside/<model>.bin. */
    model: Id,
    facts: z.array(z.tuple([z.string().min(1), z.string().min(1)])),
    parts: z.array(PartSchema).min(1),
  }),
  others: z.array(VesselSchema),
  traffic: z.array(TrafficSchema),
  orders: z.strictObject({
    title: z.string().min(1),
    text: z.string().min(1),
    next: z.string().min(1),
    leg: LegSchema,
  }),
});

export type Vessels = z.infer<typeof VesselsSchema>;
export type ShipPart = z.infer<typeof PartSchema>;
export type Vessel = z.infer<typeof VesselSchema>;
export type Traffic = z.infer<typeof TrafficSchema>;
export type Orders = Vessels['orders'];
export type Leg = Orders['leg'];

/** Every part is worked from a room there is, and every part and every ship has a name of its own. */
export function checkVessels({ ours, others, traffic, orders }: Vessels, ship: Ship): string[] {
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
  const names = new Set<string>();
  for (const { id, model, track } of traffic) {
    if (names.has(id)) problems.push(`traffic: there are two called "${id}"`);
    names.add(id);
    if (model && !models.has(model)) problems.push(`traffic: ${id}: there is no model "${model}"`);
    if (minutes(track[0][0]) === minutes(track[1][0]))
      problems.push(`traffic: ${id}: its track starts and ends at the same time`);
  }
  const { stops } = orders.leg;
  stops.forEach(([name, day], i) => {
    if (day <= (stops[i - 1]?.[1] ?? -1))
      problems.push(`orders: leg: "${name}" must come later than the stop before it`);
  });
  if (stops[0]![1] !== 0) problems.push('orders: leg: its first stop must be on day 0');
  return problems;
}
