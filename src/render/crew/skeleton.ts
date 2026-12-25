/**
 * Poses, and the bones that follow them: where every joint is, limbs that reach for a place, and
 * the numbers the shader needs to move skin and clothes along. Plain maths, so tests can run it in
 * Node.
 *
 * At rest no bone is turned: a pose holds one turn per bone, in upright axes relative to its
 * parent (x: the person's left, y: up, z: forward), and where the hips are.
 */
import {
  about,
  between,
  facing,
  from,
  mix,
  mul,
  normalise,
  rotate,
  unit,
  type Floats,
} from './turns';

/** Where every joint of one person is at rest: x, y, z per bone. */
export type Joints = Float32Array;

/** The bones by number; the order of art/people/skeleton.json. */
export const BONE = {
  root: 0,
  pelvis: 1,
  spine1: 2,
  spine2: 3,
  chest: 4,
  neck: 43,
  head: 44,
} as const;

/** One side of the body. */
export interface Side {
  readonly clavicle: number;
  readonly upper: number;
  readonly lower: number;
  readonly hand: number;
  /** Three bones each: index, middle, little, ring finger, thumb. */
  readonly fingers: readonly number[];
  readonly thigh: number;
  readonly calf: number;
  readonly foot: number;
  readonly ball: number;
  /** 1: left, -1: right. */
  readonly sign: number;
}

const side = (arm: number, leg: number, sign: number): Side => ({
  clavicle: arm,
  upper: arm + 1,
  lower: arm + 2,
  hand: arm + 3,
  fingers: Array.from({ length: 15 }, (_, i) => arm + 4 + i),
  thigh: leg,
  calf: leg + 1,
  foot: leg + 2,
  ball: leg + 3,
  sign,
});
export const LEFT = side(5, 45, 1);
export const RIGHT = side(24, 49, -1);
export const SIDES = [LEFT, RIGHT] as const;
/**
 * More bones for the shader alone, after the real ones: per side the upper arm without its turn
 * about its own length, and with half of it. A shoulder doesn't turn with the arm; the turn builds
 * up on the way to the elbow (compose.ts shares the corners out). Otherwise a sleeve is wrung like
 * a sweet wrapper when somebody puts their hands behind their back.
 */
export const ROLLS = 2;

export class Pose {
  /** x, y, z, w per bone. */
  readonly turn: Float32Array;
  /** Where the hips are, from the person's place on the floor (metres, before their own size). */
  readonly hips = new Float32Array(3);

  constructor(readonly bones: number) {
    this.turn = new Float32Array(bones * 4);
    this.rest();
  }

  rest(): this {
    this.turn.fill(0);
    for (let i = 0; i < this.bones; i++) this.turn[i * 4 + 3] = 1;
    return this;
  }

  copy(other: Pose): this {
    this.turn.set(other.turn);
    this.hips.set(other.hips);
    return this;
  }

  /** Moves part of the way towards another pose; `mask` says how much each bone takes part. */
  blend(to: Pose, amount: number, mask?: Float32Array): this {
    for (let i = 0; i < this.bones; i++) {
      const t = mask ? amount * mask[i]! : amount;
      if (t > 0) mix(this.turn, i * 4, this.turn, i * 4, to.turn, i * 4, t);
    }
    const h = mask ? amount * mask[BONE.pelvis]! : amount;
    for (let k = 0; k < 3; k++) this.hips[k]! += (to.hips[k]! - this.hips[k]!) * h;
    return this;
  }

  /** Turns a bone further, about an axis of its parent (length one, radians). */
  add(bone: number, x: number, y: number, z: number, angle: number): this {
    const s = Math.sin(angle / 2);
    EXTRA[0] = x * s;
    EXTRA[1] = y * s;
    EXTRA[2] = z * s;
    EXTRA[3] = Math.cos(angle / 2);
    mul(this.turn, bone * 4, EXTRA, 0, this.turn, bone * 4);
    return this;
  }
}
const EXTRA = new Float32Array(4);

/** Where a person stands: place in the game's space, which way they face, and their size. */
export interface Stance {
  x: number;
  y: number;
  z: number;
  /** Turn round the upright axis, radians; 0 faces +z. */
  facing: number;
  scale: number;
}

const V = new Float32Array(24);
const Q = new Float32Array(16);

