/**
 * The camera in a scene. Whoever speaks is seen close by, from about where the captain stands, as
 * if the captain looked only at them; for the rest it shows what is in front of the captain. From the
 * captain's chair it turns to whoever speaks instead, if their face shows from there. It also takes a
 * closer look at the displays on the bridge (closer.ts).
 * It breathes a little, closes in slowly, and glides back to the captain's own eyes at the end.
 */
import { Quaternion, Vector3, type PerspectiveCamera } from 'three';
import type { CrewView } from '../crew/life';
import { heading } from '../crew/spots';
import type { ShipMap } from '../ship/map';
import { clearBetween, type Eye } from '../ship/sight';

interface Shot {
  /** Whose face it follows; null: a fixed view. */
  readonly who: string | null;
  /** Where the camera is and what it looks at: x, height, y. */
  readonly eye: Vector3;
  readonly look: Vector3;
  /** Vertical field of view, degrees. */
  readonly view: number;
  /** How much the background blurs. */
  readonly blur: number;
}

const TURN = Math.PI / 180;
const CLOSE = { far: [1.15, 1.35, 0.98, 1.65], view: 30, blur: 1 };
const WIDE = { view: 47, blur: 0.25, focus: 4 };
/** From the chair: whom one turns to at all (metres away, degrees they are turned away), how much of them
 * shows (metres from top to bottom) and with what fields of view (degrees); and the view of them all. */
const SEATED = { far: 5, turned: 70, tall: 1.02, view: [14, 30], blur: 0.7, all: 57 } as const;
/** Degrees off the line to the captain that suit a face best, and how the camera drifts. */
const ASIDE = 9;
/** The lamp that brings out a face: how far to its side and above it, degrees. */
const LAMP = { aside: 48, up: 34 };
/** How far above the middle the face is, for the words below it: a share of half the picture. */
const RAISE = { talking: 0.2, choosing: 0.47 };
const DRIFT = 0.11;
const CREEP = 0.045;

export class Shots {
  private shot: Shot | null = null;
  private time = 0;
  private raise = RAISE.talking;
  /** Gliding from the last view into this one: how long it takes and how far along it is. */
  private glide = { long: 0, at: 0, eye: new Vector3(), turn: new Quaternion(), view: 50, blur: 0 };
  private readonly face = new Float32Array(3);
  private readonly steady = new Vector3();
  /** The lamp for the face in the picture: where the face is, the way to the lamp, how strong. */
  readonly lamp = { at: new Vector3(), from: new Vector3(), power: 0 };

  constructor(
    private readonly map: ShipMap,
    private readonly people: readonly CrewView[],
    /** Where someone's mouth is (x, height, y); false if they aren't on screen. */
    private readonly mouth: (id: string, out: Float32Array) => boolean,
  ) {}

  /** The camera's place while a shot is on, for whoever is to look into it. */
  get eye(): Eye | null {
    const at = this.shot?.eye;
    return at ? { x: at.x, y: at.z, z: at.y } : null;
  }

  /** Whose face shows. */
  get who(): string | null {
    return this.shot?.who ?? null;
  }

  /** Cuts to someone's face. False if there is no good view of them. */
  close(id: string, captain: Eye): boolean {
    const person = this.people.find((one) => one.member.id === id);
    const place = person && this.map.places.get(person.space);
    if (!person || !place) return false;
    const head = this.head(person);
    const eye = this.best(person, head, captain);
    if (!eye) return false;
    this.steady.copy(head);
    this.set({ who: id, eye, look: head, view: CLOSE.view, blur: CLOSE.blur });
    return true;
  }

  /** Turns to someone from where the captain sits. False if their face doesn't show from there. */
  turnTo(id: string, captain: Eye): boolean {
    const person = this.people.find((one) => one.member.id === id);
    const place = person && this.map.places.get(person.space);
    if (!person || !place) return false;
    const head = this.head(person);
    const eye = new Vector3(captain.x, captain.z, captain.y);
    const far = eye.distanceTo(head);
    const face = { x: head.x, y: head.z, z: head.y };
    const away = Math.abs(between(person.yaw, heading(face.x, face.y, captain.x, captain.y)));
    if (far > SEATED.far || away > SEATED.turned || !clearBetween(place, captain, face))
      return false;
    if (this.people.some((one) => one !== person && inTheWay(one, captain, face))) return false;
    const [least, most] = SEATED.view;
    const view = (2 * Math.atan(SEATED.tall / 2 / far)) / TURN;
    this.steady.copy(head);
    this.set({
      who: id,
      eye,
      look: head,
      view: Math.min(most, Math.max(least, view)),
      blur: SEATED.blur,
    });
    return true;
  }

