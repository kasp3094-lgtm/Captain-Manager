/**
 * What happens to the picture between the 3D scene and the screen: soft contact shadows, glow
 * round bright lights, exposure, the hard, thin colours and the grain of film, and smooth edges.
 */
import {
  DepthTexture,
  GLSL3,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  Mesh,
  NearestFilter,
  NoBlending,
  OrthographicCamera,
  PlaneGeometry,
  RawShaderMaterial,
  RedFormat,
  RGBAFormat,
  Scene,
  UnsignedByteType,
  UnsignedInt248Type,
  DepthStencilFormat,
  Vector2,
  Vector3,
  WebGLRenderTarget,
  type PerspectiveCamera,
  type Texture,
  type WebGLRenderer,
} from 'three';

/** One triangle pair over the whole picture. */
export const quad = /* glsl */ `
precision highp float;
in vec3 position;
out vec2 vUv;
void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

export const FILM = /* glsl */ `
/** Film-like response: bright lights roll off gently and keep their colour. */
vec3 film(vec3 x) {
  // Hue-preserving mix of a per-channel curve and a brightness curve.
  const float a = 2.35, b = 0.04, c = 2.25, d = 0.62, e = 0.14;
  vec3 per = clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
  float l = max(dot(x, vec3(0.2126, 0.7152, 0.0722)), 1e-5);
  float ll = clamp((l * (a * l + b)) / (l * (c * l + d) + e), 0.0, 1.0);
  vec3 keep = min(x * (ll / l), vec3(1.0));
  return mix(per, keep, 0.35);
}
`;

/** How much light, at an exposure of 1, FILM shows as good as white: what glints are held to. */
export const GLINT = 1.6;

const HEAD = /* glsl */ `precision highp float;
precision highp sampler2D;
in vec2 vUv;
out vec4 outColor;
`;

/** Contact shadows from the depth of the picture: how much of the sky above a point is shut out. */
const occlusion = `${HEAD}
uniform sampler2D uDepth;
uniform mat4 uUnproject;
uniform vec2 uPixel;
uniform vec4 uProj; // projection scale x, y, near, far
uniform float uFrame;
/** Where a pixel's surface is. Always at the middle of a pixel, where its depth was measured:
 * anywhere else, sloping surfaces would seem to shadow themselves. */
