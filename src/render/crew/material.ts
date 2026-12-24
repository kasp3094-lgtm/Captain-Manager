/**
 * How people look: skin with blood under it, woven cloth with its folds, wet eyes and hair in
 * strands. One shader for everything solid and one for hair; what differs per person (colours,
 * age, where they look) is in uniforms.
 */
import {
  DoubleSide,
  GLSL3,
  RawShaderMaterial,
  Vector2,
  Vector3,
  Vector4,
  type CompressedArrayTexture,
  type Texture,
} from 'three';
import { REFLECTION, SURFACE } from '../glsl';
import type { SurfaceInfo } from '../shipMaterial';
import { MATERIAL } from './parts';

export const BONES = 53;

const VERTEX = /* glsl */ `
precision highp float;
precision highp int;
uniform mat4 projectionMatrix, viewMatrix;
uniform vec4 uBones[${BONES * 3}];
in vec4 position; // 1/16384 m, and how open to the light
in vec4 aNormal; // and what it is made of
in vec2 aUv;
in vec4 aJoints;
in vec4 aWeights;
in vec4 aTint; // and which outfit's sheet
out vec3 vPos;
out vec3 vNormal;
out vec3 vRest;
centroid out vec2 vUv;
out float vOpen;
flat out vec3 vTint;
flat out int vMaterial;
flat out float vSheet;

void main() {
  vec4 p = vec4(position.xyz / 16384.0, 1.0);
  vec3 n = aNormal.xyz / 127.0;
  vec4 r0 = vec4(0.0), r1 = vec4(0.0), r2 = vec4(0.0);
  for (int k = 0; k < 4; k++) {
    int b = int(aJoints[k]) * 3;
    float w = aWeights[k];
    r0 += uBones[b] * w;
    r1 += uBones[b + 1] * w;
    r2 += uBones[b + 2] * w;
  }
  vPos = vec3(dot(r0, p), dot(r1, p), dot(r2, p));
  vNormal = vec3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
  vRest = p.xyz;
  vUv = aUv / 16384.0;
  vOpen = position.w / 32640.0;
  vTint = pow(aTint.rgb / 255.0, vec3(2.2));
  vSheet = aTint.a;
  vMaterial = int(aNormal.w + 0.5);
  gl_Position = projectionMatrix * viewMatrix * vec4(vPos, 1.0);
}
`;

const COMMON = /* glsl */ `
precision highp float;
precision highp int;
precision highp sampler2DArray;
uniform vec3 cameraPosition;
uniform vec3 uAir[8]; // light near the floor and at eye height: even part, slopes along x, y, z
uniform vec2 uFloor; // the floor under them, and one over the height between both
in vec3 vPos;
in vec3 vNormal;
in vec3 vRest;
centroid in vec2 vUv;
in float vOpen;
flat in vec3 vTint;
flat in int vMaterial;
flat in float vSheet;
out vec4 outColor;
${REFLECTION}
${SURFACE}
vec3 lightA, lightX, lightY, lightZ;
void air(vec3 p) {
  float t = clamp((p.y - uFloor.x - 0.4) * uFloor.y, 0.0, 1.0);
  lightA = mix(uAir[0], uAir[4], t);
  lightX = mix(uAir[1], uAir[5], t);
  lightY = mix(uAir[2], uAir[6], t);
  lightZ = mix(uAir[3], uAir[7], t);
}
vec3 lit(vec3 n) { return max(lightA * 0.26, lightA + lightX * n.x + lightY * n.y + lightZ * n.z); }
vec3 mainLight() { return vec3(lum(lightX), lum(lightY), lum(lightZ)) / max(2.0 * lum(lightA), 1e-4); }
`;

