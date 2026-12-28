/**
 * Everything the player hears. The ship's sounds follow the captain from room to room; doors and
 * steps come from where they are; scenes, ship-wide calls, the opening film's music and the interface
 * follow the same stores that the interface draws from. What people say is only read, never heard.
 * Browsers allow sound only after the first key or click, so nothing is made before that.
 */
import { CHANCE, STEADY, type Sounds } from '../content/sounds';
import type { CrewLife } from '../crew/life';
import { settings } from '../play/settings';
import type { Noises } from '../play/world';
import type { Gate, Place, ShipMap } from '../ship/map';
import { eventUi, filmUi, gameUi } from '../ui/state';
import { Band } from './band';
import { Desk } from './desk';
import { EARSHOT, hear, mixOf, type At, type Heard, type Mix } from './mix';
import { Music } from './music';
import { Steady } from './steady';
import { ARRIVED, CHANCES, PIPE, UI, door, machine, step, type Ui } from './strikes';

/** The captain's ears. */
export interface Ear extends At {
  readonly place: Place;
  /** Degrees. */
  readonly yaw: number;
}

/** Right at the ear, and all around. */
const HERE: Heard = { gain: 1, pan: 0, cut: 18000 };
/** Metres from one footfall to the next. */
const STRIDE = { walk: 0.74, run: 1.15 };
/** Before the game: the title screen, and the file a new captain fills in. */
const BEFORE = new Set(['title', 'file']);
/** Seconds the title's music goes on for after taking command. */
const AFTER_TITLE = 34;

/** What only exists once there is sound. */
interface Rig {
  readonly context: AudioContext;
  readonly desk: Desk;
  readonly steady: Steady;
  readonly music: Music;
  readonly band: Band;
  readonly lift: { readonly hum: GainNode; readonly pitch: OscillatorNode };
}

export class Sound {
  private rig: Rig | null = null;
  private ear: Ear | null = null;
  private mix: Mix | null = null;
  /** Seconds until each of the now-and-then sounds is heard again. */
  private readonly wait = new Map<string, number>();
  /** Metres walked since the last footfall, by crew id. */
  private readonly walked = new Map<string, number>();
  private readonly seen = {
    ...{ mode: '', line: -1, notice: -1, toast: -1, call: -1, choices: false },
    ...{ piece: 0, hits: 0 },
  };

  constructor(
    private readonly life: CrewLife,
    private readonly map: ShipMap,
    private readonly levels: Sounds,
  ) {
    for (const kind of ['pointerdown', 'keydown'] as const)
      addEventListener(kind, this.wake, { capture: true });
    document.addEventListener('click', (event) => {
      if (event.target instanceof Element && event.target.closest('button, [type=radio]'))
        this.ui('tap');
    });
    document.addEventListener('visibilitychange', () => {
      const { context } = this.rig ?? {};
      if (document.visibilityState === 'hidden') void context?.suspend();
      else void context?.resume();
    });
    settings.subscribe(this.volumes);
    gameUi.subscribe(this.onGame);
    eventUi.subscribe(this.onScene);
    filmUi.subscribe(this.onFilm);
  }

  /** The captain's own steps, doors and the lift: the world calls these. */
  readonly noises: Noises = {
    step: (hurry) => {
      const { rig, mix } = this;
      if (!rig) return;
      const foot = rig.desk.outlet({ ...HERE, gain: 0.85 }, 'effects', 0.5);
      rig.desk.strike(step(Math.random, mix?.soft ?? false, hurry), foot);
    },
    door: (gate, opening) =>
      this.from(this.nearSide(gate), gate, (desk, out) => {
        desk.strike(door(Math.random, opening), out);
      }),
    lift: (moving) => {
      const { rig } = this;
      if (!rig) return;
      const { desk, lift } = rig;
      const aboard = this.ear?.place.kind === 'lift';
      lift.hum.gain.setTargetAtTime(moving ? (aboard ? 0.16 : 0.03) : 0, desk.now, 0.25);
      lift.pitch.frequency.setTargetAtTime(moving ? 71 : 44, desk.now, 0.45);
      if (moving) return;
      const out = desk.outlet({ ...HERE, gain: aboard ? 1 : 0.35 }, 'effects');
      desk.strike(ARRIVED, out);
    },
    machine: ({ beat, room, ...where }) =>
      this.from(room, where, (desk, out) => desk.strike(machine(Math.random, beat), out)),
  };

