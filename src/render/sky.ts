/**
 * What's behind the ships outside, and outside the windows: a planet close by on the starboard bow, the
 * sun off the port bow, stars, a band of distant dust, and ahead the first rocks of the Belt. Drawn
 * behind everything, only where glass lets it show. The opening film puts the planet elsewhere, or
 * leaves it and the rocks out (`show`).
 */
import {
  BufferAttribute,
  BufferGeometry,
  GLSL3,
  Matrix4,
  Mesh,
  RawShaderMaterial,
  Vector3,
  type Camera,
  type Texture,
} from 'three';

/** Towards the sun and the planet's middle, in game space (x aft, y up, z to port). The light baked
 * into the rooms comes from the same sides (art/rooms/base.py, `outside`). */
export const SUN = new Vector3(-0.45, 0.4, 0.8).normalize();
const PLANET = new Vector3(-0.4, -0.8, -1).normalize();
/** How far off the planet's middle is, in its radii. */
const FAR = 1.34;
/** Half the width of the sun's face, as large as it is drawn below (radians). */
const SUN_WIDE = Math.acos(0.99992);

const HOME = { way: PLANET, far: FAR };

const fragment = /* glsl */ `
precision highp float;
precision highp int;
uniform sampler2D uNoise;
uniform vec3 uSun, uPlanet;
uniform float uTime, uShown;
uniform float uFar; // to the planet's middle, in its radii; 0: there is none
uniform float uBelt; // how much there is of the Belt's rocks
uniform float uRisen; // how much of the sun the planet leaves free
in vec3 vRay;
out vec4 outColor;

float hash(vec3 p) {
  p = fract(p * vec3(0.1031, 0.1030, 0.0973));
  p += dot(p, p.yxz + 33.33);
  return fract((p.x + p.y) * p.z);
}
/** Smooth noise on a sphere, from the tiling noise picture seen from three sides. */
float field(vec3 p) {
  vec3 w = p * p / dot(p, p);
  return dot(w, vec3(texture(uNoise, p.yz).r, texture(uNoise, p.zx + 0.37).r, texture(uNoise, p.xy + 0.71).r));
}
float cloudy(vec3 p) {
  return field(p) * 0.52 + field(p * 2.3 + 1.7) * 0.27 + field(p * 5.1 + 4.1) * 0.14 + field(p * 11.0) * 0.07;
}
/** Dust far away, all round: so fine, and from so far along in the noise. How much each of the three sides
 * counts depends on the way one looks alone, and each layer lies askew on the one before, or the rows
 * and columns of the noise would show as a weave. */
float wisps(vec3 d, float size, float along) {
  const mat2 ASKEW = mat2(0.80, 0.60, -0.60, 0.80) * 2.2;
  vec3 side = d * d;
  side *= side;
  side /= side.x + side.y + side.z;
  vec2 a = d.yz * size + along, b = d.zx * size + along + 0.37, c = d.xy * size + along + 0.71;
  float sum = 0.0;
  for (float part = 0.52; part > 0.05; part *= 0.52) {
    a = ASKEW * a;
    b = ASKEW * b;
    c = ASKEW * c;
    sum += part * dot(side, vec3(texture(uNoise, a).r, texture(uNoise, b).r, texture(uNoise, c).r));
  }
  return sum;
}
vec3 stars(vec3 d, float size, float density) {
  float px = max(length(fwidth(d)) * size, 1e-5);
  vec3 a = abs(d);
  float m = max(a.x, max(a.y, a.z));
  vec3 q = d / m * size;
  vec3 cell = floor(q);
  vec3 sum = vec3(0.0);
  float h = hash(cell + 7.0);
  if (h < density) {
    // A point of light, but never much smaller than a pixel, or it would flicker as one moves; and
    // kept clear of its cell's edges, or it would be cut into a cross. Where the picture is too
    // coarse for that, it fades away.
    float w = max(0.020, px * 0.62);
    vec3 at = cell + 0.5 + (vec3(hash(cell + 1.1), hash(cell + 2.2), hash(cell + 3.3)) - 0.5) * 2.0 * max(0.5 - 2.1 * w, 0.0);
    // On the face of the cube that these cells tile, or it would shift out of its cell.
    at = mix(at, q, step(m - 1e-5, a));
    float r = distance(normalize(q), normalize(at)) * size;
    float bright = pow(hash(cell + 5.5), 12.0) * clamp((0.34 - w) / 0.14, 0.0, 1.0);
    sum = exp(-r * r / (w * w)) * mix(vec3(1.0, 0.78, 0.55), vec3(0.72, 0.84, 1.0), hash(cell + 9.9)) * (0.09 + 1.9 * bright) * min(1.0, 0.045 / w + 0.10);
  }
  return sum;
}
/** A tumbling rock far away: which way it is, how big it looks (radians), its shape. */
void rock(vec3 d, vec3 at, float size, float seed, inout vec3 c) {
  vec3 q = d - at * dot(d, at);
  float far = length(q) / size;
  if (dot(d, at) < 0.0 || far > 1.6) return;
  vec3 side = normalize(cross(at, vec3(0.0, 1.0, 0.0))), up = cross(side, at);
  vec2 p = vec2(dot(q, side), dot(q, up)) / size;
  float turn = uTime * 0.012 * (0.6 + 0.8 * fract(seed * 7.3)) + seed * 6.0;
  p = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * p;
  float wide = 0.62 + 0.38 * fract(seed * 3.7);
  vec2 e = p / vec2(1.0, wide);
  float r = length(e);
  vec3 bump = vec3(e * 0.23, seed);
  float edge = 0.78 + 0.42 * (cloudy(vec3(e / max(r, 1e-3) * 0.16, seed)) - 0.5) * 2.0;
  float cover = smoothstep(edge, edge - max(fwidth(r) * 1.5, 0.02), r);
  if (cover <= 0.0) return;
  float z = sqrt(max(edge * edge - r * r, 0.0));
  float rough = cloudy(bump) - 0.5, rough2 = cloudy(bump + 0.03) - 0.5;
  vec3 n = normalize(vec3(e + (rough - rough2) * 4.0, z + 0.15));
  n.xy = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * n.xy;
  vec3 world = side * n.x + up * n.y - at * n.z;
  float sun = max(dot(world, uSun), 0.0);
  c = mix(c, vec3(0.34, 0.29, 0.25) * (0.65 + rough * 1.6) * (sun * 0.75 + max(dot(world, uPlanet), 0.0) * vec3(0.05, 0.085, 0.11) + 0.012), cover);
}
void main() {
  vec3 d = normalize(vRay);
  vec3 c = vec3(0.0);
  // Dust between the stars, thickest along one great circle.
  vec3 pole = normalize(vec3(0.35, 0.82, 0.45));
  float band = exp(-pow(dot(d, pole) * 3.0, 2.0));
  float dust = wisps(d, 0.41, 0.0);
  float veil = smoothstep(0.42, 0.75, wisps(d, 0.77, 3.0));
  vec3 haze = mix(vec3(0.006, 0.014, 0.026), vec3(0.075, 0.046, 0.050), smoothstep(0.42, 0.68, dust));
  haze = mix(haze, vec3(0.020, 0.060, 0.066), smoothstep(0.52, 0.72, wisps(d, 0.55, 9.0)) * 0.7);
  c += band * haze * (0.25 + 1.5 * dust) * (1.0 - 0.85 * veil * band);
  c += stars(d, 60.0, 0.05) + stars(d.yzx, 110.0, 0.09) * 0.7 + stars(d.zxy, 170.0, 0.08 + 0.22 * band) * 0.55;

  // The edge of the Belt, ahead: a few rocks near enough to have a shape, and a drift of small ones.
  if (uBelt > 0.0 && d.x < -0.3) {
    float drift = exp(-pow((d.y - 0.10 - 0.16 * d.z) * 6.5, 2.0));
    c += stars(vec3(-d.z, d.x, d.y), 90.0, 0.30 * drift) * drift * vec3(0.55, 0.46, 0.38) * uBelt;
    rock(d, normalize(vec3(-1.0, 0.085, 0.16)), 0.034, 0.31, c);
    rock(d, normalize(vec3(-1.0, 0.150, 0.33)), 0.013, 0.62, c);
    rock(d, normalize(vec3(-1.0, 0.045, 0.27)), 0.009, 0.17, c);
    rock(d, normalize(vec3(-1.0, 0.205, 0.02)), 0.011, 0.83, c);
    rock(d, normalize(vec3(-1.0, 0.120, -0.21)), 0.016, 0.46, c);
    rock(d, normalize(vec3(-1.0, 0.185, -0.12)), 0.006, 0.71, c);
    rock(d, normalize(vec3(-1.0, 0.090, 0.55)), 0.019, 0.94, c);
  }

  // The planet: a sphere of radius 1, seen from close by.
  float hidden = 0.0;
  vec3 at = uPlanet * uFar;
  float b = dot(d, at);
  float k = b * b - uFar * uFar + 1.0;
  float miss = sqrt(max(uFar * uFar - b * b, 0.0));
  float rim = max(miss - 1.0, 0.0);
  float px = fwidth(miss) * 1.2 + 1e-5;
  if (uFar > 0.0 && b > 0.0) {
    float cover = smoothstep(px, -px, miss - 1.0);
    hidden = cover;
    vec3 n = normalize(d * (b - sqrt(max(k, 0.0))) - at);
    float sun = dot(n, uSun);
    float day = smoothstep(-0.12, 0.22, sun);
    float turnBy = uTime * 0.0004;
    float cs = cos(turnBy), sn = sin(turnBy);
    vec3 p = vec3(cs * n.x + sn * n.z, n.y, cs * n.z - sn * n.x);
    float land = cloudy(p * 0.62 + 0.3);
    float fine = cloudy(p * 2.9 + 2.0);
    float shore = smoothstep(0.500, 0.515, land + (fine - 0.5) * 0.16);
    vec3 sea = mix(vec3(0.010, 0.055, 0.085), vec3(0.022, 0.150, 0.165), smoothstep(0.40, 0.50, land));
    vec3 ground = mix(vec3(0.23, 0.145, 0.075), vec3(0.42, 0.31, 0.19), fine);
    ground = mix(ground, vec3(0.10, 0.125, 0.055), smoothstep(0.50, 0.60, cloudy(p * 1.3 + 7.0)) * 0.8);
    ground = mix(ground, vec3(0.75, 0.78, 0.80), smoothstep(0.80, 0.90, abs(p.y) + (fine - 0.5) * 0.25));
    vec3 surface = mix(sea, ground, shore);
    vec3 half_ = normalize(uSun - d);
    surface += (1.0 - shore) * pow(max(dot(n, half_), 0.0), 90.0) * vec3(1.0, 0.85, 0.65) * 0.7;
    float swirl = cloudy(p * 1.1 + vec3(fine * 0.18, 0.0, fine * 0.10) + uTime * 0.00003);
    float cover2 = smoothstep(0.545, 0.70, swirl + (field(p * 9.0) - 0.5) * 0.10);
    surface = mix(surface, vec3(0.80, 0.82, 0.84), cover2 * 0.88);
    float edge = 1.0 - max(dot(n, -d), 0.0);
    vec3 air = vec3(0.16, 0.42, 0.72);
    vec3 lit = surface * day * max(sun * 1.15 + 0.12, 0.0);
    lit = mix(lit, air * day, pow(edge, 3.2) * 0.80);
    lit += air * day * 0.030;
    // A few towns on the night side.
    lit += (1.0 - day) * shore * smoothstep(0.70, 0.82, field(p * 23.0)) * vec3(1.0, 0.62, 0.25) * 0.25;
    c = mix(c, lit * 0.36, cover);
    // Its thin air, glowing past the edge.
    float glow = exp(-rim * 34.0) * (1.0 - cover);
    vec3 side = normalize(d * b - at);
    c = mix(c, air * 0.55, glow * smoothstep(-0.25, 0.35, dot(side, uSun)) * 0.95);
    // Where the sun is about to come up behind it, the air shines through.
    float near = max(dot(d, uSun), 0.0);
    float low = 1.0 - smoothstep(0.0, 0.30, abs(dot(side, uSun)));
    c += (vec3(1.0, 0.46, 0.17) * pow(near, 60.0) * 1.7 + vec3(0.50, 0.40, 0.42) * pow(near, 9.0) * 0.30)
      * (glow + cover * exp(-(1.0 - miss) * 90.0)) * low;
  }
  // The sun, off the port bow, and the glare round it.
  float s = dot(d, uSun);
  float off = sqrt(max(2.0 - 2.0 * s, 0.0));
  c += vec3(1.0, 0.86, 0.66) * (smoothstep(0.99985, 0.99992, s) * 60.0 * (1.0 - hidden)
    + (exp(-off * 40.0) * 2.2 + exp(-off * 9.0) * 0.12) * uRisen);
  outColor = vec4(c * uShown, 1.0);
}
`;

