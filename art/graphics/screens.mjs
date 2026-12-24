// What the ship's screens show. Each is 512 x 320, drawn as light on a dark panel.
import { area, line, profile, ridge, rng, svg, times } from './lib.mjs';

const items = [];
const W = 512,
  H = 320;
const C = {
  ink: '#cfe6e4',
  dim: '#5f8086',
  faint: '#1d3338',
  teal: '#5fd6c4',
  blue: '#6fb4e8',
  amber: '#f2b35a',
  red: '#f0654a',
  green: '#86d98a',
  panel: '#0a161b',
};
const add = (id, html) => items.push({ id, html });
const t = (x, y, s, size = 15, c = C.ink, a = 'start', extra = '') =>
  `<text x="${x}" y="${y}" font-family="Barlow Condensed" font-weight="600" font-size="${size}" fill="${c}" text-anchor="${a}" ${extra}>${s}</text>`;
const m = (x, y, s, size = 13, c = C.ink, a = 'start') =>
  `<text x="${x}" y="${y}" font-family="Plex Mono" font-weight="500" font-size="${size}" fill="${c}" text-anchor="${a}">${s}</text>`;
const box = (x, y, w, h, c = C.panel, s = C.faint, r = 5) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" stroke="${s}" stroke-width="1.500"/>`;
const head = (title, right = '', c = C.teal) =>
  `<rect width="${W}" height="30" fill="#0f2228"/><rect width="7" height="30" fill="${c}"/>${t(18, 21, title, 18, C.ink)}${t(W - 12, 21, right, 16, C.dim, 'end')}`;
