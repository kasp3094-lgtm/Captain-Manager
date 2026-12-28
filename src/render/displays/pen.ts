/**
 * What the bridge's displays are drawn with: lines, letters and the signs of a plot, on a canvas. One hand
 * for all of them, so that a colour means the same everywhere.
 */
import type { Side } from '../../content/vessels';

/** Pale for what is read, amber for what the captain is to notice, and the sides of a plot. */
export const INK = {
  bright: '#eef6f6',
  plain: '#bfd2d4',
  dim: '#76908f',
  faint: '#2a3d40',
  dark: '#101a1d',
  back: '#05090b',
  note: '#ffb24a',
  good: '#7fe0a4',
  friendly: '#62b8ff',
  unknown: '#ffd24d',
  hostile: '#ff5a48',
} as const;

const LETTERS = '"Barlow Condensed", "Arial Narrow", sans-serif';

/** Asks for the letters the displays are drawn with; until they are here, the browser's own do. */
export function loadLetters(): Promise<unknown> {
  return Promise.all(
    [500, 600].map((weight) => document.fonts.load(`${weight} 30px "Barlow Condensed"`, 'A0')),
  );
}

export interface Lettering {
  readonly size?: number;
  readonly colour?: string;
  readonly align?: CanvasTextAlign;
  readonly bold?: boolean;
  /** Extra room between letters, in shares of their size. */
  readonly wide?: number;
  /** A dark edge around the letters: on a chart, whatever lies behind them stops short. */
  readonly edge?: boolean;
}

export type At = readonly [x: number, y: number];

export class Pen {
  constructor(
    readonly to: CanvasRenderingContext2D,
    /** The size of the picture; it may be drawn larger or smaller than that. */
    readonly w: number,
    readonly h: number,
  ) {}

  /** Starts a new picture: `back` behind it, or nothing. */
  start(scale: number, back: string | null): void {
    const { to, w, h } = this;
    to.setTransform(scale, 0, 0, scale, 0, 0);
    to.clearRect(0, 0, w, h);
    if (back) {
      to.fillStyle = back;
      to.fillRect(0, 0, w, h);
    }
    to.lineJoin = to.lineCap = 'round';
  }

  text(x: number, y: number, text: string, how: Lettering = {}): void {
    const { size = 28, colour = INK.plain, align = 'left', bold = false, wide = 0.03, edge } = how;
    const { to } = this;
    to.font = `${bold ? 600 : 500} ${size}px ${LETTERS}`;
    to.letterSpacing = `${size * wide}px`;
    to.textAlign = align;
    to.textBaseline = 'alphabetic';
    if (edge) {
      to.strokeStyle = INK.back;
      to.lineWidth = size * 0.4;
      to.strokeText(text, x, y);
    }
    to.fillStyle = colour;
    to.fillText(text, x, y);
  }

  /** How wide something will be when it is written. */
  measure(text: string, { size = 28, bold = false, wide = 0.03 }: Lettering = {}): number {
    this.to.font = `${bold ? 600 : 500} ${size}px ${LETTERS}`;
    this.to.letterSpacing = `${size * wide}px`;
    return this.to.measureText(text).width;
  }

  /** The same lettering, smaller if the text would be wider than so much. */
  fit(text: string, wide: number, how: Lettering): Lettering {
    return { ...how, size: (how.size ?? 28) * Math.min(1, wide / this.measure(text, how)) };
  }

  /** A text in lines no wider than so much; a single word may be. */
  lines(text: string, wide: number, how: Lettering = {}): string[] {
    const out: string[] = [];
    let line = '';
    for (const word of text.split(' ')) {
      const longer = line ? `${line} ${word}` : word;
      if (line && this.measure(longer, how) > wide) {
        out.push(line);
        line = word;
      } else line = longer;
    }
    return [...out, line];
  }

  /** What the picture is, and at the right how it stands, with a line below. */
  head(title: string, right = '', colour: string = INK.plain): void {
    this.text(26, 48, title.toUpperCase(), {
      size: 42,
      colour: INK.bright,
      bold: true,
      wide: 0.05,
    });
    this.text(this.w - 26, 46, right.toUpperCase(), { size: 30, colour, align: 'right' });
    this.line(
      [
        [0, 66],
        [this.w, 66],
      ],
      INK.faint,
      3,
    );
  }

