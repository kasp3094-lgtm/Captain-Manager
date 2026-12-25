// What is bolted, taped and framed on the bulkheads: safety bills and training charts from the
// navy's own print shop (one dull ink and black, on cheap paper), the ship's few paintings, the
// star chart and the ensign.
import {
  INK,
  PAPER,
  area,
  crest,
  full,
  letters,
  line,
  profile,
  ridge,
  rng,
  shipName,
  svg,
  times,
  worn,
} from './lib.mjs';

const items = [];
const W = 420,
  H = 594;
const add = (id, html, w = W, h = H, ppm = 760) => items.push({ id, w, h, ppm, html });
const K = INK.black;
const cond = (x, y, s, size, fill = K, anchor = 'start', extra = '') =>
  `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-family="Barlow Condensed" font-weight="600" text-anchor="${anchor}" ${extra}>${s}</text>`;
const stars = (g, w, h, n, c = '#d8d5c7') =>
  times(
    n,
    () =>
      `<circle cx="${g.range(0, w).toFixed(1)}" cy="${g.range(0, h).toFixed(1)}" r="${(g() ** 3 * 1.7 + 0.35).toFixed(2)}" fill="${c}" opacity="${g.range(0.35, 1).toFixed(2)}"/>`,
  );
let form = 210;
/** The line at the foot of everything the navy prints. */
const foot = (fill = K, w = W, h = H) => {
  form += 7;
  return `${cond(20, h - 12, 'COMMONWEALTH NAVY', 13, fill, 'start', 'letter-spacing="2"')}${cond(w - 20, h - 12, `FORM ${form} · REV ${1 + (form % 9)}`, 13, fill, 'end', 'letter-spacing="1"')}`;
};

