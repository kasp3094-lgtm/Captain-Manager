// Posters, paintings and the star chart: what people put on their walls.
import { area, crest, full, line, profile, ridge, rng, shipName, svg, times } from './lib.mjs';

const items = [];
const W = 420,
  H = 594;
const add = (id, html, w = W, h = H, ppm = 760) => items.push({ id, w, h, ppm, html });
const text = (x, y, s, size, fill, font = 'Bebas', anchor = 'middle', extra = '') =>
  `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-family="${font}" text-anchor="${anchor}" ${extra}>${s}</text>`;
const stars = (g, w, h, n, c = '#fff') =>
  times(
    n,
    () =>
      `<circle cx="${g.range(0, w).toFixed(1)}" cy="${g.range(0, h).toFixed(1)}" r="${(g() ** 3 * 1.7 + 0.35).toFixed(2)}" fill="${c}" opacity="${g.range(0.35, 1).toFixed(2)}"/>`,
  );
const grad = (id, stops, x2 = 0, y2 = 1) =>
  `<linearGradient id="${id}" x1="0" y1="0" x2="${x2}" y2="${y2}">${stops.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`;
const rad = (id, stops, cx = '50%', cy = '50%', r = '50%') =>
  `<radialGradient id="${id}" cx="${cx}" cy="${cy}" r="${r}">${stops.map(([o, c, a = 1]) => `<stop offset="${o}" stop-color="${c}" stop-opacity="${a}"/>`).join('')}</radialGradient>`;

