/**
 * Plays events in the running game: the ship-wide call ("Captain to the bridge."), where the
 * captain is wanted, the crew an event needs walking to its room, and the scene itself: lines on
 * Continue, choices, notices of what changed, and an outcome card at the end. A `#goto` in a
 * script ends the scene until the captain walks into the next room.
 *
 * A decision has two halves: first the captain hears what their people think of it, whom they like and
 * as often as they like; then, on the decision screen, they give an order.
 *
 * Glue between the event rules (src/sim/events.ts), the crew (src/crew/life.ts) and the interface
 * (src/ui/SceneView.tsx, DecisionView.tsx). The game (game.ts) owns it and shows the scene: who stands
 * where, whom the camera is on.
 */
import type { Vessels } from '../content/vessels';
import type { CrewLife } from '../crew/life';
import type { Change, Command, Target } from '../sim/command';
import { callSign, type CrewMember } from '../sim/crew';
import type { CaptainWords } from '../sim/captain';
import { EventDirector, type EventSignal, type GameEvent } from '../sim/events';
import type { Beat, NarrativeHost, Notice, Speaker } from '../sim/narrative';
import {
  NO_EVENT,
  eventUi,
  type EventDecision,
  type EventLine,
  type EventNotice,
  type OutcomeLine,
} from '../ui/state';

/** How long a notice stays, in milliseconds. */
const NOTICE_MS = 5200;

/** What the event player needs from the game. */
export interface EventHooks {
  /** The ship calls the captain. */
  call(text: string): void;
  /** The captain is wanted in a room, or nowhere (null); `chair`: in their chair there. */
  wanted(room: string | null, chair: boolean): void;
  /** The event needs someone in a room; `chair`: to stand before the captain's chair there. */
  summon(who: string, room: string, chair: boolean): void;
  dismiss(who: string): void;
  /** A scene opens where the captain is: set it up, then call `play` for the first line. */
  open(play: () => void): void;
  /**
   * A line is said, by someone aboard (their id), a voice from off the ship or the narrator
   * (null). True if whoever says it is there.
   */
  line(who: string | null, text: string): boolean;
  /** Whether someone is in the room the captain is in. */
  here(who: string): boolean;
  /** Nobody speaks: the captain looks at all of them. */
  look(): void;
  /** To the decision screen, or back from it: call `then` once it shows. */
  screen(decision: boolean, then: () => void): void;
  /** Time passes while a line shows on a dark screen: call `then` once it is dark. */
  cut(then: () => void): void;
  /** The scene is over, for now or for good; the captain walks again. */
  close(): void;
  /** An event is over and its outcome card closed: a good moment to save. */
  finished(): void;
}

/** What things and people are called. */
export interface EventNames {
  /** The ship, as the crew say it. */
  readonly ship: string;
  /** The captain, as things stand. */
  captain(): CaptainWords;
  /** One of the captain's traits, by its id. */
  trait(id: string): string;
}

export class EventPlayer {
  readonly director: EventDirector;
  private key = 0;
  /** Something is being set up: the next line waits for it. */
  private busy = false;
  /** What the captain has been told of what people think, so that they needn't ask twice. */
  private readonly heard = new Set<string>();

  constructor(
    events: readonly GameEvent[],
    private readonly command: Command,
    private readonly life: CrewLife,
    private readonly roster: readonly CrewMember[],
    private readonly vessels: Vessels,
    private readonly names: EventNames,
    private readonly hooks: EventHooks,
  ) {
    this.director = new EventDirector(events, command, (event) => this.host(event));
  }

  /** Each frame while playing: calls, starts and resumes events. `room` is where the captain is, `seated`
   * whether they sit in their chair. */
  update(day: number, minute: number, room: string | null, seated: boolean): void {
    for (const signal of this.director.update(day, minute, room, seated)) this.handle(signal);
  }

