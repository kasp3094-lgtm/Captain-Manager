/**
 * The state the game shares with the interface. The game (src/play/game.ts) writes it; React
 * components read it through `useStore`. Separate stores, so that what changes every frame (where
 * the captain is, speech, the marker) doesn't make the rest of the interface draw again.
 */
import type { Mood } from '../content/film';
import type { SlotId, SlotSummary } from '../saveSlots';
import type { CaptainFile } from '../sim/captain';
import { createStore } from './store';

/**
 * loading → title → file (who the captain is) → film → playing ⇄ paused; playing ⇄ pad (the captain's
 * tablet: map, ship, status, crew, log); playing ⇄ event (a scene, with its choices).
 */
export type GameMode =
  'loading' | 'title' | 'file' | 'film' | 'playing' | 'paused' | 'pad' | 'event';

export const PAD_TABS = ['map', 'ship', 'status', 'crew', 'log'] as const;
export type PadTab = (typeof PAD_TABS)[number];

/** The room, passage or stairwell the captain is in. */
export interface Here {
  readonly id: string;
  readonly name: string;
  /** Naval compartment number, e.g. 2-30-2-L; empty in stairwells and the lift. */
  readonly code: string;
  readonly deck: number;
  /** The deck's name: Habitation. */
  readonly zone: string;
}

/** What the captain can use where they look. */
export interface TargetView {
  /** What E does: "Talk to PO2 Barros". */
  readonly label: string;
  /** More about it: "Helmsman, on watch". */
  readonly note: string | null;
}

/** One of the bridge's big displays, looked at closely. */
export interface DisplayView {
  /** The key that brings it up. */
  readonly number: number;
  readonly title: string;
  readonly about: string;
  /** The keys of all that hang in the captain's room. */
  readonly keys: readonly number[];
}

/** Where the captain is wanted. */
export interface Objective {
  /** "Go to the bridge", "Take your chair". */
  readonly text: string;
  readonly room: string;
  /** "Deck 1 · 42 m": filled in as the captain walks. */
  readonly where: string;
  /** The next step of the way, if it isn't on this deck: "Take the forward stairs up". */
  readonly hint: string | null;
}

export interface GameUiState {
  readonly mode: GameMode;
  /** How far loading is, 0 to 1. */
  readonly loading: number;
  readonly tab: PadTab;
  readonly here: Here | null;
  readonly target: TargetView | null;
  readonly display: DisplayView | null;
  /** The captain sits in their chair on the bridge. */
  readonly seated: boolean;
  /** True while the view fades to black. */
  readonly fading: boolean;
  /** Ship's time, "07:52", and the day aboard (0 is the first). */
  readonly time: string;
  readonly day: number;
  /** A ship-wide call ("Captain to the bridge."), a new key per call. */
  readonly call: { readonly key: number; readonly text: string } | null;
  readonly objective: Objective | null;
  /** In the lift: the deck it is at or going to, and whether it is on its way. */
  readonly lift: { readonly deck: number; readonly moving: boolean } | null;
  /** A short word on something done: "Game saved". */
  readonly toast: { readonly key: number; readonly text: string } | null;
  /** There is a game to go on with (a new one was begun or a saved one loaded). */
  readonly started: boolean;
  readonly locked: boolean;
  /** Debug panel figures. */
  readonly fps: number;
  readonly drawCalls: number;
  readonly scale: number;
  readonly seed: number;
}

export const gameUi = createStore<GameUiState>({
  mode: 'loading',
  loading: 0,
  tab: 'map',
  here: null,
  target: null,
  display: null,
  seated: false,
  fading: false,
  time: '',
  day: 0,
  call: null,
  objective: null,
  lift: null,
  toast: null,
  started: false,
  locked: false,
  fps: 0,
  drawCalls: 0,
  scale: 1,
  seed: 0,
});