/** Bones of one person, turned and placed. All in the person's own space until `place`. */
export class Bones {
  /** Turn of every bone, no longer relative to its parent. */
  readonly turn: Float32Array;
  /** Where every joint is: metres before the person's own size. */
  readonly at: Float32Array;
  /** For the shader: three rows of four per bone, from the rest shape to the game's space. */
  readonly rows: Float32Array<ArrayBuffer>;
  /** At rest: the way each arm bone runs and its elbow bends, and each hand points (as turns). */
  private readonly arms: Float32Array;
  /** At rest: the way each upper arm runs. */
  private readonly along: readonly (readonly [number, number, number])[];

  constructor(
    private readonly parents: readonly number[],
    readonly rest: Joints,
  ) {
    const n = parents.length;
    this.turn = new Float32Array(n * 4);
    this.at = new Float32Array(n * 3);
    this.rows = new Float32Array((n + ROLLS * SIDES.length) * 12);
    this.arms = new Float32Array(2 * 12);
    this.along = SIDES.map((s) => this.way(s.upper, s.lower));
    SIDES.forEach((s, i) => {
      const shoulder = this.way(s.upper, s.lower);
      const forearm = this.way(s.lower, s.hand);
      const hinge = cross(shoulder, forearm);
      facing(this.arms, i * 12, shoulder, hinge);
      facing(this.arms, i * 12 + 4, forearm, hinge);
      facing(this.arms, i * 12 + 8, this.way(s.hand, s.fingers[3]!), this.palm(s));
    });
  }

  parent(bone: number): number {
    return this.parents[bone]!;
  }

  /** At rest, the direction from one joint to another. */
  private way(a: number, b: number): [number, number, number] {
    const { rest } = this;
    const x = rest[b * 3]! - rest[a * 3]!;
    const y = rest[b * 3 + 1]! - rest[a * 3 + 1]!;
    const z = rest[b * 3 + 2]! - rest[a * 3 + 2]!;
    const n = 1 / Math.hypot(x, y, z);
    return [x * n, y * n, z * n];
  }

  /** At rest, the direction out of a palm. */
  palm(s: Side): [number, number, number] {
    const out = cross(this.way(s.hand, s.fingers[3]!), this.way(s.fingers[6]!, s.fingers[0]!));
    return [out[0] * s.sign, out[1] * s.sign, out[2] * s.sign];
  }

  /** Works out every bone from the first on. */
  solve(pose: Pose, first = 0): void {
    const { turn, at, rest, parents } = this;
    for (let i = first; i < parents.length; i++) {
      const p = parents[i]!;
      if (p < 0) {
        for (let k = 0; k < 4; k++) turn[i * 4 + k] = pose.turn[i * 4 + k]!;
        at.fill(0, i * 3, i * 3 + 3);
        continue;
      }
      mul(turn, i * 4, turn, p * 4, pose.turn, i * 4);
      // The hips move; every other joint sits where its parent's bone ends.
      if (i === BONE.pelvis)
        rotate(at, i * 3, turn, p * 4, pose.hips[0]!, pose.hips[1]!, pose.hips[2]!);
      else
        rotate(
          at,
          i * 3,
          turn,
          p * 4,
          rest[i * 3]! - rest[p * 3]!,
          rest[i * 3 + 1]! - rest[p * 3 + 1]!,
          rest[i * 3 + 2]! - rest[p * 3 + 2]!,
        );
      for (let k = 0; k < 3; k++) at[i * 3 + k]! += at[p * 3 + k]!;
    }
  }

  private bone(a: number, b: number): number {
    const { rest } = this;
    return Math.hypot(
      rest[b * 3]! - rest[a * 3]!,
      rest[b * 3 + 1]! - rest[a * 3 + 1]!,
      rest[b * 3 + 2]! - rest[a * 3 + 2]!,
    );
  }

  /** Writes a bone's new turn back into the pose. */
  private store(pose: Pose, bone: number): void {
    from(pose.turn, bone * 4, this.turn, this.parents[bone]! * 4, this.turn, bone * 4);
    normalise(pose.turn, bone * 4);
  }

