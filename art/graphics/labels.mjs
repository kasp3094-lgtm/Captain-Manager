// Labels, stencils, dials, name tags and plaques: the small print of a working ship.
import { crest, crew, family, full, rng, shipName, svg, times } from './lib.mjs';

const items = [];
const add = (id, w, h, html, ppm = 1100) => items.push({ id, w, h, ppm, html });

// ---- Warning labels: a coloured head, a symbol and plain words.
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
const warn = (id, head, text, sym, colour = '#e2a51f', w = 210, h = 105, ink = '#17191a') =>
  add(
    `label:${id}`,
    w,
    h,
    full(
      `background:#f1efe6;border:3px solid ${ink};border-radius:7px;overflow:hidden`,
      `<div class="c" style="background:${colour};color:${ink};height:32%;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:${h * 0.27}px;letter-spacing:3px;border-bottom:3px solid ${ink}">${head}</div>
       <div style="height:68%;display:flex;align-items:center;gap:${w * 0.04}px;padding:0 ${w * 0.05}px">${icon(sym, h * 0.52, ink)}<div class="c" style="font-weight:600;font-size:${h * 0.18}px;line-height:1.08;color:${ink}">${text}</div></div>`,
    ),
  );
warn(
  'danger-hv',
  'DANGER',
  'HIGH VOLTAGE<br>Isolate and test<br>before you touch',
  'bolt',
  '#d2402c',
);
warn('rotating', 'CAUTION', 'Moving parts<br>start without<br>warning', 'gear');
warn('flammable', 'DANGER', 'FLAMMABLE<br>No sparks within<br>five metres', 'flame', '#d2402c');
warn(
  'weapons',
  'SECURE',
  'Small arms<br>Sign out with the<br>duty armourer',
  'gun',
  '#b9bfc2',
  230,
  110,
);
warn('gas', 'GAS', 'Keep upright<br>Keep chained', 'flame', '#7fb3d0', 170, 95);
warn('hearing', 'NOISE', 'Ear defenders<br>beyond this point', 'ear', '#4c86c6');
warn(
  'radiation',
  'RADIATION',
  'Dosimeter on<br>Twenty minutes,<br>then out',
  'rad',
  '#e2a51f',
  240,
  120,
);
warn(
  'cold',
  'COLD',
  'Freezer, −18 °C<br>Look inside before<br>you lock it',
  'cold',
  '#7fb3d0',
  230,
  110,
);
warn('eyes', 'WORKSHOP', 'Eye protection on.<br>You only get two.', 'eye', '#4c86c6', 230, 110);
warn('hot', 'HOT', 'Surface burns<br>at 180 °C', 'flame', '#d2402c', 170, 95);
add(
  'label:breathing',
  230,
  74,
  full(
    'background:#f1efe6;border-radius:6px;color:#1b1d1e',
    `<div style="display:flex;align-items:center;gap:9px;padding:7px 10px;height:100%">${icon('mask', 52, '#c9642a')}<div class="c" style="font-weight:700;font-size:21px;line-height:22px;white-space:nowrap">EMERGENCY AIR<div style="font-weight:500;font-size:14px;line-height:15px;margin-top:2px">Pull tab, mask on, breathe<br>Lasts 15 minutes</div></div></div>`,
  ),
);
add(
  'label:heart',
  170,
  200,
  full(
    'color:#fff',
    `<div style="text-align:center">${icon('heart', 125, '#ffffff')}<div class="c" style="font-weight:700;font-size:33px;line-height:32px">HEART<br>STARTER</div></div>`,
  ),
);
const tag = (id, text, bg = '#efe9d8', fg = '#1b1d1e', w = 130, h = 40, cls = 'c') =>
  add(
    `label:${id}`,
    w,
    h,
    full(
      `background:${bg};color:${fg};border-radius:4px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:${Math.min(h * 0.55, (w * (cls === 'mark' ? 1.45 : 2.1)) / text.length)}px;letter-spacing:1px`,
      `<span class="${cls}" style="white-space:nowrap">${text}</span>`,
    ),
    1500,
  );
