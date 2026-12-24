// Papers, photographs, children's drawings, whiteboards and stickers: other people's lives.
import {
  area,
  crew,
  family,
  full,
  line,
  profile,
  ridge,
  rng,
  shipName,
  svg,
  times,
} from './lib.mjs';

const items = [];
const add = (id, w, h, html, ppm = 900) => items.push({ id, w, h, ppm, html });
const last = (i) => family[(i * 7 + 11) % family.length];
const by = (id) =>
  crew
    .find((c) => c.id === id)
    ?.name.split(' ')
    .at(-1) ?? last(id.length);

// ---- Papers: A4, drawn at 210 x 297.
const page = (i, body, bg = '#f4f1e6') =>
  add(
    `paper:${i}`,
    210,
    297,
    full(`background:${bg};color:#23272a;padding:16px 16px;font-size:8px;line-height:12px`, body),
    700,
  );
const head = (t, sub = '') =>
  `<div class="c" style="font-weight:700;font-size:17px;line-height:19px">${t}</div><div class="m" style="font-size:6.500px;color:#6a6f70;border-bottom:1.200px solid #23272a;padding-bottom:4px;margin-bottom:7px">${sub || `CNS ${shipName.toUpperCase()} · INTERNAL`}</div>`;
const para = (g, n, w = 100) =>
  times(
    n,
    (k) =>
      `<div style="height:3.200px;margin:4.600px 0;background:#8d8f8c;opacity:.75;width:${k === n - 1 ? g.range(30, 65) : g.range(w - 14, w)}%"></div>`,
  );
const hand = (t, size = 17, c = '#2f4f8a', r = -2) =>
  `<div class="hand" style="font-size:${size}px;line-height:${size * 1.08}px;color:${c};transform:rotate(${r}deg)">${t}</div>`;
const table = (rows, cols) =>
  `<table style="width:100%;border-collapse:collapse;font-size:7.500px;line-height:10px">${rows.map((r, i) => `<tr>${r.map((c) => `<td style="border:.700px solid #8d8f8c;padding:2px 3px;font-weight:${i ? 400 : 700};${i ? '' : 'background:#e0dcca'}">${c}</td>`).join('')}</tr>`).join('')}</table>${cols ?? ''}`;
