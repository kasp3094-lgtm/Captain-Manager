/**
 * The ships outside, shown to the captain (src/render/outside.ts): on the tablet's ship page and on the
 * decision screen. The camera turns slowly round them until the captain takes hold of it, comes closer to
 * a part, keeps to the free part of the page, and says where things show, for the labels over the picture.
 */
import type { Outside, Placed } from '../render/outside';

/** Something to label: a point on one of the ships, metres aft of its bow, up and to port; null: the ship
 * as a whole. */
export interface Point {
  readonly id: string;
  readonly ship: number;
  readonly at: readonly [number, number, number] | null;
}

/** From where to look: round `at` (metres), with `wide` metres across the free part of the page. */
export interface View {
  readonly yaw: number;
  readonly pitch: number;
  readonly wide: number;
  readonly at: readonly [number, number, number];
}

/** Where a point shows: shares of the window from its top left corner. */
export interface ShownAt {
  readonly id: string;
  readonly x: number;
  readonly y: number;
  /** Behind the hull. */
  readonly hidden: boolean;
  /** For a whole ship: the part of the window it takes up, left, top, right and bottom. */
  readonly box: readonly [number, number, number, number] | null;
}

/** By itself it goes round this many degrees a second, and again so many seconds after it was let go; or it
 * sways so many degrees to either side, once in so many seconds. */
const TURNING = 2.5;
const REST = 8;
const SWAY = { wide: 5, long: 48 };
/** Vertical field of view, degrees: from far off, so that nothing looks bent. */
const VIEW = 26;
const NEAREST = 0.22;
const FARTHEST = 1.7;

export class Showcase {
  private home: View = { yaw: 40, pitch: 14, wide: 120, at: [0, 0, 0] };
  private want: View = this.home;
  private readonly now = { yaw: 0, pitch: 0, wide: 120, at: [0, 0, 0] as [number, number, number] };
  private points: readonly Point[] = [];
  private zoomed = 1;
  private alone = 0;
  private turning = true;
  private time = 0;
  /** The free part of the page: its middle and its size, in shares of the window. */
  private readonly free = { x: 0.5, y: 0.5, w: 1, h: 1 };

  constructor(readonly outside: Outside) {}

  /**
   * Puts ships in the picture. `turning`: whether the camera goes round them by itself or only sways;
   * `fill`: how much of their dark side shows (outside.ts).
   */
  show(
    ships: readonly Placed[],
    home: View,
    points: readonly Point[],
    { turning = true, fill = 0.4 } = {},
  ): void {
    this.outside.compose(ships);
    this.outside.fill = fill;
    this.points = points;
    this.home = this.want = home;
    this.turning = turning;
    this.zoomed = 1;
    this.alone = REST;
    this.time = 0;
    Object.assign(this.now, { ...home, at: [...home.at] });
  }

  /** The ships are there to be seen. */
  get ready(): boolean {
    return this.outside.complete;
  }

  /** The captain's hand on it: degrees round and up. */
  turn(yaw: number, pitch: number): void {
    const { want } = this;
    this.want = {
      ...want,
      yaw: want.yaw + yaw,
      pitch: Math.min(80, Math.max(-80, want.pitch + pitch)),
    };
    this.alone = 0;
  }

  /** Closer (more than 1) or farther. */
  zoom(by: number): void {
    this.zoomed = Math.min(1 / NEAREST, Math.max(1 / FARTHEST, this.zoomed * by));
    this.alone = 0;
  }

  /** Looks at something in particular; null: back to all of it. */
  look(view: View | null): void {
    this.want = view ?? this.home;
    this.zoomed = 1;
    this.alone = view ? -Infinity : REST;
  }

  /** The part of the window the ships have to themselves: its edges in shares of the window. */
  frame(left: number, top: number, right: number, bottom: number): void {
    const { free } = this;
    free.x = (left + right) / 2;
    free.y = (top + bottom) / 2;
    free.w = Math.max(0.1, right - left);
    free.h = Math.max(0.1, bottom - top);
  }

  /** Once a frame, before the picture is taken; `aspect` is the window's width against its height. */
  update(dt: number, aspect: number): void {
    const { now, outside, free } = this;
    this.alone += dt;
    this.time += dt;
    if (this.turning && this.alone > REST)
      this.want = { ...this.want, yaw: this.want.yaw + TURNING * dt };
    const { want } = this;
    const k = 1 - Math.exp(-dt * 4.5);
    now.yaw += (want.yaw - now.yaw) * k;
    now.pitch += (want.pitch - now.pitch) * k;
    now.wide += (want.wide / this.zoomed - now.wide) * k;
    for (let i = 0; i < 3; i++) now.at[i]! += (want.at[i]! - now.at[i]!) * k;
    // Far enough away for it to fit into the free part of the page, however narrow or low that is.
    const half = Math.tan((VIEW / 2) * (Math.PI / 180)) * 2;
    const far = Math.max(now.wide / (half * aspect * free.w), (now.wide * 0.42) / (half * free.h));
    const sway = this.turning ? 0 : Math.sin((this.time / SWAY.long) * Math.PI * 2) * SWAY.wide;
    Object.assign(outside.orbit, { yaw: now.yaw + sway, pitch: now.pitch, far, view: VIEW });
    outside.orbit.at.splice(0, 3, ...now.at);
    outside.shift.set(free.x - 0.5, 0.5 - free.y);
    outside.aim(aspect);
  }

  /** The short way to a heading from where the camera is. */
  nearest(yaw: number): number {
    const off = ((((yaw - this.want.yaw) % 360) + 540) % 360) - 180;
    return this.want.yaw + off;
  }

  marks(): ShownAt[] {
    const out: ShownAt[] = [];
    for (const { id, ship, at } of this.points) {
      const on = at ?? this.outside.middleOf(ship);
      const point = on && this.outside.onShip(ship, on);
      const spot = point && this.outside.project([point.x, point.y, point.z]);
      const hidden = at !== null && this.outside.hides(ship, at);
      const box = at === null ? this.outside.boundsOf(ship) : null;
      if (spot) out.push({ id, x: spot[0], y: spot[1], hidden, box });
    }
    return out;
  }
}

/** A good place to look at a part of a ship from: its own side, a little from ahead, from above or below
 * if that is where it sits. `middle` is the ship's own middle [aft, up, port]. */
export function viewOf(
  [aft, up, port]: readonly [number, number, number],
  middle: readonly [number, number, number],
  high: readonly [number, number],
  wide: number,
  nearest: (yaw: number) => number,
): View {
  const side = Math.abs(port) > 3;
  const stern = aft > middle[0] * 1.75;
  const yaw = stern ? 305 : side ? (port > 0 ? 28 : 152) : nearest(38);
  const pitch = up > high[1] ? 26 : up < high[0] ? -24 : 10;
  // Not quite in the middle of the picture: some of the ship round it says where it is.
  const share = 0.8;
  return {
    yaw: nearest(yaw),
    pitch,
    wide,
    at: [(aft - middle[0]) * share, (up - middle[1]) * share, (port - middle[2]) * share],
  };
}
