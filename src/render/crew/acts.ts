/**
 * What people do with their bodies at a spot: from the kind of spot (a chair at a table, a sink, a
 * bunk) and what they are up to, how they sit, stand or lie there, what is in their hands and what
 * they look at. Spots come with the rooms; art/kit/spots.py measures the desks in front of them.
 */
import type { Doing } from '../../content/crew';
import type { Use } from '../../ship/map';
import type { Act } from './actor';
import type { Colour } from './compose';
import type { HoldName } from './holds';

const MUGS: readonly Colour[] = [
  [232, 228, 216],
  [48, 74, 110],
  [170, 58, 46],
  [214, 160, 60],
  [70, 110, 84],
  [96, 62, 110],
];
const COVERS: readonly Colour[] = [
  [107, 47, 42],
  [40, 62, 88],
  [48, 82, 60],
  [150, 110, 48],
  [58, 54, 52],
];
const BLANKETS: readonly Colour[] = [
  [76, 91, 107],
  [93, 107, 82],
  [84, 80, 92],
];

/** What the galley has on today: stew, curry, beans in tomato. */
const DISHES: readonly Colour[] = [
  [104, 62, 34],
  [178, 116, 42],
  [146, 62, 34],
];
const EATING = { eat: 7, mug: 2, table: 1 };

type Pick = (topic: string) => number;
const among = <T>(list: readonly T[], x: number): T => list[Math.floor(x * list.length)]!;

/** Something to do with their hands while they have nothing to do. */
function idle(names: Partial<Record<Hand, number>>, pick: Pick): Partial<Act> {
  const all = Object.entries(names) as [Hand, number][];
  let x = pick('hands') * all.reduce((sum, [, weight]) => sum + weight, 0);
  const [name] = all.find(([, weight]) => (x -= weight) < 0) ?? all[0]!;
  return HANDS[name](pick);
}

type Hand = HoldName | 'none';
const HANDS = new Proxy({} as Record<Hand, (pick: Pick) => Partial<Act>>, {
  get: (_, name: Hand) => (pick: Pick) => {
    switch (name) {
      case 'none':
        return {};
      case 'mug':
        return { hands: 'mug', item: 'mug', tint: among(MUGS, pick('mug')) };
      case 'book':
        return {
          hands: 'book',
          item: 'book',
          tint: among(COVERS, pick('book')),
          eyes: [0, 1.0, 0.36],
        };
      case 'tablet':
        return { hands: 'tablet', item: 'tablet', eyes: [0.02, 1.0, 0.38] };
      case 'cards':
        return { hands: 'cards', item: 'cards', eyes: [0.04, 1.1, 0.36] };
      case 'eat':
        return { hands: 'eat', item: 'fork' };
      default:
        return { hands: name };
    }
  },
});

/** Sitting on the edge of a bunk, just awake or about to turn in; `seat` is how high it is. */
export function perched(seat: number): Act {
  return { body: 'sit', seat, hands: 'lap', lean: 0.14 };
}

