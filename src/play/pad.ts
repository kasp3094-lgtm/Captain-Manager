/**
 * What the captain's tablet says: how the ship and the captain stand, who is aboard and what they
 * are doing right now, and what has happened so far. Texts only; src/ui/pad/ draws them.
 */
import type { CrewLife, CrewView } from '../crew/life';
import type { ShipMap } from '../ship/map';
import type { Command, Target } from '../sim/command';
import { callSign, fullName, type CrewMember } from '../sim/crew';
import type { CrewCard, LogLine, MeterView } from '../ui/state';
import { changeOf, standing } from './eventPlayer';

const GOOD = new Set(['Good', 'Devoted', 'Respected', 'Favoured']);
const BAD = new Set(['Sullen', 'Mutinous', 'Doubted', 'Disgraced']);

export function meters(command: Command): MeterView[] {
  const about = (
    id: 'budget' | 'readiness' | 'crew' | 'highCommand' | 'fatigue',
    label: string,
    text: string,
    share: number | null,
  ): MeterView => {
    const value = standing(command, id);
    const level = command.value(id);
    const tone =
      id === 'budget'
        ? level < 1000
          ? 'down'
          : 'even'
        : id === 'readiness'
          ? level >= 70
            ? 'up'
            : level < 40
              ? 'down'
              : 'even'
          : id === 'fatigue'
            ? level >= 50
              ? 'down'
              : 'even'
            : GOOD.has(value)
              ? 'up'
              : BAD.has(value)
                ? 'down'
                : 'even';
    return { id, label, about: text, value, share, tone };
  };
  return [
    about(
      'readiness',
      'Readiness',
      'Fit to fight: weapons, drills and repairs',
      command.value('readiness') / 100,
    ),
    about(
      'crew',
      'Crew morale',
      'How the crew feel about serving under you',
      command.value('crew') / 100,
    ),
    about(
      'highCommand',
      'High Command',
      'What the admirals think of you',
      (command.value('highCommand') + 100) / 200,
    ),
    about(
      'fatigue',
      'Fatigue',
      'How tired everyone is; lower is better',
      command.value('fatigue') / 100,
    ),
    about('budget', 'Budget', 'For parts, stores and the occasional favour', null),
  ];
}

/** Everyone aboard: named officers and chiefs first, then by department. */
export function cards(
  life: CrewLife,
  command: Command,
  map: ShipMap,
  departments: Readonly<Record<string, string>> = {},
): CrewCard[] {
  return life.people.map((view) => {
    const { member } = view;
    return {
      id: member.id,
      name: callSign(member),
      fullName: fullName(member),
      job: member.title,
      department: departments[member.department] ?? capital(member.department),
      named: member.named,
      doing: doing(view, map),
      asleep: view.activity === 'sleep' && view.settled,
      place: view.space,
      deck: view.deck,
      x: view.x,
      y: view.y,
      watch: member.watch === 'day' ? 'Day' : `Section ${member.watch}`,
      relation: member.named ? standing(command, `rel.${member.id}` as Target) : null,
    };
  });
}

/** "On watch · Bridge", "Asleep · Chiefs' Quarters", "On the way to Crew Mess". */
export function doing(view: CrewView, map: ShipMap): string {
  const place = view.spot?.place ?? map.places.get(view.space);
  const where = place?.name ?? '';
  if (!view.settled && view.spot && view.spot.place.id !== view.space)
    return `On the way to ${where}`;
  return `${short(view)} · ${where}`;
}

/** What someone is up to, in a word or two. */
export function short(view: CrewView): string {
  switch (view.activity) {
    case 'duty':
      return 'On duty';
    case 'patrol':
      return 'Making rounds';
    case 'sleep':
      return 'Asleep';
    case 'eat':
      return 'At table';
    case 'wash':
      return 'Washing up';
    case 'leisure':
      return 'Off duty';
  }
}

/** "Helmsman, on duty": under someone's name when the captain looks at them. */
export function note(member: CrewMember, view: CrewView): string {
  return `${member.title} · ${short(view).toLowerCase()}`;
}

export function logLines(command: Command, nameOf: (id: string) => string): LogLine[] {
  return command.log
    .map((change, key) => ({ change, key }))
    .filter(({ change }) => change.amount !== 0)
    .map(({ change, key }) => {
      const { label, change: much, tone } = changeOf(command, change.target, change.amount, nameOf);
      return { key, text: `${label} ${much}`, cause: change.cause, tone };
    })
    .reverse();
}

function capital(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1).replaceAll('-', ' ');
}