tag('tea', 'TEA');
tag('coffee', 'COFFEE');
tag('soup', 'SOUP OF THE DAY', '#efe9d8', '#1b1d1e', 190, 40);
tag('med', 'STERILE', '#dfeeea', '#1f6f68');
tag('fwd', 'FORWARD', '#1f272b', '#f0ede2');
tag('aft', 'AFT', '#1f272b', '#f0ede2');
tag('handsoff', 'HANDS OFF · THAT MEANS YOU', '#e9d66a', '#2a241a', 300, 44, 'mark');
tag('mug', 'WASH YOUR OWN MUG', '#efe9d8', '#2a241a', 270, 46, 'hand');
tag('outoforder', 'OUT OF ORDER (AGAIN)', '#efe9d8', '#a8261c', 300, 56, 'mark');
tag('dust', 'Clean me', 'transparent', 'rgba(240,238,228,.75)', 170, 60, 'hand');
for (const [id, t, c] of [
  ['sea', 'SEA WATER', '#3d8f86'],
  ['potable', 'DRINKING WATER', '#3f6f9f'],
  ['coolant', 'COOLANT', '#4d9fc0'],
  ['return', 'COOLANT RETURN', '#a8553a'],
  ['air', 'BREATHING AIR', '#b9bfb4'],
  ['waste', 'GREY WATER', '#7a6a4a'],
  ['steam', 'STEAM', '#b3402c'],
  ['data', 'DATA', '#7a5a9a'],
])
  add(
    `pipe:${id}`,
    230,
    46,
    full(
      `background:${c};color:#fff;display:flex;align-items:center;gap:12px;padding:0 11px;font-weight:700;font-size:25px`,
      `<svg viewBox="0 0 30 20" width="34" height="23" style="flex:none"><path d="M0 7h17V1l12 9-12 9v-6H0z" fill="#fff"/></svg><span class="c" style="white-space:nowrap;letter-spacing:1px">${t}</span>`,
    ),
    900,
  );

// ---- Stencils, sprayed straight onto things: a little uneven.
const stencil = (id, text, w, h, colour = '#f0ede2', size = h * 0.92, ppm = 700) => {
  const g = rng(id.length * 77 + w);
  const wear = times(
    46,
    () =>
      `<circle cx="${g.range(0, w)}" cy="${g.range(0, h)}" r="${g.range(0.6, 3.4)}" fill="black" opacity="${g.range(0.3, 1)}"/>`,
  );
  add(
    `stencil:${id}`,
    w,
    h,
    svg(
      w,
      h,
      `<defs><mask id="m-${id}"><rect width="${w}" height="${h}" fill="white"/>${wear}</mask></defs><text x="${w / 2}" y="${h * 0.84}" text-anchor="middle" font-family="Bebas" font-size="${size}" fill="${colour}" mask="url(#m-${id})" textLength="${w * 0.96}" lengthAdjust="spacingAndGlyphs">${text}</text>`,
    ),
    ppm,
  );
};
stencil('cns', shipName.toUpperCase(), 300, 80);
stencil('ammo', '7.62 × 400 RDS', 320, 60, '#d9c23a');
stencil('railgun', 'MAIN BATTERY', 620, 110);
stencil('slugs', 'SLUGS 12 KG · LIFT WITH TWO', 560, 62);
stencil('water', 'FRESH WATER', 400, 90, '#2f5f86');
stencil('oxygen', 'OXYGEN', 320, 90, '#2f5f86');
stencil('reactor', 'KEEP CLEAR OF CASING', 1000, 120, '#e2b23a', 118, 500);
stencil('drive', 'MAIN DRIVE', 700, 130, '#f0ede2', 120, 500);
stencil('cutter', `${shipName.toUpperCase()} 01`, 1300, 230, '#33404a', 215, 420);
stencil('foam', 'COOLANT', 300, 80, '#f0ede2');
stencil('port', 'PORT', 300, 100);
stencil('starboard', 'STARBOARD', 460, 100);
for (let i = 1; i <= 12; i++)
  add(
    `number:${i}`,
    190,
    250,
    svg(
      190,
      250,
      `<text x="95" y="222" text-anchor="middle" font-family="Bebas" font-size="285" fill="#25292b">${i}</text>`,
    ),
    420,
  );
for (const l of 'ABCDEF')
  add(
    `letter:${l}`,
    190,
    250,
    svg(
      190,
      250,
      `<text x="95" y="222" text-anchor="middle" font-family="Bebas" font-size="285" fill="#f0ede2">${l}</text>`,
    ),
    420,
  );

