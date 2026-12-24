/**
 * Where a person can stand in one place aboard, as squares on each piece of its floor, and how to
 * walk from one point to another there: A* over the squares, up and down stairs too, then pulled
 * straight into a few waypoints.
 */
import { CLIMB, STEP, heightOn, type Place, type Sheet } from './map';

export type Spot3 = readonly [number, number, number];

/** Half a person's width: the crew keep this far from walls and furniture. */
export const CREW_RADIUS = 0.21;
const HEAD = 1.7;
/** Squares next to each other differ at most this much in height, or it's a drop. */
const RISE = 0.21;

export class Grid {
  readonly cell: number;
  private readonly x0: number;
  private readonly y0: number;
  private readonly columns: number;
  private readonly rows: number;
  private readonly size: number;
  /** Per piece of floor and square: its height, or NaN where nobody can stand. */
  private readonly height: Float32Array;
  private readonly layers: number;

  constructor(
    readonly place: Place,
    radius = CREW_RADIUS,
  ) {
    const [x0, y0, , x1, y1] = place.box;
    this.cell = place.kind === 'passage' ? 0.25 : 0.14;
    this.x0 = x0;
    this.y0 = y0;
    this.columns = Math.max(1, Math.floor((x1 - x0) / this.cell));
    this.rows = Math.max(1, Math.floor((y1 - y0) / this.cell));
    this.size = this.columns * this.rows;
    this.layers = place.sheets.length;
    this.height = new Float32Array(this.size * this.layers).fill(NaN);
    place.sheets.forEach((sheet, layer) => this.paint(sheet, layer, radius));
    this.stack();
  }

  private paint(sheet: Sheet, layer: number, radius: number): void {
    const { place, cell, columns, rows, height } = this;
    const [x0, y0, , x1, y1] = place.box;
    const base = layer * this.size;
    const low = Math.min(sheet.from, sheet.to);
    const high = Math.max(sheet.from, sheet.to);
    // On a stair the next steps up are no obstacle, only what stands higher.
    const over = sheet.from === sheet.to ? STEP : CLIMB;
    const solids = place.solids.filter(
      ([, , bottom, , , top]) => top > low + 0.2 && bottom < high + HEAD,
    );
    for (let r = 0; r < rows; r++) {
      const y = this.y0 + (r + 0.5) * cell;
      if (y < sheet.y0 || y > sheet.y1 || y < y0 + radius || y > y1 - radius) continue;
      for (let c = 0; c < columns; c++) {
        const x = this.x0 + (c + 0.5) * cell;
        if (x < sheet.x0 || x > sheet.x1 || x < x0 + radius || x > x1 - radius) continue;
        const h = heightOn(sheet, x, y);
        let free = true;
        for (const [a, b, bottom, d, e, top] of solids) {
          if (top <= h + over || bottom >= h + HEAD) continue;
          const dx = x - Math.min(Math.max(x, a), d);
          const dy = y - Math.min(Math.max(y, b), e);
          if (dx * dx + dy * dy < radius * radius) {
            free = false;
            break;
          }
        }
        if (free) height[base + r * columns + c] = h;
      }
    }
  }

  /** Under a platform or the low end of a ramp there is no floor to stand on. */
  private stack(): void {
    const { sheets } = this.place;
    for (const upper of sheets) {
      const slope = upper.from !== upper.to;
      sheets.forEach((lower, layer) => {
        if (lower === upper || lower.from !== lower.to) return;
        if (lower.from >= Math.max(upper.from, upper.to)) return;
        if (!slope && upper.from > lower.from + STEP) return;
        for (let i = 0; i < this.size; i++) {
          const c = i % this.columns;
          const x = this.x0 + (c + 0.5) * this.cell;
          const y = this.y0 + ((i - c) / this.columns + 0.5) * this.cell;
          if (x <= upper.x0 || x >= upper.x1 || y <= upper.y0 || y >= upper.y1) continue;
          const room = heightOn(upper, x, y) - lower.from;
          if (room > -0.01 && room < HEAD) this.height[layer * this.size + i] = NaN;
        }
      });
    }
  }