const g0 = rng(200);
page(
  1,
  `${head('WATCH BILL', 'WEEK 31 · POSTED BY THE SHIP’S OFFICE')}${table([['Watch', 'Bridge', 'Engineering', 'Weapons'], ...['0000', '0400', '0800', '1200', '1600', '2000'].map((t, i) => [t, last(i), last(i + 9), last(i + 21)])])}<div style="margin-top:9px">Swaps must be signed by both of you <b>and</b> your chief.</div><div style="margin-top:12px">${hand('Swapped 0400 with Kit, he owes me', 15)}</div>`,
);
page(
  2,
  `${head('MENU', 'GALLEY · THIS WEEK, SUPPLIES PERMITTING')}<div style="font-size:9px;line-height:15.500px"><b>Mon</b> Stew, real carrots<br><b>Tue</b> Noodles, chilli oil<br><b>Wed</b> Curry and flatbread<br><b>Thu</b> Fish (it is mostly fish)<br><b>Fri</b> Pasta, last of the basil<br><b>Sat</b> Pancakes, all day<br><b>Sun</b> Roast, if the oven behaves</div><div style="margin-top:14px">${hand('Compliments to the cook.<br>Complaints to the bin.', 18, '#a8332a', -3)}</div>`,
  '#fbf6e2',
);
page(
  3,
  `${head('MAINTENANCE LOG', 'COOLANT PUMP 2')}${table([
    ['Date', 'Work', 'By'],
    ['04', 'Seal replaced', last(3)],
    ['11', 'Bearing noise. Greased', last(5)],
    ['19', 'Noise is back', last(5)],
    ['23', 'Greased again. Prayed', last(5)],
    ['30', 'Seal replaced (again)', last(8)],
  ])}<div style="margin-top:12px">${hand('Order the RIGHT seal!', 19, '#a8332a')}</div>`,
);
page(
  4,
  `${head('ROUND ROBIN', 'MESS DECK FOOTBALL TABLE')}${table([
    ['', 'P', 'W', 'Pts'],
    ['Galley', '9', '7', '21'],
    ['Gunners', '9', '6', '18'],
    ['Marines', '9', '5', '15'],
    ['Stokers', '9', '3', '9'],
    ['Bridge', '9', '1', '3'],
    ['Chiefs', '2', '0', 'sulking'],
  ])}<div style="margin-top:10px">${hand('Bridge can’t use their feet', 16)}</div>`,
);
page(
  5,
  `<div style="padding:6px 4px">${hand('Dear Tomasz,', 19, '#2b2f38', -1)}<div style="margin-top:8px">${hand('Your sister has painted the kitchen yellow. We are all trying to be brave about it.<br><br>The dog still sleeps by the door at the hour you used to come home.<br><br>Wear the scarf. I know it is warm there. Wear it anyway.<br><br>Mama', 15.5, '#2b2f38', -1)}</div></div>`,
  '#f3ead6',
);
page(
  6,
  `${head('REQUEST FORM 7-B', 'IN TRIPLICATE')}${table([
    ['Item', 'Qty', 'Reason'],
    ['Pillow', '1', 'Mine has died'],
    ['Pillow', '1', 'Funeral for above'],
    ['Lamp, reading', '2', 'Dark in here'],
  ])}<div style="margin-top:12px;display:flex;gap:8px"><div style="border:2px solid #a8332a;color:#a8332a;font-weight:700;font-size:15px;padding:4px 8px;transform:rotate(-8deg)" class="c">DENIED</div>${hand('one pillow ok<br>— P.R.', 14)}</div>`,
);
page(
  7,
  `${head('STARTING UP THE JUMP DRIVE', 'CARD 1 OF 4 · DO NOT WORK FROM MEMORY')}<div style="font-size:8.700px;line-height:16px">${['Everyone out of the ring', 'Say it again, louder', 'Coils to standby', 'Bus A closed, bus B closed', 'Phase error under 0.02', 'Bridge informed', 'Hold the rail'].map((t, i) => `<div><span style="display:inline-block;width:9px;height:9px;border:1.200px solid #23272a;margin-right:6px;${i < 4 ? 'background:#23272a' : ''}"></span>${i + 1}. ${t}</div>`).join('')}</div>`,
);
page(
  8,
  `${head('CENSORED', 'SIGNALS · READ AND RETURN')}${times(9, (k) => `<div style="display:flex;gap:4px;margin:5px 0">${times(5, () => `<span style="height:6px;flex:${g0.range(0.5, 2)};background:${g0() < 0.42 ? '#17191a' : '#a5a7a3'}"></span>`)}</div>${k === 4 ? '<div style="height:5px"></div>' : ''}`)}`,
);
page(
  9,
  `${head('BIRTHDAYS', 'THIS MONTH')}<div style="font-size:10px;line-height:18px">4 · ${last(12)}<br>9 · ${last(14)}<br>17 · ${by('kowalski')} (twenty!)<br>22 · ${last(17)}<br>28 · the ship</div><div style="margin-top:10px">${hand('cake fund: tin on the shelf', 16, '#a8332a')}</div>`,
  '#eaf0e2',
);
page(
  10,
  `${head('PATROL ORDERS', 'EXTRACT · FORT MARROW')}${para(g0, 6)}<div style="height:7px"></div>${para(g0, 5)}<div style="height:7px"></div>${para(g0, 7)}<div style="margin-top:9px;font-size:13px;font-family:Playfair">A. Hale</div><div style="font-size:7px">Commodore</div>`,
);
page(
  11,
  `${head('LOST', '')}<div style="font-size:12px;line-height:17px">One sock, grey, sentimental value.</div><div style="margin-top:14px" class="c"><div style="font-weight:700;font-size:17px;border-top:1.200px solid #23272a;padding-top:7px">FOUND</div></div><div style="font-size:12px;line-height:17px;margin-top:4px">Eleven socks, grey.<br>See the laundry.</div>`,
  '#f6e9b4',
);
page(
  12,
  `${head('GUITAR LESSONS', '')}<div style="font-size:11px;line-height:17px">Three chords guaranteed.<br>Rec room, after supper.<br>Bring your own patience.</div>${svg(210, 120, `<g transform="translate(60 0)">${times(6, (i) => `<path d="M${i * 16} 0v90" stroke="#23272a" stroke-width="1.300"/>`)}${times(5, (i) => `<path d="M0 ${i * 22}h80" stroke="#23272a" stroke-width="${i ? 1.3 : 4}"/>`)}<circle cx="16" cy="33" r="6" fill="#a8332a"/><circle cx="32" cy="33" r="6" fill="#a8332a"/><circle cx="48" cy="11" r="6" fill="#a8332a"/></g>`).replace('position:absolute;left:0;top:0', 'display:block;margin-top:14px')}`,
);
page(
  13,
  `${head('INVENTORY: STORES', `CHECKED BY ${by('reyes').toUpperCase()}`)}${table([
    ['Item', 'Says', 'Is'],
    ['Filters', '24', '24'],
    ['Gloves', '60', '58'],
    ['Coffee', '40', '31'],
    ['Tape', '100', '12'],
    ['Blankets', '12', '15?'],
  ])}<div style="margin-top:12px">${hand('How do we have MORE blankets', 15)}</div>`,
);
page(
  14,
  `<div style="padding:4px">${svg(178, 250, `<g stroke="#2b2f38" fill="none" stroke-width="1.100"><circle cx="89" cy="86" r="62"/><circle cx="89" cy="86" r="40"/><circle cx="89" cy="86" r="9"/>${times(8, (i) => `<path d="M89 86L${89 + 62 * Math.cos(i * 0.785)} ${86 + 62 * Math.sin(i * 0.785)}"/>`)}<path d="M20 175h140M20 175v40h140v-40"/><path d="M151 86h22M173 80v12"/></g><g font-family="Caveat" font-size="14" fill="#2f4f8a"><text x="104" y="22">too thick!</text><text x="28" y="200">cut here, not here</text><text x="20" y="238">ask Holm before Ost sees</text></g>`)}</div>`,
  '#eef1ee',
);
page(
  15,
  `${head('CASUALTY DRILL', 'WHAT WENT WELL / WHAT DID NOT')}<div style="font-size:9px;line-height:14px"><b>Well</b><br>Stretcher in 2 min 40 s<br>Nobody was hurt<br><br><b>Not</b><br>Stretcher met ladder<br>The casualty got bored and left<br>Wrong Sato</div>`,
);
page(
  16,
  `${head('CROSSWORD', 'No. 212')}<div style="display:grid;grid-template-columns:repeat(9,18px);gap:.8px;background:#23272a;border:1px solid #23272a;width:171px">${times(99, (i) => `<div style="height:18px;background:${(i * 7 + Math.floor(i / 9) * 3) % 5 === 0 ? '#23272a' : '#fbf9f0'};font-family:Caveat;font-size:15px;text-align:center;color:#2f4f8a;line-height:17px">${(i * 7 + Math.floor(i / 9) * 3) % 5 && i < 52 ? 'ETAOINSHRDLUCM'[(i * 5) % 14] : ''}</div>`)}</div>`,
);
for (let i = 17; i <= 24; i++) {
  const g = rng(300 + i);
  const t = [
    'SIGNAL TRAFFIC',
    'REPAIR ORDER',
    'STANDING ORDERS',
    'MEDICAL RETURNS',
    'FUEL STATE',
    'PAY QUERY',
    'CARGO MANIFEST',
    'TRAINING RECORD',
  ][i - 17];
  page(
    i,
    `${head(t, `REF ${g.int(9000) + 1000}/${g.int(90) + 10}`)}${para(g, 4)}<div style="height:6px"></div>${i % 2 ? table([['No.', 'Entry', 'Init.'], ...Array.from({ length: 5 }, (_, k) => [k + 1, `<span style="display:block;height:3px;width:${g.range(30, 90)}%;background:#8d8f8c"></span>`, last(i + k).slice(0, 2)])]) : para(g, 9)}<div style="height:6px"></div>${para(g, 5)}${g() < 0.5 ? `<div style="margin-top:8px">${hand(g.pick(['checked', 'see me', 'done 14/3', 'no!!', 'ok — D.']), 19, g.pick(['#a8332a', '#2f4f8a']))}</div>` : ''}`,
  );
}