  /** What is in front of the captain; from the chair everybody who stands before it. */
  wide(captain: Eye, yaw: number, seated = false): void {
    const eye = new Vector3(captain.x, captain.z, captain.y);
    const look = new Vector3(
      eye.x + Math.sin(yaw * TURN) * 2,
      eye.y - 0.24,
      eye.z - Math.cos(yaw * TURN) * 2,
    );
    this.set({ who: null, eye, look, view: seated ? SEATED.all : WIDE.view, blur: WIDE.blur });
  }

  /** A steady look straight at something: a display. */
  still(eye: Vector3, look: Vector3, view: number): void {
    this.set({ who: null, eye, look, view, blur: 0 });
  }

  /** The next change of view glides over this many seconds rather than cuts. */
  ease(camera: PerspectiveCamera, seconds: number, blur: number): void {
    const { glide } = this;
    glide.long = seconds;
    glide.at = 0;
    glide.eye.copy(camera.position);
    glide.turn.copy(camera.quaternion);
    glide.view = camera.fov;
    glide.blur = blur;
  }

  end(): void {
    this.shot = null;
  }

  /**
   * Aims the camera, which already stands at the captain's eyes with their field of view.
   * `choosing`: the captain's choices take up more room below the face. Returns how much to blur,
   * and how far away is sharp.
   */
  aim(camera: PerspectiveCamera, dt: number, choosing = false): { blur: number; focus: number } {
    this.time += dt;
    this.raise +=
      ((choosing ? RAISE.choosing : RAISE.talking) - this.raise) * (1 - Math.exp(-dt * 5));
    const { shot, glide } = this;
    let blur = 0;
    let focus = 3;
    let lamp = 0;
    if (shot) {
      const person = shot.who && this.people.find((one) => one.member.id === shot.who);
      // Follow the face, but not its every nod.
      if (person) this.steady.lerp(this.head(person), 1 - Math.exp(-dt * 2.5));
      const at = person ? this.steady : shot.look;
      focus = person ? shot.eye.distanceTo(at) : this.nearest(shot.eye, shot.look);
      const near = Math.min(1, this.time / 9);
      camera.position.lerpVectors(shot.eye, at, person ? near * CREEP : 0);
      AIM.copy(at);
      if (person) AIM.y -= focus * Math.tan((shot.view / 2) * TURN) * this.raise;
      camera.up.set(0, 1, 0);
      camera.lookAt(AIM);
      const t = this.time;
      camera.rotateY((Math.sin(t * 0.61) + Math.sin(t * 0.37 + 1)) * DRIFT * TURN);
      camera.rotateX((Math.sin(t * 0.53 + 2) + Math.sin(t * 0.29)) * DRIFT * TURN);
      camera.fov = shot.view;
      blur = shot.blur;
      if (person) {
        // From the side the face is turned to, so that the near cheek falls into soft shade.
        const back = heading(at.x, at.z, shot.eye.x, shot.eye.z);
        const side = between(back, person.yaw) < 0 ? -1 : 1;
        const yaw = (back + side * LAMP.aside) * TURN;
        const flat = Math.cos(LAMP.up * TURN);
        this.lamp.at.copy(at);
        this.lamp.from.set(Math.sin(yaw) * flat, Math.sin(LAMP.up * TURN), -Math.cos(yaw) * flat);
        lamp = 1;
      }
    }
    if (glide.at < glide.long) {
      glide.at += dt;
      const t = Math.min(1, glide.at / glide.long);
      const e = t * t * (3 - 2 * t);
      camera.position.lerpVectors(glide.eye, FROM.copy(camera.position), e);
      camera.quaternion.slerpQuaternions(glide.turn, TO.copy(camera.quaternion), e);
      camera.fov = glide.view + (camera.fov - glide.view) * e;
      blur = glide.blur + (blur - glide.blur) * e;
    }
    // Cuts change it at once; when the scene ends it fades with the glide.
    this.lamp.power = shot ? lamp : Math.max(0, this.lamp.power - dt * 1.5);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    return { blur, focus };
  }