  private square(x: number, y: number): number {
    const c = Math.floor((x - this.x0) / this.cell);
    const r = Math.floor((y - this.y0) / this.cell);
    if (c < 0 || r < 0 || c >= this.columns || r >= this.rows) return -1;
    return r * this.columns + c;
  }

  private centre(node: number): Spot3 {
    const i = node % this.size;
    const c = i % this.columns;
    const r = Math.floor(i / this.columns);
    return [this.x0 + (c + 0.5) * this.cell, this.y0 + (r + 0.5) * this.cell, this.height[node]!];
  }

  /** The square under a point with feet near z; -1 if nobody can stand there. */
  node(x: number, y: number, z: number, slack = 0.3): number {
    const i = this.square(x, y);
    if (i < 0) return -1;
    let best = -1;
    let least = slack;
    for (let k = 0; k < this.layers; k++) {
      const gap = Math.abs(this.height[k * this.size + i]! - z);
      if (gap < least) {
        least = gap;
        best = k * this.size + i;
      }
    }
    return best;
  }

  /** The nearest place to stand, within `reach` metres. `fits` can turn squares down. */
  nearest(
    x: number,
    y: number,
    z: number,
    reach = 1.5,
    fits?: (x: number, y: number) => boolean,
  ): Spot3 | null {
    const steps = Math.ceil(reach / this.cell);
    let best: Spot3 | null = null;
    let least = reach;
    for (let r = -steps; r <= steps; r++) {
      for (let c = -steps; c <= steps; c++) {
        const node = this.node(x + c * this.cell, y + r * this.cell, z);
        if (node < 0) continue;
        const at = this.centre(node);
        const d = Math.hypot(at[0] - x, at[1] - y);
        if (d < least && (!fits || fits(at[0], at[1]))) {
          best = at;
          least = d;
        }
      }
    }
    return best;
  }

  private *beside(node: number): Generator<readonly [number, number]> {
    const { columns, rows, size, height } = this;
    const i = node % size;
    const c = i % columns;
    const r = (i - c) / columns;
    const h = height[node]!;
    for (let dr = -1; dr <= 1; dr++) {
      for (let dc = -1; dc <= 1; dc++) {
        if (dr === 0 && dc === 0) continue;
        const nc = c + dc;
        const nr = r + dr;
        if (nc < 0 || nr < 0 || nc >= columns || nr >= rows) continue;
        const slant = dr !== 0 && dc !== 0;
        const next = this.step(nr * columns + nc, h);
        if (next < 0) continue;
        // No cutting corners.
        if (slant && (this.step(r * columns + nc, h) < 0 || this.step(nr * columns + c, h) < 0))
          continue;
        yield [next, slant ? Math.SQRT2 : 1];
      }
    }
  }

  /** The square a step leads to from height h; -1 if it's blocked or a drop. */
  private step(i: number, h: number): number {
    let best = -1;
    let least = RISE;
    for (let k = 0; k < this.layers; k++) {
      const gap = Math.abs(this.height[k * this.size + i]! - h);
      if (gap < least) {
        least = gap;
        best = k * this.size + i;
      }
    }
    return best;
  }

  /** A walk between two points; both should be places to stand. Null if there is no way. */
  path(from: Spot3, to: Spot3): Spot3[] | null {
    const start = this.node(...from, 0.5);
    const goal = this.node(...to, 0.5);
    if (start < 0 || goal < 0) return null;
    if (start === goal) return [from, to];
    if (this.clear(from, to)) return [from, to];
    const { columns, size, height } = this;
    const cost = new Float32Array(height.length).fill(Infinity);
    const came = new Int32Array(height.length).fill(-1);
    const done = new Uint8Array(height.length);
    const heap = new Heap();
    const gi = goal % size;
    const [gc, gr] = [gi % columns, Math.floor(gi / columns)];
    const gz = height[goal]!;
    const guess = (node: number) => {
      const i = node % size;
      const dx = Math.abs((i % columns) - gc);
      const dy = Math.abs(Math.floor(i / columns) - gr);
      const flat = Math.max(dx, dy) + (Math.SQRT2 - 1) * Math.min(dx, dy);
      // A stair climbs three quarters of what it goes along.
      return Math.max(flat, (Math.abs(height[node]! - gz) * 1.3) / this.cell);
    };
    cost[start] = 0;
    heap.push(start, guess(start));
    while (heap.size > 0) {
      const node = heap.pop();
      if (node === goal) break;
      if (done[node]) continue;
      done[node] = 1;
      for (const [next, length] of this.beside(node)) {
        const total = cost[node]! + length;
        if (total >= cost[next]! - 1e-4) continue;
        cost[next] = total;
        came[next] = node;
        heap.push(next, total + guess(next));
      }
    }
    if (came[goal] === -1) return null;
    const nodes: number[] = [];
    for (let at = goal; at !== -1; at = came[at]!) nodes.push(at);
    nodes.reverse();
    return this.straighten([from, ...nodes.slice(1, -1).map((node) => this.centre(node)), to]);
  }