// ---- Photographs. Prints with white borders, a little faded. People are shapes in the light.
const person = (x, y, k, body, skin, hair, extra = '') =>
  `<g transform="translate(${x} ${y}) scale(${k})">${extra}<path d="M-15 60q-3 -44 5 -52q10 -6 20 0q8 8 5 52z" fill="${body}"/><path d="M-3.500 2h7v9h-7z" fill="${skin}"/><ellipse cy="-6" rx="8" ry="10" fill="${skin}"/><path d="M-9 -5q-2 -14 9 -14t9 14q-3 -7 -9 -7.500t-9 7.500z" fill="${hair}"/></g>`;
const photo = (i, body, note = '', land = true) => {
  const [w, h] = land ? [150, 110] : [110, 150];
  const [iw, ih] = land ? [138, 90] : [98, 128];
  add(
    `photo:${i}`,
    w,
    h,
    full(
      'background:#f6f2e8;border-radius:1px',
      `<div style="position:absolute;left:6px;top:6px;width:${iw}px;height:${ih}px;overflow:hidden;background:#889">${svg(iw, ih, `<defs><filter id="pb${i}"><feGaussianBlur stdDeviation=".55"/></filter><radialGradient id="pv${i}"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#2a1a10" stop-opacity=".38"/></radialGradient></defs><g filter="url(#pb${i})">${body}</g><rect width="${iw}" height="${ih}" fill="url(#pv${i})"/><rect width="${iw}" height="${ih}" fill="#e0a860" opacity=".09"/>`)}</div>${note ? `<div class="hand" style="position:absolute;left:8px;bottom:${land ? 0 : 1}px;font-size:12.500px;line-height:14px;color:#3a3f4a">${note}</div>` : ''}`,
    ),
    1100,
  );
};
const sky = (id, a, b, w = 138, h = 90) =>
  `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs><rect width="${w}" height="${h}" fill="url(#${id})"/>`;
