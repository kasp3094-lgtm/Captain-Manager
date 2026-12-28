/**
 * The one material of the ship's structure and furniture. Every surface (paint, steel, wood,
 * wool…) is a page in two texture arrays, chosen per corner, so a whole room draws in one go.
 * Edges wear through their paint and dirt gathers where things meet, from data the art pipeline
 * bakes per corner and per light texel.
 */
import {
  CustomBlending,
  DataTexture,
  DoubleSide,
  GLSL3,
  Matrix4,
  OneFactor,
  OneMinusSrcAlphaFactor,
  RawShaderMaterial,
  Vector2,
  Vector3,
  Vector4,
  type CompressedArrayTexture,
  type Texture,
} from 'three';
import type { PassName } from './assets';
import { REFLECTION, SURFACE } from './glsl';

/** A row of public/assets/ship/materials.json. */
export interface SurfaceInfo {
  readonly name: string;
  readonly layer: number;
  readonly tile: number;
  readonly edge: 'metal' | 'light' | 'none';
  /** How steep its bumps are: they are stored stretched, for fine steps on smooth surfaces. */
  readonly relief?: number;
}

const vertex = /* glsl */ `
precision highp float;
precision highp int;
uniform mat4 projectionMatrix, viewMatrix, modelMatrix;
uniform sampler2D uLightA, uLightB, uLightD;
uniform vec2 uLightTop;
#ifdef MOVING
uniform vec3 uAirLight[2], uAirWay[2], uPaint, uAccent;
uniform vec4 uSpan; // heights the light is for; the leaf's width and height
#endif
in vec4 position; // place, and surface * 256 + edge wear
in vec4 aNormal; // octahedral normal, lamp group, glow strength
in vec2 aUv;
in vec2 aLight;
in vec4 aTint;
out vec3 vPos;
// Centroid: at a thin edge these must be read inside the triangle. Outside it they can be anything,
// light less than none included.
centroid out vec3 vNormal;
centroid out vec2 vUv;
centroid out vec2 vLight;
centroid out vec3 vTint;
centroid out float vEdge;
flat out int vLayer;
flat out vec2 vGlow;
flat out float vCorner;
centroid out vec3 vDay;
centroid out vec3 vNight;
centroid out vec4 vDir;

vec3 fromOct(vec2 e) {
  vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
  if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0);
  return normalize(n);
}
void main() {
  vec4 world = modelMatrix * vec4(position.xyz, 1.0);
  vPos = world.xyz;
  vNormal = fromOct(max(aNormal.xy / 127.0, -1.0));
  float bits = position.w < 0.0 ? position.w + 65536.0 : position.w;
  float layer = floor(bits / 256.0);
  vLayer = int(layer);
  vEdge = (bits - layer * 256.0) / 255.0;
#ifdef PICTURE
  vUv = aUv / 32767.0; // and the page, or which screen, is in the edge-wear byte
#else
  vUv = aUv / 512.0;
#endif
  vLight = aLight / 16.0;
  vTint = pow(aTint.rgb, vec3(2.2));
  float group = aNormal.z < 0.0 ? aNormal.z + 256.0 : aNormal.z;
  float strength = aNormal.w < 0.0 ? aNormal.w + 256.0 : aNormal.w;
  vCorner = group >= 128.0 ? 1.0 : 0.0;
  vGlow = vec2(mod(group, 128.0), strength / 255.0 * 12.0);
  vDay = vNight = vec3(0.0);
  vDir = vec4(0.0);
#ifdef MOVING
  // Things that move are lit by the air of the room, not by the baked sheets.
  vNormal = normalize(mat3(modelMatrix) * vNormal);
  vCorner = 1.0;
  if (min(aTint.r, min(aTint.g, aTint.b)) > 0.998) vTint = uPaint;
  else if (min(aTint.r, min(aTint.g, aTint.b)) > 0.994) vTint = uAccent;
  else if (min(aTint.r, min(aTint.g, aTint.b)) > 0.990) vTint = uPaint * 0.55; // between the ribs
  float high = clamp((world.y - uSpan.x) / (uSpan.y - uSpan.x), 0.0, 1.0);
  vDay = mix(uAirLight[0], uAirLight[1], high);
  vec3 local = position.xyz * length(modelMatrix[0].xyz);
  float edge = min(uSpan.w - local.y, uSpan.z - abs(local.x));
  vDir = vec4(mix(uAirWay[0], uAirWay[1], high), 0.42 + 0.53 * smoothstep(0.0, 0.16, edge));
#else
#ifdef OUTSIDE
  // A ship lies as it likes in the sun, and its surfaces with it.
  mat3 turn = mat3(modelMatrix) / length(modelMatrix[0].xyz);
  vNormal = turn * vNormal;
#endif
  if (vCorner > 0.5) {
    ivec2 at = ivec2(vLight);
    vec3 a = texelFetch(uLightA, at, 0).rgb, b = texelFetch(uLightB, at, 0).rgb;
    vDay = a * a * uLightTop.x;
    vNight = b * b * uLightTop.y;
    vec4 d = texelFetch(uLightD, at, 0);
    vDir = vec4(d.xyz * 2.0 - 1.0, d.w);
#ifdef OUTSIDE
    vDir.xyz = turn * vDir.xyz;
#endif
  }
#endif
  gl_Position = projectionMatrix * viewMatrix * world;
}
`;

