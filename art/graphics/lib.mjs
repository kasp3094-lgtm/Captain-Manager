// Helpers for the picture modules: repeatable randomness, SVG, stencils and print, and names from
// the content files.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'yaml';

export const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const read = (f) => parse(readFileSync(join(root, 'content', f), 'utf8'));
export const ship = read('ship/ship.yaml');
export const shipName = ship.name.replace(/^\S+\s+/, ''); // without the RNS
export const crew = read('crew/characters.yaml').characters;
export const vessels = read('vessels.yaml');
export const displays = read('ship/displays.yaml');
const names = read('crew/names.yaml');
export const family = names.family ?? names.families ?? [];

export function rng(seed) {
  let a = (seed * 2654435761) >>> 0 || 1;
  const f = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  f.range = (lo, hi) => lo + (hi - lo) * f();
  f.int = (n) => Math.floor(f() * n);
  f.pick = (list) => list[f.int(list.length)];
  return f;
}
export const times = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join('');
export const svg = (w, h, body, extra = '') =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" style="position:absolute;left:0;top:0" ${extra}>${body}</svg>`;
export const full = (style, body = '') =>
  `<div style="position:absolute;inset:0;${style}">${body}</div>`;

// ---- The navy's print shop: a few dull inks, rough paper, and stencils.
export const INK = {
  black: '#1b1e1d',
  white: '#cdcbbe',
  yellow: '#b39740',
  red: '#87382b',
  blue: '#38516a',
  olive: '#5a603f',
  grey: '#6c7374',
};
export const PAPER = { buff: '#cfc7ae', white: '#d8d5c7', green: '#c1c6b4', grey: '#c3c4bd' };
/** What each kind of room is painted as on signs and plans. */
export const ZONE = {
  command: '#4a5f72',
  habitation: '#626c5e',
  berthing: '#737061',
  medical: '#567c77',
  weapons: '#7c493d',
  engineering: '#8a7342',
  stores: '#676c6c',
  passage: '#555c5f',
  tank: '#555c5f',
  shaft: '#555c5f',
};

let sprayed = 0;
/** Paint sprayed through a stencil and scrubbed for years after: soft at the edges, thin in places. */
export const spray = (w, h, body, seed = 1, chip = 1) => {
  const n = ++sprayed;
  return svg(
    w,
    h,
    `<defs><filter id="sp${n}" x="-4%" y="-8%" width="108%" height="116%"><feTurbulence type="fractalNoise" baseFrequency="${(5 / Math.min(h, 260)).toFixed(4)}" numOctaves="4" seed="${seed}"/><feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 -11 ${(9.05 - 0.6 * chip).toFixed(2)}" result="m"/><feComposite in="SourceGraphic" in2="m" operator="in" result="s"/><feGaussianBlur in="s" stdDeviation="${(h * 0.022).toFixed(2)}"/><feComponentTransfer result="o"><feFuncA type="linear" slope=".28"/></feComponentTransfer><feMerge><feMergeNode in="o"/><feMergeNode in="s"/></feMerge></filter></defs><g filter="url(#sp${n})">${body}</g>`,
  );
};
/** Stencilled letters: `fit` squeezes them to that width when they would run wider. */
export const letters = (x, y, s, size, fill, anchor = 'start', fit = 0) => {
  const wide = s.length * size * 0.63;
  const squeeze = fit && wide > fit ? ` textLength="${fit}" lengthAdjust="spacingAndGlyphs"` : '';
  return `<text x="${x}" y="${y}" font-family="Stencil" font-size="${size}" fill="${fill}" text-anchor="${anchor}"${squeeze}>${s}</text>`;
};
/** Folds, rubbed corners and grime over anything printed on paper. */
export const worn = (w, h, seed = 1, k = 1) => {
  const g = rng(seed * 13 + 5);
  const n = ++sprayed;
  return svg(
    w,
    h,
    `<defs><filter id="wn${n}"><feTurbulence type="fractalNoise" baseFrequency=".012 .016" numOctaves="4" seed="${seed}"/><feColorMatrix values="0 0 0 0 .22 0 0 0 0 .19 0 0 0 0 .14 0 0 0 3.4 -1.62"/></filter><filter id="wg${n}"><feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="2" seed="${seed + 9}"/><feColorMatrix values="0 0 0 0 .1 0 0 0 0 .1 0 0 0 0 .09 0 0 0 1.6 -.86"/></filter></defs><rect width="${w}" height="${h}" filter="url(#wn${n})" opacity="${0.34 * k}"/><rect width="${w}" height="${h}" filter="url(#wg${n})" opacity="${0.3 * k}"/>${[g.range(0.46, 0.54), g.range(0.22, 0.28)].map((f, i) => (i && w < 300 ? '' : `<path d="M0 ${(h * f).toFixed(1)}H${w}" stroke="#fff" stroke-width="${w * 0.004}" opacity=".22"/><path d="M0 ${(h * f + w * 0.004).toFixed(1)}H${w}" stroke="#000" stroke-width="${w * 0.003}" opacity=".2"/>`)).join('')}<path d="M${(w * 0.5).toFixed(1)} 0V${h}" stroke="#fff" stroke-width="${w * 0.003}" opacity=".13"/>`,
    'data-worn=""',
  );
};

