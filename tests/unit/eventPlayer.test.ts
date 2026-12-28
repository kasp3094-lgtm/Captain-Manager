/**
 * Leading a scene from the captain's chair: hearing people out, going back and forth between them and the
 * decision screen, giving an order. The real event player with the real first mission; the game's part (the
 * camera, the dark between two pictures) is only written down.
 */
import { beforeEach, describe, expect, it } from 'vitest';
import { balance, crew, events, ship, vessels } from '../../src/content/gameContent';
import type { CrewLife } from '../../src/crew/life';
import { EventPlayer } from '../../src/play/eventPlayer';
import { Command } from '../../src/sim/command';
import { buildRoster } from '../../src/sim/crew';
import { eventUi, type EventDecision } from '../../src/ui/state';
import { captainFrom, traitName } from './support/captain';

const event = events.find(({ trigger }) => trigger.chair)!;
const roster = buildRoster(crew, ship).members;
const [day, minute] = [event.trigger.day ?? 0, 600];

/** An event under way, the captain in their chair, up to the first decision. */
function begin() {
  const log: string[] = [];
  /** What the picture has to be dark for, until it is. */
  let later: (() => void) | null = null;
  const player = new EventPlayer(
    events,
    new Command(
      balance.command,
      crew.characters.characters.map(({ id }) => id),
    ),
    // Nobody is anywhere: the player only wonders who is on duty.
    { person: () => undefined } as unknown as CrewLife,
    roster,
    vessels,
    { ship: 'Kestrel', captain: () => captainFrom(null).words, trait: traitName },
    {
      call: (text) => log.push(`call: ${text}`),
      wanted: (room, chair) => log.push(`wanted: ${room}${chair ? ', chair' : ''}`),
      summon: (who, room, chair) => log.push(`summon: ${who}, ${room}${chair ? ', chair' : ''}`),
      dismiss: (who) => log.push(`dismiss: ${who}`),
      open: (play) => play(),
      line: (who) => event.summon.includes(who ?? ''),
      here: (who) => event.summon.includes(who),
      look: () => log.push('look'),
      screen: (decision, then) => {
        log.push(decision ? 'to the screen' : 'to the chair');
        later = then;
      },
      cut: (then) => then(),
      close: () => log.push('close'),
      finished: () => log.push('finished'),
    },
  );
  const arrive = () => {
    const then = later;
    later = null;
    then!();
  };
  expect(player.force(event.id, day, minute)).toBe(true);
  player.update(day, minute, event.trigger.room, true);
  for (let i = 0; i < 60 && !eventUi.get().decision; i++) player.continue();
  return { player, log, arrive };
}

const decision = (): EventDecision => eventUi.get().decision!;
const said = () => eventUi.get().lines.map(({ text }) => text);

