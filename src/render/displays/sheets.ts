/**
 * What the opening film shows besides pictures, on a canvas as large as the window: a chart that draws
 * itself, first every world of the Republic, then closer, our corner of it, with the same places as on the
 * bridge's course display; and the captain's orders as they are typed. In the green of the consoles, by
 * the same hand as the displays.
 */
import type { ChartShot } from '../../content/film';
import type { Leg } from '../../content/vessels';
import { INK, loadLetters, Pen, type At, type Lettering } from './pen';
import { along, chance } from './pictures';

const BLACK = 'rgb(3 8 6)';
const green = (strength: number): string => `rgb(126 226 168 / ${strength})`;
const red = (strength: number): string => `rgb(255 90 72 / ${strength})`;

/** The whole chart, in its own units: it fills a window of this shape, and fits into every other. */
const HIGH = 1080;
const WIDE = 1920;
/** Where our corner of it lies: its top left corner, its width and its height. */
const CORNER = { x: 1292, y: 352, w: 176, h: 99 };
/** The border above and below our corner, where the orders have more of it. */
const ABOVE: readonly At[] = [
  [1120, -90],
  [1205, 60],
  [1262, 170],
  [1352, 268],
];
const BELOW: readonly At[] = [
  [1512, 520],
  [1478, 700],
  [1560, 880],
  [1528, 1180],
];
/** Where the whole is named: its left end, its line, how long and how high. No world lies there. */
const TITLE = { x: 262, y: 222, w: 400, h: 60 };
/** Worlds are at least this far from each other. */
const APART = 88;
/** Seconds: from when until when the worlds come up, then the border, and how long going closer takes. */
const WORLDS = [0.3, 2.7] as const;
const BORDER = [2.3, 3.7] as const;
const GOING = 2.8;

const between = (t: number, from: number, to: number): number =>
  Math.min(1, Math.max(0, (t - from) / (to - from)));
const soft = (k: number): number => k * k * (3 - 2 * k);

interface Atlas {
  readonly worlds: readonly At[];
  /** The ways between them, by their numbers. */
  readonly ways: readonly (readonly [number, number])[];
}

/** What is shown of the chart: its middle, and how much of it is as high as the window. */
interface Sight {
  readonly x: number;
  readonly y: number;
  readonly high: number;
}

export class Sheets {
  private pen: Pen | null = null;
  private scale = 1;
  private atlas: Atlas | null = null;

  constructor(private readonly canvas: HTMLCanvasElement) {
    void loadLetters();
  }

  /** The chart, so many seconds after it came up; `light`: how much shows of it, 0 to 1. */
  chart(shot: ChartShot, leg: Leg, ship: string, t: number, light: number): void {
    const pen = this.fit(light);
    if (!pen) return;
    pen.start(this.scale, BLACK);
    this.atlas ??= atlasOf(shot.worlds, borderOf(leg));
    const near = soft(between(t, shot.closer, shot.closer + GOING));
    const sight = sightAt(near, t, pen);
    const spot = ([x, y]: At): At => {
      const k = pen.h / sight.high;
      return [pen.w / 2 + (x - sight.x) * k, pen.h / 2 + (y - sight.y) * k];
    };
    const far = 1 - between(near, 0.25, 0.8);
    const close = between(near, 0.72, 1);
    drawGrid(pen, spot, sight);
    drawBeyond(pen, spot, leg, t, shot.names.theirs, near);
    drawWorlds(pen, spot, this.atlas, t, far);
    if (far > 0) drawNames(pen, spot, shot, t, far);
    if (close > 0) drawCorner(pen, spot, leg, ship, t - shot.closer - GOING, close);
  }

