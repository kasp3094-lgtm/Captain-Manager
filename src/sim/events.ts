/**
 * When events happen. An event waits for its time (trigger.day and trigger.after), then the ship
 * calls the captain ("Captain to the bridge.") and the crew it needs head there. It starts when
 * the captain walks into its room or, if it is led from the captain's chair (trigger.chair), sits down
 * there; a `#goto` in the script sends the captain somewhere else before it goes on; when the script
 * ends, it's done for good. One event at a time. Between scenes, where things stand can be saved and
 * restored (src/sim/save.ts).
 *
 * Pure: the game reads `active` to show the call, the objective and the dialogue.
 */
import { minutes, type CrewContent } from '../content/crew';
import type { EventData, Situation } from '../content/events';
import type { Ship } from '../content/ship';
import type { Vessels } from '../content/vessels';
import {
  METERS,
  parseRequirement,
  tierStart,
  type Change,
  type Command,
  type Target,
} from './command';
import { hash } from './crew';
import { Narrative, idsIn, type NarrativeHost } from './narrative';
import { DAY } from './schedule';

/** An event as the game runs it: its record, its compiled script and the file it came from. */
export interface GameEvent extends EventData {
  /** The compiled Ink, as JSON. */
  readonly story: string;
  readonly file: string;
}

/**
 * - `called`: due; the captain has been called to its room.
 * - `playing`: the captain is there and the script is running.
 * - `away`: the script sent the captain to another room.
 * - `done`: finished; it won't happen again.
 */
export type EventStatus = 'called' | 'playing' | 'away' | 'done';

export interface ActiveEvent {
  readonly event: GameEvent;
  status: EventStatus;
  /** The room the captain must get to, while called or away. */
  room: string;
  /** Set while the script runs. */
  narrative: Narrative | null;
  /** Where the log was when it started, to sum up what it changed. */
  readonly logStart: number;
  /** Crew sent to rooms for it (id → room), to let go when it ends. */
  readonly summoned: Map<string, string>;
}

/** How things stand outside: one of an event's situations, and since when (minutes since day 0 began). */
export interface Standing {
  readonly event: string;
  readonly situation: string;
  readonly since: number;
}

/** The events as a save file keeps them (src/sim/save.ts). */
export interface EventsSnapshot {
  /** Every event already done, by id. */
  readonly done: readonly string[];
  /** The event under way. Saves are made between its scenes, never in the middle of one. */
  readonly active: {
    readonly id: string;
    readonly status: 'called' | 'away';
    readonly room: string;
    /** Where the script had got to, in Ink's own format; null before its first scene. */
    readonly story: string | null;
    /** A fingerprint of the compiled script, to tell whether it changed since the save. */
    readonly script: string;
    readonly logStart: number;
    /** Crew sent to rooms for it, as [id, room]. */
    readonly summoned: readonly (readonly [string, string])[];
  } | null;
  readonly standing: Standing | null;
}

/** What the game hears from the director this frame. */
export type EventSignal =
  | { readonly kind: 'call'; readonly event: GameEvent; readonly text: string | null }
  | { readonly kind: 'start'; readonly event: GameEvent }
  | { readonly kind: 'resume'; readonly event: GameEvent };

export class EventDirector {
  active: ActiveEvent | null = null;
  /** How things stand outside. It stays so when the event is over, until another one changes it. */
  standing: Standing | null = null;
  private readonly done = new Set<string>();
  /** Minutes since day 0 began, as of the last update. */
  private now = 0;

  constructor(
    private readonly events: readonly GameEvent[],
    private readonly command: Command,
    /** Builds what a script needs for an event (speakers, summons…). */
    private readonly host: (event: GameEvent) => NarrativeHost,
  ) {}

  /**
   * Moves things on: calls the captain when an event falls due, and starts or resumes it when the
   * captain is in its room. `room` is where the captain is (a room id, or null in a shaft), `seated`
   * whether they sit in their chair there.
   */
  update(day: number, minute: number, room: string | null, seated = false): EventSignal[] {
    this.now = day * DAY + minute;
    const signals: EventSignal[] = [];
    if (!this.active) {
      const due = this.events.find(
        (event) =>
          !this.done.has(event.id) &&
          (event.trigger.day === undefined || event.trigger.day === day) &&
          minute >= minutes(event.trigger.after),
      );
      if (due) signals.push(this.call(due));
    }
    const active = this.active;
    if (
      active &&
      (active.status === 'called' || active.status === 'away') &&
      room === active.room &&
      (seated || !this.fromChair)
    ) {
      const resuming = active.status === 'away';
      active.status = 'playing';
      active.narrative ??= new Narrative(active.event.story, this.hostFor(active));
      signals.push({ kind: resuming ? 'resume' : 'start', event: active.event });
    }
    return signals;
  }