// ---- Travel posters.
{
  const g = rng(3);
  add(
    'poster:tamsin',
    svg(
      W,
      H,
      `<defs>${grad('t1', [
        [0, '#23304f'],
        [0.35, '#8a4a5a'],
        [0.6, '#e08a4a'],
        [0.75, '#f3c06a'],
      ])}</defs><rect width="${W}" height="${H}" fill="url(#t1)"/>${stars(g, W, 220, 60)}<circle cx="290" cy="205" r="92" fill="#f7dca0" opacity=".9"/><circle cx="290" cy="205" r="92" fill="none" stroke="#f7dca0" stroke-width="2"/><ellipse cx="290" cy="205" rx="165" ry="26" fill="none" stroke="#f3c98a" stroke-width="7" opacity=".75" transform="rotate(-14 290 205)"/>${area(ridge(g, W, 340, 28), H, '#a8563f')}${area(ridge(g, W, 395, 22), H, '#7a3a34')}${area(ridge(g, W, 455, 16), H, '#4a2630')}<g fill="#2a1a24"><path d="M96 452v-62h12v-26h16v26h12v62z"/><path d="M150 455v-38a26 26 0 0 1 52 0v38z"/><rect x="214" y="424" width="60" height="32"/><path d="M286 455l12-60h6l12 60z"/></g><g fill="#ffd98a"><rect x="102" y="410" width="5" height="7"/><rect x="118" y="426" width="5" height="7"/><rect x="164" y="430" width="6" height="7"/><rect x="182" y="430" width="6" height="7"/><rect x="224" y="434" width="7" height="6"/><rect x="246" y="434" width="7" height="6"/></g>${text(W / 2, 545, 'TAMSIN COLONY', 66, '#f7e6c4')}${text(W / 2, 574, 'Come for the work. Stay for the sunsets.', 19, '#f7e6c4', 'Barlow Condensed')}`,
    ),
  );
}
{
  const g = rng(8);
  add(
    'poster:reach',
    svg(
      W,
      H,
      `<defs>${rad(
        'r1',
        [
          [0, '#7fd0c4', 1],
          [0.55, '#2f7f86', 1],
          [1, '#123a4a', 1],
        ],
        '35%',
        '30%',
        '80%',
      )}${rad('r2', [
        [0, '#e6b36a', 0.55],
        [1, '#e6b36a', 0],
      ])}</defs><rect width="${W}" height="${H}" fill="#0d1b2a"/>${stars(g, W, H, 160)}<ellipse cx="120" cy="140" rx="240" ry="90" fill="url(#r2)" transform="rotate(-28 120 140)"/><circle cx="330" cy="370" r="230" fill="url(#r1)"/>${times(6, (i) => `<path d="M${120 + i * 8} ${270 + i * 34}q120 ${g.range(-20, 26)} 300 ${g.range(-10, 14)}" stroke="#bfeee2" stroke-width="${g.range(2, 9)}" fill="none" opacity=".25"/>`)}${profile('#f0ede2', 40, 240, 2.1, '')}${text(26, 78, 'THE MARROW', 78, '#f0ede2', 'Bebas', 'start')}${text(26, 142, 'REACH', 78, '#e6b36a', 'Bebas', 'start')}${text(28, 170, 'Forty worlds, nine of them friendly', 18, '#cfe0dd', 'Barlow Condensed', 'start')}${text(394, 570, 'MARROW LINES · weekly from Fort Marrow', 18, '#0d1b2a', 'Barlow Condensed', 'end', 'font-weight="600"')}`,
    ),
  );
}
{
  const g = rng(13);
  add(
    'poster:sea',
    svg(
      W,
      H,
      `<defs>${grad('s1', [
        [0, '#bfe3e6'],
        [0.5, '#f3ead2'],
      ])}</defs><rect width="${W}" height="${H}" fill="url(#s1)"/><circle cx="110" cy="130" r="46" fill="#f2a25a"/>${area(ridge(g, W, 215, 26, 10), 330, '#8fb6a6')}${area(ridge(g, W, 250, 18, 10), 330, '#5f9486')}<rect y="290" width="${W}" height="304" fill="#2f8a94"/>${times(26, (i) => `<path d="M${g.range(-20, 380)} ${300 + i * 9}q14 -6 28 0t28 0" stroke="#d6f0ea" stroke-width="2.500" fill="none" opacity="${(0.25 + i * 0.018).toFixed(2)}"/>`)}<path d="M205 402l92 0-20 28h-56z" fill="#7a3f2a"/><path d="M246 396V250l66 134z" fill="#f7f2e2"/><path d="M240 396V268l-44 116z" fill="#e6563c"/>${text(W / 2, 520, 'HAVENMERE', 84, '#f7f2e2')}${text(W / 2, 556, 'Real water. Real wind. Bring a hat.', 22, '#f7f2e2', 'Barlow Condensed')}`,
    ),
  );
}
// ---- Films, music, sport.
{
  const g = rng(21);
  add(
    'poster:film-long-dark',
    svg(
      W,
      H,
      `<defs>${rad(
        'f1',
        [
          [0, '#ffdb8a', 1],
          [0.25, '#e8752a', 1],
          [1, '#2a0d14', 1],
        ],
        '50%',
        '44%',
        '60%',
      )}</defs><rect width="${W}" height="${H}" fill="url(#f1)"/><path d="M210 250l-34 344h68z" fill="#16090c"/><circle cx="210" cy="234" r="20" fill="#16090c"/><path d="M168 300q42 -60 84 0l10 92h-104z" fill="#16090c"/><path d="M0 594V430l60 40 50-70 70 90 60-60 70 70 60-80 50 60v114z" fill="#0c0608"/>${text(W / 2, 96, 'THE LONG', 104, '#fff1cf')}${text(W / 2, 178, 'WAY DOWN', 104, '#fff1cf')}${text(W / 2, 566, 'IRIS KEMBLE · OTTO VANTONGEREN · “IT DOESN’T STOP”', 16, '#e6c08a', 'Barlow Condensed')}`,
    ),
    W,
    H,
  );
  void g;
}
{
  const g = rng(22);
  add(
    'poster:film-romance',
    full(
      'background:#e7b8a8',
      svg(
        W,
        H,
        `<circle cx="210" cy="250" r="170" fill="#f6e3cf"/><path d="M90 420q30 -190 96 -214q40 10 30 80q-6 60 -10 134z" fill="#8a2f3a"/><circle cx="182" cy="176" r="36" fill="#b5785a"/><path d="M146 176q-6 -52 40 -50q40 4 34 38q-26 -20 -44 -6q-10 18 -14 40z" fill="#3a1d1a"/><path d="M330 420q-20 -180 -92 -208q-36 12 -30 74q6 60 8 134z" fill="#2f4a5f"/><circle cx="240" cy="184" r="35" fill="#7a4a34"/><path d="M276 180q0 -48 -40 -46q-34 4 -34 34q24 -18 40 -8q10 10 12 36z" fill="#17100e"/><rect y="418" width="${W}" height="176" fill="#8a2f3a"/>${text(W / 2, 486, 'Letters from', 50, '#f6e3cf', 'Playfair')}${text(W / 2, 540, 'Corran', 62, '#f6e3cf', 'Playfair', 'middle', 'font-weight="900"')}${text(W / 2, 574, 'BRING A HANDKERCHIEF · THE CORRAN HERALD', 15, '#e7b8a8', 'Barlow Condensed')}`,
      ),
    ),
  );
  void g;
}
{
  const g = rng(24);
  add(
    'poster:band',
    full(
      'background:#17181c',
      svg(
        W,
        H,
        `${times(15, (i) => {
          const y = 170 + i * 21;
          const pts = ridge(rng(60 + i), 340, 0, 5, 7, 0.8).map(([x, a]) => [
            x + 40,
            y +
              a -
              62 *
                Math.exp(-(((x - 165) / 62) ** 2)) *
                (0.6 + 0.6 * Math.abs(Math.sin(x * 0.07 + i * 1.7))),
          ]);
          return `<path d="M${pts.map((p) => p.map((v) => v.toFixed(1)).join(' ')).join('L')}V${y + 30}H40Z" fill="#17181c"/>${line(pts, '#f3e4c8', 2.2)}`;
        })}${text(W / 2, 90, 'DEAD RECKONING', 72, '#f3e4c8')}${text(W / 2, 540, 'STATIC HYMNS', 40, '#e0563c')}${text(W / 2, 568, 'The Reach tour · Fort Marrow · Dock 9', 18, '#a8a294', 'Barlow Condensed')}`,
      ),
    ),
  );
  void g;
}
{
  add(
    'poster:match',
    full(
      'background:#e9e2cd',
      svg(
        W,
        H,
        `<path d="M0 0h420v300L0 420z" fill="#1f5f56"/><path d="M0 420L420 300v294H0z" fill="#c9502e"/><circle cx="210" cy="352" r="76" fill="#f4efe0"/><path d="M210 312l38 28-14 44h-48l-14-44z" fill="#23272a"/><path d="M210 312v-34M248 340l33 -10M234 384l20 28M186 384l-20 28M172 340l-33 -10" stroke="#23272a" stroke-width="6"/>${text(26, 96, shipName.toUpperCase(), 100, '#f4efe0', 'Bebas', 'start')}${text(26, 142, 'THE HOME SIDE', 30, '#bfe0d2', 'Barlow Condensed', 'start')}${text(394, 520, 'HARRIER', 100, '#f4efe0', 'Bebas', 'end')}${text(394, 556, 'THE OTHER LOT', 30, '#f6cfae', 'Barlow Condensed', 'end')}${text(28, 582, 'Dock 4 · Sunday · Boots provided', 18, '#f4efe0', 'Barlow Condensed', 'start')}`,
      ),
    ),
  );
}
add(
  'poster:quiz',
  full(
    'background:#27405f;color:#f3ead2;text-align:center;padding:36px 26px',
    `<div style="font-family:Alfa Slab;font-size:67px;line-height:66px;color:#f2b84a">MESS<br>DECK<br>QUIZ</div><div class="c" style="font-size:31px;line-height:36px;margin-top:26px">Every sixth night, 2030<br>Teams of four<br>No engineers on the<br>engineering round</div><div style="margin-top:24px;background:#f2b84a;color:#27405f;font-family:Alfa Slab;font-size:29px;padding:13px 6px;border-radius:6px">Losers wash up</div><div class="hand" style="font-size:31px;margin-top:20px;color:#ffd7d0;transform:rotate(-4deg)">Chiefs banned until they<br>apologise!!</div>`,
  ),
);
add(
  'poster:language',
  full(
    'background:#f3efe2;color:#23292c;padding:34px 30px',
    `<div class="c" style="font-weight:800;font-size:58px;line-height:54px">LEARN HEGEMON<br>IN 40 WATCHES</div><div style="height:9px;background:#2f8a86;margin:18px 0"></div><div style="font-size:22px;line-height:32px">Can you say <b>“please stop your engines”</b> politely?<br>Could you understand the answer?</div><div style="font-size:19px;line-height:29px;margin-top:22px">Quiet room, 1900, odd days.<br>Beginners welcome. Tea is free, verbs are not.</div><div style="position:absolute;left:0;right:0;bottom:0;height:118px;display:flex">${times(8, (i) => `<div style="flex:1;border-left:2px dashed #a9a596;height:${i === 2 || i === 5 || i === 6 ? 0 : 118}px;writing-mode:vertical-rl;font-size:14px;line-height:16px;padding:6px 12px;font-weight:600;white-space:nowrap;overflow:hidden">Quiet rm 1900</div>`)}</div>`,
  ),
);
// ---- The navy talking to its people.
const safety = (id, bg, fg, art, big, small) =>
  add(
    `poster:${id}`,
    full(
      `background:${bg};color:${fg}`,
      `${art}<div class="c" style="position:absolute;left:26px;right:26px;bottom:${small.length > 40 ? 98 : 74}px;font-weight:800;font-size:64px;line-height:58px">${big}</div><div class="c" style="position:absolute;left:28px;right:26px;bottom:28px;font-weight:500;font-size:25px;line-height:27px">${small}</div>`,
    ),
  );