const r1 = rng(401);
photo(
  1,
  `${sky('k1', '#8fb6d0', '#f0dcb8')}${area(ridge(r1, 140, 52, 7, 6), 90, '#7a8a6a')}${area(ridge(r1, 140, 64, 4, 6), 90, '#a89a5a')}${person(52, 46, 0.72, '#a8473a', '#c99a78', '#3a2418')}${person(70, 43, 0.78, '#3f5a72', '#b5856a', '#2a1a14')}${person(86, 54, 0.52, '#e0b04a', '#c99a78', '#5a3a20')}`,
  'the farm, last summer',
);
photo(
  2,
  `${sky('k2', '#3a4a72', '#e88a5a')}<circle cx="96" cy="50" r="12" fill="#ffe0a0"/><rect y="56" width="138" height="34" fill="#3f5f7a"/>${times(9, (i) => `<path d="M${80 + r1.range(-12, 12)} ${60 + i * 3.4}h${r1.range(8, 30)}" stroke="#ffd79a" stroke-width="1.300" opacity=".7"/>`)}<path d="M0 90V74q40 -9 80 6l58 10z" fill="#2a2a34"/>${person(38, 48, 0.62, '#1f2430', '#241c1c', '#14100f')}`,
);
photo(
  3,
  `${sky('k3', '#d9d2c0', '#b9a98a', 98, 128)}<rect y="92" width="98" height="36" fill="#7a5a40"/>${person(49, 52, 1.35, '#5a6f5a', '#a8765a', '#d9d6cf', '')}<circle cx="45" cy="44" r="1.200" fill="#2a1a14"/><circle cx="53" cy="44" r="1.200" fill="#2a1a14"/><path d="M45 50q4 3 8 0" stroke="#6a3a2a" stroke-width="1.200" fill="none"/>`,
  'Nana',
  false,
);
photo(
  4,
  `${sky('k4', '#c9d9d0', '#e6e0c4')}<path d="M0 58h138v32H0z" fill="#8aa060"/><g transform="translate(66 60)"><ellipse rx="22" ry="11" cy="4" fill="#b8854a"/><circle cx="-21" cy="-7" r="9" fill="#b8854a"/><path d="M-28 -13l-3 12 7 -4zM-15 -14l5 10 -7 -3z" fill="#7a4f2a"/><path d="M-13 12v13M-6 13v13M10 13v13M16 11v14" stroke="#b8854a" stroke-width="4.500"/><path d="M21 0q13 -8 11 -17" stroke="#b8854a" stroke-width="4" fill="none"/><circle cx="-24" cy="-8" r="1.200" fill="#1a1210"/><circle cx="-29" cy="-4.500" r="1.700" fill="#1a1210"/></g>`,
  'BISCUIT (good boy)',
);
photo(
  5,
  `<rect width="138" height="90" fill="#5a6468"/><path d="M0 62h138v28H0z" fill="#3f474a"/>${times(5, (i) => `<path d="M${i * 32} 0l14 62" stroke="#79868a" stroke-width="4"/>`)}${[0, 1, 2, 3, 4, 5].map((i) => person(18 + i * 20, 42 + (i % 2) * 5, 0.74, ['#3f5a4a', '#3f5a4a', '#4a5a6a'][i % 3], ['#c99a78', '#7a4f38', '#a8765a'][(i * 2) % 3], ['#1a1210', '#5a3a20', '#a8a090'][i % 3])).join('')}`,
  'Stokers’ mess, day 100',
);
photo(
  6,
  `${sky('k6', '#2a3348', '#5a5f72')}${times(40, () => `<circle cx="${r1.range(0, 138)}" cy="${r1.range(0, 60)}" r=".600" fill="#fff"/>`)}<path d="M0 90V60h14V36h16v24h10V24h18v36h12V44h20v20h16V30h14v34h18v26z" fill="#171c28"/>${times(34, () => `<rect x="${r1.range(2, 134)}" y="${r1.range(44, 84)}" width="1.800" height="2.200" fill="#ffd98a"/>`)}`,
  'home, from the ferry',
);
photo(
  7,
  `${sky('k7', '#bcd0d8', '#e9e6da', 98, 128)}<path d="M0 128V70l28 -34 22 26 20 -18 28 34v50z" fill="#8fa0a8"/><path d="M28 36l10 14 -8 3 -9 -4zM70 44l9 11 -8 1 -7 -3z" fill="#fff"/><path d="M0 128V96q50 -14 98 6v26z" fill="#4a6a4a"/>${person(50, 74, 0.7, '#c9502e', '#c99a78', '#2a1a14')}`,
  'got to the top!',
  false,
);
photo(
  8,
  `<rect width="138" height="90" fill="#d9c9a8"/><rect x="74" y="8" width="44" height="34" fill="#bfe0ea"/><path d="M96 8v34M74 25h44" stroke="#f6f0e0" stroke-width="3"/><rect y="66" width="138" height="24" fill="#8a5f3f"/><path d="M38 66q-2 -26 12 -26h8q14 0 12 26z" fill="#e9e6df"/><circle cx="54" cy="30" r="9" fill="#b5856a"/><path d="M44 30q0 -13 10 -13t10 13q-4 -7 -10 -7t-10 7z" fill="#17100e"/><ellipse cx="59" cy="50" rx="8" ry="5.500" fill="#f4e6d0"/><circle cx="66" cy="47.500" r="4" fill="#d9a88a"/>`,
  'Mei, 3 days old',
);
photo(
  9,
  `${sky('k9', '#7fa8c4', '#cfe0dc')}<path d="M0 56h138v34H0z" fill="#d9c79a"/><path d="M0 50h138v9H0z" fill="#4a8a9a"/><path d="M92 56l22 -32 22 32z" fill="#d2603a"/><path d="M114 24v34" stroke="#6a4a34" stroke-width="2"/>${person(44, 52, 0.62, '#2f7f86', '#8a5a40', '#17100e')}${person(60, 54, 0.58, '#e0a23a', '#c99a78', '#a8763a')}`,
  'Havenmere!!',
);
photo(
  10,
  `<rect width="138" height="90" fill="#23262a"/><circle cx="69" cy="42" r="70" fill="#8a4a2a" opacity=".45"/><path d="M0 72h138v18H0z" fill="#3a2a20"/>${times(5, (i) => `<rect x="${58 + i * 5}" y="${48 - (i % 2) * 2}" width="2" height="9" fill="#f4efe0"/><circle cx="${59 + i * 5}" cy="${46 - (i % 2) * 2}" r="1.700" fill="#ffd27a"/>`)}<path d="M50 57h38v15H50z" fill="#f0d9c0"/><path d="M50 61q4 4 7.600 0t7.600 0 7.600 0 7.600 0 7.600 0" stroke="#d2603a" stroke-width="2.500" fill="none"/>${person(26, 40, 0.75, '#4a5a72', '#a8765a', '#2a1a14')}${person(112, 40, 0.75, '#6a3f4a', '#c99a78', '#6a4a2a')}`,
  'thirty!',
);
photo(
  11,
  `<rect width="98" height="128" fill="#2a3a4a"/><path d="M0 96h98v32H0z" fill="#1c262e"/>${person(49, 60, 1.25, '#22303f', '#8a5a40', '#17100e', '')}<path d="M36 46q13 -9 26 0l-2 -9q-11 -7 -22 0z" fill="#1a2430"/><path d="M40 78h18" stroke="#d9b45a" stroke-width="2"/><circle cx="42" cy="84" r="1.500" fill="#d9b45a"/>`,
  'passing out day',
  false,
);
photo(
  12,
  `${sky('k12', '#f0c9a0', '#e9a07a')}<path d="M0 60h138v30H0z" fill="#a8604a"/><path d="M20 60q18 -40 40 0z" fill="#8a4a3a"/><path d="M74 60v-26h26v26z" fill="#c9b090"/><path d="M70 36l17 -14 17 14z" fill="#6a3a34"/>${person(118, 46, 0.55, '#e6e0d0', '#8a5a40', '#17100e')}`,
  'Tamsin, block 9',
);
photo(
  13,
  `${sky('k13', '#9fb6a0', '#e0dcb8')}${times(14, (i) => `<path d="M${i * 11 - 4} 90V${r1.range(18, 40)}" stroke="#5a4a34" stroke-width="${r1.range(2, 5)}"/>`)}${times(40, () => `<circle cx="${r1.range(0, 138)}" cy="${r1.range(0, 40)}" r="${r1.range(4, 9)}" fill="${r1.pick(['#7a9a5a', '#5f8a4f', '#94a85a', '#c9a04a'])}" opacity=".8"/>`)}<path d="M56 90q8 -30 12 -40l5 0q4 14 14 40z" fill="#cdb98a"/>`,
);
photo(
  14,
  `<rect width="138" height="90" fill="#6a7478"/>${profile('#d0d5d4', 8, 26, 1.22)}<path d="M0 70h138v20H0z" fill="#4a5256"/>${times(6, (i) => `<circle cx="${14 + i * 22}" cy="66" r="1.800" fill="#ffe0a0"/>`)}`,
  `${shipName}, refit, year 22`,
);
photo(
  15,
  `${sky('k15', '#d9d0e0', '#f0e0d0', 98, 128)}<path d="M0 84h98v44H0z" fill="#b9c4a0"/>${person(38, 60, 1.05, '#2a2f38', '#b5856a', '#2a1a14')}${person(62, 60, 1.02, '#f6f2ea', '#8a5a40', '#17100e')}<circle cx="56" cy="80" r="4.500" fill="#e07a8a"/><circle cx="51" cy="83" r="3.500" fill="#f0b0a0"/>`,
  'the day',
  false,
);
photo(
  16,
  `<rect width="138" height="90" fill="#33403c"/><path d="M14 74l22 -52 22 52zM52 74l18 -44 18 44zM84 74l20 -48 20 48z" fill="#4a6a4a"/><path d="M0 72h138v18H0z" fill="#e9eef0"/>${times(50, () => `<circle cx="${r1.range(0, 138)}" cy="${r1.range(0, 90)}" r="${r1.range(0.5, 1.4)}" fill="#fff"/>`)}${person(68, 52, 0.62, '#c9502e', '#c99a78', '#5a3a20')}`,
  'snow!! actual snow',
);