const fragment = /* glsl */ `
precision highp float;
precision highp int;
precision highp sampler2DArray;
uniform sampler2DArray uSurfC, uSurfS;
uniform sampler2D uNoise, uLightA, uLightB, uLightD;
uniform vec2 uLightTop, uLightSize;
uniform vec3 cameraPosition;
uniform vec3 uSurf[32]; // 1 / tile size, what worn edges show, how steep the bumps are
uniform float uGrime, uTime;
uniform vec3 uDusk;
uniform sampler2DArray uPictures;
in vec3 vPos;
centroid in vec3 vNormal;
centroid in vec2 vUv;
centroid in vec2 vLight;
centroid in vec3 vTint;
centroid in float vEdge;
flat in int vLayer;
flat in vec2 vGlow;
flat in float vCorner;
centroid in vec3 vDay;
centroid in vec3 vNight;
centroid in vec4 vDir;
out vec4 outColor;
${REFLECTION}
${SURFACE}
#ifdef OUTSIDE
uniform highp sampler2DShadow uShade; // how far the sun's light gets
uniform mat4 uShadeFrom;
uniform vec3 uSunWay, uSunLight, uFill;
uniform float uShadeStep; // how wide a pixel of the shadows is
/** How much of the sun reaches a point: looked up a little off the surface, or it would shade itself. */
float sunAt(vec3 p, vec3 g) {
  vec2 texel = 1.0 / vec2(textureSize(uShade, 0));
  float slope = 1.0 - clamp(dot(g, uSunWay), 0.0, 1.0);
  vec4 q = uShadeFrom * vec4(p + g * uShadeStep * (0.85 + 1.7 * slope), 1.0);
  vec3 at = q.xyz * 0.5 + 0.5;
  if (at.x < 0.0 || at.y < 0.0 || at.x > 1.0 || at.y > 1.0) return 1.0;
  float sum = 0.0;
  for (int i = 0; i < 4; i++) {
    vec2 o = vec2(i < 2 ? -0.5 : 0.5, (i & 1) == 0 ? -0.5 : 0.5);
    sum += texture(uShade, vec3(at.xy + o * texel, at.z - 0.0004));
  }
  return sum * 0.25;
}
/** What a surface throws back of the sun: its colour, and a glint. */
vec3 sunlit(vec3 p, vec3 v, vec3 g, vec3 n, vec3 albedo, float rough, float metal) {
  float nl = dot(n, uSunWay);
  if (nl <= 0.0 || dot(g, uSunWay) <= 0.0) return vec3(0.0);
  vec3 h = normalize(uSunWay + v), f0 = mix(vec3(0.04), albedo, metal);
  float a = max(rough * rough, 0.05), a2 = a * a;
  float nh = clamp(dot(n, h), 0.0, 1.0), nv = clamp(dot(n, v), 0.05, 1.0);
  float d = a2 / (3.14159 * pow(nh * nh * (a2 - 1.0) + 1.0, 2.0));
  float k = (rough + 1.0) * (rough + 1.0) * 0.125;
  float see = 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k));
  vec3 fr = f0 + (1.0 - f0) * pow(1.0 - clamp(dot(v, h), 0.0, 1.0), 5.0);
  return (albedo * (1.0 - metal) * 0.95 + fr * min(d * see * 3.14159, 6.0)) * nl * uSunLight * sunAt(p, g);
}
#endif

void main() {
  float on = vGlow.x < 1.5 ? uLamps.x : vGlow.x < 2.5 ? uLamps.y : 1.0;
#ifndef DECAL
  if (vGlow.x > 0.5) {
    // A lamp that is off is dull glass: the day's catch a little of the red light at night, the night's
    // stay dark red by day. Measured against what is white in the picture, so that it never looks lit.
    vec3 rest = vGlow.x < 1.5 ? uDusk * uLamps.y * 0.12 : vGlow.x < 2.5 ? vTint * uLamps.x * 0.05 : vec3(0.0);
    outColor = vec4(vTint * vGlow.y * on + rest * uGlint, 1.0);
    return;
  }
#endif
  vec3 v = normalize(cameraPosition - vPos);
  vec3 g = normalize(vNormal);
  if (!gl_FrontFacing) g = -g;
  float alpha = 1.0;
#if defined(DECAL)
  // Signs, posters, stains: a region of a picture page, laid over a surface.
  vec4 c = texture(uPictures, vec3(vUv, floor(vEdge * 255.0 + 0.5)));
  alpha = c.a;
  if (alpha < 0.01) discard;
  c = vec4(c.rgb / max(alpha, 0.02), 1.0);
  vec4 s = vec4(0.5, 0.5, 0.52, 0.0);
  vec3 info = vec3(1.0, 0.0, 0.0);
#elif defined(GRATING)
  // Deck grating: bars with holes between, blending to an even tone far away.
  vec3 info = vec3(1.0, 0.0, uSurf[4].z);
  vec2 cell = vUv * vec2(26.0, 9.0);
  vec2 q = abs(fract(cell) - 0.5), w = fwidth(cell);
  vec2 bar2 = smoothstep(vec2(0.36, 0.44) - w, vec2(0.36, 0.44) + w, q);
  float solid = max(bar2.x, bar2.y);
  float far = clamp(max(w.x, w.y) * 1.2 - 0.3, 0.0, 1.0);
  float noise = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  if (mix(solid, step(noise, 0.46), far) < 0.5) discard;
  vec4 c = texture(uSurfC, vec3(vUv, 4.0));
  vec4 s = texture(uSurfS, vec3(vUv, 4.0));
#elif defined(GLASS)
  vec3 info = vec3(1.0, 0.0, 0.0);
  vec4 c = vec4(1.0), s = vec4(0.5, 0.5, 0.04, 0.0);
#else
  vec3 info = uSurf[vLayer];
  vec2 uv = vUv * info.x;
  vec4 c = texture(uSurfC, vec3(uv, float(vLayer)));
  vec4 s = texture(uSurfS, vec3(uv, float(vLayer)));
  // As smooth as this is only a mirror: all metal, or packing would leave grey blocks on it.
  if (s.z < 0.14) s.w = step(0.5, s.w);
#endif

#ifdef PLAIN
  c = vec4(vec3(0.5), 1.0);
  s = vec4(0.5, 0.5, PLAIN > 1 ? 0.5 : s.z, 0.0);
#endif

  vec3 day, night;
  vec4 dir;
  if (vCorner > 0.5) {
    day = vDay; night = vNight; dir = vDir;
  } else {
    vec3 a, b;
#ifdef SOFT
    // Light between texels on a smooth curve: four looks instead of one, and no texel shows.
    vec2 t0 = vLight - 0.5, f = fract(t0), f2 = f * f, f3 = f2 * f;
    t0 -= f;
    vec2 w0 = 1.0 - f;
    w0 = w0 * w0 * w0 / 6.0;
    vec2 w1 = (4.0 - 6.0 * f2 + 3.0 * f3) / 6.0, w3 = f3 / 6.0, w2 = 1.0 - w0 - w1 - w3;
    vec2 k0 = w0 + w1, k1 = w2 + w3;
    vec2 h0 = (t0 - 0.5 + w1 / k0) * uLightSize, h1 = (t0 + 1.5 + w3 / k1) * uLightSize;
    a = b = vec3(0.0);
    dir = vec4(0.0);
    for (int i = 0; i < 4; i++) {
      bool right = (i & 1) == 1, up = i > 1;
      vec2 at = vec2(right ? h1.x : h0.x, up ? h1.y : h0.y);
      float w = (right ? k1.x : k0.x) * (up ? k1.y : k0.y);
      if (uLamps.x > 0.001) a += texture(uLightA, at).rgb * w;
      if (uLamps.y > 0.001) b += texture(uLightB, at).rgb * w;
      dir += texture(uLightD, at) * w;
    }
#else
    vec2 at = vLight * uLightSize;
    a = texture(uLightA, at).rgb;
    b = texture(uLightB, at).rgb;
    dir = texture(uLightD, at);
#endif
    day = a * a * uLightTop.x;
    night = b * b * uLightTop.y;
    dir.xyz = dir.xyz * 2.0 - 1.0;
  }
  float open = clamp(dir.w, 0.0, 1.0);

  // Bumps, with axes taken from how the texture lies on the screen.
  vec3 px = dFdx(vPos), py = dFdy(vPos);
  // Edges a few millimetres wide break up into dots when a pixel is as big as they are.
  float near = 1.0 - smoothstep(0.003, 0.010, min(length(px), length(py)));
  vec2 ux = dFdx(vUv), uy = dFdy(vUv);
  vec3 perpY = cross(py, g), perpX = cross(g, px);
  vec3 t = perpY * ux.x + perpX * uy.x, b = perpY * ux.y + perpX * uy.y;
  float inv = inversesqrt(max(max(dot(t, t), dot(b, b)), 1e-20));
  vec2 bump = (s.xy * 2.0 - 1.0) * info.z;
  float fade = 1.0 - smoothstep(0.35, 0.95, vEdge);
  vec3 n = normalize(g * sqrt(max(0.05, 1.0 - dot(bump, bump))) + (t * inv * bump.x + b * inv * bump.y) * fade);

  vec3 albedo = c.rgb * mix(vec3(1.0), vTint, c.a);
  float rough = s.z, metal = s.w;

  // Wear and grime.
  vec4 spots = texture(uNoise, vPos.xz * 0.23 + vPos.y * vec2(0.19, 0.27));
  vec4 fine = texture(uNoise, vPos.xz * 1.7 + vPos.y * vec2(1.3, 1.9));
  if (vEdge > 0.0) {
    float worn = smoothstep(0.62, 0.78, vEdge * 0.55 + spots.r * 0.45 + (fine.g - 0.5) * 0.35) * near;
    if (info.y > 1.5) {
      albedo = mix(albedo, vec3(0.42, 0.42, 0.41), worn);
      metal = mix(metal, 0.9, worn);
      rough = mix(rough, 0.34, worn);
    } else if (info.y > 0.5) {
      albedo = mix(albedo, albedo * 1.7 + 0.02, worn * 0.6);
    }
    // The same edges from further off: thinner than a pixel, so their glint would come and go in dots.
    float thin = (1.0 - near) * smoothstep(0.12, 0.6, vEdge);
    rough = mix(rough, 0.72, thin);
    metal *= 1.0 - 0.55 * thin;
  }
  float shutIn = 1.0 - open;
  // Dirt gathers in corners and under things, where feet and buckets reach; higher up it is wiped off.
  float dirt = smoothstep(0.45, 1.25, shutIn * 1.55 + shutIn * (spots.g - 0.5) * 0.9 + (fine.r - 0.5) * 0.22 * shutIn) * uGrime;
  dirt *= mix(1.0, 0.3, smoothstep(0.35, 1.5, vPos.y - uBoxMin.y));
  // Somebody wipes the mirrors.
  dirt *= 1.0 - smoothstep(0.9, 0.98, s.w) * (1.0 - smoothstep(0.09, 0.14, s.z));
  albedo *= mix(vec3(1.0), vec3(0.56, 0.51, 0.45), dirt);
  rough = mix(rough, 0.85, dirt * 0.6);
  metal *= 1.0 - dirt * 0.4;
  rough = clamp(rough + (spots.b - 0.5) * 0.05, 0.05, 1.0);

#ifdef MOVING
  vec3 light = day;
#else
  vec3 light = day * uLamps.x + night * uLamps.y;
#endif
#ifdef GLASS
  // Clear glass: what it mirrors, and a little less of what is behind it. The reflections are too
  // coarse for a sharp one.
  float nv = clamp(abs(dot(n, v)), 0.0, 1.0);
  float fresnel = 0.04 + 0.96 * pow(1.0 - nv, 5.0);
  vec3 mirror = reflection(vPos, reflect(-v, n), 0.30);
  outColor = vec4(min(sane(mirror), vec3(1.2)) * fresnel * 0.7, clamp(fresnel * 0.8 + 0.03, 0.0, 1.0));
#else
  vec3 seen = shade(vPos, v, n, albedo, rough, metal, light, dir.xyz, open);
#ifdef OUTSIDE
  seen += sunlit(vPos, v, g, n, albedo, rough, metal);
  // And a little light from where it is looked at, so that the dark side can be made out.
  seen += albedo * (1.0 - 0.7 * metal) * uFill * (0.3 + 0.7 * max(dot(n, v), 0.0)) * (0.4 + 0.6 * open);
#endif
#ifdef DECAL
  // Ink on a plate that is lit along its edge shines by itself.
  if (vGlow.x > 0.5) seen += albedo * vGlow.y * on;
#endif
  outColor = vec4(sane(seen), alpha);
#endif
}
`;

