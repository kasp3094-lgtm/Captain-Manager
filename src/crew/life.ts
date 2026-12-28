/**
 * The crew going about their day: who is where, walking where, doing what. Everyone follows their
 * plan of the day (src/sim/schedule.ts) by the ship's clock. They set off early enough to arrive
 * on time, walk through doors, passages and stairwells, and take a free place when they get
 * there: their post at a console, a seat at a mess table, their own bunk. Patrols and people at
 * leisure move about a room now and then, those standing about find someone to talk to, and
 * everyone makes way for the captain, with a salute or a nod (courtesy.ts has the rules).
 *
 * Plain maths with no 3D library: src/render/crowd.ts draws what this says, and the unit tests
 * run whole days of it in Node.
 */
import type { Routine } from '../content/crew';
import { hash, type CrewMember } from '../sim/crew';
import { Rng } from '../sim/rng';
import { DAY, blockAt, dayPlan, type Activity, type Block } from '../sim/schedule';
import type { Spot3 } from '../ship/grid';
import { onFlight, type Gate, type ShipMap } from '../ship/map';
import { Routes, type End } from '../ship/routes';
import {
  STANDING,
  asideFrom,
  fromWay,
  greetingOf,
  inTheWay,
  passing,
  type Greeting,
  type Moving,
} from './courtesy';
import { Spots, edgeOf, heading, standingAt, type Spot } from './spots';

/** How the crew walk (balance.yaml `crew`) and how fast ship's time runs at normal speed. */
export interface LifeTuning {
  /** Metres per second. */
  readonly walkSpeed: number;
  /** Ship minutes per second at normal speed (balance.yaml `time.minutesPerSecond`). */
  readonly minutesPerSecond: number;
}

export type Posture = 'stand' | 'walk' | 'sit' | 'lie' | 'work' | 'run';

/** What the renderer and the dialog need to know about one crew member, this frame. */
export interface CrewView {
  readonly member: CrewMember;
  /** The room, passage or stairwell they are in now. */
  readonly space: string;
  readonly deck: number;
  /** On the plan, metres; and the height of their feet above the lowest deck. */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Where they face: degrees clockwise on the plan from starboard. */
  readonly yaw: number;
  readonly pose: Posture;
  /** Metres a second; 0 unless they are walking. */
  readonly speed: number;
  /** What they're doing, or on their way to do. */
  readonly activity: Activity;
  /** At their spot rather than on the way to it. */
  readonly settled: boolean;
  /** Where they are or are about to be, if they aren't walking. */
  readonly spot: Spot | null;
  /** Sitting on the edge of a bunk, on the way in or out of it: how high that is above their feet. */
  readonly perch: number | null;
  /** A new number whenever they start something else: walk, sit down, get up. */
  readonly stint: number;
  /** Who or what they are turned to, and whether it is they who speak. */
  readonly attention: Attention | null;
  /** How they greet the captain, while they do. */
  readonly greeting: Greeting | null;
}

export interface Attention {
  readonly x: number;
  readonly y: number;
  /** Height of what they look at above the lowest deck; the eyes of someone standing if absent. */
  readonly z?: number;
  readonly speaking: boolean;
}

/** The captain, whom the crew make way for. */
export interface CaptainAt {
  readonly place: { readonly id: string };
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/** The captain as the crew see them come: also how fast, up or down as well. */
interface Coming extends CaptainAt, Moving {
  readonly vz: number;
}

/** Straight-line distance times this is about what a walk comes to. */
const DETOUR = 1.25;
/** Degrees a second. */
const TURN = 260;
/** Seconds to sit down or get up, and to climb into a bunk or out of it. */
const SEAT = 0.95;
const BUNK = 1.6;
/** On stairs people go slower. */
const STAIRS = 0.42;
/** How much faster someone an event needs comes while they are out of sight. */
const CALLED = 3;
/** How long someone waits for the captain to move where there is no way round them. */
const PATIENCE = 1.2;
/** How fast people step aside, metres per second. */
const SIDEWAYS = 1.2;
/** From how far off people notice the captain, in metres. */
const NOTICE = 9;
/** How long people stand aside at most, also at a door the captain is about to come through, and how
 * long still when the captain has gone by (seconds). */
const STAND_ASIDE = 4;
const HOLD_DOOR = 8;
const GONE = 0.25;
/** How far ahead of them people look for the captain in a doorway, and how near to it the captain is. */
const DOORWAY = 1.9;
const COMING = 3;
/** How close the captain comes to someone who greets them: on their feet, or busy (metres). */
const GREET = 2.3;
const GLANCE = 1.7;
/** How long a nod takes, and a salute at least and at most (seconds). */
const NOD = 0.9;
const SALUTE = [1.1, 2.6] as const;
/** Nobody greets the captain again for this long (seconds). */
const GREETED = 75;
/** This many people at most plan a walk per update; the rest wait for the next. */
const PLANS = 1;
/** People keep this far behind whoever walks in front of them, in metres. */
const FOLLOW = 0.95;
/** People open doors this far ahead of them, in metres. */
const AHEAD = 1.25;
/** Whoever waits for their turn at a stack of bunks stands this far from it, in metres. */
const QUEUE = 1.1;

class Walker implements CrewView {
  space = '';
  deck = 0;
  x = 0;
  y = 0;
  z = 0;
  yaw = 0;
  pose: Posture = 'stand';
  speed = 0;
  activity: Activity = 'duty';
  settled = false;
  spot: Spot | null = null;
  perch: number | null = null;
  stint = 0;
  attention: Attention | null = null;

  /** The block they're in or heading to. */
  block: Block | null = null;
  /** The walk under way: its points, which doorways it goes through, and the point ahead. */
  points: readonly Spot3[] = [];
  gates: ReadonlyMap<number, Gate> = new Map();
  next = 0;
  /** Where they are on the line of their walk; they may step a little aside of it. */
  onLine: readonly [number, number] = [0, 0];
  /** Sitting down (1) or getting up (-1), and how far along that is. */
  shift: { way: 1 | -1; steps: Step[]; from: Spot3; yaw: number; time: number } | null = null;
  /** Ship minutes before the next block at which they set off. */
  lead = 0;
  /** Ship time (total minutes) at which they next look for a better spot, or move about. */
  nextLook = 0;
  restless = 0;
  /** Seconds spent waiting for the captain, and how far to the right of their line they step. */
  waited = 0;
  aside = 0;
  /**
   * Standing aside for the captain, or still for a salute: how far from where they'd be they go for it,
   * until when at most (seconds of crew time), and for how long it hasn't been needed (seconds). Null:
   * nothing of the kind. `door`: the captain is about to come through it.
   */
  room: {
    to: readonly [number, number];
    until: number;
    spare: number;
    door: Gate | null;
  } | null = null;
  /** How far they are from where they'd be, on account of that. */
  off: readonly [number, number] = [0, 0];
  greeting: Greeting | null = null;
  /** When the greeting under way began, or the last one (seconds of crew time). */
  greeted = -Infinity;
  /** Until when (seconds of crew time) they attend to someone who spoke to them. */
  until = 0;
  /** Where an event needs them, whatever their plan says; null to follow the plan. */
  override: Block | null = null;
  /** The very spot where they wait for it, if it has to be a certain one. */
  kept: Spot | null = null;
  /** Someone nearby to chat with, without words the captain can hear. */
  buddy: Walker | null = null;
  leads = false;
  readonly rhythm: number;
  private readonly plans = new Map<number, Block[]>();

