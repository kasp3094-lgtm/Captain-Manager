/**
 * From how someone is described (src/sim/crew.ts) and what they have on, to the parts, shapes and
 * colours they are put together from. Faces come from the person's own seed, so everybody is
 * different and always the same.
 */
import type { HairColour } from '../../content/crew';
import { Rng } from '../../sim/rng';
import { HATS, type Colour, type Piece, type Recipe } from './compose';
import type { Slot } from './parts';

/** What someone looks like without their clothes: fixed for life. */
export interface Figure {
  readonly seed: number;
  /** 0 (lightest) to 5 (darkest). */
  readonly skin: number;
  readonly hair: HairColour;
  readonly style: string;
  readonly height: number;
  readonly build: number;
  /** -1: a woman's body, 1: a man's; anything between. */
  readonly frame: number;
  readonly age: number;
  readonly beard: boolean;
}

/** What someone has on. Colours are '#rrggbb'. */
export interface Outfit {
  readonly pieces: readonly { readonly part: string; readonly sheet?: string }[];
  readonly colours: Partial<Record<Slot, string>>;
  /** Shirt and trousers in one piece change colour at the belt. */
  readonly split?: boolean;
}

export interface Portrait {
  readonly recipe: Recipe;
  readonly scale: number;
  readonly hair: Colour;
  readonly trim: Colour;
  readonly second: Colour;
  readonly iris: Colour;
  /** Blood, stubble, freckles, lines of age. */
  readonly face: readonly [number, number, number, number];
  /** Hair painted on the scalp, below which height only, brows, lips. */
  readonly head: readonly [number, number, number, number];
  /** Share of grey strands, shine. */
  readonly coat: readonly [number, number];
}

/** Skin from the palest to the darkest. No uniform comes near these (tests/unit/outfit.test.ts). */
export const SKIN: readonly string[] = [
  '#efc9b2',
  '#e2b496',
  '#cf9f7c',
  '#b17f5a',
  '#926248',
  '#654232',
];
const HAIR: Record<HairColour, string> = {
  black: '#2a2421',
  'dark-brown': '#3a291f',
  brown: '#553a27',
  auburn: '#6e3520',
  blonde: '#b08a56',
  grey: '#8b8883',
};
const IRIS = {
  light: ['#5c7688', '#66745c', '#6a5a3c', '#65727a', '#5b3d24'],
  dark: ['#4a2d1a', '#3a2214', '#5b3d24', '#2f1b10'],
};

/** How alike the three stocks of faces are blended, by skin tone. */
const STOCK: readonly (readonly [number, number, number])[] = [
  [0.02, 0.05, 0.93],
  [0.05, 0.15, 0.8],
  [0.05, 0.6, 0.35],
  [0.2, 0.35, 0.45],
  [0.55, 0.15, 0.3],
  [0.9, 0.03, 0.07],
];

/** Hair parts for a style; under a hat only the lower part shows. */
const STYLES: Record<string, readonly string[]> = {
  short: ['crop', 'parted', 'swept'],
  buzz: ['buzz'],
  long: ['long', 'bob'],
  bun: ['bun'],
  ponytail: ['tail'],
  curly: ['curly'],
  bald: ['sides'],
};

export const hex = (colour: string): Colour => [
  parseInt(colour.slice(1, 3), 16),
  parseInt(colour.slice(3, 5), 16),
  parseInt(colour.slice(5, 7), 16),
];

/** How high the ring of hair on a balding head reaches: metres above the floor on the usual body. */
const BALD = 1.606;

const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));
const ease = (a: number, b: number, x: number) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};