  /** The orders: every line of them, and what has been typed of each. */
  orders(lines: readonly string[], typed: readonly string[], t: number, light: number): void {
    const pen = this.fit(light);
    if (!pen) return;
    pen.start(this.scale, BLACK);
    const gap = lines.indexOf('');
    const head = (i: number): boolean => i < gap;
    const how = (i: number): Lettering => ({
      size: head(i) ? 34 : 50,
      colour: head(i) ? green(0.8) : INK.bright,
      bold: !head(i),
      wide: 0.05,
    });
    // As large as the longest line allows.
    const widest = Math.max(...lines.map((line, i) => pen.measure(line.toUpperCase(), how(i))));
    const k = Math.min(1, (pen.w - 160) / widest);
    const high = lines.reduce((sum, line, i) => sum + step(line, head(i)), 0) * k;
    const left = Math.max(80, (pen.w - Math.max(widest * k, 900)) / 2);
    let y = (pen.h - high) / 2 + 10;

    const top = y - 96 * k;
    pen.text(left, top, 'INCOMING SIGNAL', { size: 26, colour: green(0.62), wide: 0.14 });
    pen.line(
      [
        [left, top + 18],
        [pen.w - left, top + 18],
      ],
      green(0.35),
      1.5,
    );
    typed.forEach((text, i) => {
      const { size = 28, ...rest } = how(i);
      y += step(lines[i]!, head(i)) * k;
      const letters = { ...rest, size: size * k };
      const said = text.toUpperCase();
      if (said) pen.text(left, y, said, letters);
      if (i < typed.length - 1) return;
      // The place where the next letter comes.
      const wide = said ? pen.measure(said, letters) + size * k * 0.12 : 0;
      const typing = text.length < lines[i]!.length;
      if (typing || t % 1.06 < 0.62)
        pen.box(left + wide, y - size * k * 0.74, size * k * 0.42, size * k * 0.8, green(0.9));
    });
  }

  /** The canvas as large as the window; what is drawn on it is at least as high and as wide as the chart. */
  private fit(light: number): Pen | null {
    const { canvas } = this;
    const { clientWidth, clientHeight } = canvas;
    const w = Math.round(clientWidth * devicePixelRatio);
    const h = Math.round(clientHeight * devicePixelRatio);
    if (w === 0 || h === 0) return null;
    canvas.style.opacity = String(light);
    if (this.pen && canvas.width === w && canvas.height === h) return this.pen;
    [canvas.width, canvas.height] = [w, h];
    this.scale = Math.min(h / HIGH, w / WIDE);
    this.pen = new Pen(canvas.getContext('2d')!, w / this.scale, h / this.scale);
    return this.pen;
  }
}

/** How far down the next line is. */
const step = (line: string, head: boolean): number => (line === '' ? 40 : head ? 50 : 76);

type Spot = (at: At) => At;

/** From all of the chart to our corner of it, always moving a little. */
function sightAt(near: number, t: number, { w, h }: Pen): Sight {
  const [wide, tight] = [HIGH * (1.03 - 0.008 * Math.min(t, 8)), CORNER.h * 1.28];
  // Where there is room for it, more of what lies beyond the border shows.
  const spare = Math.max(0, (tight * w) / HIGH / 2 - CORNER.w * 0.5);
  const middle = [
    CORNER.x + CORNER.w / 2 + Math.min(spare, 20),
    CORNER.y + CORNER.h * 0.58,
  ] as const;
  const high = wide * (tight / wide) ** near * (1 - 0.006 * near * Math.min(t, 16));
  // Our corner comes to the middle as it grows.
  const k = (wide - high) / (wide - tight);
  return {
    x: 930 + (middle[0] - 930) * k,
    y: 545 + (middle[1] - 545) * k,
    high: (high * h) / HIGH,
  };
}

const inCorner = ([x, y]: At): At => [CORNER.x + x * CORNER.w, CORNER.y + y * CORNER.h];

/** The border from top to bottom, through our corner where the orders have it. */
function borderOf(leg: Leg): At[] {
  const points = [...ABOVE, ...leg.line.map(([x, y]) => inCorner([x, y])), ...BELOW];
  return points.flatMap((point, i) =>
    i === points.length - 1
      ? [point]
      : Array.from({ length: 12 }, (_, k) => along(points, i, k / 12)),
  );
}

