// How people find their way: the room's name stencilled over its door, a plate with the compartment
// code beside it, the small sign that sticks out into the passage, frame numbers, arrows, deck
// numbers and directories. Everything comes from the deck plans in content/ship/.
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { parse } from 'yaml';
import { INK, ZONE, letters, root, spray, svg, times, worn } from './lib.mjs';

const folder = join(root, 'content', 'ship');
const read = (name) => parse(readFileSync(join(folder, name), 'utf8'));
const decks = readdirSync(folder)
  .filter((f) => /^deck\d\.yaml$/.test(f))
  .sort()
  .map(read);
const { shafts } = read('ship.yaml');
const { rooms: symbolOf, symbols } = read('symbols.yaml');
const PALE = INK.white;
const items = [];
const caps = (s) => s.toUpperCase().replaceAll("'", '’');

// ---- Over the door: a black band painted on the steel, the name through a stencil.
const over = (id, name, code, zone, seed) =>
  items.push({
    id: `sign:${id}`,
    w: 1100,
    h: 134,
    ppm: 535,
    html: spray(
      1100,
      134,
      `<path d="M3 5L1096 3 1097 130 5 131z" fill="#14181a"/><path d="M3 5L27 5 27 131 5 131z" fill="${zone}"/>${letters(48, 99, caps(name), 92, PALE, 'start', code ? 770 : 1010)}${code ? letters(1076, 92, code, 50, '#a3a59b', 'end', 220) : ''}`,
      seed,
      0.8,
    ),
  });

// ---- Beside the door: what damage control needs to know. Code, frames, whose it is, what it is.
const USE = {
  C: 'CONTROL',
  L: 'LIVING',
  Q: 'WORKING',
  A: 'STORES',
  M: 'AMMUNITION',
  E: 'MACHINERY',
  W: 'WATER',
  F: 'FUEL',
  V: 'VOID',
};
const plate = (id, code, from, to, name, seed) => {
  const use = code.split('-').at(-1);
  const place = code.split('-').slice(0, 3).join('-');
  items.push({
    id: `bulls:${id}`,
    w: 300,
    h: 230,
    ppm: 700,
    html: `<div style="position:absolute;inset:0;background:#9b8f66;border-radius:4px">${svg(
      300,
      230,
      `<rect x="7" y="7" width="286" height="216" fill="none" stroke="${INK.black}" stroke-width="5"/>${letters(150, 84, place, 78, INK.black, 'middle', 262)}<path d="M10 98H290" stroke="${INK.black}" stroke-width="4"/>${letters(22, 138, `FR ${from}–${to}`, 34, INK.black)}<path d="M10 150H290M212 98V150" stroke="${INK.black}" stroke-width="4"/>${letters(251, 140, use, 40, INK.black, 'middle')}<text x="150" y="183" text-anchor="middle" font-family="Barlow Condensed" font-weight="700" font-size="${name.length > 17 ? 27 : 32}" fill="${INK.black}" letter-spacing=".5">${caps(name)}</text><text x="150" y="211" text-anchor="middle" font-family="Barlow Condensed" font-weight="600" font-size="20" fill="#3a3a30" letter-spacing="3">${USE[use] ?? ''}</text><circle cx="16" cy="16" r="4" fill="#5a5548"/><circle cx="284" cy="16" r="4" fill="#5a5548"/><circle cx="16" cy="214" r="4" fill="#5a5548"/><circle cx="284" cy="214" r="4" fill="#5a5548"/>`,
    )}${worn(300, 230, seed, 1.5)}</div>`,
  });
};

// ---- Sticking out into the passage: the room's symbol and name, on both faces of a steel plate.
const blade = (id, name, zone, seed) => {
  const { line = '', fill = '' } = symbols[symbolOf[id]];
  items.push({
    id: `blade:${id}`,
    w: 340,
    h: 220,
    ppm: 760,
    html: `<div style="position:absolute;inset:0;background:#171b1d">${svg(
      340,
      220,
      `<rect x="6" y="6" width="328" height="208" fill="none" stroke="#5a6062" stroke-width="3"/><rect x="6" y="156" width="328" height="58" fill="${zone}"/><g transform="translate(102 10) scale(5.8)"><path d="${line}" fill="none" stroke="${PALE}" stroke-width="1.8" stroke-linecap="butt" stroke-linejoin="miter"/><path d="${fill}" fill="${PALE}"/></g><text x="170" y="198" text-anchor="middle" font-family="Barlow Condensed" font-weight="700" font-size="${name.length > 15 ? 34 : name.length > 12 ? 40 : 45}" fill="#e2dfd0" letter-spacing="1">${caps(name)}</text>`,
    )}${worn(340, 220, seed, 0.5)}</div>`,
  });
};