safety(
  'strap-it',
  '#e6a22a',
  '#1d2124',
  svg(
    W,
    380,
    '<g transform="translate(210 190)"><g transform="rotate(-16)"><path d="M-95-58h190v132h-190z" fill="#1d2124"/><path d="M-95-58l30-34h190l-30 34zM95-58l30-34v132l-30 34z" fill="#4a3a1a"/><path d="M-70 -10h62v40h-62z" fill="#e6a22a"/></g><path d="M-150 110l-36 26M-160 60l-42 6M150-90l34-30M165-40l40-12" stroke="#1d2124" stroke-width="12" stroke-linecap="round"/></g>',
  ),
  'IF IT’S LOOSE<br>IT’S A MISSILE',
  'Strap it, stow it or lose it. We turn at 1400.',
);
safety(
  'hatch',
  '#2f6f8f',
  '#f4efe0',
  svg(
    W,
    380,
    '<g transform="translate(210 195)"><rect x="-92" y="-140" width="184" height="272" rx="46" fill="#f4efe0"/><rect x="-66" y="-114" width="132" height="220" rx="32" fill="#2f6f8f"/><circle r="40" cy="-8" fill="none" stroke="#f4efe0" stroke-width="13"/><path d="M0-48v80M-40-8h80" stroke="#f4efe0" stroke-width="11"/></g>',
  ),
  'SHUT IT<br>BEHIND YOU',
  'One open hatch can lose the deck.',
);
safety(
  'sleep',
  '#23304a',
  '#f3e6c4',
  svg(
    W,
    380,
    `${stars(rng(31), W, 380, 70, '#f3e6c4')}<path d="M255 70a118 118 0 1 0 60 190a96 96 0 1 1 -60 -190z" fill="#f3e6c4"/><g font-family="Bebas" fill="#f3e6c4"><text x="290" y="150" font-size="56">Z</text><text x="325" y="108" font-size="42">Z</text><text x="352" y="76" font-size="30">Z</text></g>`,
  ),
  'SEVEN HOURS.<br>NOT FOUR.',
  'Tired eyes miss red lights. Swap a watch if you must.',
);
safety(
  'talk',
  '#f0e8d4',
  '#a8332a',
  svg(
    W,
    380,
    '<path d="M60 70h300v170H200l-60 62v-62H60z" fill="#a8332a"/><path d="M100 118h220M100 158h180M100 198h120" stroke="#f0e8d4" stroke-width="15" stroke-linecap="round"/>',
  ),
  'SOMEONE<br>WILL LISTEN',
  'Quiet room, sickbay, or the Master Chief. Any hour.',
);
{
  add(
    'poster:recruit',
    full(
      'background:#c9b98a',
      svg(
        W,
        H,
        `${times(18, (i) => `<path d="M210 330L${210 + 700 * Math.cos((i * 20 * Math.PI) / 180)} ${330 + 700 * Math.sin((i * 20 * Math.PI) / 180)}L${210 + 700 * Math.cos(((i * 20 + 10) * Math.PI) / 180)} ${330 + 700 * Math.sin(((i * 20 + 10) * Math.PI) / 180)}z" fill="#b8a36e"/>`)}<circle cx="210" cy="330" r="150" fill="#22303a"/>${profile('#f3ead2', 74, 296, 2.7)}<rect width="${W}" height="150" fill="#8f2f2a"/>${text(W / 2, 80, 'SOMEBODY HAS TO', 66, '#f3ead2')}${text(W / 2, 132, 'KEEP THE LIGHTS ON OUT THERE', 36, '#f3ead2')}${text(W / 2, 548, 'COMMONWEALTH NAVY', 54, '#22303a')}${text(W / 2, 577, 'Three meals a day. One of them good.', 20, '#22303a', 'Barlow Condensed')}`,
      ),
    ),
  );
}
add(
  'poster:arcade',
  svg(
    300,
    900,
    `<defs>${grad('a1', [
      [0, '#1b1440'],
      [0.6, '#5a1f6a'],
      [1, '#e0563c'],
    ])}</defs><rect width="300" height="900" fill="url(#a1)"/>${stars(rng(41), 300, 480, 80)}<circle cx="150" cy="500" r="110" fill="#f2b84a"/>${times(6, (i) => `<rect x="30" y="${510 + i * 17}" width="240" height="${3 + i * 2}" fill="#8a2f5a"/>`)}${times(9, (i) => `<path d="M${150 + (i - 4) * 12} 620L${150 + (i - 4) * 110} 900" stroke="#5fe0e6" stroke-width="3"/>`)}${times(6, (i) => `<path d="M0 ${628 + i * i * 9}h300" stroke="#5fe0e6" stroke-width="3"/>`)}<g transform="translate(150 250) rotate(-24) scale(2)"><path d="M0-50L16 10 44 30 14 28 0 46-14 28-44 30-16 10z" fill="#f3f3ea"/><path d="M0-30l5 24h-10z" fill="#2f8a94"/></g><text transform="translate(74 400) rotate(-90)" font-family="Alfa Slab" font-size="78" fill="#f2b84a">ASTRO</text>`,
  ),
  300,
  900,
  380,
);

