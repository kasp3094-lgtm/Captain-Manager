/**
 * A scene as it is shown: the captain and whoever takes part are put in place while the picture
 * is dark, they look at whoever speaks, and the camera goes from face to face (shots.ts).
 */
import type { PerspectiveCamera } from 'three';
import { heading } from '../crew/spots';
import type { CrewLife } from '../crew/life';
import { stageFor } from '../crew/staging';
import type { Spot3 } from '../ship/grid';
import type { Routes } from '../ship/routes';
import type { Captain } from './captain';
import { Shots } from './shots';

/** Seconds a line takes to say. */
export const sayingTime = (text: string): number =>
  Math.min(9, Math.max(1.6, 0.9 + text.length * 0.052));

export class Scene {
  readonly shots: Shots;
  /** Those called to the room for the scene. */
  private cast: string[] = [];
  /** Places left in the arc for whoever joins later. */
  private spare: Spot3[] = [];
  /** Who says the line now, and for how long yet; null: nobody in the room. */
  private speaker: string | null = null;
  private left = 0;

  constructor(
    private readonly routes: Routes,
    private readonly life: CrewLife,
    private readonly captain: Captain,
    mouth: (id: string, out: Float32Array) => boolean,
  ) {
    this.shots = new Shots(routes.map, life.people, mouth);
  }

  /** Everyone to their places; `called` are the crew the event wants in this room. */
  set(called: readonly string[]): void {
    const { captain, life } = this;
    const { place, x, y, z } = captain.at;
    this.cast = [...called];
    this.speaker = null;
    const others = life.people.filter(
      (one) => one.space === place.id && !called.includes(one.member.id),
    );
    const grid = this.routes.grid(place);
    const stage =
      stageFor(place, grid, [x, y, z], called.length + 1, others) ??
      stageFor(place, grid, [x, y, z], called.length, others);
    this.spare = [];
    if (stage) {
      captain.place(place, ...stage.at, stage.yaw, 2);
      called.forEach((id, i) => this.stand(id, stage.people[i]!));
      this.spare = stage.people.slice(called.length);
    }
    this.shots.wide(captain.eye, captain.yaw);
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
      if (here() && person.pose !== 'lie' && this.shots.close(who, captain.eye)) {
        this.speaker = who;
        return true;
      }
    }
    // A voice from elsewhere, or the narrator: what the captain sees meanwhile.
    this.shots.wide(captain.eye, captain.yaw);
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

  private stand(id: string, at: Spot3): void {
    const { x, y, place } = this.captain.at;
    this.life.stage(id, place.id, at, heading(at[0], at[1], x, y));
  }
}