  /** `?event=`: calls an event now. */
  force(id: string, day: number, minute: number): boolean {
    const signal = this.director.force(id, day, minute);
    if (signal) this.handle(signal);
    return signal !== null;
  }

  /** Goes on: to the next line, if one is waiting for it, from someone's opinion back to the others, and
   * from there to the decision. */
  continue(): void {
    const { outcome, decision, choices } = eventUi.get();
    if (this.busy) return;
    if (outcome) this.closeOutcome();
    else if (decision?.phase === 'decide') return;
    else if (decision && decision.hearing !== null) {
      eventUi.set({ decision: { ...decision, hearing: null } });
      this.hooks.look();
    } else if (decision) this.decide();
    else if (!choices && this.director.active?.status === 'playing') this.pump();
  }

  /** Makes a choice on offer: a small one, a question before a decision, or an order. */
  choose(index: number): void {
    const { choices, decision } = eventUi.get();
    const narrative = this.director.active?.narrative;
    const offered = choices ?? (decision?.phase === 'decide' ? decision.orders : decision?.asks);
    const choice = offered?.find((candidate) => candidate.index === index);
    if (!narrative || !choice || choice.locked || this.busy) return;
    narrative.choose(index);
    this.append({ speaker: null, text: choice.text, captain: true });
    this.notify(narrative.takeNotices());
    const onward = () => {
      this.busy = false;
      eventUi.set({ choices: null, decision: null });
      this.pump();
    };
    if (decision?.phase !== 'decide') return onward();
    this.busy = true;
    this.hooks.screen(false, onward);
  }

  /** Asks somebody round the chair what they think of the decision to make. */
  hear(n: number): void {
    const { decision } = eventUi.get();
    const voice = decision?.voices[n];
    if (decision?.phase !== 'listen' || !voice || this.busy) return;
    if (!voice.heard) {
      this.heard.add(opinion(voice));
      this.append({ speaker: voice, text: voice.text });
    }
    const voices = decision.voices.map((one, i) => (i === n ? { ...one, heard: true } : one));
    this.hooks.line(voice.id, voice.text);
    eventUi.set({ decision: { ...decision, voices, hearing: n } });
  }

  /** On to the decision screen. */
  decide(): void {
    if (this.busy || eventUi.get().decision?.phase !== 'listen') return;
    this.turnTo('decide');
  }

  /** Back to those round the chair, to ask some more. */
  reconsider(): void {
    if (this.busy || eventUi.get().decision?.phase !== 'decide') return;
    this.turnTo('listen');
  }

  private turnTo(phase: EventDecision['phase']): void {
    this.busy = true;
    this.hooks.screen(phase === 'decide', () => {
      this.busy = false;
      const { decision } = eventUi.get();
      if (decision) eventUi.set({ decision: { ...decision, phase, hearing: null } });
      if (phase === 'listen') this.hooks.look();
    });
  }

  closeOutcome(): void {
    if (!eventUi.get().outcome) return;
    eventUi.set(NO_EVENT);
    this.hooks.close();
    this.hooks.finished();
  }

  /**
   * After a saved game is loaded (the director restored, the crew placed): no scene open, and the
   * captain wanted wherever the event under way has them go.
   */
  restored(): void {
    this.busy = false;
    this.heard.clear();
    eventUi.set(NO_EVENT);
    this.expect();
    for (const [who, room] of this.director.active?.summoned ?? []) this.summon(who, room);
  }

  /** Someone aboard by the id a script uses: a named character, or whoever holds a job. */
  aboard(id: string): CrewMember | null {
    const named = this.roster.find((member) => member.id === id);
    if (named) return named;
    const holders = this.roster.filter((member) => member.billet === id);
    const onDuty = holders.find((member) => this.life.person(member.id)?.activity === 'duty');
    return onDuty ?? holders[0] ?? null;
  }

