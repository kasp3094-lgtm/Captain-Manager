/**
 * What the bridge's displays show, drawn anew every little while: the plot, the contact the sensors watch,
 * what the listening array hears, the course and our own ship. (The view outside is a real picture; view.ts
 * writes over it.) Each is a function of the readings and the time, on a canvas of its own.
 */
import type { PartGroup, ShipPart, Side } from '../../content/vessels';
import {
  bearingOf,
  closing,
  placeAt,
  placeThen,
  rangeOf,
  spokenBearing,
  type Contact,
} from '../../sim/contacts';
import { clock, DAY } from '../../sim/schedule';
import type { Outline, ShipLines } from '../merge';
import { apart, placeBlocks, type Area, type Line } from './layout';
import { drawShape, sizeOf, tellingOf } from './lines';
import { INK, thousands, type At, type Lettering, type Pen } from './pen';
import type { Readings } from './readings';

export type Draw = (pen: Pen, now: Readings, time: number, shapes: Shapes) => void;
/** The lines round a model, once it is here. */
export type Shapes = (model: string) => ShipLines | null;

const SIDE_INK: Readonly<Record<Side, string>> = {
  friendly: INK.friendly,
  unknown: INK.unknown,
  hostile: INK.hostile,
};
const SIDE_NAME: Readonly<Record<Side, string>> = {
  friendly: 'Friendly',
  unknown: 'Not identified',
  hostile: 'Hostile',
};

export const inkOf = (side: Side | null): string => (side ? SIDE_INK[side] : INK.plain);

/** Which way something points on a plot, radians clockwise from our bow; null if it only drifts. */
export function wayOf({ drift, loud }: Contact): number | null {
  return loud > 0 ? Math.atan2(drift[1], drift[0]) : null;
}

const timeOf = (total: number): string => clock(Math.floor(total % DAY));

/** The same "chance" every time: 0 to 1 for a number. */
export function chance(n: number): number {
  const x = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return x - Math.floor(x);
}