// ---- Framed paintings.
{
  const g = rng(51);
  add(
    'art:1',
    svg(
      700,
      460,
      `<defs>${grad('p1', [
        [0, '#c9d6d2'],
        [0.6, '#eadfc6'],
      ])}<filter id="oil"><feTurbulence type="fractalNoise" baseFrequency=".035 .05" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="14"/></filter></defs><g filter="url(#oil)"><rect x="-20" y="-20" width="740" height="500" fill="url(#p1)"/><circle cx="520" cy="120" r="42" fill="#f6e6b8"/>${area(ridge(g, 720, 230, 40), 480, '#8fa6a0')}${area(ridge(g, 720, 275, 30), 480, '#6d8a78')}${area(ridge(g, 720, 325, 24), 480, '#8a8a52')}${area(ridge(g, 720, 380, 18), 480, '#5a5f36')}<path d="M130 350v-46l34-22 34 22v46z" fill="#d9cbb0"/><path d="M122 306l42-30 42 30" stroke="#8a4a34" stroke-width="12" fill="none"/>${times(
        8,
        () => {
          const x = g.range(250, 680),
            y = g.range(345, 390);
          return `<path d="M${x} ${y}v-46" stroke="#4a3a28" stroke-width="5"/><ellipse cx="${x}" cy="${y - 58}" rx="17" ry="30" fill="#4d6a44"/>`;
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
        [0, '#223349'],
        [1, '#4a6a78'],
      ])}<filter id="oil2"><feTurbulence type="fractalNoise" baseFrequency=".02 .07" numOctaves="3" seed="9"/><feDisplacementMap in="SourceGraphic" scale="18"/></filter></defs><g filter="url(#oil2)"><rect x="-20" y="-20" width="740" height="500" fill="url(#p2)"/><path d="M0 120q200 -80 420 10t300 -30v-120H0z" fill="#5a6f7c" opacity=".7"/>${times(9, (i) => area(ridge(g, 720, 260 + i * 25, 12 + i, 14), 480, ['#2f5560', '#3f6f76', '#24454f'][i % 3]))}<g transform="translate(300 205)"><path d="M-70 60h160l-26 34h-104z" fill="#2a1a14"/><path d="M0 60V-70M46 60V-40" stroke="#2a1a14" stroke-width="5"/><path d="M4-64q52 40 0 112zM50-34q34 30 0 78zM-4-50q-40 40 0 92z" fill="#e6dcc0"/></g></g>`,
    ),
    700,
    460,
    560,
  );
}
{
  const g = rng(53);
  add(
    'art:3',
    full(
      'background:#ece4d0',
      svg(
        500,
        500,
        `<g style="mix-blend-mode:multiply">${times(7, () => `<circle cx="${g.range(100, 400)}" cy="${g.range(100, 400)}" r="${g.range(40, 130)}" fill="${g.pick(['#c9502e', '#2f6f6a', '#e0a23a', '#23303a', '#a8b89a'])}" opacity=".88"/>`)}</g><path d="M40 330q210 -190 420 -30" stroke="#23303a" stroke-width="5" fill="none"/>`,
      ),
    ),
    500,
    500,
    560,
  );
}
{
  const g = rng(54);
  add(
    'art:4',
    full(
      'background:#efe8d8',
      svg(
        360,
        500,
        `${times(5, (i) => {
          const x = 180,
            y = 470,
            a = (-34 + i * 17) * (Math.PI / 180),
            l = 250 + g.range(-40, 60);
          const ex = x + l * Math.sin(a),
            ey = y - l * Math.cos(a);
          return `<path d="M${x} ${y}Q${x + 20 * a} ${y - 130} ${ex} ${ey}" stroke="#4a6a4a" stroke-width="4" fill="none"/>${times(
            7,
            (k) => {
              const t = 0.35 + k * 0.1;
              const lx = x + (ex - x) * t * t,
                ly = y + (ey - y) * t;
              return `<ellipse cx="${lx + 13 * (k % 2 ? 1 : -1)}" cy="${ly}" rx="17" ry="6.500" fill="${g.pick(['#5f8a5a', '#7a9a5f', '#4a7a5a'])}" transform="rotate(${k % 2 ? -32 : 32} ${lx} ${ly})"/>`;
            },
          )}<circle cx="${ex}" cy="${ey}" r="${g.range(11, 19)}" fill="${g.pick(['#d2603a', '#e0a23a', '#c9455a'])}"/>`;
        })}`,
      ),
    ),
    360,
    500,
    560,
  );
}
{
  const g = rng(55);
  add(
    'art:ship',
    full(
      'background:linear-gradient(#1a2a3c,#41586a)',
      `${svg(
        1000,
        480,
        `${stars(g, 1000, 300, 120)}<defs>${rad(
          'pl',
          [
            [0, '#e6c79a', 1],
            [0.7, '#a8704a', 1],
            [1, '#4a2a24', 1],
          ],
          '30%',
          '25%',
          '90%',
        )}</defs><circle cx="850" cy="470" r="300" fill="url(#pl)"/>${profile('#c9cfd0', 90, 150, 7.2)}${profile('#8d979b', 90, 158, 7.2, 'opacity=".35"')}`,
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
  add(
    'map:reach',
    full(
      'background:#e6ddc4',
      svg(
        1000,
        600,
        `${times(20, (i) => `<path d="M${i * 50} 0V600" stroke="#b9ad8c" stroke-width="${i % 4 ? 0.6 : 1.3}"/>`)}${times(12, (i) => `<path d="M0 ${i * 50}H1000" stroke="#b9ad8c" stroke-width="${i % 4 ? 0.6 : 1.3}"/>`)}<path d="M880 0q-60 150 10 300t-10 300h120V0z" fill="#c9502e" opacity=".17"/><path d="M880 0q-60 150 10 300t-10 300" stroke="#c9502e" stroke-width="4" stroke-dasharray="16 9" fill="none"/>${times(130, () => `<circle cx="${470 + g.range(-110, 110)}" cy="${440 + g.range(-46, 46)}" r="${g.range(0.8, 3.4)}" fill="#7a6a4a"/>`)}${link.map(([a, b]) => `<path d="M${places[a][1]} ${places[a][2]}L${places[b][1]} ${places[b][2]}" stroke="#2f4a5a" stroke-width="2" stroke-dasharray="3 6"/>`).join('')}${places.map(([n, x, y, r]) => `${r ? `<circle cx="${x}" cy="${y}" r="${r}" fill="#22303a"/><circle cx="${x}" cy="${y}" r="${r + 7}" fill="none" stroke="#22303a" stroke-width="1.500"/>` : ''}<text x="${x + (r ? r + 13 : -36)}" y="${y + (r ? (n === 'TAMSIN' || n === 'HAVENMERE' ? 31 : -9) : 66)}" stroke="#e6ddc4" stroke-width="5" paint-order="stroke" font-family="Barlow Condensed" font-weight="700" font-size="20" letter-spacing="2" fill="#22303a">${n}</text>`).join('')}<path d="M150 420Q240 300 360 300T612 252Q560 150 520 122T270 130 152 416" fill="none" stroke="#2f5fae" stroke-width="3.500" opacity=".8"/><g font-family="Caveat" fill="#2f5fae" font-size="27"><text x="395" y="262">day 3?</text><text x="634" y="300" fill="#b3322a">who maps this??</text><text x="300" y="180">good fish</text></g><circle cx="764" cy="380" r="40" fill="none" stroke="#b3322a" stroke-width="3.500"/><text x="24" y="44" font-family="Playfair" font-weight="700" font-size="31" fill="#22303a">The Marrow Reach</text><text x="24" y="70" font-family="Barlow Condensed" font-size="17" fill="#22303a">Commonwealth Survey · sheet 14 · not for navigation, whatever the last crew told you</text>`,
      ),
    ),
    1000,
    600,
    760,
  );
}
add(
  'flag',
  full(
    'background:#22426a',
    svg(
      900,
      540,
      `<path d="M0 0h900v540H0z" fill="#22426a"/><path d="M0 330h900v60H0z" fill="#e6dcc0"/><path d="M0 420h900v30H0z" fill="#c9502e"/><g transform="translate(130 40)">${crest('#e6dcc0', '#22426a', 240)}</g>`,
    ),
  ),
  900,
  540,
  360,
);
export default items;