export function portrait(
  figure: Figure,
  outfit: Outfit,
  parts: { has(name: string): boolean; readonly face: readonly string[] },
): Portrait {
  const rng = Rng.fromSeed(figure.seed);
  const near = (spread: number) => (rng.next() + rng.next() + rng.next() - 1.5) * (spread / 0.75);
  const old = ease(32, 74, figure.age);

  // The body.
  const shapes: Record<string, number> = { man: clamp(figure.frame, -1, 1) * 0.92 };
  const heavy = clamp((figure.build - 1) / 0.3, 0, 1);
  const thin = clamp((1 - figure.build) / 0.15, 0, 1);
  shapes['heavy'] = heavy * 0.62 + Math.max(0, near(0.12));
  shapes['thin'] = thin * 0.6 + Math.max(0, near(0.12));
  shapes['strong'] = clamp(0.18 + near(0.3) + (figure.frame > 0 ? 0.08 : 0), 0, 0.7);
  shapes['soft'] = clamp(near(0.25), 0, 0.4) * (1 - shapes['strong']);
  shapes['old'] = old * 0.75;
  const stock = STOCK[clamp(Math.round(figure.skin), 0, 5)]!;
  const mixed = stock.map((share) => share * (0.75 + rng.next() * 0.5));
  const sum = mixed.reduce((a, b) => a + b, 0);
  ['african', 'asian', 'caucasian'].forEach((name, i) => (shapes[name] = mixed[i]! / sum));

  // The face: every feature a little to one side or the other.
  for (const feature of parts.face) shapes[feature] = clamp(near(0.36), -0.75, 0.75);
  if (heavy > 0) {
    shapes['cheek-volume'] = (shapes['cheek-volume'] ?? 0) * 0.5 + heavy * 0.6;
    if (parts.face.includes('head-fat')) shapes['head-fat'] = heavy * 0.5;
  }

  // Colours.
  const vary = (colour: Colour, amount: number): Colour => {
    const light = 1 + near(amount);
    return colour.map((c, i) =>
      clamp(c * light * (1 + near(amount * 0.35) * (i - 1)), 4, 250),
    ) as unknown as Colour;
  };
  const skin = vary(hex(SKIN[clamp(Math.round(figure.skin), 0, 5)]!), 0.07);
  const hair = vary(hex(HAIR[figure.hair]), 0.14);
  const colours = outfit.colours;
  const pick = (slot: Slot, fallback: string) => hex(colours[slot] ?? fallback);
  const main = pick('main', '#44566b');
  const tint: Record<Slot, Colour> = {
    skin,
    hair,
    main,
    trim: pick('trim', '#c0883c'),
    second: pick('second', '#33465a'),
    legs: pick('legs', '#2d3743'),
    boots: pick('boots', '#241f1c'),
    metal: pick('metal', '#c8c2b4'),
    white: pick('white', '#e4e0d6'),
    dark: pick('dark', '#1d1f23'),
    eyes: [235, 230, 225],
  };

  // The parts.
  const pieces: Piece[] = [
    { part: 'head' },
    { part: 'face' },
    { part: 'lashes' },
    { part: 'hands' },
  ];
  for (const { part, sheet } of outfit.pieces) {
    pieces.push({
      part,
      ...(sheet ? { sheet } : {}),
      ...(outfit.split && /^suit(-long)?$/.test(part) ? { split: true } : {}),
    });
  }
  const hat = outfit.pieces.some(({ part }) => HATS.has(part));
  const choices = STYLES[figure.style] ?? ['crop'];
  const style = choices[Math.floor(rng.next() * choices.length)]!;
  pieces.push({ part: `hair-${style}` });
  if (!hat && parts.has(`hair-${style}-top`)) pieces.push({ part: `hair-${style}-top` });
  if (figure.beard) pieces.push({ part: 'hair-beard' });

  const eyes = figure.skin <= 1 ? IRIS.light : IRIS.dark;
  const grey = figure.hair === 'grey' ? 0.75 : ease(42, 78, figure.age) * 0.6;
  const shadow = figure.frame > 0.2 ? 0.15 + rng.next() * 0.55 : 0;
  return {
    recipe: { shapes, pieces, tint },
    scale: figure.height,
    hair,
    trim: tint.trim,
    second: tint.second,
    iris: hex(eyes[Math.floor(rng.next() * eyes.length)]!),
    face: [
      0.55 + rng.next() * 0.5,
      figure.beard ? 0.7 : shadow,
      figure.skin <= 1 && rng.next() < 0.4 ? 0.4 + rng.next() * 0.6 : 0.12,
      ease(26, 68, figure.age) * 0.95,
    ],
    head: [
      // Under longer hair the scalp is dark all over, so that a parting never shows bare skin.
      style === 'buzz' ? 0.88 : style === 'sides' ? 0.95 : 1.9,
      style === 'sides' ? BALD : 9,
      0.72 + rng.next() * 0.28,
      0.5 + rng.next() * 0.35 + (figure.frame < 0 ? 0.15 : 0),
    ],
    coat: [grey, 0.7 + rng.next() * 0.6],
  };
}