/** Worlds that aren't too close to each other, to the border or to our corner; and the ways between. */
function atlasOf(count: number, border: readonly At[]): Atlas {
  const worlds: At[] = [];
  const clear = (at: At, others: readonly At[], by: number) =>
    others.every(([x, y]) => Math.hypot(x - at[0], y - at[1]) > by);
  const middle: At = [CORNER.x + CORNER.w / 2, CORNER.y + CORNER.h / 2];
  for (let k = 1; worlds.length < count && k < 6000; k++) {
    const turn = chance(k + 0.13) * Math.PI * 2;
    const out = Math.sqrt(chance(k + 0.71));
    const at: At = [800 + Math.cos(turn) * out * 660, 520 + Math.sin(turn) * out * 370];
    const edge = Math.min(...border.filter(([, y]) => Math.abs(y - at[1]) < 60).map(([x]) => x));
    const room = APART * (1 - k / 9000);
    const named =
      at[0] > TITLE.x - 40 &&
      at[0] < TITLE.x + TITLE.w &&
      Math.abs(at[1] - TITLE.y - 8) < TITLE.h + 8;
    if (named || at[0] > edge - 60) continue;
    if (clear(at, worlds, room) && clear(at, [middle], 150)) worlds.push(at);
  }
  const heart: At = [800, 520];
  const far = ([x, y]: At) => Math.hypot(x - heart[0], y - heart[1]);
  worlds.sort((a, b) => far(a) - far(b));
  // Each is joined to the nearest of those before it, and some to a second one.
  const ways = worlds.flatMap((at, i) => {
    const near = worlds
      .slice(0, i)
      .map((other, n) => [Math.hypot(other[0] - at[0], other[1] - at[1]), n] as const)
      .sort((a, b) => a[0] - b[0]);
    return near
      .slice(0, chance(i + 0.4) > 0.55 ? 2 : 1)
      .filter(([length]) => length < 210)
      .map(([, n]): readonly [number, number] => [n, i]);
  });
  return { worlds, ways };
}

/** A faint net under everything, finer as one goes closer. */
function drawGrid(pen: Pen, spot: Spot, { x, y, high }: Sight): void {
  const wide = (high * pen.w) / pen.h;
  for (const size of [135, 13.5]) {
    const strength = Math.min(1, Math.max(0, ((size / high) * pen.h - 40) / 90)) * 0.075;
    if (strength <= 0 || (size / high) * pen.h > 1400) continue;
    for (let k = Math.ceil((x - wide / 2) / size); k * size < x + wide / 2; k++)
      pen.line([spot([k * size, y - high]), spot([k * size, y + high])], green(strength), 1);
    for (let k = Math.ceil((y - high / 2) / size); k * size < y + high / 2; k++)
      pen.line([spot([x - wide, k * size]), spot([x + wide, k * size])], green(strength), 1);
  }
}

