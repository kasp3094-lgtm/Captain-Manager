/**
 * The picture on the decision screen (src/ui/DecisionView.tsx): what our sensors make of everything around
 * us, on a round scope with our bow up. Plain lines in the green of the consoles; only whom the matter is
 * about has the colour of their side, with their name, what they are up to, where they are and their shape
 * beside them. Drawn by the same hand as the bridge's displays, from the same readings.
 */
import type { Situation } from '../../content/events';
import type { Side } from '../../content/vessels';
import { bearingOf, placeAt, rangeOf, spokenBearing, type Contact } from '../../sim/contacts';
import { clock, DAY } from '../../sim/schedule';
import { placeBlocks, ringsFor, spread, type Area, type Line, type Place } from './layout';
import { INK, loadLetters, Pen, thousands, type At, type Lettering } from './pen';
import { brackets, chance, inkOf, wayOf, type Shapes } from './pictures';
import type { Outline, Readings } from './readings';

/** The green of the consoles, this strong. */
const green = (strength: number): string => `rgb(126 226 168 / ${strength})`;
const TEXT = '#bfe0cd';
const TURN = Math.PI / 180;
/** Degrees the beam goes round in a second. */
const BEAM = 42;
/** How far the scope reaches when nobody in particular is out there, in kilometres. */
const RANGE = 40000;
/** The shapes of ships: this large for every metre, unless the longest would be longer than that. */
const SHAPE = 1.3;
const LONGEST = 190;
/** An arrow shows where somebody will be in half an hour, but is never longer than this. */
const AHEAD = 0.5;
const ARROW = 64;
/** Around a sign, this much is kept free. */
const CLEAR = 17;

const NAME: Lettering = { size: 20, bold: true, colour: INK.bright, wide: 0.05 };
const SMALL: Lettering = { size: 15.5, colour: TEXT, wide: 0.05 };
const BEARING: Lettering = { size: 15.5, colour: green(0.75), align: 'center' };
const FIGURE: Lettering = { size: 14, colour: green(0.6), align: 'right', wide: 0.05 };

/** Somebody with writing beside them: us, or whom the matter is about. */
interface Named {
  readonly at: At;
  readonly side: Side | null;
  readonly name: string;
  /** What they are up to, and where they are. */
  readonly notes: readonly string[];
  readonly shape: Outline | null;
}

/** Where everything is on the canvas. */
interface Frame {
  readonly x: number;
  readonly y: number;
  readonly r: number;
  /** Kilometres from the middle to the rim, and from ring to ring. */
  readonly far: number;
  readonly step: number;
  readonly rings: number;
  /** Which way the beam points now, degrees. */
  readonly beam: number;
}

export class Scope {
  private pen: Pen | null = null;
  private scale = 1;
  /** Where the writing goes: worked out once, for as long as nothing moves. */
  private plan: { readonly of: string; readonly places: readonly Place[] } | null = null;

  constructor(private readonly canvas: HTMLCanvasElement) {
    // The letters may come late the first time; they are wider than the browser's own.
    void loadLetters().then(() => (this.plan = null));
  }

