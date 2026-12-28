/** What everyone has on: always in uniform, always dressed, with the right badge of rank. */
import { describe, expect, it } from 'vitest';
import { crew, ship } from '../../src/content/gameContent';
import { DOINGS, type CrewContent } from '../../src/content/crew';
import { buildRoster } from '../../src/sim/crew';
import { SKIN } from '../../src/render/crew/recipe';
import { checkUniforms, outfitFor } from '../../src/sim/outfit';
import { parts } from './support/crew';

const { members } = buildRoster(crew, ship);
const worn = members.flatMap((member) =>
  DOINGS.map((doing) => ({ member, doing, outfit: outfitFor(member, doing, crew.uniforms) })),
);
const wearing = (id: string, doing: (typeof DOINGS)[number]) =>
  worn
    .find((one) => one.member.id === id && one.doing === doing)!
    .outfit.pieces.map((piece) => piece.part);
/** The colour of something apart from how light it is: green to red, blue to yellow (CIELAB). */
function tone(colour: string): [number, number] {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(colour.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  const x = Math.cbrt((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.9505);
  const y = Math.cbrt(0.2126 * r + 0.7152 * g + 0.0722 * b);
  const z = Math.cbrt((0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.089);
  return [500 * (x - y), 200 * (y - z)];
}
const anyone = (billet: string) => members.find((member) => member.billet === billet)!.id;

describe('the uniforms', () => {
  it('add up', () => {
    expect(checkUniforms(crew)).toEqual([]);
  });

  it('are made of parts and cloth that exist', () => {
    const missing = new Set<string>();
    for (const { outfit } of worn)
      for (const { part, sheet } of outfit.pieces) {
        if (!parts.has(part)) missing.add(part);
        if (sheet && !parts.head.wear.includes(sheet)) missing.add(sheet);
      }
    expect([...missing]).toEqual([]);
  });

  it('cover everyone from neck to boots, whatever they are doing', () => {
    for (const { member, doing, outfit } of worn) {
      const has = (pattern: RegExp) => outfit.pieces.some(({ part }) => pattern.test(part));
      const where = `${member.id}, ${doing}, in ${outfit.name}`;
      expect(has(/^(suit|jacket|tee)$/), `${where}: a top`).toBe(true);
      expect(has(/^(suit|trousers.*|shorts)$/), `${where}: trousers`).toBe(true);
      expect(has(/^(boots|shoes)$/), `${where}: boots`).toBe(true);
    }
  });

  // A brown boiler suit once made its wearers look undressed from across the mess.
  it('are never the colour of skin', () => {
    const skin = SKIN.map(tone);
    for (const { member, doing, outfit } of worn)
      for (const use of ['main', 'legs', 'second', 'white']) {
        const colour = outfit.colours[use];
        // The strip on the sleeves shows the department: too small to be taken for skin.
        if (!colour || Object.values(crew.uniforms.departments).includes(colour)) continue;
        const [a, b] = tone(colour);
        const away = Math.min(...skin.map(([p, q]) => Math.hypot(a - p, b - q)));
        expect(away, `${outfit.name}, ${use} ${colour} (${member.id}, ${doing})`).toBeGreaterThan(
          10,
        );
      }
  });

  it('show the rank of everyone on watch, and nobody wears two hats', () => {
    const badges = new Map<string, Set<string>>();
    for (const { member, doing, outfit } of worn) {
      const hats = outfit.pieces.filter(({ part }) => /(cap|beret)$/.test(part));
      expect(hats.length, `${member.id}, ${doing}`).toBeLessThan(2);
      for (const { part } of outfit.pieces) {
        const [, badge] = /^(?:suit|jacket)-((?:bars|chevrons).*)$/.exec(part) ?? [];
        if (badge) badges.set(member.rank, (badges.get(member.rank) ?? new Set()).add(badge));
      }
    }
    for (const [rank, badge] of Object.entries(crew.uniforms.ranks))
      if (badges.has(rank)) expect([...badges.get(rank)!], rank).toEqual([badge]);
    expect(badges.get('Lt. Cmdr.')).toEqual(new Set(['bars-4']));
    expect(badges.get('Spacer Apprentice')).toBeUndefined();
  });

  it('fit the work: marines on guard carry their gear, cooks an apron, sleepers neither', () => {
    expect(wearing(anyone('brig-sentry'), 'duty')).toContain('vest');
    expect(wearing(anyone('brig-sentry'), 'eat')).not.toContain('vest');
    expect(wearing(anyone('cook'), 'duty')).toContain('apron');
    expect(wearing(anyone('cook'), 'sleep')).not.toContain('apron');
    expect(wearing(anyone('comms-rating'), 'duty')).toContain('headset');
    expect(wearing(anyone('comms-rating'), 'leisure')).not.toContain('headset');
  });

  it('are reported when they do not add up', () => {
    const { uniforms } = crew;
    const ranks = Object.fromEntries(
      Object.entries(uniforms.ranks).filter(([rank]) => rank !== 'Spacer'),
    );
    const broken: CrewContent = {
      ...crew,
      uniforms: {
        ...uniforms,
        ranks,
        wear: [{ billets: ['juggler'], 'put-on': ['tutu'] }, ...uniforms.wear],
      },
    };
    expect(checkUniforms(broken)).toEqual([
      'uniforms.yaml, rule 1: there is no uniform "tutu"',
      'uniforms.yaml, rule 1: there is no billet "juggler"',
      'uniforms.yaml: no badge (or none) for "Spacer"',
    ]);
  });
});