  /** How far away the nearest person in a wide view is; without anyone, something across the room. */
  private nearest(eye: Vector3, look: Vector3): number {
    let least: number = WIDE.focus;
    const ahead = heading(eye.x, eye.z, look.x, look.z);
    for (const { x, y, z } of this.people) {
      const far = Math.hypot(x - eye.x, y - eye.z);
      if (far > least || Math.abs(z + 1.6 - eye.y) > 1) continue;
      if (Math.abs(between(ahead, heading(eye.x, eye.z, x, y))) < WIDE.view * 0.75) least = far;
    }
    return least;
  }

  private set(shot: Shot): void {
    this.shot = shot;
    this.time = 0;
  }

  /** The middle of someone's face; about where it should be if they aren't drawn yet. */
  private head(person: CrewView): Vector3 {
    if (this.mouth(person.member.id, this.face))
      return new Vector3(this.face[0], this.face[1]! + 0.03, this.face[2]);
    const up = person.pose === 'sit' ? 1.2 : person.pose === 'lie' ? 0.3 : 1.62;
    return new Vector3(person.x, person.z + up, person.y);
  }

  /** The best place for the camera round someone's face. */
  private best(person: CrewView, head: Vector3, captain: Eye): Vector3 | null {
    const place = this.map.place(person.space);
    const [x0, y0, z0, x1, y1, z1] = place.box;
    const face = { x: head.x, y: head.z, z: head.y };
    const toCaptain = heading(face.x, face.y, captain.x, captain.y);
    let best: Vector3 | null = null;
    let least = Infinity;
    for (let a = -80; a <= 80; a += 8) {
      const yaw = person.yaw + a;
      for (const far of CLOSE.far) {
        const x = face.x + Math.sin(yaw * TURN) * far;
        const y = face.y - Math.cos(yaw * TURN) * far;
        const z = Math.min(z1 - 0.2, Math.max(z0 + 0.4, face.z + 0.015));
        const off = Math.abs(between(yaw, toCaptain));
        const cost =
          Math.abs(off - ASIDE) / 30 +
          Math.max(0, Math.abs(a) - 35) / 22 +
          Math.abs(far - CLOSE.far[0]!) * 1.6;
        if (cost >= least) continue;
        if (x < x0 + 0.14 || x > x1 - 0.14 || y < y0 + 0.14 || y > y1 - 0.14) continue;
        const eye = { x, y, z };
        if (place.solids.some((box) => inside(box, eye, 0.1))) continue;
        if (!clearBetween(place, eye, face)) continue;
        if (this.people.some((one) => one !== person && inTheWay(one, eye, face))) continue;
        least = cost;
        best = new Vector3(x, z, y);
      }
    }
    return best;
  }
}

const AIM = new Vector3();
const FROM = new Vector3();
const TO = new Quaternion();

function inside(
  [x0, y0, z0, x1, y1, z1]: readonly [number, number, number, number, number, number],
  { x, y, z }: Eye,
  by: number,
): boolean {
  return x > x0 - by && x < x1 + by && y > y0 - by && y < y1 + by && z > z0 - by && z < z1 + by;
}

/** Someone else stands between the camera and the face, or right at the camera. */
function inTheWay(one: CrewView, from: Eye, to: Eye): boolean {
  if (Math.abs(one.z + 1 - from.z) > 1.6) return false;
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const long = Math.hypot(dx, dy);
  const t = ((one.x - from.x) * dx + (one.y - from.y) * dy) / (long * long);
  const k = Math.min(1, Math.max(0, t));
  return Math.hypot(one.x - from.x - dx * k, one.y - from.y - dy * k) < 0.36;
}

/** The short way round from one heading to another, degrees. */
function between(from: number, to: number): number {
  return ((((to - from) % 360) + 540) % 360) - 180;
}
