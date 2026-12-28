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
import type { ShipMaterials, SurfaceInfo } from '../shipMaterial';
import { MATERIAL } from './parts';
import { ROLLS, SIDES } from './skeleton';

/** The skeleton's, and those that only the shader has. */
const BONES = 53 + ROLLS * SIDES.length;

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
centroid out vec3 vNormal;
out vec3 vRest;
centroid out vec2 vUv;
centroid out float vOpen;
flat out vec3 vTint;
flat out int vMaterial;
flat out float vSheet;
flat out float vSplit;
out float vLayer; // short hair: how far out this layer is, 0 to 1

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
  vSplit = step(127.5, aTint.a); // changes colour at the belt
  vSheet = aTint.a - 128.0 * vSplit;
  vMaterial = int(aNormal.w + 0.5);
  vLayer = 0.0;
  if (vMaterial == ${MATERIAL.fur}) {
    // The whole part of the texture coordinate says which layer it is, and whether it is beard.
    vec2 whole = floor(vUv + 1e-5) + 2.0;
    vUv -= whole - 2.0;
    vSheet = floor(whole.y * 0.5);
    vLayer = (whole.x + 4.0 * mod(whole.y, 2.0) + 1.0) / 6.0;
  }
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
uniform vec4 uKeyAt; // the face a scene is about, and how much a lamp of its own lights it
uniform vec3 uKeyFrom; // the way to that lamp
uniform float uKeyReach; // how far round the face it lights them, in metres
uniform vec4 uHead; // hair painted on the scalp, below this height only, brows, lips
in vec3 vPos;
centroid in vec3 vNormal;
in vec3 vRest;
centroid in vec2 vUv;
centroid in float vOpen;
flat in vec3 vTint;
flat in int vMaterial;
flat in float vSheet;
out vec4 outColor;
${REFLECTION}
${SURFACE}
/**
 * How much hair a balding head still has here: a ring round the back and the sides, which thins out
 * upwards and ends at the temples.
 */