// ---- Bills: a picture cut in lino, a few big words, one line that explains.
const bill = (id, paper, ink, art, big, small, seed = id.length) => {
  const size = big.some((s) => s.length > 11) ? 54 : 64;
  const top = 452 - (big.length - 1) * size * 0.96;
  add(
    `poster:${id}`,
    full(
      `background:${paper}`,
      `${svg(
        W,
        H,
        `<rect x="12" y="12" width="${W - 24}" height="${H - 40}" fill="none" stroke="${ink}" stroke-width="5"/>${art}<g>${big.map((s, i) => letters(W / 2, top + i * size * 0.96 + 28, s, size, ink, 'middle', W - 56)).join('')}</g>${small.map((s, i) => cond(W / 2, 516 + i * 25, s, 23, ink, 'middle')).join('')}${foot(ink)}`,
      )}${worn(W, H, seed)}`,
    ),
  );
};
bill(
  'hatch',
  PAPER.buff,
  INK.blue,
  `<g transform="translate(210 190)"><rect x="-96" y="-150" width="192" height="292" rx="40" fill="${INK.blue}"/><rect x="-76" y="-130" width="152" height="252" rx="26" fill="none" stroke="${PAPER.buff}" stroke-width="6"/>${[-104, 96].map((y) => [-1, 1].map((s) => `<rect x="${s * 106 - 14}" y="${y - 9}" width="28" height="18" fill="${INK.blue}"/>`).join('')).join('')}<circle r="50" cy="-6" fill="none" stroke="${PAPER.buff}" stroke-width="13"/>${[0, 60, 120].map((a) => `<path d="M0 -50V50" transform="translate(0 -6) rotate(${a})" stroke="${PAPER.buff}" stroke-width="9"/>`).join('')}</g>`,
  ['SHUT IT.', 'DOG IT.'],
  ['One open hatch can lose the deck.'],
);
bill(
  'strap-it',
  PAPER.buff,
  K,
  `<g transform="translate(210 188)"><g transform="rotate(-17)"><path d="M-100-52h180v126h-180z" fill="${K}"/><path d="M-100-52l34-38h180l-34 38zM80-52l34-38v126l-34 38z" fill="${INK.yellow}" stroke="${K}" stroke-width="5"/><path d="M-78-10h66v44h-66z" fill="${PAPER.buff}"/><path d="M-40-52v126M20-52v126" stroke="${PAPER.buff}" stroke-width="5"/></g>${[-60, -20, 20, 60, 100].map((y, i) => `<path d="M${-188 + (i % 2) * 12} ${y + 20}h${46 - (i % 3) * 8}" stroke="${K}" stroke-width="9"/>`).join('')}</g>`,
  ['LOOSE GEAR', 'KILLS'],
  ['If it is not lashed it is a missile.'],
);
bill(
  'sleep',
  INK.blue,
  PAPER.buff,
  `<path d="M262 60a128 128 0 1 0 66 196a104 104 0 1 1 -66 -196z" fill="${PAPER.buff}"/>${stars(rng(31), W, 330, 60, PAPER.buff)}`,
  ['TIRED EYES', 'MISS RED LIGHTS'],
  ['Seven hours. Not four. That is an order.'],
);
bill(
  'talk',
  PAPER.white,
  K,
  `<g transform="translate(210 176)"><path d="M-150-92h300v164h-134l-62 66v-66h-104z" fill="${K}"/><path d="M-112-46h224M-112-8h176M-112 30h110" stroke="${PAPER.white}" stroke-width="16"/></g>`,
  ['SOMEONE', 'WILL LISTEN'],
  ['Sickbay, or the Master Chief. Any hour.'],
);
bill(
  'signals',
  PAPER.grey,
  INK.red,
  `<g transform="translate(210 232)" fill="none" stroke="${INK.red}">${[44, 82, 120, 158].map((r, i) => `<path d="M${-r * 0.82} ${-r * 0.57 - 34}A${r} ${r} 0 0 1 ${r * 0.82} ${-r * 0.57 - 34}" stroke-width="${15 - i * 2.5}"/>`).join('')}<path d="M0-30L-46 88M0-30L46 88M-28 40H28M-16 8H16" stroke-width="10"/><circle cy="-34" r="13" fill="${INK.red}"/></g>`,
  ['THEY HEAR', 'WHAT WE SEND'],
  ['Ask the bridge before you transmit.'],
);
bill(
  'water',
  PAPER.white,
  INK.blue,
  `<g transform="translate(210 180)"><path d="M0-138C54-62 92-18 92 38A92 92 0 0 1-92 38C-92-18-54-62 0-138z" fill="${INK.blue}"/>${letters(0, 74, '90', 108, PAPER.white, 'middle')}</g>`,
  ['NINETY SECONDS'],
  ['Water on. Water off. Soap. Water on. Out.', 'There are a hundred of us.'],
);
bill(
  'weapon',
  PAPER.buff,
  K,
  `<g transform="translate(52 118) scale(6.300)"><path d="M2 12h32l3-3v5h12v4H37v3H27l-3 11h-6l2-11h-6l-5 13H2z" fill="${K}"/><circle cx="19" cy="17" r="1.600" fill="${PAPER.buff}"/></g>`,
  ['CLEAR IT.', 'SAFE IT. CASE IT.'],
  ['Then sign for it. The armourer counts.'],
);
{
  const g = rng(77);
  bill(
    'recruit',
    INK.blue,
    PAPER.buff,
    `<circle cx="210" cy="520" r="330" fill="#22333f"/><path d="M12 262a330 330 0 0 1 396 0" fill="none" stroke="${PAPER.buff}" stroke-width="4" opacity=".55"/>${stars(g, W, 220, 90, PAPER.buff)}${profile(PAPER.buff, 34, 118, 3.5)}<path d="M210 26l9 26h27l-22 16 8 26-22-16-22 16 8-26-22-16h27z" fill="${PAPER.buff}"/>`,
    ['SOMEBODY HAS', 'TO STAND', 'THE WATCH'],
    ['See the recruiting petty officer, Dock 2.'],
  );
}

// ---- Charts: what everybody aboard has to know by heart.
const chart = (id, title, body, paper = PAPER.white, ink = K, seed = id.length + 4) =>
  add(
    `poster:${id}`,
    full(
      `background:${paper}`,
      `${svg(W, H, `<rect x="12" y="12" width="${W - 24}" height="58" fill="${ink}"/>${letters(W / 2, 56, title, 42, paper, 'middle', W - 50)}<rect x="12" y="12" width="${W - 24}" height="${H - 40}" fill="none" stroke="${ink}" stroke-width="4"/>${body}${foot(ink)}`)}${worn(W, H, seed)}`,
    ),
  );
