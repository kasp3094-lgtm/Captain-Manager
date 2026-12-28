import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { parse } from 'yaml';
import { minutes } from '../../src/content/crew';
import { EventSchema } from '../../src/content/events';
import { balance, crew, ship, vessels } from '../../src/content/gameContent';
import { compileInk } from '../../src/content/ink';
import { Command, type Change } from '../../src/sim/command';
import { buildRoster, callSign } from '../../src/sim/crew';
import { EventDirector, checkEventScript, type GameEvent } from '../../src/sim/events';
import {
  Narrative,
  type Beat,
  type ChoiceView,
  type NarrativeHost,
  type Speaker,
} from '../../src/sim/narrative';
import { backgrounds, captainFrom, traitName, traits } from './support/captain';

const roster = buildRoster(crew, ship);
const folder = new URL('../../content/events/leg1/', import.meta.url);
const record = parse(
  readFileSync(fileURLToPath(new URL('stranded-trader.yaml', folder)), 'utf8'),
) as Record<string, unknown>;
const data = EventSchema.parse(record);
const source = readFileSync(fileURLToPath(new URL(data.script, folder)), 'utf8');
const compiled = compileInk(source, 'stranded-trader.ink');
const event: GameEvent = {
  ...data,
  story: compiled.json,
  file: 'events/leg1/stranded-trader.yaml',
};
const characters = crew.characters.characters.map((character) => character.id);

/** What a script needs, with speakers looked up in the real roster. */
function host(command: Command, summons: string[] = []): NarrativeHost {
  return {
    command,
    cause: event.title,
    ship: 'Kestrel',
    captain: captainFrom(null).words,
    trait: traitName,
    speaker(id): Speaker | null {
      const member =
        roster.members.find((m) => m.id === id) ?? roster.members.find((m) => m.billet === id);
      if (member) return { id, name: callSign(member), role: member.title };
      const guest = event.cast[id];
      return guest ? { id, name: guest.name, role: guest.role } : null;
    },
    summon: (who, room) => summons.push(`${who}@${room}`),
    leave: () => {},
  };
}

type Decision = Extract<Beat, { kind: 'decision' }>;
interface Played {
  readonly lines: { speaker: string | null; text: string; own: string | null }[];
  readonly gotos: string[];
  readonly flags: ReadonlySet<string>;
  readonly log: readonly Change[];
  readonly summons: string[];
  readonly notices: string[];
  readonly decisions: Decision[];
  /** Every situation outside, in turn. */
  readonly outside: string[];
  /** Choices offered at the first point the path didn't choose at yet; null if the story ended. */
  readonly next: readonly ChoiceView[] | null;
}

/** Plays the script making `picks` in order, until it ends or needs another pick; as a captain with this
 * background, if any. */
function play(
  picks: readonly number[],
  prepare: (command: Command) => void = () => {},
  background: string | null = null,
): Played {
  const command = new Command(balance.command, characters, captainFrom(background).nature);
  prepare(command);
  const summons: string[] = [];
  const narrative = new Narrative(event.story, host(command, summons));
  const lines: Played['lines'] = [];
  const gotos: string[] = [];
  const notices: string[] = [];
  const decisions: Decision[] = [];
  const outside: string[] = [];
  let made = 0;
  for (let guard = 0; guard < 500; guard++) {
    const beat = narrative.next();
    if (narrative.situation && narrative.situation !== outside.at(-1))
      outside.push(narrative.situation);
    notices.push(...narrative.takeNotices().map((notice) => notice.text));
    const result = { lines, gotos, summons, notices, decisions, outside };
    if (beat.kind === 'line') {
      const { speaker, text, own } = beat;
      lines.push({ speaker: speaker?.name ?? null, text, own });
    } else if (beat.kind === 'goto') gotos.push(beat.room);
    else if (beat.kind === 'end')
      return { ...result, flags: command.flags, log: command.log, next: null };
    else {
      if (beat.kind === 'decision') decisions.push(beat);
      if (made === picks.length)
        return { ...result, flags: command.flags, log: command.log, next: beat.choices };
      narrative.choose(picks[made++]!);
      notices.push(...narrative.takeNotices().map((notice) => notice.text));
    }
  }
  throw new Error(`No end after picks ${picks.join(',')}`);
}