/** Everything in range, seen from above with our bow up. */
export const plot: Draw = (pen, now, time) => {
  const [cx, cy, r, far] = [330, 362, 252, 40000];
  pen.head('Plot', `Bow up   ${timeOf(now.total)}`, INK.dim);
  for (let k = 1; k <= 4; k++)
    pen.ring(cx, cy, (r * k) / 4, k < 4 ? INK.faint : INK.dim, k < 4 ? 2 : 3);
  for (let deg = 0; deg < 360; deg += 10) {
    const [up, right] = placeAt(deg, 1);
    const long = deg % 30 ? 8 : 16;
    pen.line(
      [
        [cx + right * r, cy - up * r],
        [cx + right * (r - long), cy - up * (r - long)],
      ],
      INK.dim,
      deg % 30 ? 2 : 3,
    );
  }
  for (let deg = 0; deg < 360; deg += 90) {
    const [up, right] = placeAt(deg, 1);
    pen.line(
      [
        [cx + right * 22, cy - up * 22],
        [cx + right * (r - 18), cy - up * (r - 18)],
      ],
      INK.faint,
      2,
    );
    const x = cx + right * (r + 30);
    pen.text(x, cy - up * (r + 20) + 9, String(deg).padStart(3, '0'), {
      size: 25,
      colour: INK.dim,
      align: 'center',
    });
  }
  const figures = [1, 2, 3].map((k): Area => {
    const [text, how] = [thousands((far * k) / 4), { size: 21, colour: INK.dim }];
    const [x, y] = [cx + 8, cy + (r * k) / 4 - 7];
    pen.text(x, y, text, how);
    return [x, y - 16, x + pen.measure(text, how), y + 2];
  });

  const spot = (one: Contact): At => [cx + (one.right / far) * r, cy - (one.ahead / far) * r];
  // Ourselves: where we go is up.
  pen.line(
    [
      [cx, cy],
      [cx, cy - 46],
    ],
    INK.friendly,
    3,
  );
  pen.sign(cx, cy, 11, 'friendly', 0);
  pen.dot(cx, cy, 3.5, INK.friendly);
  const near = [...now.contacts].sort((a, b) => rangeOf(a) - rangeOf(b));
  for (const one of near) {
    const [x, y] = spot(one);
    for (let k = 1; k <= 6; k++) {
      const [bx, by] = spot(placeThen(one, k / 4));
      pen.dot(bx, by, 2.2, INK.dim);
    }
    pen.line([[x, y], spot(placeThen(one, -0.5))], inkOf(one.side), 3);
    pen.sign(x, y, 12, one.side, wayOf(one));
    if (one === now.watched) brackets(pen, x, y, 25 + Math.sin(time * 3) * 1.5, 25, INK.note);
  }
  // Names keep clear of each other, of the signs and the figures; whom the sensors watch comes first.
  const around = ([x, y]: At, half: number): Area => [x - half, y - half, x + half, y + half];
  const taken = [around([cx, cy], 14), ...figures];
  for (const one of near) taken.push(around(spot(one), one === now.watched ? 27 : 14));
  const lines = near.map((one): Line => [spot(one), spot(placeThen(one, -0.5))]);
  for (const one of [...near].sort((a, b) => +(b === now.watched) - +(a === now.watched))) {
    const held = one === now.watched;
    const how: Lettering = { size: 25, colour: held ? INK.bright : INK.plain };
    const block = { at: spot(one), w: pen.measure(one.name, how), h: 26, gap: held ? 36 : 22 };
    const paper = { w: 640, h: pen.h, round: { x: cx, y: cy, r }, areas: taken, lines };
    const { area, side } = placeBlocks([block], paper)[0]!;
    taken.push(area);
    const [x, align] =
      side === 'left' ? ([area[2], 'right'] as const) : ([area[0], 'left'] as const);
    pen.text(x, area[1] + 21, one.name, { ...how, align });
  }

  pen.line(
    [
      [640, 66],
      [640, pen.h],
    ],
    INK.faint,
    3,
  );
  pen.text(664, 110, near.length === 1 ? '1 contact' : `${near.length} contacts`, {
    size: 28,
    colour: INK.dim,
  });
  near.slice(0, 5).forEach((one, i) => {
    const y = 160 + i * 98;
    pen.sign(680, y - 10, 12, one.side, wayOf(one));
    const name = { size: 33, colour: INK.bright, bold: true };
    pen.text(708, y, one.name, pen.fit(one.name, pen.w - 708 - 18, name));
    pen.text(708, y + 34, `${spokenBearing(one)}°   ${thousands(rangeOf(one), 100)} km`, {
      size: 27,
    });
    if (one === now.watched) pen.box(650, y - 32, 6, 74, INK.note);
  });
};

/** Corners round something the sensors hold. */
export function brackets(
  pen: Pen,
  x: number,
  y: number,
  w: number,
  h: number,
  colour: string,
  width = 3.5,
): void {
  const k = Math.min(w, h) * 0.45;
  for (const [sx, sy] of [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
  ] as const)
    pen.line(
      [
        [x + sx * (w - k), y + sy * h],
        [x + sx * w, y + sy * h],
        [x + sx * w, y + sy * (h - k)],
      ],
      colour,
      width,
    );
}

