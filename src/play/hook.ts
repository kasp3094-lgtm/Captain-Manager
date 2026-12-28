/**
 * What the end-to-end tests and the screenshot script may ask of the running game
 * (`window.__captain`, there with `?debug` or `?autostart`): mostly questions, and a few moves
 * that spare them long walks.
 */
import type { CaptainFile } from '../sim/captain';
import type { GameMode } from '../ui/state';

export interface TestHook {
  /** Where the captain stands on the plan, and which way they look (degrees). */
  pose(): { deck: number; x: number; y: number; z: number; yaw: number; pitch: number };
  /** Turns to look at a point on the plan; pitch in degrees, down positive. */
  face(x: number, y: number, pitch?: number): void;
  /** Jumps to a viewpoint: a room id, `<shaft>-deck<N>`, `chair` (and sits down) or `spawn`. False if there
   * is none. */
  goTo(mark: string): boolean;
  /** Stands the captain at a point on the plan of a deck, looking along `yaw` (degrees). */
  place(deck: number, x: number, y: number, yaw: number): void;
  /** Every viewpoint's name. */
  marks(): string[];
  /** The way on foot from where the captain stands to a viewpoint: points [x, y, z] on the plan. */
  way(mark: string): (readonly [number, number, number])[] | null;
  /** The captain sits in their chair. */
  seated(): boolean;
  /** What pressing E would do now, if anything. */
  prompt(): string | null;
  /** True once everything near the captain is there (after a jump, too). */
  ready(): boolean;
  /**
   * For screenshots: draws one picture with every pixel of the page, whatever the scale asked for,
   * and holds it, with everything in it, until it is switched off again.
   */
  sharp(on: boolean): Promise<void>;
  frames(): number;
  mode(): GameMode;
  /** The captain's file. */
  who(): CaptainFile;
  /** Ship's time, "HH:MM". */
  time(): string;
  /** Every crew member: where they are and what they're doing. */
  crew(): {
    id: string;
    name: string;
    deck: number;
    x: number;
    y: number;
    z: number;
    /** Degrees, as pose()'s. */
    yaw: number;
    pose: string;
    activity: string;
    space: string;
    settled: boolean;
    /** How they greet the captain, while they do. */
    greeting: 'salute' | 'nod' | null;
  }[];
  /** The line being said, if any. */
  speech(): { name: string; text: string; onScreen: boolean } | null;
  /** The command meters, relations by character id, and story flags. */
  command(): {
    budget: number;
    readiness: number;
    crew: number;
    highCommand: number;
    fatigue: number;
    relations: Record<string, number>;
    flags: string[];
  };
  /** The event under way, if any, and every event already done. */
  event(): { id: string; status: string; room: string } | null;
  eventsDone(): string[];
  /** The opening film while it is on: its shot, the seconds since it began, how long it is altogether, what
   * is written over it, and whether it waits for something. */
  film(): {
    shot: string | null;
    time: number;
    length: number;
    line: string | null;
    waiting: boolean;
  } | null;
  /** Goes to a shot of the film, so many seconds into it; `stay`: and stops there, for a picture. False if
   * there is none of that name. */
  toShot(id: string, seconds?: number, stay?: boolean): boolean;
  /** Every shot of the film: its name and how long it is. */
  shots(): (readonly [string, number])[];
  /** How far a door or the lift's doors are open, by the ids of the rooms on either side. */
  door(a: string, b: string): number | null;
  lift(): { deck: number; z: number; moving: boolean } | null;
}

declare global {
  interface Window {
    __captain?: TestHook;
  }
}
