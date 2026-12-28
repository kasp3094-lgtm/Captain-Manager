/**
 * The captain, seen from inside: walks on the ship's floors and stairs, turns with the mouse, and
 * carries the camera at eye height with a trace of the sway of walking. Or sits in the captain's chair,
 * and only looks about.
 */
import type { PerspectiveCamera } from 'three';
import type { PlayerTuning } from '../content/balance';
import type { Chair } from '../ship/chair';
import type { Spot3 } from '../ship/grid';
import type { Ground, Round, Stand } from '../ship/ground';
import type { Place } from '../ship/map';
import type { Input, Steps } from './input';

const TURN = Math.PI / 180;
/** Just short of straight up or down. */
const MOST = 86;
/** Steps a second for each metre a second, and how far the head goes with them. */
const PACE = 0.72;
const SWAY = { up: 0.011, aside: 0.006 };
/** How far round, up and down one looks from a chair, degrees. */
const SEATED = { aside: 115, up: 50, down: 55 };

export class Captain {
  readonly at: Stand;
  /** Degrees: clockwise on the plan from starboard; and downwards. */
  yaw = 0;
  pitch = 0;
  /** Metres a second they are really moving. */
  speed = 0;
  /** Set by the player: how strongly the head sways (0 for none), and how fast the mouse turns. */
  sway = 1;
  sensitivity = 1;
  invert = false;
  private vx = 0;
  private vy = 0;
  /** Height of the eyes above the lowest deck: it follows the feet up steps, smoothly. */
  private height = 0;
  private stride = 0;
  private stepped = 0;
  /** The chair they sit in, if they do, and the floor beside it. */
  private seat: { readonly chair: Chair; readonly beside: Stand } | null = null;

  constructor(
    private readonly ground: Ground,
    private readonly tuning: PlayerTuning,
    start: Place,
    /** Called as a foot comes down. */
    private readonly onStep: (hurry: boolean) => void = () => {},
  ) {
    const [x0, y0, z0, x1, y1] = start.box;
    this.at = { x: (x0 + x1) / 2, y: (y0 + y1) / 2, z: z0, place: start };
  }

  /** Puts the captain somewhere at once. */
  place(place: Place, x: number, y: number, z: number, yaw: number, pitch = 0): void {
    this.seat = null;
    Object.assign(this.at, { place, x, y, z: this.ground.floor(place, x, y, z) ?? z });
    this.yaw = yaw;
    this.pitch = pitch;
    this.vx = this.vy = this.speed = 0;
    this.height = this.at.z + this.tuning.eyeHeight;
  }

  /** The chair they sit in. */
  get chair(): Chair | null {
    return this.seat?.chair ?? null;
  }

  /** Where their feet are, or would be if they got up. */
  get footing(): Stand {
    return this.seat?.beside ?? this.at;
  }

  /** Sits down in a chair; `beside`: the floor to get up to. */
  sit(chair: Chair, [x, y, z]: Spot3): void {
    const { place, eye, yaw } = chair;
    this.seat = { chair, beside: { place, x, y, z } };
    Object.assign(this.at, { place, x: eye.x, y: eye.y, z: chair.z });
    this.yaw = yaw;
    this.pitch = 0;
    this.vx = this.vy = this.speed = 0;
    this.height = eye.z;
  }

  /** Gets up, facing the way they look. */
  rise(): void {
    if (!this.seat) return;
    Object.assign(this.at, this.seat.beside);
    this.seat = null;
  }

  /** Turns towards somewhere on the plan. */
  face(x: number, y: number, pitch = 0): void {
    this.yaw = Math.atan2(x - this.at.x, -(y - this.at.y)) / TURN;
    this.pitch = pitch;
  }

  get eye(): { x: number; y: number; z: number } {
    return { x: this.at.x, y: this.at.y, z: this.height };
  }

  /** Which way they look, on the plan. */
  get ahead(): readonly [number, number] {
    return [Math.sin(this.yaw * TURN), -Math.cos(this.yaw * TURN)];
  }

  turn(dx: number, dy: number): void {
    const k = this.tuning.mouseSensitivity * this.sensitivity;
    this.yaw = (this.yaw + (dx * k) / TURN + 360) % 360;
    const down = ((this.invert ? -dy : dy) * k) / TURN;
    this.pitch = Math.max(-MOST, Math.min(MOST, this.pitch + down));
    if (!this.chair) return;
    const { aside, up, down: low } = SEATED;
    const off = ((((this.yaw - this.chair.yaw) % 360) + 540) % 360) - 180;
    this.yaw = this.chair.yaw + Math.max(-aside, Math.min(aside, off));
    this.pitch = Math.max(-up, Math.min(low, this.pitch));
  }

  update(dt: number, input: Input, others: readonly Round[] = []): void {
    this.turn(...input.turn());
    if (!this.seat) this.walk(dt, input.steps(), others);
  }

  /** One frame of walking. */
  walk(dt: number, steps: Steps, others: readonly Round[] = []): void {
    const { walkSpeed, runMultiplier, acceleration, radius, eyeHeight } = this.tuning;
    const [fx, fy] = this.ahead;
    const wx = fx * steps.ahead - fy * steps.aside;
    const wy = fy * steps.ahead + fx * steps.aside;
    const long = Math.hypot(wx, wy);
    const most = walkSpeed * (steps.hurry ? runMultiplier : 1) * (steps.ahead < 0 ? 0.75 : 1);
    const k = 1 - Math.exp(-acceleration * dt);
    this.vx += ((long ? wx / long : 0) * most - this.vx) * k;
    this.vy += ((long ? wy / long : 0) * most - this.vy) * k;
    const [x, y] = [this.at.x, this.at.y];
    if (Math.hypot(this.vx, this.vy) > 0.02)
      this.ground.walk(this.at, this.vx * dt, this.vy * dt, radius, others);
    else this.vx = this.vy = 0;
    const gone = Math.hypot(this.at.x - x, this.at.y - y);
    this.speed = dt > 0 ? gone / dt : 0;
    // A wall takes the speed out of whoever walks into it.
    if (dt > 0) {
      this.vx += ((this.at.x - x) / dt - this.vx) * 0.5;
      this.vy += ((this.at.y - y) / dt - this.vy) * 0.5;
    }
    this.height += (this.at.z + eyeHeight - this.height) * (1 - Math.exp(-dt * 12));
    this.stride += gone * PACE;
    if (Math.floor(this.stride) !== this.stepped) {
      this.stepped = Math.floor(this.stride);
      if (this.speed > 0.4) this.onStep(steps.hurry);
    }
  }

  /** Rides along with a floor that moves: the lift's. */
  ride(up: number): void {
    this.at.z += up;
    this.height += up;
  }

  /** Points the camera where the captain looks. */
  aim(camera: PerspectiveCamera): void {
    const much = Math.min(1, this.speed / this.tuning.walkSpeed) * this.sway;
    const up = -Math.abs(Math.sin(this.stride * Math.PI)) * SWAY.up * much;
    const aside = Math.cos(this.stride * Math.PI) * SWAY.aside * much;
    const [fx, fy] = this.ahead;
    camera.position.set(this.at.x - fy * aside, this.height + up, this.at.y + fx * aside);
    camera.rotation.set(-this.pitch * TURN, -this.yaw * TURN, 0, 'YXZ');
    camera.updateMatrixWorld(true);
  }
}