  private handle(signal: EventSignal): void {
    const { event } = signal;
    if (signal.kind === 'call') {
      this.heard.clear();
      if (signal.text) this.hooks.call(signal.text);
      this.expect();
      for (const [who, room] of this.director.active?.summoned ?? []) this.summon(who, room);
      return;
    }
    this.hooks.wanted(null, false);
    eventUi.set({ ...NO_EVENT, title: event.title });
    this.busy = true;
    this.hooks.open(() => {
      this.busy = false;
      this.pump();
    });
  }

  /** Says where the captain is wanted for the event under way. */
  private expect(): void {
    const { active, fromChair } = this.director;
    this.hooks.wanted(active?.room ?? null, fromChair);
  }

  /** Has someone come for the event: before the captain's chair, where it is led from there. */
  private summon(who: string, room: string): void {
    const trigger = this.director.active?.event.trigger;
    this.hooks.summon(who, room, trigger?.chair === true && trigger.room === room);
  }

  /** Plays on until there's something to show: a line, choices, a goto or the end. */
  private pump(): void {
    const narrative = this.director.active?.narrative;
    if (!narrative) return;
    const beat: Beat = narrative.next();
    this.director.stand(narrative.situation);
    this.notify(narrative.takeNotices());
    switch (beat.kind) {
      case 'line':
        if (beat.cut) {
          this.busy = true;
          this.hooks.cut(() => {
            this.busy = false;
            this.append({ speaker: null, text: beat.text, cut: true, own: beat.own });
          });
        } else {
          const who = beat.speaker && this.aboard(beat.speaker.id);
          const here = this.hooks.line(who?.id ?? null, beat.text);
          this.append({
            speaker: beat.speaker && {
              id: who?.id ?? beat.speaker.id,
              name: beat.speaker.name,
              role: beat.speaker.role,
              away: !here,
            },
            text: beat.text,
            own: beat.own,
          });
        }
        break;
      case 'choices':
        eventUi.set({ choices: beat.choices });
        break;
      case 'decision':
        eventUi.set({ decision: this.decision(beat) });
        this.hooks.look();
        break;
      case 'goto':
        this.director.away(beat.room);
        eventUi.set(NO_EVENT);
        this.expect();
        this.hooks.close();
        break;
      case 'end': {
        const summoned = [...(this.director.active?.summoned.keys() ?? [])];
        this.hooks.look();
        const changes = this.director.finish();
        for (const who of summoned) this.hooks.dismiss(who);
        eventUi.set({ choices: null, outcome: this.summarise(changes) });
        break;
      }
    }
  }

  /** A decision as the interface shows it: at first those who have something to say about it. */
  private decision({
    question,
    brief,
    advice,
    choices,
  }: Extract<Beat, { kind: 'decision' }>): EventDecision {
    const voices = advice.map(({ speaker, text }) => {
      const id = this.aboard(speaker.id)?.id ?? speaker.id;
      const { name, role } = speaker;
      const voice = { id, name, role, text, away: !this.hooks.here(id) };
      return { ...voice, heard: this.heard.has(opinion(voice)) };
    });
    return {
      phase: 'listen',
      question,
      brief,
      voices,
      hearing: null,
      asks: choices.filter((choice) => choice.ask),
      orders: choices
        .filter((choice) => !choice.ask)
        .map((choice) => ({
          ...choice,
          backers: choice.backers
            .map((id) => advice.findIndex(({ speaker }) => speaker.id === id))
            .filter((n) => n >= 0),
        })),
      outside: this.outside(),
    };
  }

  /** What the sensors show on the decision screen, for those who can't see it. */
  private outside(): string {
    const { ours, contacts, lines } = this.director.outside?.situation ?? {
      ...{ ours: 'Nobody else is out here', contacts: [], lines: [] },
    };
    const said = contacts.map(({ ship, note }) => {
      const { name } = this.vessels.others.find(({ id }) => id === ship)!;
      return `${name}: ${note}`;
    });
    return `${[`${this.names.ship}: ${ours}`, ...said, ...lines.map(({ text }) => text)].join('. ')}.`;
  }

