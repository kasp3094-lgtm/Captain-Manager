/**
 * Paper for tests of what is drawn on a display: a canvas that only notes the letters put on it and the
 * area they take up.
 */
import { expect } from 'vitest';
import { share, type Area } from '../../../src/render/displays/layout';

export interface Written {
  readonly text: string;
  readonly area: Area;
}

/** A sheet so wide and high; `letter`: about how wide its letters are, in shares of their size. */
export function paper(clientWidth: number, clientHeight: number, letter = 0.46) {
  const written: Written[] = [];
  const state: Record<string, unknown> = {};
  const size = () => Number(/([\d.]+)px/.exec(String(state['font']))![1]);
  const wide = (text: string) => text.length * size() * letter;
  const write = (text: string, x: number, y: number) => {
    const { textAlign } = state;
    const back = textAlign === 'right' ? 1 : textAlign === 'center' ? 0.5 : 0;
    const left = x - wide(text) * back;
    written.push({ text, area: [left, y - size() * 0.72, left + wide(text), y] });
  };
  const pen = new Proxy(state, {
    get: (_, key: string) => {
      if (key === 'measureText') return (text: string) => ({ width: wide(text) });
      if (key === 'fillText') return write;
      if (key === 'createImageData') return (w: number, h: number) => ({ data: { length: w * h } });
      if (key.startsWith('create')) return () => ({ addColorStop: () => undefined });
      return state[key] ?? (() => undefined);
    },
  });
  const canvas = { clientWidth, clientHeight, width: 0, height: 0, getContext: () => pen };
  return {
    canvas: canvas as unknown as HTMLCanvasElement,
    pen: pen as unknown as CanvasRenderingContext2D,
    written,
  };
}

/** Everything is on the paper, and nothing over anything else. */
export function expectClear(written: readonly Written[], w: number, h: number, when = ''): void {
  written.forEach(({ text, area }, i) => {
    const [left, top, right, bottom] = area;
    const about = `${text} ${when}`;
    expect(left, about).toBeGreaterThanOrEqual(0);
    expect(top, about).toBeGreaterThanOrEqual(0);
    expect(right, about).toBeLessThanOrEqual(w);
    expect(bottom, about).toBeLessThanOrEqual(h);
    for (const other of written.slice(i + 1))
      expect(share(area, other.area), `${text} / ${other.text} ${when}`).toBeLessThan(0.08);
  });
}