/** How many pictures the screen sheet holds: displays with higher numbers are drawn while the game runs
 * (SHEET in art/kit/graphics.py; src/render/displays/). */
const SHEET = 48;
const LIVE = 6;

/** Displays: a cell of the screen sheet (8 by 6: art/graphics/build.mjs), lit from behind. */
const display = /* glsl */ `
precision highp float;
precision highp int;
precision highp sampler2DArray;
uniform sampler2D uScreens;
uniform sampler2D uLive[${LIVE}];
uniform vec3 cameraPosition;
uniform float uTime;
in vec3 vPos;
centroid in vec3 vNormal;
centroid in vec2 vUv;
centroid in vec3 vTint;
centroid in float vEdge;
flat in vec2 vGlow;
out vec4 outColor;
${REFLECTION}
/** One of the big displays, whose pictures the game draws. */
vec3 live(int n, vec2 q) {
  vec2 dx = dFdx(q), dy = dFdy(q);
  vec2 size = vec2(textureSize(uLive[0], 0));
  vec3 c = vec3(0.0);
${Array.from({ length: LIVE }, (_, i) => `  ${i ? 'else ' : ''}if (n == ${i}) { c = textureGrad(uLive[${i}], q, dx, dy).rgb; size = vec2(textureSize(uLive[${i}], 0)); }`).join('\n')}
  // From very near, the lamps it is made of.
  vec2 px = q * size, cell = abs(fract(px) - 0.5), wide = vec2(length(vec2(dx.x, dy.x)), length(vec2(dx.y, dy.y))) * size;
  return c * (1.0 - 0.34 * smoothstep(0.26, 0.5, max(cell.x, cell.y)) * smoothstep(0.5, 0.2, max(wide.x, wide.y)));
}
void main() {
  vec2 q = clamp(vUv, 0.002, 0.998);
  float kind = floor(vEdge * 255.0 + 0.5);
  vec2 at = (vec2(mod(kind, 8.0), floor(kind / 8.0)) + vec2(q.x, 1.0 - q.y)) / vec2(8.0, 6.0);
  vec3 c = texture(uScreens, at).rgb;
  if (kind >= ${SHEET}.0) c = live(int(kind) - ${SHEET}, q);
  c = c * c;
  vec3 v = normalize(cameraPosition - vPos), n = normalize(vNormal);
  float face = clamp(dot(n, v), 0.0, 1.0);
  // The picture refreshes, faintly.
  float roll = fract(q.y * 0.7 - uTime * 0.09);
  c *= 0.94 + 0.06 * smoothstep(0.0, 0.08, roll);
  c *= mix(0.55, 1.0, face);
  c += vec3(0.010, 0.012, 0.014);
  // Whoever works in the dark turns the brightness down: no picture is paler there than on the bridge.
  // The big ones are as bright as white is, whatever the room.
  c *= kind >= ${SHEET}.0 ? min(0.34, uGlint * 1.25) : min(1.0, uGlint / 0.24);
  // Its glass mirrors a lamp as a soft patch. At a flat angle glass mirrors nearly everything: of that no
  // more than a sheen is left, or a bright display on the next wall would wipe out the picture.
  vec3 there = sane(reflection(vPos, reflect(-v, n), 0.12));
  float aslant = pow(1.0 - face, 5.0);
  vec3 mirror = min(there, vec3(uGlint * 2.0)) * 0.022 * (1.0 - aslant) + min(there, vec3(uGlint * 0.3)) * 0.4 * aslant;
  outColor = vec4(sane(c * vGlow.y * vTint + mirror), 1.0);
}
`;

