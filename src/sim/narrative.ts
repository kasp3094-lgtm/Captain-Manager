/**
 * Plays an event's Ink script: line by line, with who says it, then the choices, some locked
 * with the reason ("Requires: Lt. Holm — Trusted") and some with a cost ("₡300"). The script
 * changes the command meters through fx() and the game says who noticed ("Lt. Cmdr. Okafor will
 * remember that."), never the number, except for budget and readiness.
 *
 * Tags the game reads (tech plan §3): on a line, `#speaker:<id>` (a named character, a job, or
 * one of the event's cast), `#goto:<room>` (the captain must walk there before the story goes
 * on), `#cut` (time passes) and `#situation:<id>` (how things stand outside from here on); on a
 * choice, `#req:<requirement>` and `#cost:budget:<credits>`. A choice that needs a flag stays hidden
 * until the flag is set.
 *
 * Before a decision the script says what it is about: lines with `#brief` (the situation, a point at
 * a time), `#advice` (what somebody aboard thinks, if the captain asks) and one with `#decide` (the
 * question). They aren't said; they come with the choices, as one beat. There, `#ask` on a choice
 * makes it something to ask before deciding, and `#for:<ids>` says who is in favour of it.
 *
 * `#trait:<id>` on a line or a choice makes it the captain's own: it is only there for a captain with that
 * trait (src/sim/captain.ts), and goes by the trait's name.
 *
 * Pure: tests play every branch headless.
 */
import { Story } from 'inkjs';
import type { CaptainWords } from './captain';
import type { Command, Target } from './command';

/** Who says a line, as the dialogue shows it. */
export interface Speaker {
  readonly id: string;
  /** "Lt. Cmdr. Okafor", "Captain Ilse Varga". */
  readonly name: string;
  /** "Executive officer", "Master of the Sable Wren". */
  readonly role: string;
}

export interface ChoiceView {
  /** Pass to choose(). */
  readonly index: number;
  readonly text: string;
  /** "₡300", if it costs something. */
  readonly cost: string | null;
  /** Why it can't be picked ("Requires: Lt. Holm — Trusted"); null if it can. */
  readonly locked: string | null;
  /** It only asks something: nothing is decided yet. */
  readonly ask: boolean;
  /** Whoever gave advice and is in favour of it, by the ids the script uses. */
  readonly backers: readonly string[];
  /** The captain's trait it is there for: "Battle-tested". */
  readonly own: string | null;
}

/** A point of the situation, before a decision. */
export interface Point {
  readonly text: string;
  /** The captain's trait that makes them notice: "Engine-room ears". */
  readonly own: string | null;
}

/** What somebody aboard thinks of a decision, if the captain asks. */
export interface Advice {
  readonly speaker: Speaker;
  readonly text: string;
}

export type Beat =
  | {
      readonly kind: 'line';
      readonly speaker: Speaker | null;
      readonly text: string;
      /** Time passes: the line shows on a dark screen, and the scene opens again after it. */
      readonly cut: boolean;
      /** The captain's trait that tells them this: "Ear for a lie". */
      readonly own: string | null;
    }
  /** Something small to choose, in the middle of a conversation. */
  | { readonly kind: 'choices'; readonly choices: readonly ChoiceView[] }
  | {
      readonly kind: 'decision';
      /** What there is to decide: "Do we answer the call?" */
      readonly question: string;
      /** What it is about, a point at a time. */
      readonly brief: readonly Point[];
      readonly advice: readonly Advice[];
      readonly choices: readonly ChoiceView[];
    }
  | { readonly kind: 'goto'; readonly room: string }
  | { readonly kind: 'end' };

/** A short note that something changed: "−₡300", "The crew approve." */
export interface Notice {
  readonly text: string;
  /** Good news, bad news, or neither. */
  readonly tone: 'up' | 'down' | 'even';
}

/** What the script needs from the game. */
export interface NarrativeHost {
  readonly command: Command;
  /** The event's title, for the log. */
  readonly cause: string;
  /** A speaker by id: a named character, a job (whoever holds it), or a cast member. */
  speaker(id: string): Speaker | null;
  /** The ship's name as the crew say it. */
  readonly ship: string;
  /** What the crew call the captain. */
  readonly captain: CaptainWords;
  /** The name of a trait, by its id. */
  trait(id: string): string;
  /** Sends a crew member to a room, to wait there until the event ends. */
  summon(who: string, room: string): void;
  /** Lets a crew member who was called go before the event ends. */
  leave(who: string): void;
}

export class Narrative {
  private readonly story: Story;
  /** Notices since the last call to takeNotices(). */
  private notices: Notice[] = [];
  private pendingGoto: string | null = null;
  /** Choices as last offered, to check a pick against. */
  private offered: ChoiceView[] = [];
  /** What has been said about the decision to come. */
  private about: { question: string | null; brief: Point[]; advice: Advice[] } = nothing();
  /** How things stand outside, by the last `#situation:` read; null before the first. */
  situation: string | null = null;