  /** Once a frame. `alive` is how much time passes for the crew (0 while the game waits); no `ear`: nothing
   * of the ship is heard, only music. */
  update(alive: number, ear: Ear | null): void {
    const moved = ear?.place !== this.ear?.place;
    if (moved) this.mix = ear && mixOf(ear.place, this.levels);
    this.ear = ear;
    const { rig } = this;
    if (!rig) return;
    if (moved) this.enter();
    rig.music.update();
    rig.band.update();
    if (alive <= 0) return;
    this.chances(alive);
    this.steps(alive);
  }

  // ---- Starting up ----------------------------------------------------------------------------

  private readonly wake = (): void => {
    if (this.rig) {
      if (this.rig.context.state === 'suspended') void this.rig.context.resume();
      return;
    }
    if (typeof AudioContext === 'undefined') return;
    const context = new AudioContext({ latencyHint: 'interactive' });
    const desk = new Desk(context);
    const hum = new GainNode(context, { gain: 0 });
    const pitch = new OscillatorNode(context, { type: 'sawtooth', frequency: 44 });
    pitch
      .connect(new BiquadFilterNode(context, { type: 'lowpass', frequency: 300 }))
      .connect(hum)
      .connect(desk.channels.effects);
    pitch.start();
    this.rig = {
      context,
      desk,
      steady: new Steady(desk, desk.channels.ambience),
      music: new Music(desk, desk.channels.music),
      band: new Band(desk, desk.channels.music),
      lift: { hum, pitch },
    };
    this.volumes();
    this.enter();
    this.seen.mode = '';
    this.seen.hits = filmUi.get().score?.hits ?? 0;
    this.onGame();
    this.onFilm();
  };

  private readonly volumes = (): void => {
    const { volume, ambience, effects, music } = settings.get();
    this.rig?.desk.volumes(volume, { ambience, effects, music });
  };

  /** Into another room: its own sounds come up, the last one's die away. */
  private enter(): void {
    const { rig, mix } = this;
    if (!rig) return;
    for (const name of STEADY) rig.steady.set(name, mix?.steady[name] ?? 0);
    if (!mix) return;
    rig.desk.ring(mix.size);
    for (const name of CHANCE) this.wait.set(name, this.pause(name) * Math.random());
  }

  // ---- The room -------------------------------------------------------------------------------

  /** Seconds until a now-and-then sound is due again. */
  private pause(name: (typeof CHANCE)[number]): number {
    const level = this.mix?.chance[name] ?? 0;
    if (level === 0) return Infinity;
    const { every } = CHANCES[name];
    if (name === 'monitor') return every;
    return (every / level) * (0.35 + 1.3 * Math.random());
  }

  private chances(dt: number): void {
    const { rig, mix, ear } = this;
    if (!rig || !mix || !ear) return;
    for (const name of CHANCE) {
      const left = (this.wait.get(name) ?? Infinity) - dt;
      this.wait.set(name, left);
      if (left > 0) continue;
      this.wait.set(name, this.pause(name));
      const level = 0.45 + 0.55 * mix.chance[name];
      const heard = this.chanceHeard(name, ear);
      const out = rig.desk.outlet({ ...heard, gain: heard.gain * level }, 'ambience', 0.9);
      rig.desk.strike(CHANCES[name].make(Math.random), out);
    }
  }

  /** The hull creaks all around, pipes and hatches are behind a bulkhead, the rest is in the room. */
  private chanceHeard(name: (typeof CHANCE)[number], ear: Ear): Heard {
    if (name === 'creak') return HERE;
    if (name === 'knocks')
      return { gain: 0.35 + Math.random() * 0.4, pan: Math.random() * 1.6 - 0.8, cut: 900 };
    return hear(ear, ear.yaw, this.somewhere(ear.place), true);
  }

  private somewhere({ box: [x0, y0, z0, x1, y1] }: Place): At {
    const { ear } = this;
    // In a long passage, not too far off.
    const near = (a: number, b: number, at: number) =>
      Math.min(b, Math.max(a, at + (Math.random() - 0.5) * 14));
    return { x: near(x0, x1, ear!.x), y: near(y0, y1, ear!.y), z: z0 + 1 + Math.random() };
  }

