/**
 * The hands of the clocks on the walls: they show the ship's time. A clock goes round once in 24
 * hours, with midnight on top; its dial is part of the room (`clock` in art/props/furniture.py). All
 * hands of a room are one small mesh, set anew every minute.
 */
import {
  BufferAttribute,
  BufferGeometry,
  DynamicDrawUsage,
  GLSL3,
  Mesh,
  RawShaderMaterial,
  type IUniform,
} from 'three';
import type { Air } from './air';

/**
 * A clock's dial: its middle (x, height, y), which way it faces (degrees clockwise on the plan from
 * starboard), its radius, and by how many hours it differs from the ship's time.
 */
export type WallClock = readonly [number, number, number, number, number, number];

/** Something on the dial: how often it goes round in a day, and its shape when it points up. */
interface Hand {
  readonly rounds: number;
  /** How far in front of the dial, metres. */
  readonly out: number;
  /** Corners aside and up from the middle, in shares of the radius. */
  readonly corners: readonly (readonly [number, number])[];
}

const bar = (width: number, long: number): Hand['corners'] => [
  [-width / 2, -0.15],
  [width / 2, -0.15],
  [width * 0.3, long],
  [-width * 0.3, long],
];
const round = (radius: number, n: number): Hand['corners'] =>
  Array.from({ length: n }, (_, i) => {
    const a = (i / n) * 2 * Math.PI;
    return [radius * Math.cos(a), radius * Math.sin(a)] as const;
  });

export const HANDS = {
  hour: { rounds: 1, out: 0.003, corners: bar(0.09, 0.52) },
  minute: { rounds: 24, out: 0.0045, corners: bar(0.055, 0.82) },
  cap: { rounds: 0, out: 0.006, corners: round(0.075, 10) },
} satisfies Record<string, Hand>;
const ALL: readonly Hand[] = Object.values(HANDS);
const CORNERS = ALL.reduce((sum, hand) => sum + hand.corners.length, 0);

/** Where a hand's corners are at a time of day (minutes), written to `out` from place `at` on. */
export function point(
  [x, height, y, facing, radius, ahead]: WallClock,
  hand: Hand,
  minute: number,
  out: Float32Array,
  at = 0,
): number {
  const turned = 2 * Math.PI * hand.rounds * ((minute / 60 + ahead) / 24);
  const [sin, cos] = [Math.sin(turned), Math.cos(turned)];
  // Whoever looks at a clock that faces starboard has the bow to their right.
  const way = (facing * Math.PI) / 180;
  const [outX, outY] = [Math.sin(way), -Math.cos(way)];
  for (const [aside, up] of hand.corners) {
    const right = (aside * cos + up * sin) * radius;
    out[at++] = x + outY * right + outX * hand.out;
    out[at++] = height + (up * cos - aside * sin) * radius;
    out[at++] = y - outX * right + outY * hand.out;
  }
  return at;
}

export class Clocks {
  readonly mesh: Mesh<BufferGeometry>;
  private readonly places: Float32Array;
  private shown = -1;

  constructor(
    private readonly clocks: readonly WallClock[],
    air: Air,
    /** Height of the room's floor. */
    floor: number,
    material: RawShaderMaterial,
  ) {
    this.places = new Float32Array(clocks.length * CORNERS * 3);
    const light = new Float32Array(clocks.length * CORNERS * 2);
    const index: number[] = [];
    let first = 0;
    for (const [x, height, y] of clocks) {
      const lit = [0, 1].map((night) => {
        const here = new Float32Array(12);
        air.between(x, y, height - floor, 1 - night, night, here);
        return here[1]!;
      });
      for (let k = 0; k < CORNERS; k++) light.set(lit, (first + k) * 2);
      for (const { corners } of ALL) {
        for (let k = 2; k < corners.length; k++) index.push(first, first + k - 1, first + k);
        first += corners.length;
      }
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute(
      'position',
      new BufferAttribute(this.places, 3).setUsage(DynamicDrawUsage),
    );
    geometry.setAttribute('aLight', new BufferAttribute(light, 2));
    geometry.setIndex(index);
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    this.show(0);
  }

  /** Sets the hands to a time of day (minutes). They move on once a minute, like a station's clock. */
  show(time: number): void {
    const minute = Math.floor(time);
    if (minute === this.shown) return;
    this.shown = minute;
    let at = 0;
    for (const clock of this.clocks)
      for (const hand of ALL) at = point(clock, hand, minute, this.places, at);
    this.mesh.geometry.getAttribute('position').needsUpdate = true;
  }
}

/** Black paint in the room's own light. `lamps`: how much of the day's and the night's are on. */
export function handMaterial(lamps: IUniform): RawShaderMaterial {
  return new RawShaderMaterial({
    glslVersion: GLSL3,
    uniforms: { uLamps: lamps },
    vertexShader: /* glsl */ `
precision highp float;
uniform mat4 projectionMatrix, viewMatrix, modelMatrix;
in vec3 position;
in vec2 aLight;
flat out vec2 vLight;
void main() {
  vLight = aLight;
  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0);
}
`,
    fragmentShader: /* glsl */ `
precision highp float;
uniform vec2 uLamps;
flat in vec2 vLight;
out vec4 outColor;
void main() {
  outColor = vec4(vec3(0.015) * dot(vLight, uLamps), 1.0);
}
`,
  });
}