vec3 at(ivec2 q) {
  q = clamp(q, ivec2(0), textureSize(uDepth, 0) - 1);
  float d = texelFetch(uDepth, q, 0).r;
  vec4 p = uUnproject * vec4(vec3((vec2(q) + 0.5) * uPixel, d) * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}
void main() {
  ivec2 here = ivec2(gl_FragCoord.xy) * 2;
  float d = texelFetch(uDepth, here, 0).r;
  if (d >= 1.0) { outColor = vec4(1.0); return; }
  vec3 p = at(here);
  vec3 dx1 = at(here + ivec2(1, 0)) - p, dx2 = p - at(here - ivec2(1, 0));
  vec3 dy1 = at(here + ivec2(0, 1)) - p, dy2 = p - at(here - ivec2(0, 1));
  vec3 n = normalize(cross(abs(dx1.z) < abs(dx2.z) ? dx1 : dx2, abs(dy1.z) < abs(dy2.z) ? dy1 : dy2));
  float reach = 0.38;
  vec2 radius = reach * uProj.xy * 0.5 / max(0.2, -p.z);
  radius = min(radius, vec2(0.16));
  float spin = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
  float sum = 0.0;
  const int N = 10;
  for (int i = 0; i < N; i++) {
    float r = sqrt((float(i) + 0.5) / float(N)), a = spin + float(i) * 2.39996;
    vec3 q = at(here + ivec2(round(vec2(cos(a), sin(a)) * r * radius / uPixel))) - p;
    float l2 = dot(q, q), l = sqrt(l2);
    float up = dot(q, n) / max(l, 1e-4);
    sum += max(0.0, up - 0.08) * max(0.0, 1.0 - l2 / (reach * reach));
  }
  outColor = vec4(clamp(1.0 - sum * 2.1 / float(N), 0.0, 1.0), -p.z / 100.0, 0.0, 1.0);
}
`;

const smoothAo = `${HEAD}
uniform sampler2D uMap;
uniform vec2 uStep;
void main() {
  vec2 c = texture(uMap, vUv).rg;
  float s = c.r * 0.2, w = 0.2;
  for (int i = 1; i <= 3; i++) for (int k = -1; k <= 1; k += 2) {
    vec2 q = texture(uMap, vUv + uStep * float(i * k)).rg;
    float g = 0.2 * exp(-float(i * i) * 0.16) * max(0.0, 1.0 - abs(q.g - c.g) * 100.0 * 9.0);
    s += q.r * g; w += g;
  }
  outColor = vec4(s / w, c.g, 0.0, 1.0);
}
`;

const down = `${HEAD}
uniform sampler2D uMap;
uniform vec2 uPixel;
uniform float uFirst;
vec3 tap(vec2 o) { return min(texture(uMap, vUv + o * uPixel).rgb, vec3(24.0)); }
void main() {
  vec3 a = tap(vec2(-1.0, -1.0)), b = tap(vec2(1.0, -1.0)), c = tap(vec2(-1.0, 1.0)), d = tap(vec2(1.0, 1.0));
  vec3 m = tap(vec2(0.0));
  vec3 e = tap(vec2(-2.0, 0.0)) + tap(vec2(2.0, 0.0)) + tap(vec2(0.0, -2.0)) + tap(vec2(0.0, 2.0));
  vec3 s = (a + b + c + d) * 0.14 + m * 0.2 + e * 0.06;
  if (uFirst > 0.5) {
    float l = max(s.r, max(s.g, s.b));
    s *= smoothstep(0.75, 2.4, l);
  }
  outColor = vec4(s, 1.0);
}
`;

const up = `${HEAD}
uniform sampler2D uMap, uBase;
uniform vec2 uPixel;
uniform float uMix;
void main() {
  vec3 s = vec3(0.0);
  for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++)
    s += texture(uMap, vUv + vec2(x, y) * uPixel).rgb * (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0);
  outColor = vec4(mix(texture(uBase, vUv).rgb, s / 16.0, uMix), 1.0);
}
`;

/**
 * What lies behind the one in focus, at half size, to blur from: colours count only where they
 * are far away (that share is in the fourth channel), so nobody smears into the wall behind them.
 */
const behind = `${HEAD}
uniform sampler2D uMap, uDepth;
uniform vec2 uPixel;
uniform vec4 uProj;
uniform float uFocus;
void main() {
  vec4 s = vec4(0.0);
  for (int x = -1; x <= 1; x += 2) for (int y = -1; y <= 1; y += 2) {
    vec2 q = vUv + vec2(x, y) * 0.5 * uPixel;
    float z = texture(uDepth, q).r;
    float far = uProj.z * uProj.w / (uProj.w - z * (uProj.w - uProj.z));
    vec3 c = min(texture(uMap, q).rgb, vec3(10.0));
    // Single bright dots would show up as rings.
    float w = smoothstep(1.08, 1.2, far / uFocus) / (1.0 + 0.35 * max(c.r, max(c.g, c.b))) + 1e-4;
    s += vec4(c * w, w);
  }
  outColor = s;
}
`;

const finish = `${HEAD}
uniform sampler2D uMap, uAo, uBloom, uDepth, uBehind;
uniform float uExposure, uBloomAmount, uAoOn, uTime, uVignette, uFade, uFocus, uBlur;
uniform float uColour, uContrast, uGrain;
uniform vec3 uShadowTint, uLightTint;
uniform vec2 uPixel;
uniform vec4 uProj;

