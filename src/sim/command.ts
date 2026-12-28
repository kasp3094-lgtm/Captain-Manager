/**
 * The captain's standing: the five command meters (design doc §5) and the state around them.
 * Budget, combat readiness, crew relations, High Command standing and a relation with each
 * named character, plus fatigue and story flags. Everything changes through `apply`, which bends it
 * the way the captain's traits do (src/sim/captain.ts), clamps to each meter's range and logs what
 * changed and why, so the game can always say why a meter moved. Requirements on choices ("Requires:
 * Master Chief — Trusted") are checked here.
 *
 * Pure: no rendering, so the event scripts can be played and tested headless.
 */

/** The meters an effect can change, besides a relation (`rel.<character id>`). */
export const METERS = ['budget', 'readiness', 'crew', 'highCommand', 'fatigue'] as const;
export type Meter = (typeof METERS)[number];

/** What an effect or a requirement names: a meter, or `rel.<character id>`. */
export type Target = Meter | `rel.${string}`;

export interface CommandStart {
  readonly budget: number;
  readonly readiness: number;
  readonly crew: number;
  readonly highCommand: number;
  readonly fatigue: number;
  /** Relations that don't start at 0, by character id. */
  readonly relations: Readonly<Record<string, number>>;
}

/** How much further a meter moves with this captain, or how much less: 1 is as for anybody. */
export interface Bend {
  /** The trait it comes from. */
  readonly trait: string;
  /** A meter, or `relations`: what every named character thinks of the captain. */
  readonly of: Meter | 'relations';
  readonly gains: number;
  readonly losses: number;
}

/** What the captain's past does to the command (src/sim/captain.ts works it out). */
export interface Nature {
  readonly background: string | null;
  readonly traits: readonly string[];
  /** Added to where a meter or a relation starts. */
  readonly start: Readonly<Partial<Record<Target, number>>>;
  readonly bends: readonly Bend[];
}

/** A captain without a past: everything counts as it is written. */
export const NOBODY: Nature = { background: null, traits: [], start: {}, bends: [] };

/** Everything about the command state a save file keeps (src/sim/save.ts). */
export interface CommandSnapshot {
  /** Every meter and relation, by target (`budget`, `rel.okafor`…). */
  readonly values: Readonly<Record<string, number>>;
  readonly flags: readonly string[];
  readonly log: readonly Change[];
}

/** One change, as the log keeps it. */
export interface Change {
  readonly target: Target;
  /** What actually changed after clamping; 0 if the meter was already at its limit. */
  readonly amount: number;
  readonly before: number;
  readonly after: number;
  /** Why: the event or decision, as the log shows it. */
  readonly cause: string;
  /** The captain's trait that made it more or less than it would have been, if one did. */
  readonly trait: string | null;
}

/** Each meter's range (design doc §5). Budget has no upper limit. */
export const RANGES: Readonly<Record<Meter | 'rel', readonly [number, number]>> = {
  budget: [0, Number.POSITIVE_INFINITY],
  readiness: [0, 100],
  crew: [0, 100],
  highCommand: [-100, 100],
  fatigue: [0, 100],
  rel: [-100, 100],
};

/** Tiers, low to high, with the value each starts at (design doc §5). */
const RELATION_TIERS = [
  ['hostile', -100],
  ['strained', -59],
  ['neutral', -19],
  ['trusted', 20],
  ['loyal', 60],
] as const;
const HIGH_COMMAND_TIERS = [
  ['disgraced', -100],
  ['doubted', -59],
  ['unremarkable', -19],
  ['respected', 20],
  ['favoured', 60],
] as const;
const CREW_TIERS = [
  ['mutinous', 0],
  ['sullen', 20],
  ['steady', 40],
  ['good', 60],
  ['devoted', 80],
] as const;

export class Command {
  private readonly values = new Map<string, number>();
  readonly flags = new Set<string>();
  readonly log: Change[] = [];

  constructor(
    private readonly start: CommandStart,
    /** Every character with a relation: the named crew. */
    readonly characters: readonly string[],
    /** What the captain's past does to all of this. */
    private nature: Nature = NOBODY,
  ) {
    this.reset();
  }

  /** Another captain takes over: everything starts again, their way. */
  begin(nature: Nature): void {
    this.nature = nature;
    this.reset();
  }

  /** Whether one of the captain's traits, or their background, goes by this id. */
  is(id: string): boolean {
    return this.nature.background === id || this.nature.traits.includes(id);
  }

  /** Everything to save: every meter and relation, the flags and the log. */
  snapshot(): CommandSnapshot {
    return {
      values: Object.fromEntries(this.values),
      flags: [...this.flags],
      log: this.log.map((change) => ({ ...change })),
    };
  }

  /**
   * Puts a saved state back, with the captain it belongs to. A meter or relation the save doesn't have
   * (a character added since) keeps its starting value; one the game no longer has is dropped.
   */
  restore(saved: CommandSnapshot, nature: Nature = this.nature): void {
    this.begin(nature);
    for (const [target, value] of Object.entries(saved.values)) {
      if (this.values.has(target)) this.values.set(target, value);
    }
    for (const flag of saved.flags) this.flags.add(flag);
    for (const change of saved.log) this.log.push({ ...change });
  }

