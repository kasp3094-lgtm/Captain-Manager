// Stains, scuffs, drips and rings: thirty-eight years of people.
import { full, rng, svg, times } from './lib.mjs';

const items = [];
const add = (id, w, h, body, ppm = 420) => items.push({ id, w, h, ppm, html: svg(w, h, body) });
for (let i = 1; i <= 4; i++) {
  const g = rng(40 + i);
  add(
    `scuff:${i}`,
    700,
    160,
    times(26, () => {
      const x = g.range(20, 640),
        y = 158 - Math.abs(g.range(-1, 1)) ** 2 * 130,
        l = g.range(12, 90),
        s = g.range(-14, 14);
      return `<path d="M${x} ${y}q${l / 2} ${s} ${l} ${s * 0.4}" stroke="rgba(28,26,24,${g.range(0.1, 0.42).toFixed(2)})" stroke-width="${g.range(1.2, 6)}" fill="none" stroke-linecap="round"/>`;
    }),
  );
}
for (let i = 1; i <= 4; i++) {
  const g = rng(70 + i);
  const n = 26;
  const r = Array.from({ length: n }, () => g.range(0.62, 1));
  const p = r.map((_, k) => (r[(k + n - 1) % n] + 2 * r[k] + r[(k + 1) % n]) / 4);
  const ring = (s) =>
    `M${p.map((q, k) => `${(200 + 185 * s * q * Math.cos((6.283 * k) / n)).toFixed(1)} ${(200 + 185 * s * q * Math.sin((6.283 * k) / n)).toFixed(1)}`).join('L')}Z`;
  const c = ['52,38,24', '30,30,32', '60,44,26', '36,34,30'][i - 1];
  add(
    `stain:${i}`,
    400,
    400,
    `<defs><filter id="b${i}"><feGaussianBlur stdDeviation="7"/></filter></defs><path d="${ring(1)}" fill="rgba(${c},.26)" filter="url(#b${i})"/><path d="${ring(0.8)}" fill="rgba(${c},.20)" filter="url(#b${i})"/><path d="${ring(0.96)}" fill="none" stroke="rgba(${c},.22)" stroke-width="5" filter="url(#b${i})"/>`,
    300,
  );
}
for (let i = 1; i <= 3; i++) {
  const g = rng(90 + i);
  add(
    `drip:${i}`,
    260,
    700,
    `<defs><linearGradient id="d${i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgb(96,58,28)" stop-opacity=".62"/><stop offset="1" stop-color="rgb(96,62,34)" stop-opacity="0"/></linearGradient><filter id="db${i}"><feGaussianBlur stdDeviation="3"/></filter></defs>${times(
      9,
      () => {
        const x = g.range(24, 220),
          w = g.range(4, 18),
          h = g.range(160, 690);
        return `<path d="M${x} 0h${w}q-1 ${h * 0.6} ${-w * 0.3} ${h}h${-w * 0.4}z" fill="url(#d${i})" filter="url(#db${i})"/>`;
      },
    )}`,
    260,
  );
}
for (let i = 1; i <= 2; i++)
  add(
    `ring:${i}`,
    100,
    100,
    `<circle cx="50" cy="50" r="41" fill="none" stroke="rgba(74,44,20,.5)" stroke-width="3"/><circle cx="50" cy="50" r="38" fill="none" stroke="rgba(74,44,20,.22)" stroke-width="${i === 1 ? 5 : 2}" stroke-dasharray="${i === 1 ? '90 30' : '60 12 40 9'}"/>`,
    700,
  );
{
  const g = rng(130);
  add(
    'prints',
    1500,
    420,
    times(
      7,
      (i) =>
        `<g transform="translate(${90 + i * 205} ${i % 2 ? 275 : 135}) rotate(${g.range(82, 98)})" fill="rgba(34,30,26,${(0.34 - i * 0.035).toFixed(3)})"><path d="M-40 -110q40 -45 80 0q8 62 -8 116h-64q-16 -54 -8 -116z"/><path d="M-31 26h62v44q-31 26 -62 0z"/>${times(6, (k) => `<rect x="-46" y="${-92 + k * 17}" width="92" height="5.500" fill="black" style="mix-blend-mode:normal" opacity="0"/>`)}</g>`,
    ),
    260,
  );
}
{
  const g = rng(140);
  add(
    'hands',
    500,
    300,
    `<defs><filter id="hb"><feGaussianBlur stdDeviation="9"/></filter></defs>${times(12, () => `<ellipse cx="${g.range(70, 430)}" cy="${g.range(60, 240)}" rx="${g.range(22, 58)}" ry="${g.range(15, 36)}" fill="rgba(50,42,34,${g.range(0.05, 0.13).toFixed(2)})" filter="url(#hb)"/>`)}`,
    260,
  );
}
void full;
export default items;