${FILM}
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec2 q = vUv - 0.5;
  vec3 c = texture(uMap, vUv).rgb;
  if (uBlur > 0.001) {
    float z = texture(uDepth, vUv).r;
    float dist = uProj.z * uProj.w / (uProj.w - z * (uProj.w - uProj.z));
    float coc = clamp(abs(dist - uFocus) / max(dist, 0.1) * 1.6 - 0.12, 0.0, 1.0) * uBlur;
    // How far it spreads: a share of the picture's height, whatever the resolution.
    float reach = coc * 0.018 / uPixel.y;
    if (reach > 0.4) {
      vec4 s = vec4(0.0);
      bool far = dist > uFocus;
      float level = max(0.0, log2(reach * 0.2));
      for (int i = 0; i < 28; i++) {
        float r = sqrt((float(i) + 0.5) / 28.0), a = float(i) * 2.39996;
        vec2 o = vUv + vec2(cos(a), sin(a)) * r * reach * uPixel;
        s += far ? textureLod(uBehind, o, level) : vec4(min(texture(uMap, o).rgb, vec3(8.0)), 1.0);
      }
      c = mix(c, s.rgb / max(s.a, 1e-4), smoothstep(0.4, 1.6, reach) * smoothstep(0.0, 0.5, s.a));
    }
  }
  if (uAoOn > 0.5) {
    float ao = texture(uAo, vUv).r;
    float l = dot(c, vec3(0.333));
    c *= mix(mix(vec3(ao), vec3(1.0), vec3(0.10, 0.06, 0.04) * (1.0 - ao)), vec3(1.0), smoothstep(1.2, 3.0, l));
  }
  c += (texture(uBloom, vUv).rgb - 0.0) * uBloomAmount;
  c *= uExposure * (1.0 - dot(q, q) * uVignette);
  c = film(c);
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c *= mix(uShadowTint, uLightTint, smoothstep(0.0, 0.7, l));
  c = mix(vec3(l), c, uColour);
  c = pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
  // Darker darks and harder lights: film that was shot in a hurry.
  c = mix(c, c * c * (3.0 - 2.0 * c), uContrast);
  // The brightness, for smoothing edges; stars are left alone, or they'd turn into crosses.
  float sky = step(1.0, texture(uDepth, vUv).r);
  float bright = dot(c, vec3(0.299, 0.587, 0.114)) * (1.0 - sky);
  // Its grain is as coarse on a sharp screen as on any other.
  vec2 cell = floor(gl_FragCoord.xy / max(1.0, 1.0 / (uPixel.y * 1080.0)));
  float g = hash(cell + fract(uTime) * 61.0) + hash(cell * 1.7 + 11.0 + fract(uTime) * 37.0) - 1.0;
  c += g * uGrain * (1.0 - 0.75 * l);
  outColor = vec4(c * uFade, bright);
}
`;

/** Fast approximate anti-aliasing on the finished picture. */
const edges = `${HEAD}
uniform sampler2D uMap;
uniform vec2 uPixel;
void main() {
  float nw = texture(uMap, vUv + vec2(-1.0, -1.0) * uPixel).a, ne = texture(uMap, vUv + vec2(1.0, -1.0) * uPixel).a;
  float sw = texture(uMap, vUv + vec2(-1.0, 1.0) * uPixel).a, se = texture(uMap, vUv + vec2(1.0, 1.0) * uPixel).a;
  vec4 m = texture(uMap, vUv);
  float lo = min(m.a, min(min(nw, ne), min(sw, se))), hi = max(m.a, max(max(nw, ne), max(sw, se)));
  if (hi - lo < max(0.045, hi * 0.11)) { outColor = vec4(m.rgb, 1.0); return; }
  // Small lamps are no edges: smoothed, they would become crosses. Beside one: a single bright
  // corner, and dark again behind it. (Looked for twice: the panel's next lamp may be just there.)
  float mid = (lo + hi) * 0.5;
  vec4 lit = step(vec4(mid), vec4(nw, ne, sw, se));
  float count = dot(lit, vec4(1.0));
  if (count < 1.5 && m.a < mid) {
    vec2 way = vec2(lit.y + lit.w - lit.x - lit.z, lit.z + lit.w - lit.x - lit.y) * uPixel;
    if (min(texture(uMap, vUv + way * 2.0).a, texture(uMap, vUv + way * 4.0).a) < mid) { outColor = vec4(m.rgb, 1.0); return; }
  }
  vec2 dir = vec2(-((nw + ne) - (sw + se)), (nw + sw) - (ne + se));
  float r = max((nw + ne + sw + se) * 0.03125, 0.0078125);
  dir = clamp(dir / (min(abs(dir.x), abs(dir.y)) + r), -8.0, 8.0) * uPixel;
  vec4 one = texture(uMap, vUv - dir * 0.5), two = texture(uMap, vUv + dir * 0.5);
  // At its side: an edge that ends both ways within a few pixels.
  bool on = m.a > mid;
  if (count > 1.5 && count < 2.5 && on != (one.a > mid) && on != (two.a > mid)) { outColor = vec4(m.rgb, 1.0); return; }
  vec3 a = 0.5 * (texture(uMap, vUv + dir * (1.0 / 3.0 - 0.5)).rgb + texture(uMap, vUv + dir * (2.0 / 3.0 - 0.5)).rgb);
  vec3 b = a * 0.5 + 0.25 * (one.rgb + two.rgb);
  float lb = dot(b, vec3(0.299, 0.587, 0.114));
  outColor = vec4(lb < lo || lb > hi ? a : b, 1.0);
}
`;

export interface PostSettings {
  samples: number;
  occlusion: boolean;
  bloom: boolean;
  smooth: boolean;
}

function pass(fragment: string, uniforms: Record<string, unknown>): RawShaderMaterial {
  return new RawShaderMaterial({
    glslVersion: GLSL3,
    vertexShader: quad,
    fragmentShader: fragment,
    depthTest: false,
    depthWrite: false,
    blending: NoBlending,
    uniforms: Object.fromEntries(Object.entries(uniforms).map(([k, value]) => [k, { value }])),
  });
}

const LEVELS = 6;

export class Post {
  exposure = 1;
  bloom = 0.055;
  vignette = 0.75;
  fade = 1;
  /** How much of the colour stays, how much harder the light is, and how much grain there is. */
  colour = 0.8;
  contrast = 0.3;
  grain = 0.03;
  /** Depth of field for conversations: how strong, and the distance in focus. */
  blur = 0;
  focus = 2;
  readonly shadowTint = new Vector3(0.94, 1.0, 1.06);
  readonly lightTint = new Vector3(1.03, 1.0, 0.95);

  private readonly scene = new Scene();
  private readonly camera = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly screen = new Mesh(new PlaneGeometry(2, 2));
  private main!: WebGLRenderTarget;
  private aoA!: WebGLRenderTarget;
  private aoB!: WebGLRenderTarget;
  private last!: WebGLRenderTarget;
  private far: WebGLRenderTarget | null = null;
  private readonly downs: WebGLRenderTarget[] = [];
  private readonly ups: WebGLRenderTarget[] = [];
  private readonly unproject = new Matrix4();
  private readonly ao = pass(occlusion, {
    uDepth: null,
    uUnproject: this.unproject,
    uPixel: new Vector2(),
    uProj: null,
    uFrame: 0,
  });
  private readonly soft = pass(smoothAo, { uMap: null, uStep: new Vector2() });
  private readonly down = pass(down, { uMap: null, uPixel: new Vector2(), uFirst: 0 });
  private readonly up = pass(up, { uMap: null, uBase: null, uPixel: new Vector2(), uMix: 0.6 });
  private readonly back = pass(behind, {
    uMap: null,
    uDepth: null,
    uPixel: new Vector2(),
    uProj: null,
    uFocus: 2,
  });
  private readonly end = pass(finish, {
    uMap: null,
    uBehind: null,
    uAo: null,
    uBloom: null,
    uDepth: null,
    uExposure: 1,
    uBloomAmount: 0,
    uAoOn: 0,
    uTime: 0,
    uVignette: 0,
    uColour: 1,
    uContrast: 0,
    uGrain: 0,
    uFade: 1,
    uFocus: 2,
    uBlur: 0,
    uShadowTint: this.shadowTint,
    uLightTint: this.lightTint,
    uPixel: new Vector2(),
    uProj: null,
  });
  private readonly edge = pass(edges, { uMap: null, uPixel: new Vector2() });
  private readonly proj = { x: 1, y: 1, z: 0.1, w: 100, isVector4: true };
  private size = new Vector2();

  constructor(
    private readonly renderer: WebGLRenderer,
    readonly settings: PostSettings,
  ) {
    this.scene.add(this.screen);
    this.screen.frustumCulled = false;
    this.resize();
  }

  dispose(): void {
    this.release();
    const { ao, soft, down, up, back, end, edge } = this;
    for (const one of [ao, soft, down, up, back, end, edge]) one.dispose();
  }

  private release(): void {
    this.main?.depthTexture?.dispose();
    for (const t of [this.main, this.aoA, this.aoB, this.last, ...this.downs, ...this.ups])
      t?.dispose();
    this.far?.dispose();
    this.far = null;
    this.downs.length = this.ups.length = 0;
  }

  /** (Re)makes the off-screen pictures at the renderer's current size. */
  resize(): void {
    const { x: w, y: h } = this.renderer.getDrawingBufferSize(this.size);
    this.release();
    const depth = new DepthTexture(w, h, UnsignedInt248Type);
    depth.format = DepthStencilFormat;
    depth.minFilter = depth.magFilter = NearestFilter;
    this.main = new WebGLRenderTarget(w, h, {
      type: HalfFloatType,
      format: RGBAFormat,
      samples: this.settings.samples,
      depthTexture: depth,
      stencilBuffer: true,
      minFilter: LinearFilter,
      magFilter: LinearFilter,
    });
    const plain = (pw: number, ph: number, half: boolean) =>
      new WebGLRenderTarget(Math.max(1, pw), Math.max(1, ph), {
        type: half ? HalfFloatType : UnsignedByteType,
        depthBuffer: false,
        minFilter: LinearFilter,
        magFilter: LinearFilter,
      });
    this.aoA = plain(w >> 1, h >> 1, true);
    this.aoB = plain(w >> 1, h >> 1, true);
    this.last = plain(w, h, false);
    for (let i = 1; i <= LEVELS; i++) {
      this.downs.push(plain(w >> i, h >> i, true));
      this.ups.push(plain(w >> i, h >> i, true));
    }
    void RedFormat;
  }

  private draw(material: RawShaderMaterial, to: WebGLRenderTarget | null): void {
    this.screen.material = material;
    this.renderer.setRenderTarget(to);
    this.renderer.render(this.scene, this.camera);
  }

  render(scene: Scene, camera: PerspectiveCamera, time: number): void {
    const { renderer, settings } = this;
    renderer.setRenderTarget(this.main);
    renderer.clear();
    renderer.render(scene, camera);
    const depth = this.main.depthTexture as Texture;
    this.proj.x = camera.projectionMatrix.elements[0]!;
    this.proj.y = camera.projectionMatrix.elements[5]!;
    this.proj.z = camera.near;
    this.proj.w = camera.far;
    if (settings.occlusion) {
      this.unproject.copy(camera.projectionMatrixInverse);
      this.ao.uniforms['uDepth']!.value = depth;
      this.ao.uniforms['uProj']!.value = this.proj;
      this.ao.uniforms['uPixel']!.value.set(1 / this.main.width, 1 / this.main.height);
      this.draw(this.ao, this.aoA);
      this.soft.uniforms['uMap']!.value = this.aoA.texture;
      this.soft.uniforms['uStep']!.value.set(1 / this.aoA.width, 0);
      this.draw(this.soft, this.aoB);
      this.soft.uniforms['uMap']!.value = this.aoB.texture;
      this.soft.uniforms['uStep']!.value.set(0, 1 / this.aoA.height);
      this.draw(this.soft, this.aoA);
    }
    if (settings.bloom) {
      let from = this.main;
      this.downs.forEach((to, i) => {
        this.down.uniforms['uMap']!.value = from.texture;
        this.down.uniforms['uPixel']!.value.set(1 / from.width, 1 / from.height);
        this.down.uniforms['uFirst']!.value = i === 0 ? 1 : 0;
        this.draw(this.down, to);
        from = to;
      });
      let above = this.downs[LEVELS - 1]!;
      for (let i = LEVELS - 2; i >= 0; i--) {
        this.up.uniforms['uMap']!.value = above.texture;
        this.up.uniforms['uBase']!.value = this.downs[i]!.texture;
        this.up.uniforms['uPixel']!.value.set(1 / above.width, 1 / above.height);
        this.draw(this.up, this.ups[i]!);
        above = this.ups[i]!;
      }
    }
    if (this.blur > 0.001) {
      this.far ??= new WebGLRenderTarget(
        Math.max(1, this.main.width >> 1),
        Math.max(1, this.main.height >> 1),
        {
          type: HalfFloatType,
          depthBuffer: false,
          minFilter: LinearMipmapLinearFilter,
          magFilter: LinearFilter,
          generateMipmaps: true,
        },
      );
      const u = this.back.uniforms;
      u['uMap']!.value = this.main.texture;
      u['uDepth']!.value = depth;
      u['uProj']!.value = this.proj;
      u['uFocus']!.value = this.focus;
      u['uPixel']!.value.set(1 / this.main.width, 1 / this.main.height);
      this.draw(this.back, this.far);
    }
    const u = this.end.uniforms;
    u['uBehind']!.value = this.far?.texture ?? null;
    u['uMap']!.value = this.main.texture;
    u['uAo']!.value = this.aoA.texture;
    u['uDepth']!.value = depth;
    u['uBloom']!.value = this.ups[0]!.texture;
    u['uBloomAmount']!.value = settings.bloom ? this.bloom : 0;
    u['uAoOn']!.value = settings.occlusion ? 1 : 0;
    u['uExposure']!.value = this.exposure;
    u['uVignette']!.value = this.vignette;
    u['uColour']!.value = this.colour;
    u['uContrast']!.value = this.contrast;
    u['uGrain']!.value = this.grain;
    u['uFade']!.value = this.fade;
    u['uBlur']!.value = this.blur;
    u['uFocus']!.value = this.focus;
    u['uTime']!.value = time;
    u['uProj']!.value = this.proj;
    u['uPixel']!.value.set(1 / this.main.width, 1 / this.main.height);
    if (settings.smooth) {
      this.draw(this.end, this.last);
      this.edge.uniforms['uMap']!.value = this.last.texture;
      this.edge.uniforms['uPixel']!.value.set(1 / this.last.width, 1 / this.last.height);
      this.draw(this.edge, null);
    } else {
      this.draw(this.end, null);
    }
  }
}