// ---- Dials.
const dial = (id, label, from, to, ticks, red, at) => {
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
      `<circle cx="50" cy="50" r="49" fill="#f3f0e6"/>${arc(0, 1, 41, '#1b1d1e', 0.8)}${red ? arc(red[0], red[1], 38.5, '#c23020', 4.5) : ''}${times(ticks * 5 + 1, (i) => `<path d="M${p(i / (ticks * 5), 41)}L${p(i / (ticks * 5), i % 5 ? 38 : 33.5)}" stroke="#1b1d1e" stroke-width="${i % 5 ? 0.7 : 1.5}"/>`)}${times(ticks + 1, (i) => `<text x="${R + 25.5 * Math.cos(a(i / ticks))}" y="${R + 25.5 * Math.sin(a(i / ticks)) + 3.2}" font-size="9" font-weight="600" text-anchor="middle" font-family="Barlow Condensed" fill="#1b1d1e">${Math.round(from + ((to - from) * i) / ticks)}</text>`)}<text x="50" y="76" font-size="8" text-anchor="middle" font-family="Barlow Condensed" font-weight="600" fill="#1b1d1e">${label}</text><path d="M${p(at, 36)}L${p(at + 0.5 * (4 / 3), 8)}" stroke="#c23020" stroke-width="2.2" stroke-linecap="round"/><circle cx="50" cy="50" r="4.5" fill="#25282a"/>`,
    ),
    2000,
  );
};
dial(1, 'BAR', 0, 16, 8, [0.8, 1], 0.46);
dial(2, 'VOLTS', 0, 600, 6, [0.85, 1], 0.72);
dial(3, 'AMPS × 10', 0, 100, 5, [0.8, 1], 0.38);
dial(4, '°C', 0, 200, 8, [0.7, 1], 0.41);
add(
  'dial:clock',
  100,
  100,
  svg(
    100,
    100,
    `<circle cx="50" cy="50" r="50" fill="#f4f1e7"/>${times(60, (i) => `<path d="M50 3.500V${i % 5 ? 6 : 10}" transform="rotate(${i * 6} 50 50)" stroke="#1b1d1e" stroke-width="${i % 5 ? 0.7 : 2}"/>`)}${times(12, (i) => `<text x="${50 + 33.5 * Math.sin((i * Math.PI) / 6)}" y="${50 - 33.5 * Math.cos((i * Math.PI) / 6) + 4.3}" text-anchor="middle" font-size="12.500" font-weight="600" font-family="Barlow Condensed" fill="#1b1d1e">${i * 2 === 0 ? 24 : i * 2}</text>`)}<path d="M50 54L50 25" stroke="#1b1d1e" stroke-width="3.400" stroke-linecap="round" transform="rotate(236 50 50)"/><path d="M50 57L50 12" stroke="#1b1d1e" stroke-width="2.200" stroke-linecap="round" transform="rotate(312 50 50)"/><path d="M50 60L50 9" stroke="#c23020" stroke-width="1" transform="rotate(75 50 50)"/><circle cx="50" cy="50" r="3" fill="#c23020"/>`,
  ),
  2400,
);

// ---- Name tags on lockers, racks, hooks and mugs. Each person's own way of doing it.
const people = [...crew.map((c) => c.name.split(' ').at(-1)), ...family].slice(0, 24);
people.forEach((n, i) => {
  const g = rng(500 + i);
  const k = g.int(5);
  const style = [
    `background:#efe9d8;color:#1b1d1e;font-weight:700`,
    `background:#1f272b;color:#efe9d8;font-weight:600;letter-spacing:2px`,
    `background:${g.pick(['#e9d66a', '#9fcf9a', '#e6a0a0', '#9fc4e0'])};color:#25221c`,
    `background:#f4f1e6;color:#2f4f8a`,
    `background:#d9cfae;color:#3a2f20;font-weight:700`,
  ][k];
  const cls = ['c', 'c', 'mark', 'hand', 'm'][k];
  const text = [n.toUpperCase(), n.toUpperCase(), n, n, n.toUpperCase()][k];
  const size = Math.min(34, (170 / Math.max(5, text.length)) * (k === 3 ? 2.2 : 1.55));
  add(
    `name:${i + 1}`,
    170,
    46,
    full(
      `${style};border-radius:3px;display:flex;align-items:center;justify-content:center;font-size:${size}px;transform:rotate(${k > 1 ? g.range(-1.2, 1.2) : 0}deg)`,
      `<span class="${cls}" style="white-space:nowrap">${text}</span>`,
    ),
    1300,
  );
});

// ---- Plaques.
add('sign:crest', 260, 260, crest('#c9a24a', '#22303a', 260), 1200);
add(
  'sign:board-damage',
  620,
  70,
  full(
    'color:#a8e0d2;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:58px;letter-spacing:16px',
    '<span class="c">DAMAGE CONTROL</span>',
  ),
  700,
);
add(
  'sign:airlock',
  560,
  85,
  full(
    'color:#f0ede2;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:62px;letter-spacing:7px',
    '<span class="c" style="white-space:nowrap">BOARDING AIRLOCK</span>',
  ),
  700,
);
add(
  'sign:memorial',
  1300,
  100,
  full(
    'color:#d9b45a;display:flex;align-items:center;justify-content:center;font-size:74px;letter-spacing:6px;font-family:Playfair',
    'Still on watch',
  ),
  600,
);
add(
  'sign:builder',
  300,
  200,
  full(
    'background:linear-gradient(135deg,#c9a24a,#a8812f 45%,#d6b45e);border-radius:8px;color:#2a2010;text-align:center;padding:18px 12px;font-family:Playfair',
    `<div style="font-size:19px">COMMONWEALTH NAVY</div><div style="font-size:50px;font-weight:700;line-height:58px">${shipName}</div><div style="font-size:16px;line-height:23px">Sentinel class · Yard number 417<br>Laid down at Corran Yards<br>In commission 38 years</div>`,
  ),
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
      'color:#2a2010;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:Playfair',
      `<div style="font-size:21px;font-weight:700;line-height:24px;white-space:nowrap">${n}</div><div style="font-size:12px;letter-spacing:2px">${['CORRAN GAP', 'THE LONG WATCH', 'TAMSIN STATION', 'CORRAN GAP'][i % 4]}</div>`,
    ),
    1300,
  ),
);

