import { describe, expect, it } from 'vitest';
import { CaptainSchema, type CaptainContent } from '../../src/content/captain';
import { balance, crew, ship } from '../../src/content/gameContent';
import {
  backgroundOf,
  captainOf,
  checkCaptain,
  effectsOf,
  nameProblem,
  tidyName,
  traitsOf,
} from '../../src/sim/captain';
import { Command, NOBODY, tierAt, type Nature } from '../../src/sim/command';
import { buildRoster, callSign } from '../../src/sim/crew';
import { backgrounds, captainFrom, file, traits } from './support/captain';

const content = crew.captain;
const characters = crew.characters.characters.map(({ id }) => id);
const members = buildRoster(crew, ship).members;
const callOf = (id: string) => callSign(members.find((member) => member.id === id)!);
const commandOf = (nature: Nature = NOBODY) => new Command(balance.command, characters, nature);

describe('the name in the file', () => {
  it('loses spaces that do nothing', () => {
    expect(tidyName('  Anna   Lena ')).toBe('Anna Lena');
  });

  it('can be written in any alphabet, with hyphens and apostrophes', () => {
    for (const name of [
      'Zoë',
      'Anna-Lena',
      "O'Brien",
      'D’Angelo',
      'Øystein',
      'Мария',
      '美咲',
      'J. R.',
    ])
      expect(nameProblem(name), name).toBeNull();
  });

  it('has to be there, not too long, and made of letters', () => {
    expect(nameProblem('   ')).toBe('Fill in a name.');
    expect(nameProblem('x'.repeat(21))).toBe('20 letters at most.');
    expect(nameProblem('x'.repeat(20))).toBeNull();
    for (const name of ['R2D2', '<b>Bo</b>', "'-'", 'A\u0000B'])
      expect(nameProblem(name), name).toMatch(/^Letters, spaces/);
  });
});

describe('what the crew call the captain', () => {
  const words = (gender: string) => captainOf(content, file({ gender })).words;

  it('goes by the gender in the file', () => {
    expect(words('woman')).toMatchObject({ sir: "ma'am", they: 'she', them: 'her', their: 'her' });
    expect(words('man')).toMatchObject({ sir: 'sir', they: 'he', them: 'him', their: 'his' });
    expect(words('other')).toMatchObject({ sir: 'Captain', they: 'they', their: 'their' });
    expect(words('woman')).toMatchObject({ given: 'Ada', family: 'Test', rank: 'Commander' });
  });
});

describe('a background', () => {
  it('leaves two traits behind, and something to gain and something to pay for', () => {
    for (const background of backgrounds) {
      const own = traitsOf(content, background);
      expect(own, background.id).toHaveLength(2);
      const effects = own.flatMap((trait) => effectsOf(trait, balance.command, callOf));
      expect(
        effects.some(({ good }) => good),
        background.id,
      ).toBe(true);
      expect(
        effects.some(({ good }) => !good),
        background.id,
      ).toBe(true);
    }
  });

  it('changes how the meters start', () => {
    const plain = commandOf();
    for (const { id } of backgrounds) {
      const command = commandOf(captainFrom(id).nature);
      const moved = Object.entries(command.snapshot().values).filter(
        ([target, value]) => value !== plain.snapshot().values[target],
      );
      const { start } = captainFrom(id).nature;
      expect(moved.map(([target]) => target).sort(), id).toEqual(Object.keys(start).sort());
    }
    expect(commandOf(captainFrom('lower-deck').nature).tier('rel.holm')).toBe('trusted');
    expect(plain.tier('rel.holm')).toBe('neutral');
  });

  it('that no longer exists is none', () => {
    expect(backgroundOf(content, 'pirate')).toBeNull();
    expect(captainFrom('pirate').nature).toEqual(NOBODY);
    expect(captainFrom(null).nature).toEqual(NOBODY);
  });
});

describe('what a trait does, in words', () => {
  const effects = (id: string) =>
    effectsOf(
      traits.find((trait) => trait.id === id)!,
      balance.command,
      callOf,
    );

  it('is said from its numbers, good or bad', () => {
    expect(effects('hard-driver')).toEqual([
      { text: 'Readiness grows 50 % faster.', good: true },
      { text: 'The crew tire 25 % faster.', good: false },
    ]);
    expect(effects('watched')).toEqual([
      { text: 'High Command’s regard grows 25 % faster.', good: true },
      { text: 'High Command’s regard falls 50 % faster.', good: false },
    ]);
    expect(effects('knows-the-reach').at(-1)).toEqual({
      text: 'Everything costs you 25 % less.',
      good: true,
    });
    expect(effects('closed-book').at(-1)).toEqual({
      text: 'Officers come to trust you 25 % slower.',
      good: false,
    });
  });

  it('names where a meter starts as the game does, without giving its number away', () => {
    const { budget, crew: morale } = balance.command;
    const holm = effects('engine-room-ears').at(-1)!;
    expect(holm).toEqual({ text: `${callOf('holm')} to begin with: trusted.`, good: true });
    const spoon = effects('silver-spoon')[0]!;
    expect(spoon.good).toBe(false);
    expect(spoon.text).toBe(`Crew morale to begin with: ${tierAt('crew', morale - 10)}.`);
    const friends = effects('friends-in-high-places').map(({ text }) => text);
    expect(friends).toContain(
      `₡${(budget + 1500).toLocaleString('en-GB')} to begin with, not ₡${budget.toLocaleString('en-GB')}.`,
    );
  });

  it('tells apart what a captain starts with from what anybody does', () => {
    // A start that ends up in the same tier would look like nothing at all.
    for (const { id, start } of traits)
      for (const [target, amount] of Object.entries(start)) {
        const base = target.startsWith('rel.')
          ? (balance.command.relations[target.slice(4)] ?? 0)
          : Number(balance.command[target as 'crew']);
        const before = tierAt(target as 'crew', base);
        if (before)
          expect(tierAt(target as 'crew', base + amount), `${id}: ${target}`).not.toBe(before);
      }
  });
});

