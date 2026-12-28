/**
 * Everything the player hears. The ship's sounds follow the captain from room to room; doors,
 * steps and voices come from where they are; scenes, ship-wide calls and the interface follow the
 * same stores that the interface draws from. Browsers allow sound only after the first key or
 * click, so nothing is made before that.
 */
import { CHANCE, STEADY, type Sounds } from '../content/sounds';
import type { CrewLife, CrewView } from '../crew/life';
import type { SpokenLine } from '../crew/chatter';
import { settings } from '../play/settings';
import { sayingTime } from '../play/scene';
import type { Noises } from '../play/world';
import type { Gate, Place, ShipMap } from '../ship/map';
import { eventUi, gameUi } from '../ui/state';
import { Desk, type Outlet } from './desk';
import { EARSHOT, hear, mixOf, syllables, type At, type Heard, type Mix } from './mix';
import { Music } from './music';
import { Steady } from './steady';
import { ARRIVED, CHANCES, PIPE, SPEAKER, UI, door, step, type Ui } from './strikes';
import { chat, murmur, radio, throatOf, type Talk, type Throat } from './voice';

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
/** Voices murmuring in the background at once, and how loud they are next to a line on screen. */
const CROWD = { most: 3, level: 0.34, reach: 9 };
const VOICE = 0.7;
/** Seconds between two voices far off on the radio, and two calls on the loudspeakers, at level 1. */
const EVERY = { radio: 15, speaker: 55 };
/** Seconds the title's music goes on for after taking command. */
const AFTER_TITLE = 34;

/** What only exists once there is sound. */
interface Rig {
  readonly context: AudioContext;
  readonly desk: Desk;
  readonly steady: Steady;
  readonly music: Music;
  readonly radio: AudioNode;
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
  private said: { readonly talk: Talk; readonly who: CrewView | null; outlet: Outlet } | null =
    null;
  private saidKey = -1;
  private readonly crowd: Talk[] = [];
  private nextChat = 0;
  private readonly seen = { mode: '', line: -1, notice: -1, toast: -1, call: -1, choices: false };

  constructor(
    private readonly life: CrewLife,
    private readonly map: ShipMap,
    private readonly levels: Sounds,
  ) {
    for (const kind of ['pointerdown', 'keydown'] as const)
      addEventListener(kind, this.wake, { capture: true });
    document.addEventListener('click', (event) => {
      if (event.target instanceof Element && event.target.closest('button')) this.ui('tap');
    });
    document.addEventListener('visibilitychange', () => {
      const { context } = this.rig ?? {};
      if (document.visibilityState === 'hidden') void context?.suspend();
      else void context?.resume();
    });
    settings.subscribe(this.volumes);
    gameUi.subscribe(this.onGame);
    eventUi.subscribe(this.onScene);
  }

  /** The captain's own steps, doors and the lift: the world calls these. */
  readonly noises: Noises = {
    step: (hurry) => {
      const { rig, mix } = this;
      if (!rig) return;
      const foot = rig.desk.outlet({ ...HERE, gain: 0.85 }, 'effects', 0.5);
      rig.desk.strike(step(Math.random, mix?.soft ?? false, hurry), foot.in);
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
      desk.strike(ARRIVED, out.in);
    },
  };

