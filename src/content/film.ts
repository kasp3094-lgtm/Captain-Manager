/**
 * Schema for `content/film.yaml`: the film a new game opens with. Shot by shot, what is to be seen (ships
 * outside, a room aboard, a chart, or orders as they are typed) and what is written over it. Nobody
 * speaks. src/play/film.ts plays it, live: the ships, the rooms and the crew are the game's own.
 */
import { z } from 'zod';
import { CLOCK_TIME } from './balance';

const Id = z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/, 'lower-case words joined by dashes');
const TripleSchema = z.tuple([z.number(), z.number(), z.number()]);

/** Words that stand for something else: the ship's name, the captain's rank and name, and the line of
 * the captain's background (`film` in crew/captain.yaml). */
export const FILM_WORDS = ['ship', 'captain', 'past'] as const;
export type FilmWord = (typeof FILM_WORDS)[number];

/** What is written over the picture, from and to so many seconds into the shot. */
const LineSchema = z
  .strictObject({
    from: z.number().min(0),
    to: z.number().positive(),
    text: z.string().min(1).max(90),
  })
  .refine(({ from, to }) => to > from, 'ends before it begins');

/** From where a picture of ships is taken: round a point, as the tablet's model of our own is. */
const OrbitSchema = z.strictObject({
  /** 0: from port, 90: from ahead, 180: from starboard, 270: from astern. */
  yaw: z.number(),
  /** Degrees above the ship; minus: from below. */
  pitch: z.number().min(-89).max(89),
  /** Metres. */
  far: z.number().positive(),
  /** The point that is looked at: metres aft, up and to port of the middle of the picture. */
  at: TripleSchema.default([0, 0, 0]),
  /** Vertical field of view, degrees. */
  view: z.number().min(4).max(90).default(30),
});

/** Where the planet is: where a camera at this yaw and pitch would look, so many of its radii off. */
const PlanetSchema = z.strictObject({
  yaw: z.number(),
  pitch: z.number().min(-90).max(90),
  far: z.number().min(1.02).max(200),
});

/** A ship in the picture (Placed in src/render/outside.ts). */
const PlacedSchema = z.strictObject({
  model: Id,
  at: TripleSchema.optional(),
  yaw: z.number().optional(),
  pitch: z.number().optional(),
  roll: z.number().optional(),
  scale: z.number().positive().optional(),
  drift: TripleSchema.optional(),
  spin: TripleSchema.optional(),
  burn: z.number().min(0).max(1).optional(),
  lamps: z.number().min(0).max(1).optional(),
  far: z.boolean().optional(),
});

const OutsideSchema = z.strictObject({
  ships: z.array(PlacedSchema).min(1),
  /** The camera goes from the one to the other while the shot lasts. */
  from: OrbitSchema,
  to: OrbitSchema.optional(),
  /** Left out: there is none in the sky. */
  planet: PlanetSchema.optional(),
  /** Where it ends up. */
  planetTo: PlanetSchema.optional(),
  /** How much there is of the far-off rocks of the Belt, ahead (yaw 270 looks that way). */
  belt: z.number().min(0).max(1).default(0),
  /** How wide the eye opens: 1 is as on the tablet. */
  light: z.number().positive().max(6).default(1),
  /** How much shows of what the sun doesn't reach. */
  fill: z.number().min(0).max(1).default(0.12),
  /** How far beyond the middle there is something to see, metres. */
  depth: z.number().positive().default(2500),
});

/** On the deck plan: metres from the bow, metres from starboard, and metres above the floor. */
const EyeSchema = z.strictObject({
  eye: TripleSchema,
  look: TripleSchema,
  view: z.number().min(10).max(90).default(45),
});

const InsideSchema = z.strictObject({
  room: Id,
  from: EyeSchema,
  to: EyeSchema.optional(),
  /** Named characters who stand somewhere particular: [from the bow, from starboard], and which way they
   * look (0 starboard, 90 aft, 180 port, 270 forward). */
  people: z
    .array(z.strictObject({ who: Id, at: z.tuple([z.number(), z.number()]), yaw: z.number() }))
    .default([]),
  /** Sharpest so many metres off, and how soft the rest is. */
  focus: z.number().positive().default(4),
  blur: z.number().min(0).max(1).default(0),
  /** How much wider the eye opens than the room asks. */
  light: z.number().min(0.3).max(3).default(1),
});

/** The Republic from afar, all its worlds; then closer, to our corner of it (`orders` in vessels.yaml). */
const ChartSchema = z.strictObject({
  /** What is written on it: over all of it, at our corner, and beyond the border. */
  names: z.strictObject({
    all: z.string().min(1).max(20),
    ours: z.string().min(1).max(24),
    theirs: z.string().min(1).max(20),
  }),
  worlds: z.number().int().min(5).max(80),
  /** After so many seconds it goes closer. */
  closer: z.number().positive(),
});

/** What a stretch of the film sounds like (src/sound/score.ts). */
export const MOODS = ['dawn', 'wide', 'cold', 'pulse', 'still', 'orders', 'away'] as const;
export type Mood = (typeof MOODS)[number];

export const KINDS = ['outside', 'inside', 'chart', 'orders'] as const;

const ShotSchema = z
  .strictObject({
    id: Id,
    seconds: z.number().positive().max(30),
    say: z.array(LineSchema).default([]),
    /** Seconds to come up out of the dark, and to go back to it: [0, 0] cuts hard on both sides. */
    fade: z.tuple([z.number().min(0), z.number().min(0)]).default([0.5, 0.5]),
    /** The camera starts and stops gently instead of being under way all the time. */
    gentle: z.boolean().default(false),
    /** The music changes to this; left out, it goes on as it was. */
    music: z.enum(MOODS).optional(),
    /** It begins with a stroke. */
    hit: z.boolean().default(false),
    outside: OutsideSchema.optional(),
    inside: InsideSchema.optional(),
    chart: ChartSchema.optional(),
    /** Line by line, as they come in; an empty line leaves a gap. */
    orders: z.array(z.string().max(60)).min(1).optional(),
  })
  .refine(
    (shot) => KINDS.filter((kind) => shot[kind] !== undefined).length === 1,
    `shows exactly one of these: ${KINDS.join(', ')}`,
  )
  .refine(({ fade, seconds }) => fade[0] + fade[1] <= seconds, 'is dark all the time');

export const FilmSchema = z.strictObject({
  /** Ship's time while it lasts: it decides who is where in the rooms it shows. */
  time: CLOCK_TIME,
  shots: z.array(ShotSchema).min(1),
});

export type Film = z.infer<typeof FilmSchema>;
export type Shot = z.infer<typeof ShotSchema>;
export type FilmLine = z.infer<typeof LineSchema>;
export type OrbitAt = z.infer<typeof OrbitSchema>;
export type PlanetAt = z.infer<typeof PlanetSchema>;
export type EyeAt = z.infer<typeof EyeSchema>;
export type OutsideShot = z.infer<typeof OutsideSchema>;
export type InsideShot = z.infer<typeof InsideSchema>;
export type ChartShot = z.infer<typeof ChartSchema>;
