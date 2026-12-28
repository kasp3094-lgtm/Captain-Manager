// Labels, stencils, dials, name tags and plaques: the small print of a working ship. Dull inks on
// enamel, letters sprayed through stencils, engraved tape and brass.
import {
  INK,
  PAPER,
  crest,
  crew,
  displays,
  family,
  full,
  letters,
  rng,
  shipName,
  spray,
  svg,
  times,
  vessels,
  worn,
} from './lib.mjs';

const items = [];
const add = (id, w, h, html, ppm = 1100) => items.push({ id, w, h, ppm, html });
const ENAMEL = '#c4c1b2';

// ---- Warning plates: a head, a symbol and plain words, on chipped enamel.
const symbols = {
  bolt: '<path d="M27 6L12 28h9l-5 18 18-24h-10l6-16z"/>',
  gear: '<path d="M25 6l4 6 7-2 0 7 7 3-4 6 4 6-7 3 0 7-7-2-4 6-4-6-7 2 0-7-7-3 4-6-4-6 7-3 0-7 7 2z M25 18a8 8 0 1 0 .01 0" fill-rule="evenodd"/>',
  flame:
    '<path d="M26 5c2 8 13 13 13 26a14 14 0 0 1-28 0c0-7 5-9 6-15 4 3 5 6 5 9 4-5 5-12 4-20z"/>',
  gun: '<path d="M6 17h34l4-3v6h-3v5H28l-2 7h-6l1-7h-5l-4 14H6l4-15H6z"/>',
  heart: '<path d="M25 43C6 30 6 12 17 11c5 0 7 4 8 6 1-2 3-6 8-6 11 1 11 19-8 32z"/>',
  mask: '<path d="M10 16c10-8 20-8 30 0 0 12-6 22-15 24C16 38 10 28 10 16z M18 20a4 4 0 1 0 .1 0zM32 20a4 4 0 1 0 .1 0z" fill-rule="evenodd"/>',
  ear: '<path d="M17 20a9 9 0 1 1 17 4c-3 4-5 5-5 10a6 6 0 0 1-11 3M22 21a4 4 0 1 1 7 2c-2 2-4 2-4 5" fill="none" stroke="currentColor" stroke-width="4"/>',
  rad: '<circle cx="25" cy="25" r="5"/><path d="M29 18l8-14a24 24 0 0 0-24 0l8 14a8 8 0 0 1 8 0zM33 25h16a24 24 0 0 1-12 21l-8-14a8 8 0 0 0 4-7zM17 25H1a24 24 0 0 0 12 21l8-14a8 8 0 0 1-4-7z"/>',
  cold: '<path d="M25 4v42M7 14l36 22M43 14L7 36M25 12l-5-5M25 12l5-5M25 38l-5 5M25 38l5 5" stroke="currentColor" stroke-width="4" fill="none"/>',
  eye: '<path d="M4 25c10-14 32-14 42 0-10 14-32 14-42 0zM25 17a8 8 0 1 0 .01 0" fill-rule="evenodd"/>',
};
const icon = (name, size, color) =>
  `<svg viewBox="0 0 50 50" width="${size}" height="${size}" style="flex:none;color:${color}" fill="${color}">${symbols[name]}</svg>`;
