/**
 * Who the captain is: the name, the gender and the background the player put in the file when the game
 * began (content/crew/captain.yaml has what there is to choose from). Here is what follows from it: what
 * the crew call them, what their traits do to the command meters, and how to say that in plain words.
 *
 * Pure: `npm run validate`, the unit tests and the game all use it.
 */
import type { Background, CaptainContent, Gender, Trait } from '../content/captain';
import { NOBODY, RANGES, tierAt, type CommandStart, type Nature, type Target } from './command';
import { callSign, type CrewMember } from './crew';

/** What the player put in the file, as a save keeps it. */
export interface CaptainFile {
  readonly given: string;
  readonly family: string;
  /** One of `genders`. */
  readonly gender: string;
  /** One of `backgrounds`; null: nothing on file (a game from before captains had one). */
  readonly background: string | null;
}

/** How others speak of the captain, and to them. */
export interface CaptainWords {
  readonly given: string;
  readonly family: string;
  /** "Commander". */
  readonly rank: string;
  /** "ma'am", "sir" or "Captain". */
  readonly sir: string;
  readonly they: string;
  readonly them: string;
  readonly their: string;
}

/** The captain, and everything that follows from their file. */
export interface Captain {
  readonly file: CaptainFile;
  readonly words: CaptainWords;
  /** What their traits do to the command meters. */
  readonly nature: Nature;
}

export const LONGEST_NAME = 20;

/** A name as it goes into the file: no spaces round it, nor two in a row. */
export const tidyName = (text: string): string => text.normalize('NFC').trim().replace(/\s+/g, ' ');

