/**
 * Plays the film a new game opens with (content/film.yaml), live: the game's own ships, rooms and crew
 * before a camera that goes its way, a chart and the orders, and what is written over them. What comes
 * next is fetched while something else is on screen; when it isn't there in time the film waits in the
 * dark for a moment rather than show half of it.
 */
import { Vector3 } from 'three';
import type { Film, InsideShot, OrbitAt, OutsideShot, PlanetAt } from '../content/film';
import type { Leg } from '../content/vessels';
import type { CrewLife } from '../crew/life';
import type { Crowd } from '../render/crowd';
import { Sheets } from '../render/displays/sheets';
import type { Outside } from '../render/outside';
import type { Eye } from '../ship/sight';
import {
  cueAt,
  cuesOf,
  fillFilm,
  lightAt,
  lineAt,
  mix,
  mix3,
  typedBy,
  wayAlong,
  type Cue,
  type FilmWords,
} from '../sim/film';
import { filmUi } from '../ui/state';
import type { World } from './world';

/** Seconds it waits for something that isn't there yet: until it says so, and until it goes on without. */
const SAY_SO = 0.8;
const GO_ON = 15;
/** Rooms further on in the film are fetched while there are no more than this many before them. */
const AHEAD = 6;

export class FilmPlayer {
  readonly cues: readonly Cue[];
  private words: FilmWords = { ship: '', captain: '', past: '' };
  /** Seconds since it began. */
  private now = 0;
  private on = -1;
  private held = 0;
  private playing = false;
  /** It stands still: for pictures of one moment. */
  private stay = false;
  private key = 0;
  private sheets: Sheets | null = null;
  /** How much shows of the picture, 0 to 1. */
  light = 0;

  constructor(
    private readonly film: Film,
    private readonly leg: Leg,
    private readonly world: World,
    private readonly crowd: Crowd,
    private readonly life: CrewLife,
  ) {
    this.cues = cuesOf(film);
  }

  get length(): number {
    return this.cues.at(-1)!.to;
  }

  /** Seconds since it began. */
  get time(): number {
    return this.now;
  }

  /** Whether it is through. */
  get over(): boolean {
    return this.playing && this.now >= this.length;
  }

  /** The shot that is on; null before the first one is there. */
  get cue(): Cue | null {
    return this.cues[this.on] ?? null;
  }

  /** What the picture is of: ships outside, a room aboard, or a chart or orders on a canvas. */
  get shows(): 'outside' | 'inside' | 'sheet' {
    const shot = this.cue?.shot;
    return shot?.inside ? 'inside' : shot?.outside ? 'outside' : 'sheet';
  }

  /** Has everything fetched that takes long: while the captain's file is being filled in. */
  prepare(): void {
    this.world.view.outside.prepare(
      this.film.shots.flatMap((shot) => shot.outside?.ships.map(({ model }) => model) ?? []),
    );
    this.lookAhead(0);
  }

  /** From the start, or from so many seconds into it. Everybody aboard is where they are at its time. */
  start(words: FilmWords, from = 0): void {
    this.words = words;
    this.now = from;
    this.on = -1;
    this.held = 0;
    this.light = 0;
    this.playing = true;
    this.stay = false;
    const { map } = this.world;
    for (const { inside } of this.film.shots)
      for (const { who, at, yaw } of inside?.people ?? [])
        this.life.stage(who, inside!.room, [...at, map.place(inside!.room).box[2]], yaw, true);
    this.prepare();
  }

  /** To another moment of it; `stay`: and no further. */
  jump(to: number, stay = false): void {
    this.now = Math.min(this.length - 0.01, Math.max(0, to));
    this.on = -1;
    this.stay = stay;
  }

  /** Leaves everything as it was before it. */
  stop(): void {
    this.playing = false;
    this.on = -1;
    this.world.view.also = [];
    this.crowd.also = [];
    this.home();
    filmUi.set({ line: null, sheet: null, waiting: false });
  }

  /** Where the chart and the orders are drawn (src/ui/FilmView.tsx); null once that has gone. */
  show(canvas: HTMLCanvasElement | null): void {
    this.sheets = canvas && new Sheets(canvas);
  }

  /** Moves on by so many real seconds: before the picture is aimed. */
  update(dt: number): void {
    if (!this.playing) return;
    const then = this.on < 0 || this.stay ? this.now : this.now + dt;
    const n = cueAt(this.cues, then);
    if (n !== this.on && then < this.length) {
      this.held += dt;
      if (!this.ready(n)) {
        this.light = 0;
        if (this.held > GO_ON) this.now = this.cues[n]!.to;
        else if (this.held > SAY_SO && !filmUi.get().waiting)
          filmUi.set({ ...filmUi.get(), line: null, waiting: true });
        return;
      }
      this.enter(n);
    }
    this.held = 0;
    this.now = then;
    const { shot, from } = this.cue!;
    const t = then - from;
    this.light = lightAt(shot, t);
    this.say(t);
  }

  /** Aims the camera, or both: the one aboard is where it is next needed, so that all is there by then. */
  aim(aspect: number): void {
    const cue = this.cue;
    if (!cue) return;
    const { shot, from } = cue;
    const t = this.now - from;
    const k = wayAlong(shot, t);
    if (shot.outside) aimOutside(this.world.view.outside, shot.outside, t, k, aspect);
    const next = shot.inside ?? this.cues[this.nextInside(this.on)]?.shot.inside;
    if (next) this.aimInside(next, shot.inside ? k : 0);
  }