  constructor(
    readonly member: CrewMember,
    /** Their place among everyone aboard. */
    readonly number: number,
    readonly pace: number,
    /** How far they stray from the usual line in a passage. */
    readonly lane: number,
    readonly rng: Rng,
    private readonly routine: Routine,
  ) {
    this.rhythm = rng.next() * Math.PI * 2;
  }

  /** The block at a ship time (total minutes since day 0). */
  blockAt(total: number): Block {
    const day = Math.floor(total / DAY);
    return blockAt(this.plan(day), total - day * DAY);
  }

  /** The next block that is somewhere else or something else, after the one at `total`. */
  upcoming(total: number): { block: Block; starts: number } {
    const current = this.blockAt(total);
    let day = Math.floor(total / DAY);
    let end = day * DAY + current.to;
    for (let i = 0; i < 6; i++) {
      day = Math.floor(end / DAY);
      const block = blockAt(this.plan(day), end - day * DAY);
      if (!sameStint(block, current)) return { block, starts: end };
      end = day * DAY + block.to;
    }
    return { block: current, starts: end };
  }

  private plan(day: number): Block[] {
    let plan = this.plans.get(day);
    if (!plan) {
      plan = dayPlan(this.member, this.routine, day);
      this.plans.set(day, plan);
      // Keep yesterday, today and tomorrow.
      for (const key of this.plans.keys())
        if (key < day - 1 || key > day + 1) this.plans.delete(key);
    }
    return plan;
  }
}

/** Part of sitting down, lying down or getting up: into which pose, where to, facing where, in how many seconds. */
interface Step {
  readonly pose: Posture;
  readonly to: Spot3;
  /** Null to keep facing the way they do. */
  readonly yaw: number | null;
  readonly long: number;
  readonly perch?: number;
}

/** Waiting in a room for an event, whatever the plan of the day says. */
function waiting(room: string): Block {
  return { from: 0, to: DAY, activity: 'duty', room };
}

/** Same activity in the same place: no need to move. */
function sameStint(a: Block | null, b: Block | null): boolean {
  return a !== null && b !== null && a.activity === b.activity && a.room === b.room;
}

/** The whole crew, moving about the ship. */
export class CrewLife {
  readonly people: readonly CrewView[];
  readonly spots: Spots;
  /** Seconds of crew time so far. */
  seconds = 0;
  /** Whether the captain can see someone: those called for hurry while nobody is looking. */
  seen: (id: string) => boolean = () => true;
  /** Whether a door stands open wide enough to see each other through it. */
  open: (gate: Gate) => boolean = () => true;
  /** Whether people greet the captain and stand aside: not in the middle of a scene. */
  courteous = true;
  /** The captain as the crew see them. */
  private captain: Coming | null = null;
  private readonly walkers: readonly Walker[];
  private readonly byId: ReadonlyMap<string, Walker>;
  private readonly claims = new Map<string, Walker>();
  private budget = 0;
  private now: number;

  constructor(
    private readonly map: ShipMap,
    private readonly routes: Routes,
    members: readonly CrewMember[],
    private readonly routine: Routine,
    private readonly tuning: LifeTuning,
    /** Ship time to start at, total minutes since day 0. */
    now: number,
    seed: number,
    /** Called each frame for a doorway someone is about to go through. */
    private readonly onDoor: (gate: Gate) => void = () => {},
  ) {
    this.spots = new Spots(map, routes, routine);
    this.walkers = members.map((member, i) => {
      const rng = Rng.fromSeed((hash(member.id) ^ seed) | 0);
      const pace = tuning.walkSpeed * (0.88 + rng.next() * 0.24);
      return new Walker(member, i, pace, rng.next() * 2 - 1, rng, routine);
    });
    this.byId = new Map(this.walkers.map((walker) => [walker.member.id, walker]));
    this.people = this.walkers;
    this.now = now;
    this.restart(now);
  }

  /**
   * Everyone where their plan of the day puts them at `now`, already settled in: the start of
   * the game, or a saved game loaded. `summoned` (crew id → room) are waiting where an event
   * needs them instead, until dismissed.
   */
  restart(now: number, summoned: ReadonlyMap<string, string> = new Map()): void {
    this.now = now;
    this.claims.clear();
    for (const walker of this.walkers) {
      walker.override = null;
      walker.kept = null;
      walker.spot = null;
      walker.settled = false;
      walker.buddy = null;
      walker.attention = null;
      walker.until = 0;
      this.relax(walker);
      walker.greeted = -Infinity;
    }
    const place = (walker: Walker, block: Block) => {
      walker.block = block;
      walker.activity = block.activity;
      const spot = this.choose(walker, block);
      if (!spot) return;
      this.claims.set(spot.id, walker);
      walker.spot = spot;
      this.settle(walker);
    };
    // The summoned first, so they get the posts in the room they're waiting in.
    for (const [id, room] of summoned) {
      const walker = this.byId.get(id);
      if (!walker || !this.map.places.has(room)) continue;
      walker.override = waiting(room);
      place(walker, walker.override);
    }
    for (const walker of this.walkers) if (!walker.override) place(walker, walker.blockAt(now));
  }

  person(id: string): CrewView | undefined {
    return this.byId.get(id);
  }

  /**
   * Moves everyone on by `seconds` of crew time (real seconds times the time scale), with the
   * ship's clock at `now` (total minutes since day 0).
   */
  update(seconds: number, now: number, captain: CaptainAt | null): void {
    this.seconds += seconds;
    this.now = now;
    this.budget = PLANS;
    this.follow(captain, seconds);
    for (const walker of this.walkers) {
      if (walker.until > 0 && walker.until <= this.seconds) {
        walker.until = 0;
        walker.attention = null;
      }
      this.courtesy(walker, seconds);
      if (walker.shift) this.shift(walker, seconds);
      else if (this.stepsAside(walker, seconds))
        walker.speed = walker.pose === 'walk' ? SIDEWAYS : 0;
      else if (walker.points.length > 0) this.walk(walker, seconds);
      else this.stay(walker);
      this.company(walker, seconds);
    }
  }

  /** Has someone turn to a point (whoever they're talking to) for a while; walkers stop. */
  attend(id: string, to: Omit<Attention, 'speaking'>, seconds: number, speaking: boolean): void {
    const walker = this.byId.get(id);
    if (!walker) return;
    walker.attention = { ...to, speaking };
    walker.until = this.seconds + seconds;
  }