chart(
  'alarms',
  'KNOW YOUR ALARMS',
  [
    ['GENERAL QUARTERS', 'To your station. Run.', [[0, 100]]],
    ['HULL BREACH', 'Mask on. Shut hatches.', [[0, 10], [15, 10], [30, 40], [75, 10], [90, 10]]], // prettier-ignore
    ['COLLISION', 'Hold on to steel.', times9(12)],
    ['RADIATION', 'Go to the middle of the ship.', [[0, 22], [26, 22], [52, 22], [78, 22]]], // prettier-ignore
    ['SHIP TURNING', 'Stow it. Sit down.', [[0, 6], [47, 6], [94, 6]]], // prettier-ignore
    ['ABANDON SHIP', 'On the captain’s word only.', [[0, 5], [8, 5], [16, 5], [24, 5], [32, 5], [40, 5], [48, 5], [58, 42]]], // prettier-ignore
  ]
    .map(([a, b, bars], i) => {
      const y = 86 + i * 80;
      return `${letters(28, y + 24, a, 26, K, 'start', 230)}${cond(28, y + 48, b, 20)}<g transform="translate(28 ${y + 56})">${bars.map(([x, w]) => `<rect x="${x * 3.64}" width="${w * 3.64}" height="11" fill="${i === 5 ? INK.red : K}"/>`).join('')}</g><path d="M12 ${y + 74}H408" stroke="${K}" stroke-width="1.500"/>`;
    })
    .join(''),
);
function times9(n) {
  return Array.from({ length: n }, (_, i) => [(i * 100) / n, 60 / n]);
}
chart(
  'recognition',
  'WHO IS THAT?',
  [
    ['HEGEMONY PICKET', '70 m · 2 mounts · fast', 'M0 12L10 7 30 6 34 3 46 3 49 6 66 6 70 9 70 15 66 18 12 17Z', 1.9],
    ['HEGEMONY DESTROYER', '180 m · keel gun · 24 cells', 'M0 13L14 8 40 8 44 2 62 2 65 6 96 6 98 3 108 3 110 7 120 9 120 17 110 20 14 18Z', 2.5],
    ['HEGEMONY TENDER', '140 m · unarmed. Look twice', 'M0 11Q6 3 22 3H64V6H70V2H92V6H98V20H92V24H70V18H64V20H22Q6 20 0 11Z', 2.3],
    ['ORE HAULER', '300 m · slow · bad radio', 'M0 10H8V6H16V10H18V3H42V10H44V3H68V10H70V3H94V10H96V3H120V20H96V13H94V20H70V13H68V20H44V13H42V20H18V13H16V17H8V13H0Z', 2.7],
    ['MINING TUG', '30 m · everywhere', 'M0 8H8L12 3H26V8H36V6H42V18H36V16H26V20H12L8 15H0Z', 1.5],
  ]
    .map(([a, b, d, k], i) => {
      const y = 84 + i * 96;
      return `<g transform="translate(${W / 2 - (d.includes('120') ? 60 : d.includes('98') ? 49 : d.includes('70 9') ? 35 : 21) * k} ${y + 4}) scale(${k})"><path d="${d}" fill="${K}"/></g>${letters(28, y + 76, a, 20, K, 'start', 180)}${cond(396, y + 76, b, 17, K, 'end')}<path d="M12 ${y + 86}H408" stroke="${K}" stroke-width="1.500"/>`;
    })
    .join('') + '', // prettier-ignore
  PAPER.buff,
);
chart(
  'suit',
  'SUIT CHECK',
  `<g transform="translate(104 312) scale(1.5)" fill="none" stroke="${K}" stroke-width="3.500"><path d="M-22-108q0-26 22-26t22 26v14q-10 8-22 8t-22-8z" fill="#aeb0a8"/><path d="M-14-110h28v12q-14 6-28 0z" fill="${K}"/><path d="M-24-84q-20 4-24 22l-12 62h20l10-40v46h60v-46l10 40h20l-12-62q-4-18-24-22-24 10-48 0z" fill="#c3c4bd"/><path d="M-30 6l-4 108h28l6-74 6 74h28l-4-108z" fill="#c3c4bd"/><path d="M-34 114h-6v12h34v-12M34 114h6v12h-34v-12" fill="${K}"/><rect x="-15" y="-62" width="30" height="22" fill="#aeb0a8"/><path d="M-30-14h60M-10-51h20"/></g>${[
    ['Collar ring: turn, pull, turn', 108, [142, 172]],
    ['Air: 100 % or do not go', 160, [140, 224]],
    ['Radio: say your name', 212, [134, 118]],
    ['Glove rings: both', 264, [206, 312]],
    ['Belt and tether: clipped twice', 316, [160, 290]],
    ['Boot seals: stamp', 368, [168, 520]],
    ['Visor: clean, then shut', 420, [138, 134]],
    ['Your partner checks all of it', 472, null],
  ]
    .map(
      ([s, y], i) =>
        `<circle cx="206" cy="${y - 6}" r="12" fill="${K}"/>${cond(206, y + 0.5, i + 1, 18, PAPER.white, 'middle')}${cond(224, y, s, 17)}`,
    )
    .join('')}`,
);
chart(
  'bleeding',
  'STOP THE BLEEDING',
  [
    ['PRESS', 'Hard. Both hands. Do not peek.'],
    ['PACK', 'Dressing into the wound. Press again.'],
    ['TIE', 'High and tight. Write the time on it.'],
  ]
    .map(([a, b], i) => {
      const y = 84 + i * 150;
      const arm = `<path d="M30 ${y + 66}q60-16 130-12l80 2q20 2 20 13t-20 13l-80 4q-70 4-130-2z" fill="#aaa79b" stroke="${K}" stroke-width="3.500"/><path d="M248 ${y + 58}l42-5q12 0 10 8h30q8 5 0 9 8 5-2 10 2 6-10 8h-40q-24 0-30-8" fill="#aaa79b" stroke="${K}" stroke-width="3.500"/>`;
      const act = [
        `<path d="M126 ${y + 14}q30-10 60 0l6 38h-72z" fill="${K}"/><path d="M156 ${y - 4}v16M140 ${y + 2}l16 16 16-16" stroke="${K}" stroke-width="5" fill="none"/>`,
        `<rect x="128" y="${y + 44}" width="62" height="34" fill="${PAPER.white}" stroke="${K}" stroke-width="4"/><path d="M128 ${y + 55}h62M128 ${y + 66}h62" stroke="${K}" stroke-width="2.500"/><path d="M159 ${y + 6}v30M147 ${y + 25}l12 12 12-12" stroke="${K}" stroke-width="5" fill="none"/>`,
        `<rect x="72" y="${y + 44}" width="24" height="56" fill="${INK.red}"/><path d="M58 ${y + 34}l52-12" stroke="${K}" stroke-width="8"/><rect x="128" y="${y + 50}" width="62" height="40" fill="${PAPER.white}" stroke="${K}" stroke-width="4"/>`,
      ][i];
      return `${arm}${act}<circle cx="352" cy="${y + 24}" r="22" fill="${K}"/>${letters(352, y + 37, String(i + 1), 34, PAPER.white, 'middle')}${letters(28, y + 128, a, 28, K)}${cond(28 + a.length * 19 + 14, y + 127, b, 19)}<path d="M12 ${y + 141}H408" stroke="${K}" stroke-width="2"/>`;
    })
    .join(''),
);
{
  // Boards for officers, chevrons and rockers for the rest.
  const board = (x, y, bars) =>
    `<rect x="${x}" y="${y}" width="74" height="36" fill="${K}"/>${bars.map((w, i) => `<rect x="${x + 9 + i * 13}" y="${y + 4}" width="${w}" height="28" fill="${INK.yellow}"/>`).join('')}`;
  const chev = (x, y, n, star, up = false) =>
    `<rect x="${x}" y="${y}" width="50" height="52" fill="#4d5355"/>${times(n, (i) => `<path d="M${x + 7} ${y + (up ? 22 : 13) + i * 9}l18 ${up ? -11 : 11} 18 ${up ? 11 : -11}" fill="none" stroke="${INK.yellow}" stroke-width="5"/>`)}${star ? `<path d="M${x + 25} ${y + 3}l3 7h7l-6 5 2 7-6-4-6 4 2-7-6-5h7z" fill="${INK.yellow}"/>` : ''}`;
  const rows = [
    ['LIEUTENANT COMMANDER', (y) => board(36, y + 6, [8, 8, 4, 8])],
    ['LIEUTENANT', (y) => board(36, y + 6, [8, 8])],
    ['LIEUTENANT (JG)', (y) => board(36, y + 6, [8, 4])],
    ['ENSIGN', (y) => board(36, y + 6, [8])],
    ['MASTER CHIEF', (y) => chev(48, y - 2, 3, true)],
    ['CHIEF', (y) => chev(48, y - 2, 2, true)],
    ['PETTY OFFICER 1, 2, 3', (y) => chev(20, y - 2, 3) + chev(76, y - 2, 2)],
    ['SPACER', (y) => chev(48, y - 2, 1)],
  ];
  chart(
    'ranks',
    'BADGES OF RANK',
    rows
      .map(([n, draw], i) => {
        const y = 82 + i * 58;
        return `${draw(y)}${letters(146, y + 33, n, 24, K, 'start', 250)}<path d="M12 ${y + 53}H408" stroke="${K}" stroke-width="1.200"/>`;
      })
      .join(''),
    PAPER.buff,
  );
}
chart(
  'section',
  'KNOW YOUR WAY IN THE DARK',
  `${profile('#aeb0a8', 28, 96, 3.62)}${profile('none', 28, 96, 3.62, `stroke="${K}" stroke-width=".900"`)}${[0, 1, 2, 3].map((i) => `<path d="M${64 + i * 6} ${119 + i * 12}H372" stroke="${K}" stroke-width="1.600"/>`).join('')}${[22, 46, 66].map((f) => `<path d="M${28 + f * 3.62} 106V160" stroke="${INK.red}" stroke-width="5"/>${cond(28 + f * 3.62, 186, `FR ${f}`, 16, K, 'middle')}`).join('')}${[
    ['1', 'COMMAND', 'Stairs at 22. Lift at 46.'],
    ['2', 'HABITATION', 'Stairs at 22 and 66.'],
    ['3', 'WEAPONS', 'Boarding airlock at 38, port.'],
    ['4', 'ENGINEERING', 'Two ways out of every space.'],
  ]
    .map(
      ([n, a, b], i) =>
        `${letters(50, 254 + i * 64, n, 58, K, 'middle')}${letters(92, 232 + i * 64, a, 28, K)}${cond(92, 254 + i * 64, b, 20)}`,
    )
    .join('')}<path d="M12 468H408" stroke="${K}" stroke-width="2"/>${[
    'No light: one hand on the pipe. It leads to a stair.',
    'No air: yellow box, every tenth frame.',
    'No orders: go to your repair locker.',
  ]
    .map((s, i) => cond(28, 494 + i * 24, s, 20))
    .join('')}`,
);
add(
  'poster:orders',
  full(
    `background:${PAPER.white};color:${K};padding:26px 30px`,
    `<div class="st" style="font-size:37px;line-height:40px;text-align:center;white-space:nowrap">STANDING ORDERS</div><div class="type" style="font-size:14px;text-align:center;border-bottom:3px solid ${K};padding:3px 0 8px;margin-bottom:10px">CNS ${shipName.toUpperCase()} · ALL HANDS · READ AND INITIAL</div><div class="type" style="font-size:14.500px;line-height:17px">${[
      'Hatches are shut under way. If you opened it, you shut it.',
      'Uniform at all times outside the racks and the heads.',
      'Nothing loose above the deck. Nothing hung on pipes.',
      'Weapons live in the armory. No exceptions, no souvenirs.',
      'Quiet in the berthing. Somebody has just come off watch.',
      'Report smoke, smells and wet decks. Do not go and look first.',
      'Nobody transmits without the bridge.',
      'Know where your mask is. Point to it now.',
      'Engineering spaces: ask before you touch, then do not touch.',
      'The boats are for people. Leave the bag.',
    ]
      .map(
        (s, i) =>
          `<div style="display:flex;gap:10px;margin-bottom:5px"><b style="width:22px;flex:none;text-align:right">${i + 1}.</b><span>${s}</span></div>`,
      )
      .join(
        '',
      )}</div><div style="position:absolute;right:34px;bottom:34px;font-family:Caveat;font-size:36px;color:#2c3f63;transform:rotate(-4deg)">E. Vance</div><div class="type" style="position:absolute;right:34px;bottom:20px;font-size:12px">Commander, Commonwealth Navy</div>`,
  ) + worn(W, H, 21),
);