/** The contact the sensors are watching. */
export const contact: Draw = (pen, now, time, shapes) => {
  const one = now.watched;
  if (!one) {
    pen.head('Contact', timeOf(now.total), INK.dim);
    pen.text(pen.w / 2, pen.h / 2, 'Nothing within range', {
      size: 40,
      colour: INK.dim,
      align: 'center',
    });
    return;
  }
  const ink = inkOf(one.side);
  pen.head('Contact', one.side ? SIDE_NAME[one.side] : 'Civilian', one.side ? ink : INK.dim);
  pen.sign(56, 122, 22, one.side, wayOf(one), 5);
  const name = { size: 56, colour: INK.bright, bold: true };
  pen.text(98, 138, one.name, pen.fit(one.name, 618 - 98 - 24, name));
  pen.text(98, 178, one.kind, { size: 31 });

  // The seam between the plates, halfway down, runs between two lines.
  const seen = one.seen.slice(0, 6);
  const [label, value] = [
    { size: 26, colour: INK.dim },
    { size: 29, colour: INK.bright },
  ];
  const column = Math.max(204, ...seen.map(([what]) => 26 + pen.measure(what, label) + 18));
  seen.forEach(([what, says], i) => {
    const y = 226 + i * 43;
    pen.text(26, y, what, label);
    pen.text(column, y, says, pen.fit(says, 618 - column - 20, value));
  });

  // Its shape, measured by laser, and what its drive gives off.
  const lines = one.model ? shapes(one.model) : null;
  const [x, y, w, h] = [618, 96, 316, 168] as const;
  pen.box(x, y, w, h, INK.dark);
  if (lines) {
    const line = tellingOf(lines);
    const [long, across] = sizeOf(line);
    const metre = Math.min((w - 36) / long, (h - 28) / across);
    const corner: At = [x + (w - long * metre) / 2, y + (h - across * metre) / 2];
    drawShape(pen, line, corner, metre, { ink, fill: `${ink}22`, width: 2.5 });
    const sweep = x + ((time * 46) % w);
    pen.line(
      [
        [sweep, y],
        [sweep, y + h],
      ],
      `${INK.bright}55`,
      2,
    );
  } else {
    pen.text(x + w / 2, y + h / 2 + 2, 'Too far off', {
      size: 28,
      colour: INK.dim,
      align: 'center',
    });
    pen.text(x + w / 2, y + h / 2 + 32, 'for a shape', {
      size: 28,
      colour: INK.dim,
      align: 'center',
    });
  }
  pen.text(x, y + h + 32, 'Shape', { size: 24, colour: INK.dim });
  const [gy, gh] = [320, 132];
  pen.box(x, gy, w, gh, INK.dark);
  const line: At[] = [];
  for (let k = 0; k <= 78; k++) {
    const u = k / 78;
    const peaks = [0.2, 0.42, 0.63, 0.81].reduce((sum, at, i) => {
      const off = at + (chance(one.id.length * 7 + i) - 0.5) * 0.12;
      return sum + Math.exp(-(((u - off) / 0.02) ** 2)) * (0.9 - i * 0.16);
    }, 0);
    const noise = 0.05 + 0.05 * chance(k + Math.floor(time * 5) * 91);
    line.push([x + u * w, gy + gh - 8 - (peaks * one.loud + noise) * (gh - 18)]);
  }
  pen.line(line, one.loud > 0 ? INK.good : INK.dim, 2.5);
  pen.text(x, gy + gh + 32, one.loud > 0 ? 'Drive' : 'Drive: silent', {
    size: 24,
    colour: INK.dim,
  });

  pen.line(
    [
      [0, 520],
      [pen.w, 520],
    ],
    INK.faint,
    3,
  );
  const speed = closing(one);
  const figures = [
    ['Bearing', `${spokenBearing(one)}°`],
    ['Range', `${thousands(rangeOf(one), 100)} km`],
    [speed >= 0 ? 'Closing' : 'Opening', `${Math.abs(speed).toFixed(1)} km/s`],
  ] as const;
  figures.forEach(([what, value], i) => {
    const at = [26, 240, 660][i]!;
    pen.text(at, 556, what, { size: 25, colour: INK.dim });
    pen.text(at, 614, value, { size: 54, colour: INK.bright, bold: true });
  });
};

/** The hours the array's picture goes back, and how many minutes each of its rows stands for. */
const HOURS = 6;
const ROW = 2;
const WIDE = 480;
const ROWS = (HOURS * 60) / ROW;

/** How loud it is from every side, WIDE values from astern over port, ahead and starboard to astern. */
function loudness(contacts: readonly Contact[], salt: number): Float32Array {
  const out = new Float32Array(WIDE);
  for (let i = 0; i < WIDE; i++) {
    const off = Math.abs(i / WIDE - 0.5) * 2;
    // Our own drives drown whatever is right astern.
    out[i] = 0.1 + 0.16 * chance(salt * 613 + i) + 0.5 * Math.max(0, off - 0.86) * 5;
  }
  for (const one of contacts) {
    if (one.loud <= 0) continue;
    const at = ((bearingOf(one) + 180) % 360) / 360;
    const loud =
      one.loud * Math.min(1.3, 21000 / rangeOf(one)) * (0.8 + 0.35 * chance(salt * 31 + at));
    for (let k = -4; k <= 4; k++) {
      const i = Math.round(at * WIDE) + k;
      if (i >= 0 && i < WIDE) out[i]! += loud * Math.exp(-k * k * 0.32);
    }
  }
  return out;
}

