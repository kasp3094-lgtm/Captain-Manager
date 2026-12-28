/**
 * What hands do while someone stands, sits or works: where each wrist is, which way it points and
 * how the fingers curl. Written for the average body: metres from the floor under them (x: their
 * left, y: up, z: forward), or beside the chest at rest and then moving along with it. The arms
 * reach for these places whatever the rest of the body does.
 */
import { facing } from './turns';

export type Curl =
  'loose' | 'flat' | 'blade' | 'grip' | 'hold' | 'fist' | 'point' | 'type' | 'pinch';

/** How far the fingers bend, joint by joint: index, middle, little, ring finger; then the thumb. */
export const CURLS: Record<Curl, readonly number[]> = {
  loose: [0.32, 0.42, 0.22, 0.38, 0.5, 0.26, 0.5, 0.55, 0.3, 0.44, 0.52, 0.28, 0.12, 0.2, 0.25],
  flat: [0.06, 0.08, 0.04, 0.05, 0.08, 0.04, 0.08, 0.08, 0.04, 0.06, 0.08, 0.04, 0, 0.05, 0.05],
  blade: [0.05, 0.05, 0.03, 0.04, 0.05, 0.03, 0.06, 0.05, 0.03, 0.05, 0.05, 0.03, 0.1, 0.12, 0.05],
  grip: [0.75, 0.95, 0.5, 0.8, 1, 0.55, 0.95, 1.05, 0.6, 0.88, 1, 0.55, 0.45, 0.35, 0.3],
  hold: [0.35, 0.4, 0.2, 0.38, 0.42, 0.22, 0.45, 0.45, 0.25, 0.4, 0.42, 0.24, 0.3, 0.15, 0.1],
  fist: [1.25, 1.5, 0.9, 1.3, 1.55, 0.95, 1.35, 1.5, 0.95, 1.32, 1.52, 0.95, 0.5, 0.7, 0.6],
  point: [0.05, 0.08, 0.05, 1.2, 1.4, 0.8, 1.3, 1.4, 0.85, 1.25, 1.4, 0.8, 0.45, 0.6, 0.5],
  type: [0.38, 0.6, 0.35, 0.36, 0.66, 0.38, 0.5, 0.62, 0.36, 0.42, 0.64, 0.38, 0.1, 0.15, 0.2],
  pinch: [0.7, 0.75, 0.3, 0.85, 0.9, 0.4, 1, 1, 0.5, 0.95, 0.95, 0.5, 0.45, 0.3, 0.25],
};

/** How close together the fingers are: 0 as they are by nature, 1 side by side. */
export const CLOSED: Partial<Record<Curl, number>> = { blade: 0.95, grip: 0.4, fist: 0.5 };

type Vec3 = readonly [number, number, number];

/** One hand's part in a hold. */
export interface Grip {
  readonly at: Vec3;
  /** Which way the hand points, along the fingers and out of the palm; as a turn, ready to use. */
  readonly aim: Float32Array;
  readonly curl: Curl;
  /** Where the elbow points. */
  readonly pole: Vec3;
}

/**
 * What a hold's places are measured from. 'desk': y is above the surface and z beyond its edge.
 * 'hips', 'chest' and 'head': written for someone standing at rest, and moving along with that
 * part of them.
 */
export type Frame = 'floor' | 'hips' | 'chest' | 'head' | 'desk';

export interface Hold {
  readonly on: Frame;
  readonly left?: Grip;
  readonly right?: Grip;
  /** Where the hands go now and then: a sip, a bite, a page. */
  readonly then?: {
    readonly on: Frame;
    readonly left?: Grip;
    readonly right?: Grip;
    /** Seconds between two times, and how long it stays there: shortest and longest. */
    readonly every: readonly [number, number];
    readonly stay: readonly [number, number];
    /** How far the head bows to meet it, radians. */
    readonly bow?: number;
  };
}

const grip = (at: Vec3, fingers: Vec3, palm: Vec3, curl: Curl, pole: Vec3): Grip => {
  const aim = new Float32Array(4);
  facing(aim, 0, fingers, palm);
  return { at, aim, curl, pole };
};
const mirror = ([x, y, z]: Vec3): Vec3 => [-x, y, z];
/** The same for both hands, written for the left. */
const both = (
  on: Hold['on'],
  at: Vec3,
  fingers: Vec3,
  palm: Vec3,
  curl: Curl,
  pole: Vec3,
): Hold => ({
  on,
  left: grip(at, fingers, palm, curl, pole),
  right: grip(mirror(at), mirror(fingers), mirror(palm), curl, mirror(pole)),
});