  /**
   * Where the middle joint of a limb goes so that its end reaches a place: writes the directions of
   * both bones to V[0..2] and V[3..5]. `V[6..8]` is where the middle joint should point.
   */
  private bend(a: number, l1: number, l2: number, x: number, y: number, z: number): void {
    const { at } = this;
    const dx = x - at[a * 3]!;
    const dy = y - at[a * 3 + 1]!;
    const dz = z - at[a * 3 + 2]!;
    const far = Math.hypot(dx, dy, dz) || 1e-6;
    const [wx, wy, wz] = [dx / far, dy / far, dz / far];
    const d = Math.min((l1 + l2) * 0.9985, Math.max(Math.abs(l1 - l2) * 1.02 + 0.02, far));
    const along = V[6]! * wx + V[7]! * wy + V[8]! * wz;
    V[6]! -= along * wx;
    V[7]! -= along * wy;
    V[8]! -= along * wz;
    unit(V, 6);
    const c = Math.min(1, Math.max(-1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)));
    const s = Math.sqrt(1 - c * c);
    V[0] = wx * c + V[6]! * s;
    V[1] = wy * c + V[7]! * s;
    V[2] = wz * c + V[8]! * s;
    V[3] = (wx * d - V[0]! * l1) / l2;
    V[4] = (wy * d - V[1]! * l1) / l2;
    V[5] = (wz * d - V[2]! * l1) / l2;
  }

  /** Puts an ankle at a place. The knee keeps to its side, and the foot its direction. */
  stand(pose: Pose, s: Side, x: number, y: number, z: number): void {
    const { at, turn } = this;
    const [a, b, c] = [s.thigh, s.calf, s.foot];
    for (let k = 0; k < 3; k++) {
      V[9 + k] = at[b * 3 + k]! - at[a * 3 + k]!;
      V[12 + k] = at[c * 3 + k]! - at[b * 3 + k]!;
    }
    // The knee points where it did; a straight leg bends forward.
    rotate(V, 6, turn, a * 4, 0, 0, 1);
    const lean = unit(V, 9);
    unit(V, 12);
    for (let k = 0; k < 3; k++) V[6 + k] = V[6 + k]! * 0.04 + V[9 + k]! * lean;
    this.bend(a, this.bone(a, b), this.bone(b, c), x, y, z);
    between(Q, 0, V, 9, V, 0);
    between(Q, 4, V, 12, V, 3);
    mul(turn, a * 4, Q, 0, turn, a * 4);
    mul(turn, b * 4, Q, 4, turn, b * 4);
    this.store(pose, a);
    this.store(pose, b);
    this.store(pose, c);
  }

  /** Which way a hand points now, as a turn: x along the fingers, y out of the palm. */
  aim(s: Side, out: Floats, o = 0): void {
    mul(out, o, this.turn, s.hand * 4, this.arms, (s.sign > 0 ? 0 : 12) + 8);
  }

  /**
   * Brings a wrist part of the way to a place, elbow towards `pole`, the hand turned to `aim`. The
   * forearm takes on half of the hand's twist.
   */
  grab(pose: Pose, s: Side, to: Floats, aim: Floats, pole: ArrayLike<number>, amount = 1): void {
    const { turn, arms } = this;
    const [a, b, c] = [s.upper, s.lower, s.hand];
    const o = s.sign > 0 ? 0 : 12;
    V.set(pole, 6);
    this.bend(a, this.bone(a, b), this.bone(b, c), to[0]!, to[1]!, to[2]!);
    // The elbow bends in the plane of both bones, as it does at rest.
    const hx = V[1]! * V[5]! - V[2]! * V[4]!;
    const hy = V[2]! * V[3]! - V[0]! * V[5]!;
    const hz = V[0]! * V[4]! - V[1]! * V[3]!;
    HINGE[0] = hx;
    HINGE[1] = hy;
    HINGE[2] = hz;
    const upper = V.subarray(0, 3);
    const lower = V.subarray(3, 6);
    facing(Q, 0, upper, HINGE);
    undo(Q, 0, arms, o);
    facing(Q, 4, lower, HINGE);
    undo(Q, 4, arms, o + 4);
    for (let k = 0; k < 4; k++) Q[8 + k] = aim[k]!;
    undo(Q, 8, arms, o + 8);
    // Half of the hand's turn about the forearm happens in the forearm.
    from(Q, 12, Q, 4, Q, 8);
    const fore = this.way(b, c);
    const along = Q[12]! * fore[0] + Q[13]! * fore[1] + Q[14]! * fore[2];
    const twist = Math.atan2(along, Q[15]!);
    const part = wrap(twist * 2) * 0.27;
    const sin = Math.sin(part);
    Q[12] = fore[0] * sin;
    Q[13] = fore[1] * sin;
    Q[14] = fore[2] * sin;
    Q[15] = Math.cos(part);
    mul(Q, 4, Q, 4, Q, 12);
    if (amount < 1) {
      mix(Q, 0, turn, a * 4, Q, 0, amount);
      mix(Q, 4, turn, b * 4, Q, 4, amount);
      mix(Q, 8, turn, c * 4, Q, 8, amount);
    }
    turn.set(Q.subarray(0, 4), a * 4);
    turn.set(Q.subarray(4, 8), b * 4);
    turn.set(Q.subarray(8, 12), c * 4);
    this.store(pose, a);
    this.store(pose, b);
    this.store(pose, c);
  }

  /**
   * How deep in the head a hand is: how much of the way from the head's middle to its surface the
   * deepest joint has gone (1 and more: none is inside), leaving `to` at where that joint is as seen
   * from the middle of the head, in the head's own space and shares of its size.
   */
  inHead(s: Side, to: Floats = IN, shift: ArrayLike<number> = NONE): number {
    const { at, turn } = this;
    const h = BONE.head;
    let least = Infinity;
    for (let i = -1; i < s.fingers.length; i++) {
      const joint = i < 0 ? s.hand : s.fingers[i]!;
      const thick = i < 0 ? 0.02 : 0.009;
      for (let k = 0; k < 3; k++) W[k] = at[joint * 3 + k]! - at[h * 3 + k]!;
      // Seen from the head: its own turn undone.
      for (let k = 0; k < 4; k++) T[k] = k < 3 ? -turn[h * 4 + k]! : turn[h * 4 + k]!;
      rotate(W, 0, T, 0, W[0]!, W[1]!, W[2]!);
      for (let k = 0; k < 3; k++) W[k] = (W[k]! + shift[k]! - SKULL[k]!) / (SKULL[k + 3]! + thick);
      // Round when seen from above, like a barrel from the side: a chin isn't the end of an egg.
      const round = W[0]! * W[0]! + W[2]! * W[2]!;
      const d = Math.sqrt(Math.sqrt(round * round + W[1]! ** 4));
      if (d >= least) continue;
      least = d;
      to.set(W);
    }
    return least;
  }

  /**
   * Keeps a hand out of the head. A hand on the chin was recorded with another head, which looked
   * another way: this moves the wrist out, rather to the front, until all of the hand is clear.
   */
  clear(pose: Pose, s: Side): void {
    const { at, turn } = this;
    const h = BONE.head;
    const [a, b, c] = [s.upper, s.lower, s.hand];
    for (let k = 0; k < 3; k++) OUT[k] = at[c * 3 + k]! - at[h * 3 + k]!;
    if (Math.hypot(OUT[0]!, OUT[1]!, OUT[2]!) > 0.36) return;
    OUT.fill(0);
    for (let round = 0; round < 6; round++) {
      const d = this.inHead(s, IN, OUT);
      if (d >= 1) break;
      const deep = 1 - d;
      const [x, y, z] = [IN[0]!, IN[1]! - 0.3 * deep, IN[2]! + 1.2 * deep];
      const flat = x * x + z * z;
      const far = Math.sqrt(Math.sqrt(flat * flat + y ** 4)) || 1;
      OUT[0]! += (x / far - IN[0]!) * (SKULL[3]! + 0.01);
      OUT[1]! += (y / far - IN[1]!) * (SKULL[4]! + 0.01);
      OUT[2]! += (z / far - IN[2]!) * (SKULL[5]! + 0.01);
    }
    const far = Math.hypot(OUT[0]!, OUT[1]!, OUT[2]!);
    if (far < 1e-4) return;
    rotate(OUT, 0, turn, h * 4, OUT[0]!, OUT[1]!, OUT[2]!);
    for (let k = 0; k < 3; k++) {
      // The elbow stays on its side.
      ELBOW[k] = at[b * 3 + k]! - (at[a * 3 + k]! + at[c * 3 + k]!) / 2;
      OUT[k]! += at[c * 3 + k]!;
    }
    this.aim(s, HAND);
    this.grab(pose, s, OUT, HAND, ELBOW, Math.min(1, far / 0.012));
    this.solve(pose, a);
  }

  /** Where a joint is in the game's space. */
  where(stance: Stance, bone: number, out: Floats, o = 0): void {
    const c = Math.cos(stance.facing) * stance.scale;
    const s = Math.sin(stance.facing) * stance.scale;
    const [x, y, z] = [this.at[bone * 3]!, this.at[bone * 3 + 1]!, this.at[bone * 3 + 2]!];
    out[o] = c * x + s * z + stance.x;
    out[o + 1] = stance.scale * y + stance.y;
    out[o + 2] = c * z - s * x + stance.z;
  }

  /** Puts the bones in the game's space, for the shader. */
  place(stance: Stance): void {
    const { turn, parents } = this;
    const c = Math.cos(stance.facing) * stance.scale;
    const s = Math.sin(stance.facing) * stance.scale;
    const n = parents.length;
    for (let i = 0; i < n; i++) this.row(i, i, turn, i * 4, stance, c, s);
    for (let i = 0; i < SIDES.length; i++) {
      const arm = SIDES[i]!.upper;
      const [x, y, z] = this.along[i]!;
      // What the arm does at the shoulder is a swing after a turn about itself.
      from(Q, 0, turn, parents[arm]! * 4, turn, arm * 4);
      const roll = wrap(2 * Math.atan2(Q[0]! * x + Q[1]! * y + Q[2]! * z, Q[3]!));
      for (let k = 0; k < ROLLS; k++) {
        about(Q, 4, x, y, z, roll * (k / ROLLS - 1));
        mul(Q, 8, turn, arm * 4, Q, 4);
        this.row(n + i * ROLLS + k, arm, Q, 8, stance, c, s);
      }
    }
  }

  /** Writes three rows for the shader: a joint turned by `q`. */
  private row(
    to: number,
    joint: number,
    q: Floats,
    j: number,
    stance: Stance,
    c: number,
    s: number,
  ): void {
    const { at, rows, rest } = this;
    const k = stance.scale;
    const [x, y, z, w] = [q[j]!, q[j + 1]!, q[j + 2]!, q[j + 3]!];
    const m0 = 1 - 2 * (y * y + z * z);
    const m1 = 2 * (x * y - z * w);
    const m2 = 2 * (x * z + y * w);
    const m3 = 2 * (x * y + z * w);
    const m4 = 1 - 2 * (x * x + z * z);
    const m5 = 2 * (y * z - x * w);
    const m6 = 2 * (x * z - y * w);
    const m7 = 2 * (y * z + x * w);
    const m8 = 1 - 2 * (x * x + y * y);
    const [rx, ry, rz] = [rest[joint * 3]!, rest[joint * 3 + 1]!, rest[joint * 3 + 2]!];
    const px = at[joint * 3]! - (m0 * rx + m1 * ry + m2 * rz);
    const py = at[joint * 3 + 1]! - (m3 * rx + m4 * ry + m5 * rz);
    const pz = at[joint * 3 + 2]! - (m6 * rx + m7 * ry + m8 * rz);
    const o = to * 12;
    rows[o] = c * m0 + s * m6;
    rows[o + 1] = c * m1 + s * m7;
    rows[o + 2] = c * m2 + s * m8;
    rows[o + 3] = c * px + s * pz + stance.x;
    rows[o + 4] = k * m3;
    rows[o + 5] = k * m4;
    rows[o + 6] = k * m5;
    rows[o + 7] = k * py + stance.y;
    rows[o + 8] = c * m6 - s * m0;
    rows[o + 9] = c * m7 - s * m1;
    rows[o + 10] = c * m8 - s * m2;
    rows[o + 11] = c * pz - s * px + stance.z;
  }
}

