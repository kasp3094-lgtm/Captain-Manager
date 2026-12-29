// What the ship's screens show. They are picture tubes, thirty years old: one colour each (green for
// the watch, amber for the machinery, pale for everything that is read), letters from a character
// generator, lines drawn by a beam. Each is 512 x 320, drawn in greys here and coloured by `screen`.
import { along, down, line, profile, ridge, rng, svg, times } from './lib.mjs';

const items = [];
const W = 512,
  H = 320;
const C = {
  ink: '#dedede',
  dim: '#8c8c8c',
  faint: '#3c3c3c',
  line: '#c4c4c4',
  hot: '#ffffff',
  panel: '#0b0b0b',
};
const TUBE = { green: '#8dffae', amber: '#ffbf5e', pale: '#dcebea' };
/** Letters from the character generator: capitals, one width. */
const t = (x, y, s, size = 15, c = C.ink, a = 'start', extra = '') =>
  `<text x="${x}" y="${y}" font-family="Tube" font-size="${(size * 1.22).toFixed(1)}" fill="${c}" text-anchor="${a}" ${extra}>${String(s).toUpperCase()}</text>`;
const box = (x, y, w, h, c = 'none', s = C.dim) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" stroke="${s}" stroke-width="1.600"/>`;
const head = (title, right = '') =>
  `${t(12, 21, title, 19, C.hot)}${t(W - 12, 21, right, 17, C.ink, 'end')}<path d="M8 29H504" stroke="${C.dim}" stroke-width="1.800"/>`;
/** A bar made of blocks, as many lit as it is full. */
const bar = (x, y, w, h, v, c = C.ink) => {
  const n = Math.max(6, Math.round(w / 9));
  return times(
    n,
    (i) =>
      `<rect x="${(x + (i * w) / n).toFixed(1)}" y="${y}" width="${((w / n) * 0.72).toFixed(1)}" height="${h}" fill="${i < v * n ? c : C.faint}"/>`,
  );
};
/** Something the crew must not miss: dark letters on a lit block. */
const alert = (x, y, s, size = 16, w = s.length * size * 0.5 + 12) =>
  `<rect x="${x}" y="${y - size}" width="${w}" height="${size * 1.28}" fill="${C.hot}"/>${t(x + w / 2, y, s, size, '#000', 'middle')}`;
const screen = (id, body, tube = 'pale') => {
  const picture = svg(W, H, `<rect width="${W}" height="${H}" fill="#050505"/>${body}`);
  items.push({
    id,
    html: `<div style="position:absolute;inset:0">${picture}</div><div style="position:absolute;inset:0;filter:blur(3.500px) brightness(1.1);mix-blend-mode:screen;opacity:.6">${picture}</div><div style="position:absolute;inset:0;background:${TUBE[tube]};mix-blend-mode:multiply"></div><div style="position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(0,0,0,.34) 0 1.500px,transparent 1.500px 4px)"></div><div style="position:absolute;inset:0;background:${TUBE[tube]};opacity:.028"></div>`,
  });
};
const graph = (g, x, y, w, h, c, amp = 0.3) => {
  const p = ridge(g, w, 0, h * amp, 4).map(([a, b]) => [
    x + Math.min(a, w),
    y + h / 2 + Math.max(-h / 2, Math.min(h / 2, b)),
  ]);
  return line(p, c, 2.2);
};
const dots = (g, n, x0, x1, y0, y1, r = 1.3) =>
  times(
    n,
    () =>
      `<circle cx="${g.range(x0, x1).toFixed(1)}" cy="${g.range(y0, y1).toFixed(1)}" r="${g.range(0.5, r).toFixed(1)}" fill="${C.dim}"/>`,
  );
/** Rings and spokes round a point: the face of every plot aboard. */
const rose = (x, y, radii, spokes = 12) =>
  `<g transform="translate(${x} ${y})">${radii.map((r) => `<circle r="${r}" fill="none" stroke="${C.faint}" stroke-width="1.800"/>`).join('')}${times(spokes, (i) => `<path d="M0-${radii.at(-1)}v9" stroke="${C.dim}" stroke-width="2" transform="rotate(${(i * 360) / spokes})"/>`)}<path d="M-${radii.at(-1)} 0H${radii.at(-1)}M0-${radii.at(-1)}V${radii.at(-1)}" stroke="${C.faint}" stroke-width="1.400"/></g>`;
const contact = (x, y, s, c = C.ink, dx = 0, dy = 0) =>
  `<rect x="${x - 6}" y="${y - 6}" width="12" height="12" fill="none" stroke="${c}" stroke-width="2.200" transform="rotate(45 ${x} ${y})"/>${dx || dy ? `<path d="M${x} ${y}l${dx} ${dy}" stroke="${c}" stroke-width="2"/>` : ''}${t(x + 13, y - 5, s, 14, c)}`;
const own = (x, y, a = 0) =>
  `<path d="M0-10L7 8 0 3-7 8z" fill="${C.hot}" transform="translate(${x} ${y}) rotate(${a})"/>`;