const warn = (id, head, text, sym, colour = INK.yellow, w = 210, h = 105) => {
  const dark = colour === INK.yellow || colour === ENAMEL;
  add(
    `label:${id}`,
    w,
    h,
    full(
      `background:${ENAMEL};border:3px solid ${INK.black};overflow:hidden`,
      `<div class="st" style="background:${colour};color:${dark ? INK.black : INK.white};height:34%;display:flex;align-items:center;justify-content:center;font-size:${h * 0.25}px;letter-spacing:4px;border-bottom:3px solid ${INK.black}">${head}</div>
       <div style="height:66%;display:flex;align-items:center;gap:${w * 0.04}px;padding:0 ${w * 0.05}px">${icon(sym, h * 0.5, INK.black)}<div class="c" style="font-weight:700;font-size:${h * 0.165}px;line-height:1.12;color:${INK.black};text-transform:uppercase">${text}</div></div>`,
    ) + worn(w, h, id.length + 3, 1.2),
  );
};
warn(
  'danger-hv',
  'DANGER',
  'High voltage<br>Isolate and test<br>before you touch',
  'bolt',
  INK.red,
);
warn('rotating', 'CAUTION', 'Moving parts<br>start without<br>warning', 'gear');
warn('flammable', 'DANGER', 'Flammable<br>No sparks within<br>five metres', 'flame', INK.red);
warn('weapons', 'SMALL ARMS', 'Sign out with the<br>duty armourer.<br>No exceptions', 'gun', ENAMEL, 230, 110); // prettier-ignore
warn('gas', 'GAS', 'Keep upright<br>Keep chained', 'flame', INK.blue, 170, 95);
warn('hearing', 'NOISE', 'Ear defenders<br>beyond this point', 'ear', INK.blue);
warn('radiation', 'RADIATION', 'Dosimeter on<br>Twenty minutes,<br>then out', 'rad', INK.yellow, 240, 120); // prettier-ignore
warn('cold', 'COLD', 'Freezer, −18 °C<br>Look inside before<br>you lock it', 'cold', INK.blue, 230, 110); // prettier-ignore
warn('eyes', 'CAUTION', 'Eye protection on.<br>You only get two', 'eye', INK.yellow, 230, 110);
warn('hot', 'HOT', 'Surface burns<br>at 180 °C', 'flame', INK.red, 170, 95);
add(
  'label:breathing',
  230,
  74,
  full(
    `background:${ENAMEL};border:2px solid ${INK.black};color:${INK.black}`,
    `<div style="display:flex;align-items:center;gap:9px;padding:5px 9px;height:100%">${icon('mask', 50, INK.black)}<div class="c" style="font-weight:700;font-size:21px;line-height:22px;white-space:nowrap">EMERGENCY AIR<div style="font-weight:600;font-size:14px;line-height:15px;margin-top:2px">PULL TAB. MASK ON. BREATHE.<br>GOOD FOR 15 MINUTES</div></div></div>`,
  ) + worn(230, 74, 4, 1),
);
add(
  'label:heart',
  170,
  200,
  full(
    `color:${INK.white}`,
    `<div style="text-align:center">${icon('heart', 118, INK.white)}<div class="st" style="font-size:30px;line-height:32px">HEART<br>STARTER</div></div>`,
  ),
);
// Who to ring: on the plate by every handset.
add(
  'label:phone',
  120,
  90,
  full(
    `background:#16191a;color:${INK.white};padding:7px 9px`,
    `<div class="c" style="font-weight:600;font-size:13px;line-height:15.200px;white-space:nowrap">${[
      ['BRIDGE', 1],
      ['COMBAT CENTRE', 2],
      ['DAMAGE CONTROL', 3],
      ['ENGINEERING', 4],
      ['SICKBAY', 5],
    ]
      .map(
        ([a, b]) =>
          `<div style="display:flex;justify-content:space-between"><span>${a}</span><b>${b}</b></div>`,
      )
      .join('')}</div>`,
  ),
  1500,
);
const tag = (id, text, bg = ENAMEL, fg = INK.black, w = 130, h = 40, cls = 'st') =>
  add(
    `label:${id}`,
    w,
    h,
    full(
      `background:${bg};color:${fg};display:flex;align-items:center;justify-content:center;font-size:${Math.min(h * 0.62, (w * (cls === 'mark' ? 1.18 : 1.36)) / text.length)}px;letter-spacing:1px`,
      `<span class="${cls}" style="white-space:nowrap">${text}</span>`,
    ),
    1500,
  );
const TAPE = '#b9b08e';
tag('tea', 'TEA');
tag('coffee', 'COFFEE');
tag('soup', 'SOUP', ENAMEL, INK.black, 150, 40);
tag('med', 'STERILE', '#b6c4bd', '#24403c');
tag('fwd', 'FORWARD', '#16191a', INK.white);
tag('aft', 'AFT', '#16191a', INK.white);
tag('handsoff', 'HANDS OFF. THAT MEANS YOU.', TAPE, '#2a241a', 300, 44, 'mark');
tag('mug', 'WASH YOUR OWN MUG', TAPE, '#2a241a', 270, 46, 'mark');
tag('outoforder', 'TAGGED OUT. DO NOT OPERATE', ENAMEL, INK.red, 300, 56);
tag('dust', 'clean me', 'transparent', 'rgba(205,203,190,.6)', 170, 60, 'hand');