  constructor(
    json: string,
    private readonly host: NarrativeHost,
  ) {
    this.story = new Story(json);
    this.bind();
  }

  /** The next thing to show. Call again after a line or a goto; after choices, call choose(). */
  next(): Beat {
    if (this.pendingGoto) {
      const room = this.pendingGoto;
      this.pendingGoto = null;
      this.settled();
      return { kind: 'goto', room };
    }
    while (this.story.canContinue) {
      const text = (this.story.Continue() ?? '').trim();
      const tags = parseTags(this.story.currentTags ?? []);
      if (!this.theirs(tags)) continue;
      const own = this.own(tags);
      if (tags.situation) this.situation = tags.situation;
      if (tags.goto) this.pendingGoto = tags.goto;
      if (text === '') {
        if (this.pendingGoto) return this.next();
        continue;
      }
      const speaker = tags.speaker ? this.host.speaker(tags.speaker) : null;
      if (tags.part === 'brief') this.about.brief.push({ text, own });
      else if (tags.part === 'decide') this.about.question = text;
      else if (tags.part === 'advice') {
        if (!speaker) throw new Error(`#advice needs a #speaker: "${text}"`);
        this.about.advice.push({ speaker, text });
      } else return { kind: 'line', speaker, text, cut: tags.cut, own };
    }
    const choices = this.story.currentChoices
      .map((choice) => this.view(choice.index, choice.text, parseTags(choice.tags ?? [])))
      .filter((choice): choice is ChoiceView => choice !== null);
    this.offered = choices;
    const { question, brief, advice } = this.about;
    if (question !== null && choices.some((choice) => !choice.ask))
      return { kind: 'decision', question, brief: [...brief], advice: [...advice], choices };
    this.settled();
    if (choices.length > 0) return { kind: 'choices', choices };
    return { kind: 'end' };
  }

  /** Whoever writes about a decision has to come to it; the tests play every branch and find out. */
  private settled(): void {
    const { question, brief, advice } = this.about;
    if (question !== null) throw new Error(`Nothing to decide after "${question}"`);
    const loose = brief[0]?.text ?? advice[0]?.text;
    if (loose) throw new Error(`No #decide after "${loose}"`);
  }

  /** Picks a choice that was offered and isn't locked. */
  choose(index: number): void {
    const choice = this.offered.find((offered) => offered.index === index);
    if (!choice) throw new Error(`Choice ${index} wasn't offered`);
    if (choice.locked) throw new Error(`Choice ${index} is locked: ${choice.locked}`);
    this.offered = [];
    this.about = nothing();
    this.story.ChooseChoiceIndex(index);
  }

  /** What changed since last asked, as notices for the player. */
  takeNotices(): Notice[] {
    const notices = this.notices;
    this.notices = [];
    return notices;
  }

  /** Where the script has got to, for save files (src/sim/save.ts). */
  save(): string {
    return this.story.state.ToJson() as string;
  }

  /** Picks the script up where a save left it (between scenes: never with choices waiting). */
  load(saved: string): void {
    this.story.state.LoadJson(saved);
    this.pendingGoto = null;
    this.offered = [];
    this.about = nothing();
    this.notices = [];
  }

  /** Whether this captain gets to see it: it may be there for a trait they don't have. */
  private theirs({ trait }: Tags): boolean {
    return trait === undefined || this.host.command.is(trait);
  }

  private own({ trait }: Tags): string | null {
    return trait === undefined ? null : this.host.trait(trait);
  }

  private view(index: number, text: string, tags: Tags): ChoiceView | null {
    const command = this.host.command;
    if (!this.theirs(tags)) return null;
    const requirements = [...tags.req];
    let cost: string | null = null;
    if (tags.cost) {
      // What this captain pays.
      const price = -command.bent('budget', -tags.cost).amount;
      cost = `₡${price.toLocaleString('en-GB')}`;
      requirements.push(`budget>=${price}`);
    }
    let locked: string | null = null;
    for (const requirement of requirements) {
      const unmet = command.unmet(requirement);
      if (!unmet) continue;
      // Options that need something the captain did earlier stay secret until they did it.
      if (requirement.includes('flag:')) return null;
      locked ??= this.describe(requirement);
    }
    const { ask, for: backers } = tags;
    return { index, text: text.trim(), cost, locked, ask, backers, own: this.own(tags) };
  }

  /** "Requires: Lt. Holm — Trusted", "Requires: ₡300", "Requires: readiness 60 %". */
  private describe(requirement: string): string {
    const [, target = '', , value = ''] =
      /^((?:rel\.)?[\w-]+)\s*(>=|<=|>|<)\s*(.+)$/.exec(requirement) ?? [];
    if (target.startsWith('rel.')) {
      const who = this.host.speaker(target.slice(4))?.name ?? target.slice(4);
      return `Requires: ${who} — ${capitalise(value)}`;
    }
    if (target === 'budget') return `Requires: ₡${Number(value).toLocaleString('en-GB')}`;
    if (target === 'readiness') return `Requires: readiness ${value} %`;
    if (target === 'crew' || target === 'highCommand') {
      const meter = target === 'crew' ? 'Crew' : 'High Command';
      return `Requires: ${meter} — ${capitalise(value)}`;
    }
    return `Requires: ${requirement}`;
  }