  /** Where the captain is wanted next, the scene is led from their chair. */
  get fromChair(): boolean {
    const { active } = this;
    if (!active) return false;
    const { room, chair } = active.event.trigger;
    return chair && active.room === room;
  }

  /** Notes how things stand outside, by the name the record of the event under way has for it. */
  stand(situation: string | null | undefined): void {
    const event = this.active?.event.id;
    const { standing } = this;
    if (!event || !situation) return;
    if (standing?.event === event && standing.situation === situation) return;
    this.standing = { event, situation, since: this.now };
  }

  /** The record of how things stand outside, and since when. */
  get outside(): { readonly situation: Situation; readonly since: number } | null {
    const { standing } = this;
    const event = standing && this.events.find(({ id }) => id === standing.event);
    const situation = event?.situations[standing!.situation];
    return situation ? { situation, since: standing!.since } : null;
  }

  /** Calls an event at once, whether it is due or not (`?event=`). Null if there's no such event. */
  force(id: string, day: number, minute: number): EventSignal | null {
    this.now = day * DAY + minute;
    const event = this.events.find((candidate) => candidate.id === id);
    if (!event || this.active) return null;
    return this.call(event);
  }

  /** The script sent the captain to a room: wait for them there. */
  away(room: string): void {
    if (!this.active) return;
    this.active.status = 'away';
    this.active.room = room;
  }

  /** The script ended: what it changed, for the outcome card. */
  finish(): Change[] {
    const active = this.active;
    if (!active) return [];
    this.done.add(active.event.id);
    this.active = null;
    return this.command.log.slice(active.logStart);
  }

  /** Every event that has happened, for saves and tests. */
  get finished(): ReadonlySet<string> {
    return this.done;
  }

  /** True while a scene is playing: the game can't be saved until it ends or moves on. */
  get inScene(): boolean {
    return this.active?.status === 'playing';
  }

  /** Where things stand, for a save file. Not in the middle of a scene (see `inScene`). */
  snapshot(): EventsSnapshot {
    const active = this.active;
    if (active?.status === 'playing') throw new Error("Can't save in the middle of a scene");
    return {
      done: [...this.done],
      active: active && {
        id: active.event.id,
        status: active.status as 'called' | 'away',
        room: active.room,
        story: active.narrative?.save() ?? null,
        script: fingerprint(active.event.story),
        logStart: active.logStart,
        summoned: [...active.summoned],
      },
      standing: this.standing,
    };
  }

  /**
   * Puts saved events back; restore the command state first. An event the game no longer has
   * is dropped. If the event's script has changed since the save (a newer version of the game),
   * or its saved place in the script can't be read, the event starts over from its call.
   */
  restore(saved: EventsSnapshot): void {
    this.done.clear();
    for (const id of saved.done) this.done.add(id);
    this.active = null;
    this.standing = saved.standing;
    // Gone from the event's record since the save.
    if (!this.outside) this.standing = null;
    const at = saved.active;
    const event = at && this.events.find((candidate) => candidate.id === at.id);
    if (!at || !event) return;
    const active: ActiveEvent = {
      event,
      status: at.status,
      room: at.room,
      narrative: null,
      logStart: Math.min(at.logStart, this.command.log.length),
      summoned: new Map(at.summoned),
    };
    this.active = active;
    if (at.story === null) return;
    if (at.script === fingerprint(event.story)) {
      const narrative = new Narrative(event.story, this.hostFor(active));
      try {
        narrative.load(at.story);
        active.narrative = narrative;
        return;
      } catch {
        // Unreadable: start over, below.
      }
    }
    active.status = 'called';
    active.room = event.trigger.room;
    active.summoned.clear();
    for (const who of event.summon) active.summoned.set(who, event.trigger.room);
    if (this.standing?.event === event.id) this.standing = null;
    this.stand(event.trigger.situation);
  }

