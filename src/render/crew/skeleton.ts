/**
 * Poses: how the bones of a person are turned, and the numbers the shader needs to move their
 * skin and clothes along. Plain maths, so tests can run it in Node.
 *
 * At rest no bone is turned: a pose holds one rotation per bone, in upright axes relative to its
 * parent (x: the person's left, y: up, z: forward), and where the hips are.
 */

/** Where every joint of one person is at rest: x, y, z per bone. */
export type Joints = Float32Array;

export class Pose {
  /** x, y, z, w per bone. */
  readonly turn: Float32Array;
  /** Where the hips are, from the person's place on the floor. */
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

  copy(from: Pose): this {
    this.turn.set(from.turn);
    this.hips.set(from.hips);
    return this;
  }

  /** Moves part of the way towards another pose; `mask` says how much each bone takes part. */
  blend(to: Pose, amount: number, mask?: Float32Array): this {
    const a = this.turn;
    const b = to.turn;
    for (let i = 0; i < this.bones; i++) {
      const t = mask ? amount * mask[i]! : amount;
      if (t <= 0) continue;
      const o = i * 4;
      const same =
        a[o]! * b[o]! + a[o + 1]! * b[o + 1]! + a[o + 2]! * b[o + 2]! + a[o + 3]! * b[o + 3]!;
      const s = same < 0 ? -t : t;
      let length = 0;
      for (let k = 0; k < 4; k++) {
        const v = a[o + k]! * (1 - t) + b[o + k]! * s;
        a[o + k] = v;
        length += v * v;
      }
      length = 1 / Math.sqrt(length || 1);
      for (let k = 0; k < 4; k++) a[o + k]! *= length;
    }
    const h = mask ? amount * mask[1]! : amount;
    for (let k = 0; k < 3; k++) this.hips[k]! += (to.hips[k]! - this.hips[k]!) * h;
    return this;
  }

  /** Turns a bone further, in the axes of its parent (angles in radians). */
  add(bone: number, x: number, y: number, z: number): this {
    const [qx, qy, qz, qw] = fromAngles(x, y, z);
    const o = bone * 4;
    const t = this.turn;
    const [bx, by, bz, bw] = [t[o]!, t[o + 1]!, t[o + 2]!, t[o + 3]!];
    t[o] = qw * bx + qx * bw + qy * bz - qz * by;
    t[o + 1] = qw * by - qx * bz + qy * bw + qz * bx;
    t[o + 2] = qw * bz + qx * by - qy * bx + qz * bw;
    t[o + 3] = qw * bw - qx * bx - qy * by - qz * bz;
    return this;
  }

  /** Sets a bone's turn outright (angles in radians: x first, then y, then z). */
  set(bone: number, x: number, y: number, z: number): this {
    this.turn.set(fromAngles(x, y, z), bone * 4);
    return this;
  }
}

/** A turn round x, then y, then z, as a quaternion. */
export function fromAngles(x: number, y: number, z: number): [number, number, number, number] {
  const [cx, sx] = [Math.cos(x / 2), Math.sin(x / 2)];
  const [cy, sy] = [Math.cos(y / 2), Math.sin(y / 2)];
  const [cz, sz] = [Math.cos(z / 2), Math.sin(z / 2)];
  return [
    sx * cy * cz - cx * sy * sz,
    cx * sy * cz + sx * cy * sz,
    cx * cy * sz - sx * sy * cz,
    cx * cy * cz + sx * sy * sz,
  ];
}

/** Where a person stands: place in the game's space, which way they face, and their size. */
export interface Stance {
  x: number;
  y: number;
  z: number;
  /** Turn round the upright axis, radians; 0 faces +z. */
  facing: number;
  scale: number;
}

/** Bones of one person, turned and placed: what `follow` works out. */
export class Bones {
  /** Rotation of every bone in the game's space, nine numbers each, rows first. */
  readonly axes: Float32Array;
  /** Where every joint is. */
  readonly at: Float32Array;
  /** For the shader: three rows of four per bone, from the rest shape to the game's space. */
  readonly rows: Float32Array<ArrayBuffer>;

  constructor(
    private readonly parents: readonly number[],
    readonly rest: Joints,
  ) {
    const n = parents.length;
    this.axes = new Float32Array(n * 9);
    this.at = new Float32Array(n * 3);
    this.rows = new Float32Array(n * 12);
  }

