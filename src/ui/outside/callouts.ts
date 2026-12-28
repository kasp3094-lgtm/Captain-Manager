/**
 * Where the labels on a picture of ships go. For parts of a ship: a little out from what they point at,
 * away from the middle of it all, and clear of each other and of the edges. For whole ships: right by the
 * ship, clear of the others. All in CSS pixels.
 */
export interface Anchor {
  readonly id: string;
  /** What it points at. */
  readonly x: number;
  readonly y: number;
  /** The label's size. */
  readonly w: number;
  readonly h: number;
}

export interface Box {
  readonly left: number;
  readonly top: number;
  readonly right: number;
  readonly bottom: number;
}

/** A label for a whole ship: where the ship shows, and the label's size. */
export interface Framed {
  readonly id: string;
  readonly box: Box;
  readonly w: number;
  readonly h: number;
}

/** A label's top left corner, and where its line leaves it. */
export interface Placed {
  readonly id: string;
  readonly left: number;
  readonly top: number;
  readonly from: readonly [number, number];
}

const OUT = 46;
const GAP = 7;

export function placeLabels(anchors: readonly Anchor[], free: Box): Placed[] {
  if (anchors.length === 0) return [];
  const cx = anchors.reduce((sum, { x }) => sum + x, 0) / anchors.length;
  const cy = anchors.reduce((sum, { y }) => sum + y, 0) / anchors.length;
  const boxes = anchors.map(({ x, y, w, h }) => {
    // Rather above or below than beside: the picture is wider than it is high.
    const dx = (x - cx) * 0.35;
    const dy = y - cy || -1;
    const long = Math.hypot(dx, dy) || 1;
    return { x: x + (dx / long) * (OUT + w / 2), y: y + (dy / long) * (OUT + h / 2), w, h };
  });
  const inside = (box: (typeof boxes)[number]) => {
    box.x = Math.min(free.right - box.w / 2, Math.max(free.left + box.w / 2, box.x));
    box.y = Math.min(free.bottom - box.h / 2, Math.max(free.top + box.h / 2, box.y));
  };
  boxes.forEach(inside);
  for (let round = 0; round < 30; round++) {
    let clear = true;
    for (let i = 0; i < boxes.length; i++)
      for (let k = i + 1; k < boxes.length; k++) {
        const a = boxes[i]!;
        const b = boxes[k]!;
        const over = (a.w + b.w) / 2 + GAP - Math.abs(a.x - b.x);
        const up = (a.h + b.h) / 2 + GAP - Math.abs(a.y - b.y);
        if (over <= 0 || up <= 0) continue;
        clear = false;
        // Apart by the shorter way; those level with each other in the order of what they show.
        if (up <= over) {
          const way = (a.y - b.y || anchors[i]!.y - anchors[k]!.y || -1) < 0 ? -1 : 1;
          a.y += (way * up) / 2;
          b.y -= (way * up) / 2;
        } else {
          const way = (a.x - b.x || -1) < 0 ? -1 : 1;
          a.x += (way * over) / 2;
          b.x -= (way * over) / 2;
        }
        inside(a);
        inside(b);
      }
    if (clear) break;
  }
  return boxes.map((box, i) => {
    const { id, x, y } = anchors[i]!;
    const left = box.x - box.w / 2;
    const top = box.y - box.h / 2;
    return {
      id,
      left,
      top,
      from: [
        Math.min(left + box.w - 10, Math.max(left + 10, x)),
        y > top + box.h ? top + box.h : y < top ? top : top + box.h / 2,
      ],
    };
  });
}

/** A straight line, from one point to another. */
export type Line = readonly [readonly [number, number], readonly [number, number]];

/** How far a label keeps from the ship it names. */
const CLEAR = 16;

/**
 * Where the labels of whole ships go: right above or below their ship, or else beside it, wherever they
 * cover the least of the other ships, of each other and of the lines between ships.
 */
export function placeAround(
  ships: readonly Framed[],
  lines: readonly Line[],
  free: Box,
): Omit<Placed, 'from'>[] {
  const taken: Box[] = [];
  return ships.map(({ id, box, w, h }) => {
    const cx = (box.left + box.right) / 2;
    const cy = (box.top + box.bottom) / 2;
    const corners = [
      [cx - w / 2, box.top - CLEAR - h],
      [cx - w / 2, box.bottom + CLEAR],
      [box.right + CLEAR, cy - h / 2],
      [box.left - CLEAR - w, cy - h / 2],
    ] as const;
    let best = { left: 0, top: 0 };
    let least = Infinity;
    corners.forEach(([x, y], side) => {
      const left = Math.min(free.right - w, Math.max(free.left, x));
      const top = Math.min(free.bottom - h, Math.max(free.top, y));
      const own = { left, top, right: left + w, bottom: top + h };
      const covers =
        taken.reduce((sum, one) => sum + shared(own, one) * 4, 0) +
        ships.reduce((sum, one) => sum + shared(own, one.box), 0);
      const crossed = lines.reduce((sum, line) => sum + under(own, line), 0);
      const cost = covers / (w * h) + crossed / h + side * 0.05;
      if (cost >= least) return;
      least = cost;
      best = { left, top };
    });
    taken.push({ ...best, right: best.left + w, bottom: best.top + h });
    return { id, ...best };
  });
}

/** How much of the window two boxes both cover, in square pixels. */
function shared(a: Box, b: Box): number {
  const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
  const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
  return w > 0 && h > 0 ? w * h : 0;
}

/** How much of a line runs under a box, in pixels. */
function under(box: Box, [[ax, ay], [bx, by]]: Line): number {
  const long = Math.hypot(bx - ax, by - ay);
  const steps = Math.ceil(long / 6);
  let n = 0;
  for (let i = 0; i <= steps; i++) {
    const x = ax + ((bx - ax) * i) / steps;
    const y = ay + ((by - ay) * i) / steps;
    if (x > box.left && x < box.right && y > box.top && y < box.bottom) n++;
  }
  return (n / (steps + 1)) * long;
}

/** The line from one ship to another, without what would run over either: they are taken to be about as
 * round as an egg that fits their box. Null if nothing is left of it. */
export function between(a: Box, b: Box): Line | null {
  const middle = (box: Box) => [(box.left + box.right) / 2, (box.top + box.bottom) / 2] as const;
  const [ax, ay] = middle(a);
  const [bx, by] = middle(b);
  const [dx, dy] = [bx - ax, by - ay];
  /** How far along one is out of a ship. */
  const out = (box: Box) =>
    1 / Math.hypot((dx * 2) / (box.right - box.left), (dy * 2) / (box.bottom - box.top));
  const [from, to] = [out(a), 1 - out(b)];
  if (to - from < 0.06) return null;
  return [
    [ax + dx * from, ay + dy * from],
    [ax + dx * to, ay + dy * to],
  ];
}