// ---- Children's drawings.
const crayon = (d, c, w = 5) =>
  `<path d="${d}" stroke="${c}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#cr)"/>`;
const kid = (i, body, note) =>
  add(
    `drawing:${i}`,
    280,
    200,
    full(
      'background:#f7f4ea',
      `${svg(280, 200, `<defs><filter id="cr"><feTurbulence type="fractalNoise" baseFrequency=".5" numOctaves="2" seed="${i}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5"/></filter></defs>${body}`)}<div style="position:absolute;left:14px;bottom:8px;font-family:Marker;font-size:19px;color:#4a4f9a">${note}</div>`,
    ),
    620,
  );
kid(
  1,
  `${crayon('M40 110l30 -26h110l34 26 -34 24H70z', '#5a6f8a', 7)}${crayon('M214 100l26 -8M214 110l32 0M214 120l26 8', '#e0702a', 7)}${crayon('M90 110a8 8 0 1 0 .1 0M126 110a8 8 0 1 0 .1 0M160 110a8 8 0 1 0 .1 0', '#3a8ac0')}${crayon('M30 40l4 8 8 1 -6 6 2 8 -8 -4 -8 4 2 -8 -6 -6 8 -1z', '#e6b52a')}${crayon('M240 40l4 8 8 1 -6 6 2 8 -8 -4 -8 4 2 -8 -6 -6 8 -1z', '#e6b52a')}${crayon('M20 24q8 0 8 8M120 26q8 0 8 8', '#e6b52a')}`,
  'MUMMYS SHIP',
);
kid(
  2,
  `${crayon('M0 158q70 -12 140 0t140 0', '#4a9a4a', 9)}${crayon('M34 150v-48l34 -28 34 28v48z', '#c94a3a', 7)}${crayon('M60 150v-24h16v24', '#8a5a30')}${crayon('M150 150v-34M150 116l-14 18M150 116l14 18M150 96a10 10 0 1 0 .1 0', '#3a5ab0')}${crayon('M190 150v-24M190 126l-10 12M190 126l10 12M190 110a8 8 0 1 0 .1 0', '#d04a8a')}${crayon('M236 40a18 18 0 1 0 .1 0M236 24v-12M260 44h14M212 44h-14M253 60l10 10M219 60l-10 10', '#e6b52a', 6)}`,
  'COME HOME SOON',
);
kid(
  3,
  `${crayon('M60 120q0 -40 40 -40h60q40 0 40 40v20H60z', '#c08a4a', 9)}${crayon('M200 90q24 -30 30 -6t-24 24', '#c08a4a', 8)}${crayon('M80 140v24M100 140v24M160 140v24M180 140v24', '#c08a4a', 9)}${crayon('M210 82l1 1M224 80l1 1', '#222', 6)}${crayon('M58 110q-24 -8 -26 -30', '#c08a4a', 7)}`,
  'biscuit',
);

