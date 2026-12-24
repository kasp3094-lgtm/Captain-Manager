/**
 * The lift: one car that comes when called, waits with its doors open while someone is at them,
 * and takes the captain to another deck. Plain state; the car's place on the map moves with it.
 */
import type { Gate, Place, ShipMap } from './map';

/** Metres a second at full speed, and how quickly it gets there. */
const SPEED = 2.6;
const PULL = 2.2;
/** Seconds to slide the doors. */
const DOORS = 0.7;
const PATIENCE = 2.2;

export class Lift {
  /** Height of the car's floor. */
  z: number;
  /** The deck it is at, or going to. */
  deck: number;
  private speed = 0;
  /** 0 shut, 1 open. */
  private open = 0;
  private hold = 0;
  private readonly car: Place;
  private sliding = 0;

  constructor(
    private readonly map: ShipMap,
    id: string,
    private readonly on: {
      readonly slide?: (opening: boolean) => void;
      /** It set off, or stopped. */
      readonly travel?: (moving: boolean) => void;
    } = {},
  ) {
    this.car = map.place(id);
    this.z = this.car.box[2];
    this.deck = map.deckAt(this.z);
  }

  get moving(): boolean {
    return this.z !== this.map.floorOf(this.deck);
  }

  /** How far the doors on a deck are open. */
  share(gate: Gate): number {
    if (this.moving || gate.deck !== this.deck) return 0;
    return this.open * this.open * (3 - 2 * this.open);
  }

  /** How far the car's own doors are open. */
  get doors(): number {
    return this.open * this.open * (3 - 2 * this.open);
  }

  passable(gate: Gate): boolean {
    return !this.moving && gate.deck === this.deck && this.open > 0.7;
  }

  /** Someone waits at the doors on a deck: the car comes, and holds its doors for them. */
  call(deck: number): void {
    if (deck === this.deck && !this.moving) this.hold = PATIENCE;
    else if (!this.moving && this.hold === 0) this.deck = deck;
    if (this.moving) this.hold = Math.max(this.hold, 0);
  }

  /** Takes the car to a deck, whoever is in it. Its doors shut first and open on arrival. */
  go(deck: number): void {
    if (this.moving) return;
    this.deck = deck;
    this.hold = 0;
  }

  /** Straight there, for starting in it or loading a saved game. */
  put(deck: number): void {
    this.deck = deck;
    this.speed = 0;
    this.open = 0;
    this.hold = 0;
    this.moveCar(this.map.floorOf(deck));
  }

  update(dt: number): void {
    const goal = this.map.floorOf(this.deck);
    if (this.z !== goal && this.open > 0) {
      this.slide(-1, dt);
      return;
    }
    if (this.z !== goal) {
      if (this.speed === 0) this.on.travel?.(true);
      const left = Math.abs(goal - this.z);
      // As fast as still lets it stop in time.
      this.speed = Math.min(SPEED, this.speed + PULL * dt, Math.sqrt(2 * PULL * left) + 0.05);
      const step = this.speed * dt;
      if (step >= left) {
        this.moveCar(goal);
        this.speed = 0;
        this.hold = PATIENCE;
        this.on.travel?.(false);
      } else this.moveCar(this.z + Math.sign(goal - this.z) * step);
      return;
    }
    this.hold = Math.max(0, this.hold - dt);
    if (this.hold > 0 && this.open < 1) this.slide(1, dt);
    else if (this.hold === 0 && this.open > 0) this.slide(-1, dt);
    else this.sliding = 0;
  }

  private slide(way: 1 | -1, dt: number): void {
    if (this.sliding !== way) this.on.slide?.(way > 0);
    this.sliding = way;
    this.open = Math.min(1, Math.max(0, this.open + (way * dt) / DOORS));
  }

  private moveCar(z: number): void {
    this.z = z;
    this.map.raise(this.car, z);
  }
}
