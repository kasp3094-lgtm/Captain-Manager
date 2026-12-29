// Typed forms and notices, photographs, the odd child's drawing, and the boards the crew write on
// in grease pencil: the paper a warship runs on, and what little of their own people keep.
import {
  INK,
  PAPER,
  area,
  crew,
  family,
  full,
  letters,
  line,
  painted,
  ridge,
  rng,
  shipName,
  svg,
  times,
  worn,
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
const page = (i, body, bg = PAPER.white) =>
  add(
    `paper:${i}`,
    210,
    297,
    full(
      `background:${bg};color:#23272a;padding:15px 15px;font-size:8px;line-height:12px;font-family:Type`,
      body,
    ) + worn(210, 297, i, 0.8),
    700,
  );
const head = (t, sub = '') =>
  `<div class="st" style="font-size:${t.length > 20 ? 12.5 : 16}px;line-height:19px">${t}</div><div class="m" style="font-size:6.500px;color:#6a6f70;border-bottom:1.200px solid #23272a;padding-bottom:4px;margin-bottom:7px">${sub || `RNS ${shipName.toUpperCase()} · FOR OFFICIAL USE`}</div>`;
const para = (g, n, w = 100) =>
  times(
    n,
    (k) =>
      `<div style="height:3.200px;margin:4.600px 0;background:#8d8f8c;opacity:.75;width:${k === n - 1 ? g.range(30, 65) : g.range(w - 14, w)}%"></div>`,
  );
const hand = (t, size = 17, c = '#2c4270', r = -2) =>
  `<div class="hand" style="font-size:${size}px;line-height:${size * 1.08}px;color:${c};transform:rotate(${r}deg)">${t}</div>`;
const table = (rows, cols) =>
  `<table style="width:100%;border-collapse:collapse;font-size:7.500px;line-height:10px">${rows.map((r, i) => `<tr>${r.map((c) => `<td style="border:.700px solid #8d8f8c;padding:2px 3px;font-weight:${i ? 400 : 700};${i ? '' : 'background:#bcb9aa'}">${c}</td>`).join('')}</tr>`).join('')}</table>${cols ?? ''}`;
const g0 = rng(200);
page(
  1,
  `${head('WATCH BILL', 'WEEK 31 · POSTED BY THE SHIP’S OFFICE')}${table([['Watch', 'Bridge', 'Engineering', 'Weapons'], ...['0000', '0400', '0800', '1200', '1600', '2000'].map((t, i) => [t, last(i), last(i + 9), last(i + 21)])])}<div style="margin-top:9px">Swaps must be signed by both of you <b>and</b> your chief.</div><div style="margin-top:12px">${hand('Swapped 0400 with Kit, he owes me', 15)}</div>`,
);
page(
  2,
  `${head('MENU', 'GALLEY · THIS WEEK, SUPPLIES PERMITTING')}<div style="font-size:9px;line-height:15.500px"><b>Mon</b> Stew, real carrots<br><b>Tue</b> Noodles, chilli oil<br><b>Wed</b> Curry and flatbread<br><b>Thu</b> Fish (it is mostly fish)<br><b>Fri</b> Pasta, tinned tomato<br><b>Sat</b> Eggs, powdered, all day<br><b>Sun</b> Roast, if the oven behaves</div><div style="margin-top:14px">${hand('Compliments to the cook.<br>Complaints to the bin.', 18, INK.red, -3)}</div>`,
  PAPER.buff,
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
  ])}<div style="margin-top:12px">${hand('Order the RIGHT seal!', 19, INK.red)}</div>`,
);
page(
  4,
  `${head('RANGE SCORES', 'SMALL ARMS · QUARTERLY · 25 ROUNDS')}${table([
    ['', 'Best', 'Avg.', 'Pass'],
    ['Marines', '250', '241', '12/12'],
    ['Gunners', '238', '214', '9/10'],
    ['Deck', '231', '196', '11/14'],
    ['Engineers', '219', '188', '13/18'],
    ['Bridge', '204', '171', '6/9'],
    ['Galley', '247', '220', '4/4'],
  ])}<div style="margin-top:12px">${hand('Nobody argue with the cooks', 16)}</div>`,
);
page(
  5,
  `<div style="padding:6px 4px">${hand('Dear Tomasz,', 19, '#2b2f38', -1)}<div style="margin-top:8px">${hand('Your sister has painted the kitchen yellow. We are all trying to be brave about it.<br><br>The dog still sleeps by the door at the hour you used to come home.<br><br>Wear the scarf. I know it is warm there. Wear it anyway.<br><br>Mama', 15.5, '#2b2f38', -1)}</div></div>`,
  PAPER.buff,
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
  `${head('BIRTHDAYS', 'THIS MONTH')}<div style="font-size:10px;line-height:18px">4 · ${last(12)}<br>9 · ${last(14)}<br>17 · ${by('kowalski')} (twenty!)<br>22 · ${last(17)}<br>28 · the ship</div><div style="margin-top:10px">${hand('cake fund: tin on the shelf', 16, INK.red)}</div>`,
  PAPER.green,
);
page(
  10,
  `${head('PATROL ORDERS', 'EXTRACT · FORT MARROW')}${para(g0, 6)}<div style="height:7px"></div>${para(g0, 5)}<div style="height:7px"></div>${para(g0, 7)}<div style="margin-top:9px;font-size:13px;font-family:Playfair">A. Hale</div><div style="font-size:7px">Commodore</div>`,
);
page(
  11,
  `${head('LOST', '')}<div style="font-size:12px;line-height:17px">One sock, grey, sentimental value.</div><div style="margin-top:14px" class="c"><div style="font-weight:700;font-size:17px;border-top:1.200px solid #23272a;padding-top:7px">FOUND</div></div><div style="font-size:12px;line-height:17px;margin-top:4px">Eleven socks, grey.<br>See the laundry.</div>`,
  PAPER.buff,
);
page(
  12,
  `${head('DRILLS', 'THIS LEG · ALL SECTIONS')}${table([
    ['Day', 'Drill', 'Limit'],
    ['2', 'General quarters', '4 min'],
    ['3', 'Hull breach, deck 3', '90 s'],
    ['5', 'Mass casualty', '10 min'],
    ['6', 'Loss of power', '3 min'],
    ['8', 'General quarters', '3 min'],
  ])}<div style="margin-top:10px">Drills are not announced. This list is not an announcement.</div><div style="margin-top:12px">${hand('Last time: 6 min 10. Not good enough.', 16, INK.red)}</div>`,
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
  PAPER.grey,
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
    `${head(t, `REF ${g.int(9000) + 1000}/${g.int(90) + 10}`)}${para(g, 4)}<div style="height:6px"></div>${i % 2 ? table([['No.', 'Entry', 'Init.'], ...Array.from({ length: 5 }, (_, k) => [k + 1, `<span style="display:block;height:3px;width:${g.range(30, 90)}%;background:#8d8f8c"></span>`, last(i + k).slice(0, 2)])]) : para(g, 9)}<div style="height:6px"></div>${para(g, 5)}${g() < 0.5 ? `<div style="margin-top:8px">${hand(g.pick(['checked', 'see me', 'done 14/3', 'no!!', 'ok — D.']), 19, g.pick([INK.red, '#2f4f8a']))}</div>` : ''}`,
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
      'background:#d9d3c2;filter:saturate(.5) contrast(.92) sepia(.16)',
      `<div style="position:absolute;left:6px;top:6px;width:${iw}px;height:${ih}px;overflow:hidden;background:#889">${svg(iw, ih, `<defs><filter id="pb${i}"><feGaussianBlur stdDeviation=".55"/></filter><radialGradient id="pv${i}"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#2a1a10" stop-opacity=".38"/></radialGradient></defs><g filter="url(#pb${i})">${body}</g><rect width="${iw}" height="${ih}" fill="url(#pv${i})"/><rect width="${iw}" height="${ih}" fill="#e0a860" opacity=".09"/>`)}</div>${note ? `<div class="hand" style="position:absolute;left:8px;bottom:${land ? 0 : 1}px;font-size:12.500px;line-height:14px;color:#3a3f4a">${note}</div>` : ''}`,
    ),
    960,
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
  `<image href="${painted}" x="-16" y="-3" width="200" height="96" style="filter:grayscale(1) contrast(1.15)"/><path d="M0 78h138v12H0z" fill="#2c3234"/>${times(6, (i) => `<circle cx="${14 + i * 22}" cy="77" r="1.5" fill="#ffe0a0"/>`)}`,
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

// Service portraits, for the wall by the quiet room: a face against a grey sheet, and what somebody
// wrote on it since.
{
  const g = rng(733);
  const NOTES = [
    'Kes',
    'Dov, two decks down',
    'M. Oyelaran',
    'come home',
    'Pia',
    'still your bunk',
    'Big Tom',
    '',
    'Ansa',
    'Reza',
    'my brother',
    '',
    'Lind',
    'year 31',
    'Yuki',
    'she owed me ten',
    'Abel',
    '',
    'Coil 4',
    'Marit',
    'our Sam',
    'first patrol',
    'Ines',
    '',
  ];
  NOTES.forEach((note, i) => {
    const skin = g.pick(['#c99a78', '#b5856a', '#8a5a40', '#6a4634', '#d9b090']);
    const hair = g.pick(['#17100e', '#2a1a14', '#5a3a20', '#7a5a34', '#8d8a84', '#3a2418']);
    const coat = g.pick(['#2f3a45', '#4a5040', '#3a3f42', '#565844']);
    const [a, b] = g.pick([
      ['#9a9c98', '#6f7472'],
      ['#7f8c96', '#56626c'],
      ['#a59a84', '#7a705c'],
    ]);
    const long = g() < 0.35;
    photo(
      17 + i,
      `${sky(`kp${i}`, a, b, 98, 128)}${long ? `<path d="M32 58q-3 -34 17 -34t17 34v18h-34z" fill="${hair}"/>` : ''}${person(49 + g.range(-2, 2), 58 + g.range(-3, 3), g.range(1.65, 1.9), coat, skin, hair)}<path d="M36 78l13 12 13 -12" fill="none" stroke="#1d2224" stroke-width="2.500"/><g fill="#2a2320" opacity=".75"><circle cx="43" cy="47" r="1.400"/><circle cx="55" cy="47" r="1.400"/><path d="M44 56q5 ${g.range(0, 3.5).toFixed(1)} 10 0" stroke="#4a2a20" stroke-width="1.200" fill="none"/></g>`,
      note,
      false,
    );
  });
}

// ---- Children's drawings.
const crayon = (d, c, w = 5) =>
  `<path d="${d}" stroke="${c}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#cr)"/>`;
const kid = (i, body, note) =>
  add(
    `drawing:${i}`,
    280,
    200,
    full(
      `background:${PAPER.white};filter:saturate(.62)`,
      `${svg(280, 200, `<defs><filter id="cr"><feTurbulence type="fractalNoise" baseFrequency=".5" numOctaves="2" seed="${i}" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5"/></filter></defs>${body}`)}<div style="position:absolute;left:14px;bottom:8px;font-family:Marker;font-size:19px;color:#4a4f9a">${note}</div>`,
    ),
    620,
  );
kid(
  1,
  // From above, as on the badge: two points in front, a big engine on either side.
  `${crayon('M38 84L150 58V42H214V60L196 70V124L214 134V152H150V136L38 110L104 104V90Z', '#5a6f8a', 7)}${crayon('M218 46l24 -5M218 52l28 2M218 138l28 2M218 146l24 7', '#e0702a', 7)}${crayon('M128 90a7 7 0 1 0 .1 0M150 90a7 7 0 1 0 .1 0M172 90a7 7 0 1 0 .1 0', '#3a8ac0')}${crayon('M30 34l4 8 8 1 -6 6 2 8 -8 -4 -8 4 2 -8 -6 -6 8 -1z', '#e6b52a')}${crayon('M88 20l4 8 8 1 -6 6 2 8 -8 -4 -8 4 2 -8 -6 -6 8 -1z', '#e6b52a')}${crayon('M20 150q8 0 8 8M250 90q8 0 8 8', '#e6b52a')}`,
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

// ---- Boards: black steel written on in grease pencil, wiped with a sleeve.
const CHALK = '#cfccbd';
const WAX = '#c9a84a';
const WARM = '#c2694c';
const board = (id, body, w = 1200, h = 800) =>
  add(id, w, h, full('background:#15191a', `${svg(w, h, body)}${smears(w, h, id.length)}`), 560);
/** Where a hundred sleeves have wiped it. */
const smears = (w, h, seed) => {
  const g = rng(seed * 31 + 7);
  return svg(
    w,
    h,
    `<defs><filter id="sm${seed}"><feGaussianBlur stdDeviation="26 9"/></filter></defs>${times(
      16,
      () =>
        `<ellipse cx="${g.range(0, w)}" cy="${g.range(0, h)}" rx="${g.range(90, 260)}" ry="${g.range(14, 46)}" fill="#a9aca4" opacity="${g.range(0.03, 0.11).toFixed(3)}" filter="url(#sm${seed})" transform="rotate(${g.range(-14, 14)} ${w / 2} ${h / 2})"/>`,
    )}`,
  );
};
const pen = (x, y, t, s = 44, c = CHALK, r = 0) =>
  `<text x="${x}" y="${y}" font-family="Caveat" font-weight="600" font-size="${s}" fill="${c}" transform="rotate(${r} ${x} ${y})">${t}</text>`;
/** A heading and ruled lines that were painted on when the board was made. */
const ruled = (title, cols, rows, y0 = 130, dy = 78, w = 1200) =>
  `${letters(w / 2, 76, title, 62, '#8f918a', 'middle', w - 80)}<g stroke="#6a6f6c" stroke-width="3">${times(rows + 1, (i) => `<path d="M40 ${y0 + i * dy}H${w - 40}"/>`)}${cols.map(([x]) => `<path d="M${x - 14} ${y0 - 34}V${y0 + rows * dy}"/>`).join('')}</g>${cols.map(([x, n]) => `<text x="${x}" y="${y0 - 10}" font-family="Barlow Condensed" font-weight="600" font-size="25" letter-spacing="2" fill="#8f918a">${n}</text>`).join('')}`;
const g2 = rng(520);
{
  const rows = [
    ['PUMP 2', 'Seal weeping. Part ordered', 'Ost', 'DAY 9'],
    ['FWD STAIRS', 'Lamp, second landing', last(4), 'TODAY'],
    ['FREEZER', 'Door does not latch cold', last(9), 'DAY 2'],
    ['COIL 7', 'Runs hot over 60 %', 'Holm', 'WATCH IT'],
    ['PD DORSAL', 'Traverse motor, noise', last(15), 'DAY 1'],
    ['RACK 19', 'Curtain rail. Yes, again', last(2), '—'],
    ['HOT WATER', 'Deck 3 only gets warm', last(20), 'DAY 14'],
  ];
  board(
    'board:1',
    `${ruled(
      'DEFECTS',
      [
        [66, 'WHAT'],
        [330, 'FAULT'],
        [800, 'WHO'],
        [980, 'WHEN'],
      ],
      8,
    )}${rows.map((r, i) => r.map((s, k) => pen([66, 330, 800, 980][k], 186 + i * 78, s, k === 1 ? 44 : 46, i === 3 ? WARM : k === 3 ? WAX : CHALK)).join('')).join('')}`,
  );
}
board(
  'board:2',
  `${letters(600, 76, 'BOARDING PLAN', 62, '#8f918a', 'middle')}<g stroke="${CHALK}" stroke-width="6" fill="none"><path d="M120 420l90 -110h560l110 110 -110 110H210z"/><path d="M330 310v220M520 310v220M690 310v220"/><path d="M330 400h190M520 450h170"/></g><g stroke="${WAX}" stroke-width="7" fill="none"><path d="M270 660q0 -90 0 -120"/><path d="M252 566l18 -28 18 28"/><path d="M270 520q10 -100 150 -100h180"/><path d="M584 402l26 18 -26 18"/></g>${pen(170, 710, 'cutter docks HERE', 48, WAX)}${pen(350, 370, 'crew', 44)}${pen(560, 390, 'cargo', 44)}${pen(706, 430, 'engine', 42)}${['1. Knock', '2. Two in, two hold', '3. Count hands', '4. Nobody runs'].map((s, i) => pen(850, 170 + i * 58, s, 50, i ? CHALK : WARM)).join('')}${pen(560, 700, 'Mags in. Safe. Gloves on.', 52, WARM, -2)}`,
);
board(
  'board:3',
  `${letters(600, 76, 'PATROL PLOT', 62, '#8f918a', 'middle')}<g stroke="#4d5350" stroke-width="2">${times(12, (i) => `<path d="M80 ${140 + i * 50}h1040"/>`)}${times(21, (i) => `<path d="M${80 + i * 52} 140v550"/>`)}</g>${line(
    ridge(g2, 1040, 420, 110, 26).map(([x, y]) => [x + 80, y]),
    CHALK,
    7,
  )}${line(
    ridge(g2, 1040, 470, 60, 26).map(([x, y]) => [x + 80, y]),
    WAX,
    7,
    'stroke-dasharray="20 12"',
  )}${[
    [300, 360, 'TUG'],
    [560, 520, 'ORE HAULER'],
    [860, 300, '??'],
  ]
    .map(
      ([x, y, s], i) =>
        `<path d="M${x} ${y - 24}l22 24 -22 24 -22 -24z" fill="none" stroke="${i === 2 ? WARM : CHALK}" stroke-width="6"/>${pen(x + 34, y + 14, s, 46, i === 2 ? WARM : CHALK)}`,
    )
    .join('')}${pen(120, 670, 'drift 0.3°. Check the gyro, then check who checked it', 46, WAX)}`,
);
{
  const names = ['BRIDGE', 'COMBAT', 'HELM', 'ENGINES', 'REACTOR', 'REPAIR 2', 'MEDICAL'];
  board(
    'board:watch',
    `${ruled(
      'WATCH BILL',
      [
        [66, 'STATION'],
        [330, 'SECTION A'],
        [620, 'SECTION B'],
        [910, 'SECTION C'],
      ],
      8,
    )}${names.map((n, i) => `${letters(66, 186 + i * 78, n, 34, '#8f918a', 'start', 230)}${[0, 1, 2].map((k) => pen([330, 620, 910][k], 188 + i * 78, last(i * 3 + k * 11 + 2), 48, (i * 3 + k) % 8 === 5 ? WAX : CHALK)).join('')}`).join('')}`,
  );
  board(
    'board:guns',
    `${ruled(
      'MAGAZINE',
      [
        [66, 'CELL'],
        [230, 'ROUND'],
        [560, 'CHECKED'],
        [840, 'STATE'],
      ],
      8,
    )}${times(8, (i) => `${pen(80, 188 + i * 78, String(i + 1), 52)}${pen(230, 188 + i * 78, i === 6 ? 'EMPTY' : 'Mk 9, live', 48, i === 6 ? WARM : CHALK)}${pen(560, 188 + i * 78, i === 6 ? '—' : `0${4 + (i % 4)}00 ${last(i + 5).slice(0, 2)}`, 48, WAX)}${pen(840, 188 + i * 78, i === 6 ? 'fired. nobody will say when' : 'SAFE', i === 6 ? 34 : 48, i === 6 ? WARM : CHALK)}`)}`,
  );
}
board(
  'board:menu',
  `${letters(600, 100, 'TODAY', 84, '#8f918a', 'middle')}${[
    ['BREAKFAST', 'Porridge, eggs (powder)'],
    ['DINNER', 'Stew. Real carrots'],
    ['SUPPER', 'Rice and beans'],
    ['MIDNIGHT', 'Soup, bread, what is left'],
  ]
    .map(
      ([a, b], i) =>
        `${letters(70, 226 + i * 112, a, 42, '#8f918a')}${pen(420, 230 + i * 112, b, 72, i === 1 ? WAX : CHALK)}<path d="M50 ${258 + i * 112}H1150" stroke="#4d5350" stroke-width="3"/>`,
    )
    .join('')}${pen(70, 690, 'Seconds after 1300. Bring your own mug.', 56, WARM, -1)}`,
);
// Drawn on the clear plates in the combat centre and on the bridge, to be read from both sides.
{
  const g = rng(530);
  const ringed = [90, 180, 270, 360]
    .map((r) => `<circle r="${r}" fill="none" stroke="${CHALK}" stroke-width="3" opacity=".5"/>`)
    .join('');
  add(
    'plot:range',
    1300,
    800,
    svg(
      1300,
      800,
      `<g transform="translate(560 400)">${ringed}${times(12, (i) => `<path d="M0 -376V-346" stroke="${CHALK}" stroke-width="4" opacity=".7" transform="rotate(${i * 30})"/><text x="0" y="-384" text-anchor="middle" font-family="Barlow Condensed" font-weight="600" font-size="22" fill="${CHALK}" opacity=".75" transform="rotate(${i * 30})">${String(i * 30).padStart(3, '0')}</text>`)}<path d="M-360 0H360M0-360V360" stroke="${CHALK}" stroke-width="2" opacity=".4"/><path d="M0-18L12 14 0 6-12 14z" fill="${CHALK}"/><path d="M-300 210Q-140 120 40 60T300-190" fill="none" stroke="${WAX}" stroke-width="6" stroke-dasharray="22 12"/></g>${[
        [330, 250, '01 TUG', CHALK],
        [760, 610, '02 HAULER', CHALK],
        [850, 214, '03 ?', WARM],
      ]
        .map(
          ([x, y, s, c]) =>
            `<path d="M${x} ${y - 20}l18 20 -18 20 -18 -20z" fill="none" stroke="${c}" stroke-width="6"/><path d="M${x + 6} ${y + 6}l${g.range(30, 60)} ${g.range(-40, 40)}" stroke="${c}" stroke-width="4"/>${pen(x + 30, y - 16, s, 46, c)}`,
        )
        .join(
          '',
        )}${['01  112°  410 km  closing', '02  205°  880 km  steady', '03  041°  ?    no reply'].map((s, i) => pen(930, 640 + i * 52, s, 40, i === 2 ? WARM : CHALK)).join('')}`,
    ),
    420,
  );
  add(
    'plot:tote',
    1300,
    800,
    svg(
      1300,
      800,
      `<g stroke="${CHALK}" stroke-width="3" opacity=".55">${times(9, (i) => `<path d="M30 ${100 + i * 80}H1270"/>`)}${[210, 520, 760, 1010].map((x) => `<path d="M${x} 40V740"/>`).join('')}</g>${['TRACK', 'WHAT', 'BEARING', 'RANGE', 'STATE'].map((s, i) => `<text x="${[50, 230, 540, 780, 1030][i]}" y="82" font-family="Barlow Condensed" font-weight="700" font-size="34" letter-spacing="3" fill="${CHALK}" opacity=".8">${s}</text>`).join('')}${[
        ['01', 'Tug 7', '112', '410', 'talking'],
        ['02', 'Ore hauler', '205', '880', 'steady'],
        ['03', 'Unknown', '041', '?', 'NO REPLY'],
        ['04', 'Buoy, dead', '330', '95', 'mark it'],
        ['05', 'Wreck', '318', '140', 'old'],
      ]
        .map((r, i) =>
          r
            .map((s, k) =>
              pen([56, 230, 540, 780, 1030][k], 158 + i * 80, s, 58, i === 2 ? WARM : CHALK),
            )
            .join(''),
        )
        .join('')}`,
    ),
    420,
  );
}

export default items;