// ---- Whiteboards.
const board = (id, body, w = 1200, h = 800) =>
  add(id, w, h, full('background:#f4f5f2', svg(w, h, body)), 560);
const pen = (x, y, t, s = 44, c = '#23406a', r = 0) =>
  `<text x="${x}" y="${y}" font-family="Caveat" font-weight="600" font-size="${s}" fill="${c}" transform="rotate(${r} ${x} ${y})">${t}</text>`;
const g2 = rng(520);
board(
  'board:1',
  `${pen(50, 80, 'THIS WEEK', 70, '#23406a')}<path d="M50 96q160 12 330 -4" stroke="#23406a" stroke-width="5" fill="none"/>${['Pump 2 seal: ORDERED (honest)', 'Forward stairs light', 'Freezer door: do not slam', 'Find out who has the 19 mm', 'Teach the kid to solder'].map((t, i) => `<rect x="54" y="${142 + i * 78}" width="32" height="32" fill="none" stroke="#2a2d30" stroke-width="4"/>${i < 2 ? `<path d="M58 ${158 + i * 78}l12 14 22 -34" stroke="#2f8a4a" stroke-width="7" fill="none"/>` : ''}${pen(110, 172 + i * 78, t, 50, '#2a2d30')}`).join('')}${pen(640, 640, 'days since someone said', 44, '#a8332a', -2)}${pen(640, 700, '“it was like that when I found it”', 44, '#a8332a', -2)}${pen(1110, 760, '0', 110, '#a8332a')}<g stroke="#a8332a" stroke-width="5" fill="none"><circle cx="930" cy="300" r="130"/><circle cx="930" cy="300" r="60"/><path d="M930 170v-60M930 430v70M800 300h-70M1060 300h70"/></g>${pen(1020, 180, 'coil 7?', 44, '#a8332a')}`,
);
board(
  'board:2',
  `${pen(50, 78, 'BOARDING PLAN', 66, '#a8332a')}<g stroke="#23406a" stroke-width="6" fill="none"><path d="M120 420l90 -110h560l110 110 -110 110H210z"/><path d="M330 310v220M520 310v220M690 310v220"/><path d="M330 400h190M520 450h170"/></g><g stroke="#a8332a" stroke-width="7" fill="none"><path d="M270 660q0 -90 0 -120"/><path d="M252 566l18 -28 18 28"/><path d="M270 520q10 -100 150 -100h180"/><path d="M584 402l26 18 -26 18"/></g>${pen(180, 710, 'cutter docks HERE', 44, '#a8332a')}${pen(350, 370, 'crew', 40)}${pen(560, 390, 'cargo', 40)}${pen(720, 430, 'engine', 38)}${pen(880, 180, '1. Knock', 48, '#2a2d30')}${pen(880, 240, '2. Be polite', 48, '#2a2d30')}${pen(880, 300, '3. Count hands', 48, '#2a2d30')}${pen(880, 360, '4. Nobody runs', 48, '#2a2d30')}`,
);
board(
  'board:3',
  `${pen(50, 78, 'HEADINGS', 66, '#23406a')}<g stroke="#8d979b" stroke-width="2">${times(12, (i) => `<path d="M80 ${140 + i * 50}h1040"/>`)}${times(21, (i) => `<path d="M${80 + i * 52} 140v550"/>`)}</g>${line(
    ridge(g2, 1040, 420, 110, 26).map(([x, y]) => [x + 80, y]),
    '#a8332a',
    7,
  )}${line(
    ridge(g2, 1040, 470, 60, 26).map(([x, y]) => [x + 80, y]),
    '#2f8a4a',
    7,
    'stroke-dasharray="20 12"',
  )}${pen(780, 220, 'drift 0.3°!', 50, '#a8332a', -5)}${pen(140, 660, 'check the gyro, then check who checked it', 42, '#2a2d30')}`,
);

