/**
 * The game's content as the running game sees it. Files in content/ become plain data at build
 * time (the YAML and Ink plugins in vite.config.ts) and are checked against their schemas at
 * startup: balance, the ship, its displays, the vessels, the crew, the opening film, the walk-by dialog
 * and the events.
 */
import balanceData from '../../content/balance.yaml';
import billetsData from '../../content/crew/billets.yaml';
import captainData from '../../content/crew/captain.yaml';
import charactersData from '../../content/crew/characters.yaml';
import namesData from '../../content/crew/names.yaml';
import routineData from '../../content/crew/routine.yaml';
import uniformsData from '../../content/crew/uniforms.yaml';
import filmData from '../../content/film.yaml';
import displaysData from '../../content/ship/displays.yaml';
import shipData from '../../content/ship/ship.yaml';
import soundsData from '../../content/ship/sounds.yaml';
import symbolsData from '../../content/ship/symbols.yaml';
import vesselsData from '../../content/vessels.yaml';
import { readDialog, type DialogEntry } from '../sim/dialog';
import type { GameEvent } from '../sim/events';
import { BalanceSchema, type Balance } from './balance';
import { CaptainSchema } from './captain';
import {
  BilletsSchema,
  CharactersSchema,
  NamesSchema,
  RoutineSchema,
  UniformsSchema,
  type CrewContent,
} from './crew';
import { DialogFileSchema } from './dialog';
import { DisplaysSchema, type Displays } from './displays';
import { EventSchema } from './events';
import { FilmSchema, type Film } from './film';
import { DeckSchema, ShipInfoSchema, assembleShip, type Ship } from './ship';
import { SoundsSchema, type Sounds } from './sounds';
import { SymbolsSchema, type RoomSymbol } from './symbols';
import { VesselsSchema, type Vessels } from './vessels';

const deckData = import.meta.glob<unknown>('../../content/ship/deck*.yaml', {
  eager: true,
  import: 'default',
});
const dialogData = import.meta.glob<unknown>('../../content/dialog/*.yaml', {
  eager: true,
  import: 'default',
});
const eventData = import.meta.glob<unknown>('../../content/events/**/*.yaml', {
  eager: true,
  import: 'default',
});
// Compiled by the inkStories plugin in vite.config.ts.
const eventScripts = import.meta.glob<string>('../../content/events/**/*.ink', {
  eager: true,
  import: 'default',
});

/** Every tunable number (content/balance.yaml). */
export const balance: Balance = BalanceSchema.parse(balanceData);

/** The ship's layout: ship.yaml plus every deck plan (content/ship/). */
export const ship: Ship = assembleShip(
  ShipInfoSchema.parse(shipData),
  Object.values(deckData).map((deck) => DeckSchema.parse(deck)),
);

/** What each room sounds like (content/ship/sounds.yaml). */
export const sounds: Sounds = SoundsSchema.parse(soundsData);

/** The small drawing that stands for a room, a stairwell or the lift (content/ship/symbols.yaml). */
export const symbolOf: (place: string) => RoomSymbol | undefined = (() => {
  const { rooms, symbols } = SymbolsSchema.parse(symbolsData);
  return (place: string) => symbols[rooms[place] ?? ''];
})();

/** Our ship as she looks from outside, whom we meet, and our orders (content/vessels.yaml). */
export const vessels: Vessels = VesselsSchema.parse(vesselsData);

/** The bridge's big displays (content/ship/displays.yaml). */
export const displays: Displays = DisplaysSchema.parse(displaysData);

/** Who is aboard, how their day runs, and who the captain can be (content/crew/). */
export const crew: CrewContent = {
  billets: BilletsSchema.parse(billetsData),
  characters: CharactersSchema.parse(charactersData),
  names: NamesSchema.parse(namesData),
  routine: RoutineSchema.parse(routineData),
  uniforms: UniformsSchema.parse(uniformsData),
  captain: CaptainSchema.parse(captainData),
};

/** What a new game opens with (content/film.yaml). */
export const film: Film = FilmSchema.parse(filmData);

/**
 * Walk-by dialog (content/dialog/). Entries with problems are left out and reported here;
 * `npm run validate` reports them too.
 */
export const dialog: readonly DialogEntry[] = (() => {
  const files = new Map(
    Object.entries(dialogData).map(([path, data]) => [
      path.replace('../../content/', ''),
      DialogFileSchema.parse(data),
    ]),
  );
  const { entries, problems } = readDialog(files, ship, crew);
  for (const problem of problems) console.warn(`Dialog: ${problem}`);
  return entries;
})();

/** Events (content/events/): each record with its compiled Ink script. */
export const events: readonly GameEvent[] = Object.entries(eventData).map(([path, data]) => {
  const event = EventSchema.parse(data);
  const scriptPath = path.replace(/[^/]+$/, event.script);
  const story = eventScripts[scriptPath];
  if (story === undefined) throw new Error(`${path}: its script ${event.script} is missing`);
  return { ...event, story, file: path.replace('../../content/', '') };
});