const vertex = /* glsl */ `
precision highp float;
uniform mat4 uBack;
in vec3 position;
out vec3 vRay;
void main() {
  vec4 far = uBack * vec4(position.xy, 1.0, 1.0);
  vRay = far.xyz / far.w;
  gl_Position = vec4(position.xy, 1.0, 1.0);
}
`;

export class Sky {
  readonly mesh: Mesh<BufferGeometry, RawShaderMaterial>;
  private readonly back = new Matrix4();

  constructor(noise: Texture) {
    const geometry = new BufferGeometry();
    geometry.setAttribute(
      'position',
      new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3),
    );
    const material = new RawShaderMaterial({
      name: 'sky',
      glslVersion: GLSL3,
      vertexShader: vertex,
      fragmentShader: fragment,
      depthWrite: false,
      uniforms: {
        uNoise: { value: noise },
        uSun: { value: SUN },
        uPlanet: { value: PLANET.clone() },
        uFar: { value: FAR },
        uBelt: { value: 1 },
        uRisen: { value: 1 },
        uBack: { value: this.back },
        uTime: { value: 0 },
        uShown: { value: 1 },
      },
    });
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    // After the solid things, so it only fills what they leave open; before glass.
    this.mesh.renderOrder = 1.5;
    this.mesh.onBeforeRender = (_renderer, _scene, camera) => this.aim(camera);
  }

  /** Points the sky the way the camera looks, however far the ship has moved. */
  private aim(camera: Camera): void {
    const turn = new Matrix4().extractRotation(camera.matrixWorld);
    this.back.multiplyMatrices(turn, camera.projectionMatrixInverse);
  }

  /** Puts the planet somewhere else: its middle this way, so many of its radii off; null: there is none.
   * `belt`: how much there is of the rocks ahead. Without arguments all is as it is where the game plays. */
  show(planet: { readonly way: Vector3; readonly far: number } | null = HOME, belt = 1): void {
    const { uPlanet, uFar, uBelt, uRisen } = this.mesh.material.uniforms;
    if (planet) (uPlanet!.value as Vector3).copy(planet.way).normalize();
    uFar!.value = planet?.far ?? 0;
    uBelt!.value = belt;
    // How far the sun's middle is above the planet's edge, in halves of its width.
    const above = planet
      ? ((uPlanet!.value as Vector3).angleTo(SUN) - Math.asin(1 / planet.far)) / SUN_WIDE
      : 1;
    uRisen!.value = Math.min(1, Math.max(0, above * 0.5 + 0.5));
  }

  /** How much of the sun the planet leaves free, 0 to 1. */
  get risen(): number {
    return this.mesh.material.uniforms['uRisen']!.value as number;
  }

  /** How bright the sky is drawn: the inverse of the exposure keeps it the same from every room. */
  set shown(k: number) {
    this.mesh.material.uniforms['uShown']!.value = k;
  }

  update(time: number): void {
    this.mesh.material.uniforms['uTime']!.value = time;
  }
}