  private append(line: Omit<EventLine, 'key'>): void {
    eventUi.set({ lines: [...eventUi.get().lines, { ...line, key: ++this.key }] });
  }

  private notify(notices: readonly Notice[]): void {
    if (notices.length === 0) return;
    const added: EventNotice[] = notices.map((notice) => ({ ...notice, key: ++this.key }));
    eventUi.set({ notices: [...eventUi.get().notices, ...added] });
    const keys = new Set(added.map((notice) => notice.key));
    setTimeout(() => {
      eventUi.set({ notices: eventUi.get().notices.filter((notice) => !keys.has(notice.key)) });
    }, NOTICE_MS);
  }

  /** What an event changed, meter by meter, for the outcome card. */
  private summarise(changes: readonly Change[]): OutcomeLine[] {
    const totals = new Map<Target, { amount: number; trait: string | null }>();
    for (const { target, amount, trait } of changes) {
      const so = totals.get(target);
      totals.set(target, { amount: (so?.amount ?? 0) + amount, trait: trait ?? so?.trait ?? null });
    }
    const lines: OutcomeLine[] = [];
    for (const [target, { amount, trait }] of totals)
      if (amount !== 0)
        lines.push({
          key: ++this.key,
          ...changeOf(this.command, target, amount, (id) => this.nameOf(id)),
          own: trait && this.names.trait(trait),
        });
    return lines;
  }

  private nameOf(id: string): string {
    const member = this.aboard(id);
    return member ? callSign(member) : id;
  }

  /** What a script needs from the game, for one event. */
  private host(event: GameEvent): NarrativeHost {
    return {
      command: this.command,
      cause: event.title,
      ship: this.names.ship,
      captain: this.names.captain(),
      trait: (id) => this.names.trait(id),
      speaker: (id) => this.speaker(id, event),
      summon: (who, room) => this.summon(who, room),
      leave: (who) => this.hooks.dismiss(who),
    };
  }

  /** A named character, whoever holds a job (on duty if possible), or one of the event's cast. */
  private speaker(id: string, event: GameEvent): Speaker | null {
    const member = this.aboard(id);
    if (member) return { id, name: callSign(member), role: member.title };
    const guest = event.cast[id];
    return guest ? { id, name: guest.name, role: guest.role } : null;
  }
}

/** One opinion, to know it again when the story comes round to the same decision. */
const opinion = ({ id, text }: { readonly id: string; readonly text: string }): string =>
  `${id}: ${text}`;

/** "₡8,000", "52 %", "Steady": where a meter or a relation stands. */
export function standing(command: Command, target: Target): string {
  const value = command.value(target);
  if (target === 'budget') return `₡${value.toLocaleString('en-GB')}`;
  if (target === 'readiness' || target === 'fatigue') return `${value} %`;
  const tier = command.tier(target) ?? '';
  return tier.charAt(0).toUpperCase() + tier.slice(1);
}

const LABELS: Readonly<Record<string, string>> = {
  budget: 'Budget',
  readiness: 'Readiness',
  fatigue: 'Fatigue',
  crew: 'Crew morale',
  highCommand: 'High Command',
};

/** One change as the outcome card and the log put it: exact for money and readiness only. */
export function changeOf(
  command: Command,
  target: Target,
  amount: number,
  nameOf: (id: string) => string,
): Omit<OutcomeLine, 'key' | 'own'> {
  const sign = amount > 0 ? '+' : '−';
  const much = Math.abs(amount);
  return {
    label: LABELS[target] ?? nameOf(target.slice(4)),
    change:
      target === 'budget'
        ? `${sign}₡${much.toLocaleString('en-GB')}`
        : target === 'readiness'
          ? `${sign}${much} %`
          : amount > 0
            ? '▲'
            : '▼',
    now: standing(command, target),
    tone: (target === 'fatigue' ? -amount : amount) > 0 ? 'up' : 'down',
  };
}