  follow(pose: Pose, stance: Stance): void {
    const { axes, at, rows, rest } = this;
    const c = Math.cos(stance.facing);
    const s = Math.sin(stance.facing);
    const scale = stance.scale;
    const q = pose.turn;
    for (let i = 0; i < this.parents.length; i++) {
      const o = i * 9;
      const parent = this.parents[i]!;
      const x = q[i * 4]!;
      const y = q[i * 4 + 1]!;
      const z = q[i * 4 + 2]!;
      const w = q[i * 4 + 3]!;
      const m0 = 1 - 2 * (y * y + z * z);
      const m1 = 2 * (x * y - z * w);
      const m2 = 2 * (x * z + y * w);
      const m3 = 2 * (x * y + z * w);
      const m4 = 1 - 2 * (x * x + z * z);
      const m5 = 2 * (y * z - x * w);
      const m6 = 2 * (x * z - y * w);
      const m7 = 2 * (y * z + x * w);
      const m8 = 1 - 2 * (x * x + y * y);
      if (parent < 0) {
        axes[o] = c * m0 + s * m6;
        axes[o + 1] = c * m1 + s * m7;
        axes[o + 2] = c * m2 + s * m8;
        axes[o + 3] = m3;
        axes[o + 4] = m4;
        axes[o + 5] = m5;
        axes[o + 6] = c * m6 - s * m0;
        axes[o + 7] = c * m7 - s * m1;
        axes[o + 8] = c * m8 - s * m2;
        at[i * 3] = stance.x;
        at[i * 3 + 1] = stance.y;
        at[i * 3 + 2] = stance.z;
      } else {
        const p = parent * 9;
        const a0 = axes[p]!,
          a1 = axes[p + 1]!,
          a2 = axes[p + 2]!;
        const a3 = axes[p + 3]!,
          a4 = axes[p + 4]!,
          a5 = axes[p + 5]!;
        const a6 = axes[p + 6]!,
          a7 = axes[p + 7]!,
          a8 = axes[p + 8]!;
        axes[o] = a0 * m0 + a1 * m3 + a2 * m6;
        axes[o + 1] = a0 * m1 + a1 * m4 + a2 * m7;
        axes[o + 2] = a0 * m2 + a1 * m5 + a2 * m8;
        axes[o + 3] = a3 * m0 + a4 * m3 + a5 * m6;
        axes[o + 4] = a3 * m1 + a4 * m4 + a5 * m7;
        axes[o + 5] = a3 * m2 + a4 * m5 + a5 * m8;
        axes[o + 6] = a6 * m0 + a7 * m3 + a8 * m6;
        axes[o + 7] = a6 * m1 + a7 * m4 + a8 * m7;
        axes[o + 8] = a6 * m2 + a7 * m5 + a8 * m8;
        // The hips move; every other joint sits where its parent's bone ends.
        const hip = i === 1;
        const dx = (hip ? pose.hips[0]! : rest[i * 3]! - rest[parent * 3]!) * scale;
        const dy = (hip ? pose.hips[1]! : rest[i * 3 + 1]! - rest[parent * 3 + 1]!) * scale;
        const dz = (hip ? pose.hips[2]! : rest[i * 3 + 2]! - rest[parent * 3 + 2]!) * scale;
        at[i * 3] = at[parent * 3]! + a0 * dx + a1 * dy + a2 * dz;
        at[i * 3 + 1] = at[parent * 3 + 1]! + a3 * dx + a4 * dy + a5 * dz;
        at[i * 3 + 2] = at[parent * 3 + 2]! + a6 * dx + a7 * dy + a8 * dz;
      }
      const rx = rest[i * 3]!;
      const ry = rest[i * 3 + 1]!;
      const rz = rest[i * 3 + 2]!;
      for (let r = 0; r < 3; r++) {
        const a = axes[o + r * 3]! * scale;
        const b = axes[o + r * 3 + 1]! * scale;
        const d = axes[o + r * 3 + 2]! * scale;
        const k = i * 12 + r * 4;
        rows[k] = a;
        rows[k + 1] = b;
        rows[k + 2] = d;
        rows[k + 3] = at[i * 3 + r]! - (a * rx + b * ry + d * rz);
      }
    }
  }
}
