// Helpers for the picture modules: repeatable randomness, SVG, and names from the content files.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'yaml';

export const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const read = (f) => parse(readFileSync(join(root, 'content', f), 'utf8'));
export const ship = read('ship/ship.yaml');
export const shipName = ship.name.replace(/^\S+\s+/, ''); // without the CNS
export const crew = read('crew/characters.yaml').characters;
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
/** The ship in profile, bow to the left, in a 100 x 24 box. */
export const profile = (fill, x, y, k, extra = '') =>
  `<g transform="translate(${x} ${y}) scale(${k})" ${extra}><path d="M0 13L9 7.5 24 7 28 2.5 60 2.5 63 6 84 6 86 4.5 93 4.5 96 7 96 17 93 19.5 86 19.5 84 18 12 18Z" fill="${fill}"/><path d="M40 2.5v-2.3M46 2.5v-1.5" stroke="${fill}" stroke-width=".7"/><path d="M96 8.5l4 -1.2v3.6l-4 -1zM96 14l4 -1v3.6l-4 -1.2z" fill="${fill}"/></g>`;
/** The navy's crest: a hovering falcon over a star, in a ring. */
export const crest = (fill, bg, size) =>
  `<svg viewBox="-50 -50 100 100" width="${size}" height="${size}"><circle r="48" fill="${bg}" stroke="${fill}" stroke-width="3"/><circle r="42.5" fill="none" stroke="${fill}" stroke-width="1"/><path d="M0-30L4-18 10-16 34-25 27-11 38-13 28-2 34 0 15 8 8 20 13 32 0 26-13 32-8 20-15 8-34 0-28-2-38-13-27-11-34-25-10-16-4-18Z" fill="${fill}"/><path d="M0-24l2 5h-4z" fill="${bg}"/><path d="M0 1l2 5.500 5.800.300-4.500 3.700 1.500 5.700-4.800-3.200-4.800 3.200 1.500-5.700-4.500-3.700 5.800-.300z" fill="${bg}"/></svg>`;
