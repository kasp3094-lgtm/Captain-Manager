/**
 * Schema for the events in content/events/: each is a small YAML record (what it is, when and
 * where it starts, who takes part) next to an Ink script with the story and the choices (tech plan
 * §3). How to write them: content/events/README.md. src/sim/narrative.ts plays the scripts and
 * src/sim/events.ts decides when each event starts.
 */
import { z } from 'zod';
import { SeenSchema } from './vessels';

const Id = z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/, 'lower-case words joined by dashes');
/** A time of day, 24-hour clock. */
const Time = z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/, 'a time like "08:10"');

/** Kinds of event (design doc §7). */
export const EVENT_TYPES = [
  'story',
  'officer-arc',
  'request',
  'mast',
  'incident',
  'patrol-encounter',
  'high-command',
] as const;

/** Metres: aft, up and to port of the middle of the picture. */
const PlaceSchema = z.tuple([z.number(), z.number(), z.number()]);

/** A ship, or a thing, in the picture of a situation. */
const ShownSchema = z.strictObject({
  /** `ours`, or one of `others` in vessels.yaml. */
  ship: Id,
  at: PlaceSchema.default([0, 0, 0]),
  /** Which way it points: degrees clockwise from our own bow, which is to the left; nose up; rolled over. */
  yaw: z.number().default(0),
  pitch: z.number().default(0),
  roll: z.number().default(0),
  /** How many times its real size: rocks come in all sizes. */
  size: z.number().positive().max(6).default(1),
  /** How hard its engines burn, 0 to 1. */
  burn: z.number().min(0).max(1).default(0),
  /** What stands below its name in the picture. Without a note it has no label. */
  note: z.string().min(1).max(44).optional(),
});

/** Whom the sensors hold because of the event, for the displays on the bridge. */
const HeldSchema = z.strictObject({
  /** One of `others` in vessels.yaml. */
  ship: Id,
  /** Degrees clockwise off our bow, and kilometres. */
  at: z.tuple([z.number().min(0).max(360), z.number().positive()]),
  /** How it moves as we see it: kilometres an hour ahead, and to starboard. */
  drift: z.tuple([z.number(), z.number()]).default([0, 0]),
  /** How loud its drive is, 0 to 1. */
  loud: z.number().min(0).max(1).default(0),
  /** What the sensors make of it. */
  seen: SeenSchema,
});

/** How things stand outside: the picture on the decision screen, and what the bridge's displays hold. */
const SituationSchema = z.strictObject({
  /** From where the picture is taken: degrees round (0 from port, 90 from ahead, 180 from starboard,
   * 270 from astern) and up, and how many metres across it shows, round a point. */
  view: z.strictObject({
    yaw: z.number(),
    pitch: z.number().min(-80).max(80),
    wide: z.number().positive(),
    at: PlaceSchema.default([0, 0, 0]),
  }),
  ships: z.array(ShownSchema).min(1),
  /** Lines between two of them, with how far it is from one to the other. */
  links: z.array(z.strictObject({ from: Id, to: Id, text: z.string().min(1).max(24) })).default([]),
  /** The first is the one the sensors watch. */
  contacts: z.array(HeldSchema).default([]),
});

export type Situation = z.infer<typeof SituationSchema>;

export const EventSchema = z.strictObject({
  /** Unique; how saves, tests and `?event=` refer to it. */
  id: Id,
  /** As the log and the outcome card show it. */
  title: z.string().min(1),
  /** What it is about, in a sentence or two: on the captain's tablet once the call has gone out. */
  brief: z.string().min(1).max(240),
  type: z.enum(EVENT_TYPES),
  /** The Ink script, next to this file. */
  script: z.string().regex(/^[a-z0-9-]+\.ink$/, 'a file name like stranded-trader.ink'),
  /** When and where it starts. */
  trigger: z.strictObject({
    /** The day aboard (0 is the first); any day if left out. */
    day: z.number().int().min(0).optional(),
    /** It becomes due at this ship's time. */
    after: Time,
    /** Where it plays: it starts when the captain walks in. */
    room: Id,
    /** In that room it is led from the captain's chair: it starts, and goes on, once they sit there. */
    chair: z.boolean().default(false),
    /** How things stand from the call on (one of `situations`), for the displays on the bridge. */
    situation: Id.optional(),
    /** The ship-wide call when it becomes due, e.g. "Captain to the bridge." */
    call: z.string().min(1).optional(),
  }),
  /** Crew (character ids) who go to the room when the call goes out, and wait there. */
  summon: z.array(Id).default([]),
  /** Voices from off the ship, by the id `#speaker:` uses. */
  cast: z
    .record(Id, z.strictObject({ name: z.string().min(1), role: z.string().min(1) }))
    .default({}),
  /** What the captain sees on the decision screen, by the name `#situation:` uses. */
  situations: z.record(Id, SituationSchema).default({}),
});

export type EventData = z.infer<typeof EventSchema>;
