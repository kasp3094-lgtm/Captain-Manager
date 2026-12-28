/**
 * Shader code shared by everything drawn inside the ship: reading the baked light, the local
 * reflections, and how a surface answers both.
 */

/**
 * Baked reflections: octahedral maps in one picture, a column per roughness, a row per probe.
 * And a guard for whatever is drawn: a single dot that is endless, negative or no number at all
 * would blacken everything it is blurred into.
 */
export const REFLECTION = /* glsl */ `
vec3 sane(vec3 c) { return dot(abs(c), vec3(1.0)) < 1e3 ? max(c, vec3(0.0)) : vec3(0.0); }

#define MAX_PROBES 12
uniform sampler2D uRefl;
uniform vec4 uReflInfo; // face size, levels, 1/width, 1/height
uniform float uReflTop;
uniform int uReflCount;
uniform vec3 uReflAt[MAX_PROBES];
uniform vec3 uBoxMin, uBoxMax;
uniform vec2 uLamps; // how much of the day and night lamps are on
uniform float uGlint; // the light that is white in the picture, or nearly

vec2 octUv(vec3 d) {
  d /= abs(d.x) + abs(d.y) + abs(d.z);
  vec2 p = d.z < 0.0 ? (1.0 - abs(d.yx)) * vec2(d.x >= 0.0 ? 1.0 : -1.0, d.y >= 0.0 ? 1.0 : -1.0) : d.xy;
  return p * 0.5 + 0.5;
}
/** Reflections are stored as fourth roots (art/kit/export.py). */
vec3 reflLight(vec3 c) {
  c *= c;
  return c * c * uReflTop;
}
vec3 reflTap(vec3 d, float level, float row) {
  float size = uReflInfo.x * exp2(-level);
  float x0 = 2.0 * uReflInfo.x * (1.0 - exp2(-level)) + 2.0 * level;
  vec2 px = vec2(x0, row * (uReflInfo.x + 2.0)) + 1.0 + octUv(d) * size;
  return reflLight(texture(uRefl, px * uReflInfo.zw).rgb);
}
/** The sharpest map through a smooth filter, so that a mirror looks steamy rather than blocky. */
vec3 reflSoft(vec3 d, float row) {
  float size = uReflInfo.x;
  vec2 corner = vec2(0.0, row * (size + 2.0));
  vec2 px = 1.0 + octUv(d) * size, i = floor(px - 0.5) + 0.5, f = px - i, g = 1.0 - f;
  vec2 w0 = g * g * g / 6.0, w1 = (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0, w3 = f * f * f / 6.0;
  vec2 a = w0 + w1, b = 1.0 - a;
  vec2 lo = clamp(i - 1.0 + w1 / a, 0.5, size + 1.5), hi = clamp(i + 1.0 + w3 / b, 0.5, size + 1.5);
  vec3 c = a.y * (a.x * texture(uRefl, (corner + lo) * uReflInfo.zw).rgb
                + b.x * texture(uRefl, (corner + vec2(hi.x, lo.y)) * uReflInfo.zw).rgb)
         + b.y * (a.x * texture(uRefl, (corner + vec2(lo.x, hi.y)) * uReflInfo.zw).rgb
                + b.x * texture(uRefl, (corner + hi) * uReflInfo.zw).rgb);
  return reflLight(c);
}
vec3 reflProbe(vec3 d, float level, int probe) {
  float l0 = floor(level), f = level - l0;
  float row = float(probe * 2);
  vec3 sum = vec3(0.0);
  for (int i = 0; i < 2; i++) {
    float on = i == 0 ? uLamps.x : uLamps.y;
    if (on < 0.001) continue;
    vec3 c = level < 0.5 ? reflSoft(d, row + float(i)) : reflTap(d, l0, row + float(i));
    if (f > 0.01) c = mix(c, reflTap(d, l0 + 1.0, row + float(i)), f);
    sum += c * on;
  }
  return sum;
}
/** What a surface at p mirrors along r: the room's walls, as seen from the probes close by. */
vec3 reflection(vec3 p, vec3 r, float rough) {
  float level = rough * (uReflInfo.y - 1.0);
  vec3 inv = 1.0 / (r + vec3(1e-5));
  vec3 far = max((uBoxMax - p) * inv, (uBoxMin - p) * inv);
  float t = max(0.0, min(far.x, min(far.y, far.z)));
  vec3 hit = p + r * t;
  // The nearest probe counts in full and those hardly farther a little less, so that nowhere on
  // a floor or a table shows where one takes over from another.
  float near = 1e9;
  for (int i = 0; i < uReflCount; i++) near = min(near, distance(uReflAt[i], p));
  vec4 sum = vec4(0.0);
  for (int i = 0; i < uReflCount; i++) {
    float w = 1.0 - (distance(uReflAt[i], p) - near) / 2.0;
    if (w > 0.0) sum += vec4(reflProbe(normalize(hit - uReflAt[i]), level, i), 1.0) * w;
  }
  return sum.rgb / sum.a;
}
`;