const SOLID = /* glsl */ `
${COMMON}
uniform sampler2DArray uWearN, uWearM, uSkin, uSurfS;
uniform sampler2D uSkinN;
uniform vec3 uHair, uTrim, uSecond, uIris;
uniform vec4 uFace; // blood, stubble, freckles, age
uniform vec4 uHead; // scalp hair, below this height only, brows, lips
uniform vec2 uGaze;
uniform vec4 uDetail; // pages of the ship's surfaces: cloth, leather, rubber, felt
uniform float uTime;

/** Tilts the surface by a bump, with axes taken from how the texture lies on the screen. */
vec3 tilt(vec3 g, vec2 uv, vec2 bump, float strength) {
  vec3 px = dFdx(vPos), py = dFdy(vPos);
  vec2 ux = dFdx(uv), uy = dFdy(uv);
  vec3 perpY = cross(py, g), perpX = cross(g, px);
  vec3 t = perpY * ux.x + perpX * uy.x, b = perpY * ux.y + perpX * uy.y;
  float inv = inversesqrt(max(max(dot(t, t), dot(b, b)), 1e-20));
  return normalize(g * sqrt(max(0.05, 1.0 - dot(bump, bump))) + (t * inv * bump.x + b * inv * bump.y) * strength);
}
float hash(float x) { return fract(sin(x * 91.17) * 43758.5); }

void main() {
  vec3 v = normalize(cameraPosition - vPos);
  vec3 g = normalize(vNormal);
  float inside = gl_FrontFacing ? 1.0 : 0.45;
  if (!gl_FrontFacing) g = -g;
  air(vPos);
  vec3 dir = mainLight();
  vec3 albedo = vTint, n = g, diffuse;
  float rough = 0.6, metal = 0.0, open = vOpen * inside, fuzz = 0.0;
  bool done = false;

  if (vMaterial == ${MATERIAL.skin}) {
    vec2 uv = vec2(vUv.x, 1.0 - vUv.y);
    vec4 a = texture(uSkin, vec3(uv, 0.0)), b = texture(uSkin, vec3(uv, 1.0));
    vec4 m = texture(uSkinN, uv);
    vec2 bump = (m.xy * 2.0 - 1.0) * 0.85 + (m.zw * 2.0 - 1.0) * uFace.w;
    n = tilt(g, vUv, bump, 1.0);
    float pale = smoothstep(0.02, 0.45, lum(vTint));
    albedo *= 0.52 + 0.96 * a.r;
    albedo *= mix(vec3(1.0), mix(vec3(0.86, 0.62, 0.62), vec3(1.10, 0.66, 0.60), pale), clamp((a.g - 0.10) * uFace.x, 0.0, 1.0));
    albedo = mix(albedo, albedo * mix(vec3(0.85, 0.60, 0.62), vec3(0.92, 0.50, 0.48), pale), a.b * uHead.w);
    albedo *= 1.0 - b.b * uFace.z * vec3(0.35, 0.52, 0.62);
    // Hair drawn on the skin: brows, stubble, and the scalp showing between strands.
    vec3 root = uHair * 0.55 + 0.004;
    float scalp = b.g * uHead.x * smoothstep(uHead.y + 0.004, uHead.y - 0.006, vRest.y);
    albedo = mix(albedo, root, clamp(scalp, 0.0, 0.94));
    albedo = mix(albedo, albedo * 0.55 + root * 0.25, b.r * uFace.y);
    albedo = mix(albedo, root * 0.9, a.a * uHead.z);
    float hairy = max(scalp, a.a * uHead.z);
    rough = clamp(0.62 - 0.34 * b.a + 0.10 * uFace.y * b.r + hairy * 0.3, 0.28, 0.9);
    // Light travels a little way through skin, red the farthest.
    vec3 soft = normalize(mix(g, n, 0.25)), mid = normalize(mix(g, n, 0.6));
    diffuse = vec3(lit(soft).r, lit(mid).g, lit(n).b);
    vec3 through = lightA * vec3(0.22, 0.05, 0.03) * (1.0 - hairy);
    diffuse += through * smoothstep(0.7, -0.4, dot(normalize(dir + 1e-4), g)) * 0.5;
    open *= 0.55 + 0.45 * smoothstep(0.22, 0.45, a.r);
  } else if (vMaterial == ${MATERIAL.cloth}) {
    vec2 uv = vec2(vUv.x, 1.0 - vUv.y);
    vec4 s = texture(uWearN, vec3(uv, vSheet)), m = texture(uWearM, vec3(uv, vSheet));
    vec4 weave = texture(uSurfS, vec3(vUv * 5.2, uDetail.x));
    vec2 bump = s.xy * 2.0 - 1.0 + (weave.xy * 2.0 - 1.0) * 0.55;
    n = tilt(g, vUv, bump, 1.0);
    albedo = mix(albedo, uSecond, m.g);
    albedo = mix(albedo, uTrim, m.r);
    albedo *= 0.42 + 1.16 * m.b;
    albedo = mix(albedo, vec3(0.55, 0.53, 0.50), m.a * 0.9);
    metal = m.a * 0.9;
    rough = mix(mix(0.72, 0.92, weave.z), 0.36, m.a);
    open *= s.b;
    fuzz = 0.30 * (1.0 - m.a);
    diffuse = lit(n);
  } else if (vMaterial == ${MATERIAL.eye}) {
    // The ball is drawn here: the coloured ring follows the gaze, the rest is white and wet.
    vec2 q = (vUv - 0.5) * 4.0 - uGaze;
    float r = length(q), a = atan(q.y, q.x);
    float px = fwidth(r) + 1e-4;
    float ring = 0.50, pupil = 0.185;
    float streak = 0.5 + 0.5 * sin(a * 23.0 + 3.0 * sin(a * 7.0)) * sin(a * 41.0 + r * 9.0);
    vec3 iris = uIris * (0.45 + 0.9 * streak * smoothstep(ring, pupil, r) + 0.55 * smoothstep(0.42, 0.28, r));
    iris *= 0.35 + 0.65 * smoothstep(ring + 0.01, ring - 0.10, r);
    iris = mix(vec3(0.006), iris, smoothstep(pupil - px, pupil + px + 0.02, r));
    vec3 white = vec3(0.70, 0.66, 0.62) * mix(vec3(1.0), vec3(0.95, 0.62, 0.55), smoothstep(0.70, 1.25, r) * 0.7);
    float edge = smoothstep(ring + 0.035 + px, ring - 0.035 - px, r);
    albedo = mix(white, iris, edge);
    // Shaded by the lids, more from above.
    open = 0.80 - 0.55 * smoothstep(0.05, 0.62, (vUv.y - 0.5) * 4.0) - 0.25 * smoothstep(0.6, 1.1, abs(vUv.x - 0.5) * 4.0);
    // The clear front bulges, and catches the lamps.
    rough = 0.07;
    diffuse = lit(normalize(g + vec3(0.0, 0.25, 0.0)));
  } else if (vMaterial == ${MATERIAL.mouth}) {
    rough = 0.25;
    open *= 0.55;
    diffuse = lit(g);
  } else {
    float page = vMaterial == ${MATERIAL.leather} ? uDetail.y : vMaterial == ${MATERIAL.felt} ? uDetail.w : uDetail.z;
    vec4 s = texture(uSurfS, vec3(vUv * 3.0, page));
    n = tilt(g, vUv, s.xy * 2.0 - 1.0, 0.8);
    rough = vMaterial == ${MATERIAL.leather} ? 0.42 + 0.3 * s.z : vMaterial == ${MATERIAL.metal} ? 0.28 : 0.55 + 0.35 * s.z;
    metal = vMaterial == ${MATERIAL.metal} ? 0.9 : 0.0;
    fuzz = vMaterial == ${MATERIAL.felt} ? 0.4 : 0.0;
    diffuse = lit(n);
  }
  float nv = clamp(dot(n, v), 0.0, 1.0);
  vec3 shine = shade(vPos, v, n, metal > 0.5 ? albedo : vec3(0.0), rough, metal, lightA, dir, open);
  if (vMaterial == ${MATERIAL.skin}) shine *= 0.75;
  vec3 c = albedo * (1.0 - metal) * diffuse * mix(0.32, 1.0, open) + shine * mix(0.35, 1.0, open);
  c += albedo * diffuse * fuzz * pow(1.0 - nv, 3.0) * 1.6;
  outColor = vec4(c, 1.0);
}
`;