// ---- What runs in the pipes: letters and an arrow, straight on the paint.
for (const [id, t, c] of [
  ['sea', 'RAW WATER', INK.white],
  ['potable', 'FRESH WATER', INK.white],
  ['coolant', 'COOLANT SUPPLY', INK.white],
  ['return', 'COOLANT RETURN', INK.white],
  ['air', 'BREATHING AIR', INK.black],
  ['waste', 'GREY WATER', INK.white],
  ['steam', 'STEAM', INK.yellow],
  ['data', 'SIGNAL', INK.white],
])
  add(
    `pipe:${id}`,
    230,
    46,
    spray(
      230,
      46,
      `<path d="M4 17h22V9l16 14-16 14v-8H4z" fill="${c}"/>${letters(50, 34, t, 30, c, 'start', 174)}`,
      id.length + 2,
      1,
    ),
    900,
  );

// ---- Stencils, sprayed straight onto things.
const stencil = (id, text, w, h, colour = INK.white, ppm = 700, chip = 1.1) =>
  add(
    `stencil:${id}`,
    w,
    h,
    spray(
      w,
      h,
      letters(w / 2, h * 0.83, text, h * 0.94, colour, 'middle', w * 0.97),
      id.length * 7 + (w % 50),
      chip,
    ),
    ppm,
  );
stencil('cns', shipName.toUpperCase(), 330, 80);
// On the hull, seen from far away: her name, and her number from the builder's plate.
stencil('ship', shipName.toUpperCase(), 700, 170, INK.white, 420);
stencil('hull', '417', 330, 190, INK.white, 420);
// What the ships we meet have painted on them: a name, and the port they belong to.
for (const { id, name, port } of vessels.others)
  if (port) {
    add(
      `name:${id}`,
      620,
      110,
      spray(620, 110, letters(310, 91, name.toUpperCase(), 103, INK.white, 'middle', 600), 23, 1.5),
      420,
    );
    add(
      `port:${id}`,
      330,
      70,
      spray(330, 70, letters(165, 58, port.toUpperCase(), 66, INK.white, 'middle', 320), 31, 1.5),
      420,
    );
  }
stencil('ammo', '7.62 × 400 RDS', 380, 56, INK.yellow);
stencil('railgun', 'MAIN BATTERY', 780, 110);
stencil('slugs', 'SLUG 12 KG. MACHINE FED', 640, 58);
stencil('hoist', 'SLUG HOIST', 460, 80);
stencil('loader', 'AUTOMATIC LOADER', 700, 80, INK.yellow);
stencil('water', 'FRESH WATER', 560, 90, INK.white);
stencil('oxygen', 'OXYGEN', 340, 90, INK.white);
stencil('reactor', 'KEEP CLEAR OF CASING', 1100, 110, INK.yellow, 500);
stencil('drive', 'MAIN DRIVE', 780, 130, INK.white, 500);
stencil('cutter', `${shipName.toUpperCase()} 01`, 1300, 230, INK.white, 420);
stencil('foam', 'COOLANT', 330, 80);
stencil('port', 'PORT', 280, 100);
stencil('starboard', 'STARBOARD', 560, 100);
stencil('head', 'MIND YOUR HEAD', 620, 70, INK.yellow);
stencil('clear', 'KEEP CLEAR', 560, 90, INK.yellow);
stencil('shut', 'SHUT AND DOGGED UNDER WAY', 800, 50, INK.white);
stencil('pressure', 'PRESSURE BOUNDARY', 640, 56, INK.yellow);
stencil('escape', 'ESCAPE', 340, 80, INK.white);
stencil('live', 'LIVE AMMUNITION', 620, 70, INK.yellow);
stencil('nostep', 'NO STEP', 260, 56, INK.yellow);
stencil('secure', 'SECURE FOR TURNS', 640, 60, INK.white);
stencil('air', 'EMERGENCY AIR', 460, 60, INK.white);
stencil('lamp', 'BATTLE LAMP', 330, 46, INK.white);
// On the frames of the bridge's big displays: their numbers and what they are for.
displays.forEach(({ id, name }, i) =>
  stencil(`display-${id}`, `DISPLAY ${i + 1}. ${name.toUpperCase()}`, 420, 40, INK.white, 1000),
);
stencil('phone', 'SOUND-POWERED', 330, 40, INK.white);
// The box that says how ready the ship is: black plates with their letters left open, so that the lamp
// behind one lights up its words and nothing else.
['BATTLE STATIONS', 'CRUISING WATCH', 'STAND EASY'].forEach((s, i) =>
  add(
    `stencil:state-${i + 1}`,
    320,
    52,
    svg(
      320,
      52,
      `<mask id="open${i}"><rect width="320" height="52" fill="#fff"/><text x="160" y="40" font-family="Barlow Condensed" font-weight="700" font-size="38" letter-spacing="3" text-anchor="middle" fill="#000">${s}</text></mask><rect width="320" height="52" fill="#111415" mask="url(#open${i})"/>`,
    ),
    900,
  ),
);
for (let i = 1; i <= 4; i++) stencil(`repair-${i}`, `REPAIR LOCKER ${i}`, 640, 76, INK.white);
for (let i = 1; i <= 12; i++)
  add(
    `number:${i}`,
    190,
    250,
    spray(190, 250, letters(95, 208, String(i), 235, '#1f2324', 'middle', 180), i, 1.2),
    420,
  );