  /**
   * Sends someone to a room to wait there (an event needs them) until released, whatever their
   * plan says; `spot`: on this very spot. They set off at once, even from the middle of another walk.
   */
  summon(id: string, room: string, spot?: { readonly at: Spot3; readonly yaw: number }): void {
    const walker = this.byId.get(id);
    const place = this.map.places.get(room);
    if (!walker || !place) return;
    walker.override = waiting(room);
    walker.kept = spot ? standingAt(place, id, spot.at, spot.yaw) : null;
    // Whoever has to wait for their turn to get out of their bunk sets off after that (stay).
    if (walker.settled && walker.spot && this.crowded(walker, walker.spot)) return;
    if (walker.kept || walker.block?.room !== room || walker.block.activity !== 'duty')
      this.setOff(walker, walker.override);
  }

  /**
   * Puts someone on their feet at a point at once, for a scene, while the picture is dark. They wait
   * in the room until dismissed; `keep`: on that very spot.
   */
  stage(id: string, room: string, at: Spot3, yaw: number, keep = false): void {
    const walker = this.byId.get(id);
    const place = this.map.places.get(room);
    if (!walker || !place) return;
    this.release(walker);
    this.part(walker);
    this.relax(walker);
    walker.override = walker.block = waiting(room);
    walker.activity = 'duty';
    walker.spot = standingAt(place, id, at, yaw);
    walker.kept = keep ? walker.spot : null;
    this.claims.set(walker.spot.id, walker);
    this.settle(walker);
  }

  /** Lets someone summoned go back to their day. */
  dismiss(id: string): void {
    const walker = this.byId.get(id);
    if (walker) walker.override = walker.kept = null;
  }

  /** Puts someone where their day has them at once: while the picture is dark. */
  whisk(id: string): void {
    const walker = this.byId.get(id);
    if (!walker) return;
    this.release(walker);
    this.part(walker);
    this.relax(walker);
    walker.override = walker.kept = null;
    walker.attention = null;
    walker.until = 0;
    const block = (walker.block = walker.blockAt(this.now));
    walker.activity = block.activity;
    walker.spot = this.choose(walker, block);
    if (walker.spot) this.claims.set(walker.spot.id, walker);
    this.settle(walker);
  }

  // ---- Staying put --------------------------------------------------------------------------

  private stay(walker: Walker): void {
    const { now } = this;
    // Nobody walks off in the middle of a word with someone.
    if (walker.until > this.seconds) return;
    const wanted = walker.override ?? walker.blockAt(now + walker.lead);
    const { block } = walker;
    const leaves = !sameStint(wanted, block);
    if (!leaves && now < walker.nextLook) return;
    // Planning a walk takes a moment: when this update's share is spent, they go next time. And
    // bunkmates take turns: whoever lies there waits until the others are out of the way.
    if (this.budget <= 0 || (walker.spot && this.crowded(walker, walker.spot))) return;
    if (leaves || !block) {
      this.setOff(walker, wanted);
      return;
    }
    if (walker.kept) return;
    walker.nextLook = now + 2 + walker.rng.next() * 3;
    // A better spot now free (their own bunk, their post), or time to move about the room.
    if (block.activity === 'sleep' || block.activity === 'duty') {
      const best = this.best(walker, block);
      if (best && this.rank(walker, block, best) > this.rank(walker, block, walker.spot)) {
        this.go(walker, best);
        return;
      }
    }
    if (now < walker.restless) return;
    walker.restless = now + this.fidget(walker, block);
    const standing = walker.spot?.kind === 'floor';
    const moves =
      block.activity === 'patrol' ||
      (block.activity === 'leisure' && walker.rng.chance(standing ? 0.5 : 0.2)) ||
      (block.activity === 'duty' && standing && walker.rng.chance(0.35));
    if (!moves) return;
    const others = this.free(walker, block).filter((spot) => spot !== walker.spot);
    const spot =
      block.activity === 'patrol'
        ? this.choose(walker, block)
        : others.length > 0
          ? walker.rng.pick(others)
          : this.stand(walker, block.room);
    if (spot) this.go(walker, spot);
  }

  /** How long someone stays before moving about the room, in ship minutes. */
  private fidget(walker: Walker, block: Block): number {
    const brief = block.activity === 'patrol' && !walker.spot?.trade;
    return brief ? 4 + walker.rng.next() * 6 : 8 + walker.rng.next() * 16;
  }

  // ---- Setting off --------------------------------------------------------------------------

  /** Leaves for the next block: picks a spot there and plans the walk. */
  private setOff(walker: Walker, block: Block): void {
    walker.block = block;
    walker.activity = block.activity;
    this.release(walker);
    this.go(walker, this.choose(walker, block));
  }

  private go(walker: Walker, spot: Spot | null): void {
    this.budget--;
    this.release(walker);
    this.part(walker);
    const from = walker.spot;
    // Already getting up: then it is only where they go next that changes.
    const rising = walker.shift?.way === -1 ? walker.shift.steps.at(-1)!.to : null;
    const sat =
      !rising && (walker.settled || walker.shift !== null) && from !== null && seated(from);
    walker.spot = spot;
    walker.waited = 0;
    if (!spot) return;
    this.claims.set(spot.id, walker);
    // From a seat, first up and clear of it.
    const start = rising ?? (sat ? from.approach : this.clear(walker));
    const here = this.map.places.get(walker.space) ?? spot.place;
    const route = this.routes.find(
      { place: here, at: start },
      { place: spot.place, at: spot.approach },
      walker.lane,
    );
    walker.settled = false;
    walker.attention = null;
    walker.until = 0;
    walker.room = null;
    walker.greeting = null;
    if (!route) {
      // No way there (it shouldn't happen: the tests walk to every spot).
      this.settle(walker);
      return;
    }
    walker.points = route.points;
    walker.gates = route.gates;
    walker.next = 1;
    walker.aside = 0;
    walker.off = [0, 0];
    walker.onLine = [start[0], start[1]];
    if (sat) this.begin(walker, -1, up(from, start));
    else if (!rising) walker.shift = null;
  }

  /** Somewhere to start a walk from: where they are, or the nearest clear floor. */
  private clear(walker: Walker): Spot3 {
    const place = this.map.places.get(walker.space);
    const at: Spot3 = [walker.x, walker.y, walker.z];
    if (!place) return at;
    const grid = this.routes.grid(place);
    return grid.node(...at, 0.5) >= 0 ? at : (grid.nearest(...at, 1.2) ?? at);
  }

  private release(walker: Walker): void {
    const { spot } = walker;
    if (spot && this.claims.get(spot.id) === walker) this.claims.delete(spot.id);
  }

  // ---- Spots --------------------------------------------------------------------------------

  private free(walker: Walker, block: Block): Spot[] {
    return this.spots.in(block.room).filter((spot) => {
      const holder = this.claims.get(spot.id);
      if (holder && holder !== walker) return false;
      if (!spot.jobs.has(block.activity)) return false;
      if (spot.trade && spot.trade !== walker.member.department) return false;
      // Bunks are for their own sleepers.
      return spot.bunk === null || this.isOwnBunk(walker, spot);
    });
  }

  private isOwnBunk(walker: Walker, spot: Spot): boolean {
    const { berth } = walker.member;
    return berth !== null && spot.place.id === berth.room && spot.bunk === berth.rack;
  }