// ---- The paintings: three aboard, all older than anyone who looks at them.
const grad = (id, stops, x2 = 0, y2 = 1) =>
  `<linearGradient id="${id}" x1="0" y1="0" x2="${x2}" y2="${y2}">${stops.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`;
const rad = (id, stops, cx = '50%', cy = '50%', r = '50%') =>
  `<radialGradient id="${id}" cx="${cx}" cy="${cy}" r="${r}">${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join('')}</radialGradient>`;
{
  const g = rng(51);
  add(
    'art:1',
    svg(
      700,
      460,
      `<defs>${grad('p1', [
        [0, '#8f9a96'],
        [0.6, '#b3a88c'],
      ])}<filter id="oil"><feTurbulence type="fractalNoise" baseFrequency=".035 .05" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="14"/></filter></defs><g filter="url(#oil)"><rect x="-20" y="-20" width="740" height="500" fill="url(#p1)"/><circle cx="520" cy="120" r="42" fill="#cdbf94"/>${area(ridge(g, 720, 230, 40), 480, '#6b7b77')}${area(ridge(g, 720, 275, 30), 480, '#506258')}${area(ridge(g, 720, 325, 24), 480, '#5f6040')}${area(ridge(g, 720, 380, 18), 480, '#3b3f28')}<path d="M130 350v-46l34-22 34 22v46z" fill="#9a8f7a"/><path d="M122 306l42-30 42 30" stroke="#5e3a2c" stroke-width="12" fill="none"/>${times(
        8,
        () => {
          const x = g.range(250, 680),
            y = g.range(345, 390);
          return `<path d="M${x} ${y}v-46" stroke="#33291e" stroke-width="5"/><ellipse cx="${x}" cy="${y - 58}" rx="17" ry="30" fill="#36482f"/>`;
        },
      )}</g>`,
    ),
    700,
    460,
    560,
  );
}
{
  const g = rng(52);
  add(
    'art:2',
    svg(
      700,
      460,
      `<defs>${grad('p2', [
        [0, '#1b2733'],
        [1, '#3d525a'],
      ])}<filter id="oil2"><feTurbulence type="fractalNoise" baseFrequency=".02 .07" numOctaves="3" seed="9"/><feDisplacementMap in="SourceGraphic" scale="18"/></filter></defs><g filter="url(#oil2)"><rect x="-20" y="-20" width="740" height="500" fill="url(#p2)"/><path d="M0 120q200 -80 420 10t300 -30v-120H0z" fill="#4b5a62" opacity=".7"/>${times(9, (i) => area(ridge(g, 720, 260 + i * 25, 12 + i, 14), 480, ['#26434a', '#33575c', '#1c3439'][i % 3]))}<g transform="translate(300 205)"><path d="M-70 60h160l-26 34h-104z" fill="#1e130f"/><path d="M0 60V-70M46 60V-40" stroke="#1e130f" stroke-width="5"/><path d="M4-64q52 40 0 112zM50-34q34 30 0 78zM-4-50q-40 40 0 92z" fill="#b8b098"/></g></g>`,
    ),
    700,
    460,
    560,
  );
}
{
  const g = rng(55);
  add(
    'art:ship',
    full(
      'background:linear-gradient(#141e29,#33454f)',
      `${svg(
        1000,
        480,
        `${stars(g, 1000, 300, 120)}<defs>${rad(
          'pl',
          [
            [0, '#b39a76', 1],
            [0.7, '#7a553b', 1],
            [1, '#33201b', 1],
          ],
          '30%',
          '25%',
          '90%',
        )}<filter id="oil3"><feTurbulence type="fractalNoise" baseFrequency=".03" numOctaves="3" seed="6"/><feDisplacementMap in="SourceGraphic" scale="7"/></filter></defs><g filter="url(#oil3)"><circle cx="850" cy="470" r="300" fill="url(#pl)"/>${profile('#9ba2a2', 90, 150, 7.2)}${profile('#5f696c', 90, 158, 7.2, 'opacity=".45"')}</g>`,
      )}`,
    ),
    1000,
    480,
    520,
  );
}