// ---- Bridge and combat centre
{
  const g = rng(1);
  screen(
    'nav',
    `${dots(g, 60, 0, 420, 34, 316)}${rose(205, 178, [44, 88, 132])}${head('COURSE', 'LEG 1')}<path d="M10 300Q120 210 205 178T410 60" fill="none" stroke="${C.ink}" stroke-width="2.500"/><path d="M205 178L330 104" stroke="${C.hot}" stroke-width="2" stroke-dasharray="7 6"/>${own(205, 178, 58)}${t(336, 98, 'WPT 3', 15, C.hot)}${[
      ['HDG', '041.5'],
      ['SPD', '3.2 KM/S'],
      ['ETA', '06:40'],
      ['DRIFT', '0.02'],
    ]
      .map(([a, b], i) => `${t(400, 150 + i * 44, a, 15, C.dim)}${t(400, 169 + i * 44, b, 20)}`)
      .join('')}`,
    'green',
  );
  screen(
    'nav2',
    `${times(110, () => {
      const x = g.range(150, 480),
        y = 60 + g.range(0, 200) * (0.4 + (x / 480) * 0.6);
      return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${g.range(0.8, 3).toFixed(1)}" fill="${C.dim}"/>`;
    })}${head('NEAR SPACE', '5000 KM')}<circle cx="120" cy="300" r="112" fill="#0d0d0d" stroke="${C.ink}" stroke-width="2.500"/>${[84, 56, 28].map((r) => `<circle cx="120" cy="300" r="${r}" fill="none" stroke="${C.faint}" stroke-width="1.600"/>`).join('')}${t(120, 262, 'MARROW', 18, C.ink, 'middle')}<path d="M40 60Q180 130 260 120T500 200" stroke="${C.ink}" stroke-width="2.500" fill="none"/>${own(232, 122, 88)}${contact(330, 90, 'TUG 7')}${contact(420, 240, 'BUOY')}${contact(300, 220, 'WRECK', C.dim)}`,
    'green',
  );
  screen(
    'tactical',
    `${rose(188, 176, [45, 90, 135])}${head('TACTICAL', 'WEAPONS SAFE')}<path d="M188 176L250 56A135 135 0 0 1 294 92z" fill="${C.dim}" opacity=".4"/>${own(188, 176)}${contact(258, 104, '01', C.hot, -18, 14)}${contact(104, 232, '02', C.ink, 20, 6)}${contact(150, 272, '03', C.dim)}${[
      ['01', 'HAULER', '412 KM CLOSING'],
      ['02', 'MINING TUG', '655 KM STEADY'],
      ['03', 'UNKNOWN', 'NO REPLY'],
    ]
      .map(
        ([a, b, c], i) =>
          `${t(346, 60 + i * 50, a, 18, C.hot)}${t(374, 60 + i * 50, b, 18)}${t(374, 79 + i * 50, c, 14, C.dim)}`,
      )
      .join('')}<path d="M340 192H504" stroke="${C.dim}" stroke-width="1.600"/>${[
      ['RAILGUN', 'COLD'],
      ['MISSILES', '7/8'],
      ['PD', 'HOLD'],
      ['CAPS', '72'],
    ]
      .map(
        ([a, b], i) =>
          `${t(346, 216 + i * 25, a, 17, C.dim)}${t(502, 216 + i * 25, b, 17, C.ink, 'end')}`,
      )
      .join('')}`,
    'green',
  );
  const rows = [
    ['HULL', 0.94],
    ['ENGINES', 0.81],
    ['SENSORS', 0.97],
    ['LIFE SUPPORT', 0.88],
    ['COOLANT', 0.52],
    ['WEAPONS', 0.9],
  ];
  screen(
    'status',
    `${head('SHIP STATUS', 'CONDITION 3')}${profile('none', 30, 40, 4.55, `stroke="${C.ink}" stroke-width=".55"`)}${[22, 46, 66].map((f) => `<path d="M${30 + along(f) * 4.55} ${40 + down(f === 66 ? 10 : 13) * 4.55}V${40 + down(0) * 4.55}" stroke="${C.dim}" stroke-width="2"/>`).join('')}<circle cx="372" cy="97" r="11" fill="none" stroke="${C.hot}" stroke-width="3"/>${rows
      .map(([n, v], i) => {
        const x = 24 + (i % 2) * 244,
          y = 182 + Math.floor(i / 2) * 47;
        return `${v < 0.6 ? alert(x, y, n, 16) : t(x, y, n, 16)}${t(x + 216, y, Math.round(v * 100), 17, C.ink, 'end')}${bar(x, y + 8, 218, 10, v)}`;
      })
      .join('')}`,
    'pale',
  );
  screen(
    'engines',
    `${head('MAIN DRIVE', 'CRUISE')}${[0, 1, 2]
      .map((i) => {
        const x = 66 + i * 112;
        const v = [0.62, 0.64, 0.41][i];
        const p = (q, r) =>
          `${(x + r * Math.cos(q)).toFixed(1)} ${(106 + r * Math.sin(q)).toFixed(1)}`;
        const ang = (k) => ((-210 + 240 * k) * Math.PI) / 180;
        return `${times(25, (k) => `<path d="M${p(ang(k / 24), 47)}L${p(ang(k / 24), k % 6 ? 41 : 35)}" stroke="${C.ink}" stroke-width="2"/>`)}<path d="M${x} 106L${p(ang(v), 40)}" stroke="${C.hot}" stroke-width="3.500"/><circle cx="${x}" cy="106" r="4" fill="${C.ink}"/>${t(x, 142, Math.round(v * 100), 24, C.ink, 'middle')}${t(x, 166, ['PORT', 'STBD', 'TRIM'][i], 16, C.dim, 'middle')}`;
      })
      .join('')}${[
      ['THRUST', '1.8 MN'],
      ['FUEL', '71 PCT'],
      ['CHAMBER', '2140 K'],
    ]
      .map(([a, b], i) => `${t(376, 56 + i * 42, a, 15, C.dim)}${t(376, 77 + i * 42, b, 22)}`)
      .join(
        '',
      )}${box(14, 184, 486, 122)}${times(8, (i) => `<path d="M${14 + i * 60.7} 184V306" stroke="${C.faint}" stroke-width="1.400"/>`)}${graph(g, 20, 194, 474, 96, C.ink, 0.2)}${graph(g, 20, 194, 474, 96, C.dim, 0.26)}${t(22, 202, 'TEMP, LAST HOUR', 14, C.dim)}`,
    'amber',
  );
  screen(
    'scope',
    `${times(9, (i) => `<path d="M${i * 64} 0V320M0 ${i * 40}H512" stroke="${C.faint}" stroke-width="1.500"/>`)}${line(
      Array.from({ length: 257 }, (_, i) => [
        i * 2,
        160 + 78 * Math.sin(i * 0.11) * Math.exp(-(((i - 128) / 75) ** 2)) + 12 * Math.sin(i * 0.9),
      ]),
      C.hot,
      3,
    )}${line(
      Array.from({ length: 257 }, (_, i) => [i * 2, 262 + 14 * Math.sin(i * 0.23 + 1)]),
      C.dim,
      2.2,
    )}${t(14, 28, 'CH1 2.0 MV', 17)}${t(498, 28, '4.1 GHZ', 17, C.ink, 'end')}`,
    'green',
  );
  screen(
    'comms',
    `${head('SIGNALS', 'LISTENING')}${[
      ['2041', 'FORT MARROW', 'WEATHER, TRAFFIC'],
      ['1958', 'TUG 7', 'ASKS FOR WATER'],
      ['1922', 'TAMSIN', 'MAIL FOR ELEVEN'],
      ['1840', 'UNKNOWN', 'CARRIER ONLY. NO VOICE'],
      ['1715', 'HALVARD 12', 'ROUTINE. TOO ROUTINE'],
      ['1631', 'FORT MARROW', 'ORDERS. CAPTAIN’S EYES'],
    ]
      .map(
        ([a, b, c], i) =>
          `${t(14, 56 + i * 32, a, 18, C.dim)}${i === 3 ? alert(70, 56 + i * 32, b, 18, 80) : t(74, 56 + i * 32, b, 18)}${t(214, 56 + i * 32, c, 18, i === 3 ? C.hot : C.ink)}`,
      )
      .join(
        '',
      )}<path d="M8 238H504" stroke="${C.dim}" stroke-width="1.600"/>${graph(g, 12, 246, 488, 62, C.ink, 0.36)}`,
    'pale',
  );
  screen(
    'trace',
    `${head('SPECTRUM', '2–18 GHZ')}${times(62, (i) => {
      const v = Math.max(
        0.05,
        0.16 +
          0.7 * Math.exp(-(((i - 21) / 3.2) ** 2)) +
          0.42 * Math.exp(-(((i - 44) / 5) ** 2)) +
          g.range(-0.05, 0.1),
      );
      return `<rect x="${(12 + i * 7.9).toFixed(1)}" y="${(302 - v * 240).toFixed(1)}" width="4.500" height="${(v * 240).toFixed(1)}" fill="${v > 0.6 ? C.hot : C.line}"/>`;
    })}<path d="M8 190H504" stroke="${C.dim}" stroke-width="1.600" stroke-dasharray="6 6"/>`,
    'green',
  );
  screen(
    'mail',
    `${head('MESSAGES', '3 NEW')}${[
      ['PURSER', 'YOUR ACCOUNT, AGAIN'],
      ['HOME', 'THE GARDEN CAME UP'],
      ['STORES', 'SIGN FOR THE TAPE'],
      ['DOCK 9', 'INVOICE 4417'],
      ['HOME', 'ARE YOU EATING?'],
      ['FLEET', 'LEAVE: NOT APPROVED'],
    ]
      .map(
        ([a, b], i) =>
          `${i < 3 ? alert(14, 62 + i * 42, 'NEW', 16, 34) : ''}${t(60, 62 + i * 42, a, 19, C.dim)}${t(156, 62 + i * 42, b, 19)}`,
      )
      .join('')}`,
    'pale',
  );
  screen(
    'text',
    `${head('LOG', 'PAGE 4')}${[
      '0012 COURSE 041 SPEED 3.2',
      '0100 ROUNDS CORRECT',
      '0147 PUMP 2 PRESSURE LOW. OST CALLED',
      '0210 PUMP 2 PRESSURE NORMAL',
      '0300 ROUNDS CORRECT',
      '0322 CARRIER ON 8.4 GHZ. NO VOICE',
      '0323 CARRIER GONE',
      '0400 WATCH RELIEVED. B TO C',
      '0500 ROUNDS CORRECT',
      '0541 GALLEY ASKS FOR HOT WATER',
      '0600 LIGHTS',
    ]
      .map((s, i) => t(14, 54 + i * 24, s, 17, i === 5 ? C.hot : C.ink))
      .join('')}<rect x="14" y="306" width="10" height="4" fill="${C.hot}"/>`,
    'pale',
  );
  screen(
    'weapons',
    `${head('MAIN BATTERY', 'SAFE')}<g transform="translate(20 66)"><rect y="22" width="420" height="30" fill="none" stroke="${C.ink}" stroke-width="2.200"/>${times(14, (i) => `<rect x="${14 + i * 28}" y="10" width="14" height="54" fill="${i < 10 ? C.dim : '#0b0b0b'}" stroke="${C.ink}" stroke-width="2"/>`)}<rect x="446" y="12" width="26" height="50" fill="none" stroke="${C.ink}" stroke-width="2.200"/></g>${t(22, 164, 'CHARGE', 18, C.dim)}${bar(100, 150, 340, 16, 0.72)}${t(492, 164, '72', 19, C.ink, 'end')}${[
      ['BREECH', 'CLOSED'],
      ['SLUG', 'NONE'],
      ['RAILS', '38 C'],
      ['KEY', 'OUT'],
    ]
      .map(
        ([a, b], i) =>
          `${box(24 + i * 118, 200, 110, 88)}${t(79 + i * 118, 226, a, 17, C.dim, 'middle')}${t(79 + i * 118, 266, b, 27, i === 3 ? C.hot : C.ink, 'middle')}`,
      )
      .join('')}`,
    'green',
  );
  screen(
    'turrets',
    `${head('POINT DEFENCE', 'HOLD FIRE')}${[0, 1]
      .map((i) => {
        const x = 130 + i * 252;
        return `${rose(x, 168, [48, 96], 24)}<path d="M${x} 168L${x + 68} 100A96 96 0 0 0 ${x - 45} 83z" fill="${C.dim}" opacity=".38"/><path d="M${x - 24} 168h48M${x} 144v48" stroke="${C.hot}" stroke-width="2.500"/><rect x="${x + 10 - i * 26}" y="${118 + i * 16}" width="9" height="9" fill="${C.hot}"/>${t(x, 296, ['DORSAL', 'VENTRAL'][i], 20, C.ink, 'middle')}`;
      })
      .join('')}`,
    'green',
  );
  screen(
    'sensors',
    `${head('SENSORS', 'PASSIVE')}<g transform="translate(256 304)">${[70, 140, 210, 260].map((r) => `<path d="M${-r} 0A${r} ${r} 0 0 1 ${r} 0" fill="none" stroke="${C.faint}" stroke-width="2"/>`).join('')}${times(7, (i) => `<path d="M0 0L${(-260 * Math.cos((i * Math.PI) / 6)).toFixed(1)} ${(-260 * Math.sin((i * Math.PI) / 6)).toFixed(1)}" stroke="${C.faint}" stroke-width="1.500"/>`)}<path d="M0 0L118-232A260 260 0 0 1 176-191z" fill="${C.dim}" opacity=".5"/>${times(
      26,
      () => {
        const a = g.range(0.2, 2.9),
          r = g.range(60, 250);
        return `<circle cx="${(r * Math.cos(a)).toFixed(1)}" cy="${(-r * Math.sin(a)).toFixed(1)}" r="${g.range(1.5, 4).toFixed(1)}" fill="${C.ink}" opacity="${g.range(0.3, 1).toFixed(2)}"/>`;
      },
    )}<circle cx="116" cy="-150" r="12" fill="none" stroke="${C.hot}" stroke-width="3"/></g>`,
    'green',
  );
  // The chart on the plotting table: looked down on, so everything is big.
  screen(
    'plot',
    `${rose(256, 160, [52, 104, 152], 36)}${dots(g, 90, 300, 500, 170, 300, 3)}<path d="M20 292Q140 230 256 160T486 40" fill="none" stroke="${C.ink}" stroke-width="3" stroke-dasharray="12 8"/>${own(256, 160, 56)}${contact(348, 92, '01', C.hot, -26, 18)}${contact(150, 226, '02', C.ink, 24, 4)}${contact(388, 240, '03', C.ink)}<path d="M470 0Q430 160 476 320" stroke="${C.hot}" stroke-width="3" stroke-dasharray="4 8" fill="none"/>${t(488, 166, 'LINE', 17, C.ink, 'middle', 'transform="rotate(90 488 160)"')}${t(12, 22, 'RANGE 2000 KM', 17, C.dim)}`,
    'green',
  );
}
// ---- Machinery
{
  const g = rng(2);
  screen(
    'reactor',
    `${head('REACTOR', 'STABLE')}<g transform="translate(128 176)">${[96, 78, 58, 38, 20].map((r, i) => `<ellipse rx="${r}" ry="${(r * 0.9).toFixed(1)}" fill="none" stroke="${[C.dim, C.faint, C.ink, C.ink, C.hot][i]}" stroke-width="${[6, 3, 3, 4, 7][i]}"/>`).join('')}${times(12, (i) => `<rect x="-5" y="-108" width="10" height="14" fill="${C.ink}" transform="rotate(${i * 30})"/>`)}</g>${[
      ['CORE', '104 MK'],
      ['OUTPUT', '412 MW'],
      ['FIELD', '9.8 T'],
      ['COOLANT', '61 C'],
    ]
      .map(
        ([a, b], i) =>
          `${box(256, 42 + i * 67, 244, 58)}${i === 3 ? alert(266, 80 + i * 67, a, 19, 84) : t(270, 80 + i * 67, a, 19, C.dim)}${t(488, 82 + i * 67, b, 29, C.ink, 'end')}`,
      )
      .join('')}`,
    'amber',
  );
  screen(
    'power',
    `${head('POWER', 'BUS A, BUS B CLOSED')}<path d="M60 70V292M452 70V292" stroke="${C.ink}" stroke-width="6"/>${t(60, 58, 'BUS A', 16, C.dim, 'middle')}${t(452, 58, 'BUS B', 16, C.dim, 'middle')}${[
      ['BRIDGE', 0.4],
      ['LIVING', 0.66],
      ['WEAPONS', 0.2],
      ['DRIVE', 0.78],
      ['PUMPS', 0.86],
    ]
      .map(
        ([n, v], i) =>
          `<path d="M60 ${92 + i * 46}H120M392 ${92 + i * 46}H452" stroke="${C.ink}" stroke-width="3"/>${box(120, 74 + i * 46, 272, 36)}${t(130, 98 + i * 46, n, 18)}${bar(222, 86 + i * 46, 118, 13, v)}${t(384, 98 + i * 46, Math.round(v * 100), 18, C.ink, 'end')}`,
      )
      .join('')}`,
    'amber',
  );
  screen(
    'pumps',
    `${head('COOLANT', 'PUMP 2: WATCH')}<path d="M40 90H200V250H360V90H470" fill="none" stroke="${C.ink}" stroke-width="6"/><path d="M40 210H120V140H290V210H470" fill="none" stroke="${C.dim}" stroke-width="6" stroke-dasharray="14 5"/>${[
      [200, 170, '1'],
      [360, 170, '2'],
      [120, 175, '3'],
    ]
      .map(
        ([x, y, n]) =>
          `<circle cx="${x}" cy="${y}" r="27" fill="${n === '2' ? C.hot : '#0b0b0b'}" stroke="${C.ink}" stroke-width="4"/>${t(x, y + 10, n, 28, n === '2' ? '#000' : C.ink, 'middle')}`,
      )
      .join('')}${t(24, 296, 'IN 41 C', 20)}${t(488, 296, 'OUT 61 C', 20, C.hot, 'end')}`,
    'amber',
  );
  screen(
    'air',
    `${head('AIR', 'GOOD')}${[
      ['O2', 0.72, '20.9'],
      ['CO2', 0.24, '0.09'],
      ['HUMID', 0.46, '46'],
      ['TEMP', 0.55, '21 C'],
    ]
      .map(
        ([n, v, s], i) =>
          `${t(24, 80 + i * 64, n, 26, C.dim)}${bar(130, 60 + i * 64, 240, 22, v)}${t(488, 81 + i * 64, s, 30, C.ink, 'end')}`,
      )
      .join('')}`,
    'amber',
  );
  screen(
    'water',
    `${head('WATER', 'LITRES X 100')}${[0.81, 0.64, 0.38].map((v, i) => `${times(12, (k) => `<rect x="${56 + i * 150}" y="${244 - k * 16}" width="98" height="12" fill="${k < v * 12 ? C.ink : C.faint}"/>`)}${box(50 + i * 150, 60, 110, 204)}${t(105 + i * 150, 294, ['FRESH A', 'FRESH B', 'GREY'][i], 19, C.dim, 'middle')}`).join('')}`,
    'amber',
  );
  screen(
    'jump',
    `${head('JUMP DRIVE', 'COLD')}<g transform="translate(170 176)">${[112, 90, 66, 40].map((r, i) => `<circle r="${r}" fill="none" stroke="${i === 1 ? C.ink : C.faint}" stroke-width="${i === 1 ? 4 : 2}"/>`).join('')}${times(16, (i) => `<rect x="-6" y="-121" width="12" height="18" fill="${[4, 9, 10].includes(i) ? '#0b0b0b' : C.ink}" stroke="${C.ink}" stroke-width="2" transform="rotate(${i * 22.5})"/>`)}</g>${[
      ['PHASE ERROR', '0.014'],
      ['COILS READY', '13/16'],
      ['LAST JUMP', '9 DAYS'],
    ]
      .map(([a, b], i) => `${t(320, 82 + i * 78, a, 18, C.dim)}${t(320, 114 + i * 78, b, 30)}`)
      .join('')}`,
    'amber',
  );
  screen(
    'damage',
    `${head('DAMAGE CONTROL', 'ALL SHUT')}${[1, 2, 3, 4].map((d, i) => `${t(14, 86 + i * 68, d, 34, C.dim)}${times(10, (k) => `<rect x="${46 + k * 46}" y="${46 + i * 68}" width="38" height="50" fill="${(i * 10 + k) % 17 === 5 ? C.hot : 'none'}" stroke="${C.ink}" stroke-width="2.200"/>`)}`).join('')}`,
    'amber',
  );
  screen('temp', `${t(256, 206, '78', 200, C.hot, 'middle')}${t(256, 286, 'HOLDING', 44, C.dim, 'middle')}`, 'amber'); // prettier-ignore
  screen('cold', `${t(256, 206, '-18', 200, C.hot, 'middle')}${t(256, 286, 'FREEZER', 44, C.dim, 'middle')}`, 'pale'); // prettier-ignore
  screen(
    'print',
    `${head('FABRICATOR', 'JOB 114')}<g transform="translate(150 190)" stroke="${C.ink}" fill="none" stroke-width="2.500"><path d="M0-90L86-45V45L0 90-86 45V-45z"/><path d="M0 0V90M0 0L86-45M0 0L-86-45"/>${times(5, (i) => `<path d="M-86 ${45 - i * 14}L0 ${90 - i * 14}L86 ${45 - i * 14}" opacity=".5"/>`)}</g>${t(290, 100, 'BRACKET, PUMP', 22)}${t(290, 130, '2 OF 6', 20, C.dim)}${bar(290, 154, 200, 16, 0.62)}${t(290, 206, '18 MIN LEFT', 20)}`,
    'amber',
  );
  void g;
}
// ---- Living
{
  const g = rng(3);
  screen('washer', `${t(256, 180, '0:24', 180, C.hot, 'middle')}${bar(60, 226, 392, 24, 0.6)}${t(256, 298, 'WARM. RINSE', 38, C.dim, 'middle')}`); // prettier-ignore
  screen('dryer', `${t(256, 180, '1:05', 180, C.hot, 'middle')}${bar(60, 226, 392, 24, 0.3)}${t(256, 298, 'HOT. DRY', 38, C.dim, 'middle')}`); // prettier-ignore
  const pulse = Array.from({ length: 257 }, (_, i) => {
    const k = (i % 64) / 64;
    const y =
      k < 0.1
        ? 6 * Math.sin(k * 31)
        : k > 0.2 && k < 0.24
          ? 14
          : k >= 0.24 && k < 0.28
            ? -62
            : k >= 0.28 && k < 0.32
              ? 26
              : k > 0.45 && k < 0.6
                ? -13 * Math.sin((k - 0.45) * 21)
                : 0;
    return [i * 1.45, 74 + y];
  });
  screen(
    'vitals',
    `${line(pulse, C.hot, 3.5)}${line(
      Array.from({ length: 190 }, (_, i) => [
        i * 2,
        178 + 26 * Math.sin(i * 0.17) * (0.7 + 0.3 * Math.sin(i * 0.034)),
      ]),
      C.ink,
      3.2,
    )}${line(
      Array.from({ length: 190 }, (_, i) => [i * 2, 268 + 16 * Math.sin(i * 0.09)]),
      C.dim,
      3.2,
    )}${t(498, 94, '68', 84, C.hot, 'end')}${t(498, 200, '98', 84, C.ink, 'end')}${t(498, 296, '36.8', 58, C.ink, 'end')}<path d="M386 14V306" stroke="${C.faint}" stroke-width="2"/>`,
    'green',
  );
  screen(
    'scan',
    `${head('SCANNER', 'READY')}<g transform="translate(150 175)" fill="none" stroke="${C.ink}" stroke-width="3"><circle cy="-92" r="24"/><path d="M-10-66v10q-46 6 -50 26l-14 84h20l12-60v30l-4 88h24l10-70 10 70h24l-4-88v-30l12 60h20l-14-84q-4-20 -50-26v-10"/><path d="M-26-30q26 10 52 0M-24-16q24 9 48 0"/></g>${['HEART', 'LUNGS', 'LIVER', 'BONE', 'BLOOD', 'HEAD', 'BACK'].map((s, i) => `${t(300, 70 + i * 34, s, 20, C.dim)}${s === 'BACK' ? alert(440, 70 + i * 34, 'ASK', 19, 42) : t(482, 70 + i * 34, 'OK', 20, C.ink, 'end')}`).join('')}`,
    'pale',
  );
  screen(
    'xray',
    `<g transform="translate(256 170)" fill="none" stroke="${C.ink}" stroke-width="7" opacity=".85"><path d="M0-130V140" stroke-width="16" stroke-dasharray="13 5"/>${times(7, (i) => `<path d="M-8 ${-96 + i * 26}q-${74 + i * 5} 0 -${86 + i * 4} ${44}M8 ${-96 + i * 26}q${74 + i * 5} 0 ${86 + i * 4} ${44}"/>`)}<path d="M-6-126L-126-146M6-126L126-146" stroke-width="9"/></g>`,
    'pale',
  );
  screen(
    'keypad',
    `${times(12, (i) => `<rect x="${106 + (i % 3) * 104}" y="${14 + Math.floor(i / 3) * 76}" width="92" height="66" fill="none" stroke="${C.ink}" stroke-width="3"/>${t(152 + (i % 3) * 104, 62 + Math.floor(i / 3) * 76, ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'C', '0', 'E'][i], 44, C.ink, 'middle')}`)}`,
    'amber',
  );
  screen(
    'gym',
    `${t(24, 56, 'TIME', 26, C.dim)}${t(24, 124, '18:42', 78)}${t(290, 56, 'KM', 26, C.dim)}${t(290, 124, '3.61', 78)}${times(24, (i) => `<rect x="${20 + i * 20}" y="${(270 - 90 * Math.abs(Math.sin(i * 0.37))).toFixed(0)}" width="14" height="${(12 + 90 * Math.abs(Math.sin(i * 0.37))).toFixed(0)}" fill="${i === 13 ? C.hot : C.dim}"/>`)}${t(24, 312, 'HILLS 4', 24, C.ink)}`,
    'amber',
  );
  screen('suit', `${t(256, 120, 'O2 100', 100, C.hot, 'middle')}${t(256, 212, 'SEALS OK', 72, C.ink, 'middle')}${bar(60, 252, 392, 26, 1)}`, 'green'); // prettier-ignore
  screen(
    'airlock',
    `${head('AIRLOCK', 'SEALED')}${[
      ['INSIDE', '1.00'],
      ['CHAMBER', '1.00'],
      ['OUTSIDE', '0.00'],
    ]
      .map(
        ([a, b], i) =>
          `${box(24, 46 + i * 90, 464, 78)}${i === 2 ? alert(38, 98 + i * 90, a, 34, 168) : t(44, 98 + i * 90, a, 34, C.dim)}${t(468, 102 + i * 90, b, 50, C.ink, 'end')}`,
      )
      .join('')}`,
    'amber',
  );
  screen(
    'tablet',
    `${head('PLAN OF THE DAY', 'SECTION B')}${[
      ['0400', 'ON WATCH'],
      ['0800', 'BREAKFAST. SLEEP'],
      ['1300', 'WORK PARTY, DECK 3'],
      ['1530', 'DRILL. NOT ANNOUNCED'],
      ['1600', 'ON WATCH'],
      ['2000', 'OFF'],
    ]
      .map(
        ([a, b], i) =>
          `${t(22, 66 + i * 44, a, 23, C.dim)}${t(104, 66 + i * 44, b, 23, i === 3 ? C.hot : C.ink)}`,
      )
      .join('')}`,
    'pale',
  );
  screen(
    'book',
    `${head('MANUAL 4417-B', '9-14')}${[
      'COOLANT PUMP, TYPE 4. SEAL, REMOVAL OF.',
      '1  STOP THE PUMP. TAG THE SWITCH.',
      '2  SHUT VALVES 6 AND 7. TAG THEM.',
      '3  WAIT UNTIL THE CASING IS COLD.',
      '4  TAKE OUT TWELVE BOLTS, CROSSWISE.',
      '5  LIFT THE COVER. DO NOT PRISE IT.',
      '6  THE OLD SEAL WILL TEAR. THAT IS ALL',
      '   RIGHT. THE NEW ONE MUST NOT.',
      'SEE 9-15 FOR WHAT GOES WRONG.',
    ]
      .map((s, i) => t(14, 60 + i * 29, s, 19, i ? C.ink : C.hot))
      .join('')}`,
    'pale',
  );
  screen(
    'tv:1',
    `<rect width="512" height="320" fill="#1c1c1c"/><path d="M0 230q130-60 256-24t256-30v144H0z" fill="#3a3a3a"/><path d="M0 262q160-40 300-10t212-20v88H0z" fill="#262626"/><circle cx="350" cy="120" r="46" fill="#a8a8a8"/><path d="M196 320q-6-96 26-112q28-10 34 16q10 40 8 96z" fill="#060606"/><circle cx="230" cy="190" r="23" fill="#060606"/><path d="M286 320q-2-80 20-92q22-8 28 14q8 36 6 78z" fill="#060606"/><circle cx="312" cy="212" r="19" fill="#060606"/>${t(256, 304, 'WE COULD ALWAYS GO BACK.', 24, C.hot, 'middle')}`,
    'pale',
  );
  screen(
    'tv:2',
    `<rect width="512" height="320" fill="#202020"/>${times(9, (i) => `<path d="M${i * 64} 0V210" stroke="#343434" stroke-width="20"/>`)}<path d="M176 320q-6-120 40-140q40-14 80 0q46 20 40 140z" fill="#5a5a5a"/><path d="M232 176h48v26q-24 14-48 0z" fill="#9a9a9a"/><ellipse cx="256" cy="136" rx="37" ry="47" fill="#a4a4a4"/><path d="M217 130q-4-54 39-54t39 54q-12-28-39-28t-39 28z" fill="#1c1c1c"/><path d="M243 132h6M263 132h6M246 162h20" stroke="#303030" stroke-width="4"/><path d="M196 214l24-20M316 214l-24-20" stroke="#c0c0c0" stroke-width="7"/><rect y="250" width="512" height="70" fill="#0a0a0a"/>${t(18, 280, 'FLEET BROADCAST', 24, C.hot)}${t(18, 306, 'TALKS AT HALVARD DEEP ENTER A THIRD WEEK', 20)}`,
    'pale',
  );
  screen(
    'brief',
    `${head('PATROL ORDER 31', 'FORT MARROW TO THE BELT')}${dots(g, 60, 230, 370, 140, 200, 3)}<rect x="70" y="230" width="20" height="20" fill="none" stroke="${C.ink}" stroke-width="3"/><path d="M80 240Q170 90 300 170T460 80" stroke="${C.ink}" stroke-width="3.500" stroke-dasharray="12 8" fill="none"/>${contact(460, 80, '')}${t(80, 274, 'FORT MARROW', 18, C.ink, 'middle')}${t(300, 226, 'THE BELT', 18, C.ink, 'middle')}${t(460, 62, 'TAMSIN', 18, C.ink, 'middle')}${t(20, 308, 'SHOW THE FLAG. INSPECT TRAFFIC. DO NOT PROVOKE.', 19, C.hot)}`,
    'green',
  );
  screen(
    'ship',
    `${head('THE SHIP', 'STATE AT 0600')}${profile('none', 16, 56, 4.8, `stroke="${C.ink}" stroke-width=".55"`)}${[
      [10.5, 2, 84],
      [7, -4, 92],
      [3.5, -4, 92],
      [0, 6, 90],
    ]
      .map(
        ([up, from, to]) =>
          `<path d="M${16 + along(from) * 4.8} ${56 + down(up) * 4.8}H${16 + along(to) * 4.8}" stroke="${C.dim}" stroke-width="1.600"/>`,
      )
      .join('')}${[
      ['ABOARD', '100'],
      ['WATCH', '31'],
      ['ASLEEP', '28'],
      ['SICK', '1'],
    ]
      .map(([a, b], i) => `${t(26 + i * 122, 226, a, 20, C.dim)}${t(26 + i * 122, 282, b, 54)}`)
      .join('')}`,
    'pale',
  );
  screen('locked', `${t(256, 150, 'LOCKED', 60, C.ink, 'middle')}${t(256, 206, 'ENTER SERVICE NUMBER', 28, C.dim, 'middle')}<rect x="150" y="232" width="212" height="34" fill="none" stroke="${C.dim}" stroke-width="2.500"/><rect x="158" y="239" width="14" height="20" fill="${C.hot}"/>`); // prettier-ignore
  // On the bigger sets in passages and messes: who is on watch, and what comes next.
  screen(
    'watch',
    `${head('SECTION B HAS THE WATCH', 'CONDITION 3')}${[
      ['NOW', '0400–0800', 'SECTION B'],
      ['NEXT', '0800–1200', 'SECTION C'],
      ['THEN', '1200–1600', 'SECTION A'],
    ]
      .map(
        ([a, b, c], i) =>
          `${i ? t(16, 76 + i * 46, a, 24, C.dim) : alert(12, 76, a, 24, 52)}${t(104, 76 + i * 46, b, 24)}${t(300, 76 + i * 46, c, 24)}`,
      )
      .join(
        '',
      )}<path d="M8 196H504" stroke="${C.dim}" stroke-width="1.800"/>${t(16, 230, 'SHIP TURNS 1400. SECURE LOOSE GEAR.', 23, C.hot)}${t(16, 262, 'WATER: 90 SECONDS UNTIL FURTHER NOTICE.', 23)}${t(16, 294, 'MAIL CLOSES 1800.', 23)}`,
    'pale',
  );
  // ---- The loader of the main battery, and what the sensors see: nobody looks out of a window.
  const drum = times(14, (i) => {
    const a = Math.PI + (i * 2 * Math.PI) / 14;
    const x = 150 + 96 * Math.cos(a),
      y = 178 + 96 * Math.sin(a);
    return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="15" fill="${i === 9 ? 'none' : i ? C.dim : C.hot}" stroke="${C.ink}" stroke-width="2.400"/>`;
  });
  screen(
    'loader',
    `${head('LOADER', 'AUTOMATIC')}<circle cx="150" cy="178" r="122" fill="none" stroke="${C.dim}" stroke-width="2"/><circle cx="150" cy="178" r="66" fill="none" stroke="${C.dim}" stroke-width="2"/><circle cx="150" cy="178" r="20" fill="none" stroke="${C.ink}" stroke-width="3"/>${drum}<path d="M8 178H34M20 170l16 8-16 8" stroke="${C.hot}" stroke-width="3" fill="none"/>${[
      ['DRUM', '13/14'],
      ['MAGAZINE', '46'],
      ['RAM', 'HOME'],
      ['BREECH', 'SHUT'],
      ['CYCLE', '14 S'],
    ]
      .map(
        ([a, b], i) =>
          `${t(300, 74 + i * 42, a, 19, C.dim)}${t(500, 74 + i * 42, b, 22, C.ink, 'end')}`,
      )
      .join('')}${alert(300, 290, 'NOBODY INSIDE THE RAIL', 17, 200)}`,
    'amber',
  );
  const s = rng(61);
  screen(
    'optics',
    `${dots(s, 90, 0, 512, 34, 316, 1.6)}${head('LONG LENS', '40 X')}<g transform="translate(138 118) scale(2.3) rotate(6 50 20)"><path d="M0 16l10-9h14l4-5h10v5h40V3h12v24H78v-4H38v5H28l-4-4H8z" fill="#7a7a7a"/><path d="M40 7v16M50 7v16M60 7v16M70 7v16" stroke="#2c2c2c" stroke-width="1.600"/><path d="M90 6l8 2v6l-8-1zM90 18l8-1v6l-8 2z" fill="#a8a8a8"/><path d="M10 7h14l4-5h10v2H29l-4 5H11z" fill="#c8c8c8"/></g><path d="M100 84v-20h24M412 84v-20h-24M100 236v20h24M412 236v20h-24" fill="none" stroke="${C.hot}" stroke-width="3"/><path d="M256 60v18M256 242v18M86 160h18M408 160h18" stroke="${C.ink}" stroke-width="2"/>${t(12, 288, 'RANGE 412 KM', 20)}${t(12, 311, 'CLOSING 0.3', 17, C.dim)}${t(500, 288, 'LENGTH 86 M', 20, C.ink, 'end')}${t(500, 311, 'LAMPS: SOME', 17, C.dim, 'end')}`,
    'pale',
  );
  const warm = [96, 74, 54, 36, 20]
    .map(
      (r, i) =>
        `<path d="M${330 - r * 0.2} ${168 - r * 0.62}q${r} ${r * 0.1} ${r * 0.9} ${r * 0.66}t-${r * 1.3} ${r * 0.62}q-${r * 0.9}-${r * 0.1}-${r * 0.8}-${r * 0.7}t${r * 1.2}-${r * 0.58}z" fill="${['#1c1c1c', '#3c3c3c', '#6c6c6c', '#a8a8a8', '#ffffff'][i]}"/>`,
    )
    .join('');
  screen(
    'heat',
    `${head('HEAT', 'PASSIVE')}<path d="M110 150q30-26 90-24h96v72h-96q-66 4-90-20z" fill="#222" stroke="${C.dim}" stroke-width="1.600"/><path d="M170 138h70v48h-70z" fill="#4c4c4c"/><path d="M186 148h30v26h-30z" fill="#8a8a8a"/>${warm}${times(12, (i) => `<rect x="478" y="${50 + i * 18}" width="18" height="16" fill="hsl(0 0% ${100 - i * 8}%)"/>`)}${t(470, 64, '900 K', 15, C.ink, 'end')}${t(470, 262, '40 K', 15, C.ink, 'end')}<path d="M201 186v64" stroke="${C.ink}" stroke-width="2"/>${t(201, 270, 'SOMEBODY LIVES HERE', 18, C.ink, 'middle')}${t(12, 311, 'DRIVE COOLING SINCE 0412', 17, C.dim)}`,
    'amber',
  );
  screen(
    'ladar',
    `${head('LADAR', 'ONE SWEEP A MINUTE')}${times(520, () => {
      const a = s.range(0, Math.PI * 2),
        b = s.range(-1, 1),
        r = 84 + 16 * Math.sin(3 * a) + 10 * Math.cos(5 * a + b);
      const x = 190 + r * 1.35 * Math.cos(a) * Math.sqrt(1 - b * b),
        y = 178 + r * b * 0.98 + 14 * Math.sin(a);
      const near = Math.sin(a) > 0;
      return `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${near ? 3 : 2}" height="${near ? 3 : 2}" fill="${near ? C.ink : C.faint}"/>`;
    })}<path d="M190 178L356 96" stroke="${C.dim}" stroke-width="2"/>${t(362, 94, 'ROCK 118', 20, C.hot)}${[
      ['LONG', '640 M'],
      ['TURNS', '4 H 12'],
      ['MISSES BY', '31 KM'],
    ]
      .map(([a, b], i) => `${t(372, 150 + i * 52, a, 16, C.dim)}${t(372, 172 + i * 52, b, 22)}`)
      .join('')}`,
    'green',
  );
  const dip = (x, y) => {
    const d = Math.hypot((x - 170) / 120, (y - 190) / 70),
      e = Math.hypot((x - 380) / 46, (y - 130) / 30);
    return y + 66 / (0.6 + d * d) + 20 / (0.6 + e * e);
  };
  screen(
    'gravity',
    `${times(11, (i) =>
      line(
        Array.from({ length: 33 }, (_, k) => [k * 16, dip(k * 16, 40 + i * 22)]),
        i % 5 ? C.dim : C.ink,
        1.8,
      ),
    )}${times(17, (i) =>
      line(
        Array.from({ length: 23 }, (_, k) => [i * 32, dip(i * 32, 40 + k * 10)]),
        C.faint,
        1.6,
      ),
    )}<rect width="512" height="32" fill="#050505"/>${head('MASS', 'NO JUMP INSIDE THE LINE')}<ellipse cx="170" cy="232" rx="150" ry="62" fill="none" stroke="${C.hot}" stroke-width="2.500" stroke-dasharray="9 7"/>${t(170, 304, 'MARROW', 20, C.hot, 'middle')}${t(380, 208, 'ROCK 118', 16, C.ink, 'middle')}${own(292, 104, 60)}`,
    'green',
  );
}
export default items;