const EDGE = { none: 0, light: 1, metal: 2 } as const;

export interface ShipTextures {
  readonly colour: CompressedArrayTexture;
  readonly surface: CompressedArrayTexture;
  readonly list: readonly SurfaceInfo[];
  /** Pages of signs, posters and stains. */
  readonly pictures: CompressedArrayTexture;
  /** The sheet of display pictures, 8 across and 12 down. */
  readonly screens: Texture;
  readonly noise: Texture;
}

/**
 * Makes the ship's materials: one per room and drawing pass, all sharing the same textures,
 * clock and lamp levels, and (since their code is the same) the same compiled program.
 */
export interface ShipMaterials {
  readonly shared: {
    readonly uLamps: { value: Vector2 };
    readonly uGlint: { value: number };
    readonly uTime: { value: number };
    readonly uGrime: { value: number };
    /** The pictures of the big displays, by number. */
    readonly uLive: { value: Texture[] };
  };
  make(pass: PassName): RawShaderMaterial;
  /** For things that move by themselves, lit by the air round them: doors. */
  makeMoving(): RawShaderMaterial;
  /** For ships seen from outside: the sun is added to the light that is baked into them. */
  makeOutside(pass: PassName, sun: SunUniforms): RawShaderMaterial;
}

/** The sun on the ships outside, and the shadows it throws (outside.ts). */
export interface SunUniforms {
  readonly uShade: { value: Texture | null };
  readonly uShadeFrom: { value: Matrix4 };
  readonly uSunWay: { value: Vector3 };
  readonly uSunLight: { value: Vector3 };
  readonly uShadeStep: { value: number };
  readonly uFill: { value: Vector3 };
}