for (const l of 'ABCDEF')
  add(
    `letter:${l}`,
    190,
    250,
    spray(190, 250, letters(95, 208, l, 235, INK.white, 'middle'), l.charCodeAt(0), 1.2),
    420,
  );

// ---- Dials. Pressure and heat on enamel, electrics white on black.
const dial = (id, label, from, to, ticks, red, at, black = false) => {
  const [face, ink] = black ? ['#121516', '#d3d1c5'] : ['#d3cfbe', '#1b1d1e'];
  const R = 50;
  const a = (t) => ((-225 + 270 * t) * Math.PI) / 180;
  const p = (t, r) =>
    `${(R + r * Math.cos(a(t))).toFixed(2)} ${(R + r * Math.sin(a(t))).toFixed(2)}`;
  const arc = (t0, t1, r, c, w) =>
    `<path d="M${p(t0, r)}A${r} ${r} 0 ${t1 - t0 > 0.66 ? 1 : 0} 1 ${p(t1, r)}" fill="none" stroke="${c}" stroke-width="${w}"/>`;
  add(
    `dial:${id}`,
    100,
    100,
    svg(
      100,
      100,
      `<circle cx="50" cy="50" r="49" fill="${face}"/>${arc(0, 1, 41, ink, 0.8)}${red ? arc(red[0], red[1], 38.5, black ? '#b0563f' : '#9a3a2a', 4.5) : ''}${times(ticks * 5 + 1, (i) => `<path d="M${p(i / (ticks * 5), 41)}L${p(i / (ticks * 5), i % 5 ? 38 : 33.5)}" stroke="${ink}" stroke-width="${i % 5 ? 0.7 : 1.5}"/>`)}${times(ticks + 1, (i) => `<text x="${R + 25.5 * Math.cos(a(i / ticks))}" y="${R + 25.5 * Math.sin(a(i / ticks)) + 3}" text-anchor="middle" font-size="8.500" font-weight="600" font-family="Barlow Condensed" fill="${ink}">${Math.round(from + ((to - from) * i) / ticks)}</text>`)}<text x="50" y="76" text-anchor="middle" font-size="8" font-weight="600" font-family="Barlow Condensed" fill="${ink}">${label}</text><path d="M${p(at + 0.5 / 0.75, 9)}L${p(at, 37)}" stroke="${black ? '#e2ded0' : '#1b1d1e'}" stroke-width="2.200"/><circle cx="50" cy="50" r="4.500" fill="${black ? '#8d8f88' : '#1b1d1e'}"/>`,
    ),
    2000,
  );
};
dial(1, 'BAR', 0, 16, 8, [0.8, 1], 0.46);
dial(2, 'VOLTS', 0, 600, 6, [0.85, 1], 0.72, true);
dial(3, 'AMPS × 10', 0, 100, 5, [0.8, 1], 0.38, true);
dial(4, '°C', 0, 200, 8, [0.7, 1], 0.41);
// The clocks' face, once round in 24 hours. No hands: the game draws those (src/render/clocks.ts).
add(
  'dial:clock',
  100,
  100,
  svg(
    100,
    100,
    `<circle cx="50" cy="50" r="50" fill="#d6d2c2"/>${times(60, (i) => `<path d="M50 3.500V${i % 5 ? 6 : 10}" transform="rotate(${i * 6} 50 50)" stroke="#1b1d1e" stroke-width="${i % 5 ? 0.7 : 2}"/>`)}${times(12, (i) => `<text x="${50 + 33.5 * Math.sin((i * Math.PI) / 6)}" y="${50 - 33.5 * Math.cos((i * Math.PI) / 6) + 4.3}" text-anchor="middle" font-size="12.500" font-weight="600" font-family="Barlow Condensed" fill="#1b1d1e">${i ? i * 2 : 24}</text>`)}`,
  ),
  2400,
);