/** What the array has heard, a row for every two minutes, the newest on top. Kept, since most of it stays. */
class Heard {
  readonly canvas = document.createElement('canvas');
  private readonly pen: CanvasRenderingContext2D;
  private row = -Infinity;

  constructor() {
    this.canvas.width = WIDE;
    this.canvas.height = ROWS;
    this.pen = this.canvas.getContext('2d')!;
  }

  update(now: Readings): void {
    const row = Math.floor(now.total / ROW);
    const fresh = row - this.row;
    if (fresh === 0) return;
    const count = fresh > 0 && fresh < ROWS ? fresh : ROWS;
    if (count < ROWS) this.pen.drawImage(this.canvas, 0, count);
    const strip = this.pen.createImageData(WIDE, count);
    for (let k = 0; k < count; k++) {
      const loud = loudness(now.before(k * ROW), row - k);
      for (let i = 0; i < WIDE; i++) {
        const v = Math.min(1, loud[i]!);
        const at = (k * WIDE + i) * 4;
        strip.data[at] = 8 + 190 * v ** 2.4;
        strip.data[at + 1] = 16 + 232 * v ** 1.25;
        strip.data[at + 2] = 20 + 170 * v ** 1.5;
        strip.data[at + 3] = 255;
      }
    }
    this.pen.putImageData(strip, 0, 0);
    this.row = row;
  }
}

let heard: Heard | null = null;

/** What the listening array hears: all the way round, and back through the last hours. */
export const array: Draw = (pen, now, time) => {
  pen.head('Passive array', 'Listening only', INK.good);
  heard ??= new Heard();
  heard.update(now);
  const [x, w, top, y, h] = [84, 946, 150, 196, 306];
  pen.to.imageSmoothingEnabled = false;
  pen.to.drawImage(heard.canvas, x, y, w, h);
  pen.to.imageSmoothingEnabled = true;
  const loud = loudness(now.contacts, Math.floor(time * 4));
  const line: At[] = [];
  for (let i = 0; i < WIDE; i += 3)
    line.push([
      x + (i / WIDE) * w,
      188 - 74 * Math.min(1.05, Math.max(loud[i]!, loud[i + 1]!, loud[i + 2]!)),
    ]);
  pen.line(line, INK.good, 2.5);
  const heardOf = now.contacts.filter((one) => one.loud > 0);
  const names = heardOf.map((one) => ({
    at: x + (((bearingOf(one) + 180) % 360) / 360) * w,
    wide: pen.measure(one.name, { size: 25 }),
  }));
  apart(names, [x, x + w], 20).forEach((at, i) => {
    const colour = heardOf[i] === now.watched ? INK.bright : INK.plain;
    pen.text(at, top - 52, heardOf[i]!.name, { size: 25, colour, align: 'center' });
  });
  const words = ['Astern', 'Port', 'Ahead', 'Starboard', 'Astern'];
  words.forEach((word, i) => {
    const at = x + (w * i) / 4;
    pen.line(
      [
        [at, y + h],
        [at, y + h + 10],
      ],
      INK.dim,
      3,
    );
    pen.text(at, y + h + 38, word, {
      size: 26,
      colour: INK.dim,
      align: i === 0 ? 'left' : i === 4 ? 'right' : 'center',
    });
  });
  for (let k = 0; k <= HOURS; k += 2)
    pen.text(x - 12, y + 9 + ((h - 6) * k) / HOURS, k ? `-${k} h` : 'Now', {
      size: 24,
      colour: INK.dim,
      align: 'right',
    });
};