  /** How things stand: `situation` says what is written beside whom. */
  draw(now: Readings, situation: Situation | null, time: number, shapes: Shapes): void {
    const pen = this.fit();
    if (!pen) return;
    pen.start(this.scale, null);
    const held = (situation?.contacts ?? []).flatMap(({ ship, note }) => {
      const one = now.contacts.find(({ id }) => id === ship);
      return one ? [{ one, note }] : [];
    });
    const farthest = Math.max(...held.map(({ one }) => rangeOf(one)), 0) || RANGE * 0.9;
    const { step, count } = ringsFor(farthest);
    const frame: Frame = {
      ...{ x: pen.w / 2, y: pen.h / 2 + 4, r: Math.min(pen.w / 2 - 42, pen.h / 2 - 44) },
      ...{ far: step * count, step, rings: count, beam: (time * BEAM) % 360 },
    };
    const { x, y, r, far } = frame;
    const others = now.contacts.filter(
      (one) => rangeOf(one) < far * 0.97 && !held.some((other) => other.one === one),
    );

    drawBeam(pen, frame);
    const figures = drawScale(pen, frame);
    drawNoise(pen, frame, [...held.map(({ one }) => one), ...others], time);
    (situation?.rocks ?? []).forEach((rocks, i) => drawRocks(pen, frame, rocks, i));

    const track: Line = [
      [x, y],
      [x, y - r],
    ];
    pen.line([[x, y - 12], track[1]], `${INK.friendly}99`, 1.3, [7, 6]);
    const spots = spread(
      held.map(({ one }) => spotOf(frame, one)),
      48,
    );
    const names = others.map((one) => drawOther(pen, frame, one));
    const lines: Line[] = [track];
    const words = (situation?.lines ?? []).map(({ from, to, text }) => {
      const end = spots[held.findIndex(({ one }) => one.id === to)] ?? track[0];
      const start: At =
        from === 'track'
          ? [x, end[1]]
          : (spots[held.findIndex(({ one }) => one.id === from)] ?? track[0]);
      lines.push([start, end]);
      return drawLine(pen, start, end, text.toUpperCase());
    });
    held.forEach(({ one }, i) => {
      const at = spots[i]!;
      drawEcho(pen, frame, at, inkOf(one.side));
      lines.push(...drawArrow(pen, frame, one, at));
      pen.sign(...at, 8.5, one.side, wayOf(one), 2.2);
      if (i === 0) brackets(pen, ...at, 16, 16, INK.bright, 1.4);
    });
    pen.sign(x, y, 8, 'friendly', 0, 2.2);
    pen.dot(x, y, 2.4, INK.friendly);

    const named: Named[] = [
      {
        ...{ at: [x, y], side: 'friendly', name: now.name },
        ...{ notes: situation ? [situation.ours] : [], shape: shapes(now.ours.model) },
      },
      ...held.map(({ one, note }, i): Named => ({
        ...{ at: spots[i]!, side: one.side, name: one.name },
        notes: [note, `${spokenBearing(one)}°  ${kilometres(rangeOf(one))} km`],
        shape: one.model ? shapes(one.model) : null,
      })),
    ];
    const signs = named.map(({ at: [a, b] }): Area => [a - CLEAR, b - CLEAR, a + CLEAR, b + CLEAR]);
    this.write(pen, frame, named, [...signs, ...figures, ...names, ...words], lines);

    pen.text(24, 38, 'SENSOR ARRAY', { ...NAME, wide: 0.08 });
    pen.text(24, 57, 'BOW UP', { ...SMALL, colour: green(0.75), wide: 0.08 });
    const [day, minute] = [Math.floor(now.total / DAY) + 1, Math.floor(now.total % DAY)];
    pen.text(pen.w - 14, 38, clock(minute).replace(':', ''), { ...NAME, align: 'right' });
    pen.text(pen.w - 14, 57, `DAY ${day}`, { ...SMALL, colour: green(0.75), align: 'right' });
  }

