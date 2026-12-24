/**
 * What someone has on: the first rule of content/crew/uniforms.yaml that fits who they are and
 * what they are doing. Also adds what they always wear, such as glasses. Pure.
 */
import type { Doing, Uniforms, Wear } from '../content/crew';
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

export function outfitFor(
  member: Pick<CrewMember, 'id' | 'group' | 'department' | 'billet' | 'look'>,
  doing: Doing,
  uniforms: Uniforms,
): Outfit {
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
  const pieces = uniform.pieces.map((piece) => {
    const [part, sheet] = piece.split('/');
    return sheet ? { part: part!, sheet } : { part: part! };
  });
  const extra = member.look.wear;
  const working = doing === 'duty' || doing === 'patrol';
  if (extra && (working || (!WORK_ONLY.has(extra) && doing !== 'sleep'))) {
    for (const part of EXTRAS[extra])
      if (!pieces.some((p) => p.part === part)) pieces.push({ part });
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