  /** How much someone wants a spot: their own bunk, their post, furniture, open floor. */
  private rank(walker: Walker, block: Block, spot: Spot | null): number {
    if (!spot) return -1;
    if (block.activity === 'sleep') return this.isOwnBunk(walker, spot) ? 3 : 0;
    if (block.activity === 'duty' && spot.kind === walker.member.post) return 3;
    if (spot.kind === 'floor') return 1;
    // Whoever has no post here leaves other people's alone.
    return block.activity === 'duty' && this.postsIn(block.room).has(spot.kind) ? 0 : 2;
  }

  private postsIn(room: string): ReadonlySet<string> {
    let posts = this.posts.get(room);
    if (!posts) {
      const here = this.walkers.filter(({ member }) => member.station === room);
      posts = new Set(here.flatMap(({ member }) => member.post ?? []));
      this.posts.set(room, posts);
    }
    return posts;
  }
  private readonly posts = new Map<string, ReadonlySet<string>>();

  /** The free furniture someone would choose for a block, or null if it is all taken. */
  private best(walker: Walker, block: Block): Spot | null {
    const free = this.free(walker, block);
    if (free.length === 0) return null;
    if (block.activity === 'leisure') {
      // In their quarters about half read in their bunk; the rest sit about.
      const bunk = free.find((spot) => spot.bunk !== null);
      const others = free.filter((spot) => spot !== bunk);
      if (bunk && (others.length === 0 || walker.rng.chance(0.4))) return bunk;
      return walker.rng.pick(others);
    }
    const top = Math.max(...free.map((spot) => this.rank(walker, block, spot)));
    return walker.rng.pick(free.filter((spot) => this.rank(walker, block, spot) === top));
  }

  /** Where someone goes for a block: some furniture, or a place to stand. */
  private choose(walker: Walker, block: Block): Spot | null {
    if (walker.kept && block === walker.override) return walker.kept;
    if (block.activity === 'patrol') {
      const found = walker.rng.chance(0.6) ? this.rounds(walker, block.room) : null;
      return found ?? this.stand(walker, block.room);
    }
    // At leisure a few always stand about and talk.
    if (block.activity === 'leisure' && walker.rng.chance(0.25)) {
      const spot = this.stand(walker, block.room);
      if (spot) return spot;
    }
    const best = this.best(walker, block);
    if (best && this.rank(walker, block, best) >= 1) return best;
    return this.stand(walker, block.room) ?? best;
  }

  /**
   * What someone on their rounds looks after in a room: their own post if it is here, a job for
   * their department, or a screen or a noticeboard that is nobody's post.
   */
  private rounds(walker: Walker, room: string): Spot | null {
    const { post, department } = walker.member;
    const posts = this.postsIn(room);
    const free = this.spots.in(room).filter((spot) => {
      if (this.claims.has(spot.id) || !spot.jobs.has('duty')) return false;
      if (spot.trade) return spot.trade === department;
      return spot.kind === post || (spot.use?.pose === 'stand' && !posts.has(spot.kind));
    });
    const own = free.filter((spot) => spot.trade || spot.kind === post);
    const some = own.length > 0 ? own : free;
    return some.length > 0 ? walker.rng.pick(some) : null;
  }

  /** Somewhere to stand, next to someone to talk to if they have the time. */
  private stand(walker: Walker, room: string): Spot | null {
    const others = [...this.claims.values()].flatMap((other) =>
      other !== walker && other.spot?.place.id === room ? [other.spot] : [],
    );
    const { activity } = walker;
    const company =
      activity === 'leisure' || (activity === 'patrol' && walker.rng.chance(0.4))
        ? [...this.claims.values()].filter(
            (other) =>
              other !== walker &&
              other.settled &&
              !other.buddy &&
              other.spot?.place.id === room &&
              talks(other),
          )
        : [];
    const friend = company.length > 0 ? walker.rng.pick(company) : null;
    return this.spots.floor(room, walker.member.id, walker.rng, others, friend?.spot ?? undefined);
  }

  // ---- Arriving ---------------------------------------------------------------------------

  /** Starts to sit or lie down (1) or to get up (-1). */
  private begin(walker: Walker, way: 1 | -1, steps: Step[]): void {
    walker.speed = 0;
    this.step(walker, way, steps);
  }

  private step(walker: Walker, way: 1 | -1, steps: Step[]): void {
    const [{ pose, perch }] = steps as [Step];
    walker.shift = {
      way,
      steps,
      from: [walker.x, walker.y, walker.z],
      yaw: walker.yaw,
      time: 0,
    };
    walker.stint++;
    walker.pose = pose;
    walker.perch = perch ?? null;
  }

  private shift(walker: Walker, seconds: number): void {
    const shift = walker.shift!;
    const { way, from } = shift;
    const [{ to, yaw, long }, ...rest] = shift.steps as [Step, ...Step[]];
    shift.time += seconds;
    const t = Math.min(1, shift.time / long);
    const e = t * t * (3 - 2 * t);
    walker.x = from[0] + (to[0] - from[0]) * e;
    walker.y = from[1] + (to[1] - from[1]) * e;
    walker.z = from[2] + (to[2] - from[2]) * e;
    if (yaw !== null) walker.yaw = shift.yaw + between(shift.yaw, yaw) * e;
    if (t < 1) return;
    if (rest.length > 0) return this.step(walker, way, rest);
    walker.shift = null;
    walker.perch = null;
    if (way > 0) this.settle(walker);
    else walker.stint++;
  }

  /** At the spot: works out when to leave for what comes next. */
  private settle(walker: Walker): void {
    const { now } = this;
    const spot = walker.spot;
    walker.points = [];
    walker.shift = null;
    walker.perch = null;
    walker.settled = true;
    walker.speed = 0;
    walker.aside = 0;
    walker.off = [0, 0];
    walker.nextLook = now + 1 + walker.rng.next() * 2;
    walker.restless = now + this.fidget(walker, walker.block!);
    if (spot) {
      walker.x = spot.x;
      walker.y = spot.y;
      walker.z = spot.z;
      walker.yaw = spot.yaw;
      walker.space = spot.place.id;
      const pose = postureAt(spot);
      // An upper bunk is nearer to the deck above, but belongs to this one.
      walker.deck = pose === 'lie' ? spot.place.deck : this.map.deckAt(spot.z);
      if (walker.pose !== pose || pose === 'stand') walker.stint++;
      walker.pose = pose;
    }
    this.pair(walker);
    // Set off for what comes next early enough to be there on time, give or take; but the watch
    // stays at its post until the hour, so the relief arrives before they leave.
    const { block, starts } = walker.upcoming(now);
    const onWatch = walker.activity === 'duty' || walker.activity === 'patrol';
    walker.lead = onWatch
      ? 0
      : Math.min(
          this.travel(walker, block.room) * this.tuning.minutesPerSecond + walker.rng.next() * 4,
          Math.max(0, starts - now),
        );
  }