  /** Once a frame. `alive` is how much time passes for the crew (0 while the game waits). */
  update(alive: number, ear: Ear, line: SpokenLine | null): void {
    if (ear.place !== this.ear?.place) this.mix = mixOf(ear.place, this.levels);
    const moved = ear.place !== this.ear?.place;
    this.ear = ear;
    const { rig } = this;
    if (!rig) return;
    if (moved) this.enter();
    rig.music.update();
    this.follow(line);
    if (alive <= 0) return;
    this.chances(alive);
    this.steps(alive);
    this.crowded(alive);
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
      radio: radio(desk, desk.outlet({ ...HERE, gain: 0.8 }, 'voices', 0.25).in),
      lift: { hum, pitch },
    };
    this.volumes();
    this.enter();
    this.seen.mode = '';
    this.onGame();
  };

  private readonly volumes = (): void => {
    const { volume, ambience, effects, voices, music } = settings.get();
    this.rig?.desk.volumes(volume, { ambience, effects, voices, music });
  };

  /** Into another room: its own sounds come up, the last one's die away. */
  private enter(): void {
    const { rig, mix } = this;
    if (!rig || !mix) return;
    for (const name of STEADY) rig.steady.set(name, mix.steady[name]);
    rig.desk.ring(mix.size);
    for (const name of CHANCE) this.wait.set(name, this.pause(name) * Math.random());
  }

  // ---- The room -------------------------------------------------------------------------------

  /** Seconds until a now-and-then sound is due again. */
  private pause(name: (typeof CHANCE)[number]): number {
    const level = this.mix?.chance[name] ?? 0;
    if (level === 0) return Infinity;
    const every = name === 'radio' || name === 'speaker' ? EVERY[name] : CHANCES[name].every;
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
      // Nobody talks over a call to the captain.
      if (name === 'speaker' && this.said) continue;
      const heard = this.chanceHeard(name, ear);
      const out = rig.desk.outlet({ ...heard, gain: heard.gain * level }, 'ambience', 0.9);
      if (name === 'speaker') this.announce(rig.desk, out.in);
      else if (name === 'radio')
        murmur(rig.desk, anybody(), chat(Math.random), radio(rig.desk, out.in), 0.3);
      else rig.desk.strike(CHANCES[name].make(Math.random), out.in);
    }
  }

  /** The hull creaks all around, pipes and hatches are behind a bulkhead, the rest is in the room. */
  private chanceHeard(name: (typeof CHANCE)[number], ear: Ear): Heard {
    if (name === 'creak') return HERE;
    if (name === 'knocks')
      return { gain: 0.35 + Math.random() * 0.4, pan: Math.random() * 1.6 - 0.8, cut: 900 };
    const above = { ...this.somewhere(ear.place), z: ear.place.box[2] + 2.4 };
    return hear(ear, ear.yaw, name === 'speaker' ? above : this.somewhere(ear.place), true);
  }

  /** Somebody is wanted somewhere: two tones and a voice, on loudspeakers that have seen better days. */
  private announce(desk: Desk, out: AudioNode): void {
    desk.strike(SPEAKER, out);
    let at = 1.1;
    const said = Array.from({ length: 2 + Math.floor(Math.random() * 2) }, () => {
      const words = chat(Math.random).map((one) => ({ ...one, at: one.at + at }));
      const last = words.at(-1)!;
      at = last.at + last.long + 0.4;
      return words;
    });
    murmur(desk, anybody(), said.flat(), radio(desk, out), 0.42);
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

  /** People talking among themselves in the room: at table, off duty. */
  private crowded(dt: number): void {
    const { ear, rig, crowd } = this;
    if (!ear || !rig) return;
    this.nextChat -= dt;
    if (this.nextChat > 0) return;
    this.nextChat = 0.35 + Math.random() * 0.9;
    for (let i = crowd.length - 1; i >= 0; i--)
      if (crowd[i]!.until < rig.desk.now) crowd.splice(i, 1);
    const near = this.life.people.filter(
      (one) =>
        one.space === ear.place.id &&
        (one.activity === 'eat' || one.activity === 'leisure') &&
        one.pose !== 'lie' &&
        one.settled &&
        one !== this.said?.who &&
        Math.hypot(one.x - ear.x, one.y - ear.y) < CROWD.reach,
    );
    // Nobody talks to an empty room.
    if (near.length < 2 || crowd.length >= Math.min(CROWD.most, near.length / 2)) return;
    if (Math.random() > near.length / 9) return;
    const one = near[Math.floor(Math.random() * near.length)]!;
    const heard = hear(ear, ear.yaw, { ...at(one), z: one.z + 1.3 }, true);
    const out = rig.desk.outlet(heard, 'voices', 0.8);
    crowd.push(murmur(rig.desk, throat(one), chat(Math.random), out.in, CROWD.level * VOICE));
  }

  // ---- Someone says something -----------------------------------------------------------------

  /** The line over someone's head: their voice comes from where they are. */
  private follow(line: SpokenLine | null): void {
    const { ear, said } = this;
    if (!ear) return;
    if (said?.who) said.outlet.move(this.heardFrom(said.who));
    if (gameUi.get().mode !== 'playing') return;
    if (!line) {
      if (said) this.hush();
      return;
    }
    if (line.key === this.saidKey) return;
    this.saidKey = line.key;
    this.say(line.speaker, line.text);
  }

  private say(who: CrewView, text: string, close = false): void {
    const { rig } = this;
    if (!rig) return;
    this.hush();
    const heard = close ? { ...HERE, gain: 0.9 } : this.heardFrom(who);
    const outlet = rig.desk.outlet(heard, 'voices', close ? 0.4 : 0.8);
    const parts = syllables(text, sayingTime(text) * 0.9);
    this.said = {
      talk: murmur(rig.desk, throat(who), parts, outlet.in, VOICE),
      who: close ? null : who,
      outlet,
    };
  }

  /** A voice over the intercom or the radio. */
  private sayAway(name: string, who: CrewView | undefined, text: string, after = 0): void {
    const { rig } = this;
    if (!rig) return;
    this.hush();
    const parts = syllables(text, sayingTime(text) * 0.9).map((one) => ({
      ...one,
      at: one.at + after,
    }));
    const voice = who ? throat(who) : throatOf({ frame: 0, height: 1, age: 40 }, name);
    const talk = murmur(rig.desk, voice, parts, rig.radio, VOICE);
    this.said = { talk, who: null, outlet: { in: rig.radio, move: () => {} } };
  }

  private hush(): void {
    this.said?.talk.stop();
    this.said = null;
  }

  private heardFrom(who: CrewView): Heard {
    const { ear } = this;
    return hear(ear!, ear!.yaw, { ...at(who), z: who.z + 1.5 }, who.space === ear!.place.id);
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
      if (mode === 'title') rig.music.play(3600);
      else if (before === 'title' || before === '') {
        rig.music.stop();
        if (mode === 'playing') rig.music.play(AFTER_TITLE);
      }
      if (mode === 'pad') this.ui('open');
      else if (before === 'pad') this.ui('shut');
      if (mode === 'paused' || mode === 'event') this.hush();
    }
    if (toast && toast.key !== seen.toast) {
      seen.toast = toast.key;
      this.ui('saved');
    }
    if (call && call.key !== seen.call) {
      seen.call = call.key;
      const out = rig.desk.outlet({ ...HERE, gain: 0.8 }, 'effects', 0.5);
      rig.desk.strike(PIPE, out.in);
      this.sayAway('ship', undefined, call.text, 1.7);
    }
  };

  private readonly onScene = (): void => {
    const { seen } = this;
    const { lines, notices, choices, outcome } = eventUi.get();
    const line = lines.at(-1);
    if (line && line.key !== seen.line) {
      seen.line = line.key;
      const { speaker, text } = line;
      const who = speaker ? this.life.person(speaker.id) : undefined;
      if (line.captain) {
        this.hush();
        this.ui('order');
      } else if (!speaker) this.hush();
      else if (speaker.away || !who) this.sayAway(speaker.name, who, text);
      else this.say(who, text, true);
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
      this.hush();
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
    play(rig.desk, rig.desk.outlet(heard, 'effects', 0.7).in);
  }

  /** A doorway belongs to both its rooms: the captain's, if it is one of them. */
  private nearSide({ a, b }: Gate): string {
    return this.ear?.place.id === b ? b : a;
  }
}

const at = ({ x, y, z }: At): At => ({ x, y, z });

/** The voice of someone who isn't on screen. */
const anybody = (): Throat => ({
  pitch: 105 + Math.random() * 90,
  small: 1 + Math.random() * 0.15,
});

const throats = new Map<string, Throat>();

function throat({ member }: CrewView): Throat {
  let own = throats.get(member.id);
  if (!own) throats.set(member.id, (own = throatOf(member.look, member.id)));
  return own;
}