  line(points: readonly At[], colour: string, width = 2, dash: readonly number[] = []): void {
    const { to } = this;
    to.beginPath();
    points.forEach(([x, y], i) => (i ? to.lineTo(x, y) : to.moveTo(x, y)));
    to.setLineDash([...dash]);
    to.strokeStyle = colour;
    to.lineWidth = width;
    to.stroke();
    to.setLineDash([]);
  }

  shape(points: readonly At[], fill: string | null, edge: string | null = null, width = 2): void {
    const { to } = this;
    to.beginPath();
    points.forEach(([x, y], i) => (i ? to.lineTo(x, y) : to.moveTo(x, y)));
    to.closePath();
    if (fill) {
      to.fillStyle = fill;
      to.fill();
    }
    if (edge) {
      to.strokeStyle = edge;
      to.lineWidth = width;
      to.stroke();
    }
  }

  ring(
    x: number,
    y: number,
    r: number,
    colour: string,
    width = 2,
    fill: string | null = null,
  ): void {
    const { to } = this;
    to.beginPath();
    to.arc(x, y, r, 0, Math.PI * 2);
    if (fill) {
      to.fillStyle = fill;
      to.fill();
    }
    to.strokeStyle = colour;
    to.lineWidth = width;
    to.stroke();
  }

  dot(x: number, y: number, r: number, colour: string): void {
    const { to } = this;
    to.beginPath();
    to.arc(x, y, r, 0, Math.PI * 2);
    to.fillStyle = colour;
    to.fill();
  }

  box(x: number, y: number, w: number, h: number, colour: string): void {
    this.to.fillStyle = colour;
    this.to.fillRect(x, y, w, h);
  }

  /** A bar in blocks, as many lit as it is full. */
  bar(x: number, y: number, w: number, h: number, share: number, colour: string = INK.good): void {
    const n = Math.max(8, Math.round(w / 15));
    for (let i = 0; i < n; i++)
      this.box(x + (w * i) / n, y, (w / n) * 0.74, h, i < share * n - 0.01 ? colour : INK.faint);
  }

  /**
   * The sign for somebody on a plot: ours a circle, the unknown a square, the hostile a diamond. Whoever
   * goes about their business is an arrowhead pointing where they go; a thing that drifts is a cross.
   */
  sign(x: number, y: number, r: number, side: Side | null, way: number | null, width = 3.5): void {
    if (side === 'friendly') this.ring(x, y, r, INK.friendly, width, INK.back);
    else if (side === 'unknown')
      this.shape(square(x, y, r * 0.94, 0), INK.back, INK.unknown, width);
    else if (side === 'hostile')
      this.shape(square(x, y, r * 1.02, Math.PI / 4), INK.back, INK.hostile, width);
    else if (way === null) {
      const d = r * 0.7;
      this.line(
        [
          [x - d, y - d],
          [x + d, y + d],
        ],
        INK.plain,
        width,
      );
      this.line(
        [
          [x - d, y + d],
          [x + d, y - d],
        ],
        INK.plain,
        width,
      );
    } else {
      const point = (turn: number, far: number): At => [
        x + Math.sin(way + turn) * far,
        y - Math.cos(way + turn) * far,
      ];
      this.shape(
        [point(0, r * 1.25), point(2.45, r), point(Math.PI, r * 0.35), point(-2.45, r)],
        INK.back,
        INK.plain,
        width,
      );
    }
  }
}

function square(x: number, y: number, r: number, turn: number): At[] {
  return [1, 3, 5, 7].map((k) => {
    const a = (k * Math.PI) / 4 + turn;
    return [x + Math.cos(a) * r * Math.SQRT2 * 0.92, y + Math.sin(a) * r * Math.SQRT2 * 0.92];
  });
}

/** 29400 → "29,400". */
export function thousands(value: number, step = 1): string {
  return (Math.round(value / step) * step).toLocaleString('en-US');
}