let n = 0;
for (const deck of decks)
  for (const room of deck.rooms) {
    if (room.type === 'passage' || room.type === 'tank') continue;
    n += 1;
    const name = room.short ?? room.name;
    const [x, , wide] = room.rect;
    over(room.id, name, room.code, ZONE[room.type], n);
    plate(room.id, room.code, Math.round(x), Math.round(x + wide), name, n);
    if (symbolOf[room.id]) blade(room.id, name, ZONE[room.type], n);
  }
for (const shaft of shafts) {
  n += 1;
  const name = shaft.type === 'lift' ? 'Lift' : shaft.name;
  over(shaft.id, name, `${shaft.decks[0]}–${shaft.decks.at(-1)}`, ZONE.shaft, n);
  if (symbolOf[shaft.id]) blade(shaft.id, shaft.type === 'lift' ? 'Lift' : 'Stairs', ZONE.shaft, n);
}

// ---- Frame numbers: metres from the bow, on every frame.
for (let f = 6; f <= 92; f++)
  items.push({
    id: `fr:${f}`,
    w: 150,
    h: 60,
    ppm: 520,
    html: spray(150, 60, letters(75, 47, `FR ${f}`, 46, PALE, 'middle', 140), f, 1),
  });

// ---- Deck numbers and what is on each.
for (const deck of decks) {
  items.push({
    id: `deck:${deck.deck}`,
    w: 900,
    h: 1150,
    ppm: 380,
    html: spray(
      900,
      1150,
      `${letters(450, 860, String(deck.deck), 1130, PALE, 'middle')}${letters(450, 1080, caps(deck.name.split(' &')[0]), 132, PALE, 'middle', 860)}`,
      deck.deck + 3,
      1.1,
    ),
  });
  const rows = deck.rooms.filter((r) => !['passage', 'tank'].includes(r.type));
  const small = rows.length > 14;
  items.push({
    id: `directory:${deck.deck}`,
    w: 420,
    h: 610,
    ppm: 760,
    html: `<div class="c" style="position:absolute;inset:0;background:#191d1e;color:${PALE};padding:20px 24px;border:5px solid #4d5355">
      <div style="display:flex;align-items:baseline;gap:16px;border-bottom:4px solid ${PALE};padding-bottom:8px"><span class="st" style="font-size:66px;line-height:58px">${deck.deck}</span><span class="st" style="font-size:${deck.name.length > 14 ? 25 : 31}px">${caps(deck.name)}</span></div>
      <div style="margin-top:12px;font-size:${small ? 23 : 27}px;line-height:${small ? 28 : 34}px;font-weight:600">${rows
        .map(
          (r) =>
            `<div style="display:flex;gap:12px;white-space:nowrap"><i style="flex:none;width:9px;height:${small ? 19 : 23}px;margin-top:4px;background:${ZONE[r.type]}"></i><span style="width:112px;color:#9a9d94;font-weight:500">${r.code}</span>${caps(r.short ?? r.name)}</div>`,
        )
        .join('')}</div></div>${worn(420, 610, deck.deck, 0.8)}`,
  });
}

// ---- Arrows, straight on the paint.
for (const [id, dir, text] of [
  ['mess', 'left', 'MESS DECK'],
  ['mess', 'right', 'MESS DECK'],
  ['sickbay', 'left', 'SICKBAY'],
  ['sickbay', 'right', 'SICKBAY'],
  ['bridge', 'left', 'BRIDGE'],
  ['hangar', 'left', 'HANGAR'],
  ['hangar', 'right', 'HANGAR'],
  ['reactor', 'right', 'REACTOR'],
  ['stairs', 'left', 'STAIRS'],
  ['stairs', 'right', 'STAIRS'],
  ['lift', 'left', 'LIFT'],
  ['lift', 'right', 'LIFT'],
]) {
  const long = text.length * 52;
  const left = dir === 'left';
  items.push({
    id: `arrow:${id}:${dir}`,
    w: 620,
    h: 110,
    ppm: 520,
    html: spray(
      620,
      110,
      `<g transform="${left ? '' : 'translate(620 0) scale(-1 1)'}"><path d="M10 55L70 14V40H142V70H70V96z" fill="${PALE}"/></g>${letters(left ? 164 : 456, 87, text, 88, PALE, left ? 'start' : 'end', Math.min(440, long))}`,
      id.length * 7 + (left ? 1 : 2),
      1,
    ),
  });
}
void times;
export default items;