  /** About how long a walk from where someone is to a room takes, in seconds. */
  private travel(walker: Walker, room: string): number {
    const from = this.map.places.get(walker.space);
    const to = this.map.places.get(room);
    if (!from || !to || from === to) return 4;
    const [x0, y0, z, x1, y1] = to.box;
    const start: End = { place: from, at: [walker.x, walker.y, walker.z] };
    const end: End = { place: to, at: [(x0 + x1) / 2, (y0 + y1) / 2, z] };
    const metres = this.routes.distance(start, end);
    return Number.isFinite(metres) ? (metres * DETOUR) / walker.pace : 0;
  }

  // ---- Walking ------------------------------------------------------------------------------

  private walk(walker: Walker, seconds: number): void {
    // Stop for whoever talks to them, for the captain where there is no way round, for a while, and
    // for whoever is before them at their bunk.
    const { captain } = this;
    const talking = walker.until > this.seconds;
    const blocked = captain !== null && this.meets(walker, captain);
    if (blocked) walker.waited += seconds;
    if (talking || (blocked && walker.waited < PATIENCE) || this.queues(walker)) {
      this.poses(walker, 'stand');
      walker.speed = 0;
      return;
    }
    this.poses(walker, 'walk');
    const { points } = walker;
    let far = points[walker.next]!;
    const steep = Math.abs(far[2] - walker.z) > 0.3;
    const called = walker.override !== null && !this.seen(walker.member.id);
    const pace = walker.pace * (steep ? STAIRS : 1);
    const goal = called ? pace * CALLED : Math.min(pace, this.behind(walker));
    walker.speed += (goal - walker.speed) * (1 - Math.exp(-5 * seconds));
    let left = walker.speed * seconds;
    let [x, y] = walker.onLine;
    let { z } = walker;
    while (left > 0) {
      const dx = far[0] - x;
      const dy = far[1] - y;
      const gap = Math.hypot(dx, dy);
      if (gap > left) {
        x += (dx / gap) * left;
        y += (dy / gap) * left;
        z += (far[2] - z) * (left / gap);
        left = 0;
      } else {
        [x, y, z] = far;
        left -= gap;
        const gate = walker.gates.get(walker.next);
        if (gate) this.enter(walker, gate);
        walker.next++;
        const after = points[walker.next];
        if (!after) break;
        far = after;
      }
    }
    // Face a little further along the way than the next step, so corners come out round.
    const [tx, ty] = this.further(walker, x, y, 0.55);
    if (Math.hypot(tx - x, ty - y) > 0.03)
      walker.yaw = turn(walker.yaw, heading(x, y, tx, ty), TURN * seconds);
    // Step round whoever is in the way until they are past, then back to their own line.
    const side = this.around(walker, captain && this.nears(walker, captain) ? captain : null);
    const most = SIDEWAYS * seconds;
    const change = (side - walker.aside) * (1 - Math.exp(-(side === 0 ? 2.2 : 4.5) * seconds));
    walker.aside += Math.max(-most, Math.min(most, change));
    walker.off = towards(walker.off, [0, 0], most * 0.7);
    const a = (walker.yaw * Math.PI) / 180;
    walker.onLine = [x, y];
    walker.x = x + Math.cos(a) * walker.aside + walker.off[0];
    walker.y = y + Math.sin(a) * walker.aside + walker.off[1];
    walker.z = z;
    walker.deck = this.map.deckAt(z);
    this.openDoors(walker);
    if (walker.next >= points.length) this.arrive(walker);
  }

  /** Whether someone on their way to their bunk is there but has to wait for their turn. */
  private queues(walker: Walker): boolean {
    const { spot } = walker;
    if (!spot || walker.space !== spot.place.id || postureAt(spot) !== 'lie') return false;
    const [x, y] = spot.approach;
    return Math.hypot(x - walker.x, y - walker.y) < QUEUE && this.crowded(walker, spot);
  }

  /**
   * Bunks are stacked, and there is room for one at a time beside them: whether someone else is
   * just climbing in or out where `spot` is, or walks off from there.
   */
  private crowded(walker: Walker, spot: Spot): boolean {
    if (postureAt(spot) !== 'lie') return false;
    const [x, y] = edgeOf(spot).at;
    const [ax, ay] = spot.approach;
    return this.walkers.some((other) => {
      if (other === walker || other.space !== spot.place.id) return false;
      if (other.shift) return Math.hypot(other.x - x, other.y - y) < 0.8;
      return other.pose === 'walk' && Math.hypot(other.x - ax, other.y - ay) < 0.7;
    });
  }

  /** How fast someone can go without walking into whoever goes the same way in front of them. */
  private behind(walker: Walker): number {
    const a = (walker.yaw * Math.PI) / 180;
    const [fx, fy] = [Math.sin(a), -Math.cos(a)];
    let most = Infinity;
    for (const other of this.walkers) {
      if (other === walker || other.space !== walker.space || other.pose !== 'walk') continue;
      const dx = other.x - walker.x;
      const dy = other.y - walker.y;
      const gap = Math.hypot(dx, dy);
      if (gap > FOLLOW * 1.6 || Math.abs(other.z - walker.z) > 1.2) continue;
      const b = (other.yaw * Math.PI) / 180;
      const same = Math.sin(b) * fx - Math.cos(b) * fy > 0.5;
      // Side by side is fine; two in the same place: the one with the smaller number goes first.
      const ahead = dx * fx + dy * fy;
      const first = gap > 0.12 ? ahead > gap * 0.7 : other.number < walker.number;
      if (same && first) most = Math.min(most, other.speed * Math.max(0, gap / FOLLOW));
    }
    return most;
  }

  /** How far to the right (or left, if below 0) someone steps to get past whoever is in front. */
  private around(walker: Walker, captain: CaptainAt | null): number {
    const a = (walker.yaw * Math.PI) / 180;
    const [fx, fy] = [Math.sin(a), -Math.cos(a)];
    // Someone they are already stepping round counts until they are past them.
    const past = Math.abs(walker.aside) > 0.05 ? -0.4 : 0.5;
    let who: { readonly x: number; readonly y: number } | null = captain;
    let least = 1.3;
    if (!who)
      for (const other of this.walkers) {
        if (other === walker || other.space !== walker.space) continue;
        const dx = other.x - walker.x;
        const dy = other.y - walker.y;
        const gap = Math.hypot(dx, dy);
        if (gap >= least || Math.abs(other.z - walker.z) > 0.8) continue;
        const ahead = (dx * fx + dy * fy) / Math.max(gap, 1e-6);
        if (ahead < past) continue;
        who = other;
        least = gap;
      }
    if (!who) return 0;
    const [lx, ly] = walker.onLine;
    const right = (who.x - lx) * -fy + (who.y - ly) * fx;
    const place = this.map.places.get(walker.space);
    if (!place) return 0;
    const grid = this.routes.grid(place);
    const near = right > 0 ? 1 : -1;
    // The shorter way round if there is floor, else the other; where it's narrow, a tight squeeze.
    const widest = captain ? 1 : 0.75;
    for (const room of captain ? [0.85, 0.7, 0.55, 0.45, 0.3, 0.2] : [0.46, 0.34])
      for (const side of [right - near * room, right + near * room]) {
        const step = Math.max(-widest, Math.min(widest, side));
        if (grid.node(lx - fy * step, ly + fx * step, walker.z) >= 0) return step;
      }
    return 0;
  }

