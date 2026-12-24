// Room signs, deck numbers, arrows and directories: how people find their way.
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'yaml';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const folder = join(root, 'content', 'ship');
const decks = readdirSync(folder)
  .filter((f) => /^deck\d\.yaml$/.test(f))
  .sort()
  .map((f) => parse(readFileSync(join(folder, f), 'utf8')));
const shafts = parse(readFileSync(join(folder, 'ship.yaml'), 'utf8')).shafts;

const ZONE = {
  command: '#2f5f8a',
  habitation: '#3f7d5a',
  berthing: '#8a6a3a',
  medical: '#1f8f88',
  weapons: '#b23a2c',
  engineering: '#d08a12',
  stores: '#6d6a62',
  passage: '#51595c',
  tank: '#51595c',
};
const items = [];
const sign = (id, name, code, colour, w = 520) =>
  items.push({
    id: `sign:${id}`,
    w,
    h: 128,
    ppm: 760,
    html: `<div style="position:absolute;inset:0;background:#eceae2;border-radius:9px;overflow:hidden">
      <div style="position:absolute;left:0;top:0;bottom:0;width:26px;background:${colour}"></div>
      <div class="c" style="position:absolute;left:46px;right:14px;top:14px;font-weight:700;font-size:${name.length > 22 ? 46 : name.length > 16 ? 54 : 64}px;line-height:${name.length > 22 ? 58 : 62}px;color:#1b2023;letter-spacing:.5px;white-space:nowrap">${name}</div>
      <div class="c" style="position:absolute;left:47px;bottom:12px;font-weight:500;font-size:29px;color:#5b6265;letter-spacing:2px">${code}</div>
    </div>`,
  });
for (const deck of decks)
  for (const room of deck.rooms)
    if (room.type !== 'passage' && room.type !== 'tank')
      sign(
        room.id,
        room.short ?? room.name,
        `DECK ${deck.deck} · ${room.code}`,
        ZONE[room.type] ?? '#51595c',
      );
for (const shaft of shafts)
  sign(
    shaft.id,
    shaft.type === 'lift' ? 'Lift' : shaft.name.replace(' ladderwell', ' stairs'),
    `DECKS ${shaft.decks[0]}–${shaft.decks.at(-1)}`,
    '#51595c',
    430,
  );

for (const deck of decks) {
  items.push({
    id: `deck:${deck.deck}`,
    w: 900,
    h: 1150,
    ppm: 380,
    html: `<div class="c" style="position:absolute;inset:0;color:#f4f1e6;font-weight:800;text-align:center"><div style="font-size:1050px;line-height:850px">${deck.deck}</div><div style="font-size:118px;line-height:120px;letter-spacing:14px;margin-top:90px">${deck.name.split(' &')[0].toUpperCase()}</div></div>`,
  });
  const rows = deck.rooms.filter((r) => !['passage', 'tank'].includes(r.type));
  items.push({
    id: `directory:${deck.deck}`,
    w: 420,
    h: 610,
    ppm: 760,
    html: `<div style="position:absolute;inset:0;background:#1f272b;border-radius:10px;color:#eef0ea;padding:22px 24px" class="c">
      <div style="display:flex;align-items:baseline;gap:14px;border-bottom:3px solid #e2a23a;padding-bottom:10px"><b style="font-size:74px;line-height:60px">${deck.deck}</b><span style="font-size:33px;font-weight:600;letter-spacing:1px">${deck.name}</span></div>
      <div style="column-count:1;margin-top:12px;font-size:${rows.length > 14 ? 22 : 25}px;line-height:${rows.length > 14 ? 28 : 32}px;font-weight:500">${rows
        .map(
          (r) =>
            `<div style="display:flex;gap:10px;white-space:nowrap"><i style="flex:none;width:12px;height:12px;margin-top:9px;background:${ZONE[r.type]};border-radius:3px"></i>${r.short ?? r.name}</div>`,
        )
        .join('')}</div></div>`,
  });
}
const arrow = (dir) =>
  `<svg viewBox="0 0 40 40" width="74" height="74" style="${dir === 'left' ? 'transform:scaleX(-1)' : ''}"><path d="M4 20h28M21 8l12 12-12 12" fill="none" stroke="#f4f1e6" stroke-width="5"/></svg>`;
for (const [id, dir, text] of [
  ['mess', 'left', 'Crew mess'],
  ['mess', 'right', 'Crew mess'],
  ['sickbay', 'left', 'Sickbay'],
  ['sickbay', 'right', 'Sickbay'],
  ['bridge', 'left', 'Bridge'],
  ['hangar', 'left', 'Hangar'],
  ['hangar', 'right', 'Hangar'],
  ['reactor', 'right', 'Reactor'],
  ['stairs', 'left', 'Stairs'],
  ['stairs', 'right', 'Stairs'],
  ['lift', 'left', 'Lift'],
  ['lift', 'right', 'Lift'],
])
  items.push({
    id: `arrow:${id}:${dir}`,
    w: 620,
    h: 110,
    ppm: 520,
    html: `<div class="c" style="position:absolute;inset:0;background:#1f272b;border-radius:10px;color:#f4f1e6;display:flex;align-items:center;gap:22px;padding:0 24px;font-weight:600;font-size:68px;flex-direction:${dir === 'left' ? 'row' : 'row-reverse'}">${arrow(dir)}<span style="letter-spacing:1px">${text}</span></div>`,
  });
export default items;
