/**
 * The light in the air of a room, for lighting people and anything else that moves: probes baked
 * on a grid (art/kit/bake.py), each saying how much light of each colour comes from every side,
 * by day and by night.
 */
export interface ProbeHead {
  /** How many probes along the ship, across it, and in height. */
  readonly n: readonly [number, number, number];
  /** Heights above the deck. */
  readonly z: readonly number[];
  readonly inset: number;
  /** Which block of the file holds their numbers. */
  readonly sh: number;
}

/** Numbers per lookup: an even part and three slopes, three colours each. */
export const AIR = 12;

export class Air {
  private readonly data: Float32Array;

  /** `raw`: the probes' numbers as half floats, as they are in the room's file. */
  constructor(
    private readonly probes: ProbeHead,
    raw: Uint8Array,
    private readonly box: readonly [number, number, number, number, number, number],
  ) {
    const half = new Uint16Array(raw.buffer, raw.byteOffset, raw.byteLength / 2);
    this.data = Float32Array.from(half, fromHalf);
  }

  /**
   * Light at a place on the plan (x from the bow, y across), one height layer of the grid:
   * `day` and `night` say how much of each set of lamps is on. Adds `weight` times it to `out`.
   */
  at(
    x: number,
    y: number,
    layer: number,
    day: number,
    night: number,
    out: Float32Array,
    start = 0,
    weight = 1,
  ): void {
    const { n, inset } = this.probes;
    const [nx, ny, nz] = n;
    const [x0, y0, , x1, y1] = this.box;
    const u = clamp((x - x0 - inset) / Math.max(0.01, x1 - x0 - 2 * inset), 0, 1) * (nx - 1);
    const v = clamp((y - y0 - inset) / Math.max(0.01, y1 - y0 - 2 * inset), 0, 1) * (ny - 1);
    const i = Math.min(nx - 2, Math.floor(u));
    const j = Math.min(ny - 2, Math.floor(v));
    const fu = u - i;
    const fv = v - j;
    const base = Math.min(nz - 1, layer) * ny * nx;
    for (let q = 0; q < 4; q++) {
      const w = (q & 1 ? fu : 1 - fu) * (q & 2 ? fv : 1 - fv) * weight;
      if (w === 0) continue;
      const o = (base + (j + (q >> 1)) * nx + i + (q & 1)) * AIR * 2;
      for (let k = 0; k < AIR; k++)
        out[start + k]! += w * (this.data[o + k]! * day + this.data[o + AIR + k]! * night);
    }
  }

  /** Light at a height above the deck, between two layers of the grid. */
  between(
    x: number,
    y: number,
    height: number,
    day: number,
    night: number,
    out: Float32Array,
    start = 0,
    weight = 1,
  ): void {
    const { z } = this.probes;
    let k = 0;
    while (k < z.length - 2 && height > z[k + 1]!) k++;
    const t = clamp((height - z[k]!) / (z[k + 1]! - z[k]!), 0, 1);
    if (t < 1) this.at(x, y, k, day, night, out, start, weight * (1 - t));
    if (t > 0) this.at(x, y, k + 1, day, night, out, start, weight * t);
  }
}

/** The least red there is in the light on people, compared with how bright it is. */
const RED = 0.9;
const brightness = (c: Float32Array, i: number) =>
  0.2126 * c[i]! + 0.7152 * c[i + 1]! + 0.0722 * c[i + 2]!;

/**
 * Light with little red in it (screens, cold tables, blue lamps) makes people look ill. This takes the
 * colour out of one lookup, starting at `start`, until red has its share. Other light stays as is.
 */
export function kindToSkin(air: Float32Array, start = 0): void {
  const bright = brightness(air, start);
  const red = air[start]!;
  if (red >= RED * bright) return;
  const less = (RED * bright - red) / (bright - red);
  for (let i = start; i < start + AIR; i += 3) {
    const grey = brightness(air, i);
    for (let k = i; k < i + 3; k++) air[k]! += (grey - air[k]!) * less;
  }
}

/** The most light people ever seem to be in, for an eye that is open as far as their room asks. */
const MOST = 0.7;

/**
 * Close to a lamp or a bright table faces would be bleached white. Here light on people levels off
 * instead, as it does on film, going by the side it is brightest on: `open` is how far the eye opens
 * in the room they are in. Its colour, and which side it comes from, stay as they are.
 */
export function levelOff(air: Float32Array, open: number, start = 0): void {
  const slope = Math.hypot(...[3, 6, 9].map((k) => brightness(air, start + k)));
  const bright = (brightness(air, start) + slope) * open;
  if (bright < 1e-4) return;
  const less = (MOST * (1 - Math.exp(-bright / MOST))) / bright;
  for (let i = start; i < start + AIR; i++) air[i]! *= less;
}

const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));

function fromHalf(h: number): number {
  const s = h & 0x8000 ? -1 : 1;
  const e = (h >> 10) & 31;
  const m = h & 1023;
  if (e === 0) return s * 2 ** -14 * (m / 1024);
  return s * 2 ** (e - 15) * (1 + m / 1024);
}