/** Every way through the script. Before a decision everything that can be asked is asked, or nothing. */
function everyPath(asking: boolean, background: string | null = null): Played[] {
  const finished: Played[] = [];
  const open: number[][] = [[]];
  while (open.length > 0) {
    const picks = open.pop()!;
    const played = play(picks, undefined, background);
    if (!played.next) finished.push(played);
    else {
      const free = played.next.filter((choice) => !choice.locked);
      const ask = free.find((choice) => choice.ask);
      const next = asking && ask ? [ask] : free.filter((choice) => !choice.ask);
      for (const choice of next) open.push([...picks, choice.index]);
    }
    if (finished.length + open.length > 600) throw new Error('Too many paths');
  }
  return finished;
}

/** Plays on by the words of the choices. */
function pick(
  words: readonly string[],
  prepare?: (command: Command) => void,
  background?: string,
): Played {
  const picks: number[] = [];
  for (const word of words) {
    const { next } = play(picks, prepare, background);
    const choice = next?.find((one) => one.text.includes(word));
    if (!choice) throw new Error(`No "${word}" in: ${next?.map((one) => one.text).join(' | ')}`);
    picks.push(choice.index);
  }
  return play(picks, prepare, background);
}

describe('the stranded-trader mission', () => {
  it('compiles cleanly', () => {
    expect(compiled.errors).toEqual([]);
    expect(compiled.warnings).toEqual([]);
  });

  const paths = everyPath(true);

  it('ends on every path, with everyone who speaks known', () => {
    expect(paths.length).toBeGreaterThan(50);
    for (const { lines } of paths) {
      expect(lines.length).toBeGreaterThan(8);
      for (const line of lines) expect(line.text).not.toMatch(/[{}]/);
    }
  });

  it('ends on every path when the captain asks nothing, too', () => {
    expect(everyPath(false).length).toBe(paths.length);
  });

  it('opens with the captain in their chair and the distress call, to be answered in four ways', () => {
    const start = play([]);
    expect(start.lines[0]!.text).toBe('The captain has the conn.');
    expect(start.lines.some((line) => line.speaker === 'Captain Ilse Varga')).toBe(true);
    const [decision] = start.decisions;
    expect(decision!.question).toBe('Do we answer the call?');
    expect(decision!.choices.filter((choice) => !choice.ask)).toHaveLength(4);
    expect(decision!.choices.filter((choice) => choice.ask)).toHaveLength(1);
  });

  it('comes back to the decision after a question, which can be asked once', () => {
    const asked = pick(['Play me the call again']);
    expect(asked.lines.at(-1)!.text).toMatch(/heat pump/);
    expect(asked.decisions).toHaveLength(2);
    expect(asked.decisions[1]!.question).toBe(asked.decisions[0]!.question);
    expect(asked.decisions[1]!.brief).toEqual(asked.decisions[0]!.brief);
    expect(asked.next!.every((choice) => !choice.ask)).toBe(true);
  });

  it('sums up every decision, with people for and against', () => {
    const told = paths.flatMap((path) => path.decisions);
    // Whatever has happened before, the situation fits on the screen.
    for (const { question, brief } of told) expect(brief.length, question).toBeLessThanOrEqual(5);
    const all = new Map(told.map((one) => [one.question, one]));
    expect(all.size).toBe(5);
    for (const { question, brief, advice, choices } of all.values()) {
      expect(brief.length, question).toBeGreaterThanOrEqual(3);
      expect(advice.length, question).toBeGreaterThanOrEqual(4);
      const voices = advice.map(({ speaker }) => speaker.id);
      expect(new Set(voices).size, question).toBe(voices.length);
      const orders = choices.filter((choice) => !choice.ask);
      expect(orders.length, question).toBeGreaterThanOrEqual(2);
      for (const { text, backers } of orders)
        for (const who of backers) expect(voices, text).toContain(who);
      // Nobody agrees with everybody: no order has all of them behind it.
      for (const { backers } of orders) expect(backers.length).toBeLessThan(voices.length);
    }
  });

  it('shows a locked choice greyed with its reason, and keeps it shut', () => {
    const contact = pick(['Best speed']);
    const locked = contact.next!.find((choice) => choice.locked);
    expect(locked?.locked).toMatch(/^Requires: Lt\. \w+ — Trusted$/);
    const speed = play([]).next!.find((choice) => choice.text.includes('Best speed'))!;
    expect(() => play([speed.index, locked!.index])).toThrow(/locked/);
  });

  it('opens it for a captain whose chief engineer trusts them', () => {
    const trusted = (command: Command) => void command.apply('rel.holm', 60, 'before');
    const talked = pick(['Best speed', 'Chief Engineer talk'], trusted);
    expect(talked.flags).toContain('wren_lie_caught');
    expect(talked.lines.some((line) => line.text.includes("There isn't a big one"))).toBe(true);
  });

  it('has the boarding party seen off from the chair, or in the hangar', () => {
    const called = paths.filter((path) => path.summons.includes('mensah@hangar'));
    const there = called.filter((path) => path.gotos.length > 0);
    expect(there.length).toBeGreaterThan(10);
    expect(called.length).toBe(there.length * 2);
    // Down to the hangar and back to the chair, or not away from it at all.
    for (const { gotos } of there) expect(gotos).toEqual(['hangar', 'bridge']);
    const [far, near] = ['Put the Lieutenant', 'see them off'].map((how) =>
      pick(['Best speed', 'marine escort', how, 'By the book']),
    );
    for (const { decisions } of [far!, near!])
      expect(decisions.at(-1)!.question).toBe('What happens to the Sable Wren?');
    expect(near!.log.some((change) => change.target === 'rel.mensah')).toBe(true);
  });

  it('trades meters off on every ending, and says who noticed', () => {
    for (const { log, notices, lines } of paths) {
      const how = lines.at(-1)!.text;
      const moved = new Set(log.filter(({ amount }) => amount !== 0).map(({ target }) => target));
      expect(moved.size, how).toBeGreaterThanOrEqual(2);
      const ups = log.some((change) => change.amount > 0);
      const downs = log.some((change) => change.amount < 0);
      expect(ups && downs, `no free wins: ${how}`).toBe(true);
      for (const notice of notices) expect(notice).not.toMatch(/rel\.|undefined/);
    }
  });

  it('remembers what happened, for later events', () => {
    const outcomes = new Set(paths.flatMap((path) => [...path.flags]));
    for (const flag of [
      'wren_seized',
      'wren_let_go',
      'wren_fined_quietly',
      'wren_ignored',
      'wren_helped',
      'wren_named_halvard',
    ]) {
      expect(outcomes, flag).toContain(flag);
    }
  });

  it('says how things stand outside at every decision', () => {
    for (const { outside } of paths) expect(outside[0]).toBe('adrift');
    const at = (words: string[]) => pick(words).outside.at(-1);
    expect(at([])).toBe('adrift');
    expect(at(['Best speed'])).toBe('in-range');
    expect(at(['Battle stations'])).toBe('runner-bolts');
    expect(at(['Go in quiet'])).toBe('tether');
    expect(at(['Best speed', 'marine escort', 'Put the', 'By the book'])).toBe('boarded');
  });
});