  /** Who is who. */
  private write(
    pen: Pen,
    { x, y, r }: Frame,
    named: readonly Named[],
    areas: readonly Area[],
    lines: readonly Line[],
  ): void {
    const longest = Math.max(...named.map(({ shape }) => (shape ? sizeOf(shape)[0] : 0)), 1);
    const metre = Math.min(SHAPE, LONGEST / longest);
    const sized = named.map((one) => {
      const [long, high] = one.shape ? sizeOf(one.shape) : [0, 0];
      const wide = Math.max(
        pen.measure(one.name.toUpperCase(), NAME),
        ...one.notes.map((note) => pen.measure(note.toUpperCase(), SMALL)),
        long * metre,
      );
      const down = 17 + one.notes.length * 18;
      return { ...one, w: wide, h: one.shape ? down + 8 + high * metre : down + 5 };
    });
    const of = JSON.stringify(sized.map(({ at, w, h }) => [...at, w, h].map(Math.round)));
    if (this.plan?.of !== of) {
      const paper = { w: pen.w, h: pen.h, round: { x, y, r }, areas, lines };
      this.plan = { of, places: placeBlocks(sized, paper) };
    }
    sized.forEach(({ name, notes, side, shape }, i) => {
      const { area, side: hand } = this.plan!.places[i]!;
      const align = hand === 'left' ? 'right' : 'left';
      const edge = hand === 'left' ? area[2] : area[0];
      const ink = inkOf(side);
      pen.text(edge, area[1] + 17, name.toUpperCase(), { ...NAME, align });
      notes.forEach((note, k) =>
        pen.text(edge, area[1] + 35 + k * 18, note.toUpperCase(), {
          ...{ ...SMALL, align, colour: k === 0 ? ink : TEXT },
        }),
      );
      if (!shape) return;
      const [long] = sizeOf(shape);
      const top = area[1] + 25 + notes.length * 18;
      drawShape(pen, shape, hand === 'left' ? edge - long * metre : edge, top, metre, ink);
    });
  }

  /** The canvas as large as the page shows it, its letters as large as the page's. */
  private fit(): Pen | null {
    const { canvas } = this;
    const { clientWidth, clientHeight } = canvas;
    const w = Math.round(clientWidth * devicePixelRatio);
    const h = Math.round(clientHeight * devicePixelRatio);
    if (w === 0 || h === 0) return null;
    if (this.pen && canvas.width === w && canvas.height === h) return this.pen;
    [canvas.width, canvas.height] = [w, h];
    const letter = parseFloat(getComputedStyle(canvas).fontSize) / 16;
    this.scale = letter * devicePixelRatio;
    this.plan = null;
    this.pen = new Pen(canvas.getContext('2d')!, clientWidth / letter, clientHeight / letter);
    return this.pen;
  }
}

/** Where a contact shows; never on top of our own sign, however near it is. */
function spotOf({ x, y, r, far }: Frame, one: Contact): At {
  const range = rangeOf(one) || 1;
  const out = Math.max(36, (range / far) * r);
  return [x + (one.right / range) * out, y - (one.ahead / range) * out];
}

/** How brightly something still glows since the beam went over it; `at` is a place on the canvas. */
function glow({ x, y, beam }: Frame, at: At): number {
  const since = (((beam - Math.atan2(at[0] - x, y - at[1]) / TURN) % 360) + 360) % 360;
  return Math.exp(-since / 110);
}

/** A short arc across the beam: how anything out there shows on a scope. */
function arc(pen: Pen, { x, y }: Frame, [a, b]: At, long: number, colour: string, width: number) {
  const { to } = pen;
  const far = Math.hypot(a - x, b - y);
  const way = Math.atan2(b - y, a - x);
  to.beginPath();
  to.arc(x, y, far, way - long / far, way + long / far);
  to.strokeStyle = colour;
  to.lineWidth = width;
  to.stroke();
}

/** The glass, and the beam going round it with its trail. */
function drawBeam({ to }: Pen, { x, y, r, beam }: Frame): void {
  const glass = to.createRadialGradient(x, y, 0, x, y, r);
  glass.addColorStop(0, green(0.075));
  glass.addColorStop(1, green(0.03));
  const trail = to.createConicGradient((beam - 90) * TURN, x, y);
  trail.addColorStop(0.74, green(0));
  trail.addColorStop(0.999, green(0.17));
  trail.addColorStop(1, green(0));
  for (const fill of [glass, trail]) {
    to.beginPath();
    to.arc(x, y, r, 0, Math.PI * 2);
    to.fillStyle = fill;
    to.fill();
  }
}