  /** Draws the chart or the orders. */
  draw(): void {
    const cue = this.cue;
    const { sheets } = this;
    if (!cue || !sheets) return;
    const { shot, from } = cue;
    const t = this.now - from;
    if (shot.chart) sheets.chart(shot.chart, this.leg, this.words.ship, t, this.light);
    if (shot.orders) {
      const lines = shot.orders.map((line) => fillFilm(line, this.words));
      sheets.orders(lines, typedBy(lines, t), t, this.light);
    }
  }

  // ---- From shot to shot ----------------------------------------------------------------------

  private ready(n: number): boolean {
    const { shot } = this.cues[n]!;
    const { view } = this.world;
    if (shot.outside) return view.outside.prepare(shot.outside.ships.map(({ model }) => model));
    if (shot.inside) return view.ready(shot.inside.room) && this.crowd.ready(shot.inside.room);
    return true;
  }

  private enter(n: number): void {
    this.on = n;
    const { shot } = this.cues[n]!;
    const { view, captain, map } = this.world;
    if (shot.outside) view.outside.compose(shot.outside.ships);
    else this.home();
    // The captain, whom nobody sees, goes ahead: the ship is loaded round them.
    const next = this.cues[shot.inside ? n : this.nextInside(n)]?.shot.inside;
    if (next) {
      const place = map.place(next.room);
      const [x, y] = next.from.eye;
      captain.place(place, x, y, place.box[2], 270);
    }
    if (shot.inside) view.settle();
    this.lookAhead(n);
    const { orders, chart } = shot;
    filmUi.set({
      line: null,
      sheet: orders
        ? { kind: 'orders', text: orders.map((line) => fillFilm(line, this.words)).join(' ') }
        : chart
          ? {
              kind: 'chart',
              text: `${chart.names.all}, ${chart.names.ours}, ${chart.names.theirs}`,
            }
          : null,
      waiting: false,
    });
  }

  /** The number of the next shot aboard after shot `n`; none: past the end. */
  private nextInside(n: number): number {
    const next = this.cues.findIndex(({ shot }, i) => i > n && shot.inside);
    return next < 0 ? this.cues.length : next;
  }

  /** Has the rooms of the next shots fetched, and the people in them. */
  private lookAhead(n: number): void {
    const next = this.cues.slice(Math.max(0, n)).flatMap(({ shot }) => shot.inside ?? []);
    const soon = next.slice(0, AHEAD);
    const { map, view } = this.world;
    view.also = soon.map(({ room }) => room);
    this.crowd.also = soon.map(({ room, from: { eye } }): Eye => ({
      x: eye[0],
      y: eye[1],
      z: map.place(room).box[2] + eye[2],
    }));
  }

  /** The sky as it is where the game plays, for the bridge's displays. */
  private home(): void {
    const { outside } = this.world.view;
    outside.sky.show();
    outside.depth = 2500;
  }

  /** What is written over the picture. */
  private say(t: number): void {
    const line = lineAt(this.cue!.shot, t);
    const text = line && fillFilm(line.text, this.words);
    const now = filmUi.get().line;
    if (!text) {
      if (now) filmUi.set({ ...filmUi.get(), line: null });
    } else if (now?.of !== line)
      filmUi.set({
        ...filmUi.get(),
        line: {
          key: ++this.key,
          of: line,
          text,
          seconds: line.to - line.from,
          since: t - line.from,
        },
      });
  }

  private aimInside({ room, from, to = from, blur, focus, light }: InsideShot, k: number): void {
    const { camera, map, post } = this.world;
    const floor = map.place(room).box[2];
    const at = (a: readonly [number, number, number], b: readonly [number, number, number]) => {
      const [x, y, up] = mix3(a, b, k);
      return [x, floor + up, y] as const;
    };
    camera.position.set(...at(from.eye, to.eye));
    camera.up.set(0, 1, 0);
    camera.lookAt(...at(from.look, to.look));
    camera.fov = mix(from.view, to.view, k);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    post.blur = blur;
    post.focus = focus;
    this.world.open = light;
  }
}

const TURN = Math.PI / 180;

/** Which way a camera at this yaw and pitch looks: there the planet's middle is. */
function wayTo({ yaw, pitch }: PlanetAt): Vector3 {
  const flat = Math.cos(pitch * TURN);
  return new Vector3(
    Math.sin(yaw * TURN) * flat,
    -Math.sin(pitch * TURN),
    -Math.cos(yaw * TURN) * flat,
  );
}

/**
 * The ships of a shot, the sky behind them and the camera, `t` seconds into it, when the camera has gone
 * `k` of its way. The ships have to be in the picture already (Outside.compose).
 */
export function aimOutside(
  outside: Outside,
  shot: OutsideShot,
  t: number,
  k: number,
  aspect: number,
): void {
  const { from, to = from, planet, planetTo = planet, belt, fill, depth } = shot;
  outside.moveTo(t);
  outside.fill = fill;
  outside.depth = depth;
  outside.shift.set(0, 0);
  if (planet && planetTo) {
    const now: PlanetAt = {
      yaw: mix(planet.yaw, planetTo.yaw, k),
      pitch: mix(planet.pitch, planetTo.pitch, k),
      far: mix(planet.far, planetTo.far, k),
    };
    outside.sky.show({ way: wayTo(now), far: now.far }, belt);
  } else outside.sky.show(null, belt);
  const { orbit } = outside;
  for (const name of ['yaw', 'pitch', 'far', 'view'] as const satisfies readonly (keyof OrbitAt)[])
    orbit[name] = mix(from[name], to[name], k);
  orbit.at.splice(0, 3, ...mix3(from.at, to.at, k));
  outside.aim(aspect);
}