/** A line the crew are saying, placed on screen by the game every frame. */
export interface SpeechBubble {
  /** New for every line. */
  readonly key: number;
  /** Who says it, e.g. "PO2 Barros". */
  readonly name: string;
  readonly text: string;
  /** Said to the captain, rather than overheard. */
  readonly toCaptain: boolean;
  /** Above the speaker's head, in CSS pixels; null when they're out of sight (a subtitle then). */
  readonly x: number | null;
  readonly y: number | null;
  /** 1 close by, fainter further off. */
  readonly opacity: number;
}

export const speech = createStore<{ readonly bubble: SpeechBubble | null }>({ bubble: null });

/** Where the captain is on the deck plan: metres from the bow (x) and from starboard (y). */
export interface PlayerPose {
  readonly deck: number;
  readonly x: number;
  readonly y: number;
  /** Heading in degrees, clockwise on the map; 0 points to starboard (the top of the map). */
  readonly yaw: number;
}

export const playerPose = createStore<PlayerPose>({ deck: 1, x: 0, y: 0, yaw: 0 });

/** Points the way to the objective: the next door or stairs, in CSS pixels. */
export interface Marker {
  readonly x: number;
  readonly y: number;
  /** Off the picture: the marker sits at its edge, turned this way (radians, 0 is right). */
  readonly edge: number | null;
  readonly metres: number;
  /** 0 to 1. */
  readonly opacity: number;
}

export const marker = createStore<{ readonly at: Marker | null }>({ at: null });

/** A line of an event's scene: who says it (nobody for narration) and what. */
export interface EventLine {
  readonly key: number;
  readonly speaker: EventSpeaker | null;
  readonly text: string;
  /** The captain's own choice, repeated in the transcript. */
  readonly captain?: boolean;
  /** The captain's trait that tells them this: "Ear for a lie". */
  readonly own?: string | null;
  /** Time passes: shown on a dark screen. */
  readonly cut?: boolean;
}

export interface EventSpeaker {
  readonly id: string;
  readonly name: string;
  readonly role: string;
  /** On the radio or the intercom rather than in the room. */
  readonly away: boolean;
}

export interface EventChoice {
  readonly index: number;
  readonly text: string;
  /** "₡300", if it costs something. */
  readonly cost: string | null;
  /** Why it can't be picked, if it can't. */
  readonly locked: string | null;
  /** The captain's trait it is there for: "Battle-tested". */
  readonly own: string | null;
}

/** What somebody aboard thinks of a decision. */
export interface EventVoice extends EventSpeaker {
  readonly text: string;
  /** The captain has asked them. */
  readonly heard: boolean;
}

/** An order the captain can give. */
export interface EventOrder extends EventChoice {
  /** Who is in favour of it, by their numbers among the voices. */
  readonly backers: readonly number[];
}

/** A decision: heard out from the captain's chair first, then made on a screen of its own. */
export interface EventDecision {
  readonly phase: 'listen' | 'decide';
  readonly question: string;
  /** What it is about, a point at a time; `own`: the captain's trait that makes them notice. */
  readonly brief: readonly { readonly text: string; readonly own: string | null }[];
  readonly voices: readonly EventVoice[];
  /** Whom the captain is listening to: their number among the voices. */
  readonly hearing: number | null;
  /** What can be asked before deciding. */
  readonly asks: readonly EventChoice[];
  readonly orders: readonly EventOrder[];
  /** In words, what the sensors show beside it. */
  readonly outside: string;
}

/** "−₡300", "Lt. Cmdr. Okafor will remember that." */
export interface EventNotice {
  readonly key: number;
  readonly text: string;
  readonly tone: 'up' | 'down' | 'even';
}

/** One thing an event changed, for its outcome card. */
export interface OutcomeLine {
  readonly key: number;
  /** "Budget", "Crew morale", "Lt. Cmdr. Okafor". */
  readonly label: string;
  /** "+₡2,000", "▲". */
  readonly change: string;
  /** Where it stands now: "₡8,000", "Steady". */
  readonly now: string;
  /** The captain's trait that made it more or less than it would have been: "Hard driver". */
  readonly own: string | null;
  readonly tone: 'up' | 'down' | 'even';
}

