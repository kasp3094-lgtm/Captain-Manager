/**
 * A scene as it is shown: the captain and whoever takes part are put in place while the picture
 * is dark, they look at whoever speaks, and the camera goes from face to face (shots.ts). A scene the
 * captain leads from their chair starts where they sit: those called stand before it already, or are
 * put there.
 */
import type { PerspectiveCamera } from 'three';
import { heading } from '../crew/spots';
import type { CrewLife } from '../crew/life';
import { councilFor, stageFor } from '../crew/staging';
import { chairIn } from '../ship/chair';
import type { Spot3 } from '../ship/grid';
import type { Routes } from '../ship/routes';
import type { Eye } from '../ship/sight';
import type { Captain } from './captain';
import { Shots } from './shots';

/** Seconds a line takes to say. */
export const sayingTime = (text: string): number =>
  Math.min(9, Math.max(1.6, 0.9 + text.length * 0.052));

/** Someone this close to their place before the chair is there (metres). */
const THERE = 0.3;

interface Council {
  readonly room: string;
  readonly eye: Eye;
  /** The best first. */
  readonly spots: readonly Spot3[];
  /** By the same numbers: who has them. */
  readonly taken: (string | null)[];
}

export class Scene {
  readonly shots: Shots;
  /** Those called to the room for the scene. */
  private cast: string[] = [];
  /** Places left in the arc for whoever joins later. */
  private spare: Spot3[] = [];
  /** Who says the line now, and for how long yet; null: nobody in the room. */
  private speaker: string | null = null;
  private left = 0;
  /** The places before a captain's chair, and who has them. */
  private council: Council | null = null;

  constructor(
    private readonly routes: Routes,
    private readonly life: CrewLife,
    private readonly captain: Captain,
    mouth: (id: string, out: Float32Array) => boolean,
  ) {
    this.shots = new Shots(routes.map, life.people, mouth);
  }

  /**
   * Has someone come to a room for the event; `chair`: it is led from the captain's chair there, so they
   * come to a place before it.
   */
  summon(who: string, room: string, chair: boolean): void {
    const seat = chair ? this.placeFor(who, room) : null;
    if (!seat) this.forget(who);
    this.life.summon(who, room, seat ?? undefined);
  }

  /** Lets them go again. */
  dismiss(who: string): void {
    this.forget(who);
    this.life.dismiss(who);
  }

  /** Everybody called stands before the captain's chair, and the captain sits in it: it can start. */
  gathered(called: readonly string[]): boolean {
    const { captain, life } = this;
    if (!captain.chair) return false;
    return called.every((who) => {
      const person = life.person(who);
      const at = this.placeFor(who, captain.at.place.id)?.at;
      return person?.settled && at && Math.hypot(person.x - at[0], person.y - at[1]) < THERE;
    });
  }

  /** Everyone to their places; `called` are the crew the event wants in this room. */
  set(called: readonly string[]): void {
    const { captain, life } = this;
    const { place, x, y, z } = captain.at;
    this.cast = [...called];
    this.speaker = null;
    this.spare = [];
    if (captain.chair) {
      if (!this.gathered(called))
        for (const who of called) {
          const seat = this.placeFor(who, place.id);
          if (seat) life.stage(who, place.id, seat.at, seat.yaw, true);
        }
      this.look();
      return;
    }
    const others = life.people.filter(
      (one) => one.space === place.id && !called.includes(one.member.id),
    );
    const grid = this.routes.grid(place);
    const stage =
      stageFor(place, grid, [x, y, z], called.length + 1, others) ??
      stageFor(place, grid, [x, y, z], called.length, others);
    if (stage) {
      captain.place(place, ...stage.at, stage.yaw, 2);
      called.forEach((id, i) => this.stand(id, stage.people[i]!));
      this.spare = stage.people.slice(called.length);
    }
    this.look();
  }