  /** The functions every script can call (declared for it by src/content/ink.ts). */
  private bind(): void {
    const { story, host } = this;
    const command = host.command;
    story.BindExternalFunction('fx', (what: string, amount: number) => {
      if (!command.knows(what)) throw new Error(`fx: no meter or relation "${what}"`);
      const change = command.apply(what, amount, host.cause);
      if (change.amount !== 0) this.notices.push(this.notice(what, change.amount));
    });
    story.BindExternalFunction('flag', (name: string) => {
      command.flags.add(name);
    });
    story.BindExternalFunction('has', (name: string) => command.flags.has(name), true);
    story.BindExternalFunction('meter', (what: string) => command.value(what as Target), true);
    story.BindExternalFunction('tier', (what: string) => command.tier(what as Target) ?? '', true);
    story.BindExternalFunction('summon', (who: string, room: string) => host.summon(who, room));
    story.BindExternalFunction('leave', (who: string) => host.leave(who));
    story.BindExternalFunction('name', (who: string) => host.speaker(who)?.name ?? who, true);
    story.BindExternalFunction(
      'last',
      (who: string) => host.speaker(who)?.name.split(' ').pop() ?? who,
      true,
    );
    story.BindExternalFunction('ship', () => host.ship, true);
    story.BindExternalFunction('trait', (id: string) => command.is(id), true);
    story.BindExternalFunction('sir', () => host.captain.sir, true);
    story.BindExternalFunction(
      'captain',
      (part: string) => {
        if (!isPart(part)) throw new Error(`captain: "${part}" is not ${PARTS.join(', ')}`);
        return host.captain[part];
      },
      true,
    );
  }

  private notice(target: Target, amount: number): Notice {
    const tone = amount > 0 ? 'up' : 'down';
    switch (target) {
      case 'budget':
        return {
          text: `${amount > 0 ? '+' : '−'}₡${Math.abs(amount).toLocaleString('en-GB')}`,
          tone,
        };
      case 'readiness':
        return { text: `Readiness ${amount > 0 ? '+' : '−'}${Math.abs(amount)} %`, tone };
      case 'fatigue':
        // More fatigue is bad news.
        return {
          text: amount > 0 ? 'The crew are wearier.' : 'The crew are better rested.',
          tone: amount > 0 ? 'down' : 'up',
        };
      case 'crew':
        return { text: amount > 0 ? 'The crew approve.' : "The crew won't like that.", tone };
      case 'highCommand':
        return {
          text: amount > 0 ? 'High Command will approve.' : "High Command won't like that.",
          tone,
        };
      default: {
        const who = this.host.speaker(target.slice(4))?.name ?? target.slice(4);
        return { text: `${who} will remember that.`, tone };
      }
    }
  }
}

/** What a script can put in a line about the captain: `{captain("family")}`. */
export const PARTS = ['given', 'family', 'rank', 'they', 'them', 'their'] as const;
export const isPart = (part: string): part is (typeof PARTS)[number] =>
  (PARTS as readonly string[]).includes(part);

const nothing = () => ({ question: null, brief: [], advice: [] });

interface Tags {
  speaker?: string;
  goto?: string;
  situation?: string;
  cut: boolean;
  /** The line belongs to the decision to come. */
  part?: 'brief' | 'advice' | 'decide';
  req: string[];
  cost?: number;
  ask: boolean;
  for: string[];
  trait?: string;
}

/** Reads `#speaker:okafor`, `#goto:hangar`, `#cut`, `#brief`, `#req:…`, `#cost:budget:300` and the rest. */
function parseTags(tags: readonly string[]): Tags {
  const out: Tags = { cut: false, req: [], ask: false, for: [] };
  for (const raw of tags) {
    const tag = raw.trim();
    if (tag === 'cut') out.cut = true;
    else if (tag === 'ask') out.ask = true;
    else if (tag === 'brief' || tag === 'advice' || tag === 'decide') out.part = tag;
    const colon = tag.indexOf(':');
    if (colon < 0) continue;
    const [name, value] = [tag.slice(0, colon).trim(), tag.slice(colon + 1).trim()];
    if (name === 'speaker') out.speaker = value;
    else if (name === 'goto') out.goto = value;
    else if (name === 'situation') out.situation = value;
    else if (name === 'req') out.req.push(value);
    else if (name === 'trait') out.trait = value;
    else if (name === 'for') out.for.push(...idsIn(value));
    else if (name === 'cost') {
      const cost = /^budget:(\d+)$/.exec(value);
      if (cost) out.cost = Number(cost[1]);
    }
  }
  return out;
}

/** "okafor, moreau" as a list. */
export const idsIn = (value: string): string[] =>
  value
    .split(',')
    .map((id) => id.trim())
    .filter(Boolean);

function capitalise(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1);
}