const HAIR = /* glsl */ `
${COMMON}
uniform sampler2D uStrands;
uniform vec4 uCoat; // grey strands, shine
void main() {
  vec2 uv = vec2(vUv.x, 1.0 - vUv.y);
  vec4 s = texture(uStrands, uv);
  // Keep strands from thinning out in the distance, and their edges one pixel wide.
  vec2 texel = uv * vec2(1024.0, 512.0);
  float level = max(0.0, 0.5 * log2(max(dot(dFdx(texel), dFdx(texel)), dot(dFdy(texel), dFdy(texel)))));
  float a = s.a * (1.0 + level * 0.32);
  a = clamp((a - 0.42) / max(fwidth(a), 0.08) + 0.5, 0.0, 1.0);
#ifdef CUT
  if (a < 0.5) discard;
#else
  if (a < 0.02) discard;
#endif
  vec3 v = normalize(cameraPosition - vPos);
  vec3 n = normalize(vNormal);
  air(vPos);
  vec3 dir = mainLight();
  // The way the strand runs.
  vec3 px = dFdx(vPos), py = dFdy(vPos);
  vec2 ux = dFdx(vUv), uy = dFdy(vUv);
  vec3 t = px * uy.x - py * ux.x;
  t = normalize(t + n * 1e-5);
  float grey = step(s.g, uCoat.x);
  vec3 base = mix(vTint, vec3(0.42, 0.41, 0.40), grey);
  vec3 albedo = base * (0.35 + 1.25 * s.r);
  vec3 e = lit(normalize(n + dir * 0.35));
  vec3 l = normalize(dir + n * 0.25 + vec3(0.0, 0.05, 0.0));
  float strength = clamp(length(dir) * 1.4, 0.15, 1.0);
  vec3 h = normalize(l + v);
  float shift = (s.r - 0.5) * 0.35;
  float th1 = dot(normalize(t + n * (0.10 + shift)), h), th2 = dot(normalize(t - n * (0.18 - shift)), h);
  float s1 = pow(sqrt(max(0.0, 1.0 - th1 * th1)), 90.0), s2 = pow(sqrt(max(0.0, 1.0 - th2 * th2)), 22.0);
  float facing = clamp(dot(n, l) * 0.7 + 0.45, 0.0, 1.0);
  vec3 shine = lightA * strength * facing * (s1 * 0.10 * uCoat.y + s2 * 0.55 * (base + 0.03));
  float open = vOpen * (0.55 + 0.45 * s.b);
  outColor = vec4(albedo * e * open * 0.92 + shine * open * 1.6, a);
}
`;