describe('the stranded-trader mission for a captain with a past', () => {
  const mine = new Map(backgrounds.map(({ id }) => [id, everyPath(true, id)]));
  const traitsOf = (id: string) => backgrounds.find((one) => one.id === id)!.traits;
  /** What somebody else would never see: lines, points and orders that carry a trait's name. */
  const ownIn = (paths: readonly Played[]) => ({
    lines: paths.flatMap(({ lines }) => lines.map(({ own }) => own)).filter((own) => own),
    points: paths
      .flatMap(({ decisions }) => decisions.flatMap(({ brief }) => brief.map(({ own }) => own)))
      .filter((own) => own),
    orders: paths
      .flatMap(({ decisions }) => decisions.flatMap(({ choices }) => choices))
      .filter(({ own }) => own),
  });

  it('ends on every path, with its own points and orders for each of them', () => {
    for (const [id, paths] of mine) {
      for (const { lines, log } of paths) {
        for (const line of lines) expect(line.text, id).not.toMatch(/[{}]/);
        expect(
          log.some(({ amount }) => amount !== 0),
          id,
        ).toBe(true);
      }
      const { points, orders } = ownIn(paths);
      expect(new Set(points).size, id).toBeGreaterThanOrEqual(1);
      expect(new Set(orders.map(({ text }) => text)).size, id).toBeGreaterThanOrEqual(1);
      const names = new Set(traitsOf(id).map(traitName));
      for (const own of [...points, ...orders.map((one) => one.own)])
        expect(names, id).toContain(own);
    }
  });

  it('shows nobody what isn’t theirs', () => {
    const { lines, points, orders } = ownIn(everyPath(true));
    expect([...lines, ...points, ...orders]).toEqual([]);
  });

  it('fits on the screen whatever has happened', () => {
    for (const [id, paths] of mine)
      for (const { question, brief, choices } of paths.flatMap((path) => path.decisions)) {
        expect(brief.length, `${id}: ${question}`).toBeLessThanOrEqual(6);
        const orders = choices.filter((choice) => !choice.ask);
        expect(orders.length, `${id}: ${question}`).toBeLessThanOrEqual(5);
      }
  });

  it('has something of every trait that does anything in missions', () => {
    const seen = new Set(
      [...mine.values()].flatMap((paths) => {
        const { lines, points, orders } = ownIn(paths);
        return [...lines, ...points, ...orders.map(({ own }) => own)];
      }),
    );
    for (const { id, name, missions } of traits) if (missions) expect(seen, id).toContain(name);
  });

  it('lets each of them do what the others can’t', () => {
    const as = (background: string, ...words: string[]) => pick(words, undefined, background);
    const talk = as('reach-born', 'Best speed', 'one Tamsin voice');
    expect(talk.flags).toContain('varga_told_us');
    const { family } = captainFrom(null).words;
    expect(talk.lines.some(({ text }) => text.includes(`You're a ${family}.`))).toBe(true);
    const shot = as('gun-line', 'Battle stations', 'One slug');
    expect(shot.outside.at(-1)).toBe('runner-stopped');
    expect(shot.flags).toContain('runner_caught');
    const lie = as('intelligence', 'Go in quiet', 'how the leak is');
    expect(lie.flags).toContain('varga_lied');
    const led = as('cutter-service', 'Best speed', 'marine escort', 'Lead them', 'By the book');
    expect(led.gotos).toEqual(['hangar', 'bridge']);
    expect(led.lines.some(({ text }) => text.startsWith('Eight minutes in the dark'))).toBe(true);
    const verdict = ['Best speed', 'marine escort', 'Put the', 'By the book'];
    const mended = as('lower-deck', ...verdict, 'your own hands');
    expect(mended.flags).toContain('wren_let_go');
    expect(mended.next).toBeNull();
    expect(as('cutter-service', ...verdict, 'The boy goes').flags).toContain('boy_aboard');
    expect(as('navy-family', ...verdict, 'write to the Admiralty').flags).toContain(
      'admiralty_knows',
    );
  });

  it('charges a captain who knows the Reach less, and says so', () => {
    const cost = (background?: string) =>
      pick(['Best speed'], undefined, background).next!.find((choice) => choice.cost)!.cost;
    expect(cost()).toBe('₡300');
    expect(cost('reach-born')).toBe('₡225');
  });

  it('opens the engineer’s own way to a captain from an engine room', () => {
    const offered = pick(['Best speed'], undefined, 'lower-deck').next!;
    expect(offered.find(({ text }) => text.includes('Chief Engineer talk'))!.locked).toBeNull();
  });
});

