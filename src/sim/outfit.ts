/**
 * What someone has on: the first rule of content/crew/uniforms.yaml that fits who they are and
 * what they are doing, with the badge of their rank. Also adds what they always wear, such as
 * glasses. Pure.
 */
import type { CrewContent, Doing, Uniforms, Wear } from '../content/crew';
import { hash, type CrewMember } from './crew';

export interface Outfit {
  /** Changes when they change clothes. */
  readonly name: string;
  readonly pieces: readonly { readonly part: string; readonly sheet?: string }[];
  /** '#rrggbb' per use. */
  readonly colours: Readonly<Record<string, string>>;
  readonly split: boolean;
}

/** What the extras of billets.yaml and characters.yaml are made of. */
const EXTRAS: Record<Wear, readonly string[]> = {
  apron: ['apron'],
  coat: [],
  beret: ['beret'],
  cap: ['cap'],
  headset: ['headset'],
  glasses: ['glasses'],
};
/** Left in the locker when off duty. */
const WORK_ONLY = new Set<Wear>(['apron', 'beret', 'cap', 'headset']);
/** Nobody wears two hats. */
const ON_THE_HEAD = new Set(['beret', 'cap', 'field-cap', 'galley-cap']);
/** Stands for the wearer's badge of rank in a uniform's pieces. */
const RANK = /-rank$/;

type Wearer = Pick<CrewMember, 'id' | 'group' | 'department' | 'billet' | 'look' | 'rank'>;

export function outfitFor(member: Wearer, doing: Doing, uniforms: Uniforms): Outfit {
  const rule = uniforms.wear.find(
    (one) =>
      (!one.doing || one.doing.includes(doing)) &&
      (!one.groups || one.groups.includes(member.group)) &&
      (!one.departments || one.departments.includes(member.department)) &&
      (!one.billets || one.billets.includes(member.billet)),
  );
  const choices = rule?.['put-on'] ?? Object.keys(uniforms.uniforms);
  const name = choices[Math.abs(hash(`${member.id}:clothes`)) % choices.length]!;
  const uniform = uniforms.uniforms[name];
  if (!uniform) throw new Error(`uniforms.yaml has no uniform "${name}"`);
  const badge = uniforms.ranks[member.rank] ?? 'none';
  let pieces = uniform.pieces.flatMap((piece) => {
    if (RANK.test(piece))
      return badge === 'none' ? [] : [{ part: piece.replace(RANK, `-${badge}`) }];
    const [part, sheet] = piece.split('/');
    return [sheet ? { part: part!, sheet } : { part: part! }];
  });
  const extra = member.look.wear;
  const working = doing === 'duty' || doing === 'patrol';
  if (extra && (working || (!WORK_ONLY.has(extra) && doing !== 'sleep'))) {
    for (const part of EXTRAS[extra]) {
      if (ON_THE_HEAD.has(part)) pieces = pieces.filter((p) => !ON_THE_HEAD.has(p.part));
      if (!pieces.some((p) => p.part === part)) pieces.push({ part });
    }
  }
  const department = uniforms.departments[member.department];
  const colours = Object.fromEntries(
    Object.entries(uniform.colours).map(([use, colour]) => [
      use,
      colour === 'department' ? department : colour,
    ]),
  );
  return { name, pieces, colours, split: uniform.split ?? false };
}

/** What doesn't add up in uniforms.yaml: rules about nobody, clothes and badges that aren't there. */
export function checkUniforms({ uniforms, billets, characters }: CrewContent): string[] {
  const problems: string[] = [];
  const jobs = new Set(billets.billets.map((billet) => billet.id));
  uniforms.wear.forEach((rule, i) => {
    for (const name of rule['put-on'])
      if (!uniforms.uniforms[name])
        problems.push(`uniforms.yaml, rule ${i + 1}: there is no uniform "${name}"`);
    for (const id of rule.billets ?? [])
      if (!jobs.has(id)) problems.push(`uniforms.yaml, rule ${i + 1}: there is no billet "${id}"`);
  });
  const worn = new Set(uniforms.wear.flatMap((rule) => rule['put-on']));
  for (const name of Object.keys(uniforms.uniforms))
    if (!worn.has(name)) problems.push(`uniforms.yaml: nobody ever wears "${name}"`);
  const ranks = new Set([
    ...billets.billets.flatMap((billet) => billet.ranks),
    ...characters.characters.map((character) => character.rank),
  ]);
  for (const rank of ranks)
    if (!uniforms.ranks[rank]) problems.push(`uniforms.yaml: no badge (or none) for "${rank}"`);
  return problems;
}