/** The border, and what lies beyond it: hatched. */
function drawBeyond(pen: Pen, spot: Spot, leg: Leg, t: number, name: string, near: number): void {
  const drawn = soft(between(t, ...BORDER));
  if (drawn === 0) return;
  const border = borderOf(leg).map(spot);
  const shows = between(t, BORDER[1] - 0.5, BORDER[1] + 0.6);
  const { to } = pen;
  if (shows > 0) {
    to.save();
    to.beginPath();
    border.forEach(([x, y], i) => (i ? to.lineTo(x, y) : to.moveTo(x, y)));
    to.lineTo(pen.w + 4000, border.at(-1)![1]);
    to.lineTo(pen.w + 4000, border[0]![1]);
    to.closePath();
    to.clip();
    // The lines keep their place on the chart; closer up there are more of them.
    const [x0, y0] = spot([1500, 400]);
    const unit = spot([1501, 400])[0] - x0;
    for (const size of [22, 2.75]) {
      const gap = size * unit;
      const strength = Math.min(1, Math.max(0, (gap - 9) / 12)) * (gap > 90 ? 0 : 0.2) * shows;
      if (strength <= 0) continue;
      const first = Math.floor((-pen.h - (x0 - y0)) / gap);
      for (let k = first; x0 - y0 + k * gap < pen.w; k++) {
        const x = x0 - y0 + k * gap;
        pen.line(
          [
            [x, 0],
            [x + pen.h, pen.h],
          ],
          red(strength),
          1.4,
        );
      }
    }
    to.restore();
  }
  const many = Math.max(2, Math.round(border.length * drawn));
  pen.line(border.slice(0, many), red(0.95), 3, [16, 12]);
  // Its name lies in the middle of what shows of it.
  const strength = shows * Math.abs(1 - 2 * between(near, 0.2, 0.8)) ** 2;
  if (strength <= 0) return;
  const y = pen.h / 2 + HIGH * (near < 0.5 ? 0.1 : -0.26);
  const edge = Math.max(...border.filter((at) => Math.abs(at[1] - y) < 60).map(([x]) => x));
  const how: Lettering = {
    size: 38,
    colour: red(strength),
    align: 'center',
    bold: true,
    wide: 0.3,
  };
  const fits = (pen.w - edge - 90) / pen.measure(name.toUpperCase(), how);
  pen.text((edge + pen.w) / 2, y, name.toUpperCase(), { ...how, size: 38 * Math.min(1, fits) });
}

/** One world after the other, from the middle outwards, and the ways to them. */
function drawWorlds(pen: Pen, spot: Spot, { worlds, ways }: Atlas, t: number, light: number): void {
  if (light <= 0) return;
  const when = (i: number) => WORLDS[0] + ((WORLDS[1] - WORLDS[0]) * i) / worlds.length;
  for (const [from, to] of ways) {
    const k = soft(between(t, when(to) - 0.25, when(to) + 0.15));
    if (k === 0) continue;
    const [a, b] = [spot(worlds[from]!), spot(worlds[to]!)];
    pen.line([a, [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]], green(0.36 * light), 1.5);
  }
  worlds.forEach((world, i) => {
    const age = t - when(i);
    if (age < 0) return;
    const [x, y] = spot(world);
    const size = 3.4 + 3 * chance(i + 0.9) ** 2;
    pen.dot(x, y, size, `rgb(238 250 243 / ${light * Math.min(1, age * 6)})`);
    const ring = between(age, 0, 0.7);
    if (ring < 1) pen.ring(x, y, size + 26 * ring, green((1 - ring) * 0.8 * light), 1.6);
    else if (size > 5.4) pen.ring(x, y, size + 6, green(0.55 * light), 1.4);
  });
}