/** A wavy line across a picture: hills, waves, traces. Returns the points of a path. */
export function ridge(g, w, y, amp, step = 12, rough = 0.55) {
  const ks = Array.from({ length: 5 }, (_, i) => [
    ((i + 1) * g.range(0.7, 1.5) * 6.28) / w,
    g.range(0, 6.28),
    rough ** i,
  ]);
  const pts = [];
  for (let x = 0; x <= w + step; x += step)
    pts.push([x, y + amp * ks.reduce((s, [k, p, a]) => s + Math.sin(x * k + p) * a, 0)]);
  return pts;
}
export const area = (pts, h, fill, extra = '') =>
  `<path d="M${pts.map((p) => p.map((v) => v.toFixed(1)).join(' ')).join('L')}L${pts.at(-1)[0]} ${h}L0 ${h}Z" fill="${fill}" ${extra}/>`;
export const line = (pts, stroke, width = 2, extra = '') =>
  `<path d="M${pts.map((p) => p.map((v) => v.toFixed(1)).join(' ')).join('L')}" fill="none" stroke="${stroke}" stroke-width="${width}" ${extra}/>`;
/** Our ship is drawn 100 wide: how far along something is, metres aft of where the plans begin (her frames), and how far
 * down, metres above her lowest deck. */
export const along = (aft) => (aft + 26.9) * 0.7628;
export const down = (up) => 12 - (up - 6.65) * 0.7628;
const drawn = (paths, fill, x, y, k, extra) =>
  `<g transform="translate(${x} ${y}) scale(${k})" stroke-linejoin="round" ${extra}><path d="${paths[0]}" fill="${fill}"/><path d="${paths[1]}" fill="none"/></g>`;
/** The ship from port, bow to the left, in a box of 100 x 24. Her outline is the model's own (art/ships/outline.py);
 * the lines on it show if there is a stroke. */
export const profile = (fill, x, y, k, extra = '') =>
  drawn(
    [
      'M0 12.4 16.7 9.6 22 6.8 24 5.4 39.7 4.7 50.3 4.2 54.8 3.6 56 5 66.3 5.3 71.4 6.1 84.6 7.8 94.2 10.7 100 11.2 99.9 15.6 94.4 16 84.5 18.3 66.1 18.8 64.8 20.4 60.1 19.7 59.9 18.8 26.2 18.4 3.7 14.9 0 14.5Z',
      'M1 13.4H63M34.6 4.9V18.6M38.2 4.7V18.6M19.2 9.5 21.9 7M100 11.2 93 10.6H69.9L63 13.4 69.9 16.1H93',
    ],
    ...[fill, x, y, k, extra],
  );
/** The ship from above, bow to the left: 100 long and 40 wide, her middle 20 down. */
export const plan = (fill, x, y, k, extra = '') =>
  drawn(
    [
      'M0 15.3 2.2 14 27.5 9.4 57.9 6.2 65.5 4.2 63.1 2.9V1.5L69.9 0H92.4L100 .5V4.5L90 5.2 93.8 11.8V28.2L90 34.8 100 35.5V39.5L92.4 40H69.9L63.1 38.5V37.1L65.5 35.8 57.9 33.8 27.5 30.6 2.2 26 0 24.7V23.4L16.5 22.4V17.6L0 16.6Z',
      'M20.8 15.5V24.5M34.6 8.8V31.2M38.2 8.4V31.6M65.5 4.2 90 5.2M65.5 35.8 90 34.8M24 15H84M24 25H84',
    ],
    ...[fill, x, y, k, extra],
  );
/** The ship herself in oil: a picture of her from the game, painted over by art/tools/painting.py. */
export const painted = `data:image/jpeg;base64,${readFileSync(new URL('kestrel.jpg', import.meta.url)).toString('base64')}`;
/** The navy's crest: a hovering falcon over a star, in a ring. */
export const crest = (fill, bg, size) =>
  `<svg viewBox="-50 -50 100 100" width="${size}" height="${size}"><circle r="48" fill="${bg}" stroke="${fill}" stroke-width="3"/><circle r="42.5" fill="none" stroke="${fill}" stroke-width="1"/><path d="M0-30L4-18 10-16 34-25 27-11 38-13 28-2 34 0 15 8 8 20 13 32 0 26-13 32-8 20-15 8-34 0-28-2-38-13-27-11-34-25-10-16-4-18Z" fill="${fill}"/><path d="M0-24l2 5h-4z" fill="${bg}"/><path d="M0 1l2 5.500 5.800.300-4.500 3.700 1.500 5.700-4.800-3.200-4.800 3.200 1.500-5.700-4.500-3.700 5.800-.300z" fill="${bg}"/></svg>`;