/** A story of a few lines, as a script would be compiled; told to a captain with this background. */
function tell(ink: string, background: string | null = null): Narrative {
  const { json, errors } = compileInk(ink, 'test.ink');
  expect(errors).toEqual([]);
  const { nature, words } = captainFrom(background);
  const command = new Command(balance.command, characters, nature);
  return new Narrative(json, { ...host(command), captain: words });
}

describe('a decision', () => {
  const story = (rest: string) =>
    tell(`A line. #speaker:okafor
First point. #brief
Second point. #brief
I am for it. #advice #speaker:holm
Yes or no? #decide
${rest}`);

  it('comes as one beat: what it is about, who thinks what, and what can be done', () => {
    const narrative = story(`* [Ask. #ask]
* [Yes. #for:holm, sethi #cost:budget:300]
* [No.]
- -> END`);
    expect(narrative.next()).toMatchObject({ kind: 'line', text: 'A line.' });
    const beat = narrative.next();
    expect(beat).toMatchObject({
      kind: 'decision',
      question: 'Yes or no?',
      brief: [
        { text: 'First point.', own: null },
        { text: 'Second point.', own: null },
      ],
      advice: [{ speaker: { id: 'holm' }, text: 'I am for it.' }],
      choices: [
        { text: 'Ask.', ask: true, backers: [] },
        { text: 'Yes.', ask: false, backers: ['holm', 'sethi'], cost: '₡300' },
        { text: 'No.', ask: false, backers: [] },
      ],
    });
    narrative.choose(1);
    expect(narrative.next()).toEqual({ kind: 'end' });
  });

  it('is an error when there is nothing to decide, or no question', () => {
    const nothing = story('-> END');
    nothing.next();
    expect(() => nothing.next()).toThrow(/Nothing to decide after "Yes or no\?"/);
    const asking = story(`* [Only this. #ask]
- -> END`);
    asking.next();
    expect(() => asking.next()).toThrow(/Nothing to decide/);
    const loose = tell(`A point. #brief
* [Yes.]
- -> END`);
    expect(() => loose.next()).toThrow(/No #decide after "A point\."/);
    const gone = tell(`A point. #brief
Go. #goto:hangar
-> END`);
    expect(gone.next()).toMatchObject({ kind: 'line', text: 'Go.' });
    expect(() => gone.next()).toThrow(/No #decide/);
    const nobody = tell(`I think so. #advice
-> END`);
    expect(() => nobody.next()).toThrow(/needs a #speaker/);
  });

  it('shows a captain with a trait what goes with it, under its name', () => {
    const script = `Hello. #speaker:okafor
You have seen this before. #trait:battle-tested
{ trait("gun-line"): Aye, {sir()}. | Yes, {captain("rank")} {captain("family")}. }
A point. #brief
A point of your own. #brief #trait:battle-tested
Now what? #decide
* [Go.]
* [Fire. #trait:battle-tested]
- -> END`;
    const own = traitName('battle-tested');
    const gun = tell(script, 'gun-line');
    expect(gun.next()).toMatchObject({ text: 'Hello.', own: null });
    expect(gun.next()).toMatchObject({ text: 'You have seen this before.', own, speaker: null });
    expect(gun.next()).toMatchObject({ text: 'Aye, Captain.' });
    expect(gun.next()).toMatchObject({
      brief: [{ own: null }, { text: 'A point of your own.', own }],
      choices: [
        { text: 'Go.', own: null },
        { text: 'Fire.', own },
      ],
    });
    const anybody = tell(script);
    expect(anybody.next()).toMatchObject({ text: 'Hello.' });
    expect(anybody.next()).toMatchObject({ text: 'Yes, Commander Marlowe.' });
    expect(anybody.next()).toMatchObject({
      brief: [{ text: 'A point.', own: null }],
      choices: [{ text: 'Go.' }],
    });
  });

  it('leaves small choices in the middle of a conversation as they are', () => {
    const narrative = tell(`How? #speaker:mensah
* [This way.]
* [That way.]
- -> END`);
    narrative.next();
    expect(narrative.next()).toMatchObject({ kind: 'choices', choices: [{}, {}] });
  });
});

describe('the event director', () => {
  const setup = () => {
    const command = new Command(balance.command, characters);
    return { command, director: new EventDirector([event], command, () => host(command)) };
  };
  const at = (time: string, room: string, seated = false) =>
    [0, minutes(time), room, seated] as const;

  it('calls the captain to the bridge at 0810, and starts when they sit in their chair', () => {
    const { director } = setup();
    expect(director.update(...at('08:00', 'bridge', true))).toEqual([]);
    const call = director.update(...at('08:10', 'captains-quarters'));
    expect(call).toEqual([{ kind: 'call', event, text: 'Captain to the bridge.' }]);
    expect(director.active?.status).toBe('called');
    expect(director.fromChair).toBe(true);
    expect(director.update(...at('08:11', 'passage-1'))).toEqual([]);
    expect(director.update(...at('08:12', 'bridge'))).toEqual([]);
    expect(director.update(...at('08:12', 'bridge', true))).toEqual([{ kind: 'start', event }]);
    expect(director.active?.narrative).not.toBeNull();
  });

  it('goes on elsewhere on foot, and back in the chair', () => {
    const { director } = setup();
    director.update(...at('08:10', 'bridge', true));
    director.away('hangar');
    expect(director.fromChair).toBe(false);
    expect(director.update(...at('08:20', 'bridge', true))).toEqual([]);
    expect(director.update(...at('08:25', 'hangar'))).toEqual([{ kind: 'resume', event }]);
    director.away('bridge');
    expect(director.fromChair).toBe(true);
    expect(director.update(...at('08:30', 'bridge'))).toEqual([]);
    expect(director.update(...at('08:31', 'bridge', true))).toEqual([{ kind: 'resume', event }]);
    director.finish();
    expect(director.active).toBeNull();
    expect(director.fromChair).toBe(false);
    expect(director.update(...at('09:00', 'bridge', true))).toEqual([]);
    expect(director.finished.has(event.id)).toBe(true);
  });

  it('starts an event that isn’t led from the chair as soon as the captain is in its room', () => {
    const command = new Command(balance.command, characters);
    const afoot = { ...event, trigger: { ...event.trigger, chair: false } };
    const director = new EventDirector([afoot], command, () => host(command));
    expect(director.update(...at('08:10', 'bridge'))).toMatchObject([
      { kind: 'call' },
      { kind: 'start' },
    ]);
  });

  it('starts an event on demand (?event=), and not on another day', () => {
    const { director } = setup();
    expect(director.update(1, minutes('09:00'), 'bridge')).toEqual([]);
    expect(director.force('stranded-trader', 1, 540)).toMatchObject({ kind: 'call' });
    expect(director.force('stranded-trader', 1, 540)).toBeNull();
    expect(director.force('no-such-event', 1, 540)).toBeNull();
    expect(director.standing!.since).toBe(1440 + 540);
  });

  it('knows how things stand outside, since when, and still does when the event is over', () => {
    const { director } = setup();
    expect(director.outside).toBeNull();
    director.stand('in-range'); // of no event: nothing
    expect(director.standing).toBeNull();
    director.update(...at('08:10', 'passage-1'));
    expect(director.outside).toEqual({ situation: event.situations['adrift'], since: 490 });
    director.update(...at('08:30', 'passage-1'));
    director.stand('adrift'); // as before
    director.stand(null);
    expect(director.standing!.since).toBe(490);
    director.stand('in-range');
    expect(director.outside).toEqual({ situation: event.situations['in-range'], since: 510 });
    director.finish();
    expect(director.standing).toMatchObject({ situation: 'in-range', since: 510 });

    const after = setup().director;
    after.restore(director.snapshot());
    expect(after.outside).toEqual(director.outside);
    // The next version of the event may not have it any more.
    after.restore({
      ...director.snapshot(),
      standing: { event: event.id, situation: 'gone', since: 0 },
    });
    expect(after.outside).toBeNull();
    expect(after.standing).toBeNull();
  });
});

describe('checking an event', () => {
  const setting = { ship, crew, vessels, chairs: new Set(['bridge']) };
  /** What is wrong with the mission, changed like this. */
  const check = (changes: object, script = source) =>
    checkEventScript(EventSchema.parse({ ...record, ...changes }), 'test.yaml', script, setting);
  const trigger = record['trigger'] as object;
  const situations = record['situations'] as Record<string, object>;

  it('finds nothing wrong with the mission', () => {
    expect(check({})).toEqual([]);
  });

  it('wants a chair to lead it from', () => {
    expect(check({ trigger: { ...trigger, room: 'galley' } })).toEqual([
      'test.yaml: trigger.chair: there is no captain\'s chair in "galley"',
    ]);
  });

  it('wants every situation to exist and to be used', () => {
    const { adrift, ...others } = situations;
    const missing = check({ situations: others }).join('\n');
    expect(missing).toMatch(/trigger\.situation: there is no situation "adrift"/);
    expect(missing).toMatch(/#situation:adrift: the event's record has no such situation/);
    expect(check({ situations: { ...situations, spare: adrift } })).toEqual([
      'test.yaml: situations: spare: never used; the script sets it with #situation:spare',
    ]);
  });

  it('wants whoever the sensors hold to be known, there once, and at the end of its lines', () => {
    const one = { note: 'Here', at: [0, 10], seen: [['Length', '1 m']] };
    const wren = { ...one, ship: 'sable-wren' };
    const adrift = (changes: object) =>
      check({ situations: { ...situations, adrift: { ours: 'Here', ...changes } } });
    expect(adrift({ contacts: [wren, { ...one, ship: 'nobody' }] })).toEqual([
      'test.yaml: situations: adrift: "nobody" is not one of others in vessels.yaml',
    ]);
    expect(adrift({ contacts: [wren, wren] })).toEqual([
      'test.yaml: situations: adrift: contacts: there are two called "sable-wren"',
    ]);
    const line = (from: string, to: string) =>
      adrift({ contacts: [wren], lines: [{ from, to, text: 'Far' }] }).join('\n');
    expect(line('ours', 'sable-wren')).toBe('');
    expect(line('track', 'sable-wren')).toBe('');
    expect(line('runner', 'sable-wren')).toMatch(/adrift: lines: from "runner": write ours, track/);
    expect(line('sable-wren', 'ours')).toMatch(/adrift: lines: to "ours": it is not one of its/);
  });

  it('knows every tag, where it may stand and how long its line may be', () => {
    const wrong = (line: string) => check({}, `${source}\n${line}`).join('\n');
    expect(wrong('Hello. #speeker:okafor')).toMatch(/#speeker: there is no such tag/);
    expect(wrong('Hello. #speaker:')).toMatch(/#speaker: something is missing after it/);
    expect(wrong('Hello. #ask')).toMatch(/#ask: only on a choice/);
    expect(wrong('* [Hello. #for:nobody]')).toMatch(/#for:nobody: not a character id/);
    expect(wrong('I say so. #advice')).toMatch(/#advice: who says it\?/);
    expect(wrong(`${'Long '.repeat(40)} #brief`)).toMatch(/#brief: \d+ letters are too many/);
    expect(wrong('Hello. #trait:brave')).toMatch(/#trait:brave: not a trait/);
    expect(wrong('{trait("brave"): Hello.}')).toMatch(
      /trait\("brave"\): not a trait or a background/,
    );
    expect(wrong('Hello, {captain("shoe size")}.')).toMatch(/captain\("shoe size"\): write given/);
    // The name of the trait stands on the same line.
    const point = `${'x'.repeat(60)} #brief`;
    expect(wrong(point)).toBe('');
    expect(wrong(`${point} #trait:battle-tested`)).toMatch(
      /#brief: 60 letters are too many, 55 fit/,
    );
  });

  it('wants something in it for every captain, when it is led from the chair', () => {
    const plain = source.replace(/#trait:(battle-tested|hard-driver)/g, '#trait:first-across');
    expect(check({}, plain)).toEqual([
      `test.yaml: nothing in it for a captain from "${backgrounds[0]!.name}": use #trait: with battle-tested or hard-driver`,
    ]);
    // It is enough to ask for the background itself.
    expect(check({}, `${plain}\n{trait("gun-line"): Hello.}`)).toEqual([]);
    expect(check({ trigger: { ...trigger, chair: false } }, plain)).toEqual([]);
  });
});