  private call(event: GameEvent): EventSignal {
    this.active = {
      event,
      status: 'called',
      room: event.trigger.room,
      narrative: null,
      logStart: this.command.log.length,
      summoned: new Map(event.summon.map((who) => [who, event.trigger.room])),
    };
    this.stand(event.trigger.situation);
    return { kind: 'call', event, text: event.trigger.call ?? null };
  }

  /** What the script needs, noting whoever it summons so they can be let go at the end. */
  private hostFor(active: ActiveEvent): NarrativeHost {
    const host = this.host(active.event);
    return {
      ...host,
      summon: (who, room) => {
        active.summoned.set(who, room);
        host.summon(who, room);
      },
      leave: (who) => {
        active.summoned.delete(who);
        host.leave(who);
      },
    };
  }
}

/** A short fingerprint of a compiled script. */
function fingerprint(story: string): string {
  return hash(story).toString(16);
}

/** What an event is checked against. */
export interface EventSetting {
  readonly ship: Ship;
  readonly crew: CrewContent;
  readonly vessels: Vessels;
  /** The rooms with a captain's chair in them. */
  readonly chairs: ReadonlySet<string>;
}

/** Every tag a script may use, and whether something stands after it. */
const TAGS: Readonly<Record<string, boolean>> = {
  speaker: true,
  goto: true,
  situation: true,
  cut: false,
  brief: false,
  advice: false,
  decide: false,
  req: true,
  cost: true,
  ask: false,
  for: true,
};
/** The longest line the decision screen has room for. */
const LONGEST: Readonly<Record<string, number>> = { brief: 170, advice: 230, decide: 56 };

/**
 * Checks an event's record and script against the rest of the content, as sentences: every speaker,
 * room, meter, requirement, situation, ship and summoned crew member must exist. The script must also
 * compile (src/content/ink.ts); the unit tests play every branch.
 */