// ---- Box labels: freight, spares, food.
const freight = [
  ['FLOUR', 'Tamsin Mills', '25 KG', '#7a5638'],
  ['TOMATOES', 'Peeled, whole', '12 × 2.5 KG', '#a8332a'],
  ['PUMP SEALS', 'Type 4 · qty 40', 'SPARES', '#2f5f86'],
  ['GASKETS', 'Assorted (sigh)', 'SPARES', '#4a5358'],
  ['COFFEE', 'Dark roast. Guard this.', '10 KG', '#3a2415'],
  ['FILTERS', 'CO₂ scrubber', 'QTY 6', '#3f7a4a'],
  ['MEDICAL', 'Dressings, sterile', 'KEEP DRY', '#1f8f88'],
  ['RICE', 'Long grain', '25 KG', '#7a5638'],
  ['FRAGILE', 'This way up. Please.', 'GLASS', '#a8332a'],
  ['MAIL', `CNS ${shipName}`, 'FORT MARROW', '#5a3a55'],
  ['LAMPS', 'Passage, warm white', 'QTY 24', '#c9772a'],
  ['BEANS', 'Again', '24 × 1 KG', '#3f7a4a'],
];
freight.forEach(([a, b, c, col], i) => {
  const g = rng(900 + i);
  add(
    `box:${i + 1}`,
    200,
    140,
    full(
      'background:#f1ede0;border-radius:3px;color:#1b1d1e;padding:9px 11px',
      `<div class="c" style="font-weight:800;font-size:${a.length > 8 ? 33 : 39}px;line-height:36px;border-bottom:5px solid ${col}">${a}</div><div style="font-size:16px;font-weight:500;line-height:20px;margin-top:6px">${b}</div><div style="display:flex;justify-content:space-between;align-items:flex-end;position:absolute;left:11px;right:11px;bottom:8px"><b class="c" style="font-size:23px">${c}</b><svg width="82" height="30">${times(26, (k) => `<rect x="${k * 3.1}" width="${g.pick([1, 1.6, 2.3])}" height="30" fill="#1b1d1e"/>`)}</svg></div>`,
    ),
    900,
  );
});

// ---- Hazard tape and floor markings.
add(
  'stripe:hazard',
  1000,
  80,
  svg(
    1000,
    80,
    `<rect width="1000" height="80" fill="#d9a72a"/>${times(14, (i) => `<path d="M${i * 80 - 40} 80L${i * 80 + 40} 0h40L${i * 80} 80z" fill="#222526"/>`)}`,
  ),
  420,
);
add(
  'sign:muster',
  300,
  300,
  full(
    'background:#2f7d55;border-radius:10px;color:#f4f1e6;text-align:center',
    `<svg viewBox="0 0 100 70" width="300" height="205">${[
      [50, 30, 1],
      [28, 36, 0.8],
      [72, 36, 0.8],
    ]
      .map(
        ([x, y, k]) =>
          `<circle cx="${x}" cy="${y - 11 * k}" r="${7 * k}" fill="#f4f1e6"/><path d="M${x - 10 * k} ${y + 22 * k}v-14q0 -9 ${10 * k} -9t${10 * k} 9v14z" fill="#f4f1e6"/>`,
      )
      .join(
        '',
      )}</svg><div class="c" style="font-weight:700;font-size:47px;line-height:44px">MUSTER<br>POINT</div>`,
  ),
  600,
);
add(
  'sign:quiet',
  420,
  120,
  full(
    'background:#22303a;border-radius:9px;color:#e6dfcc;display:flex;align-items:center;justify-content:center;font-family:Playfair;font-size:52px',
    'Quiet, please',
  ),
  700,
);
add(
  'sign:restricted',
  460,
  150,
  full(
    'background:#b23a2c;border-radius:9px;color:#fff;text-align:center;padding-top:12px',
    '<div class="c" style="font-weight:800;font-size:64px;line-height:62px;letter-spacing:3px">RESTRICTED</div><div class="c" style="font-weight:500;font-size:31px;letter-spacing:1px">Authorised crew only beyond this door</div>',
  ),
  700,
);
export default items;