export function shipMaterials(from: ShipTextures, options: ShipOptions = {}): ShipMaterials {
  const table = Array.from({ length: 32 }, () => new Vector3(1, 0, 0));
  for (const row of from.list) table[row.layer]?.set(1 / row.tile, EDGE[row.edge], row.relief ?? 0);
  const shared = {
    uSurfC: { value: from.colour },
    uSurfS: { value: from.surface },
    uPictures: { value: from.pictures },
    uScreens: { value: from.screens },
    uLive: { value: Array.from({ length: LIVE }, blank) },
    uNoise: { value: from.noise },
    uSurf: { value: table },
    uGrime: { value: 0.62 },
    uLamps: { value: new Vector2(1, 0) },
    uGlint: { value: 1 },
    uTime: { value: 0 },
  };
  return {
    shared,
    make: (pass) => material(pass, shared, options),
    makeMoving: () => {
      const made = material('solid', shared, options);
      made.defines = { MOVING: '' };
      const colours = () => [new Vector3(), new Vector3()];
      Object.assign(made.uniforms, {
        uAirLight: { value: colours() },
        uAirWay: { value: colours() },
        uPaint: { value: new Vector3(1, 1, 1) },
        uAccent: { value: new Vector3(1, 1, 1) },
        uSpan: { value: new Vector4(0, 1, 1, 1) },
      });
      return made;
    },
    makeOutside: (pass, sun) => {
      const made = material(pass, shared, options);
      made.defines = { ...made.defines, OUTSIDE: '' };
      // Each ship has lamps and engines of its own.
      Object.assign(made.uniforms, sun, { uLamps: { value: new Vector2(1, 1) } });
      return made;
    },
  };
}