const bar = (x, y, w, h, v, c) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="#12262c"/><rect x="${x}" y="${y}" width="${w * v}" height="${h}" rx="2" fill="${c}"/>`;
const screen = (id, body, bg = '#050d10') =>
  add(id, svg(W, H, `<rect width="${W}" height="${H}" fill="${bg}"/>${body}`));
const graph = (g, x, y, w, h, c, amp = 0.3, fill = true) => {
  const p = ridge(g, w, 0, h * amp, 4).map(([a, b]) => [
    x + Math.min(a, w),
    y + h / 2 + Math.max(-h / 2, Math.min(h / 2, b)),
  ]);
  return `${fill ? `<path d="M${p.map((q) => q.map((v) => v.toFixed(1)).join(' ')).join('L')}V${y + h}H${x}Z" fill="${c}" opacity=".14"/>` : ''}${line(p, c, 2)}`;
};

// ---- Bridge and combat centre
{
  const g = rng(1);
  screen(
    'nav',
    `${times(60, () => `<circle cx="${g.range(0, W)}" cy="${g.range(30, H)}" r="${g.range(0.4, 1.3)}" fill="#8fb0b8"/>`)}${[60, 112, 168, 232].map((r) => `<circle cx="215" cy="185" r="${r}" fill="none" stroke="${C.faint}" stroke-width="1.500"/>`).join('')}<path d="M215 30V320M0 185H430" stroke="${C.faint}"/><circle cx="70" cy="290" r="62" fill="#1c4a56"/><circle cx="70" cy="290" r="62" fill="none" stroke="${C.blue}" stroke-width="2"/><path d="M-10 214Q140 172 215 185T420 70" fill="none" stroke="${C.teal}" stroke-width="3"/><path d="M300 150T420 70" stroke="${C.teal}" stroke-width="3" stroke-dasharray="7 6" fill="none"/><path d="M206 192l9-22 9 22-9-5z" fill="${C.amber}" transform="rotate(66 215 185)"/><circle cx="414" cy="73" r="6" fill="none" stroke="${C.amber}" stroke-width="2.500"/>${t(424, 98, 'WAYPOINT 3', 13, C.amber, 'end')}${head('COURSE', 'PATROL LEG 1')}${box(400, 118, 104, 192)}${t(412, 140, 'HEADING', 13, C.dim)}${t(412, 166, '041.5°', 27)}${t(412, 192, 'SPEED', 13, C.dim)}${t(412, 218, '3.2 km/s', 25)}${t(412, 244, 'ARRIVAL', 13, C.dim)}${t(412, 270, '6 h 40 m', 25, C.teal)}${t(412, 298, 'ON COURSE', 17, C.green)}`,
  );
  screen(
    'nav2',
    `${head('NEAR SPACE', '5 000 km')}${times(110, () => {
      const x = g.range(150, 480),
        y = 60 + g.range(0, 200) * (0.4 + (x / 480) * 0.6);
      return `<circle cx="${x}" cy="${y}" r="${g.range(0.8, 3.6)}" fill="#7a6a50"/>`;
    })}<circle cx="120" cy="300" r="112" fill="#1a3f4a"/><circle cx="120" cy="300" r="112" fill="none" stroke="${C.blue}" stroke-width="2"/>${t(120, 270, 'MARROW', 18, C.blue, 'middle')}<path d="M40 60Q180 130 260 120T500 200" stroke="${C.teal}" stroke-width="3" fill="none"/><path d="M232 126l8-18 8 18-8-4z" fill="${C.amber}" transform="rotate(84 240 118)"/>${[
      [330, 90, 'TUG 7'],
      [420, 240, 'ORE BUOY'],
      [300, 220, 'WRECK?'],
    ]
      .map(
        ([x, y, n]) =>
          `<rect x="${x - 6}" y="${y - 6}" width="12" height="12" fill="none" stroke="${C.ink}" stroke-width="2" transform="rotate(45 ${x} ${y})"/>${t(x + 13, y + 5, n, 14, C.ink)}`,
      )
      .join('')}`,
  );
  screen(
    'tactical',
    `${head('TACTICAL PLOT', 'WEAPONS SAFE', C.amber)}<g transform="translate(200 178)">${[45, 90, 135].map((r) => `<circle r="${r}" fill="none" stroke="${C.faint}" stroke-width="1.500"/>`).join('')}${times(12, (i) => `<path d="M0-135V-126" stroke="${C.dim}" stroke-width="2" transform="rotate(${i * 30})"/>`)}<path d="M0 0L84-106A135 135 0 0 1 120-62Z" fill="${C.teal}" opacity=".16"/><path d="M-6 8L0-10 6 8 0 4z" fill="${C.teal}"/><path d="M58-70l9 9-9 9-9-9z" fill="none" stroke="${C.amber}" stroke-width="2.500"/><path d="M58-61l-26 24" stroke="${C.amber}" stroke-width="1.500" stroke-dasharray="4 4"/><path d="M-80 40l9 9-9 9-9-9z" fill="none" stroke="${C.green}" stroke-width="2.500"/><path d="M-30 98l9 9-9 9-9-9z" fill="none" stroke="${C.green}" stroke-width="2.500"/></g>${box(356, 42, 146, 268)}${t(368, 64, 'CONTACT 01', 17, C.amber)}${t(368, 86, 'Hauler, drifting', 15)}${t(368, 106, '412 km · closing', 15, C.dim)}<path d="M368 118h122" stroke="${C.faint}"/>${t(368, 142, 'CONTACT 02', 17, C.green)}${t(368, 162, 'Mining tug', 15)}<path d="M368 176h122" stroke="${C.faint}"/>${t(368, 200, 'RAILGUN', 14, C.dim)}${t(490, 200, 'COLD', 15, C.ink, 'end')}${t(368, 226, 'MISSILES', 14, C.dim)}${t(490, 226, '8 / 8', 15, C.ink, 'end')}${t(368, 252, 'POINT DEFENCE', 14, C.dim)}${t(490, 252, 'HOLD', 15, C.ink, 'end')}${bar(368, 276, 122, 9, 0.72, C.teal)}${t(368, 302, 'CAPACITORS 72%', 13, C.dim)}`,
  );
  const rows = [
    ['HULL', 0.94, C.green],
    ['ENGINES', 0.81, C.green],
    ['SENSORS', 0.97, C.green],
    ['LIFE SUPPORT', 0.88, C.green],
    ['COOLANT', 0.52, C.amber],
    ['WEAPONS', 0.9, C.green],
  ];
  screen(
    'status',
    `${head('SHIP STATUS', 'CONDITION GREEN', C.green)}${profile('#1d4048', 30, 44, 4.55)}${profile('none', 30, 44, 4.55, `stroke="${C.teal}" stroke-width=".4"`)}<circle cx="372" cy="108" r="10" fill="none" stroke="${C.amber}" stroke-width="3"/>${rows
      .map(([n, v, c], i) => {
        const x = 24 + (i % 2) * 244,
          y = 178 + Math.floor(i / 2) * 47;
        return `${t(x, y, n, 16, C.ink)}${t(x + 218, y, `${Math.round(v * 100)}%`, 16, c, 'end')}${bar(x, y + 8, 218, 9, v, c)}`;
      })
      .join('')}`,
  );
  screen(
    'engines',
    `${head('MAIN DRIVE', 'CRUISE')}${[0, 1, 2]
      .map((i) => {
        const x = 74 + i * 116;
        const v = [0.62, 0.64, 0.41][i];
        const c = i === 2 ? C.amber : C.teal;
        const a = (-210 + 240 * v) * (Math.PI / 180);
        const p = (q, r) => `${x + r * Math.cos(q)} ${112 + r * Math.sin(q)}`;
        const s = (-210 * Math.PI) / 180,
          e = (30 * Math.PI) / 180;
        return `<path d="M${p(s, 44)}A44 44 0 1 1 ${p(e, 44)}" fill="none" stroke="#14292f" stroke-width="11"/><path d="M${p(s, 44)}A44 44 0 ${v > 0.75 ? 1 : 0} 1 ${p(a, 44)}" fill="none" stroke="${c}" stroke-width="11"/>${t(x, 121, `${Math.round(v * 100)}`, 30, c, 'middle')}${t(x, 158, ['PORT', 'STBD', 'TRIM'][i], 14, C.dim, 'middle')}`;
      })
      .join(
        '',
      )}${box(380, 44, 120, 130)}${t(392, 66, 'THRUST', 13, C.dim)}${t(392, 92, '1.8 MN', 25)}${t(392, 118, 'FUEL', 13, C.dim)}${t(392, 144, '71%', 25, C.teal)}${bar(392, 154, 96, 8, 0.71, C.teal)}${box(14, 184, 486, 122)}${graph(g, 20, 194, 474, 96, C.teal, 0.2)}${graph(g, 20, 194, 474, 96, C.amber, 0.12, false)}${t(24, 204, 'TEMPERATURE, LAST HOUR', 13, C.dim)}`,
  );
  screen(
    'scope',
    `${times(9, (i) => `<path d="M${i * 64} 0V320M0 ${i * 40}H512" stroke="#0f2b2a" stroke-width="1.500"/>`)}${line(
      Array.from({ length: 257 }, (_, i) => [
        i * 2,
        160 + 78 * Math.sin(i * 0.11) * Math.exp(-(((i - 128) / 75) ** 2)) + 12 * Math.sin(i * 0.9),
      ]),
      '#7df0b0',
      3,
    )}${line(
      Array.from({ length: 257 }, (_, i) => [i * 2, 250 + 14 * Math.sin(i * 0.23 + 1)]),
      '#3f9a78',
      2,
    )}${m(14, 28, 'CH1 2.0 mV', 16, '#7df0b0')}${m(498, 28, '4.1 GHz', 16, '#7df0b0', 'end')}`,
    '#03100d',
  );
  screen(
    'comms',
    `${head('SIGNALS', 'LISTENING', C.blue)}${[
      ['2041', 'FORT MARROW', 'Weather, traffic, football', C.ink],
      ['1958', 'TUG 7', 'Wants to know if we have eggs', C.ink],
      ['1922', 'TAMSIN', 'Mail for eleven people', C.green],
      ['1840', 'UNKNOWN', 'Carrier only. No voice.', C.amber],
      ['1715', 'HALVARD 12', 'Routine. Too routine?', C.ink],
    ]
      .map(
        ([a, b, c, k], i) =>
          `${i % 2 ? '' : `<rect x="8" y="${42 + i * 44}" width="496" height="42" rx="4" fill="#0a181d"/>`}${m(20, 68 + i * 44, a, 15, C.dim)}${t(82, 68 + i * 44, b, 19, k)}${t(212, 68 + i * 44, c, 16, C.ink)}`,
      )
      .join('')}${graph(g, 12, 266, 488, 44, C.blue, 0.33)}`,
  );
  screen(
    'trace',
    `${head('SPECTRUM', '')}${times(62, (i) => {
      const v = Math.max(
        0.05,
        0.16 +
          0.7 * Math.exp(-(((i - 21) / 3.2) ** 2)) +
          0.42 * Math.exp(-(((i - 44) / 5) ** 2)) +
          g.range(-0.05, 0.1),
      );
      return `<rect x="${12 + i * 7.9}" y="${300 - v * 240}" width="5.500" height="${v * 240}" fill="${v > 0.6 ? C.amber : C.teal}"/>`;
    })}`,
  );
  screen(
    'mail',
    `${head('MESSAGES', '3 NEW')}${[
      ['Purser', 'About the pillow'],
      ['Home', 'Photos of the garden'],
      ['Stores', 'Where did the tape go?'],
      ['Dock 9', 'Your bill'],
      ['Home', 'Are you eating?'],
    ]
      .map(
        ([a, b], i) =>
          `${box(12, 42 + i * 53, 488, 46)}<circle cx="32" cy="${65 + i * 53}" r="6" fill="${i < 3 ? C.amber : C.faint}"/>${t(52, 62 + i * 53, a, 15, C.dim)}${t(52, 81 + i * 53, b, 19)}`,
      )
      .join('')}`,
  );
  screen(
    'text',
    `${head('LOG', '')}${times(12, (i) => `<rect x="16" y="${48 + i * 22}" width="${g.range(180, 470)}" height="8" rx="3" fill="${i === 3 || i === 8 ? C.amber : '#3a5a60'}"/>`)}`,
  );
  screen(
    'weapons',
    `${head('MAIN BATTERY', 'SAFE', C.amber)}<g transform="translate(20 70)"><rect y="22" width="420" height="30" rx="4" fill="#123038" stroke="${C.teal}" stroke-width="2"/>${times(14, (i) => `<rect x="${14 + i * 28}" y="10" width="14" height="54" rx="2" fill="#0f2228" stroke="${i < 10 ? C.teal : C.dim}" stroke-width="2"/>`)}<rect x="440" y="8" width="34" height="58" rx="4" fill="#0f2228" stroke="${C.amber}" stroke-width="2"/></g>${t(24, 172, 'CHARGE', 15, C.dim)}${bar(24, 182, 464, 18, 0.72, C.teal)}${t(488, 172, '72%', 17, C.ink, 'end')}${[
      ['BREECH', 'CLOSED', C.green],
      ['SLUG', 'NONE', C.ink],
      ['RAILS', '38 °C', C.ink],
      ['KEY', 'OUT', C.green],
    ]
      .map(
        ([a, b, c], i) =>
          `${box(24 + i * 118, 220, 110, 78)}${t(79 + i * 118, 246, a, 15, C.dim, 'middle')}${t(79 + i * 118, 280, b, 25, c, 'middle')}`,
      )
      .join('')}`,
  );
  screen(
    'turrets',
    `${head('POINT DEFENCE', 'HOLD FIRE', C.amber)}${[0, 1]
      .map((i) => {
        const x = 130 + i * 252;
        return `<circle cx="${x}" cy="172" r="98" fill="none" stroke="${C.faint}" stroke-width="2"/><circle cx="${x}" cy="172" r="52" fill="none" stroke="${C.faint}" stroke-width="2"/><path d="M${x} 172L${x + 70} 104A98 98 0 0 0 ${x - 46} 86z" fill="${C.teal}" opacity=".18"/><path d="M${x - 22} 172h44M${x} 150v44" stroke="${C.teal}" stroke-width="2.500"/><circle cx="${x + 24 - i * 60}" cy="${128 + i * 30}" r="5" fill="${C.amber}"/>${t(x, 298, ['DORSAL', 'VENTRAL'][i], 18, C.ink, 'middle')}`;
      })
      .join('')}`,
  );
  screen(
    'sensors',
    `${head('SENSORS', 'PASSIVE')}<g transform="translate(256 300)">${[70, 140, 210, 260].map((r) => `<path d="M${-r} 0A${r} ${r} 0 0 1 ${r} 0" fill="none" stroke="${C.faint}" stroke-width="2"/>`).join('')}${times(7, (i) => `<path d="M0 0L${-260 * Math.cos((i * Math.PI) / 6)} ${-260 * Math.sin((i * Math.PI) / 6)}" stroke="${C.faint}"/>`)}<path d="M0 0L150 -212A260 260 0 0 1 196 -170z" fill="${C.teal}" opacity=".35"/>${times(
      22,
      () => {
        const a = g.range(0.2, 2.9),
          r = g.range(60, 250);
        return `<circle cx="${r * Math.cos(a)}" cy="${-r * Math.sin(a)}" r="${g.range(1.5, 4)}" fill="${C.teal}" opacity="${g.range(0.4, 1)}"/>`;
      },
    )}<circle cx="116" cy="-150" r="11" fill="none" stroke="${C.amber}" stroke-width="3"/></g>`,
  );
}
// ---- Machinery
{
  const g = rng(2);
  screen(
    'reactor',
    `${head('REACTOR', 'STABLE', C.green)}<g transform="translate(128 176)">${[96, 78, 58].map((r, i) => `<ellipse rx="${r}" ry="${r * 0.9}" fill="none" stroke="${[C.faint, C.dim, C.teal][i]}" stroke-width="${[10, 3, 3][i]}"/>`).join('')}<ellipse rx="42" ry="38" fill="${C.amber}" opacity=".25"/><ellipse rx="27" ry="24" fill="${C.amber}" opacity=".5"/><ellipse rx="13" ry="12" fill="#ffe7b8"/></g>${[
      ['CORE', '104 M°C', C.ink],
      ['OUTPUT', '412 MW', C.teal],
      ['FIELD', '9.8 T', C.ink],
      ['COOLANT', '61 °C', C.amber],
    ]
      .map(
        ([a, b, c], i) =>
          `${box(256, 44 + i * 66, 244, 58)}${t(270, 80 + i * 66, a, 17, C.dim)}${t(488, 82 + i * 66, b, 27, c, 'end')}`,
      )
      .join('')}`,
  );
  screen(
    'power',
    `${head('POWER', 'BOTH BUSES CLOSED', C.green)}<path d="M60 70V292M452 70V292" stroke="${C.teal}" stroke-width="6"/>${t(60, 58, 'BUS A', 15, C.dim, 'middle')}${t(452, 58, 'BUS B', 15, C.dim, 'middle')}${[
      ['BRIDGE', 0.4],
      ['LIVING', 0.66],
      ['WEAPONS', 0.2],
      ['DRIVE', 0.78],
      ['PUMPS', 0.86],
    ]
      .map(
        ([n, v], i) =>
          `<path d="M60 ${92 + i * 46}H120M392 ${92 + i * 46}H452" stroke="${C.teal}" stroke-width="3"/>${box(120, 74 + i * 46, 272, 36)}${t(132, 98 + i * 46, n, 17)}${bar(222, 87 + i * 46, 120, 11, v, v > 0.8 ? C.amber : C.teal)}${t(382, 98 + i * 46, `${Math.round(v * 100)}%`, 16, C.ink, 'end')}`,
      )
      .join('')}`,
  );
  screen(
    'pumps',
    `${head('COOLANT', 'PUMP 2 WATCH', C.amber)}<path d="M40 90H200V250H360V90H470" fill="none" stroke="${C.blue}" stroke-width="8"/><path d="M40 210H120V140H290V210H470" fill="none" stroke="#a8553a" stroke-width="8"/>${[
      [200, 170, '1', C.green],
      [360, 170, '2', C.amber],
      [120, 175, '3', C.green],
    ]
      .map(
        ([x, y, n, c]) =>
          `<circle cx="${x}" cy="${y}" r="27" fill="#0a181d" stroke="${c}" stroke-width="4"/>${t(x, y + 9, n, 26, c, 'middle')}`,
      )
      .join(
        '',
      )}${t(24, 292, 'IN 41 °C', 18, C.blue)}${t(488, 292, 'OUT 61 °C', 18, '#e08a5a', 'end')}`,
  );
  screen(
    'air',
    `${head('AIR', 'GOOD', C.green)}${[
      ['O₂', 0.72, '20.9%', C.green],
      ['CO₂', 0.24, '0.09%', C.green],
      ['HUMID', 0.46, '46%', C.teal],
      ['TEMP', 0.55, '21 °C', C.teal],
    ]
      .map(
        ([n, v, s, c], i) =>
          `${t(24, 78 + i * 64, n, 25, C.dim)}${bar(120, 60 + i * 64, 250, 22, v, c)}${t(488, 80 + i * 64, s, 28, C.ink, 'end')}`,
      )
      .join('')}`,
  );
  screen(
    'water',
    `${head('WATER', '')}${[0.81, 0.64, 0.38].map((v, i) => `<rect x="${50 + i * 150}" y="60" width="110" height="200" rx="10" fill="#0a181d" stroke="${C.dim}" stroke-width="3"/><rect x="${54 + i * 150}" y="${256 - 192 * v}" width="102" height="${192 * v}" rx="7" fill="${['#3f7fb0', '#3f7fb0', '#7a6a4a'][i]}"/>${t(105 + i * 150, 172, `${Math.round(v * 100)}%`, 32, '#fff', 'middle')}${t(105 + i * 150, 290, ['FRESH A', 'FRESH B', 'GREY'][i], 17, C.dim, 'middle')}`).join('')}`,
  );
  screen(
    'jump',
    `${head('JUMP DRIVE', 'COLD', C.blue)}<g transform="translate(180 176)">${[112, 90, 66, 40].map((r, i) => `<circle r="${r}" fill="none" stroke="${i === 1 ? C.blue : C.faint}" stroke-width="${i === 1 ? 4 : 2}"/>`).join('')}${times(16, (i) => `<rect x="-6" y="-121" width="12" height="18" rx="2" fill="${i % 5 === 3 ? C.amber : C.blue}" opacity="${i % 5 === 3 ? 1 : 0.55}" transform="rotate(${i * 22.5})"/>`)}<circle r="7" fill="${C.blue}"/></g>${t(340, 84, 'PHASE ERROR', 15, C.dim)}${t(340, 116, '0.014', 32, C.green)}${t(340, 152, 'COILS READY', 15, C.dim)}${t(340, 184, '13 / 16', 32, C.amber)}${t(340, 220, 'LAST JUMP', 15, C.dim)}${t(340, 250, '9 days ago', 26)}`,
  );
  screen(
    'damage',
    `${head('DAMAGE CONTROL', 'NO DAMAGE', C.green)}${[1, 2, 3, 4].map((d, i) => `${t(20, 82 + i * 66, d, 32, C.dim)}${times(10, (k) => `<rect x="${50 + k * 45}" y="${50 + i * 66}" width="40" height="${46}" rx="3" fill="#0d2a26" stroke="${(i * 10 + k) % 17 === 5 ? C.amber : C.green}" stroke-width="2"/>`)}`).join('')}`,
  );
  screen(
    'temp',
    `${t(256, 210, '78°', 190, C.amber, 'middle')}${t(256, 280, 'HOLDING', 40, C.dim, 'middle')}`,
  );
  screen(
    'cold',
    `${t(256, 210, '−18°', 170, C.blue, 'middle')}${t(256, 280, 'FREEZER', 40, C.dim, 'middle')}`,
  );
  screen(
    'print',
    `${head('FABRICATOR', 'JOB 114')}<g transform="translate(150 190)" stroke="${C.teal}" fill="none" stroke-width="2.500"><path d="M0-90L86-45V45L0 90-86 45V-45z"/><path d="M0 0V90M0 0L86-45M0 0L-86-45"/>${times(5, (i) => `<path d="M-86 ${45 - i * 14}L0 ${90 - i * 14}L86 ${45 - i * 14}" opacity=".45"/>`)}</g>${t(290, 100, 'Bracket, pump', 24)}${t(290, 130, '2 of 6', 20, C.dim)}${bar(290, 156, 196, 18, 0.63, C.teal)}${t(290, 206, '18 min left', 22, C.ink)}`,
  );
  void g;
}
// ---- Living
{
  const g = rng(3);
  screen(
    'vend',
    `<rect width="512" height="320" fill="#10303a"/>${t(256, 120, 'SNACKS', 110, '#f7e6c4', 'middle')}${t(256, 190, 'one per watch, please', 34, '#8fd4c4', 'middle')}<rect x="106" y="226" width="300" height="60" rx="30" fill="${C.amber}"/>${t(256, 270, 'PRESS A NUMBER', 38, '#23272a', 'middle')}`,
  );
  screen(
    'washer',
    `${t(256, 180, '0:24', 170, C.teal, 'middle')}${bar(60, 226, 392, 24, 0.6, C.teal)}${t(256, 296, 'WARM · RINSE', 36, C.dim, 'middle')}`,
  );
  screen(
    'dryer',
    `${t(256, 180, '1:05', 170, C.amber, 'middle')}${bar(60, 226, 392, 24, 0.3, C.amber)}${t(256, 296, 'HOT · DRY', 36, C.dim, 'middle')}`,
  );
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
    `${line(pulse, C.green, 3.5)}${line(
      Array.from({ length: 190 }, (_, i) => [
        i * 2,
        178 + 26 * Math.sin(i * 0.17) * (0.7 + 0.3 * Math.sin(i * 0.034)),
      ]),
      C.blue,
      3.5,
    )}${line(
      Array.from({ length: 190 }, (_, i) => [i * 2, 268 + 16 * Math.sin(i * 0.09)]),
      C.amber,
      3.5,
    )}${t(494, 94, '68', 78, C.green, 'end')}${t(494, 200, '98', 78, C.blue, 'end')}${t(494, 296, '36.8', 58, C.amber, 'end')}<path d="M386 14V306" stroke="${C.faint}" stroke-width="2"/>`,
  );
  screen(
    'scan',
    `${head('SCANNER', 'READY')}<g transform="translate(150 175)" fill="none" stroke="${C.blue}" stroke-width="3"><circle cy="-92" r="24"/><path d="M-10-66v10q-46 6 -50 26l-14 84h20l12-60v30l-4 88h24l10-70 10 70h24l-4-88v-30l12 60h20l-14-84q-4-20 -50-26v-10"/><path d="M-26-30q26 10 52 0M-24-16q24 9 48 0M-22-2q22 8 44 0" opacity=".6"/></g>${times(8, (i) => `${t(300, 74 + i * 30, ['HEART', 'LUNGS', 'LIVER', 'BONE', 'BLOOD', 'HEAD', 'BACK', 'MOOD'][i], 18, C.dim)}${t(488, 74 + i * 30, i === 6 ? 'ask' : 'ok', 19, i === 6 ? C.amber : C.green, 'end')}`)}`,
  );
  screen(
    'xray',
    `<g transform="translate(256 170)" fill="none" stroke="#cfe6f2" stroke-width="7" opacity=".85"><path d="M0-130V140" stroke-width="16" stroke-dasharray="13 5"/>${times(7, (i) => `<path d="M-8 ${-96 + i * 26}q-${74 + i * 5} 0 -${86 + i * 4} ${44}M8 ${-96 + i * 26}q${74 + i * 5} 0 ${86 + i * 4} ${44}"/>`)}<path d="M-14-122L-130-138M14-122L130-138" stroke-width="10"/></g>`,
    '#0a141c',
  );
  screen(
    'keypad',
    `${times(12, (i) => `<rect x="${106 + (i % 3) * 104}" y="${14 + Math.floor(i / 3) * 76}" width="92" height="66" rx="8" fill="#0d2a30" stroke="${C.teal}" stroke-width="2.500"/>${t(152 + (i % 3) * 104, 62 + Math.floor(i / 3) * 76, ['1', '2', '3', '4', '5', '6', '7', '8', '9', '✕', '0', '↵'][i], 44, C.ink, 'middle')}`)}`,
  );
  screen(
    'door',
    `<rect width="512" height="320" fill="#0a2a20"/>${t(256, 150, 'OPEN', 130, C.green, 'middle')}${t(256, 230, 'touch to close', 44, C.ink, 'middle')}`,
  );
  screen(
    'gym',
    `${t(24, 60, 'TIME', 26, C.dim)}${t(24, 128, '18:42', 78, C.ink)}${t(290, 60, 'DISTANCE', 26, C.dim)}${t(290, 128, '3.61', 78, C.teal)}${graph(g, 20, 160, 472, 120, C.amber, 0.26)}${t(24, 306, 'HILLS, LEVEL 4', 26, C.amber)}`,
  );
  screen(
    'arcade',
    `${times(70, () => `<rect x="${g.int(128) * 4}" y="${g.int(80) * 4}" width="4" height="4" fill="${g.pick(['#fff', '#8fb4e8', '#5a6a8a'])}"/>`)}${times(
      18,
      (i) => {
        const x = 82 + (i % 6) * 60,
          y = 60 + Math.floor(i / 6) * 40;
        return [2, 7, 11].includes(i)
          ? ''
          : `<path d="M${x} ${y + 8}h8v-8h16v8h8v12h-8v8h-4v-8h-8v8h-4v-8h-8z" fill="${['#f0654a', '#f2b35a', '#86d98a'][Math.floor(i / 6)]}"/>`;
      },
    )}<path d="M236 286v-12h8v-8h8v-12h8v12h8v8h8v12z" fill="#6fd6e6"/><rect x="254" y="196" width="4" height="22" fill="#fff"/><rect x="254" y="150" width="4" height="22" fill="#fff"/>${m(16, 28, 'SCORE 048200', 18, '#fff')}${m(496, 28, 'HI 112650 KIT', 18, '#f2b35a', 'end')}`,
    '#05030f',
  );
  screen(
    'marquee',
    `<defs><linearGradient id="mq" x1="0" x2="1"><stop offset="0" stop-color="#f0654a"/><stop offset=".5" stop-color="#f2b35a"/><stop offset="1" stop-color="#d04a8a"/></linearGradient></defs><rect width="512" height="320" fill="url(#mq)"/><text x="256" y="225" font-family="Alfa Slab" font-size="170" text-anchor="middle" fill="#1b1440" textLength="470" lengthAdjust="spacingAndGlyphs">ASTRO</text>`,
  );
  screen(
    'suit',
    `${t(256, 130, 'O₂ 100%', 92, C.green, 'middle')}${t(256, 220, 'SEALS OK', 70, C.ink, 'middle')}${bar(60, 256, 392, 24, 1, C.green)}`,
  );
  screen(
    'airlock',
    `${head('AIRLOCK', 'SEALED', C.green)}${[
      ['INSIDE', '1.00 atm', C.green],
      ['CHAMBER', '1.00 atm', C.green],
      ['OUTSIDE', '0.00', C.red],
    ]
      .map(
        ([a, b, c], i) =>
          `${box(24, 48 + i * 88, 464, 78)}${t(44, 98 + i * 88, a, 32, C.dim)}${t(468, 102 + i * 88, b, 46, c, 'end')}`,
      )
      .join('')}`,
  );
  screen(
    'tablet',
    `${head('TODAY', 'SECTION B')}${[
      ['0800', 'On watch', C.amber],
      ['1200', 'Lunch', C.ink],
      ['1300', 'Fix the thing', C.ink],
      ['1600', 'Off', C.green],
      ['1900', 'Cards. Bring money.', C.ink],
    ]
      .map(
        ([a, b, c], i) =>
          `${m(26, 80 + i * 50, a, 22, C.dim)}${t(110, 81 + i * 50, b, 27, c)}<path d="M20 ${96 + i * 50}H492" stroke="${C.faint}" stroke-width="1.500"/>`,
      )
      .join('')}`,
  );
  screen(
    'book',
    `<rect width="512" height="320" fill="#efe8d6"/>${t(256, 46, 'CHAPTER NINE', 22, '#5a5246', 'middle')}${times(11, (i) => `<rect x="46" y="${74 + i * 21}" width="${i === 4 || i === 10 ? g.range(150, 300) : 420}" height="7" rx="3" fill="#8a8274"/>`)}`,
  );
  screen(
    'tv:1',
    `<defs><linearGradient id="tv1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a4a7a"/><stop offset="1" stop-color="#e8a06a"/></linearGradient></defs><rect width="512" height="320" fill="url(#tv1)"/><circle cx="350" cy="150" r="44" fill="#ffe6b0"/>${area(ridge(g, 520, 210, 22), 320, '#6a4a5a')}${area(ridge(g, 520, 246, 14), 320, '#3a2a3f')}<g fill="#17121c"><path d="M150 320v-92q0-30 26-32q26 2 26 32v92z"/><circle cx="176" cy="176" r="19"/><path d="M212 320v-80q0-24 20-26q20 2 20 26v80z"/><circle cx="232" cy="196" r="15"/></g><rect y="0" width="512" height="26" fill="#000"/><rect y="294" width="512" height="26" fill="#000"/>${t(256, 286, 'We could always go back.', 21, '#fff', 'middle')}`,
  );
  screen(
    'tv:2',
    `<rect width="512" height="320" fill="#2f7a45"/>${times(8, (i) => `<rect x="${i * 64}" width="32" height="320" fill="#2a6e3e"/>`)}<g stroke="#e9f2e6" stroke-width="3" fill="none"><path d="M256 0V320"/><circle cx="256" cy="160" r="54"/><rect x="-4" y="80" width="76" height="160"/><rect x="440" y="80" width="76" height="160"/></g>${times(9, () => `<circle cx="${g.range(40, 470)}" cy="${g.range(50, 290)}" r="7" fill="#f0654a"/>`)}${times(9, () => `<circle cx="${g.range(40, 470)}" cy="${g.range(50, 290)}" r="7" fill="#f4f1e6"/>`)}<rect x="16" y="14" width="190" height="34" rx="5" fill="#10181c"/>${t(28, 38, 'MARROW 2 : 1 TAMSIN', 21, '#fff')}`,
  );
  screen(
    'brief',
    `${head('PATROL', 'FORT MARROW – THE BELT')}<circle cx="80" cy="240" r="12" fill="${C.teal}"/><path d="M80 240Q170 90 300 170T460 80" stroke="${C.teal}" stroke-width="4" stroke-dasharray="10 8" fill="none"/>${times(50, () => `<circle cx="${300 + g.range(-70, 70)}" cy="${170 + g.range(-30, 30)}" r="${g.range(1, 4)}" fill="#7a6a50"/>`)}<circle cx="460" cy="80" r="12" fill="${C.amber}"/>${t(80, 276, 'FORT MARROW', 18, C.ink, 'middle')}${t(300, 226, 'THE BELT', 18, C.ink, 'middle')}${t(460, 56, 'TAMSIN', 18, C.amber, 'middle')}`,
  );
  screen(
    'ship',
    `${head('THE SHIP', 'SECTION')}${profile('none', 16, 60, 4.8, `stroke="${C.teal}" stroke-width=".55"`)}${[0, 1, 2, 3].map((i) => `<path d="M${60 + i * 10} ${86 + i * 17}H${430}" stroke="${C.dim}" stroke-width="1.500"/>`).join('')}${[
      [120, 95],
      [200, 112],
      [300, 129],
      [370, 112],
    ]
      .map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5" fill="${C.amber}"/>`)
      .join('')}${[
      ['ABOARD', '100'],
      ['ON WATCH', '31'],
      ['ASLEEP', '28'],
      ['SICK', '1'],
    ]
      .map(
        ([a, b], i) =>
          `${t(26 + i * 122, 232, a, 17, C.dim)}${t(26 + i * 122, 282, b, 48, i === 3 ? C.amber : C.ink)}`,
      )
      .join('')}`,
  );
  screen(
    'locked',
    `<rect width="512" height="320" fill="#0a161b"/><circle cx="256" cy="126" r="44" fill="none" stroke="${C.dim}" stroke-width="6"/><rect x="216" y="126" width="80" height="62" rx="8" fill="${C.dim}"/>${t(256, 250, 'ASLEEP', 40, C.dim, 'middle')}`,
  );
}
export default items;