  /** The crew's footsteps. */
  private steps(dt: number): void {
    const { ear, rig } = this;
    if (!ear || !rig) return;
    for (const one of this.life.people) {
      const { id } = one.member;
      if (one.speed < 0.3) {
        this.walked.delete(id);
        continue;
      }
      const run = one.pose === 'run' || one.speed > 2.4;
      const far = (this.walked.get(id) ?? Math.random() * STRIDE.walk) + one.speed * dt;
      const stride = run ? STRIDE.run : STRIDE.walk;
      this.walked.set(id, far % stride);
      if (far < stride || Math.abs(one.z - ear.z) > 2.6) continue;
      if (Math.hypot(one.x - ear.x, one.y - ear.y) > EARSHOT * 0.7) continue;
      const place = this.map.places.get(one.space);
      const soft = place ? mixOf(place, this.levels).soft : false;
      this.from(one.space, one, (desk, out) => {
        desk.strike(step(Math.random, soft, run), out, 0.6);
      });
    }
  }

  // ---- The interface, scenes and calls --------------------------------------------------------

  private readonly onGame = (): void => {
    const { rig, seen } = this;
    if (!rig) return;
    const { mode, toast, call } = gameUi.get();
    if (mode !== seen.mode) {
      const before = seen.mode;
      seen.mode = mode;
      rig.desk.close(mode === 'paused');
      if (BEFORE.has(mode)) rig.music.play(3600);
      else if (BEFORE.has(before) || before === '') {
        rig.music.stop();
        if (mode === 'playing') rig.music.play(AFTER_TITLE);
      }
      if (mode === 'pad') this.ui('open');
      else if (before === 'pad') this.ui('shut');
    }
    if (toast && toast.key !== seen.toast) {
      seen.toast = toast.key;
      this.ui('saved');
    }
    if (call && call.key !== seen.call) {
      seen.call = call.key;
      const out = rig.desk.outlet({ ...HERE, gain: 0.8 }, 'effects', 0.5);
      rig.desk.strike(PIPE, out);
    }
  };

  /** The film's music: another piece, a stroke, or no more of it. */
  private readonly onFilm = (): void => {
    const { rig, seen } = this;
    if (!rig) return;
    const { key: piece = 0, mood, hits = seen.hits } = filmUi.get().score ?? {};
    if (piece !== seen.piece) {
      if (mood) rig.band.play(mood);
      else rig.band.stop();
    }
    if (hits > seen.hits) rig.band.hit();
    seen.piece = piece;
    seen.hits = hits;
  };

  private readonly onScene = (): void => {
    const { seen } = this;
    const { lines, notices, choices, outcome } = eventUi.get();
    const line = lines.at(-1);
    if (line && line.key !== seen.line) {
      seen.line = line.key;
      if (line.captain) this.ui('order');
      else if (line.speaker?.away) this.ui('radio');
    }
    const notice = notices.at(-1);
    if (notice && notice.key > seen.notice) {
      seen.notice = notice.key;
      this.ui(notice.tone === 'up' ? 'good' : notice.tone === 'down' ? 'bad' : 'known');
    }
    if ((choices !== null) !== seen.choices) {
      seen.choices = choices !== null;
      if (choices) this.ui('ready');
    }
    if (outcome && seen.line !== -1) {
      seen.line = -1;
      this.ui('outcome');
    }
  };

  ui(kind: Ui): void {
    const { rig } = this;
    if (rig) rig.desk.strike(UI[kind], rig.desk.channels.effects);
  }

  // ---- Where from -----------------------------------------------------------------------------

  /** Plays something that is somewhere, if the captain is near enough to hear it. */
  private from(space: string, source: At, play: (desk: Desk, out: AudioNode) => void): void {
    const { ear, rig } = this;
    if (!ear || !rig) return;
    const heard = hear(ear, ear.yaw, at(source), space === ear.place.id);
    if (heard.gain < 0.02) return;
    play(rig.desk, rig.desk.outlet(heard, 'effects', 0.7));
  }

  /** A doorway belongs to both its rooms: the captain's, if it is one of them. */
  private nearSide({ a, b }: Gate): string {
    return this.ear?.place.id === b ? b : a;
  }
}

const at = ({ x, y, z }: At): At => ({ x, y, z });