export interface ShipOptions {
  /** Smooths the light sheets between their texels; costs some speed. */
  readonly soft?: boolean;
}

/** A display that is off. */
function blank(): Texture {
  const texture = new DataTexture(new Uint8Array([10, 14, 16, 255]), 1, 1);
  texture.needsUpdate = true;
  return texture;
}

function material(
  name: PassName,
  shared: Record<string, { value: unknown }>,
  { soft }: ShipOptions,
): RawShaderMaterial {
  const layered = name === 'decal' || name === 'glass';
  return new RawShaderMaterial({
    name,
    glslVersion: GLSL3,
    vertexShader: vertex,
    fragmentShader: name === 'screen' ? display : fragment,
    defines: {
      ...(name === 'solid' ? {} : { [name.toUpperCase()]: '' }),
      ...(name === 'decal' || name === 'screen' ? { PICTURE: '' } : {}),
      ...(soft ? { SOFT: '' } : {}),
    },
    transparent: layered,
    depthWrite: !layered,
    ...(name === 'decal'
      ? { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }
      : {}),
    ...(name === 'grating' || name === 'glass' ? { side: DoubleSide } : {}),
    ...(name === 'glass'
      ? { blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor }
      : {}),
    uniforms: {
      ...shared,
      uLightA: { value: null },
      uLightB: { value: null },
      uLightD: { value: null },
      uLightTop: { value: new Vector2(1, 1) },
      uLightSize: { value: new Vector2(1, 1) },
      uRefl: { value: null },
      uReflInfo: { value: new Vector4(64, 5, 1, 1) },
      uReflTop: { value: 1 },
      uReflCount: { value: 1 },
      uDusk: { value: new Vector3(1, 0.4, 0.15) },
      uReflAt: { value: Array.from({ length: 12 }, () => new Vector3()) },
      uBoxMin: { value: new Vector3() },
      uBoxMax: { value: new Vector3() },
    },
  });
}
