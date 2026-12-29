/**
 * The game: runs the frame loop and switches between the title screen, the opening film, walking the
 * ship, the captain's tablet, scenes, the decision screen and the pause menu. Each frame it moves the captain,
 * runs ship's time and the crew's day, finds whom the captain could talk to, plays the crew's walk-by
 * dialog, aims the camera, draws, and tells the interface what to show.
 *
 * This is the one place where the ship and its people (world.ts, src/crew, src/render), the rules
 * and content (src/sim, src/content) and the interface (src/ui) meet. It also saves the game into
 * the browser's save slots and loads it back: every morning, after each event, on pausing and on
 * leaving the page (the autosave), and when the player asks.
 */
import { Vector3 } from 'three';
import type { Balance } from '../content/balance';
import { minutes, type CrewContent } from '../content/crew';
import type { Displays } from '../content/displays';
import type { Film } from '../content/film';
import type { Ship } from '../content/ship';
import type { Sounds } from '../content/sounds';
import type { Vessels } from '../content/vessels';
import { Chatter, type CaptainView } from '../crew/chatter';
import { CrewLife } from '../crew/life';
import { Crowd, loadCrew, type CrewFiles } from '../render/crowd';
import type { Readings } from '../render/displays/readings';
import { Scope } from '../render/displays/scope';
import { latestSave, listSlots, readSlot, slotName, writeSlot, type SlotId } from '../saveSlots';
import { canTake, chairIn, type Chair } from '../ship/chair';
import { Routes } from '../ship/routes';
import type { Screen } from '../ship/screens';
import { wayTo, type Way } from '../ship/wayfinding';
import { backgroundOf, captainOf, unnamed, type Captain, type CaptainFile } from '../sim/captain';
import { ShipClock } from '../sim/clock';
import { Command } from '../sim/command';
import { heldIn, type Contact } from '../sim/contacts';
import { buildRoster, callSign } from '../sim/crew';
import { spokenShipName, type DialogEntry } from '../sim/dialog';
import type { GameEvent } from '../sim/events';
import { Rng } from '../sim/rng';
import { applySave, takeSave, type SaveFile, type SaveParts } from '../sim/save';
import { DAY, clock } from '../sim/schedule';
import { findRoom, spokenName } from '../sim/ship';
import { Sound } from '../sound/sound';
import {
  eventUi,
  filmUi,
  gameUi,
  marker,
  padUi,
  playerPose,
  savesUi,
  shipUi,
  speech,
  type BackgroundCard,
  type CaptainCard,
  type GameControls,
  type GameMode,
  type PadTab,
  type TargetView,
} from '../ui/state';
import { bubbleFor } from './bubble';
import { CloserLook } from './closer';
import { EventPlayer } from './eventPlayer';
import { cardOf } from './file';
import { FilmPlayer } from './film';
import { Governor } from './governor';
import type { TestHook } from './hook';
import { Input } from './input';
import { marksOf, type Mark } from './marks';
import * as pad from './pad';
import type { LaunchParams } from './params';
import { QUALITY, isSoftware, type Quality, type QualityName } from './quality';
import { readingsAt, type Met } from './readings';
import { Scene } from './scene';
import { settings } from './settings';
import { Showcase, viewOf, type View } from './showcase';
import { lookedAt } from './target';
import { loadWorld, makeRenderer, World, type WorldFiles } from './world';

/** Everything the game is made from (src/content/gameContent.ts). */
export interface GameContent {
  readonly balance: Balance;
  readonly ship: Ship;
  readonly sounds: Sounds;
  readonly vessels: Vessels;
  readonly displays: Displays;
  readonly crew: CrewContent;
  readonly film: Film;
  readonly dialog: readonly DialogEntry[];
  readonly events: readonly GameEvent[];
}

/** Seconds to go dark or light again. */
const DIP = 0.32;
/** Seconds to sit down and to get up, to turn from one to the other in the chair, and to go from one view
 * of the room to a face. */
const SETTLE = 0.9;
const TURNED = 0.55;
const CROSS = 0.9;
/** A new game begins a step behind the captain, up in the air, and comes into their eyes in so long. */
const INTO = { seconds: 2.8, back: 1.15, up: 0.32, view: 46, blur: 0.5 };
/** A frame never moves the film on by more seconds than this. */
const FILM_STEP = 1;
/** The ship within this many metres on foot is there before the picture opens. */
const REACH = 11;
/** How long a ship-wide call and a short word stay on screen, in milliseconds. */
const CALL_MS = 8000;
const TOAST_MS = 3200;
/** How often the way to the objective is worked out again, and the debug figures, in seconds. */
const GUIDE = 0.35;
const FIGURES = 0.25;
/** The title view glides back and forth in this many seconds. */
const GLIDE = 70;
const TITLE_VIEW = 42;
/** The tablet's first view of the ship, how much of a part's surroundings shows (metres), and between
 * which heights a part is on her side, not on her roof or underneath. */
const SHIP_VIEW: View = { yaw: 40, pitch: 15, wide: 146, at: [0, -2.5, 0] };
const PART_WIDE = 52;
const HULL_HIGH = [-1, 13.5] as const;

export class Game implements GameControls {
  readonly world: World;
  readonly life: CrewLife;
  readonly crowd: Crowd;
  private readonly routes: Routes;
  private readonly sound: Sound;
  private readonly marks: Map<string, Mark>;
  private readonly clock: ShipClock;
  private readonly chatter: Chatter;
  private readonly command: Command;
  private readonly events: EventPlayer;
  private readonly scene: Scene;
  private readonly closer: CloserLook;
  private readonly showcase: Showcase;
  private readonly film: FilmPlayer;
  /** What comes after the film: a new game, or the title screen it was called from. */
  private afterFilm: 'game' | 'title' = 'game';
  private readonly input: Input;
  private readonly seed: number;
  /** Who the captain is. */
  private who: Captain;
  /** A new game, to go back to. */
  private readonly fresh: SaveFile;
  /** What `auto` in the settings stands for on this computer: easier when it proves too slow. */
  private auto: QualityName;
  private quality: Quality;
  private governor: Governor;

  private last = 0;
  private time = 0;
  private frames = 0;
  /** For screenshots: every pixel of the page drawn, and that picture held. */
  private sharp = false;
  private frozen = false;
  /** The picture: 0 clear, 1 black, and which way it is going. */
  private dark = 1;
  private darken = true;
  /** Things to do once something is true, looked at every frame. */
  private waiting: { readonly test: () => boolean; readonly done: () => void }[] = [];
  /** The ship around the captain is loaded as fast as it goes. */
  private hurry = false;
  private hurried = 0;
  /** The last change of place wins over those still under way. */
  private turn = 0;
  /** What was on before the pause. */
  private before: GameMode = 'playing';
  /** What E does: talk to somebody, sit down, or look closer at a display. */
  private target:
    { readonly who: string } | { readonly chair: Chair } | { readonly screen: Screen } | null =
    null;
  /** In a scene, the player goes from button to button with Tab; the mouse ends that. */
  private tabbing = false;
  /** The decision screen is up, and the sensor picture on it. */
  private deciding = false;
  private scope: Scope | null = null;
  /** Whom an event has brought within range, as last worked out. */
  private held: { readonly since: number; readonly of: object; readonly met: Met } | null = null;
  /** The captain's chair in each room they have been in, if it has one. */
  private readonly chairs = new Map<string, Chair | null>();
  /** Where the captain is wanted, whether in their chair there, and the way there. */
  private goal: string | null = null;
  private goalChair = false;
  private way: Way | null = null;
  private nextGuide = 0;
  private nextFigures = 0;
  private shownMinute = -1;
  private key = 0;
  /** The morning autosave: its time of day (minutes), the mornings so far, and one waiting. */
  private readonly autosaveAt: number;
  private mornings: number;
  private autosaveDue = false;