/** Rings, the scale round the rim and the cross in the middle; tells where the figures are. */
function drawScale(pen: Pen, { x, y, r, step, rings }: Frame): Area[] {
  for (let k = 1; k <= rings; k++)
    pen.ring(x, y, (r * k) / rings, green(k < rings ? 0.2 : 0.6), k < rings ? 1 : 1.6);
  const rim = r + 9;
  pen.ring(x, y, rim, green(0.25), 1);
  const figures: Area[] = [];
  for (let deg = 0; deg < 360; deg += 5) {
    const [up, right] = placeAt(deg, 1);
    const long = deg % 30 === 0 ? 9 : deg % 10 === 0 ? 6 : 3;
    pen.line(
      [
        [x + right * rim, y - up * rim],
        [x + right * (rim - long), y - up * (rim - long)],
      ],
      green(deg % 10 ? 0.35 : 0.7),
      deg % 30 ? 1 : 1.5,
    );
    if (deg % 30) continue;
    const [a, b] = [x + right * (r + 24), y - up * (r + 21) + 5.5];
    pen.text(a, b, String(deg).padStart(3, '0'), BEARING);
    figures.push([a - 14, b - 13, a + 14, b + 3]);
  }
  for (const [a, b] of [
    [-1, 0],
    [1, 0],
    [0, 1],
  ] as const)
    pen.line(
      [
        [x, y],
        [x + a * r, y + b * r],
      ],
      green(0.16),
      1,
    );
  for (let i = 0; i < rings; i++) {
    // The last a little higher, clear of the noise round the rim.
    const last = i === rings - 1;
    const down = y + (r * (i + 1)) / rings - (last ? 14 : 6);
    const text = kilometres(step * (i + 1)) + (last ? ' KM' : '');
    pen.text(x - 6, down, text, FIGURE);
    figures.push([x - 6 - pen.measure(text, FIGURE), down - 13, x, down + 6]);
  }
  return figures;
}

/** What the array hears, all the way round: the drives of those on the scope stand out. */
function drawNoise(pen: Pen, { x, y, r }: Frame, heard: readonly Contact[], time: number): void {
  const beat = Math.floor(time * 9);
  const loud = heard
    .filter((one) => one.loud > 0)
    .map((one) => ({
      at: bearingOf(one),
      power: one.loud * Math.min(1.3, 21000 / (rangeOf(one) || 1)) * 24,
    }));
  const line: At[] = [];
  for (let i = 0; i <= 720; i++) {
    const deg = i / 2;
    let high = 2 + 3.5 * chance((i % 720) + beat * 7.3) * chance((i % 720) * 1.7 + beat);
    for (const { at, power } of loud) {
      const off = Math.abs(((deg - at + 540) % 360) - 180);
      if (off < 9) high += power * Math.exp(-off * off * 0.2) * (0.8 + 0.3 * chance(i + beat));
    }
    const [up, right] = placeAt(deg, r - high);
    line.push([x + right, y - up]);
  }
  pen.line(line, green(0.5), 1);
}

/** Rocks: many small echoes, that light up as the beam goes over them. */
function drawRocks(
  pen: Pen,
  frame: Frame,
  { at, wide }: Situation['rocks'][number],
  salt: number,
): void {
  const { x, y, r, far } = frame;
  const { to } = pen;
  const [ahead, right] = placeAt(...at);
  const across = (wide / far) * r;
  const count = Math.round(Math.min(220, 24 + across * 0.72));
  to.save();
  to.beginPath();
  to.arc(x, y, r - 1, 0, Math.PI * 2);
  to.clip();
  for (let i = 0; i < count; i++) {
    const way = chance(i + salt * 97) * Math.PI * 2;
    const out = Math.sqrt(chance(i + 0.37 + salt)) * (across / 2) * (0.6 + 0.6 * chance(i + 0.9));
    const spot: At = [
      x + (right / far) * r + Math.cos(way) * out,
      y - (ahead / far) * r + Math.sin(way) * out,
    ];
    const strength = 0.13 + 0.5 * glow(frame, spot) * (0.4 + 0.6 * chance(i + 0.5));
    const long = 1.2 + 4.5 * chance(i + 0.11) ** 3;
    arc(pen, frame, spot, long, green(strength), 1 + 1.3 * chance(i + 0.7));
  }
  to.restore();
}