export function checkEventScript(
  event: EventData,
  file: string,
  source: string,
  { ship, crew, vessels, chairs }: EventSetting,
): string[] {
  const problems: string[] = [];
  const say = (message: string) => problems.push(`${file}: ${message}`);
  const characters = new Set(crew.characters.characters.map((character) => character.id));
  const billets = new Set(crew.billets.billets.map((billet) => billet.id));
  const rooms = new Set(ship.decks.flatMap((deck) => deck.rooms.map((room) => room.id)));
  const speakers = new Set([...characters, ...billets, ...Object.keys(event.cast)]);
  const targets = new Set<string>([...METERS, ...[...characters].map((id) => `rel.${id}`)]);

  const { room, chair, situation } = event.trigger;
  if (!rooms.has(room)) say(`trigger.room: there is no room "${room}"`);
  else if (chair && !chairs.has(room))
    say(`trigger.chair: there is no captain's chair in "${room}"`);
  for (const who of event.summon) {
    if (!characters.has(who)) say(`summon: "${who}" is not a named character`);
  }
  for (const id of Object.keys(event.cast)) {
    if (characters.has(id) || billets.has(id)) say(`cast: "${id}" is already a character or a job`);
  }
  for (const problem of checkSituations(event, vessels)) say(problem);
  const shown = new Set(situation ? [situation] : []);

  source.split('\n').forEach((line, i) => {
    const at = (message: string) => say(`line ${i + 1}: ${message}`);
    const code = line.replace(/\/\/.*$/, '').trim();
    const choice = /^[*+]/.test(code);
    const tags = new Map(
      [...code.matchAll(/#\s*([a-z]+)\s*(?::\s*([^#\]]+))?/g)].map(([, name, value]) => [
        name!,
        value?.trim() ?? '',
      ]),
    );
    for (const [name, value] of tags) {
      if (!(name in TAGS)) at(`#${name}: there is no such tag`);
      else if (TAGS[name] && !value) at(`#${name}: something is missing after it`);
      if ((name === 'ask' || name === 'for' || name === 'req' || name === 'cost') && !choice)
        at(`#${name}: only on a choice`);
      const words = code.slice(0, code.indexOf('#')).trim();
      if (name in LONGEST && words.length > LONGEST[name]!)
        at(`#${name}: ${words.length} letters are too many, ${LONGEST[name]} fit`);
    }
    const speaker = tags.get('speaker');
    if (speaker && !speakers.has(speaker))
      at(`#speaker:${speaker}: not a character id, a job (billet id) or one of the event's cast`);
    if (tags.has('advice') && !speaker) at('#advice: who says it? Add #speaker:<id>');
    for (const who of idsIn(tags.get('for') ?? ''))
      if (!speakers.has(who)) at(`#for:${who}: not a character id or a job (billet id)`);
    const goal = tags.get('goto');
    if (goal && !rooms.has(goal)) at(`#goto:${goal}: there is no room "${goal}"`);
    const standing = tags.get('situation');
    if (standing) {
      shown.add(standing);
      if (!event.situations[standing])
        at(`#situation:${standing}: the event's record has no such situation`);
    }
    const cost = tags.get('cost');
    if (cost && !/^budget:\d+$/.test(cost)) at(`#cost:${cost}: write it as #cost:budget:<credits>`);
    for (const [, tag] of code.matchAll(/#\s*req\s*:\s*([^#\]]+)/g))
      checkRequirement(tag!.trim(), at);
    for (const [, target] of code.matchAll(/\bfx\(\s*"([^"]*)"/g)) {
      if (!targets.has(target!))
        at(`fx("${target}"): use ${METERS.join(', ')} or rel.<character id>`);
    }
    for (const [, who, room] of code.matchAll(/\bsummon\(\s*"([^"]*)"\s*,\s*"([^"]*)"/g)) {
      if (!characters.has(who!)) at(`summon("${who}"): not a named character`);
      if (!rooms.has(room!)) at(`summon(…, "${room}"): there is no room "${room}"`);
    }
    for (const [, who] of code.matchAll(/\bleave\(\s*"([^"]*)"/g)) {
      if (!characters.has(who!)) at(`leave("${who}"): not a named character`);
    }
    for (const [, who] of code.matchAll(/\b(?:name|last)\(\s*"([^"]*)"/g)) {
      if (!speakers.has(who!)) at(`name("${who}"): not a character id, a job or one of the cast`);
    }
  });

  function checkRequirement(tag: string, at: (message: string) => void): void {
    const requirement = parseRequirement(tag);
    if (!requirement) {
      at(`#req:${tag}: write it like rel.holm>=trusted, budget>=300 or flag:boarded`);
    } else if (requirement.kind === 'meter') {
      if (!targets.has(requirement.target))
        at(`#req:${tag}: no meter or relation "${requirement.target}"`);
      else if (
        typeof requirement.value === 'string' &&
        tierStart(requirement.target as Target, requirement.value) === null
      ) {
        at(`#req:${tag}: "${requirement.value}" is not a tier of ${requirement.target}`);
      }
    }
  }

  for (const id of Object.keys(event.situations))
    if (!shown.has(id))
      say(`situations: ${id}: never used; the script sets it with #situation:${id}`);
  return problems;
}

/** Every ship in a picture has a model, and is there only once if a line or a label needs it. */
function checkSituations({ situations, trigger }: EventData, vessels: Vessels): string[] {
  const problems: string[] = [];
  const known = new Set(['ours', ...vessels.others.map(({ id }) => id)]);
  if (trigger.situation && !situations[trigger.situation])
    problems.push(`trigger.situation: there is no situation "${trigger.situation}"`);
  for (const [id, { ships, links, contacts }] of Object.entries(situations)) {
    const say = (message: string) => problems.push(`situations: ${id}: ${message}`);
    for (const { ship } of [...ships, ...contacts])
      if (!known.has(ship)) say(`"${ship}" is neither "ours" nor one of others in vessels.yaml`);
    if (contacts.some(({ ship }) => ship === 'ours')) say('contacts: we are not our own contact');
    const count = (ship: string) => ships.filter((one) => one.ship === ship).length;
    for (const { from, to } of links)
      for (const end of [from, to])
        if (count(end) !== 1) say(`links: "${end}" must be in the picture once`);
    for (const { ship } of ships.filter(({ note }) => note))
      if (ships.filter((one) => one.ship === ship && one.note).length > 1)
        say(`ships: only one "${ship}" can have a note`);
  }
  return problems;
}