describe('meters bent by a trait', () => {
  const nature = (bends: Nature['bends']): Nature => ({ ...NOBODY, bends });
  const gun = nature([
    { trait: 'driver', of: 'readiness', gains: 1.5, losses: 1 },
    { trait: 'cold', of: 'relations', gains: 0.75, losses: 1 },
    { trait: 'haggler', of: 'budget', gains: 1, losses: 0.75 },
  ]);

  it('move further or less far, rounded the way they bend', () => {
    const command = commandOf(gun);
    expect(command.bent('readiness', 4)).toEqual({ amount: 6, trait: 'driver' });
    expect(command.bent('readiness', 3)).toEqual({ amount: 5, trait: 'driver' });
    expect(command.bent('readiness', -4)).toEqual({ amount: -4, trait: null });
    expect(command.bent('rel.holm', 6)).toEqual({ amount: 4, trait: 'cold' });
    expect(command.bent('rel.okafor', -6)).toEqual({ amount: -6, trait: null });
    expect(command.bent('budget', -300)).toEqual({ amount: -225, trait: 'haggler' });
    expect(command.bent('crew', 5)).toEqual({ amount: 5, trait: null });
    expect(command.bent('readiness', 0)).toEqual({ amount: 0, trait: null });
  });

  it('never lose a change altogether, and only credit a trait that made a difference', () => {
    expect(commandOf(gun).bent('rel.holm', 1)).toEqual({ amount: 1, trait: null });
    expect(commandOf(gun).bent('rel.holm', 2)).toEqual({ amount: 1, trait: 'cold' });
  });

  it('say in the log which trait it was', () => {
    const command = commandOf(gun);
    command.apply('readiness', 4, 'a drill');
    command.apply('crew', -2, 'a drill');
    expect(command.log).toMatchObject([
      { target: 'readiness', amount: 6, trait: 'driver', cause: 'a drill' },
      { target: 'crew', amount: -2, trait: null },
    ]);
  });

  it('belong to the captain: the next one starts afresh', () => {
    const command = commandOf(captainFrom('gun-line').nature);
    expect(command.is('gun-line') && command.is('battle-tested')).toBe(true);
    command.apply('crew', -20, 'a bad day');
    command.flags.add('a_flag');
    command.begin(captainFrom('navy-family').nature);
    expect(command.is('gun-line') || command.is('battle-tested')).toBe(false);
    expect(command.value('budget')).toBe(balance.command.budget + 1500);
    expect(command.value('crew')).toBe(balance.command.crew - 10);
    expect(command.log).toEqual([]);
    expect(command.flags.size).toBe(0);
  });
});

describe('checking captain.yaml', () => {
  const check = (change: (raw: CaptainContent) => void) => {
    const raw = structuredClone(content);
    change(raw);
    return checkCaptain(CaptainSchema.parse(raw), new Set(characters), members).join('\n');
  };

  it('finds nothing wrong with ours', () => {
    expect(check(() => {})).toBe('');
  });

  it('wants traits that exist and are used, each doing something of its own', () => {
    expect(check((raw) => (raw.backgrounds[0]!.traits[0] = 'brave'))).toMatch(
      /battle-tested: no background leaves it behind[^]*gun-line: there is no trait "brave"/,
    );
    const wrong = check((raw) => {
      raw.traits[0]!.start = { 'rel.nobody': 5, luck: 1 };
      raw.traits[0]!.bends = [{ of: 'readiness', gains: 1, losses: 0.5 }];
    });
    expect(wrong).toMatch(/gun-line: bends: there are two called "readiness"/);
    expect(wrong).toMatch(/battle-tested: start: no meter or named character "rel\.nobody"/);
    expect(wrong).toMatch(/battle-tested: start: no meter or named character "luck"/);
    expect(check((raw) => delete raw.traits[0]!.missions)).toMatch(
      /gun-line: none of its traits does anything in missions/,
    );
  });

  it('wants names to suggest for everybody, and none that is aboard already', () => {
    const { family } = members.find(({ id }) => id === 'okafor')!;
    expect(check((raw) => raw.names.family.push(family))).toMatch(/already aboard: Lt\. Cmdr\./);
    expect(check((raw) => delete raw.names.given['man'])).toMatch(/there are none for "man"/);
    expect(check((raw) => raw.names.family.push('R2'))).toMatch(/"R2": Letters/);
    expect(check((raw) => (raw.unnamed.gender = 'robot'))).toMatch(/"robot" is not one of/);
  });

  it('turns away a trait that does nothing', () => {
    const raw = structuredClone(content);
    raw.traits[0] = { ...raw.traits[0]!, start: {}, bends: [], missions: undefined };
    expect(CaptainSchema.safeParse(raw).error?.message).toMatch(/has to do something/);
    raw.traits[0] = { ...raw.traits[0]!, bends: [{ of: 'crew', gains: 1, losses: 1 }] };
    expect(CaptainSchema.safeParse(raw).error?.message).toMatch(/or it does nothing/);
  });
});
