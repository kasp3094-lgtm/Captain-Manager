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

/** What stands below a name on the decision screen: what they are up to, in a few words. */
const NoteSchema = z.string().min(1).max(32);

/** Where something is: degrees clockwise off our bow, and kilometres. */
const FixSchema = z.tuple([z.number().min(0).max(360), z.number().positive()]);

/** Whom the sensors hold because of the event. */
const HeldSchema = z.strictObject({
  /** One of `others` in vessels.yaml. */
  ship: Id,
  note: NoteSchema,
  at: FixSchema,
  /** How it moves as we see it: kilometres an hour ahead, and to starboard. */
  drift: z.tuple([z.number(), z.number()]).default([0, 0]),
  /** How loud its drive is, 0 to 1. */
  loud: z.number().min(0).max(1).default(0),
  /** What the sensors make of it, for the contact display on the bridge. */
  seen: SeenSchema,
});

/** How things stand outside: what the sensors show, on the decision screen and on the bridge's displays. */
const SituationSchema = z.strictObject({
  /** What we are doing ourselves. */
  ours: NoteSchema,
  /** The first is the one the sensors watch. */
  contacts: z.array(HeldSchema).default([]),
  /** Lines on the decision screen between `ours` or one contact and another, with a few words along them.
   * From `track` (our course, straight ahead) a line shows how far off it somebody lies. */
  lines: z.array(z.strictObject({ from: Id, to: Id, text: z.string().min(1).max(28) })).default([]),
  /** Where there are rocks about, and how many kilometres across that is. */
  rocks: z.array(z.strictObject({ at: FixSchema, wide: z.number().positive() })).default([]),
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
  /** What is out there at each point of the story, by the name `#situation:` uses. */
  situations: z.record(Id, SituationSchema).default({}),
});

export type EventData = z.infer<typeof EventSchema>;