  /** Fetches what every room needs, then builds the ship; `gameUi.loading` says how far it is. */
  static async load(
    canvas: HTMLCanvasElement,
    params: LaunchParams,
    content: GameContent,
  ): Promise<Game> {
    const base = import.meta.env.BASE_URL;
    const renderer = makeRenderer(canvas);
    let done = 0;
    const count = <T>(part: Promise<T>): Promise<T> =>
      part.then((value) => {
        gameUi.set({ loading: ++done * 0.22 });
        return value;
      });
    const [files, people] = await Promise.all([
      count(loadWorld(renderer, base)),
      count(loadCrew(renderer, base)),
    ]);
    const game = new Game(canvas, params, content, renderer, files, people, base);
    // While developing, the browser's console can get at everything.
    if (import.meta.env.DEV) Object.assign(window, { game });
    await game.open();
    return game;
  }

  private constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly params: LaunchParams,
    private readonly content: GameContent,
    renderer: ReturnType<typeof makeRenderer>,
    files: WorldFiles,
    people: CrewFiles,
    base: string,
  ) {
    const { balance, ship, crew } = content;
    const software = isSoftware(renderer);
    this.auto = software ? 'low' : 'high';
    this.quality = QUALITY[this.wanted()];
    this.governor = this.newGovernor(software);

    this.world = new World(renderer, files, ship, balance.player, base, this.quality);
    const { map } = this.world;
    this.routes = new Routes(map);
    this.marks = marksOf(map, this.routes);

    const seed = params.seed ?? Math.floor(Math.random() * 2 ** 31);
    this.seed = seed;
    const rng = Rng.fromSeed(seed);
    gameUi.set({ seed });

    // Ship's time, and the crew going about their day.
    const about = crew.captain;
    const background = backgroundOf(about, params.background)?.id ?? null;
    if (params.background && !background)
      console.warn(`?background=${params.background}: there is no such background`);
    this.who = captainOf(about, { ...unnamed(about), background });
    this.clock = new ShipClock(
      { day: 0, minute: params.time ?? minutes(balance.time.start) },
      balance.time.minutesPerSecond * params.timeScale,
    );
    const roster = buildRoster(crew, ship);
    for (const problem of roster.problems) console.warn(`Crew: ${problem}`);
    this.life = new CrewLife(
      map,
      this.routes,
      roster.members,
      crew.routine,
      { ...balance.crew, minutesPerSecond: balance.time.minutesPerSecond },
      this.clock.total,
      rng.nextUint32() | 0,
      (gate) => this.world.doors.ask(gate),
    );
    this.crowd = new Crowd(
      renderer,
      this.world.view,
      map,
      this.life.people,
      people,
      files.textures,
      crew.uniforms,
      base,
      this.quality,
    );
    this.world.view.scene.add(this.crowd.group);
    this.life.seen = (id) => this.crowd.shows(id);
    this.life.open = (gate) => this.world.doors.share(gate) > 0.5;
    this.chatter = new Chatter(
      content.dialog,
      this.life,
      {
        captain: this.who.words,
        ship: spokenShipName(ship.name),
        characters: new Map(
          roster.members.filter((member) => member.named).map((member) => [member.id, member]),
        ),
      },
      (id) => findRoom(ship, id)?.room.type ?? null,
      rng.nextUint32() | 0,
      params.dialog,
    );

    this.sound = new Sound(this.life, map, content.sounds);
    this.world.noises = this.sound.noises;

    // The captain's standing, and the events that put it to the test.
    this.command = new Command(
      balance.command,
      crew.characters.characters.map((character) => character.id),
      this.who.nature,
    );
    this.chatter.serve(this.who.words, this.captainIs);
    this.scene = new Scene(this.routes, this.life, this.world.captain, (id, out) =>
      this.crowd.mouth(id, out),
    );
    this.closer = new CloserLook(this.world, this.scene.shots, content.displays);
    this.crowd.hidden = this.closer.hides;
    this.world.displays.tell = () => this.readings();
    this.events = new EventPlayer(
      content.events,
      this.command,
      this.life,
      roster.members,
      content.vessels,
      {
        ship: spokenShipName(ship.name),
        captain: () => this.who.words,
        trait: this.traitName,
      },
      {
        call: (text) => this.call(text),
        wanted: (room, chair) => this.want(room, chair),
        summon: (who, room, chair) => this.scene.summon(who, room, chair),
        dismiss: (who) => this.scene.dismiss(who),
        open: (play) => void this.openScene(play),
        line: (who, text) => this.sayLine(who, text),
        here: (who) => this.life.person(who)?.space === this.world.captain.at.place.id,
        look: () => this.turnCamera(() => this.scene.look()),
        screen: (decision, then) => void this.toScreen(decision, then),
        cut: (then) => void this.cutScene(then),
        close: () => this.closeScene(),
        finished: () => this.autosave(),
      },
    );

    this.showcase = new Showcase(this.world.view.outside);
    this.film = new FilmPlayer(
      content.film,
      content.vessels.orders.leg,
      this.world,
      this.crowd,
      this.life,
    );
    this.film.onType = () => this.sound.ui('type');
    this.input = new Input(canvas);
    this.autosaveAt = minutes(balance.time.autosave);
    this.mornings = this.morningsBy(this.clock.total);
    this.stand(this.marks.get(params.cam ?? 'spawn') ?? this.marks.get('spawn')!);
    this.fresh = this.snapshot();
    savesUi.set({ slots: listSlots() });

    settings.subscribe(this.onSettings);
    this.onSettings();
    this.fit();
    document.addEventListener('pointerlockchange', this.onPointerLock);
    document.addEventListener('visibilitychange', this.onVisibility);
    addEventListener('pagehide', () => this.autosave());
    addEventListener('keydown', this.onKey);
    addEventListener('pointerdown', () => (this.tabbing = false));
    addEventListener('resize', this.fit);
    canvas.addEventListener('click', this.onClick);
    if (params.debug || params.autostart) window.__captain = this.testHook();
    this.last = performance.now();
    requestAnimationFrame(this.frame);
  }

  /** The first picture: the title screen, or straight into the game or the film. */
  private async open(): Promise<void> {
    const { params } = this;
    if (!params.autostart) this.standForTitle();
    if (params.film !== null) {
      const cue = this.film.cues.find(({ shot }) => shot.id === params.film);
      if (params.film && !cue) console.warn(`?film=${params.film}: there is no such shot`);
      await this.showFilm(this.who.file, params.autostart ? 'game' : 'title', cue?.from);
    } else
      await this.blink(() => {
        if (params.autostart) this.begin('playing');
        else this.setMode('title');
      });
    gameUi.set({ loading: 1 });
    document.body.dataset['ready'] = 'true';
    if (params.event && !this.events.force(params.event, this.clock.day, this.clock.minute))
      console.warn(`?event=${params.event}: there is no such event`);
  }

  // ---- The frame ------------------------------------------------------------------------

  private readonly frame = (now: number): void => {
    requestAnimationFrame(this.frame);
    const ms = Math.max(0, now - this.last);
    this.last = now;
    if (this.frozen) return;
    // Before drawing: a change of resolution wipes the picture.
    this.watch(ms);
    // Clamped, so a stalled frame slows the game down instead of throwing the captain about.
    const dt = Math.min(ms / 1000, 0.1);
    // The film keeps time, however few pictures there are of it.
    if (gameUi.get().mode === 'film') this.film.update(Math.min(ms / 1000, FILM_STEP));
    this.step(dt);
    const { mode } = gameUi.get();
    if (this.deciding) this.drawScope();
    else if (this.outside) this.showOutside(dt);
    else if (mode === 'film') this.drawFilm();
    // Nothing of the ship shows behind the captain's file.
    else if (mode !== 'file') this.world.draw(this.time);
    this.frames++;
    for (const wait of [...this.waiting]) {
      if (!wait.test()) continue;
      this.waiting.splice(this.waiting.indexOf(wait), 1);
      wait.done();
    }
  };

  private step(dt: number): void {
    const { mode } = gameUi.get();
    const { world, life } = this;
    const { captain } = world;
    const still = mode === 'paused' || mode === 'loading';
    const walking = mode === 'playing' && !gameUi.get().fading;
    const alive = still ? 0 : dt * this.params.timeScale;
    if (!still) this.time += dt;
    if (walking) this.clock.advance(dt);
    // Nobody salutes a captain who is in the middle of a scene, reads a display or sits in their chair.
    life.courteous = walking && !this.closer.on && !captain.chair;
    // Nobody minds a captain who isn't there yet, or who sits.
    const away = mode === 'title' || mode === 'film' || captain.chair !== null;
    if (alive > 0) life.update(alive, this.clock.total, away ? null : captain.at);
    world.others = life.people
      .filter(
        (one) => one.pose !== 'lie' && Math.hypot(one.x - captain.at.x, one.y - captain.at.y) < 2,
      )
      .map(({ x, y, z }) => ({ x, y, z, radius: 0.2 }));
    world.update(still ? 0 : dt, walking && !this.closer.on ? this.input : null);
    if (alive > 0) world.work(dt);
    if (mode === 'event') this.scene.update(dt);
    if (mode === 'film' && this.film.over) this.skipFilm();
    if (walking) this.play(dt);
    const { place, x, y } = captain.at;
    // Out in space nothing is heard of the ship.
    const aboard = mode !== 'film' || this.film.shows === 'inside';
    const ear = { place, x, y, z: captain.eye.z, yaw: captain.yaw };
    this.sound.update(alive, aboard ? ear : null);
    this.light(dt);
    this.aim(dt, mode);
    if (!this.outside && !this.deciding) {
      world.see(dt, this.hurry, mode !== 'film' || this.film.shows === 'inside');
      this.crowd.update(alive, world.camera, captain.eye, this.canvas.height, this.hurry);
    }
    this.report(walking);
  }

  /** The film's picture: of ships outside, of a room, or a chart or orders on their own canvas. */
  private drawFilm(): void {
    const { film, world } = this;
    if (film.shows === 'outside') world.drawOutside(this.time, film.cue!.shot.outside!.light);
    else if (film.shows === 'inside') world.draw(this.time);
    else {
      world.blank();
      film.draw();
    }
  }

  /** The picture is of our ship from outside rather than of what is in front of the captain. */
  private get outside(): boolean {
    const { mode, tab } = gameUi.get();
    return mode === 'pad' && tab === 'ship';
  }

  private showOutside(dt: number): void {
    const { showcase, world, canvas } = this;
    showcase.update(dt, canvas.clientWidth / Math.max(1, canvas.clientHeight));
    world.drawOutside(this.time);
    shipUi.set({ ...shipUi.get(), ready: showcase.ready, marks: showcase.marks() });
  }

  readonly showScope = (canvas: HTMLCanvasElement | null): void => {
    this.scope = canvas && new Scope(canvas);
  };

  /** What the sensors show, on the decision screen. */
  private drawScope(): void {
    const situation = this.events.director.outside?.situation ?? null;
    this.scope?.draw(this.readings(), situation, STILL.matches ? 1 : this.time, (model) =>
      this.showcase.outside.linesOf(model),
    );
  }

  /** What the bridge's displays and the decision screen are drawn from. */
  private readings(): Readings {
    const { ship, vessels } = this.content;
    const readiness = this.command.value('readiness');
    return readingsAt(this.clock.total, { name: ship.name, vessels, readiness, met: this.met() });
  }

  /** What only goes on while the captain walks about. */
  private play(dt: number): void {
    const { captain } = this.world;
    this.reportTime();
    this.chatter.update(dt, this.captainView(), this.clock.minute);
    const seated = captain.chair !== null;
    this.events.update(this.clock.day, this.clock.minute, this.roomEntered(), seated);
    const mornings = this.morningsBy(this.clock.total);
    if (mornings !== this.mornings) {
      this.mornings = mornings;
      this.autosaveDue = true;
    }
    if (this.autosaveDue && this.canSave()) {
      this.autosaveDue = false;
      this.autosave();
    }
    if (this.closer.on || gameUi.get().mode !== 'playing') return;
    const target = this.lookAhead();
    const before = gameUi.get().target;
    const { target: now } = this;
    if (
      target?.label !== before?.label ||
      (now && 'screen' in now && target?.note !== before?.note)
    )
      gameUi.set({ target });
  }

  /** Finds what E does where the captain looks, and says it. */
  private lookAhead(): TargetView | null {
    const { captain, map } = this.world;
    const { eye, yaw, pitch, at } = captain;
    const chair = captain.chair ? null : this.chairHere();
    const near = chair && canTake(chair, eye, yaw) ? chair : null;
    // Wanted in their chair, the captain sits down before anything else.
    const wanted = near !== null && this.goalChair && this.goal === at.place.id;
    const who = wanted ? null : lookedAt(this.life.people, map, eye, yaw, pitch);
    if (who) {
      this.target = { who: who.member.id };
      return { label: `Talk to ${callSign(who.member)}`, note: pad.note(who.member, who) };
    }
    if (near) {
      this.target = { chair: near };
      return { label: 'Take your chair', note: wanted ? 'They are waiting for you' : null };
    }
    const screen = this.closer.ahead();
    this.target = screen && { screen };
    return screen && { label: 'Look closer', note: this.closer.about(screen).title };
  }

  /** The captain's chair in the room they are in. */
  private chairHere(): Chair | null {
    const { place } = this.world.captain.at;
    let chair = this.chairs.get(place.id);
    if (chair === undefined) this.chairs.set(place.id, (chair = chairIn(place)));
    return chair;
  }

  /** Whom an event has brought within range. */
  private met(): Met | null {
    const now = this.events.director.outside;
    if (!now) return null;
    const { situation, since } = now;
    if (this.held?.of !== situation || this.held.since !== since) {
      const contacts: readonly Contact[] = heldIn(situation, this.content.vessels);
      this.held = { of: situation, since, met: { contacts, since } };
    }
    return this.held.met;
  }

  /** Lamps and wall clocks by ship's time, and how dark the picture is. */
  private light(dt: number): void {
    const { view, post } = this.world;
    const { lamps } = this.content.balance;
    const day = share(this.clock.minute, minutes(lamps.day), minutes(lamps.night), lamps.fade);
    view.lamps[0] = day;
    view.lamps[1] = 1 - day;
    view.minute = this.clock.minute;
    this.dark = Math.min(1, Math.max(0, this.dark + ((this.darken ? 1 : -1) * dt) / DIP));
    post.fade = 1 - this.dark * this.dark * (3 - 2 * this.dark);
    if (gameUi.get().mode === 'film') post.fade *= this.film.light;
  }

  private aim(dt: number, mode: GameMode): void {
    const { captain, camera, post } = this.world;
    if (mode === 'title' || (mode === 'loading' && !this.params.autostart)) {
      this.aimTitle();
      return;
    }
    if (mode === 'film') {
      this.film.aim(this.canvas.clientWidth / Math.max(1, this.canvas.clientHeight));
      this.crowd.materials.lamp(camera.position, camera.position, 0);
      return;
    }
    captain.aim(camera);
    camera.fov = settings.get().view;
    const { blur, focus } = this.scene.shots.aim(camera, dt, eventUi.get().choices !== null);
    post.blur = blur;
    post.focus = focus;
    const { lamp } = this.scene.shots;
    this.crowd.materials.lamp(lamp.at, lamp.from, lamp.power);
    this.world.open = 1;
  }

  private aimTitle(): void {
    const { camera, map, post } = this.world;
    const { title } = this.content.ship;
    const floor = map.place(title.room).box[2];
    const t = 0.5 - 0.5 * Math.cos((this.time / GLIDE) * Math.PI * 2);
    const at = (a: readonly [number, number, number], b: readonly [number, number, number]) =>
      new Vector3(
        a[0] + (b[0] - a[0]) * t,
        floor + a[2] + (b[2] - a[2]) * t,
        a[1] + (b[1] - a[1]) * t,
      );
    camera.position.copy(at(title.from, title.to));
    camera.up.set(0, 1, 0);
    camera.lookAt(at(...title.look));
    camera.fov = TITLE_VIEW;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    post.blur = 0.35;
    post.focus = title.focus;
    const { on, way, reach } = title.lamp;
    this.crowd.materials.lamp(
      new Vector3(on[0], floor + on[2], on[1]),
      new Vector3(way[0], way[2], way[1]).normalize(),
      1,
      reach,
    );
    this.world.open = title.open;
  }

  /** Watches how smooth it runs, and draws fewer pixels where it doesn't. */
  private watch(ms: number): void {
    if (document.visibilityState === 'hidden' || this.hurry) return;
    if (this.params.scale === null) {
      if (this.governor.frame(ms)) this.fit();
      if (this.governor.tooSlow) this.easier(this.governor.tooSlow);
    }
    this.nextFigures -= ms / 1000;
    if (!this.params.debug || this.nextFigures > 0) return;
    this.nextFigures = FIGURES;
    gameUi.set({
      fps: Math.round(1000 / Math.max(1, ms)),
      drawCalls: this.world.renderer.info.render.calls,
      scale: this.governor.scale,
    });
  }

  // ---- Changes of place and mode ----------------------------------------------------------

  private until(test: () => boolean): Promise<void> {
    return new Promise((done) => this.waiting.push({ test, done }));
  }

  /**
   * Goes dark, does something, waits until everything near the captain is there, and opens again.
   * False if another change came in between.
   */
  private async blink(act: () => void): Promise<boolean> {
    const turn = ++this.turn;
    this.darken = true;
    gameUi.set({ fading: true, target: null });
    this.input.enable(false);
    await this.until(() => this.dark >= 1);
    if (turn !== this.turn) return false;
    act();
    await this.arrive();
    if (turn !== this.turn) return false;
    this.darken = false;
    gameUi.set({ fading: false });
    this.input.enable(gameUi.get().mode === 'playing');
    return true;
  }

  /** Until the ship and the people around the captain are there. */
  private async arrive(): Promise<void> {
    this.hurry = true;
    this.hurried = this.frames;
    this.world.view.settle();
    await this.until(() => {
      const { view, captain } = this.world;
      const rooms = view.progress(captain.at.place, captain.eye, REACH);
      const share = rooms * 0.7 + (rooms === 1 ? this.crowd.progress() * 0.3 : 0);
      if (gameUi.get().loading < 1) gameUi.set({ loading: Math.min(0.99, 0.44 + share * 0.55) });
      return share === 1 && this.frames > this.hurried + 2;
    });
    this.hurry = false;
  }

  private stand(mark: Mark): void {
    const { captain, lift } = this.world;
    if (mark.place.kind === 'lift') lift?.put(this.world.map.deckAt(mark.z));
    captain.place(mark.place, mark.x, mark.y, mark.z, mark.yaw, mark.pitch);
    if (mark.chair) captain.sit(mark.chair, [mark.x, mark.y, mark.z]);
  }

  /** Sits down in the captain's chair. */
  private sit(chair: Chair): void {
    const { captain, camera, post } = this.world;
    const { place, x, y, z } = captain.at;
    const beside = this.routes.grid(place).nearest(x, y, z, 1) ?? ([x, y, z] as const);
    this.scene.shots.ease(camera, SETTLE, post.blur);
    captain.sit(chair, beside);
    this.target = null;
    gameUi.set({ target: null });
  }

  private rise(): void {
    const { captain, camera, post } = this.world;
    this.scene.shots.ease(camera, SETTLE, post.blur);
    captain.rise();
  }

  /** The title view is of the bridge at work; the captain isn't there yet. */
  private standForTitle(): void {
    const { captain, map } = this.world;
    const { title } = this.content.ship;
    const place = map.place(title.room);
    captain.place(place, title.from[0], title.from[1], place.box[2], 270);
  }

  /** A game is on from here: control goes to the player. */
  private begin(mode: GameMode): void {
    gameUi.set({ started: true });
    this.setMode(mode);
  }

  private setMode(mode: GameMode): void {
    if (mode !== 'paused') this.closer.close();
    gameUi.set({ mode });
    this.input.enable(mode === 'playing' && !gameUi.get().fading && !this.closer.on);
    if (mode !== 'playing') {
      this.target = null;
      gameUi.set({ target: null });
      // The mouse stays with the game through the film: afterwards nobody would click to hand it over.
      if (mode !== 'film' && document.pointerLockElement === this.canvas)
        document.exitPointerLock();
    }
  }

  readonly newGame = (): void => {
    if (gameUi.get().mode !== 'title' || gameUi.get().fading) return;
    this.setMode('file');
    // While the file is filled in there is time to fetch what comes next.
    this.film.prepare();
  };

  readonly closeFile = (): void => {
    if (gameUi.get().mode !== 'file' || gameUi.get().fading) return;
    this.film.stop();
    this.setMode('title');
  };

  readonly takeCommand = (file: CaptainFile): void => {
    if (gameUi.get().mode !== 'file' || gameUi.get().fading) return;
    this.lockPointer();
    void this.showFilm(file, 'game');
  };

  readonly watchFilm = (): void => {
    if (gameUi.get().mode !== 'title' || gameUi.get().fading) return;
    // It is about whoever was in command last.
    const latest = latestSave(savesUi.get().slots);
    const who = latest && readSlot(latest.slot).save?.who;
    void this.showFilm(who ?? unnamed(this.content.crew.captain), 'title');
  };

  /** The opening film as this captain sees it, from so many seconds into it. */
  private async showFilm(file: CaptainFile, after: 'game' | 'title', from = 0): Promise<void> {
    const { film, clock: time, world } = this;
    const { crew, ship } = this.content;
    const turn = ++this.turn;
    this.darken = true;
    gameUi.set({ fading: true, target: null });
    this.input.enable(false);
    await this.until(() => this.dark >= 1);
    if (turn !== this.turn) return;
    this.who = captainOf(crew.captain, file);
    this.afterFilm = after;
    time.day = 0;
    time.minute = minutes(this.content.film.time);
    this.life.restart(time.total);
    world.ghost = true;
    this.crowd.glances = false;
    const { rank, given, family } = this.who.words;
    film.start(
      {
        ship: ship.name,
        captain: `${rank} ${given} ${family}`,
        past: backgroundOf(crew.captain, file.background)?.film ?? '',
      },
      from,
    );
    this.setMode('film');
    this.darken = false;
    gameUi.set({ fading: false });
    await this.until(() => film.cue !== null);
  }

  readonly skipFilm = (): void => {
    if (gameUi.get().mode === 'film' && !gameUi.get().fading) void this.endFilm();
  };

  /** From the film into the game, or back to the title screen. */
  private async endFilm(): Promise<void> {
    const { file } = this.who;
    const game = this.afterFilm === 'game';
    const open = await this.blink(() => {
      this.film.stop();
      this.world.ghost = false;
      this.crowd.glances = true;
      this.restore(game ? { ...this.fresh, who: file } : this.fresh, true);
      if (game) {
        // Everything stands as it does for a new captain, not as it did for nobody in particular.
        this.command.begin(this.who.nature);
        this.begin('playing');
      } else {
        this.standForTitle();
        this.setMode('title');
      }
    });
    if (open && game) this.comeIn();
  }

  /** The picture opens a step behind the captain and comes into their eyes. */
  private comeIn(): void {
    const { captain, camera } = this.world;
    const { eye, yaw } = captain;
    const [x0, y0, , x1, y1] = captain.at.place.box;
    const a = (yaw * Math.PI) / 180;
    const inside = (at: number, from: number, to: number) =>
      Math.min(to - 0.35, Math.max(from + 0.35, at));
    camera.position.set(
      inside(eye.x - Math.sin(a) * INTO.back, x0, x1),
      eye.z + INTO.up,
      inside(eye.y + Math.cos(a) * INTO.back, y0, y1),
    );
    camera.fov = INTO.view;
    this.scene.shots.ease(camera, INTO.seconds, INTO.blur);
  }

  showSheet = (canvas: HTMLCanvasElement | null): void => this.film.show(canvas);

  backgrounds(): BackgroundCard[] {
    const { captain } = this.content.crew;
    const { command } = this.content.balance;
    return captain.backgrounds.map((one) => cardOf(captain, one, command, this.callOf));
  }

  readonly resume = (): void => {
    if (gameUi.get().mode !== 'paused') return;
    const mode = this.before === 'event' ? 'event' : 'playing';
    this.setMode(mode);
    if (mode === 'playing') this.lockPointer();
  };

  readonly toTitle = (): void => {
    this.autosave();
    void this.blink(() => {
      this.restore(this.fresh, true);
      this.standForTitle();
      gameUi.set({ started: false });
      this.setMode('title');
    });
  };

  private pause(): void {
    const { mode, fading } = gameUi.get();
    if (fading || (mode !== 'playing' && mode !== 'event' && mode !== 'pad')) return;
    this.before = mode;
    this.setMode('paused');
    this.autosave();
  }

  readonly openPad = (tab?: PadTab): void => {
    const { mode, fading } = gameUi.get();
    if (fading || (mode !== 'playing' && mode !== 'pad')) return;
    this.fillPad();
    // The mode first, so letting go of the mouse doesn't count as pausing.
    if (tab) gameUi.set({ tab });
    if (gameUi.get().tab === 'ship') this.showShip();
    this.setMode('pad');
  };

  /** Our own ship on the tablet, from outside. */
  private showShip(): void {
    const { ours } = this.content.vessels;
    this.showcase.show(
      [{ model: ours.model, burn: 0.4 }],
      SHIP_VIEW,
      ours.parts.map(({ id, at }) => ({ id, ship: 0, at })),
      1.1,
    );
    shipUi.set({ ready: this.showcase.ready, part: null, marks: [] });
  }

  readonly turnShip = (yaw: number, pitch: number): void => this.showcase.turn(yaw, pitch);
  readonly zoomShip = (by: number): void => this.showcase.zoom(by);
  readonly frameShip = (left: number, top: number, right: number, bottom: number): void =>
    this.showcase.frame(left, top, right, bottom);

  readonly showPart = (id: string | null): void => {
    const { showcase } = this;
    const part = this.content.vessels.ours.parts.find((one) => one.id === id);
    const middle = showcase.outside.middleOf(0);
    shipUi.set({ ...shipUi.get(), part: part?.id ?? null });
    showcase.look(
      part && middle
        ? viewOf(part, middle, HULL_HIGH, PART_WIDE, (yaw) => showcase.nearest(yaw))
        : null,
    );
  };

  readonly closePad = (): void => {
    if (gameUi.get().mode !== 'pad') return;
    this.setMode('playing');
    this.lockPointer();
  };

  private fillPad(): void {
    const { command, life, world, events } = this;
    padUi.set({
      meters: pad.meters(command),
      crew: pad.cards(life, command, world.map),
      log: pad.logLines(command, this.callOf, this.traitName),
      events: [
        ...(events.director.active
          ? [{ title: events.director.active.event.title, done: false }]
          : []),
        ...this.content.events
          .filter((event) => events.director.finished.has(event.id))
          .map((event) => ({ title: event.title, done: true })),
      ],
      mission: pad.mission(events.director, this.content.events, this.content.ship),
      captain: this.captainCard(),
    });
  }

  /** "Lt. Holm". */
  private readonly callOf = (id: string): string => {
    const member = this.events.aboard(id);
    return member ? callSign(member) : id;
  };

  private captainCard(): CaptainCard {
    const { crew, balance } = this.content;
    const { file, words } = this.who;
    const background = backgroundOf(crew.captain, file.background);
    return {
      name: `${words.rank} ${words.given} ${words.family}`,
      background: background && cardOf(crew.captain, background, balance.command, this.callOf),
    };
  }

  private readonly traitName = (id: string): string =>
    this.content.crew.captain.traits.find((trait) => trait.id === id)?.name ?? id;

  /** Whether a background or a trait is the captain's. */
  private readonly captainIs = (id: string): boolean => this.command.is(id);

  readonly chooseDeck = (deck: number): void => {
    const { lift, captain } = this.world;
    if (captain.at.place.kind === 'lift') lift?.go(deck);
  };

  // ---- Scenes -----------------------------------------------------------------------------

  private called(): string[] {
    const here = this.world.captain.at.place.id;
    const active = this.events.director.active;
    return active ? [...active.summoned].filter(([, room]) => room === here).map(([id]) => id) : [];
  }

  private async openScene(play: () => void): Promise<void> {
    this.chatter.hush();
    this.setMode('event');
    // Where everybody stands before the captain's chair already, it simply begins.
    if (this.scene.gathered(this.called())) {
      this.scene.set(this.called());
      play();
    } else if (await this.blink(() => this.scene.set(this.called()))) play();
  }

  private sayLine(who: string | null, text: string): boolean {
    if (this.darken && gameUi.get().mode === 'event') {
      this.darken = false;
      gameUi.set({ fading: false });
    }
    return this.turnCamera(() =>
      this.scene.line(who, text, who !== null && this.called().includes(who)),
    );
  }

  /** Changes what the camera shows. In their chair the captain turns from one to the other; elsewhere
   * the camera moves from one view of the room to a face and back, and cuts between faces. */
  private turnCamera<T>(act: () => T): T {
    const { shots } = this.scene;
    const { camera, post, captain } = this.world;
    const [eye, who] = [shots.eye, shots.who];
    const done = act();
    const now = shots.eye;
    const stays = eye && now && Math.hypot(eye.x - now.x, eye.y - now.y, eye.z - now.z) < 0.02;
    if (stays) shots.ease(camera, TURNED, post.blur);
    else if (!captain.chair && (who === null) !== (shots.who === null))
      shots.ease(camera, CROSS, post.blur);
    return done;
  }

  /** To the decision screen, or back from it to the scene, by way of the dark. */
  private async toScreen(decision: boolean, then: () => void): Promise<void> {
    const turn = ++this.turn;
    this.darken = true;
    gameUi.set({ fading: true });
    await this.until(() => this.dark >= 1);
    if (turn !== this.turn) return;
    this.deciding = decision;
    this.darken = false;
    gameUi.set({ fading: false });
    then();
  }

  private async cutScene(then: () => void): Promise<void> {
    this.darken = true;
    gameUi.set({ fading: true });
    await this.until(() => this.dark >= 1);
    this.scene.recast(this.called());
    then();
  }

  private closeScene(): void {
    this.deciding = false;
    this.darken = false;
    gameUi.set({ fading: false });
    this.scene.end(this.world.camera, this.world.post.blur);
    this.setMode('playing');
    this.lockPointer();
  }

  readonly continueEvent = (): void => {
    if (gameUi.get().mode === 'event') this.events.continue();
  };

  readonly chooseOption = (index: number): void => {
    if (gameUi.get().mode === 'event') this.events.choose(index);
  };

  readonly hear = (voice: number): void => {
    if (gameUi.get().mode === 'event') this.events.hear(voice);
  };

  readonly decide = (): void => {
    if (gameUi.get().mode === 'event') this.events.decide();
  };

  readonly reconsider = (): void => {
    if (gameUi.get().mode === 'event') this.events.reconsider();
  };

  readonly closeOutcome = (): void => {
    if (gameUi.get().mode === 'event') this.events.closeOutcome();
  };

  private call(text: string): void {
    const call = { key: ++this.key, text };
    gameUi.set({ call });
    setTimeout(() => {
      if (gameUi.get().call?.key === call.key) gameUi.set({ call: null });
    }, CALL_MS);
  }

  private toast(text: string): void {
    const toast = { key: ++this.key, text };
    gameUi.set({ toast });
    setTimeout(() => {
      if (gameUi.get().toast?.key === toast.key) gameUi.set({ toast: null });
    }, TOAST_MS);
  }

  // ---- Saving and loading -------------------------------------------------------------------

  readonly saveGame = (slot: SlotId): string => {
    if (!this.canSave()) return "You can't save in the middle of a scene.";
    return this.writeSave(slot)
      ? `Saved in ${slotName(slot).toLowerCase()}.`
      : "Couldn't save: this browser isn't keeping anything for this site.";
  };

  readonly loadGame = (slot: SlotId): string | null => {
    const { save, problem } = readSlot(slot);
    if (!save) return `${slotName(slot)} ${problem ? `can't be loaded: ${problem}` : 'is empty'}.`;
    void this.blink(() => {
      this.restore(save);
      this.begin('playing');
    });
    this.lockPointer();
    return null;
  };

  /** There's a game to save, and not in the middle of a scene. */
  private canSave(): boolean {
    const { started, mode, fading } = gameUi.get();
    if (!started || mode === 'title' || mode === 'file' || mode === 'film') return false;
    if (fading && mode !== 'event') return false;
    return !this.events.director.inScene && eventUi.get().outcome === null;
  }

  private autosave(): void {
    if (!this.canSave() || !this.writeSave('auto')) return;
    if (gameUi.get().mode === 'playing') this.toast('Game saved');
  }

  private snapshot(): SaveFile {
    const { captain, map } = this.world;
    const { x, y, z, place } = captain.footing;
    const deck = map.deckAt(z);
    return takeSave(this.saveParts(), {
      savedAt: new Date(),
      place: `${place.name}, deck ${deck}`,
      seed: this.seed,
      who: this.who.file,
      captain: { deck, x, y, z, yaw: captain.yaw, pitch: captain.pitch },
    });
  }

  /** Writes the game as it stands into a slot; false if the browser won't keep it. */
  private writeSave(slot: SlotId): boolean {
    const saved = writeSlot(slot, this.snapshot());
    savesUi.set({ slots: listSlots() });
    return saved;
  }

  /**
   * Puts a saved game back in place: ship's time, the command state and the events; the crew
   * where their day has them then (and whoever an event is keeping somewhere); the captain where
   * they stood, or at the start if the ship has changed so that's no longer on board.
   */
  private restore(save: SaveFile, atStart = false): void {
    const about = this.content.crew.captain;
    this.who = captainOf(about, save.who ?? unnamed(about));
    applySave(save, this.saveParts(), this.who.nature);
    this.life.restart(this.clock.total, this.events.director.active?.summoned);
    this.chatter.serve(this.who.words, this.captainIs);
    this.deciding = false;
    this.scene.clear();
    this.events.restored();
    const { map, captain, lift } = this.world;
    const { deck, x, y, z, yaw, pitch } = save.captain;
    const floor = z ?? map.floorOf(deck);
    const place = map.at(x, y, floor);
    const clear = place && this.routes.grid(place).nearest(x, y, floor, 0.6);
    if (place?.kind === 'lift') {
      lift?.put(deck);
      captain.place(place, x, y, map.floorOf(deck), yaw, pitch);
    } else if (place && clear && !atStart) captain.place(place, ...clear, yaw, pitch);
    else this.stand(this.marks.get('spawn')!);
    gameUi.set({ call: null, toast: null });
    this.shownMinute = -1;
    this.reportTime();
    this.mornings = this.morningsBy(this.clock.total);
    this.autosaveDue = false;
  }

  private saveParts(): SaveParts {
    return { clock: this.clock, command: this.command, events: this.events.director };
  }

  /** Counts the autosave mornings up to a ship time (total minutes): goes up by one each morning. */
  private morningsBy(total: number): number {
    return Math.floor((total - this.autosaveAt) / DAY);
  }

  // ---- What the interface shows ---------------------------------------------------------------

  private captainView(): CaptainView {
    const { captain, map } = this.world;
    const { x, y, z, place } = captain.at;
    return { space: place.id, deck: map.deckAt(z), x, y, eye: captain.eye.z, yaw: captain.yaw };
  }

  /** The room the captain is in, once they are clear of its door. */
  private roomEntered(): string | null {
    const { place, x, y } = this.world.captain.at;
    if (place.kind !== 'room' && place.kind !== 'passage') return null;
    const [x0, y0, , x1, y1] = place.box;
    const clear = 0.3;
    return x > x0 + clear && x < x1 - clear && y > y0 + clear && y < y1 - clear ? place.id : null;
  }

  private report(walking: boolean): void {
    const { captain, map, lift, camera, view } = this.world;
    const { place, x, y, z } = captain.at;
    const deck = map.deckAt(z);
    const pose = playerPose.get();
    const { yaw } = captain;
    if (pose.x !== x || pose.y !== y || pose.yaw !== yaw || pose.deck !== deck)
      playerPose.set({ deck, x, y, yaw });
    const { here, lift: car, seated } = gameUi.get();
    if (seated !== (captain.chair !== null)) gameUi.set({ seated: !seated });
    if (here?.id !== place.id || here.deck !== deck) {
      const plan = this.content.ship.decks.find((one) => one.deck === deck);
      gameUi.set({
        here: {
          id: place.id,
          name: place.name,
          code: place.room?.code ?? '',
          deck,
          zone: plan?.name ?? '',
        },
      });
    }
    const riding = place.kind === 'lift' && lift ? { deck: lift.deck, moving: lift.moving } : null;
    if (riding?.deck !== car?.deck || riding?.moving !== car?.moving) gameUi.set({ lift: riding });
    // What is being said, over the speaker's head.
    const line = walking ? this.chatter.current : null;
    const { clientWidth, clientHeight } = this.canvas;
    if (line)
      speech.set({
        bubble: bubbleFor(line, camera, captain.eye, map, view.seen, clientWidth, clientHeight),
      });
    else if (speech.get().bubble) speech.set({ bubble: null });
    this.guide(walking);
  }

  private reportTime(): void {
    const minute = Math.floor(this.clock.minute);
    if (minute === this.shownMinute) return;
    this.shownMinute = minute;
    gameUi.set({ time: clock(minute), day: this.clock.day });
  }

  // ---- The way to go ----------------------------------------------------------------------------

  private want(room: string | null, chair: boolean): void {
    this.goal = room;
    this.goalChair = chair;
    this.way = null;
    this.nextGuide = 0;
    const found = room ? findRoom(this.content.ship, room) : null;
    gameUi.set({
      objective: found && {
        text: `Go to ${spokenName(found.room)}`,
        room: room!,
        where: `Deck ${found.deck.deck}`,
        hint: null,
      },
    });
  }

  /** Keeps the objective's distance and its marker right. */
  private guide(walking: boolean): void {
    const { captain, map, camera } = this.world;
    const { objective } = gameUi.get();
    if (!this.goal || !objective || !walking) {
      if (marker.get().at) marker.set({ at: null });
      return;
    }
    const { place, x, y, z } = captain.at;
    // In the room already, and wanted in the chair there.
    const chair =
      this.goalChair && place.id === this.goal && !captain.chair ? this.chairHere() : null;
    if (this.time >= this.nextGuide) {
      this.nextGuide = this.time + GUIDE;
      this.way = wayTo(map, this.routes, place, [x, y, z], this.goal);
      const { deck, room } = map.place(this.goal);
      const text = chair || !room ? 'Take your chair' : `Go to ${spokenName(room)}`;
      const metres = chair ? Math.hypot(chair.eye.x - x, chair.eye.y - y) : this.way?.metres;
      const where = metres ? `Deck ${deck} · ${Math.round(metres)} m` : `Deck ${deck}`;
      const hint = this.way?.hint ?? null;
      if (text !== objective.text || where !== objective.where || hint !== objective.hint)
        gameUi.set({ objective: { ...objective, text, where, hint } });
    }
    const gate = this.way?.next;
    const at = chair
      ? { x: chair.eye.x, y: chair.eye.y, z: chair.eye.z + 0.3 }
      : gate && { x: gate.x, y: gate.y, z: gate.z + 1.5 };
    if (!at || !settings.get().marker) {
      if (marker.get().at) marker.set({ at: null });
      return;
    }
    const { clientWidth: w, clientHeight: h } = this.canvas;
    AT.set(at.x, at.z, at.y);
    const metres = Math.hypot(at.x - x, at.y - y, chair ? 0 : at.z - 1.5 - z);
    // In front of the eye, or behind it?
    const ahead = AT.clone().applyMatrix4(camera.matrixWorldInverse).z < -0.05;
    AT.project(camera);
    let sx = ahead ? AT.x : -AT.x;
    let sy = ahead ? AT.y : -AT.y;
    const most = Math.max(Math.abs(sx) / 0.86, Math.abs(sy) / 0.7);
    const outside = !ahead || most > 1;
    if (outside && most > 0) {
      sx /= most;
      sy /= most;
    }
    marker.set({
      at: {
        x: ((sx + 1) / 2) * w,
        y: ((1 - sy) / 2) * h,
        edge: outside ? Math.atan2(-sy * h, sx * w) : null,
        metres,
        opacity: Math.min(1, Math.max(0.25, (metres - 0.6) / 1.5)),
      },
    });
  }

  // ---- Input --------------------------------------------------------------------------------------

  private lockPointer(): void {
    if (document.pointerLockElement === this.canvas) return;
    try {
      // Can be refused (just after the player left it with Esc); the keyboard still works and a
      // click on the picture tries again.
      Promise.resolve(this.canvas.requestPointerLock()).catch(() => undefined);
    } catch {
      // Older browsers throw instead; the same goes.
    }
    this.canvas.focus({ preventScroll: true });
  }

  private readonly onPointerLock = (): void => {
    const locked = document.pointerLockElement === this.canvas;
    gameUi.set({ locked });
    // With the mouse in the game, the browser keeps the Esc that lets go of it to itself.
    if (!locked && gameUi.get().mode === 'film' && document.hasFocus()) this.skipFilm();
    if (locked || gameUi.get().mode !== 'playing' || gameUi.get().fading) return;
    // Esc only means "enough" to someone who is looking at a display.
    if (this.closer.on) this.lookAway();
    else this.pause();
  };

  private readonly onKey = (event: KeyboardEvent): void => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const { mode, fading } = gameUi.get();
    const { code, repeat } = event;
    const digit = Number(/^(?:Digit|Numpad)([1-9])$/.exec(code)?.[1] ?? 0);
    if (mode === 'event') {
      this.onSceneKey(event, digit);
      return;
    }
    if (repeat || fading) return;
    if (mode === 'film') {
      if (code !== 'Space' && code !== 'Escape') return;
      event.preventDefault();
      this.skipFilm();
      return;
    }
    if (mode === 'pad') {
      // An m typed into the crew list's search is a letter, not a key.
      const typing = event.target instanceof HTMLInputElement;
      if ((code === 'KeyM' && !typing) || code === 'Tab' || code === 'Escape') {
        event.preventDefault();
        this.closePad();
      } else if (this.outside && TURNS[code]) {
        event.preventDefault();
        this.showcase.turn(...TURNS[code]);
      }
      return;
    }
    if (mode !== 'playing') return;
    if (this.closer.on) {
      if (digit) this.closer.number(digit);
      else if (AWAY.has(code)) this.lookAway();
      if (code !== 'KeyP' && code !== 'KeyM' && code !== 'Tab') return;
    }
    const seated = this.world.captain.chair !== null;
    if (code === 'KeyE' && this.target) {
      if ('who' in this.target)
        this.chatter.talkTo(this.target.who, this.captainView(), this.clock.minute);
      else if ('chair' in this.target) this.sit(this.target.chair);
      else this.lookCloser(this.target.screen);
    } else if (seated && (code === 'KeyE' || STEPS.has(code))) this.rise();
    else if (seated && digit) {
      if (this.closer.number(digit)) this.input.enable(false);
    } else if (code === 'KeyM') this.openPad('map');
    else if (code === 'Tab') {
      event.preventDefault();
      this.openPad();
    } else if (digit) this.chooseDeck(digit);
    else if (code === 'Escape' || code === 'KeyP') this.pause();
  };

  /** Keys in a scene. The numbers are its choices; before a decision whom to ask, then what to ask; on the
   * decision screen the orders. */
  private onSceneKey(event: KeyboardEvent, digit: number): void {
    const { code, repeat } = event;
    const { choices, decision } = eventUi.get();
    const deciding = decision?.phase === 'decide';
    if (code === 'Tab') this.tabbing = true;
    else if (code === 'Space' || code === 'Enter') {
      // These press the button the player has gone to with Tab, if any.
      const button = this.tabbing && document.activeElement instanceof HTMLButtonElement;
      if (button && !repeat) return;
      event.preventDefault();
      if (!repeat) this.events.continue();
    } else if (repeat) return;
    else if (digit) {
      const n = digit - 1;
      const voices = decision?.voices.length ?? 0;
      if (decision && !deciding && n < voices) this.events.hear(n);
      else {
        const offered = choices ?? (deciding ? decision.orders : decision?.asks);
        const choice = offered?.[decision && !deciding ? n - voices : n];
        if (choice) this.events.choose(choice.index);
      }
    } else if (code === 'Escape' && deciding) this.events.reconsider();
    else if (code === 'Escape' || code === 'KeyP') this.pause();
  }

  private lookCloser(screen: Screen): void {
    this.input.enable(false);
    this.closer.open(screen);
  }

  readonly lookAway = (): void => {
    this.closer.close();
    this.input.enable(gameUi.get().mode === 'playing' && !gameUi.get().fading);
  };

  private readonly onVisibility = (): void => {
    if (document.visibilityState === 'hidden') this.autosave();
  };

  private readonly onClick = (): void => {
    if (gameUi.get().mode === 'playing') this.lockPointer();
  };

  // ---- Settings and size ----------------------------------------------------------------------------

  private readonly onSettings = (): void => {
    const now = settings.get();
    const { captain } = this.world;
    captain.sensitivity = now.mouse;
    captain.invert = now.invert;
    captain.sway = now.sway ? 1 : 0;
    this.world.brightness = now.brightness;
    const wanted = QUALITY[this.wanted()];
    if (wanted === this.quality) return;
    this.quality = wanted;
    this.governor = this.newGovernor(isSoftware(this.world.renderer));
    this.world.change(this.quality);
    this.crowd.quality = this.quality;
    this.fit();
  };

  private wanted(): QualityName {
    const { quality } = settings.get();
    return this.params.quality ?? (quality === 'auto' ? this.auto : quality);
  }

  /** Whether the choice of quality is left to the game. */
  private automatic(): boolean {
    return !this.params.quality && settings.get().quality === 'auto';
  }

  /**
   * An easier picture, when the choice is the game's and fewer pixels weren't enough. When they
   * made no difference, one step is worth a try (it also draws fewer people), but no more.
   */
  private easier(because: 'pixels' | 'other'): void {
    if (!this.automatic()) return;
    if (this.auto === 'low' || (this.auto === 'medium' && because === 'other')) return;
    this.auto = this.auto === 'high' ? 'medium' : 'low';
    this.onSettings();
  }

  private newGovernor(software: boolean): Governor {
    const { scale } = this.quality;
    const most = Math.min(devicePixelRatio || 1, scale);
    // While an easier quality can still be tried, that looks better than a very coarse picture.
    const step = this.automatic() && this.quality !== QUALITY.low;
    const least = software ? 0.3 : Math.min(most, step ? 0.75 : 0.55);
    return new Governor(Math.max(least, software ? most * 0.6 : most), least, most);
  }

  /** Fits the picture to the window. */
  private readonly fit = (): void => {
    const scale = this.sharp ? devicePixelRatio : (this.params.scale ?? this.governor.scale);
    this.world.resize(innerWidth, innerHeight, scale);
  };

  portrait(id: string): Promise<string | null> {
    const view = this.life.people.find((one) => one.member.id === id);
    return view ? this.crowd.picture(view) : Promise.resolve(null);
  }

  private testHook(): TestHook {
    const { world, life, events, command, film } = this;
    const { captain, map } = world;
    const jump = (mark: Mark) => {
      this.stand(mark);
      this.shownMinute = -1;
      void this.arrive();
    };
    return {
      pose: () => {
        const { x, y, z } = captain.at;
        return { deck: map.deckAt(z), x, y, z, yaw: captain.yaw, pitch: captain.pitch };
      },
      face: (x, y, pitch = 0) => captain.face(x, y, pitch),
      goTo: (name) => {
        const mark = this.marks.get(name);
        if (mark) jump(mark);
        return mark !== undefined;
      },
      place: (deck, x, y, yaw) => {
        const z = map.floorOf(deck);
        const place = map.at(x, y, z);
        if (place) jump({ place, x, y, z, yaw, pitch: 0 });
      },
      marks: () => [...this.marks.keys()],
      way: (name) => {
        const to = this.marks.get(name);
        if (!to) return null;
        const { place, x, y, z } = captain.at;
        const start = this.routes.grid(place).nearest(x, y, z, 1.5) ?? ([x, y, z] as const);
        const route = this.routes.find(
          { place, at: start },
          { place: to.place, at: [to.x, to.y, to.z] },
        );
        return route && [...route.points];
      },
      seated: () => captain.chair !== null,
      prompt: () => gameUi.get().target?.label ?? null,
      ready: () => !this.hurry,
      sharp: async (on) => {
        this.sharp = on;
        this.frozen = false;
        this.fit();
        const { frames } = this;
        await this.until(() => this.frames > frames);
        this.frozen = on;
      },
      frames: () => this.frames,
      mode: () => gameUi.get().mode,
      who: () => this.who.file,
      time: () => this.clock.time,
      crew: () =>
        life.people.map(({ member, ...one }) => ({
          id: member.id,
          name: callSign(member),
          deck: one.deck,
          x: one.x,
          y: one.y,
          z: one.z,
          yaw: one.yaw,
          pose: one.pose,
          activity: one.activity,
          space: one.space,
          settled: one.settled,
          greeting: one.greeting,
        })),
      speech: () => {
        const { bubble } = speech.get();
        return bubble && { name: bubble.name, text: bubble.text, onScreen: bubble.x !== null };
      },
      command: () => ({
        budget: command.value('budget'),
        readiness: command.value('readiness'),
        crew: command.value('crew'),
        highCommand: command.value('highCommand'),
        fatigue: command.value('fatigue'),
        relations: Object.fromEntries(
          [...command.characters].map((id) => [id, command.value(`rel.${id}`)]),
        ),
        flags: [...command.flags],
      }),
      event: () => {
        const { active } = events.director;
        return active && { id: active.event.id, status: active.status, room: active.room };
      },
      eventsDone: () => [...events.director.finished],
      film: () =>
        gameUi.get().mode === 'film'
          ? {
              shot: film.cue?.shot.id ?? null,
              time: film.time,
              length: film.length,
              line: filmUi.get().line?.text ?? null,
              waiting: filmUi.get().waiting,
            }
          : null,
      toShot: (id, seconds = 0, stay = false) => {
        const cue = film.cues.find(({ shot }) => shot.id === id);
        if (cue) film.jump(cue.from + seconds, stay);
        return cue !== undefined;
      },
      shots: () => film.cues.map(({ shot }) => [shot.id, shot.seconds]),
      door: (a, b) => {
        const gate = map.gates.find(
          (one) => (one.a === a && one.b === b) || (one.a === b && one.b === a),
        );
        return gate ? world.share(gate) : null;
      },
      lift: () =>
        world.lift && { deck: world.lift.deck, z: world.lift.z, moving: world.lift.moving },
    };
  }
}

const AT = new Vector3();
/** For players who don't want things to move by themselves, the beam on the scope stands still. */
const STILL = matchMedia('(prefers-reduced-motion: reduce)');

/** The keys that take the captain away from a display. */
const AWAY = new Set([
  ...['KeyE', 'Escape', 'Space', 'Enter', 'KeyW', 'KeyA', 'KeyS', 'KeyD'],
  ...['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'],
]);

/** The keys that get the captain up from their chair. */
const STEPS = new Set([
  ...['KeyW', 'KeyA', 'KeyS', 'KeyD'],
  ...['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'],
]);

/** The arrow keys turn the ship on the tablet: degrees round and up. */
const TURNS: Readonly<Record<string, readonly [number, number]>> = {
  ArrowLeft: [18, 0],
  ArrowRight: [-18, 0],
  ArrowUp: [0, 10],
  ArrowDown: [0, -10],
};

/** How much of the day's lamps are on at a minute: 1 from `day` to `night`, fading over `long`. */
function share(minute: number, day: number, night: number, long: number): number {
  const ease = (from: number) => {
    const t = Math.min(1, Math.max(0, (minute - from) / long));
    return t * t * (3 - 2 * t);
  };
  return ease(day) * (1 - ease(night));
}