  /** Drops waypoints wherever the straight way is clear, keeping those where stairs begin and end. */
  private straighten(points: readonly Spot3[]): Spot3[] {
    const out: Spot3[] = [points[0]!];
    let anchor = 0;
    for (let i = 2; i < points.length; i++) {
      if (!this.clear(points[anchor]!, points[i]!)) {
        out.push(points[i - 1]!);
        anchor = i - 1;
      }
    }
    out.push(points[points.length - 1]!);
    return out;
  }

  /** True when someone can walk straight from a to b, the slope the same all the way. */
  clear(a: Spot3, b: Spot3): boolean {
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const n = Math.ceil(length / (this.cell * 0.4));
    let h = a[2];
    for (let i = 0; i <= n; i++) {
      const t = n === 0 ? 1 : i / n;
      const x = a[0] + (b[0] - a[0]) * t;
      const y = a[1] + (b[1] - a[1]) * t;
      const square = this.square(x, y);
      if (square < 0) return false;
      const node = this.step(square, h);
      if (node < 0) return false;
      h = this.height[node]!;
      if (Math.abs(h - (a[2] + (b[2] - a[2]) * t)) > 0.17) return false;
    }
    return true;
  }

  /** Every square that can be walked to from a point, as a test on points. */
  reachable(from: Spot3): (x: number, y: number, z: number) => boolean {
    const seen = new Uint8Array(this.height.length);
    const first = this.node(...from, 0.5);
    const queue = first < 0 ? [] : [first];
    if (first >= 0) seen[first] = 1;
    while (queue.length > 0) {
      for (const [next] of this.beside(queue.pop()!)) {
        if (seen[next]) continue;
        seen[next] = 1;
        queue.push(next);
      }
    }
    return (x, y, z) => {
      const node = this.node(x, y, z);
      return node >= 0 && seen[node] === 1;
    };
  }

  /** Every square someone can stand on. */
  *squares(): Generator<Spot3> {
    for (let node = 0; node < this.height.length; node++)
      if (!Number.isNaN(this.height[node]!)) yield this.centre(node);
  }
}

/** A binary min-heap of squares by priority, for A*. */
class Heap {
  private readonly items: number[] = [];
  private readonly keys: number[] = [];

  get size(): number {
    return this.items.length;
  }

  push(item: number, key: number): void {
    const { items, keys } = this;
    let i = items.length;
    items.push(item);
    keys.push(key);
    while (i > 0) {
      const parent = (i - 1) >> 1;
      if (keys[parent]! <= key) break;
      items[i] = items[parent]!;
      keys[i] = keys[parent]!;
      i = parent;
    }
    items[i] = item;
    keys[i] = key;
  }

  pop(): number {
    const { items, keys } = this;
    const top = items[0]!;
    const item = items.pop()!;
    const key = keys.pop()!;
    if (items.length === 0) return top;
    let i = 0;
    for (;;) {
      const left = i * 2 + 1;
      let least = i;
      let leastKey = key;
      for (const child of [left, left + 1]) {
        if (child < items.length && keys[child]! < leastKey) {
          least = child;
          leastKey = keys[child]!;
        }
      }
      if (least === i) break;
      items[i] = items[least]!;
      keys[i] = keys[least]!;
      i = least;
    }
    items[i] = item;
    keys[i] = key;
    return top;
  }
}