// ---- Name tags on lockers, racks, hooks and mugs: engraved tape, stencilled canvas, typed cards.
const people = [...crew.map((c) => c.name.split(' ').at(-1)), ...family].slice(0, 24);
people.forEach((n, i) => {
  const k = [0, 1, 0, 2, 3, 0, 1, 2][i % 8];
  const text = n.toUpperCase();
  const size = Math.min(31, 235 / Math.max(6, text.length));
  add(
    `name:${i + 1}`,
    170,
    46,
    full(
      `${
        [
          `background:#121516;color:#c9c7bb;font-weight:600;letter-spacing:4px`,
          `background:#87815f;color:#1a1c18`,
          `background:${PAPER.buff};color:#22231f;border:2px solid #6c7374`,
          `background:linear-gradient(#a19a84,#8b846e);color:#1c1a14;font-weight:700;letter-spacing:2px`,
        ][k]
      };display:flex;align-items:center;justify-content:center;font-size:${k === 0 ? size * 0.92 : size}px`,
      `<span class="${['c', 'st', 'type', 'c'][k]}" style="white-space:nowrap">${text}</span>`,
    ),
    1300,
  );
});

// ---- Plaques.
add('sign:crest', 260, 260, crest('#a3987a', '#262c2e', 260), 1200);
add(
  'sign:board-damage',
  620,
  70,
  spray(620, 70, letters(310, 57, 'DAMAGE CONTROL', 62, INK.white, 'middle', 600), 3, 1),
  700,
);
add(
  'sign:airlock',
  640,
  85,
  spray(640, 85, letters(320, 69, 'BOARDING AIRLOCK', 76, INK.white, 'middle', 620), 5, 1),
  700,
);
add(
  'sign:memorial',
  1300,
  100,
  full(
    'color:#b3995c;display:flex;align-items:center;justify-content:center;font-size:66px;letter-spacing:14px;font-family:Playfair;font-weight:700',
    'STILL ON WATCH',
  ),
  600,
);
add(
  'sign:builder',
  300,
  200,
  full(
    'background:linear-gradient(135deg,#8d7d54,#756741 45%,#9a8a60);color:#1c170c;text-align:center;padding:18px 12px;font-family:Playfair;border:3px solid #5d5234',
    `<div style="font-size:19px">REPUBLIC NAVY</div><div style="font-size:50px;font-weight:700;line-height:58px">${shipName}</div><div style="font-size:16px;line-height:23px">Sentinel class · Yard number 417<br>Laid down at Corran Yards<br>In commission 38 years</div>`,
  ) + worn(300, 200, 6, 1),
  1100,
);
const lost = [
  'Lt. A. Verhoeven',
  'PO2 J. Okonjo',
  'Spacer L. Brandvold',
  'Chief T. Marchetti',
  'Cpl. S. Whitlock',
  'Spacer I. Dravid',
  'PO3 M. Castellan',
  'Ensign R. Oyelaran',
  'Spacer P. Lindgren',
  'PO1 K. Yamashiro',
  'Spacer D. Quill',
  'Lt. (jg) E. Santoro',
];
lost.forEach((n, i) =>
  add(
    `plate:${i + 1}`,
    240,
    50,
    full(
      'color:#1d180d;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:Playfair',
      `<div style="font-size:21px;font-weight:700;line-height:24px;white-space:nowrap">${n}</div><div style="font-size:12px;letter-spacing:2px">${['CORRAN GAP', 'THE LONG WATCH', 'TAMSIN STATION', 'CORRAN GAP'][i % 4]}</div>`,
    ),
    1300,
  ),
);

// ---- Stores labels: a stock number, what it is, how much.
const freight = [
  ['FLOUR', 'WHEAT, TYPE 2', '25 KG', '#6b5a44'],
  ['TOMATOES', 'PEELED, WHOLE', '12 × 2.5 KG', '#6e4034'],
  ['PUMP SEALS', 'TYPE 4', 'QTY 40', '#43586a'],
  ['GASKETS', 'ASSORTED', 'QTY 200', '#4f585b'],
  ['COFFEE', 'GROUND, DARK', '10 KG', '#3b3129'],
  ['FILTERS', 'CO₂ SCRUBBER', 'QTY 6', '#55634a'],
  ['MEDICAL', 'DRESSINGS, FIELD', 'STERILE', '#4d7570'],
  ['RICE', 'LONG GRAIN', '25 KG', '#6b5a44'],
  ['FRAGILE', 'TUBES, DISPLAY', 'THIS WAY UP', '#6e4034'],
  ['MAIL', `RNS ${shipName.toUpperCase()}`, 'FORT MARROW', '#4c4a58'],
  ['LAMPS', 'PASSAGE, 24 V', 'QTY 24', '#7d6838'],
  ['BEANS', 'DRIED', '24 × 1 KG', '#55634a'],
];
freight.forEach(([a, b, c, col], i) => {
  const g = rng(900 + i);
  const stock = `${8000 + g.int(900)}-${10 + g.int(80)}-${100 + g.int(800)}-${1000 + g.int(8000)}`;
  add(
    `box:${i + 1}`,
    200,
    140,
    full(
      `background:${PAPER.buff};color:${INK.black};padding:7px 10px;border-top:9px solid ${col}`,
      `<div class="st" style="font-size:${a.length > 8 ? 29 : 34}px;line-height:36px;white-space:nowrap">${a}</div><div class="c" style="font-weight:600;font-size:18px;line-height:21px;margin-top:2px">${b}</div><div class="m" style="font-size:12px;margin-top:5px">${stock}</div><div style="display:flex;justify-content:space-between;align-items:flex-end;position:absolute;left:10px;right:10px;bottom:7px"><b class="c" style="font-size:23px;white-space:nowrap">${c}</b><svg width="62" height="24">${times(22, (k) => `<rect x="${k * 2.8}" width="${g.range(0.7, 2.2).toFixed(1)}" height="24" fill="#1b1d1e"/>`)}</svg></div>`,
    ) + worn(200, 140, i + 2, 1.2),
    900,
  );
});

// ---- Hazard bands and floor markings.
add(
  'stripe:hazard',
  1000,
  80,
  spray(
    1000,
    80,
    `<rect width="1000" height="80" fill="#a08537"/>${times(14, (i) => `<path d="M${i * 80 - 40} 80L${i * 80 + 40} 0h40L${i * 80} 80z" fill="#1b1f20"/>`)}`,
    11,
    1.5,
  ),
  420,
);
add(
  'sign:muster',
  300,
  300,
  full(
    `background:#42584a;border:6px solid ${INK.white};color:${INK.white};text-align:center`,
    `<svg viewBox="0 0 100 70" width="288" height="190">${[
      [50, 30, 1],
      [28, 36, 0.8],
      [72, 36, 0.8],
    ]
      .map(
        ([x, y, k]) =>
          `<circle cx="${x}" cy="${y - 11 * k}" r="${7 * k}" fill="${INK.white}"/><path d="M${x - 10 * k} ${y + 22 * k}v-14q0 -9 ${10 * k} -9t${10 * k} 9v14z" fill="${INK.white}"/>`,
      )
      .join(
        '',
      )}</svg><div class="st" style="font-size:40px;line-height:42px">MUSTER<br>STATION</div>`,
  ) + worn(300, 300, 9, 1),
  600,
);
add(
  'sign:quiet',
  420,
  120,
  full(
    `background:#16191a;border:4px solid #5a6062;color:${INK.white};display:flex;flex-direction:column;align-items:center;justify-content:center`,
    '<div class="st" style="font-size:54px;line-height:54px">QUIET</div><div class="c" style="font-weight:600;font-size:25px;letter-spacing:2px">PEOPLE ARE ASLEEP</div>',
  ) + worn(420, 120, 12, 1),
  700,
);
add(
  'sign:restricted',
  460,
  150,
  full(
    `background:#16191a;border:6px solid ${INK.yellow};color:${INK.yellow};text-align:center;padding-top:10px`,
    '<div class="st" style="font-size:62px;line-height:66px">RESTRICTED</div><div class="c" style="font-weight:600;font-size:28px;letter-spacing:1px">AUTHORISED CREW ONLY BEYOND HERE</div>',
  ) + worn(460, 150, 14, 1.2),
  700,
);
export default items;
