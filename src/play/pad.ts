/**
 * What the captain's tablet says: how the ship and the captain stand, who is aboard and what they
 * are doing right now, and what has happened so far. Texts only; src/ui/pad/ draws them.
 */
import type { Ship } from '../content/ship';
import type { CrewLife, CrewView } from '../crew/life';
import type { Place, ShipMap } from '../ship/map';
import type { Command, Target } from '../sim/command';
import { callSign, fullName, type CrewMember } from '../sim/crew';
import type { EventDirector, GameEvent } from '../sim/events';
import { findRoom, spokenName } from '../sim/ship';
import type { CrewCard, LogLine, MeterView, MissionView } from '../ui/state';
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

/** What the ship is busy with: the event the captain is called to, or the last one settled. */
export function mission(
  { active, finished }: Pick<EventDirector, 'active' | 'finished'>,
  events: readonly GameEvent[],
  ship: Ship,
): MissionView | null {
  if (active) {
    const { event, room } = active;
    const found = findRoom(ship, room);
    const where = found ? spokenName(found.room) : room;
    return {
      title: event.title,
      brief: event.brief,
      state: `You are wanted on ${where}`,
      done: false,
    };
  }
  const last = events.findLast((event) => finished.has(event.id));
  return last ? { title: last.title, brief: last.brief, state: 'Settled', done: true } : null;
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

type Room = Parameters<typeof spokenName>[0];

const roomOf = (place: Place | undefined): Room => place?.room ?? { name: place?.name ?? '' };

/** "On duty · Bridge", "Asleep · Chiefs' quarters", "On the way to the crew mess". */
export function doing(view: CrewView, map: ShipMap): string {
  const way = onTheWay(view);
  if (way) return way;
  const room = roomOf(view.spot?.place ?? map.places.get(view.space));
  return `${short(view)} · ${room.short ?? room.name}`;
}

/** Where someone is walking to, if it is another room. */
function onTheWay({ settled, spot, space }: CrewView): string | null {
  if (settled || !spot || spot.place.id === space) return null;
  return `On the way to ${spokenName(roomOf(spot.place))}`;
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

/** "Helmsman · on duty": under someone's name when the captain looks at them. */
export function note(member: CrewMember, view: CrewView): string {
  const now = onTheWay(view) ?? short(view);
  return `${member.title} · ${now.charAt(0).toLowerCase()}${now.slice(1)}`;
}

export function logLines(
  command: Command,
  nameOf: (id: string) => string,
  traitName: (id: string) => string,
): LogLine[] {
  return command.log
    .map((change, key) => ({ change, key }))
    .filter(({ change }) => change.amount !== 0)
    .map(({ change, key }) => {
      const { label, change: much, tone } = changeOf(command, change.target, change.amount, nameOf);
      const own = change.trait && traitName(change.trait);
      return { key, text: `${label} ${much}`, cause: change.cause, own, tone };
    })
    .reverse();
}

function capital(word: string): string {
  return word.charAt(0).toUpperCase() + word.slice(1).replaceAll('-', ' ');
}