/** What the whole is called, how many worlds there are so far, and a frame round our corner. */
function drawNames(pen: Pen, spot: Spot, shot: ChartShot, t: number, light: number): void {
  const count = Math.round(shot.worlds * between(t, ...WORLDS));
  const at = spot([TITLE.x, TITLE.y]);
  pen.text(at[0], at[1], shot.names.all.toUpperCase(), {
    size: 46,
    colour: `rgb(238 250 243 / ${light * between(t, 0.2, 0.9)})`,
    bold: true,
    wide: 0.24,
  });
  pen.text(at[0] + 2, at[1] + 42, `${count} WORLDS`, {
    size: 28,
    colour: green(0.85 * light * between(t, 0.2, 0.9)),
    wide: 0.12,
  });
  const shows = between(t, BORDER[1], BORDER[1] + 0.3) * light;
  if (shows <= 0) return;
  // It closes in on our corner.
  const wide = 1 + 1.6 * (1 - soft(between(t, BORDER[1], BORDER[1] + 0.8)));
  const { x, y, w, h } = CORNER;
  const [left, top] = spot([x + (w / 2) * (1 - wide), y + (h / 2) * (1 - wide)]);
  const [right, low] = spot([x + (w / 2) * (1 + wide), y + (h / 2) * (1 + wide)]);
  const arm = Math.min(22, (right - left) / 4);
  for (const [cx, cy, dx, dy] of [
    [left, top, 1, 1],
    [right, top, -1, 1],
    [left, low, 1, -1],
    [right, low, -1, -1],
  ] as const)
    pen.line(
      [
        [cx + arm * dx, cy],
        [cx, cy],
        [cx, cy + arm * dy],
      ],
      `rgb(98 184 255 / ${shows})`,
      3,
    );
  pen.text(right, low + 38, shot.names.ours.toUpperCase(), {
    size: 28,
    align: 'right',
    colour: `rgb(98 184 255 / ${shows * between(t, BORDER[1] + 0.5, BORDER[1] + 0.9)})`,
    bold: true,
    wide: 0.1,
  });
}

/** Our corner: the Belt, the places we go to, the way there, and our ship where it begins. */
function drawCorner(pen: Pen, spot: Spot, leg: Leg, ship: string, t: number, light: number): void {
  const { to } = pen;
  const at = (x: number, y: number) => spot(inCorner([x, y]));
  to.save();
  to.globalAlpha = light;
  const { belt } = leg;
  for (let k = 0; k < 620; k++) {
    const u = chance(k) * (belt.length - 1);
    const i = Math.min(belt.length - 2, Math.floor(u));
    const [a, b] = [belt[i]!, belt[i + 1]!];
    const f = u - i;
    const off = (chance(k + 0.37) + chance(k + 0.61) - 1) * (a[2] + (b[2] - a[2]) * f) * 1.5;
    const [x, y] = at(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f + off);
    pen.dot(x, y, 1.4 + 2.2 * chance(k + 0.83) ** 3, green(chance(k + 0.2) > 0.7 ? 0.62 : 0.28));
  }
  const middle = belt[1]!;
  const [bx, by] = at(middle[0], middle[1]);
  pen.text(bx, by + 10, 'THE BELT', {
    ...{ size: 28, colour: green(0.9), align: 'center', wide: 0.3, edge: true },
  });

  // Where we go, growing from where we are.
  const stops = leg.stops.map(([, , x, y]) => at(x, y));
  const parts = stops.length - 1;
  const gone = soft(between(t, 0.3, 4.2)) * parts;
  const way: At[] = [];
  for (let k = 0; k <= gone * 30; k++) {
    const i = Math.min(parts - 1, Math.floor(k / 30));
    way.push(along(stops, i, k / 30 - i));
  }
  if (way.length > 1) pen.line(way, `${INK.friendly}cc`, 3, [12, 12]);
  const named = new Set<string>();
  leg.stops.forEach(([name], i) => {
    if (named.has(name)) return;
    named.add(name);
    const [x, y] = stops[i]!;
    pen.text(x, y + 50, name.toUpperCase(), {
      ...{ size: 28, colour: INK.bright, align: 'center', bold: i === 0, wide: 0.08, edge: true },
    });
    if (i > 0) pen.ring(x, y, 9, INK.bright, 2.6, BLACK);
  });
  const here = stops[0]!;
  const pulse = (((t % 2) + 2) % 2) / 1.4;
  if (pulse < 1) pen.ring(...here, 16 + 34 * pulse, `rgb(98 184 255 / ${0.7 * (1 - pulse)})`, 2);
  pen.sign(...here, 15, 'friendly', 0, 4);
  pen.dot(...here, 4, INK.friendly);
  pen.text(here[0], here[1] - 32, ship.toUpperCase(), {
    ...{ size: 26, colour: INK.friendly, align: 'center', bold: true, wide: 0.08, edge: true },
  });
  to.restore();
}