float left() {
  float up = vRest.y - uHead.y + max(0.0, vRest.z - 0.066) + 0.15 * max(0.0, -0.01 - vRest.z);
  up += 0.003 * (sin(vRest.z * 95.0) + sin(vRest.x * 140.0 + 2.0));
  return 1.0 - smoothstep(-0.034, 0.0, up);
}
vec3 lightA, lightX, lightY, lightZ;
void air(vec3 p) {
  float t = clamp((p.y - uFloor.x - 0.4) * uFloor.y, 0.0, 1.0);
  lightA = mix(uAir[0], uAir[4], t);
  lightX = mix(uAir[1], uAir[5], t);
  lightY = mix(uAir[2], uAir[6], t);
  lightZ = mix(uAir[3], uAir[7], t);
}
vec3 lit(vec3 n) { return max(lightA * 0.26, lightA + lightX * n.x + lightY * n.y + lightZ * n.z); }
/** The scene's own lamp: how strongly it reaches p. */
float keyLight(vec3 p) {
  return uKeyAt.w <= 0.0 ? 0.0 : uKeyAt.w * (1.0 - smoothstep(0.35 * uKeyReach, uKeyReach, distance(p, uKeyAt.xyz)));
}
vec3 mainLight() { return vec3(lum(lightX), lum(lightY), lum(lightZ)) / max(2.0 * lum(lightA), 1e-4); }
`;

const SOLID = /* glsl */ `
${COMMON}
uniform sampler2DArray uWearN, uWearM, uSkin, uSurfS;
uniform sampler2D uSkinN;
uniform vec3 uHair, uTrim, uSecond, uIris;
uniform vec4 uLegs; // the colour below the belt, and how high that is
flat in float vSplit;
uniform vec4 uFace; // blood, stubble, freckles, age
uniform vec2 uGaze;
// The edges of the upper and the lower lid on the ball, radians up from its middle.
uniform vec2 uLids;
uniform float uMouth; // how far the mouth is open
uniform float uCover; // under a blanket up to this height (on the resting body)
uniform vec4 uDetail; // pages of the ship's surfaces: cloth, leather, rubber, felt
uniform vec4 uRelief; // how much of the stored bumps each of them has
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
  if (vRest.y < uCover && vSheet < 63.5) discard;
  vec3 v = normalize(cameraPosition - vPos);
  if (vMaterial == ${MATERIAL.eye} || vMaterial == ${MATERIAL.mouth}) {
    // Seen edge-on, a triangle's depth can be far off (without a graphics card it is), and sparks of
    // white eye and teeth would shine through the skin.
    vec3 px = dFdx(vPos), py = dFdy(vPos);
    float deep = abs(dot(px, v)) + abs(dot(py, v));
    if (deep > 8.0 * (length(px - v * dot(px, v)) + length(py - v * dot(py, v)))) discard;
  }
  vec3 g = normalize(vNormal);
  // Cloth has two sides. Skin, eyes and teeth are closed: where a little of their far side shows along
  // an outline, it takes the light of the near one, or it would glint.
  bool back = !gl_FrontFacing && vMaterial != ${MATERIAL.skin} && vMaterial != ${MATERIAL.eye} && vMaterial != ${MATERIAL.mouth};
  float inside = back ? 0.45 : 1.0;
  if (back) g = -g;
  air(vPos);
  float key = keyLight(vPos);
  vec3 dir = mix(mainLight(), uKeyFrom * 0.72, min(1.0, key));
  vec3 albedo = vTint, n = g, diffuse, turned = vec3(-2.0);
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
    albedo *= mix(vec3(1.0), mix(vec3(0.90, 0.72, 0.72), vec3(1.06, 0.74, 0.70), pale), clamp((a.g - 0.10) * uFace.x, 0.0, 1.0));
    albedo = mix(albedo, albedo * mix(vec3(0.85, 0.60, 0.62), vec3(0.92, 0.50, 0.48), pale), a.b * uHead.w);
    albedo *= 1.0 - b.b * uFace.z * vec3(0.35, 0.52, 0.62);
    // Hair drawn on the skin: brows, stubble, and the scalp showing between strands.
    vec3 root = uHair * 0.55 + 0.004;
    float scalp = b.g * uHead.x * left();
    albedo = mix(albedo, root, clamp(scalp, 0.0, 0.94));
    albedo = mix(albedo, albedo * 0.55 + root * 0.25, min(1.0, b.r * uFace.y));
    albedo = mix(albedo, root * 0.9, a.a * uHead.z);
    float hairy = max(scalp, a.a * uHead.z);
    rough = clamp(0.68 - 0.24 * b.a + 0.08 * uFace.y * b.r + hairy * 0.3, 0.38, 0.9);
    // Light travels a little way through skin, red the farthest.
    vec3 soft = normalize(mix(g, n, 0.25)), mid = normalize(mix(g, n, 0.6));
    diffuse = vec3(lit(soft).r, lit(mid).g, lit(n).b);
    turned = (vec3(dot(soft, uKeyFrom), dot(mid, uKeyFrom), dot(n, uKeyFrom)) + vec3(0.42, 0.26, 0.18)) / vec3(1.42, 1.26, 1.18);
    vec3 through = lightA * vec3(0.16, 0.05, 0.035) * (1.0 - hairy);
    diffuse += through * smoothstep(0.7, -0.4, dot(normalize(dir + 1e-4), g)) * 0.5;
    open *= 0.55 + 0.45 * smoothstep(0.22, 0.45, a.r);
  } else if (vMaterial == ${MATERIAL.cloth}) {
    vec2 uv = vec2(vUv.x, 1.0 - vUv.y);
    vec4 s = texture(uWearN, vec3(uv, vSheet)), m = texture(uWearM, vec3(uv, vSheet));
    vec4 weave = texture(uSurfS, vec3(vUv * 5.2, uDetail.x));
    vec2 bump = s.xy * 2.0 - 1.0 + (weave.xy * 2.0 - 1.0) * 0.55 * uRelief.x;
    n = tilt(g, vUv, bump, 1.0);
    float below = smoothstep(uLegs.w + 0.001, uLegs.w - 0.001, vRest.y) * step(abs(vRest.x), 0.3);
    albedo = mix(albedo, uLegs.rgb, vSplit * below);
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
    float ring = 0.43, pupil = 0.165;
    float streak = 0.5 + 0.5 * sin(a * 23.0 + 3.0 * sin(a * 7.0)) * sin(a * 41.0 + r * 9.0);
    vec3 iris = uIris * (0.45 + 0.9 * streak * smoothstep(ring, pupil, r) + 0.55 * smoothstep(0.36, 0.24, r));
    iris *= 0.35 + 0.65 * smoothstep(ring + 0.01, ring - 0.10, r);
    iris = mix(vec3(0.006), iris, smoothstep(pupil - px, pupil + px + 0.02, r));
    vec3 white = vec3(0.54, 0.51, 0.48) * mix(vec3(1.0), vec3(0.95, 0.62, 0.55), smoothstep(0.70, 1.25, r) * 0.7);
    float edge = smoothstep(ring + 0.035 + px, ring - 0.035 - px, r);
    albedo = mix(white, iris, edge);
    // Shaded by the lids, more from above and in the corners.
    vec2 on = (vUv - 0.5) * 4.0;
    open = 0.82 - 0.42 * smoothstep(uLids.x - 0.30, uLids.x + 0.02, on.y) - 0.15 * smoothstep(uLids.y + 0.10, uLids.y, on.y) - 0.38 * smoothstep(0.45, 1.0, abs(on.x));
    // The clear front bulges, and catches the lamps.
    rough = 0.07;
    diffuse = lit(normalize(g + vec3(0.0, 0.25, 0.0)));
  } else if (vMaterial == ${MATERIAL.mouth}) {
    // Teeth, tongue and palate: deep in shadow unless the mouth is open.
    rough = 0.55;
    open = 0.0;
    if (vUv.y > 0.95) {
      // One tooth after the other, each a little round, darker towards the gums; the back ones are
      // lost in the dark.
      float tooth = vUv.x * 8.0, high = vUv.y - 1.0, side = fract(tooth) - 0.5;
      n = normalize(g + cross(vec3(0.0, 1.0, 0.0), g) * side * 0.7);
      float gap = smoothstep(0.43 - 0.12 * smoothstep(0.85, 1.0, high), 0.5, abs(side));
      albedo = mix(albedo, vec3(0.30, 0.085, 0.075), 1.0 - smoothstep(0.38, 0.44, high - 0.5 * side * side));
      albedo *= 1.0 - 0.5 * gap * (1.0 - smoothstep(0.15, 0.5, fwidth(tooth)));
      albedo = mix(albedo, vec3(0.14, 0.03, 0.028), smoothstep(2.2, 4.4, abs(tooth)));
      rough = 0.35;
      open = 0.6 * uMouth * high * (1.0 - smoothstep(1.0, 4.5, abs(tooth)));
    }
    albedo *= 0.15 + 0.80 * uMouth;
    diffuse = lit(n);
  } else {
    vec2 page = vMaterial == ${MATERIAL.leather} ? vec2(uDetail.y, uRelief.y) : vMaterial == ${MATERIAL.felt} ? vec2(uDetail.w, uRelief.w) : vec2(uDetail.z, uRelief.z);
    vec4 s = texture(uSurfS, vec3(vUv * 3.0, page.x));
    n = tilt(g, vUv, (s.xy * 2.0 - 1.0) * page.y, 0.8);
    rough = vMaterial == ${MATERIAL.leather} ? 0.42 + 0.3 * s.z : vMaterial == ${MATERIAL.metal} ? 0.28 : 0.55 + 0.35 * s.z;
    metal = vMaterial == ${MATERIAL.metal} ? 0.9 : 0.0;
    fuzz = vMaterial == ${MATERIAL.felt} ? 0.4 : 0.0;
    diffuse = lit(n);
  }
  vec3 glow = vec3(0.0);
  if (vMaterial == ${MATERIAL.screen}) {
    // A page of text and a picture, too small to read.
    vec2 q = fract(vUv * vec2(4.0, 6.0)), row = floor(vUv * vec2(4.0, 90.0));
    float line = step(0.45, fract(vUv.y * 90.0)) * step(fract(vUv.x * 4.0), 0.35 + 0.6 * hash(row.y + row.x * 7.0));
    glow = vTint * (0.10 + 0.55 * line + 0.25 * step(0.8, q.y));
    albedo = vec3(0.02);
    rough = 0.15;
    n = g;
    fuzz = 0.0;
  }
  if (key > 0.0) {
    if (turned.x < -1.5) turned = vec3((dot(n, uKeyFrom) + 0.15) / 1.15);
    diffuse = diffuse * (1.0 - 0.45 * min(1.0, key)) + lightA * vec3(1.06, 1.0, 0.92) * key * 1.55 * max(vec3(0.0), turned) * mix(0.5, 1.0, open);
  }
  float nv = clamp(dot(n, v), 0.0, 1.0);
  vec3 shine = shade(vPos, v, n, metal > 0.5 ? albedo : vec3(0.0), rough, metal, lightA, dir, open);
  if (vMaterial == ${MATERIAL.skin}) shine *= 0.62 * smoothstep(0.10, 0.75, open);
  // Lids and lashes keep the lamps off the white of the eye; only the clear front catches them.
  if (vMaterial == ${MATERIAL.eye}) shine *= mix(0.10, 1.0, smoothstep(0.85, 0.50, length(vUv - 0.5) * 4.0));
  vec3 c = albedo * (1.0 - metal) * diffuse * mix(0.32, 1.0, open) + shine * mix(0.35, 1.0, open);
  c += albedo * diffuse * fuzz * pow(1.0 - nv, 3.0) * 1.6 + glow;
  outColor = vec4(sane(c), 1.0);
}
`;

const HAIR = /* glsl */ `
${COMMON}
uniform sampler2D uStrands;
uniform sampler2DArray uSkin;
uniform vec4 uCoat; // grey strands, shine
in float vLayer;