/** Why a name can't go into the file, or null if it can. */
export function nameProblem(text: string): string | null {
  const name = tidyName(text);
  if (name === '') return 'Fill in a name.';
  if ([...name].length > LONGEST_NAME) return `${LONGEST_NAME} letters at most.`;
  if (!/^[\p{L}\p{M}'’. -]+$/u.test(name) || !/\p{L}/u.test(name))
    return 'Letters, spaces, hyphens and apostrophes only.';
  return null;
}

export function genderOf(content: CaptainContent, id: string): Gender {
  return content.genders.find((gender) => gender.id === id) ?? content.genders[0]!;
}

export function backgroundOf(content: CaptainContent, id: string | null): Background | null {
  return content.backgrounds.find((background) => background.id === id) ?? null;
}

/** The traits a background leaves behind. */
export function traitsOf(content: CaptainContent, background: Background | null): Trait[] {
  return (background?.traits ?? [])
    .map((id) => content.traits.find((trait) => trait.id === id))
    .filter((trait) => trait !== undefined);
}

export const captainOf = (content: CaptainContent, file: CaptainFile): Captain => ({
  file,
  words: wordsOf(content, file),
  nature: natureOf(content, file),
});

/** The captain of a game that began without a file. */
export const unnamed = (content: CaptainContent): CaptainFile => ({
  ...content.unnamed,
  background: null,
});

export function wordsOf(content: CaptainContent, file: CaptainFile): CaptainWords {
  const { sir, they, them, their } = genderOf(content, file.gender);
  return { given: file.given, family: file.family, rank: content.rank, sir, they, them, their };
}

/** What the captain's traits do to the command meters. */
export function natureOf(content: CaptainContent, file: CaptainFile): Nature {
  const background = backgroundOf(content, file.background);
  if (!background) return NOBODY;
  const traits = traitsOf(content, background);
  const start: Partial<Record<Target, number>> = {};
  for (const trait of traits)
    for (const [target, amount] of Object.entries(trait.start) as [Target, number][])
      start[target] = (start[target] ?? 0) + amount;
  return {
    background: background.id,
    traits: traits.map(({ id }) => id),
    start,
    bends: traits.flatMap(({ id, bends }) => bends.map((bend) => ({ ...bend, trait: id }))),
  };
}

/** Something a trait does, in plain words. */
export interface EffectLine {
  readonly text: string;
  /** Good for the captain, or the price of it. */
  readonly good: boolean;
}

const METER_NAMES: Readonly<Record<string, string>> = {
  crew: 'Crew morale',
  highCommand: 'High Command',
};

/** What a trait does, a line each: from its numbers, so that the file never promises something else. */
export function effectsOf(
  trait: Trait,
  base: CommandStart,
  nameOf: (character: string) => string,
): EffectLine[] {
  const lines: EffectLine[] = [];
  if (trait.missions) lines.push({ text: trait.missions, good: true });
  for (const [target, amount] of Object.entries(trait.start) as [Target, number][]) {
    const good = amount > 0 !== (target === 'fatigue');
    const from =
      (target.startsWith('rel.')
        ? base.relations[target.slice(4)]
        : base[target as keyof CommandStart]) ?? 0;
    const value = Number(from) + amount;
    const tier = tierAt(target, value);
    lines.push({
      good,
      text:
        target === 'budget'
          ? `₡${value.toLocaleString('en-GB')} to begin with, not ₡${Number(from).toLocaleString('en-GB')}.`
          : tier
            ? `${METER_NAMES[target] ?? nameOf(target.slice(4))} to begin with: ${tier}.`
            : `${target === 'readiness' ? 'Readiness' : 'Fatigue'} to begin with: ${value}%.`,
    });
  }
  for (const { of, gains, losses } of trait.bends) {
    if (gains !== 1) lines.push(bendLine(of, gains, true));
    if (losses !== 1) lines.push(bendLine(of, losses, false));
  }
  return lines;
}

/** "Crew morale grows 50% faster." */
function bendLine(of: string, factor: number, gains: boolean): EffectLine {
  const more = factor > 1;
  const much = `${Math.round(Math.abs(factor - 1) * 100)}%`;
  const pace = `${much} ${more ? 'faster' : 'slower'}.`;
  // More of a gain is good, more of a loss is bad; for fatigue it is the other way round.
  const good = (more === gains) !== (of === 'fatigue');
  const say = (up: string, down: string) => ({ good, text: gains ? up : down });
  switch (of) {
    case 'budget':
      return say(
        `Money that comes in is ${much} ${more ? 'more' : 'less'}.`,
        `Everything costs you ${much} ${more ? 'more' : 'less'}.`,
      );
    case 'readiness':
      return say(`Readiness grows ${pace}`, `Readiness is lost ${pace}`);
    case 'fatigue':
      return say(`The crew tire ${pace}`, `The crew recover ${pace}`);
    case 'crew':
      return say(`Crew morale grows ${pace}`, `Crew morale falls ${pace}`);
    case 'highCommand':
      return say(`High Command’s regard grows ${pace}`, `High Command’s regard falls ${pace}`);
    default:
      return say(`Officers come to trust you ${pace}`, `Officers lose faith in you ${pace}`);
  }
}

/** Checks content/crew/captain.yaml against itself and the crew, as sentences. */
export function checkCaptain(
  content: CaptainContent,
  characters: ReadonlySet<string>,
  aboard: readonly CrewMember[],
): string[] {
  const problems: string[] = [];
  const twice = (what: string, ids: readonly string[]) => {
    for (const id of new Set(ids.filter((one, i) => ids.indexOf(one) !== i)))
      problems.push(`${what}: there are two called "${id}"`);
  };
  const genders = content.genders.map(({ id }) => id);
  twice('genders', genders);
  twice(
    'backgrounds',
    content.backgrounds.map(({ id }) => id),
  );
  twice(
    'traits',
    content.traits.map(({ id }) => id),
  );

  for (const id of genders)
    if (!content.names.given[id]) problems.push(`names.given: there are none for "${id}"`);
  for (const id of Object.keys(content.names.given))
    if (!genders.includes(id)) problems.push(`names.given: "${id}" is not one of genders`);
  if (!genders.includes(content.unnamed.gender))
    problems.push(`unnamed: "${content.unnamed.gender}" is not one of genders`);
  const { given, family } = content.names;
  for (const name of [
    ...Object.values(given).flat(),
    ...family,
    content.unnamed.given,
    content.unnamed.family,
  ]) {
    const problem = nameProblem(name);
    if (problem) problems.push(`names: "${name}": ${problem}`);
  }
  for (const name of [...family, content.unnamed.family]) {
    const other = aboard.find((member) => member.family === name);
    if (other) problems.push(`names.family: "${name}" is already aboard: ${callSign(other)}`);
  }

  for (const { id, word } of content.backgrounds)
    if (!characters.has(word.by))
      problems.push(`backgrounds: ${id}: word: there is no character "${word.by}"`);

  const known = new Map(content.traits.map((trait) => [trait.id, trait]));
  const used = new Set(content.backgrounds.flatMap(({ traits }) => traits));
  for (const { id } of content.traits)
    if (!used.has(id)) problems.push(`traits: ${id}: no background leaves it behind`);
  for (const { id, traits } of content.backgrounds) {
    const say = (message: string) => problems.push(`backgrounds: ${id}: ${message}`);
    for (const trait of traits) if (!known.has(trait)) say(`there is no trait "${trait}"`);
    const own = traits.map((trait) => known.get(trait)).filter((trait) => trait !== undefined);
    if (!own.some(({ missions }) => missions)) say('none of its traits does anything in missions');
    // Else nobody could say which of the two had moved a meter.
    twice(
      `backgrounds: ${id}: bends`,
      own.flatMap(({ bends }) => bends.map(({ of }) => of)),
    );
    twice(
      `backgrounds: ${id}: start`,
      own.flatMap(({ start }) => Object.keys(start)),
    );
  }
  for (const { id, start } of content.traits)
    for (const target of Object.keys(start))
      if (!(target in RANGES) && !(target.startsWith('rel.') && characters.has(target.slice(4))))
        problems.push(`traits: ${id}: start: no meter or named character "${target}"`);
  return problems;
}