/** The event being played, as the interface shows it. */
export interface EventUiState {
  readonly title: string;
  readonly lines: readonly EventLine[];
  /** Something small to choose, in the middle of a conversation; null while a line waits for Continue. */
  readonly choices: readonly EventChoice[] | null;
  /** The decision the captain is to make. */
  readonly decision: EventDecision | null;
  readonly notices: readonly EventNotice[];
  /** When it's over: what it changed. */
  readonly outcome: readonly OutcomeLine[] | null;
}

export const NO_EVENT: EventUiState = {
  title: '',
  lines: [],
  choices: null,
  decision: null,
  notices: [],
  outcome: null,
};
export const eventUi = createStore<EventUiState>(NO_EVENT);

/** A bar on the status page: where one of the captain's meters stands. */
export interface MeterView {
  readonly id: string;
  readonly label: string;
  /** What it means, in a line. */
  readonly about: string;
  /** "₡6,000", "52%", "Steady". */
  readonly value: string;
  /** 0 to 1 along its bar; null: no bar. */
  readonly share: number | null;
  /** Good, bad or neither to be where it is. */
  readonly tone: 'up' | 'down' | 'even';
}

/** Someone aboard, for the crew list. */
export interface CrewCard {
  readonly id: string;
  readonly name: string;
  readonly fullName: string;
  readonly job: string;
  readonly department: string;
  readonly named: boolean;
  /** "On watch in the bridge", "Asleep". */
  readonly doing: string;
  readonly asleep: boolean;
  /** The room they are in, and where on its deck. */
  readonly place: string;
  readonly deck: number;
  readonly x: number;
  readonly y: number;
  readonly watch: string;
  /** How they stand with the captain, for named characters: "Trusted". */
  readonly relation: string | null;
}

/** One of the captain's traits, and what it does: good for them, or the price of it. */
export interface TraitCard {
  readonly id: string;
  readonly name: string;
  readonly text: string;
  readonly effects: readonly { readonly text: string; readonly good: boolean }[];
}

/** Where a captain can come from. */
export interface BackgroundCard {
  readonly id: string;
  readonly name: string;
  /** "Destroyers, twelve years". */
  readonly service: string;
  readonly text: string;
  /** What somebody aboard makes of it. */
  readonly word: { readonly by: string; readonly says: string };
  readonly traits: readonly TraitCard[];
}

/** The captain's own file. */
export interface CaptainCard {
  /** "Commander Robin Marlowe". */
  readonly name: string;
  /** Null in a game that began without one. */
  readonly background: BackgroundCard | null;
}

export interface LogLine {
  readonly key: number;
  readonly text: string;
  readonly cause: string;
  /** The captain's trait that had a hand in it: "Hard driver". */
  readonly own: string | null;
  readonly tone: 'up' | 'down' | 'even';
}

/** What the ship is busy with, for the tablet's ship page. */
export interface MissionView {
  readonly title: string;
  readonly brief: string;
  /** "You are wanted on the bridge", "Settled". */
  readonly state: string;
  readonly done: boolean;
}

/** A label on the tablet's model of the ship: where it points, in shares of the window from its top left. */
export interface ShipMark {
  readonly id: string;
  readonly x: number;
  readonly y: number;
  /** What it points at is behind the hull. */
  readonly hidden: boolean;
}

/** The tablet's model of the ship, for the labels over it: new every frame. */
export const shipUi = createStore<{
  /** The model is there to be seen. */
  readonly ready: boolean;
  /** The part the captain is looking at. */
  readonly part: string | null;
  readonly marks: readonly ShipMark[];
}>({ ready: false, part: null, marks: [] });