vec3 hash3(vec2 p) {
  vec3 q = vec3(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)), dot(p, vec2(419.2, 371.9)));
  return fract(sin(q) * 43758.5453);
}

void main() {
  float a, tone, grey, deep;
  vec3 n = normalize(vNormal), t;
  if (vMaterial == ${MATERIAL.fur}) {
    // Layers of short hair: a dot for every strand, thinner the farther out.
    vec4 zone = texture(uSkin, vec3(vUv.x, 1.0 - vUv.y, 1.0));
    float thick = vSheet > 0.5 ? smoothstep(0.05, 0.85, zone.r) : smoothstep(0.05, 0.75, zone.g * uHead.x);
    vec2 q = vUv * vec2(2048.0, 1024.0) * 0.5;
    vec2 cell = floor(q);
    vec3 r = hash3(cell);
    float px = max(length(dFdx(q)), length(dFdy(q)));
    float tall = (0.55 + 0.45 * r.z) * (0.25 + 0.75 * thick);
    float wide = 0.62 * sqrt(max(0.0, 1.0 - vLayer / tall));
    float d = length(q - cell - 0.5 - (r.xy - 0.5) * 0.5);
    a = smoothstep(wide + px * 0.5, wide - px * 0.5 - 0.05, d) * step(vLayer, tall);
    // Too small to draw one by one: the share they cover.
    float cover = 0.92 * thick * (1.0 - 0.80 * vLayer);
    // Where hair thins out, single strands are missing.
    float some = vSheet > 0.5 ? 1.0 : left();
    a = mix(a * step(r.y + 0.05, some + step(1.0, some)), cover * some, smoothstep(0.55, 1.6, px)) * smoothstep(0.0, 0.10, thick);
    // Seen from the side the layers come apart: the outer ones would hang round the head as a haze.
    a *= 1.0 - vLayer * smoothstep(0.45, 0.05, abs(dot(n, normalize(cameraPosition - vPos))));
    tone = 0.30 + 0.50 * r.x;
    // Cropped short, single grey hairs would show as white specks: they mix with the others.
    grey = uCoat.x * (0.55 + 0.6 * r.y);
    deep = 0.55 + 0.28 * vLayer;
    t = normalize(cross(n, vec3(1.0, 0.0, 0.01)));
  } else {
    vec2 uv = vec2(vUv.x, 1.0 - vUv.y);
    vec4 s = texture(uStrands, uv);
    // Keep strands from thinning out in the distance, and their edges one pixel wide.
    vec2 texel = uv * vec2(1024.0, 512.0);
    float level = max(0.0, 0.5 * log2(max(dot(dFdx(texel), dFdx(texel)), dot(dFdy(texel), dFdy(texel)))));
    a = s.a * (1.0 + level * 0.32);
    a = clamp((a - 0.42) / max(fwidth(a), 0.08) + 0.5, 0.0, 1.0);
    tone = s.r;
    grey = step(s.g, uCoat.x);
    deep = 0.45 + 0.55 * s.b;
    // The way the strand runs.
    vec3 px = dFdx(vPos), py = dFdy(vPos);
    vec2 ux = dFdx(vUv), uy = dFdy(vUv);
    t = normalize(px * uy.x - py * ux.x + n * 1e-5);
  }
#ifdef CUT
  if (a < 0.5) discard;
#else
  if (a < 0.02) discard;
#endif
  vec3 v = normalize(cameraPosition - vPos);
  air(vPos);
  float key = keyLight(vPos);
  vec3 dir = mix(mainLight(), uKeyFrom * 0.72, min(1.0, key));
  vec3 base = mix(vTint, vec3(0.42, 0.41, 0.40), min(1.0, grey));
  vec3 albedo = base * (0.62 + 0.88 * tone);
  vec3 e = lit(normalize(n + dir * 0.35));
  e = e * (1.0 - 0.45 * min(1.0, key)) + lightA * key * 1.55 * max(0.0, (dot(n, uKeyFrom) + 0.35) / 1.35);
  vec3 l = normalize(dir + n * 0.25 + vec3(0.0, 0.05, 0.0));
  float strength = clamp(length(dir) * 1.4, 0.15, 1.0);
  vec3 h = normalize(l + v);
  float shift = (tone - 0.5) * 0.35;
  float th1 = dot(normalize(t + n * (0.10 + shift)), h), th2 = dot(normalize(t - n * (0.18 - shift)), h);
  float s1 = pow(sqrt(max(0.0, 1.0 - th1 * th1)), 60.0), s2 = pow(sqrt(max(0.0, 1.0 - th2 * th2)), 14.0);
  float facing = clamp(dot(n, l) * 0.7 + 0.45, 0.0, 1.0);
  vec3 shine = lightA * strength * facing * (s1 * 0.13 * uCoat.y + s2 * (0.55 * base + 0.016)) * (0.4 + 0.9 * tone);
  float open = vOpen * deep;
  outColor = vec4(sane(albedo * e * open * 0.95 + shine * open * 1.7), a);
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
    uLegs: { value: new Vector4() },
    uIris: { value: new Vector3() },
    uFace: { value: new Vector4(1, 0, 0, 0) },
    uHead: { value: new Vector4(1, 9, 1, 1) },
    uGaze: { value: new Vector2() },
    uLids: { value: new Vector2(0.25, -0.45) },
    uMouth: { value: 0 },
    uCover: { value: 0 },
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

/** The reach of a lamp for one face: head and shoulders. */
const FACE = 0.85;

export class CrewMaterials {
  private readonly shared: Record<string, { value: unknown }>;
  /** How bright a glint on them may be; shared with the ship. */
  readonly glint: { value: number };
  /** A lamp for the face a scene is about (x, height, y and how strong), the way to it, its reach. */
  readonly keyAt = new Vector4(0, 0, 0, 0);
  readonly keyFrom = new Vector3(0, 1, 0);
  readonly keyReach = { value: FACE };

  constructor(
    maps: CrewTextures,
    surface: CompressedArrayTexture,
    list: readonly SurfaceInfo[],
    { uLamps, uGlint, uTime }: Pick<ShipMaterials['shared'], 'uLamps' | 'uGlint' | 'uTime'>,
    /** Smooth hair edges need a picture with several samples per pixel. */
    private readonly smooth: boolean,
  ) {
    const pages = ['cloth', 'leather', 'rubber', 'wool'].map((name) =>
      list.find((row) => row.name === name),
    );
    this.glint = uGlint;
    this.shared = {
      uWearN: { value: maps.wearN },
      uWearM: { value: maps.wearM },
      uSkin: { value: maps.skin },
      uSkinN: { value: maps.skinN },
      uStrands: { value: maps.strands },
      uSurfS: { value: surface },
      uDetail: { value: new Vector4(...pages.map((row) => row?.layer ?? 0)) },
      uRelief: { value: new Vector4(...pages.map((row) => row?.relief ?? 0)) },
      uLamps,
      uGlint,
      uTime,
      uKeyAt: { value: this.keyAt },
      uKeyFrom: { value: this.keyFrom },
      uKeyReach: this.keyReach,
    };
  }

  /** Gives people round a point a soft lamp of their own, or takes it away (`power` 0). */
  lamp(at: Vector3, from: Vector3, power: number, reach = FACE): void {
    this.keyAt.set(at.x, at.y, at.z, power);
    this.keyFrom.copy(from);
    this.keyReach.value = reach;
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