/** The surface model: diffuse from baked light, shine from reflections. */
export const SURFACE = /* glsl */ `
float lum(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

/** How much a rough, tilted surface mirrors (split-sum fit). */
vec2 envBrdf(float rough, float nv) {
  vec4 c0 = vec4(-1.0, -0.0275, -0.572, 0.022), c1 = vec4(1.0, 0.0425, 1.04, -0.04);
  vec4 r = rough * c0 + c1;
  float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
  return vec2(-1.04, 1.04) * a + r.zw;
}

/**
 * Light leaving a surface. light: baked light (see art/baker); dir: where most of it comes
 * from, times two; open: 0 in tight corners to 1 in the clear.
 */
vec3 shade(vec3 p, vec3 v, vec3 n, vec3 albedo, float rough, float metal, vec3 light, vec3 dir, float open) {
  // Never quite dark: faces turned from the lamp still get what the room throws back.
  float side = max(0.26, 1.0 + 2.0 * dot(dir, n));
  vec3 e = light * side;
  float nv = clamp(dot(n, v), 0.02, 1.0);
  vec3 f0 = mix(vec3(0.04), albedo, metal);
  vec2 ab = envBrdf(rough, nv);
  vec3 r = reflect(-v, n);
  vec3 mirror = reflection(p, r, rough);
  // Reflections are caught in the open; scale them to the light that really reaches here.
  float here = lum(e), there = lum(reflection(p, n, 1.0));
  float fit = clamp(here / max(there, 1e-3), 0.0, 1.7);
  float shut = clamp(pow(nv + open, exp2(-16.0 * rough - 1.0)) - 1.0 + open, 0.0, 1.0);
  // Except in a looking glass: that shows the room as bright as it is, however dark its own place.
  float glass = metal * (1.0 - smoothstep(0.1, 0.22, rough));
  fit = mix(fit, 1.0, glass);
  shut = mix(shut, 1.0, glass);
  vec3 spec = mirror * (f0 * ab.x + ab.y) * fit * mix(1.0, shut, 0.8);
  // The main light itself, as a highlight the bumps can catch.
  float strength = clamp(length(dir) * 1.4, 0.0, 1.0);
  vec3 l = normalize(dir + n * 1e-3), h = normalize(l + v);
  float a = max(rough * rough, 0.02), a2 = a * a;
  float nh = clamp(dot(n, h), 0.0, 1.0), nl = clamp(dot(n, l), 0.0, 1.0);
  float d = a2 / (3.14159 * pow(nh * nh * (a2 - 1.0) + 1.0, 2.0));
  vec3 fr = f0 + (1.0 - f0) * pow(1.0 - clamp(dot(v, h), 0.0, 1.0), 5.0);
  // A looking glass has it in its picture of the room already.
  spec += light * strength * strength * fr * min(d, 12.0) * nl * 0.35 * (1.0 - glass);
  // White is as bright as a glint gets: one that covers a quarter of a pixel would fill it
  // otherwise, and thin edges would break up into dots.
  float glint = lum(spec) / uGlint;
  glint *= glint;
  spec /= sqrt(sqrt(1.0 + glint * glint));
  return albedo * (1.0 - metal) * e + spec;
}
`;
