/**
 * The ship's hatches: for people who walk up to them the wheel spins and the leaf slides into the
 * wall; behind them it slides back and the wheel locks it. Plain state, with no picture or sound;
 * src/render/doors.ts draws them.
 */
import type { Gate, ShipMap } from './map';

/** Seconds to unlock and slide open, and to slide shut and lock. */
const OPENING = 0.78;
const SHUTTING = 1.15;
/** The part of that in which only the wheel turns. */
const WHEEL = 0.3;
/** How long a door waits before it shuts again. */
const PATIENCE = 1.2;
/** Open enough to walk through: the leaf slides away to one side. */
const PASSABLE = 0.7;

interface Door {
  readonly gate: Gate;
  /** 0 shut and locked, 1 open. */
  open: number;
  /** Seconds it stays open yet. */
  hold: number;
  moving: -1 | 0 | 1;
}

/** Someone in front of a door: where they are, which way they face, and how fast they walk. */
export interface Walker {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Degrees clockwise on the plan from starboard. */
  readonly yaw: number;
  readonly speed: number;
}

export class Doors {
  private readonly doors = new Map<string, Door>();
  /** Doors not at rest, so the others cost nothing. */
  private readonly busy = new Set<Door>();

  constructor(
    map: ShipMap,
    /** Whether a door may open at all: not while the room behind it is still loading. */
    private readonly may: (gate: Gate) => boolean = () => true,
    /** Called as a door starts to open or shut, for its sound. */
    private readonly onSlide: (gate: Gate, opening: boolean) => void = () => {},
  ) {
    for (const gate of map.gates)
      if (gate.kind === 'door') this.doors.set(gate.id, { gate, open: 0, hold: 0, moving: 0 });
  }

  /** How far a door is open, eased as heavy things move. */
  share(gate: Gate): number {
    const door = this.doors.get(gate.id);
    if (!door) return 1;
    const way = Math.max(0, door.open - WHEEL) / (1 - WHEEL);
    return way * way * (3 - 2 * way);
  }

  /** How far its wheel has been turned: 0 locked, 1 free. */
  wheel(gate: Gate): number {
    const turn = Math.min(1, (this.doors.get(gate.id)?.open ?? 1) / WHEEL);
    return turn * (2 - turn);
  }

  passable(gate: Gate): boolean {
    return this.share(gate) > PASSABLE;
  }

  /** Asks a door to open, or to stay open a little longer. */
  ask(gate: Gate, seconds = PATIENCE): void {
    const door = this.doors.get(gate.id);
    if (!door || !this.may(gate)) return;
    door.hold = Math.max(door.hold, seconds);
    this.busy.add(door);
  }

  /** Opens the doors of a place that someone is walking up to. */
  approach(gates: readonly Gate[], who: Walker): void {
    for (const gate of gates) if (gate.kind === 'door' && wants(gate, who)) this.ask(gate);
  }

  update(dt: number): void {
    for (const door of this.busy) {
      door.hold = Math.max(0, door.hold - dt);
      const to = door.hold > 0 ? 1 : 0;
      const way = Math.sign(to - door.open) as -1 | 0 | 1;
      if (way !== 0 && way !== door.moving) this.onSlide(door.gate, way > 0);
      door.moving = way;
      const step = dt / (to ? OPENING : SHUTTING);
      door.open = to ? Math.min(1, door.open + step) : Math.max(0, door.open - step);
      if (door.open === 0 && door.hold === 0) {
        door.moving = 0;
        this.busy.delete(door);
      }
    }
  }
}

/** Walking up to a door, or standing right at it. Going past it along the passage doesn't count. */
function wants(gate: Gate, { x, y, z, yaw, speed }: Walker): boolean {
  if (Math.abs(gate.z - z) > 1) return false;
  const dx = gate.x - x;
  const dy = gate.y - y;
  const far = Math.hypot(dx, dy);
  if (far < 0.85) return true;
  if (far > 1.15 + speed * 0.4) return false;
  const a = (yaw * Math.PI) / 180;
  const fx = Math.sin(a);
  const fy = -Math.cos(a);
  const toward = fx * gate.nx + fy * gate.ny;
  if (Math.abs(toward) < 0.2) return false;
  // Where the way they face meets the wall the door is in.
  const t = (dx * gate.nx + dy * gate.ny) / toward;
  if (t < 0) return false;
  const across = (dx - fx * t) * gate.ny - (dy - fy * t) * gate.nx;
  return Math.abs(across) < gate.width / 2 + 0.2;
}