/** What the captain's tablet shows; filled when it is opened. */
export const padUi = createStore<{
  readonly meters: readonly MeterView[];
  readonly crew: readonly CrewCard[];
  readonly log: readonly LogLine[];
  readonly events: readonly { readonly title: string; readonly done: boolean }[];
  readonly mission: MissionView | null;
  readonly captain: CaptainCard | null;
}>({ meters: [], crew: [], log: [], events: [], mission: null, captain: null });

/** What the opening film shows over its pictures, or instead of one. */
export interface FilmUiState {
  /** What is written: which line of the film, its words, how many seconds it stays and has been there. */
  readonly line: {
    readonly key: number;
    readonly of: object;
    readonly text: string;
    readonly seconds: number;
    readonly since: number;
  } | null;
  /** A chart or orders fill the window: what is on them, for those who can't see it. */
  readonly sheet: { readonly kind: 'chart' | 'orders'; readonly text: string } | null;
  /** It waits for something that isn't loaded yet. */
  readonly waiting: boolean;
  /** What is to be heard: the piece that is on, a new number whenever one begins, and how many strokes
   * there have been so far. Null while there is no film. */
  readonly score: { readonly key: number; readonly mood: Mood; readonly hits: number } | null;
}

export const NO_FILM: FilmUiState = { line: null, sheet: null, waiting: false, score: null };
export const filmUi = createStore<FilmUiState>(NO_FILM);

/** What's in the save slots, for the save and load lists. */
export const savesUi = createStore<{ readonly slots: readonly SlotSummary[] }>({ slots: [] });

/** What the interface may ask the game to do. */
export interface GameControls {
  /** On to a new game: the captain's file first. */
  newGame(): void;
  /** Where a captain can come from, for the file. */
  backgrounds(): readonly BackgroundCard[];
  /** The file is filled in: the film, and then the game begins. */
  takeCommand(file: CaptainFile): void;
  /** The opening film once more, from the title screen. */
  watchFilm(): void;
  /** Enough of the film: on to what comes after it. */
  skipFilm(): void;
  /** Where the film's chart and orders are drawn; null once that has gone. */
  showSheet(canvas: HTMLCanvasElement | null): void;
  /** Back to the title screen, without a new game after all. */
  closeFile(): void;
  /** Hand control to the player (locks the mouse pointer where the browser allows it). */
  resume(): void;
  /** Back to the title screen; the game is saved first. */
  toTitle(): void;
  /** Open the tablet on a page, or close it. */
  openPad(tab?: PadTab): void;
  closePad(): void;
  /** The tablet's model of the ship: turns it by hand, degrees round and up. */
  turnShip(yaw: number, pitch: number): void;
  /** Comes closer (more than 1) or goes farther off. */
  zoomShip(by: number): void;
  /** Looks at a part of it; null: at all of it again. */
  showPart(id: string | null): void;
  /** Which part of the window it has to itself: the edges, in shares of the window. */
  frameShip(left: number, top: number, right: number, bottom: number): void;
  /** In the lift: go to a deck. */
  chooseDeck(deck: number): void;
  /** In an event: show the next line. */
  continueEvent(): void;
  /** In an event: make a choice (its index from EventChoice). */
  chooseOption(index: number): void;
  /** Before a decision: ask somebody what they think (their number among the voices). */
  hear(voice: number): void;
  /** On to the decision screen, and back to those round the chair. */
  decide(): void;
  reconsider(): void;
  /** Where the decision screen wants its sensor picture drawn; null once it has gone. */
  showScope(canvas: HTMLCanvasElement | null): void;
  /** Close an event's outcome card and play on. */
  closeOutcome(): void;
  /** Save into one of the player's slots. Says how it went: "Saved in slot 1." */
  saveGame(slot: SlotId): string;
  /** Load a slot and play on from there. Null when it loaded; otherwise why it didn't. */
  loadGame(slot: SlotId): string | null;
  /** A picture of someone aboard for the crew list; null if it can't be made. */
  portrait(id: string): Promise<string | null>;
}