export interface CrewTextures {
  readonly wearN: CompressedArrayTexture;
  readonly wearM: CompressedArrayTexture;
  readonly skin: CompressedArrayTexture;
  readonly skinN: Texture;
  readonly strands: Texture;
}

/** The two materials of one person. Their uniforms are shared: set once, used by both. */
export interface CrewMaterial {
  readonly solid: RawShaderMaterial;
  readonly hair: RawShaderMaterial;
  readonly uniforms: ReturnType<typeof personUniforms>;
}

function personUniforms() {
  return {
    uBones: { value: new Float32Array(BONES * 12) },
    uAir: { value: new Float32Array(24) },
    uFloor: { value: new Vector2(0, 1 / 1.1) },
    uHair: { value: new Vector3() },
    uTrim: { value: new Vector3() },
    uSecond: { value: new Vector3() },
    uIris: { value: new Vector3() },
    uFace: { value: new Vector4(1, 0, 0, 0) },
    uHead: { value: new Vector4(1, 9, 1, 1) },
    uGaze: { value: new Vector2() },
    uCoat: { value: new Vector4(0, 1, 0, 0) },
    // The room they are in: filled from the room's own material.
    uRefl: { value: null as Texture | null },
    uReflInfo: { value: new Vector4(64, 5, 1, 1) },
    uReflTop: { value: 1 },
    uReflCount: { value: 1 },
    uReflAt: { value: Array.from({ length: 12 }, () => new Vector3()) },
    uBoxMin: { value: new Vector3() },
    uBoxMax: { value: new Vector3() },
  };
}

export class CrewMaterials {
  private readonly shared: Record<string, { value: unknown }>;

  constructor(
    maps: CrewTextures,
    surface: CompressedArrayTexture,
    list: readonly SurfaceInfo[],
    lamps: { value: Vector2 },
    time: { value: number },
    /** Smooth hair edges need a picture with several samples per pixel. */
    private readonly smooth: boolean,
  ) {
    const page = (name: string) => list.find((row) => row.name === name)?.layer ?? 0;
    this.shared = {
      uWearN: { value: maps.wearN },
      uWearM: { value: maps.wearM },
      uSkin: { value: maps.skin },
      uSkinN: { value: maps.skinN },
      uStrands: { value: maps.strands },
      uSurfS: { value: surface },
      uDetail: { value: new Vector4(page('cloth'), page('leather'), page('rubber'), page('wool')) },
      uLamps: lamps,
      uTime: time,
    };
  }

  make(): CrewMaterial {
    const uniforms = personUniforms();
    const all = { ...this.shared, ...uniforms };
    const common = { glslVersion: GLSL3, vertexShader: VERTEX, uniforms: all, side: DoubleSide };
    return {
      uniforms,
      solid: new RawShaderMaterial({ ...common, name: 'person', fragmentShader: SOLID }),
      hair: new RawShaderMaterial({
        ...common,
        name: 'hair',
        fragmentShader: HAIR,
        alphaToCoverage: this.smooth,
        defines: this.smooth ? {} : { CUT: '' },
      }),
    };
  }
}
