/**
 * The shadows people cast on the floor. The rooms' light is worked out ahead of time and knows
 * nothing of people, so each gets a patch of floor that darkens under their feet and, more softly,
 * away from the main light, as high as each part of the body is.
 */
import {
  BufferAttribute,
  CustomBlending,
  DstColorFactor,
  DynamicDrawUsage,
  GLSL3,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  RawShaderMaterial,
  ZeroFactor,
} from 'three';
import { BONE, LEFT, RIGHT } from './skeleton';
import type { Person } from './person';

/** The parts of the body that count, and how thick they are (metres). */
const PARTS: readonly (readonly [number, number])[] = [
  [LEFT.foot, 0.085],
  [RIGHT.foot, 0.085],
  [LEFT.ball, 0.075],
  [RIGHT.ball, 0.075],
  [LEFT.calf, 0.1],
  [RIGHT.calf, 0.1],
  [BONE.pelvis, 0.2],
  [BONE.chest, 0.21],
];
const N = PARTS.length;
/** Half the size of a patch. */
const REACH = 1.25;

const VERTEX = /* glsl */ `
precision highp float;
uniform mat4 projectionMatrix, viewMatrix;
in vec3 position;
in vec4 aAt; // middle of the patch, and how strong
in vec2 aLean; // how far the shadow moves per metre of height
${PARTS.map((_, i) => `in vec4 aPart${i};`).join(' ')}
out vec2 vPlace;
flat out vec4 vAt;
flat out vec4 vPart[${N}];
void main() {
  vec3 p = vec3(aAt.x + position.x * ${REACH}, aAt.y, aAt.z + position.y * ${REACH});
  vPlace = position.xy;
  vAt = aAt;
  ${PARTS.map(
    (_, i) => `vPart[${i}] = vec4(aPart${i}.xy + aLean * aPart${i}.z, aPart${i}.zw);`,
  ).join('\n  ')}
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}
`;

const FRAGMENT = /* glsl */ `
precision highp float;
in vec2 vPlace;
flat in vec4 vAt;
flat in vec4 vPart[${N}];
out vec4 outColor;
void main() {
  float light = 1.0;
  vec2 p = vPlace * ${REACH};
  for (int i = 0; i < ${N}; i++) {
    vec4 q = vPart[i]; // where its shadow falls, how high it is, how thick
    float wide = q.w * 0.95 + q.z * 0.42;
    vec2 d = (p - q.xy) / wide;
    light *= 1.0 - min(0.72, 1.15 * q.w * q.w / (wide * wide)) * exp(-0.5 * dot(d, d));
  }
  float edge = smoothstep(1.0, 0.55, length(vPlace));
  outColor = vec4(vec3(mix(1.0, light, vAt.w * edge)), 1.0);
}
`;

export class FloorShadows {
  readonly mesh: Mesh<InstancedBufferGeometry, RawShaderMaterial>;
  private readonly at: InstancedBufferAttribute;
  private readonly lean: InstancedBufferAttribute;
  private readonly parts: readonly InstancedBufferAttribute[];
  private count = 0;

  constructor(private readonly most: number) {
    const geometry = new InstancedBufferGeometry();
    const corners = new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]);
    geometry.setAttribute('position', new BufferAttribute(corners, 3));
    geometry.setIndex([0, 2, 1, 0, 3, 2]);
    const list = (name: string, size: number) => {
      const attribute = new InstancedBufferAttribute(new Float32Array(most * size), size);
      attribute.setUsage(DynamicDrawUsage);
      geometry.setAttribute(name, attribute);
      return attribute;
    };
    this.at = list('aAt', 4);
    this.lean = list('aLean', 2);
    this.parts = PARTS.map((_, i) => list(`aPart${i}`, 4));
    const material = new RawShaderMaterial({
      name: 'shadows',
      glslVersion: GLSL3,
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      transparent: true,
      depthWrite: false,
      blending: CustomBlending,
      blendSrc: DstColorFactor,
      blendDst: ZeroFactor,
      polygonOffset: true,
      polygonOffsetFactor: -1,
      polygonOffsetUnits: -2,
    });
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    this.mesh.matrixAutoUpdate = false;
    // On the floor before anything see-through is drawn on top.
    this.mesh.renderOrder = -1;
  }

  start(): void {
    this.count = 0;
  }

  /** Adds someone's shadow on the floor they stand on. */
  add(person: Person, strength: number): void {
    if (this.count >= this.most || strength < 0.02) return;
    const i = this.count++;
    const { x, y, z } = person.stance;
    this.at.setXYZW(i, x, y + 0.006, z, strength);
    // The slopes of the light at floor height, all three colours together (person.ts).
    const { air } = person;
    const slope = (k: number) => air[k]! + air[k + 1]! + air[k + 2]!;
    const down = Math.max(slope(6), slope(0) * 0.35, 1e-5);
    this.lean.setXY(i, bound(-slope(3) / down), bound(-slope(9) / down));
    PARTS.forEach(([bone, thick], k) => {
      person.bones.where(person.stance, bone, HERE);
      const size = thick * person.stance.scale;
      this.parts[k]!.setXYZW(i, HERE[0]! - x, HERE[2]! - z, Math.max(0, HERE[1]! - y - size), size);
    });
  }

  finish(): void {
    this.mesh.geometry.instanceCount = this.count;
    this.mesh.visible = this.count > 0;
    for (const list of [this.at, this.lean, ...this.parts]) list.needsUpdate = true;
  }
}

const HERE = new Float32Array(3);
const bound = (x: number) => Math.max(-0.7, Math.min(0.7, x));
