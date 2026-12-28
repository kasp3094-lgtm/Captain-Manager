// Draws every sign, poster, label, stain and display picture aboard, as web pages rendered by
// Chromium, and packs them into sheets for the game.
//
//   node art/graphics/build.mjs            draw, and write regions.json plus previews
//   node art/graphics/build.mjs --pack     also compress into public/assets/ship/
//   node art/graphics/build.mjs --fresh    pack them all anew (then every room has to be built again)
//
// Pictures come from the modules below. Each is { id, w, h, html, ppm? }: size in millimetres,
// HTML laid out at 1 CSS px = 1 mm, and pixels per metre (default 900). Transparent backgrounds
// stay transparent. Screens are { id, html } laid out at 512 x 320.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from '@playwright/test';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const work = join(process.env.ART_WORK ?? join(root, 'artifacts', 'art'), 'graphics');
const out = join(root, 'public', 'assets', 'ship');
mkdirSync(work, { recursive: true });

const PAGE = 2048;
const PAD = 5;
const CELL = [512, 320];
const GRID = [8, 6]; // also in src/render/shipMaterial.ts

const fonts = process.env.ART_FONTS ?? '/home/user/art-env/fonts/node_modules/@fontsource';
const face = (family, pkg, weights, style = 'normal') =>
  weights
    .map((w) => {
      const file = `${fonts}/${pkg}/files/${pkg}-latin-${w}-${style}.woff2`;
      if (!existsSync(file)) throw new Error(`no font ${file}`);
      const data = readFileSync(file).toString('base64');
      return `@font-face{font-family:'${family}';font-weight:${w};font-style:${style};src:url(data:font/woff2;base64,${data})}`;
    })
    .join('\n');
const FONTS = [
  face('Barlow', 'barlow', [400, 500, 600, 700]),
  face('Barlow Condensed', 'barlow-condensed', [400, 500, 600, 700, 800]),
  face('Plex Mono', 'ibm-plex-mono', [400, 500, 600]),
  face('Caveat', 'caveat', [400, 600, 700]),
  face('Marker', 'permanent-marker', [400]),
  face('Playfair', 'playfair-display', [400, 700, 900]),
  face('Stencil', 'saira-stencil-one', [400]),
  face('Type', 'special-elite', [400]),
  face('Tube', 'vt323', [400]),
].join('\n');

const load = async (name) => {
  const file = join(here, `${name}.mjs`);
  return existsSync(file) ? (await import(pathToFileURL(file).href)).default : [];
};
const pictures = [];
for (const name of ['signs', 'labels', 'posters', 'papers', 'marks'])
  pictures.push(...(await load(name)));
const screens = await load('screens');

// ---- Packing. The rooms remember where on the sheets a picture is, so one that hasn't changed its
// size keeps its place and a new one goes where there is room: tallest first, beside what is there.
const boxes = pictures.map((p) => {
  const k = (p.ppm ?? 900) / 1000;
  return { p, k, w: Math.max(4, Math.round(p.w * k)), h: Math.max(4, Math.round(p.h * k)) };
});
const known = join(here, 'regions.json');
const before =
  existsSync(known) && !process.argv.includes('--fresh')
    ? JSON.parse(readFileSync(known, 'utf8')).pictures
    : {};
const pages = [];
const put = (b, page, x, y) => {
  while (pages.length <= page) pages.push([]);
  pages[page].push(Object.assign(b, { page, x, y }));
};
const free = (page, b, x, y) =>
  x + b.w + PAD <= PAGE &&
  y + b.h + PAD <= PAGE &&
  page.every(
    (o) =>
      x >= o.x + o.w + PAD * 2 ||
      o.x >= x + b.w + PAD * 2 ||
      y >= o.y + o.h + PAD * 2 ||
      o.y >= y + b.h + PAD * 2,
  );