board(
  'board:menu',
  `${pen(600, 110, 'TODAY', 96, '#a8332a').replace('<text', '<text text-anchor="middle"')}<path d="M380 132q220 14 440 -4" stroke="#a8332a" stroke-width="6" fill="none"/>${[
    ['Stew (real carrots)', '★★★★'],
    ['Curry & flatbread', '★★★'],
    ['Pasta', '★★'],
    ['“Fish”', '☠'],
  ]
    .map(
      ([a, b], i) =>
        `${pen(90, 240 + i * 100, a, 76, '#23406a')}${pen(860, 240 + i * 100, b, 62, '#d2902a')}`,
    )
    .join(
      '',
    )}${pen(90, 690, 'Pudding if you ask nicely', 58, '#2f8a4a', -2)}${pen(90, 760, 'Seconds after 1300', 46, '#2a2d30')}`,
);

// ---- Stickers.
const stick = (i, w, h, html) => add(`sticker:${i}`, w, h, html, 1100);
const round = (bg, fg, t, s = 24) =>
  full(
    `background:${bg};color:${fg};border-radius:50%;display:flex;align-items:center;justify-content:center;text-align:center;font-family:Alfa Slab;font-size:${s}px;line-height:${s * 1.05}px;border:4px solid ${fg}`,
    t,
  );