// ---- The Reach, on paper, with a patrol's worth of pencil on it.
{
  const g = rng(61);
  const places = [
    ['FORT MARROW', 150, 420, 11],
    ['TAMSIN', 360, 300, 8],
    ['THE BELT', 470, 440, 0],
    ['CORRAN GAP', 610, 250, 7],
    ['HAVENMERE', 270, 130, 8],
    ['ODDFELLOW', 520, 120, 6],
    ['HALVARD DEEP', 760, 380, 7],
    ['LANTERN', 740, 160, 6],
    ['THE LINE', 900, 270, 0],
  ];
  const link = [
    [0, 1],
    [0, 4],
    [1, 2],
    [1, 3],
    [4, 5],
    [3, 5],
    [3, 6],
    [3, 7],
    [2, 6],
  ];
  const red = '#8f3527';
  add(
    'map:reach',
    full(
      `background:${PAPER.buff}`,
      `${svg(
        1000,
        600,
        `${times(20, (i) => `<path d="M${i * 50} 0V600" stroke="#9d9478" stroke-width="${i % 4 ? 0.6 : 1.3}"/>`)}${times(12, (i) => `<path d="M0 ${i * 50}H1000" stroke="#9d9478" stroke-width="${i % 4 ? 0.6 : 1.3}"/>`)}<path d="M880 0q-60 150 10 300t-10 300h120V0z" fill="${red}" opacity=".16"/><path d="M880 0q-60 150 10 300t-10 300" stroke="${red}" stroke-width="4" stroke-dasharray="16 9" fill="none"/>${times(130, () => `<circle cx="${470 + g.range(-110, 110)}" cy="${440 + g.range(-46, 46)}" r="${g.range(0.8, 3.4)}" fill="#6a5f45"/>`)}${link.map(([a, b]) => `<path d="M${places[a][1]} ${places[a][2]}L${places[b][1]} ${places[b][2]}" stroke="#2b3c47" stroke-width="2" stroke-dasharray="3 6"/>`).join('')}${places.map(([n, x, y, r]) => `${r ? `<circle cx="${x}" cy="${y}" r="${r}" fill="#1e282e"/><circle cx="${x}" cy="${y}" r="${r + 7}" fill="none" stroke="#1e282e" stroke-width="1.500"/>` : ''}<text x="${x + (r ? r + 13 : -36)}" y="${y + (r ? (n === 'TAMSIN' || n === 'HAVENMERE' ? 31 : -9) : 66)}" stroke="${PAPER.buff}" stroke-width="5" paint-order="stroke" font-family="Barlow Condensed" font-weight="700" font-size="20" letter-spacing="2" fill="#1e282e">${n}</text>`).join('')}<path d="M150 420Q240 300 360 300T612 252Q560 150 520 122T270 130 152 416" fill="none" stroke="#2c4a80" stroke-width="3.500" opacity=".8"/><g font-family="Caveat" fill="#2c4a80" font-size="27"><text x="395" y="262">day 3</text><text x="634" y="300" fill="${red}">who maps this??</text><text x="300" y="180">water, food</text></g><circle cx="764" cy="380" r="40" fill="none" stroke="${red}" stroke-width="3.500"/><text x="24" y="44" font-family="Stencil" font-size="31" fill="#1e282e">THE MARROW REACH</text><text x="24" y="70" font-family="Barlow Condensed" font-size="17" fill="#1e282e">COMMONWEALTH SURVEY · SHEET 14 · CORRECTED BY HAND TO THIS PATROL</text>`,
      )}${worn(1000, 600, 31, 1.1)}`,
    ),
    1000,
    600,
    760,
  );
}
void line;
add(
  'flag',
  full(
    'background:#2b3d50',
    `${svg(
      900,
      540,
      `<path d="M0 0h900v540H0z" fill="#2b3d50"/><path d="M0 330h900v60H0z" fill="#aaa38b"/><path d="M0 420h900v30H0z" fill="#7c3a2b"/><g transform="translate(130 40)">${crest('#aaa38b', '#2b3d50', 240)}</g>`,
    )}${worn(900, 540, 41, 0.9)}`,
  ),
  900,
  540,
  360,
);
export default items;
