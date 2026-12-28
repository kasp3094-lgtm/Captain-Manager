/**
 * Schema for content/crew/captain.yaml: who the captain can be. The genders with the words the crew use,
 * the names the file suggests, the backgrounds, and the traits they leave behind with what each does to
 * the command meters. src/sim/captain.ts works out the rest.
 */
import { z } from 'zod';
import { METERS } from '../sim/command';

const Id = z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/, 'lower-case words joined by dashes');
const Word = z.string().trim().min(1);

const GenderSchema = z.strictObject({
  id: Id,
  name: Word,
  /** To their face: "Aye, ma'am." */
  sir: Word,
  /** Behind their back: "she was right", "I told her", "her ship". */
  they: Word,
  them: Word,
  their: Word,
});

const BackgroundSchema = z.strictObject({
  id: Id,
  name: Word,
  /** Where they served, in a few words. */
  service: z.string().min(1).max(60),
  /** What the file says about it. */
  text: z.string().min(1).max(260),
  /** Their line in the opening film. */
  film: z.string().min(1).max(80),
  /** What somebody aboard says when they hear of it. */
  word: z.strictObject({ by: Id, says: z.string().min(1).max(90) }),
  /** What it has made of them, by id. */
  traits: z.array(Id).min(1).max(3),
});

/** How much further a meter moves, or how much less: 1 is as for anybody. */
const Factor = z.number().min(0.25).max(3).multipleOf(0.25);

const BendSchema = z
  .strictObject({
    /** A meter, or `relations`: what every named character thinks of the captain. */
    of: z.enum([...METERS, 'relations']),
    gains: Factor.default(1),
    losses: Factor.default(1),
  })
  .refine(({ gains, losses }) => gains !== 1 || losses !== 1, {
    message: 'give it gains or losses, or it does nothing',
  });

const TraitSchema = z
  .strictObject({
    id: Id,
    name: z.string().min(1).max(24),
    text: z.string().min(1).max(130),
    /** What it does in missions, for one that shows there (#trait:<id>). */
    missions: z.string().min(1).max(90).optional(),
    /** Added to where a meter or a relation (`rel.<character id>`) starts. */
    start: z
      .record(z.string().regex(/^([a-zA-Z]+|rel\.[a-z0-9-]+)$/), z.number().int())
      .default({}),
    bends: z.array(BendSchema).default([]),
  })
  .refine(({ missions, start, bends }) => missions || Object.keys(start).length + bends.length, {
    message: 'a trait has to do something: missions, start or bends',
  });

export const CaptainSchema = z.strictObject({
  /** Whose file it is that a new captain fills in. */
  office: Word,
  /** How the Navy writes the captain. */
  rank: Word,
  genders: z.array(GenderSchema).min(1),
  names: z.strictObject({
    /** Given names to suggest, by gender. */
    given: z.record(Id, z.array(Word).min(1)),
    family: z.array(Word).min(1),
  }),
  /** The captain of a game that began without a file. */
  unnamed: z.strictObject({ given: Word, family: Word, gender: Id }),
  /** What the file ends with: a few words, and what it says about them ({ship} is the ship's name). */
  assignment: z.array(z.tuple([z.string().min(1).max(12), z.string().min(1).max(70)])).max(4),
  /** Each has a number key. */
  backgrounds: z.array(BackgroundSchema).min(1).max(6),
  traits: z.array(TraitSchema).min(1),
});

export type CaptainContent = z.infer<typeof CaptainSchema>;
export type Gender = z.infer<typeof GenderSchema>;
export type Background = z.infer<typeof BackgroundSchema>;
export type Trait = z.infer<typeof TraitSchema>;
