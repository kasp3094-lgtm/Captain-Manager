/** Schema for `content/ship/sounds.yaml`: how loud each kind of sound is in each room. */
import { z } from 'zod';
import { ROOM_TYPES } from './ship';

/** Heard all the time, and now and then. src/sound/ makes them. */
export const STEADY = [
  'hum',
  'air',
  'electronics',
  'machines',
  'whine',
  'reactor',
  'hood',
] as const;
export const CHANCE = [
  'consoles',
  'radio',
  'tools',
  'dishes',
  'weights',
  'steam',
  'water',
  'monitor',
  'creak',
  'knocks',
  'speaker',
] as const;

export type SteadySound = (typeof STEADY)[number];
export type ChanceSound = (typeof CHANCE)[number];

const share = z.number().min(0).max(1);
const LevelsSchema = z.strictObject({
  ...(Object.fromEntries([...STEADY, ...CHANCE].map((name) => [name, share.optional()])) as Record<
    SteadySound | ChanceSound,
    z.ZodOptional<typeof share>
  >),
  /** How much the room rings: 0 a cabin, 1 the hangar. */
  size: share.optional(),
  /** Matting underfoot. */
  soft: z.boolean().optional(),
});

export const SoundsSchema = z.strictObject({
  everywhere: LevelsSchema,
  types: z.partialRecord(z.enum(ROOM_TYPES), LevelsSchema),
  rooms: z.record(z.string(), LevelsSchema),
});

export type SoundLevels = z.infer<typeof LevelsSchema>;
export type Sounds = z.infer<typeof SoundsSchema>;