  /** The point some way further along someone's walk. */
  private further(walker: Walker, x: number, y: number, metres: number): readonly [number, number] {
    let left = metres;
    let at: readonly [number, number] = [x, y];
    for (let i = walker.next; i < walker.points.length; i++) {
      const [px, py] = walker.points[i]!;
      const gap = Math.hypot(px - at[0], py - at[1]);
      if (gap >= left) {
        const t = left / gap;
        return [at[0] + (px - at[0]) * t, at[1] + (py - at[1]) * t];
      }
      left -= gap;
      at = [px, py];
    }
    return at;
  }

  /** Doors slide open ahead of whoever walks up to them. */
  private openDoors(walker: Walker): void {
    let far = 0;
    let [x, y] = [walker.x, walker.y];
    for (let i = walker.next; i < walker.points.length && far < AHEAD; i++) {
      const [px, py] = walker.points[i]!;
      far += Math.hypot(px - x, py - y);
      const gate = walker.gates.get(i) ?? walker.gates.get(i - 1);
      if (gate && far < AHEAD) this.onDoor(gate);
      [x, y] = [px, py];
    }
  }

  private enter(walker: Walker, gate: Gate): void {
    walker.space = gate.a === walker.space ? gate.b : gate.a;
  }

  private arrive(walker: Walker): void {
    const { spot } = walker;
    walker.points = [];
    if (spot && (seated(spot) || spot.use)) {
      this.begin(walker, 1, down(spot));
    } else if (spot) {
      const { x, y, z, yaw } = spot;
      this.begin(walker, 1, [{ pose: 'stand', to: [x, y, z], yaw, long: 0.45 }]);
    } else this.settle(walker);
  }

  /** True when someone on their way is about to walk into the captain. */
  private meets(walker: Walker, captain: CaptainAt): boolean {
    const dx = captain.x - walker.x;
    const dy = captain.y - walker.y;
    const gap = Math.hypot(dx, dy);
    if (gap > 0.62 || Math.abs(captain.z - walker.z) > 1) {
      if (gap > 1.6) walker.waited = 0;
      return false;
    }
    const a = (walker.yaw * Math.PI) / 180;
    return (Math.sin(a) * dx - Math.cos(a) * dy) / Math.max(gap, 1e-6) > 0.6;
  }

  /** True while the captain is in front of someone on their way, or still next to them. */
  private nears(walker: Walker, captain: CaptainAt): boolean {
    if (Math.abs(captain.z - walker.z) > 1) return false;
    const [lx, ly] = walker.onLine;
    const [dx, dy] = [captain.x - lx, captain.y - ly];
    if (Math.hypot(dx, dy) > 2.6) return false;
    const a = (walker.yaw * Math.PI) / 180;
    const ahead = Math.sin(a) * dx - Math.cos(a) * dy;
    const right = Math.cos(a) * dx + Math.sin(a) * dy;
    return ahead > -0.35 && Math.abs(right) < 0.85 && this.sees(walker, captain);
  }

  // ---- Courtesy ---------------------------------------------------------------------------

  /** Works out which way the captain goes from where they were a moment ago. */
  private follow(at: CaptainAt | null, seconds: number): void {
    const was = this.captain;
    if (!at) {
      this.captain = null;
      return;
    }
    let [vx, vy, vz] = [0, 0, 0];
    if (was && seconds > 0) {
      const [dx, dy, dz] = [at.x - was.x, at.y - was.y, at.z - was.z];
      // A jump isn't walking: a game loaded, or the picture was dark for a moment.
      if (Math.hypot(dx, dy, dz) < 1.2) {
        const k = 1 - Math.exp(-seconds / 0.12);
        vx = was.vx + (dx / seconds - was.vx) * k;
        vy = was.vy + (dy / seconds - was.vy) * k;
        // On a landing between two flights they still go up, or down.
        vz = dz === 0 && dx + dy !== 0 && at.place.id === was.place.id ? was.vz : dz / seconds;
      }
    }
    this.captain = { place: at.place, x: at.x, y: at.y, z: at.z, vx, vy, vz };
  }

  /** What the captain coming by makes someone do: step aside, stop to salute, nod, or nothing at all. */
  private courtesy(walker: Walker, seconds: number): void {
    const { captain } = this;
    if (!captain || !this.notices(walker, captain)) {
      if (walker.room || walker.greeting) this.done(walker);
      return;
    }
    const goes = walker.pose === 'walk' && !walker.room && walker.points.length > 0;
    const a = (walker.yaw * Math.PI) / 180;
    const me: Moving = {
      x: walker.x,
      y: walker.y,
      vx: goes ? Math.sin(a) * walker.speed : 0,
      vy: goes ? -Math.cos(a) * walker.speed : 0,
    };
    // On their feet with nothing in their hands, on a floor they can step aside on.
    const place = this.map.places.get(walker.space);
    const stairs = place?.kind === 'stairs';
    const free =
      !walker.shift &&
      (walker.settled ? walker.spot?.kind === 'floor' : walker.points.length > 0) &&
      !(stairs && onFlight(place, walker.x, walker.y, walker.z));
    if (free) this.makeRoom(walker, captain, me, seconds);
    else walker.room = null;
    this.greet(walker, captain, me, free && !stairs);
    // Eyes on the captain meanwhile, unless they are talking to someone.
    if ((walker.room || walker.greeting) && walker.until <= this.seconds)
      walker.attention = { x: captain.x, y: captain.y, speaking: false };
  }

  /** Whether someone could take notice of the captain: near, awake, and with nothing between them. */
  private notices(walker: Walker, captain: Coming): boolean {
    if (!this.courteous || walker.pose === 'lie' || walker.pose === 'run') return false;
    if (Math.hypot(captain.x - walker.x, captain.y - walker.y) > NOTICE) return false;
    if (walker.room?.door || this.doorTo(walker, captain)) return true;
    return Math.abs(captain.z - walker.z) < 0.9 && this.sees(walker, captain);
  }

  /**
   * The doorway someone is about to go through and the captain to come out of. Two can't pass there, let
   * alone on the stairs behind it.
   */
  private doorTo(walker: Walker, captain: Coming): Gate | null {
    if (walker.settled || walker.shift || captain.place.id === walker.space) return null;
    let far = 0;
    let [x, y] = [walker.x, walker.y];
    for (let i = walker.next; i < walker.points.length && far < DOORWAY; i++) {
      const [px, py] = walker.points[i]!;
      far += Math.hypot(px - x, py - y);
      [x, y] = [px, py];
      const gate = walker.gates.get(i);
      if (!gate) continue;
      const beyond = gate.a === walker.space ? gate.b : gate.a;
      if (far > DOORWAY || beyond !== captain.place.id) return null;
      const [dx, dy, dz] = [gate.x - captain.x, gate.y - captain.y, gate.z - captain.z];
      const near = Math.hypot(dx, dy);
      // On the stairs, whichever way the flight goes: within a deck of here, and coming nearer.
      if (this.map.places.get(beyond)?.kind === 'stairs')
        return Math.abs(dz) < this.map.storey + 0.2 && dz * captain.vz >= 0 ? gate : null;
      return near < COMING && dx * captain.vx + dy * captain.vy > near * STANDING ? gate : null;
    }
    return null;
  }