const fresh = [];
for (const b of boxes) {
  if (b.w + PAD * 2 > PAGE || b.h + PAD * 2 > PAGE)
    throw new Error(`${b.p.id} is too big for a page`);
  const at = before[b.p.id];
  if (at && at[3] === b.w && at[4] === b.h) put(b, at[0], at[1], at[2]);
  else fresh.push(b);
}
fresh.sort((a, b) => b.h - a.h || b.w - a.w);
for (const b of fresh) {
  const spot = () => {
    for (const [n, page] of pages.entries()) {
      const xs = [PAD, ...page.map((o) => o.x + o.w + PAD * 2)];
      const ys = [PAD, ...page.map((o) => o.y + o.h + PAD * 2)].sort((p, q) => p - q);
      for (const y of ys) for (const x of xs) if (free(page, b, x, y)) return [n, x, y];
    }
    return [pages.length, PAD, PAD];
  };
  put(b, ...spot());
}
const ids = new Set();
for (const { id } of [...pictures, ...screens]) {
  if (ids.has(id)) throw new Error(`two pictures called ${id}`);
  ids.add(id);
}
if (screens.length > GRID[0] * GRID[1]) throw new Error('too many screens');

// ---- Drawing
const css = `${FONTS}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:transparent}
.item{position:absolute;overflow:hidden}
.in{position:absolute;left:0;top:0;transform-origin:0 0;font-family:'Barlow';color:#111;line-height:1.1}
.c{font-family:'Barlow Condensed'}.m{font-family:'Plex Mono'}.hand{font-family:'Caveat'}.mark{font-family:'Marker'}
.st{font-family:'Stencil';font-weight:400}.type{font-family:'Type';font-weight:400}`;
const wrap = (body, w, h) =>
  `<!doctype html><meta charset="utf-8"><style>${css}</style><body style="width:${w}px;height:${h}px;position:relative">${body}</body>`;

const local = '/opt/pw-browsers/chromium';
const browser = await chromium.launch(existsSync(local) ? { executablePath: local } : {});
const draw = async (html, w, h, file, clear) => {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.setContent(html);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: file, omitBackground: clear });
  await page.close();
};
for (const [n, page] of pages.entries()) {
  const body = page
    .map(
      (b) =>
        `<div class="item" style="left:${b.x}px;top:${b.y}px;width:${b.w}px;height:${b.h}px"><div class="in" style="width:${b.p.w}px;height:${b.p.h}px;transform:scale(${b.k})">${b.p.html}</div></div>`,
    )
    .join('');
  await draw(wrap(body, PAGE, PAGE), PAGE, PAGE, join(work, `page${n}.png`), true);
}
const sheet = screens
  .map(
    (s, i) =>
      `<div class="item" style="left:${(i % GRID[0]) * CELL[0]}px;top:${Math.floor(i / GRID[0]) * CELL[1]}px;width:${CELL[0]}px;height:${CELL[1]}px;background:#050505"><div class="in" style="width:${CELL[0]}px;height:${CELL[1]}px;color:#cfe8ea">${s.html}</div></div>`,
  )
  .join('');
await draw(
  wrap(
    `<div style="position:absolute;inset:0;background:#050505"></div>${sheet}`,
    CELL[0] * GRID[0],
    CELL[1] * GRID[1],
  ),
  CELL[0] * GRID[0],
  CELL[1] * GRID[1],
  join(work, 'screens.png'),
  false,
);
await browser.close();

writeFileSync(
  join(here, 'regions.json'),
  JSON.stringify(
    {
      pictures: Object.fromEntries(
        boxes
          .map((b) => [b.p.id, [b.page, b.x, b.y, b.w, b.h, b.p.w / 1000, b.p.h / 1000]])
          .sort((a, b) => (a[0] < b[0] ? -1 : 1)),
      ),
      screens: Object.fromEntries(screens.map((s, i) => [s.id, i])),
    },
    null,
    0,
  ).replaceAll('],', '],\n'),
);
console.log(`${pictures.length} pictures on ${pages.length} page(s), ${screens.length} screens`);

if (process.argv.includes('--pack')) {
  mkdirSync(out, { recursive: true });
  execFileSync(
    process.env.ART_PYTHON ?? '/home/user/art-env/venv/bin/python',
    [join(here, 'pack.py'), work, out, String(pages.length)],
    { stdio: 'inherit' },
  );
}