const HINGE = new Float32Array(3);
const T = new Float32Array(4);
/** The middle of the head from its joint, and how far it reaches from there: aside, up, ahead. */
const SKULL = [0, 0.03, 0.012, 0.083, 0.125, 0.104] as const;
const NONE = [0, 0, 0] as const;
const W = new Float32Array(3);
const IN = new Float32Array(3);
const OUT = new Float32Array(3);
const ELBOW = new Float32Array(3);
const HAND = new Float32Array(4);

/** q then the opposite of r: from r's resting frame to q's. */
function undo(q: Floats, o: number, r: Floats, i: number): void {
  T[0] = -r[i]!;
  T[1] = -r[i + 1]!;
  T[2] = -r[i + 2]!;
  T[3] = r[i + 3]!;
  mul(q, o, q, o, T, 0);
}

const wrap = (a: number) => a - Math.PI * 2 * Math.round(a / (Math.PI * 2));

export function cross(a: readonly number[], b: readonly number[]): [number, number, number] {
  const x = a[1]! * b[2]! - a[2]! * b[1]!;
  const y = a[2]! * b[0]! - a[0]! * b[2]!;
  const z = a[0]! * b[1]! - a[1]! * b[0]!;
  const n = 1 / (Math.hypot(x, y, z) || 1);
  return [x * n, y * n, z * n];
}
