/**
 * Where the labels on a picture of ships go: a little out from what they point at, away from the
 * middle of it all, and clear of each other and of the edges. All in CSS pixels.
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