  /** In the same room as the captain, or with an open doorway between the two. */
  private sees(walker: Walker, captain: CaptainAt): boolean {
    const there = captain.place.id;
    if (walker.space === there) return true;
    const [dx, dy] = [captain.x - walker.x, captain.y - walker.y];
    const length = Math.hypot(dx, dy) || 1;
    const gates = this.map.places.get(walker.space)?.gates ?? [];
    return gates.some((gate) => {
      if ((gate.a === walker.space ? gate.b : gate.a) !== there || gate.kind === 'pane')
        return false;
      const near = Math.hypot(gate.x - captain.x, gate.y - captain.y);
      // A door is only open when somebody is at it, and takes a moment to swing.
      if (gate.kind !== 'arch' && (near > 1.7 || !this.open(gate))) return false;
      const beside = Math.abs((gate.x - walker.x) * dy - (gate.y - walker.y) * dx) / length;
      return beside < gate.width / 2;
    });
  }

  /** Gets someone out of the captain's way, and keeps them there until the captain has gone by. */
  private makeRoom(walker: Walker, captain: Coming, me: Moving, seconds: number): void {
    const { room } = walker;
    const [ahead] = fromWay(captain, me.x, me.y);
    const stands = Math.hypot(captain.vx, captain.vy) < STANDING;
    if (room) {
      const far = Math.hypot(me.x - captain.x, me.y - captain.y);
      // Through the door: from now on it is as if they had met here.
      if (room.door && captain.place.id === walker.space) room.door = null;
      const wanted =
        this.seconds < room.until &&
        (room.door
          ? this.doorTo(walker, captain) !== null
          : stands
            ? far < 1.6
            : ahead > -0.35 && far < 6);
      room.spare = wanted || walker.greeting ? 0 : room.spare + seconds;
      if (room.spare > (stands ? GONE * 2 : GONE)) this.done(walker);
      else if (room.door) return;
    }
    const door = room ? null : this.doorTo(walker, captain);
    // The way the captain goes may change: then it's another step.
    const [tx, ty] = room ? this.standsAt(walker, room.to) : [me.x, me.y];
    const out = door && comingOut(door, walker.space);
    if (!out && !inTheWay(captain, room ? { x: tx, y: ty, vx: 0, vy: 0 } : me)) return;
    const floor = (x: number, y: number) => this.canStand(walker, x, y);
    const step = asideFrom(out ?? captain, { x: tx, y: ty }, floor);
    if (!step || (room && Math.hypot(...step) < 0.1)) return;
    const [bx, by] = this.standsAt(walker, [0, 0]);
    const to = [tx + step[0] - bx, ty + step[1] - by] as const;
    if (walker.room) walker.room.to = to;
    else this.halt(walker, to, door);
  }

  /** Stops someone on their way, or takes them a step from where they stand. */
  private halt(
    walker: Walker,
    to: readonly [number, number] | null,
    door: Gate | null = null,
  ): void {
    const [bx, by] = this.standsAt(walker, [0, 0]);
    walker.off = [walker.x - bx, walker.y - by];
    walker.aside = 0;
    const until = this.seconds + (door ? HOLD_DOOR : STAND_ASIDE);
    walker.room = { to: to ?? walker.off, until, spare: 0, door };
  }

  /** So far from where someone would be if it weren't for the captain: on their line, or at their spot. */
  private standsAt(walker: Walker, off: readonly [number, number]): readonly [number, number] {
    const { spot, onLine } = walker;
    const [x, y] = walker.settled && spot ? [spot.x, spot.y] : onLine;
    return [x + off[0], y + off[1]];
  }

  private poses(walker: Walker, pose: Posture): void {
    if (walker.pose !== pose) walker.stint++;
    walker.pose = pose;
  }

  /** Whether there is floor somewhere in the room someone is in, and nobody on it. */
  private canStand(walker: Walker, x: number, y: number): boolean {
    const place = this.map.places.get(walker.space);
    if (!place || this.routes.grid(place).node(x, y, walker.z) < 0) return false;
    return !this.walkers.some(
      (other) =>
        other !== walker &&
        other.space === walker.space &&
        Math.hypot(other.x - x, other.y - y) < 0.42 &&
        Math.abs(other.z - walker.z) < 0.8,
    );
  }

  /** Salutes or nods to the captain once they are near; and ends it when they are past. */
  private greet(walker: Walker, captain: Coming, me: Moving, free: boolean): void {
    const [dx, dy] = [captain.x - me.x, captain.y - me.y];
    const far = Math.hypot(dx, dy);
    const long = this.seconds - walker.greeted;
    if (walker.greeting) {
      const [least, most] = walker.greeting === 'nod' ? [NOD, NOD] : SALUTE;
      const past = fromWay(captain, me.x, me.y)[0] < -0.3 || far > GREET * 1.6;
      if (long > most || (long > least && past)) walker.greeting = null;
      return;
    }
    if (long < GREETED || walker.until > this.seconds || walker.shift) return;
    // Whoever waits behind a door for the captain to go by doesn't greet it.
    if (!this.sees(walker, captain)) return;
    const pass = passing(captain, me);
    if (!walker.room && (!pass || pass.when < -0.2)) return;
    const kind = greetingOf(walker.member, this.routine, free);
    const a = (walker.yaw * Math.PI) / 180;
    const faces = (Math.sin(a) * dx - Math.cos(a) * dy) / Math.max(far, 1e-6);
    if (kind === 'nod') {
      const near = far < (free ? GREET : GLANCE) || (walker.room !== null && far < GREET * 1.4);
      if (near && faces > (free ? 0.3 : 0.1)) this.begins(walker, 'nod');
      return;
    }
    if (!walker.room) {
      if (pass!.when < 0.15 || pass!.when > 1.3 || pass!.gap > GREET || far > GREET * 2) return;
      this.halt(walker, null);
      return;
    }
    // Once they stand still and have turned to the captain.
    const [gx, gy] = [walker.room.to[0] - walker.off[0], walker.room.to[1] - walker.off[1]];
    if (Math.hypot(gx, gy) < 0.15 && far < GREET * 2 && faces > 0.55) this.begins(walker, 'salute');
  }

  private begins(walker: Walker, greeting: Greeting): void {
    walker.greeting = greeting;
    walker.greeted = this.seconds;
  }

  /** Back to what they were at: the captain has gone by. */
  private done(walker: Walker): void {
    walker.room = null;
    walker.greeting = null;
    if (walker.until <= this.seconds) walker.attention = null;
  }

  /** Where they'd be if there were no captain, at once: they are put somewhere else. */
  private relax(walker: Walker): void {
    walker.room = null;
    walker.greeting = null;
    walker.off = [0, 0];
  }