  /** Nobody speaks: the captain looks at all of them, and they at the captain. */
  look(): void {
    const { captain, shots } = this;
    const { chair } = captain;
    this.speaker = null;
    shots.wide(captain.eye, chair?.yaw ?? captain.yaw, chair !== null);
  }

  /** Someone says a line. True if they are in the room, and so on screen. */
  line(who: string | null, text: string, called: boolean): boolean {
    const { captain, life } = this;
    this.speaker = null;
    this.left = sayingTime(text);
    const person = who ? life.person(who) : undefined;
    if (who && person) {
      const here = () => person.space === captain.at.place.id;
      const spot = this.spare[0];
      if (!here() && called && spot) {
        this.spare.shift();
        this.stand(who, spot);
        this.cast.push(who);
      }
      const seen =
        here() &&
        person.pose !== 'lie' &&
        ((captain.chair !== null && this.shots.turnTo(who, captain.eye)) ||
          this.shots.close(who, captain.eye));
      if (seen) {
        this.speaker = who;
        return true;
      }
    }
    // A voice from elsewhere, or the narrator: what the captain sees meanwhile.
    this.look();
    return false;
  }

  /** Those who were let go are no longer there when the picture comes back. */
  recast(called: readonly string[]): void {
    for (const id of this.cast) if (!called.includes(id)) this.life.whisk(id);
    this.set(called.filter((id) => this.life.person(id)?.space === this.captain.at.place.id));
  }

  /** Once a frame: who looks where. */
  update(dt: number): void {
    const { life, captain, shots } = this;
    this.left -= dt;
    const me = captain.eye;
    const speaker = this.speaker ? life.person(this.speaker) : undefined;
    const present = new Set([...this.cast, ...(this.speaker ? [this.speaker] : [])]);
    for (const id of present) {
      const person = life.person(id);
      if (!person || person.space !== captain.at.place.id) continue;
      const to =
        speaker && person !== speaker
          ? { x: speaker.x, y: speaker.y, z: speaker.z + (speaker.pose === 'sit' ? 1.15 : 1.58) }
          : (shots.who === id && shots.eye) || me;
      life.attend(id, to, 1, person === speaker && this.left > 0);
    }
  }

  /** The scene is over: back to the captain's own eyes. */
  end(camera: PerspectiveCamera, blur: number): void {
    this.shots.ease(camera, 0.7, blur);
    this.shots.end();
    this.cast = [];
    this.spare = [];
    this.speaker = null;
  }

  /** Their place before the chair in a room: the one they have, or the first that is free. */
  private placeFor(who: string, room: string): { at: Spot3; yaw: number } | null {
    if (this.council?.room !== room) this.council = this.councilIn(room);
    const { council } = this;
    if (!council) return null;
    const { spots, taken, eye } = council;
    let n = taken.indexOf(who);
    if (n < 0) n = spots.findIndex((_, i) => !taken[i]);
    const at = spots[n];
    if (!at) return null;
    taken[n] = who;
    return { at, yaw: heading(at[0], at[1], eye.x, eye.y) };
  }

  private councilIn(room: string): Council | null {
    const { routes } = this;
    const place = routes.map.places.get(room);
    const chair = place && chairIn(place);
    const way = place?.gates.find((gate) => gate.kind !== 'pane');
    if (!chair || !way) return null;
    const spots = councilFor(chair, routes.grid(place), routes.inside(way, place));
    return { room, eye: chair.eye, spots, taken: [] };
  }

  private forget(who: string): void {
    const taken = this.council?.taken;
    const n = taken?.indexOf(who) ?? -1;
    if (n >= 0) taken![n] = null;
  }

  /** Another game begins: nobody has a place before the chair any more, and no view is on. */
  clear(): void {
    this.council = null;
    this.shots.end();
  }

  private stand(id: string, at: Spot3): void {
    const { x, y, place } = this.captain.at;
    this.life.stage(id, place.id, at, heading(at[0], at[1], x, y));
  }
}