describe('a decision from the captain’s chair', () => {
  let game: ReturnType<typeof begin>;
  beforeEach(() => {
    game = begin();
  });

  it('wants the captain in their chair, and those called before it', () => {
    const { room } = event.trigger;
    expect(game.log).toContain(`wanted: ${room}, chair`);
    for (const who of event.summon) expect(game.log).toContain(`summon: ${who}, ${room}, chair`);
  });

  it('first asks whom the captain wants to hear', () => {
    const { phase, brief, voices, asks, orders, hearing } = decision();
    expect(phase).toBe('listen');
    expect(hearing).toBeNull();
    expect(brief.length).toBeGreaterThan(1);
    expect(voices.every((voice) => !voice.heard)).toBe(true);
    // Those in the room in person, the others over the intercom.
    for (const { id, away } of voices) expect(away).toBe(!event.summon.includes(id));
    expect(asks.length).toBeGreaterThan(0);
    expect(orders.length).toBeGreaterThan(1);
    expect(orders.some(({ backers }) => backers.length > 0)).toBe(true);
  });

  it('lets them hear someone, and then someone else', () => {
    const { player, log } = game;
    player.hear(1);
    expect(decision()).toMatchObject({ phase: 'listen', hearing: 1 });
    expect(
      decision()
        .voices.map(({ heard }) => heard)
        .slice(0, 3),
    ).toEqual([false, true, false]);
    expect(said().at(-1)).toBe(decision().voices[1]!.text);
    player.continue();
    expect(decision().hearing).toBeNull();
    expect(log.at(-1)).toBe('look');
    // Hearing them again doesn't write it down twice.
    const lines = said().length;
    player.hear(1);
    expect(said()).toHaveLength(lines);
    player.hear(0);
    expect(decision().hearing).toBe(0);
    expect(said()).toHaveLength(lines + 1);
    player.hear(99);
    expect(decision().hearing).toBe(0);
  });

  it('goes to the decision screen and back, and forgets nothing on the way', () => {
    const { player, log, arrive } = game;
    player.hear(0);
    player.continue();
    player.continue(); // Space, with nobody speaking: on to the decision
    expect(log.at(-1)).toBe('to the screen');
    expect(decision().phase).toBe('listen');
    // Nothing else happens before the picture is there.
    player.hear(2);
    player.decide();
    player.continue();
    expect(decision().voices[2]!.heard).toBe(false);
    expect(log.filter((what) => what === 'to the screen')).toHaveLength(1);
    arrive();
    expect(decision().phase).toBe('decide');

    // There nobody is asked any more, and Space gives no order.
    player.hear(2);
    player.continue();
    expect(decision()).toMatchObject({ phase: 'decide', hearing: null });
    expect(decision().voices[2]!.heard).toBe(false);

    player.reconsider();
    expect(log.at(-1)).toBe('to the chair');
    arrive();
    expect(decision().phase).toBe('listen');
    expect(
      decision()
        .voices.map(({ heard }) => heard)
        .slice(0, 4),
    ).toEqual([true, false, false, false]);
  });

  it('asks something else, and comes back with what was heard', () => {
    const { player } = game;
    const [ask] = decision().asks;
    player.hear(3);
    player.continue();
    player.choose(ask!.index);
    expect(eventUi.get().decision).toBeNull();
    for (let i = 0; i < 20 && !eventUi.get().decision; i++) player.continue();
    expect(decision().voices[3]!.heard).toBe(true);
    expect(decision().voices[0]!.heard).toBe(false);
    expect(decision().asks.map(({ text }) => text)).not.toContain(ask!.text);
  });

  it('takes orders on the screen only, and goes on in the chair', () => {
    const { player, log, arrive } = game;
    const [order] = decision().orders;
    player.choose(order!.index);
    expect(eventUi.get().decision).not.toBeNull();
    player.decide();
    arrive();
    player.choose(order!.index);
    expect(log.at(-1)).toBe('to the chair');
    // Given is given: nothing can be asked or ordered while the picture changes.
    const lines = said().length;
    player.choose(decision().orders[1]!.index);
    player.reconsider();
    expect(said()).toHaveLength(lines);
    arrive();
    expect(eventUi.get().decision).toBeNull();
    expect(said()).toHaveLength(lines + 1);
    expect(said()).toContain(order!.text);
  });

  it('says in words what the sensors show', () => {
    const { ours, contacts, lines } = event.situations[event.trigger.situation!]!;
    const { outside } = decision();
    expect(outside).toContain(`Kestrel: ${ours}.`);
    for (const { ship, note } of contacts) {
      const { name } = vessels.others.find(({ id }) => id === ship)!;
      expect(outside).toContain(`${name}: ${note}.`);
    }
    for (const { text } of lines) expect(outside).toContain(text);
  });

  it('starts from nothing when another game is loaded', () => {
    const { player } = game;
    player.hear(0);
    player.restored();
    expect(eventUi.get()).toMatchObject({
      decision: null,
      choices: null,
      lines: [],
      outcome: null,
    });
  });
});