const DOWN: Vec3 = [0.55, -0.8, -0.25];

export const HOLDS = {
  /** Hands behind the back, one in the other: they stay there when the chest leans or turns. */
  behind: {
    on: 'hips',
    left: grip(
      [0.035, 0.93, -0.165],
      [-0.75, -0.5, -0.1],
      [-0.1, 0.2, -1],
      'loose',
      [1, -0.1, -0.35],
    ),
    right: grip(
      [-0.05, 0.955, -0.185],
      [0.75, -0.5, -0.1],
      [0.1, 0.2, -1],
      'hold',
      [-1, -0.1, -0.35],
    ),
  },
  crossed: {
    on: 'chest',
    left: grip(
      [-0.085, 1.125, 0.205],
      [-0.86, 0.42, -0.28],
      [0.1, -0.35, -0.95],
      'flat',
      [0.75, -0.75, 0.1],
    ),
    right: grip(
      [0.1, 1.165, 0.235],
      [0.9, -0.12, -0.45],
      [-0.35, -0.2, -0.92],
      'hold',
      [-0.75, -0.75, 0.15],
    ),
  },
  hips: both(
    'chest',
    [0.215, 1.0, -0.015],
    [-0.45, -0.75, 0.42],
    [-0.92, 0.2, -0.3],
    'hold',
    [0.95, 0.05, -0.5],
  ),
  belt: both(
    'chest',
    [0.15, 1.0, 0.13],
    [-0.5, -0.85, 0.1],
    [-0.2, 0.1, -1],
    'loose',
    [0.9, -0.2, -0.45],
  ),
  /** Seated, hands on the thighs. */
  lap: both('floor', [0.13, 0.62, 0.27], [-0.3, -0.2, 0.93], [0.1, -0.98, -0.2], 'loose', DOWN),
  clasped: {
    on: 'floor',
    left: grip([0.055, 0.63, 0.25], [-0.75, -0.25, 0.6], [-0.35, -0.75, -0.55], 'hold', DOWN),
    right: grip([-0.065, 0.65, 0.27], [0.8, -0.3, 0.5], [0.4, -0.7, -0.6], 'loose', mirror(DOWN)),
  },
  /** Seated or standing at a desk. */
  keys: both(
    'desk',
    [0.115, 0.055, 0.1],
    [-0.12, -0.1, 0.98],
    [0, -0.99, -0.1],
    'type',
    [0.6, -0.75, -0.2],
  ),
  table: both(
    'desk',
    [0.16, 0.05, 0.05],
    [-0.72, -0.05, 0.68],
    [0, -1, -0.05],
    'loose',
    [0.75, -0.6, -0.1],
  ),
  rail: both(
    'desk',
    [0.3, 0.05, -0.05],
    [-0.08, -0.35, 0.93],
    [0, -0.93, -0.35],
    'grip',
    [0.75, -0.55, -0.4],
  ),
  /** Weight on both palms. */
  lean: both(
    'desk',
    [0.33, 0.075, 0.035],
    [-0.2, -0.12, 0.97],
    [0, -0.98, -0.12],
    'flat',
    [0.6, -0.1, -0.8],
  ),
  bench: {
    on: 'desk',
    left: grip([0.13, 0.085, 0.14], [-0.65, -0.35, 0.7], [-0.35, -0.85, -0.3], 'hold', DOWN),
    right: grip([-0.1, 0.13, 0.12], [0.35, -0.45, 0.8], [0.8, -0.5, -0.1], 'grip', mirror(DOWN)),
  },
  wash: both('desk', [0.075, 0.06, 0.2], [-0.45, -0.4, 0.8], [-0.75, -0.4, -0.4], 'hold', DOWN),
  stir: {
    on: 'desk',
    left: grip([0.2, 0.09, 0.1], [-0.4, -0.35, 0.85], [-0.6, -0.75, 0], 'grip', DOWN),
    right: grip(
      [-0.09, 0.25, 0.17],
      [0.25, -0.5, 0.83],
      [0.85, -0.4, -0.2],
      'grip',
      [-0.85, -0.45, -0.1],
    ),
  },
  /** Something to drink, held at the belly; and at the lips. */
  mug: {
    on: 'chest',
    right: grip([-0.115, 1.09, 0.255], [0.75, 0.05, 0.66], [0.62, 0, -0.78], 'grip', mirror(DOWN)),
    then: {
      on: 'head',
      right: grip(
        [-0.175, 1.415, 0.235],
        [0.9, 0.28, -0.12],
        [-0.05, -0.25, -0.95],
        'grip',
        [-0.8, -0.55, 0.2],
      ),
      every: [7, 22],
      stay: [1.4, 2.4],
    },
  },
  /** A meal: fork to plate, fork to mouth. */
  eat: {
    on: 'desk',
    left: grip(
      [0.17, 0.045, 0.045],
      [-0.75, -0.05, 0.65],
      [0, -1, -0.05],
      'loose',
      [0.75, -0.6, -0.1],
    ),
    right: grip(
      [-0.155, 0.13, 0.13],
      [0.55, -0.5, 0.67],
      [0.6, -0.75, -0.25],
      'pinch',
      [-0.8, -0.55, -0.1],
    ),
    then: {
      on: 'head',
      right: grip(
        [-0.205, 1.425, 0.275],
        [0.86, 0.16, -0.48],
        [-0.35, -0.55, -0.75],
        'pinch',
        [-0.8, -0.6, 0.1],
      ),
      every: [2.5, 7],
      stay: [0.8, 1.3],
      bow: 0.12,
    },
  },
  /** Both hands on a stick that reaches the floor. */
  broom: {
    on: 'floor',
    left: grip([0.13, 0.98, 0.36], [-0.72, -0.1, 0.68], [-0.35, -0.85, -0.4], 'grip', DOWN),
    right: grip([-0.1, 1.2, 0.2], [0.42, 0.25, 0.87], [0.85, 0.2, -0.48], 'grip', mirror(DOWN)),
  },
  /** A flat iron on its board. */
  iron: {
    on: 'desk',
    left: grip([0.2, 0.03, 0.14], [-0.35, -0.08, 0.93], [0, -1, -0.08], 'flat', DOWN),
    right: grip(
      [-0.16, 0.14, 0.17],
      [0.42, -0.12, 0.9],
      [0.02, -0.99, -0.12],
      'grip',
      mirror(DOWN),
    ),
  },
  tablet: {
    on: 'chest',
    left: grip([0.13, 1.055, 0.3], [-0.55, 0.12, 0.6], [-0.12, 0.93, -0.3], 'hold', DOWN),
    right: grip(
      [-0.075, 1.16, 0.29],
      [0.42, -0.25, 0.85],
      [0.2, -0.93, -0.3],
      'point',
      mirror(DOWN),
    ),
  },
  book: both('chest', [0.115, 1.03, 0.29], [-0.35, 0.3, 0.85], [-0.42, 0.75, -0.5], 'hold', DOWN),
  cards: {
    on: 'chest',
    left: grip([0.075, 1.06, 0.28], [-0.35, 0.6, 0.6], [-0.75, 0.1, -0.6], 'pinch', DOWN),
    right: grip([-0.1, 1.03, 0.27], [0.4, 0.3, 0.8], [0.8, 0.1, -0.5], 'pinch', mirror(DOWN)),
  },
  /** At the panel in front of them, standing. */
  panel: {
    on: 'floor',
    left: grip([0.15, 1.12, 0.42], [-0.15, 0.25, 0.95], [-0.1, -0.95, 0.25], 'type', DOWN),
    right: grip([-0.13, 1.24, 0.42], [0.1, 0.3, 0.94], [0.05, -0.94, 0.3], 'point', mirror(DOWN)),
  },
  carry: both(
    'chest',
    [0.19, 1.0, 0.33],
    [-0.35, 0.15, 0.92],
    [-0.92, 0.2, -0.33],
    'hold',
    [0.75, -0.6, -0.3],
  ),
  /** Fingertips at the end of the brow, the hand in line with the forearm, palm down. */
  salute: {
    on: 'head',
    right: grip(
      [-0.222, 1.53, 0.112],
      [0.815, 0.579, 0],
      [0.49, -0.69, -0.5],
      'blade',
      [-0.95, 0.05, 0.3],
    ),
  },
  headset: {
    on: 'chest',
    left: grip(
      [0.135, 1.475, 0.07],
      [-0.12, 0.93, -0.1],
      [-0.95, 0.05, -0.2],
      'pinch',
      [0.7, -0.5, 0.45],
    ),
  },
  bars: both(
    'desk',
    [0.23, 0.045, -0.02],
    [-0.05, -0.3, 0.95],
    [-0.1, -0.95, -0.3],
    'grip',
    [0.6, -0.7, -0.3],
  ),
} satisfies Record<string, Hold>;

export type HoldName = keyof typeof HOLDS;