/** `pick` gives a number from 0 to 1 for a topic: the same one for as long as this act lasts. */
export function actAt(use: Use, doing: Doing, pick: Pick): Act {
  const prop = use.prop.split('~')[0]!;
  const seat = use.seat ?? 0.45;
  // Some chairs stand by themselves; what is measured in front of those isn't a table.
  const desk = use.desk && use.desk[1] > 0.6 && use.desk[0] < 0.62 ? use.desk : undefined;
  const at = desk ? { desk } : {};
  switch (use.pose) {
    case 'sit': {
      // Eyes and hands of someone seated are lower than of someone standing.
      const low = (act: Partial<Act>): Act => sitting({ body: 'sit', seat, ...at, ...act }, seat);
      if (!desk)
        return low(idle({ lap: 3, clasped: 2, tablet: 2, book: 1, mug: 2, none: 2 }, pick));
      // Where something lies on the table in front of them, there is only room for a coffee.
      if (doing === 'eat')
        return use.clear
          ? low({ lean: 0.1, dish: among(DISHES, pick('dish')), ...idle(EATING, pick) })
          : low({ lean: 0.06, ...idle({ mug: 4, table: 2, crossed: 1 }, pick) });
      return low(idle({ table: 3, cards: 2, book: 2, tablet: 2, mug: 3, crossed: 1 }, pick));
    }
    case 'relax':
      return sitting(
        {
          body: 'sit',
          seat,
          recline: 0.3,
          ...idle({ lap: 3, book: 3, tablet: 3, mug: 2, clasped: 1, none: 1 }, pick),
        },
        seat,
      );
    case 'type': {
      if (!desk) return sitting({ body: 'sit', seat, ...idle({ tablet: 2, lap: 1 }, pick) }, seat);
      const ahead = [0, desk[1] + 0.33, desk[0] + 0.42] as const;
      return {
        body: 'sit',
        seat,
        desk,
        lean: 0.06,
        eyes: ahead,
        ...idle({ keys: 8, table: 2, mug: 1.5, crossed: 0.7 }, pick),
      };
    }
    case 'work': {
      if (desk) {
        const down = [0, desk[1], desk[0] + 0.16] as const;
        const stand: Act = { body: 'stand', desk, lean: 0.12, eyes: down };
        if (prop === 'ironing_board') return { ...stand, hands: 'iron', item: 'iron' };
        if (prop === 'prep_table') return { ...stand, hands: 'bench', item: 'knife' };
        if (prop === 'surgery_table') return { ...stand, hands: 'bench', item: 'driver' };
        if (use.item) {
          return { ...stand, hands: 'bench', item: pick('tool') < 0.6 ? 'driver' : 'spanner' };
        }
        if (prop === 'switchboard') return panel(use);
        return { ...stand, hands: 'wash' };
      }
      return panel(use, use.item ? 'spanner' : undefined);
    }
    case 'lean': {
      const [edge, top] = use.desk ?? [0.33, 1];
      const far = [0, 1.2, 4] as const;
      return top > 0.95 || prop === 'window'
        ? { body: 'stand', desk: [edge, top], lean: 0.16, hands: 'rail', eyes: far }
        : {
            body: 'stand',
            desk: [edge, top],
            lean: 0.3,
            hands: 'lean',
            eyes: [0, top, edge + 0.4],
          };
    }
    case 'wash': {
      const surface = use.desk ?? ([0.24, 0.87] as const);
      return {
        body: 'stand',
        desk: surface,
        lean: 0.2,
        hands: 'wash',
        eyes: [0, surface[1], surface[0] + 0.22],
      };
    }
    case 'cook': {
      const surface = use.desk ?? ([0.2, 0.92] as const);
      return {
        body: 'stand',
        desk: surface,
        lean: 0.08,
        hands: 'stir',
        item: 'ladle',
        eyes: [-0.05, surface[1], surface[0] + 0.2],
      };
    }
    case 'cycle':
      return {
        body: 'sit',
        move: 'sit-4',
        seat,
        pedal: 1.05,
        lean: 0.35,
        hands: 'bars',
        desk: use.desk ?? [0.55, 1.15],
        eyes: [0, 1.4, 3],
      };
    case 'run':
      return { body: 'run' };
    case 'stretch':
      return { body: prop === 'punchbag' ? 'box' : 'stretch' };
    case 'lie': {
      const way = 1 + Math.floor(pick('lie') * 3);
      return {
        body: 'lie',
        move: `lie-${way}`,
        item: `blanket-${way}`,
        tint: among(BLANKETS, pick('blanket')),
        asleep: doing === 'sleep',
      };
    }
    default: {
      if (use.item === 'tablet') return { body: 'stand', ...idle({ tablet: 1 }, pick) };
      if (prop === 'memorial' || prop === 'photo_wall')
        return { body: 'stand', hands: 'behind', eyes: [0, 1.4, 1] };
      if (prop === 'optic_director')
        return {
          body: 'stand',
          lean: 0.1,
          hands: 'bars',
          desk: [0.36, 1.02],
          eyes: [0, 1.24, 0.6],
        };
      if (prop === 'sentry_post') return { body: 'stand', hands: 'behind', eyes: [0, 1.6, 6] };
      if (prop === 'podium')
        return { body: 'stand', desk: use.desk ?? [0.21, 1.05], hands: 'table', eyes: [0, 1.4, 4] };
      return standing(pick);
    }
  }
}

/** Standing about: in a passage, at someone's side, on watch. */
export function standing(pick: Pick, busy = false): Act {
  return {
    body: 'stand',
    ...idle(
      busy
        ? { tablet: 3, none: 3, behind: 2 }
        : { none: 5, behind: 2, crossed: 2, hips: 1, belt: 1, mug: 2 },
      pick,
    ),
  };
}

/** At a machine or a switchboard: both hands on it. */
function panel(use: Use, item?: string): Act {
  const wall = Math.min(0.66, use.wall ?? 0.6);
  return {
    body: 'stand',
    hands: 'panel',
    wall,
    ...(item ? { item } : {}),
    eyes: [0, 1.25, wall],
  };
}

/** What is held at the chest comes down with it when someone sits. */
function sitting(act: Act, seat: number): Act {
  if (!act.eyes) return act;
  const down = 0.78 - seat;
  const [x, y, z] = act.eyes;
  return { ...act, eyes: [x, y - down, z] };
}
