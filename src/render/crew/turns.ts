/**
 * Turns (quaternions: x, y, z, w) and directions as plain numbers in long arrays, so a crowd can be
 * moved every frame without making garbage. Every function writes to `out` at position `o`.
 */

export type Floats = Float32Array;

/** First turn by b, then by a. */
export function mul(out: Floats, o: number, a: Floats, i: number, b: Floats, j: number): void {
  const [ax, ay, az, aw] = [a[i]!, a[i + 1]!, a[i + 2]!, a[i + 3]!];
  const [bx, by, bz, bw] = [b[j]!, b[j + 1]!, b[j + 2]!, b[j + 3]!];
  out[o] = aw * bx + ax * bw + ay * bz - az * by;
  out[o + 1] = aw * by - ax * bz + ay * bw + az * bx;
  out[o + 2] = aw * bz + ax * by - ay * bx + az * bw;
  out[o + 3] = aw * bw - ax * bx - ay * by - az * bz;
}

/** a turned back, then b: b as seen from a. */
export function from(out: Floats, o: number, a: Floats, i: number, b: Floats, j: number): void {
  const [ax, ay, az, aw] = [-a[i]!, -a[i + 1]!, -a[i + 2]!, a[i + 3]!];
  const [bx, by, bz, bw] = [b[j]!, b[j + 1]!, b[j + 2]!, b[j + 3]!];
  out[o] = aw * bx + ax * bw + ay * bz - az * by;
  out[o + 1] = aw * by - ax * bz + ay * bw + az * bx;
  out[o + 2] = aw * bz + ax * by - ay * bx + az * bw;
  out[o + 3] = aw * bw - ax * bx - ay * by - az * bz;
}

/** Turns a direction. */
export function rotate(
  out: Floats,
  o: number,
  q: Floats,
  i: number,
  x: number,
  y: number,
  z: number,
): void {
  const [qx, qy, qz, qw] = [q[i]!, q[i + 1]!, q[i + 2]!, q[i + 3]!];
  const tx = 2 * (qy * z - qz * y);
  const ty = 2 * (qz * x - qx * z);
  const tz = 2 * (qx * y - qy * x);
  out[o] = x + qw * tx + qy * tz - qz * ty;
  out[o + 1] = y + qw * ty + qz * tx - qx * tz;
  out[o + 2] = z + qw * tz + qx * ty - qy * tx;
}

export function normalise(q: Floats, o: number): void {
  const n = 1 / Math.hypot(q[o]!, q[o + 1]!, q[o + 2]!, q[o + 3]!);
  for (let k = 0; k < 4; k++) q[o + k]! *= n;
}

/** Makes three numbers a direction of length one; returns how long they were. */
export function unit(v: Floats, o = 0): number {
  const n = Math.hypot(v[o]!, v[o + 1]!, v[o + 2]!);
  const s = 1 / (n || 1);
  v[o]! *= s;
  v[o + 1]! *= s;
  v[o + 2]! *= s;
  return n;
}

/** The shortest turn that takes direction a to direction b (both of length one). */
export function between(out: Floats, o: number, a: Floats, i: number, b: Floats, j: number): void {
  const [ax, ay, az] = [a[i]!, a[i + 1]!, a[i + 2]!];
  const [bx, by, bz] = [b[j]!, b[j + 1]!, b[j + 2]!];
  out[o] = ay * bz - az * by;
  out[o + 1] = az * bx - ax * bz;
  out[o + 2] = ax * by - ay * bx;
  out[o + 3] = 1 + ax * bx + ay * by + az * bz;
  if (out[o + 3]! < 1e-5) {
    // Straight back: any axis at right angles will do.
    out[o] = Math.abs(ax) < 0.9 ? 0 : -az;
    out[o + 1] = Math.abs(ax) < 0.9 ? -az : 0;
    out[o + 2] = Math.abs(ax) < 0.9 ? ay : ax;
    out[o + 3] = 0;
  }
  normalise(out, o);
}

/** The turn whose x axis is `a`, with its y axis as near `b` as can be. */
export function facing(
  out: Floats,
  o: number,
  a: readonly number[] | Floats,
  b: readonly number[] | Floats,
): void {
  const s = 1 / Math.hypot(a[0]!, a[1]!, a[2]!);
  const [xx, xy, xz] = [a[0]! * s, a[1]! * s, a[2]! * s];
  let zx = xy * b[2]! - xz * b[1]!;
  let zy = xz * b[0]! - xx * b[2]!;
  let zz = xx * b[1]! - xy * b[0]!;
  const n = 1 / (Math.hypot(zx, zy, zz) || 1);
  zx *= n;
  zy *= n;
  zz *= n;
  const yx = zy * xz - zz * xy;
  const yy = zz * xx - zx * xz;
  const yz = zx * xy - zy * xx;
  // Rotation matrix with columns x, y, z.
  const t = xx + yy + zz;
  if (t > 0) {
    const r = Math.sqrt(t + 1) * 2;
    out[o + 3] = r / 4;
    out[o] = (yz - zy) / r;
    out[o + 1] = (zx - xz) / r;
    out[o + 2] = (xy - yx) / r;
  } else if (xx > yy && xx > zz) {
    const r = Math.sqrt(1 + xx - yy - zz) * 2;
    out[o + 3] = (yz - zy) / r;
    out[o] = r / 4;
    out[o + 1] = (yx + xy) / r;
    out[o + 2] = (zx + xz) / r;
  } else if (yy > zz) {
    const r = Math.sqrt(1 + yy - xx - zz) * 2;
    out[o + 3] = (zx - xz) / r;
    out[o] = (yx + xy) / r;
    out[o + 1] = r / 4;
    out[o + 2] = (zy + yz) / r;
  } else {
    const r = Math.sqrt(1 + zz - xx - yy) * 2;
    out[o + 3] = (xy - yx) / r;
    out[o] = (zx + xz) / r;
    out[o + 1] = (zy + yz) / r;
    out[o + 2] = r / 4;
  }
}

/** A turn about an axis of length one. */
export function about(
  out: Floats,
  o: number,
  x: number,
  y: number,
  z: number,
  angle: number,
): void {
  const s = Math.sin(angle / 2);
  out[o] = x * s;
  out[o + 1] = y * s;
  out[o + 2] = z * s;
  out[o + 3] = Math.cos(angle / 2);
}

/** Part of the way from a to b, straight and then made a turn again. */
export function mix(
  out: Floats,
  o: number,
  a: Floats,
  i: number,
  b: Floats,
  j: number,
  t: number,
): void {
  const same =
    a[i]! * b[j]! + a[i + 1]! * b[j + 1]! + a[i + 2]! * b[j + 2]! + a[i + 3]! * b[j + 3]!;
  const s = same < 0 ? -t : t;
  const r = 1 - t;
  for (let k = 0; k < 4; k++) out[o + k] = a[i + k]! * r + b[j + k]! * s;
  normalise(out, o);
}

/** A turn round x, then y, then z (radians). */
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