stick(1, 90, 90, round('#c9502e', '#f4efe0', 'DOCK<br>9', 23));
stick(2, 90, 90, round('#23406a', '#f2b84a', 'I ♥<br>FUEL', 21));
stick(
  3,
  110,
  50,
  full(
    'background:#f2b84a;border-radius:6px;display:flex;align-items:center;justify-content:center;font-family:Marker;font-size:21px;color:#23272a',
    'NOT A TOY',
  ),
);
stick(4, 90, 90, round('#2f7d55', '#f4efe0', 'EAT<br>YOUR<br>GREENS', 14));
stick(
  5,
  120,
  60,
  full(
    'background:#23272a;border-radius:6px;color:#f4efe0;display:flex;align-items:center;justify-content:center;font-family:Bebas;font-size:22px;letter-spacing:1px;white-space:nowrap',
    'DEAD RECKONING',
  ),
);
stick(6, 90, 90, round('#8a3a6a', '#f6e0ea', 'NIGHT<br>WATCH', 16));
stick(
  7,
  100,
  100,
  svg(
    100,
    100,
    '<path d="M50 6l13 27 30 4 -22 21 5 30 -26 -14 -26 14 5 -30L7 37l30 -4z" fill="#f2b84a" stroke="#23272a" stroke-width="4"/><circle cx="41" cy="48" r="4" fill="#23272a"/><circle cx="59" cy="48" r="4" fill="#23272a"/><path d="M39 58q11 11 22 0" stroke="#23272a" stroke-width="4" fill="none"/>',
  ),
);
stick(
  8,
  120,
  50,
  full(
    'background:#f4efe0;border-radius:4px;display:flex;align-items:center;justify-content:center;color:#a8332a;font-weight:700;font-size:24px;border:3px solid #a8332a',
    '<span class="c">MARROW LINES</span>',
  ),
);
stick(9, 90, 90, round('#f4efe0', '#23406a', 'OLD<br>&<br>SLOW', 17));
stick(
  10,
  130,
  52,
  full(
    'background:#2f8a94;border-radius:26px;display:flex;align-items:center;justify-content:center;color:#f4efe0;font-family:Playfair;font-size:23px',
    'Havenmere',
  ),
);
stick(
  11,
  90,
  90,
  svg(
    90,
    90,
    '<circle cx="45" cy="45" r="43" fill="#e6563c"/><path d="M20 58q0 -30 25 -30t25 30z" fill="#f4efe0"/><circle cx="36" cy="46" r="3.500" fill="#23272a"/><circle cx="54" cy="46" r="3.500" fill="#23272a"/><path d="M45 28v-12" stroke="#f4efe0" stroke-width="4"/><circle cx="45" cy="14" r="4" fill="#f2b84a"/>',
  ),
);
stick(
  12,
  110,
  60,
  full(
    'background:#d9cfae;border-radius:4px;display:flex;align-items:center;justify-content:center;font-family:Marker;font-size:16px;line-height:18px;color:#23272a;text-align:center',
    'ASK ME ABOUT<br>MY KNEES',
  ),
);
stick(13, 90, 90, round('#23272a', '#8fd4c4', 'SHHH', 21));
stick(
  14,
  120,
  50,
  full(
    'background:#a8332a;border-radius:4px;display:flex;align-items:center;justify-content:center;color:#f4efe0;font-family:Bebas;font-size:29px',
    'THIS SIDE UP',
  ),
);
stick(15, 90, 90, round('#e0a23a', '#5a2f1a', 'TEA<br>FIRST', 20));
stick(
  16,
  120,
  60,
  full(
    'background:#f4efe0;border-radius:4px;display:flex;align-items:center;justify-content:center;font-family:Caveat;font-weight:700;font-size:20px;white-space:nowrap;color:#2f4f8a',
    'property of nobody',
  ),
);
export default items;