  /** Back to the starting values, with no flags and an empty log. */
  private reset(): void {
    this.values.clear();
    for (const meter of METERS) this.values.set(meter, this.start[meter]);
    for (const id of this.characters) this.values.set(`rel.${id}`, this.start.relations[id] ?? 0);
    for (const [target, amount] of Object.entries(this.nature.start) as [Target, number][])
      if (this.knows(target)) this.values.set(target, within(target, this.value(target) + amount));
    this.flags.clear();
    this.log.length = 0;
  }

  /** True when the target names a meter or a known character's relation. */
  knows(target: string): target is Target {
    return this.values.has(target);
  }

  value(target: Target): number {
    const value = this.values.get(target);
    if (value === undefined) throw new Error(`No such meter or relation: ${target}`);
    return value;
  }

  /**
   * What a change comes to with this captain, and the trait that makes the difference. Rounded the way
   * the trait bends it, so that it shows in small changes too; but nothing is lost altogether.
   */
  bent(target: Target, amount: number): { readonly amount: number; readonly trait: string | null } {
    const of = target.startsWith('rel.') ? 'relations' : target;
    const bend = this.nature.bends.find((one) => one.of === of);
    const factor = bend ? (amount > 0 ? bend.gains : bend.losses) : 1;
    if (!bend || factor === 1 || amount === 0) return { amount, trait: null };
    const plain = Math.abs(amount);
    const much = factor > 1 ? Math.ceil(plain * factor) : Math.max(1, Math.floor(plain * factor));
    return { amount: Math.sign(amount) * much, trait: much === plain ? null : bend.trait };
  }

  /** Changes a meter by `amount`, as the captain's traits bend it and within its range, and logs it. */
  apply(target: Target, amount: number, cause: string): Change {
    const before = this.value(target);
    const { amount: much, trait } = this.bent(target, amount);
    const after = within(target, before + much);
    this.values.set(target, after);
    const change = { target, amount: after - before, before, after, cause, trait };
    this.log.push(change);
    return change;
  }

  /** The tier a meter is in, e.g. "trusted"; null for meters without tiers. */
  tier(target: Target): string | null {
    return tierAt(target, this.value(target));
  }

  /**
   * Checks a requirement written in content: `budget>=400`, `readiness<50`, `rel.delgado>=trusted`,
   * `flag:boarded_wren` or `!flag:boarded_wren`. Returns why it isn't met, or null if it is.
   */
  unmet(requirement: string): string | null {
    const parsed = parseRequirement(requirement);
    if (!parsed) return `can't read "${requirement}"`;
    if (parsed.kind === 'flag') {
      return this.flags.has(parsed.flag) === parsed.set
        ? null
        : parsed.set
          ? 'not yet'
          : 'no longer';
    }
    const { target, op, value } = parsed;
    if (!this.knows(target)) return `no such meter: ${target}`;
    const threshold = typeof value === 'number' ? value : tierStart(target, value);
    if (threshold === null) return `no tier "${value}" for ${target}`;
    const current = this.value(target);
    const ok =
      op === '>='
        ? current >= threshold
        : op === '>'
          ? current > threshold
          : op === '<='
            ? current <= threshold
            : current < threshold;
    return ok ? null : 'not met';
  }
}

export type Requirement =
  | { readonly kind: 'flag'; readonly flag: string; readonly set: boolean }
  | {
      readonly kind: 'meter';
      readonly target: Target;
      readonly op: '>=' | '>' | '<=' | '<';
      readonly value: number | string;
    };

/** Reads a requirement written in content; null if it can't be read. */
export function parseRequirement(text: string): Requirement | null {
  const flag = /^(!?)flag:([a-z0-9_-]+)$/.exec(text.trim());
  if (flag) return { kind: 'flag', flag: flag[2]!, set: flag[1] !== '!' };
  const meter = /^((?:rel\.)?[a-zA-Z0-9_-]+)\s*(>=|<=|>|<)\s*(-?\d+|[a-z]+)$/.exec(text.trim());
  if (!meter) return null;
  const raw = meter[3]!;
  return {
    kind: 'meter',
    target: meter[1] as Target,
    op: meter[2] as '>=' | '>' | '<=' | '<',
    value: /^-?\d+$/.test(raw) ? Number(raw) : raw,
  };
}

/** The value a tier starts at for a meter, or null if the meter has no such tier. */
export function tierStart(target: Target, tier: string): number | null {
  const found = tiersOf(target)?.find(([name]) => name === tier);
  return found ? found[1] : null;
}

/** The tier a value of a meter is in, e.g. "trusted"; null for meters without tiers. */
export function tierAt(target: Target, value: number): string | null {
  return tiersOf(target)?.findLast(([, from]) => value >= from)?.[0] ?? null;
}

function tiersOf(target: Target): readonly (readonly [string, number])[] | null {
  if (target.startsWith('rel.')) return RELATION_TIERS;
  return target === 'highCommand' ? HIGH_COMMAND_TIERS : target === 'crew' ? CREW_TIERS : null;
}

/** A meter's value, kept within its range. */
function within(target: Target, value: number): number {
  const [low, high] = RANGES[target.startsWith('rel.') ? 'rel' : (target as Meter)];
  return Math.min(high, Math.max(low, value));
}
