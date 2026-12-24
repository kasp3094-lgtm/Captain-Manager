// The lit signs that hang by every door: the room's symbol over its name, on the colour of what the
// room is for. They are display pictures (512 x 320), so they glow. The symbols are the ones the
// ship map uses: content/ship/symbols.yaml.
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { parse } from 'yaml';
import { root } from './lib.mjs';

const folder = join(root, 'content', 'ship');
const read = (name) => parse(readFileSync(join(folder, name), 'utf8'));
const { rooms, symbols } = read('symbols.yaml');
const decks = readdirSync(folder)
  .filter((name) => /^deck\d\.yaml$/.test(name))
  .sort()
  .map(read);

export const ZONE = {
  command: '#2c6a9c',
  habitation: '#3f8058',
  berthing: '#5661a8',
  medical: '#1f8f88',
  weapons: '#b0402f',
  engineering: '#b87a17',
  stores: '#6d6f6c',
  shaft: '#48545a',
};

const place = (id, name, colour) => {
  const { line = '', fill = '' } = symbols[rooms[id]];
  const size = name.length > 17 ? 50 : name.length > 13 ? 60 : 70;
  return {
    id: `place:${id}`,
    html: `<div style="position:absolute;inset:0;background:#11191d">
      <svg viewBox="0 0 24 24" width="204" height="204" style="position:absolute;left:154px;top:11px">
        <path d="${line}" fill="none" stroke="#fff1d6" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="${fill}" fill="#fff1d6"/>
      </svg>
      <div class="c" style="position:absolute;left:0;right:0;bottom:0;height:92px;background:${colour};color:#fff6e6;font-weight:700;font-size:${size}px;line-height:90px;text-align:center;letter-spacing:1px;white-space:nowrap">${name}</div>
    </div>`,
  };
};

export default [
  ...decks.flatMap((deck) =>
    deck.rooms
      .filter((room) => rooms[room.id])
      .map((room) => place(room.id, room.short ?? room.name, ZONE[room.type])),
  ),
  ...read('ship.yaml').shafts.map((shaft) =>
    place(shaft.id, shaft.type === 'lift' ? 'Lift' : 'Stairs', ZONE.shaft),
  ),
];