/** Somebody who goes about their business: small and dim, with a name. Tells where that is. */
function drawOther(pen: Pen, frame: Frame, one: Contact): Area {
  const [x, y] = spotOf(frame, one);
  const text = one.name.toUpperCase();
  const left = x > frame.x;
  const how: Lettering = { size: 14, colour: green(0.6), align: left ? 'right' : 'left' };
  pen.to.globalAlpha = 0.6;
  pen.sign(x, y, 6, one.side, wayOf(one), 1.6);
  pen.to.globalAlpha = 1;
  pen.text(x + (left ? -12 : 12), y + 5, text, how);
  const wide = 14 + pen.measure(text, how);
  return [left ? x - wide : x - 8, y - 9, left ? x + 8 : x + wide, y + 9];
}

/** From one to another, with a few words along it. Tells where those are. */
function drawLine(pen: Pen, from: At, to: At, text: string): Area {
  pen.line([from, to], `${INK.bright}cc`, 1.2, [3, 4]);
  const how: Lettering = { ...SMALL, colour: INK.bright };
  const wide = pen.measure(text, how);
  const [dx, dy] = [Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1])];
  const [x, y] = [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2];
  if (dy > dx) {
    pen.text(x + 10, y + 5, text, how);
    return [x + 6, y - 11, x + 14 + wide, y + 9];
  }
  // Over the line; where that is short, over the signs at its ends too.
  const base = y - (dx < wide + 40 ? 24 : 7) - (dy / (dx || 1)) * (wide / 2);
  pen.text(x, base, text, { ...how, align: 'center' });
  return [x - wide / 2 - 4, base - 15, x + wide / 2 + 4, base + 5];
}

/** What the beam finds where a contact is. */
function drawEcho(pen: Pen, frame: Frame, at: At, ink: string): void {
  pen.to.globalAlpha = 0.12 + 0.55 * glow(frame, at);
  arc(pen, frame, at, 14, ink, 7);
  pen.to.globalAlpha = 1;
}

/** Where a contact is going, as we see it. */
function drawArrow(pen: Pen, { r, far }: Frame, one: Contact, [x, y]: At): Line[] {
  const speed = Math.hypot(...one.drift);
  const long = Math.min(ARROW, ((speed * AHEAD) / far) * r);
  if (long < 22) return [];
  const [up, right] = [one.drift[0] / speed, one.drift[1] / speed];
  const end: At = [x + right * long, y - up * long];
  const head = (out: number, side: number): At => [
    end[0] + right * out - up * side,
    end[1] - up * out - right * side,
  ];
  const ink = inkOf(one.side);
  pen.line([[x, y], end], ink, 1.6);
  pen.shape([head(7, 0), head(-4, 4.4), head(-4, -4.4)], ink);
  return [[[x, y], end]];
}

/** How long and how high a shape is, metres. */
function sizeOf(shape: Outline): [long: number, high: number] {
  const long = shape.map(([a]) => a);
  const high = shape.map(([, b]) => b);
  return [Math.max(...long) - Math.min(...long), Math.max(...high) - Math.min(...high)];
}

/** A ship from port, its bow to the left. */
function drawShape(pen: Pen, shape: Outline, x: number, y: number, metre: number, ink: string) {
  const bow = Math.min(...shape.map(([a]) => a));
  const top = Math.max(...shape.map(([, b]) => b));
  const line = shape.map(([a, b]): At => [x + (a - bow) * metre, y + (top - b) * metre]);
  pen.shape(line, `${ink}20`, ink, 1.15);
}

/** 17,800; 160; 0.5: as exact as it matters. */
function kilometres(km: number): string {
  if (km >= 1000) return thousands(km, 100);
  return km >= 10 ? String(Math.round(km)) : String(Math.round(km * 10) / 10);
}