  /**
   * A step aside for the captain, standing there, and the step back: true while that is all someone does.
   * (Whoever is on their way gets back to their line as they walk on.)
   */
  private stepsAside(walker: Walker, seconds: number): boolean {
    const { room, off } = walker;
    if (!room && !walker.settled) return false;
    if (!room && off[0] === 0 && off[1] === 0) {
      if (walker.pose === 'walk') this.poses(walker, 'stand');
      return false;
    }
    // Not back to where the captain now stands.
    const [x, y] = this.standsAt(walker, [0, 0]);
    const { captain } = this;
    const taken = captain !== null && Math.hypot(captain.x - x, captain.y - y) < 0.9;
    const to = room ? room.to : taken ? off : ([0, 0] as const);
    const gap = Math.hypot(to[0] - off[0], to[1] - off[1]);
    const goes = gap > (walker.pose === 'walk' ? 0.02 : 0.08);
    this.poses(walker, goes ? 'walk' : 'stand');
    if (goes) {
      const way = heading(off[0], off[1], to[0], to[1]);
      walker.yaw = turn(walker.yaw, way, TURN * 1.4 * seconds);
      walker.off = towards(off, to, SIDEWAYS * seconds);
    } else if (!room && !taken) walker.off = [0, 0];
    [walker.x, walker.y] = this.standsAt(walker, walker.off);
    return true;
  }

  // ---- Company ----------------------------------------------------------------------------

  /** Finds someone settled close by to talk to. */
  private pair(walker: Walker): void {
    this.part(walker);
    if (!walker.spot || walker.spot.kind !== 'floor' || !talks(walker)) return;
    let best: Walker | null = null;
    let least = 1.9;
    for (const other of this.walkers) {
      if (other === walker || other.buddy || !other.settled || other.space !== walker.space)
        continue;
      if (!talks(other)) continue;
      const gap = Math.hypot(other.x - walker.x, other.y - walker.y, other.z - walker.z);
      if (gap < least) {
        best = other;
        least = gap;
      }
    }
    if (!best) return;
    walker.buddy = best;
    best.buddy = walker;
    walker.leads = true;
    best.leads = false;
  }

  private part(walker: Walker): void {
    const { buddy } = walker;
    if (!buddy) return;
    for (const one of [walker, buddy]) {
      one.buddy = null;
      if (one.until === 0) one.attention = null;
    }
  }

  /** People who talk face each other and take turns; whoever stands turns to who they attend. */
  private company(walker: Walker, seconds: number): void {
    const { buddy } = walker;
    const busy = walker.room !== null || walker.greeting !== null;
    if (buddy && walker.until === 0 && walker.settled && !busy) {
      const lead = walker.leads ? walker : buddy;
      const wave = Math.sin(this.seconds * 0.5 + lead.rhythm) + Math.sin(this.seconds * 0.23) * 0.4;
      const speaking = walker.leads ? wave > 0.25 : wave < -0.25;
      const now = walker.attention;
      if (!now || now.speaking !== speaking || now.x !== buddy.x || now.y !== buddy.y)
        walker.attention = {
          x: buddy.x,
          y: buddy.y,
          z: buddy.z + (buddy.pose === 'sit' ? 1.15 : 1.58),
          speaking,
        };
    }
    const { attention } = walker;
    if (walker.pose !== 'stand' || walker.shift) return;
    // Whoever is at something only turns their head for a nod.
    if (attention && !(walker.greeting === 'nod' && walker.settled && walker.spot?.use))
      walker.yaw = turn(
        walker.yaw,
        heading(walker.x, walker.y, attention.x, attention.y),
        TURN * (busy ? 1.2 : 0.6) * seconds,
      );
    else if (walker.settled && walker.spot?.use)
      walker.yaw = turn(walker.yaw, walker.spot.yaw, TURN * 0.6 * seconds);
  }
}

/** Not asleep, not at work, not running: someone who has time for a word. */
function talks(walker: Walker): boolean {
  if (walker.activity !== 'leisure' && walker.activity !== 'eat' && walker.activity !== 'patrol')
    return false;
  const pose = walker.spot?.use?.pose;
  return pose === undefined || pose === 'sit' || pose === 'relax' || pose === 'stand';
}

/** The captain as if they came out of a doorway into a room. */
function comingOut(gate: Gate, into: string): Moving {
  const way = gate.b === into ? 3 : -3;
  return { x: gate.x, y: gate.y, vx: gate.nx * way, vy: gate.ny * way };
}

/** From one point some way to another, or all the way if it isn't further. */
function towards(
  from: readonly [number, number],
  to: readonly [number, number],
  most: number,
): readonly [number, number] {
  const [dx, dy] = [to[0] - from[0], to[1] - from[1]];
  const gap = Math.hypot(dx, dy);
  return gap <= most ? to : [from[0] + (dx / gap) * most, from[1] + (dy / gap) * most];
}

function seated(spot: Spot): boolean {
  const pose = spot.use?.pose;
  return pose !== undefined && pose !== 'stand';
}

/** From standing next to a spot to being settled there. Into a bunk by way of its edge. */
function down(spot: Spot): Step[] {
  const { x, y, z, yaw, approach } = spot;
  const pose = postureAt(spot);
  if (pose !== 'lie') return [{ pose, to: [x, y, z], yaw, long: SEAT }];
  const edge = edgeOf(spot);
  const [ex, ey, ez] = edge.at;
  const steps: Step[] = [
    { pose: 'sit', to: edge.at, yaw: edge.yaw, long: SEAT, perch: edge.seat },
    { pose, to: [x, y, z], yaw, long: BUNK },
  ];
  // Up to an upper bunk first, beside it.
  if (ez > approach[2] + 0.1) {
    const [ax, ay] = approach;
    const beside: Spot3 = [(ax + ex) / 2, (ay + ey) / 2, ez];
    steps.unshift({ pose: 'stand', to: beside, yaw: edge.yaw + 180, long: SEAT });
  }
  return steps;
}

/** From a spot to standing at `to`, ready to walk. */
function up(spot: Spot, to: Spot3): Step[] {
  const stand: Step = { pose: 'stand', to, yaw: null, long: SEAT };
  if (postureAt(spot) !== 'lie') return [stand];
  const edge = edgeOf(spot);
  return [{ pose: 'sit', to: edge.at, yaw: edge.yaw, long: BUNK, perch: edge.seat }, stand];
}

/** What a spot makes of whoever is there. */
function postureAt(spot: Spot): Posture {
  switch (spot.use?.pose) {
    case undefined:
    case 'stand':
      return 'stand';
    case 'sit':
    case 'relax':
    case 'type':
    case 'cycle':
      return 'sit';
    case 'lie':
      return 'lie';
    case 'run':
      return 'run';
    default:
      return 'work';
  }
}

/** The short way round from one heading to another, degrees. */
function between(from: number, to: number): number {
  return ((((to - from) % 360) + 540) % 360) - 180;
}

function turn(from: number, to: number, most: number): number {
  const way = between(from, to);
  return Math.abs(way) <= most ? to : from + Math.sign(way) * most;
}