/** The way along the stops at a share between stop `i` and the next, bending gently. */
export function along(stops: readonly At[], i: number, t: number): At {
  const p = (k: number) => stops[Math.min(stops.length - 1, Math.max(0, k))]!;
  const [a, b, c, d] = [p(i - 1), p(i), p(i + 1), p(i + 2)];
  const mix = (k: 0 | 1) =>
    0.5 *
    (2 * b[k] +
      (c[k] - a[k]) * t +
      (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t +
      (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3);
  return [mix(0), mix(1)];
}

/** Where we are going, and how far along we are. */
export const course: Draw = (pen, now) => {
  const { leg } = now.orders;
  const days = now.total / DAY;
  const last = leg.stops.at(-1)![1];
  pen.head('Course', `Leg ${leg.number}   ${leg.name}`, INK.dim);
  const [w, h] = [724, pen.h - 68];
  const at = (x: number, y: number): At => [x * w, 68 + y * h];
  const { to } = pen;
  to.save();
  to.beginPath();
  to.rect(0, 68, w, h);
  to.clip();
  for (let k = 1; k < 8; k++)
    pen.line(
      [
        [(w * k) / 8, 68],
        [(w * k) / 8, pen.h],
      ],
      INK.dark,
      2,
    );
  for (let k = 1; k < 6; k++)
    pen.line(
      [
        [0, 68 + (h * k) / 6],
        [w, 68 + (h * k) / 6],
      ],
      INK.dark,
      2,
    );
  // The Belt: more rocks than anybody counted.
  const { belt, line } = leg;
  for (let k = 0; k < 620; k++) {
    const u = chance(k) * (belt.length - 1);
    const i = Math.min(belt.length - 2, Math.floor(u));
    const [a, b] = [belt[i]!, belt[i + 1]!];
    const f = u - i;
    const off = (chance(k + 0.37) + chance(k + 0.61) - 1) * (a[2] + (b[2] - a[2]) * f) * 1.5;
    const [x, y] = at(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f + off);
    pen.dot(x, y, 1.2 + 1.9 * chance(k + 0.83) ** 3, chance(k + 0.2) > 0.7 ? '#8d7a5c' : '#4f473a');
  }
  const middle = belt[Math.floor(belt.length / 2)]!;
  const [bx, by] = at(middle[0], middle[1]);
  pen.text(bx, by + 9, 'THE BELT', {
    size: 26,
    colour: '#c2ab84',
    align: 'center',
    wide: 0.35,
    edge: true,
  });
  pen.line(
    line.map(([x, y]) => at(x, y)),
    INK.hostile,
    3,
    [16, 12],
  );
  const border = at(...line[Math.floor(line.length / 2)]!);
  pen.text(border[0] - 14, border[1] + 4, 'The Line', { size: 25, align: 'right' });

  // Our way: what lies behind us in full, what lies ahead dashed.
  const stops = leg.stops.map(([, , x, y]) => at(x, y));
  const behind: At[] = [];
  const ahead: At[] = [];
  let here: At = stops[0]!;
  let way = 0;
  for (let i = 0; i < stops.length - 1; i++) {
    const [from, till] = [leg.stops[i]![1], leg.stops[i + 1]![1]];
    for (let k = 0; k <= 40; k++) {
      const day = from + ((till - from) * k) / 40;
      const point = along(stops, i, k / 40);
      if (day > days) ahead.push(point);
      else behind.push(point);
    }
    if (days >= from && days <= till) {
      here = along(stops, i, (days - from) / (till - from));
      const next = along(stops, i, Math.min(1, (days - from) / (till - from) + 0.03));
      way = Math.atan2(next[0] - here[0], here[1] - next[1]);
    }
  }
  if (days > last) here = stops.at(-1)!;
  pen.line([here, ...ahead], INK.friendly, 3, [10, 12]);
  if (behind.length) pen.line([...behind, here], INK.friendly, 5);
  const named = new Set<string>();
  leg.stops.forEach(([name], i) => {
    if (named.has(name)) return;
    named.add(name);
    const [x, y] = stops[i]!;
    pen.text(x + 2, y + 42, name, { size: 27, colour: INK.bright, align: 'center', edge: true });
    pen.shape(
      [
        [x - 9, y - 9],
        [x + 9, y - 9],
        [x + 9, y + 9],
        [x - 9, y + 9],
      ],
      INK.back,
      INK.bright,
      3,
    );
  });
  pen.line([here, [here[0] + Math.sin(way) * 40, here[1] - Math.cos(way) * 40]], INK.friendly, 3);
  pen.sign(...here, 14, 'friendly', way, 4);
  to.restore();

  pen.line(
    [
      [w, 66],
      [w, pen.h],
    ],
    INK.faint,
    3,
  );
  const next = leg.stops.find(([, day]) => day > days);
  const left = next ? (next[1] - days) * 24 : 0;
  const span =
    left >= 24 ? `${Math.floor(left / 24)} d ${Math.round(left % 24)} h` : `${left.toFixed(1)} h`;
  const facts: readonly (readonly [string, string])[] = [
    ['Day of this leg', `${Math.min(last, Math.floor(days) + 1)} of ${last}`],
    [next ? 'Next' : 'Arrived', next?.[0] ?? leg.stops.at(-1)![0]],
    ['In', next ? span : '-'],
    ['Speed', `${leg.speed.toFixed(1)} km/s`],
  ];
  facts.forEach(([what, value], i) => {
    const y = 108 + i * 84;
    pen.text(w + 24, y, what, { size: 25, colour: INK.dim });
    pen.text(w + 24, y + 38, value, { size: 38, colour: INK.bright, bold: true });
  });
  const how = { size: 27, colour: INK.note };
  pen
    .lines(now.orders.next, pen.w - w - 40, how)
    .forEach((line, i) => pen.text(w + 24, 468 + i * how.size * 1.25, line, how));
};

const COLUMNS: readonly (readonly [PartGroup, string])[] = [
  ['weapons', 'Weapons'],
  ['sensors', 'Sensors'],
  ['drive', 'Power and drive'],
  ['boats', 'Boats'],
];

/** Our own ship: what works, what is loaded and what is worn. */
export const ship: Draw = (pen, now, _, shapes) => {
  const { ours, name, readiness } = now;
  pen.head(name, `Readiness ${Math.round(readiness)}%`, readiness >= 40 ? INK.good : INK.note);
  const lines = shapes(ours.model);
  if (lines) {
    // From above and from port, side by side and as large as each other.
    const room = [(pen.w - 56 - 40) / 2, 196] as const;
    const metre = Math.min(room[0] / sizeOf(lines.above)[0], room[1] / sizeOf(lines.above)[1]);
    const how = { ink: INK.plain, fill: `${INK.friendly}14`, width: 2.5 };
    const draw = (line: Outline, x: number, places: readonly (readonly [number, number])[]) => {
      const [long, across] = sizeOf(line);
      const corner: At = [x + (room[0] - long * metre) / 2, 84 + (room[1] - across * metre) / 2];
      const at = drawShape(pen, line, corner, metre, how);
      for (const place of places) {
        const [a, b] = at(place);
        pen.dot(a, b, 8, INK.back);
        pen.dot(a, b, 5.5, INK.good);
      }
    };
    // Only what can be seen from there.
    const places = ours.parts.map(({ at }) => at);
    const above = places.filter(([, up]) => up > 0);
    draw(
      lines.above,
      28,
      above.map(([aft, , port]) => [aft, -port] as const),
    );
    const side = places.filter(([, , port]) => port >= 0);
    draw(
      lines.side,
      28 + room[0] + 40,
      side.map(([aft, up]) => [aft, up] as const),
    );
  }
  COLUMNS.forEach(([group, title], i) => {
    const x = 28 + i * 262;
    pen.text(x, 322, title.toUpperCase(), { size: 23, colour: INK.dim, wide: 0.08 });
    pen.line(
      [
        [x, 332],
        [x + 240, 332],
      ],
      INK.faint,
      3,
    );
    ours.parts
      .filter((part) => part.group === group)
      .slice(0, 4)
      .forEach((part, k) => row(pen, part, x, 362 + k * 51));
  });
};

function row(pen: Pen, { name, state, stock }: ShipPart, x: number, y: number): void {
  pen.dot(x + 6, y - 8, 5, INK.good);
  pen.text(x + 20, y, name, { size: 26, colour: INK.bright });
  if (stock) {
    pen.text(x + 240, y, `${thousands(stock.have)}`, { size: 26, align: 'right' });
    pen.bar(x + 20, y + 8, 220, 8, stock.have / stock.of);
  } else pen.text(x + 20, y + 22, state, { size: 22, colour: INK.dim });
}
