/**
 * Turns the light sheets into colours as they load. A sheet is three grey pictures, one under the
 * other: how bright the light is, and how much red and blue it has for its green (encode_light in
 * art/kit/export.py). Their eight bits leave steps of two or three percent, which show as faint
 * bands on a plain wall. Where neighbouring texels are a step or two apart the light really ran
 * smoothly between them, so that is put back, at ten bits.
 */
import {
  GLSL3,
  LinearFilter,
  Mesh,
  NoBlending,
  OrthographicCamera,
  PlaneGeometry,
  RawShaderMaterial,
  RGBAFormat,
  Scene,
  WebGLRenderTarget,
  type Texture,
  type TextureDataType,
  type WebGLRenderer,
} from 'three';

/** Steps for every doubling of red or blue against green, as in art/kit/export.py. */
const TONE = 32;

const vertex = /* glsl */ `
in vec3 position;
void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

const fragment = /* glsl */ `
precision highp float;
uniform sampler2D uMap;
uniform bool uGather;
uniform float uReach, uRoot, uDither;
out vec4 outColor;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
/** Brightness and tone as red, green and blue. */
vec3 colour(vec3 s) {
  vec2 tone = exp2((s.yz * 255.0 - 128.0) / ${TONE.toFixed(1)});
  return s.x * pow(vec3(tone.x, 1.0, tone.y) * 3.0 / (tone.x + 1.0 + tone.y), vec3(uRoot));
}
void main() {
  ivec2 at = ivec2(gl_FragCoord.xy), last = textureSize(uMap, 0) - 1;
  if (uGather) {
    int h = textureSize(uMap, 0).y / 3;
    outColor = vec4(texelFetch(uMap, at, 0).r, texelFetch(uMap, at + ivec2(0, h), 0).r,
                    texelFetch(uMap, at + ivec2(0, 2 * h), 0).r, 1.0);
    return;
  }
  vec3 c = texelFetch(uMap, at, 0).rgb, s = c, w = vec3(1.0);
  for (int i = 1; i <= 36 && uReach > 0.0; i++) {
    float r = uReach * sqrt(float(i) / 36.0), a = float(i) * 2.39996;
    ivec2 q = clamp(at + ivec2(round(vec2(cos(a), sin(a)) * r)), ivec2(0), last);
    vec3 v = texelFetch(uMap, q, 0).rgb;
    vec3 k = 1.0 - smoothstep(1.1, 2.3, abs(v - c) * 255.0);
    s += v * k;
    w += k;
  }
  vec3 most = vec3(0.9 / 255.0);
  s = clamp(s / w, c - most, c + most);
  outColor = vec4((uRoot > 0.0 ? colour(s) : s) + (hash(vec2(at)) - 0.5) * uDither, 1.0);
}
`;

export class LightRefiner {
  private readonly scene = new Scene();
  private readonly camera = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly material = new RawShaderMaterial({
    name: 'refine',
    glslVersion: GLSL3,
    vertexShader: vertex,
    fragmentShader: fragment,
    depthTest: false,
    depthWrite: false,
    blending: NoBlending,
    uniforms: {
      uMap: { value: null },
      uGather: { value: false },
      uReach: { value: 0 },
      uRoot: { value: 0 },
      uDither: { value: 0 },
    },
  });

  /** Without `smooth` the steps stay: quicker, for simple graphics cards. */
  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly smooth: boolean,
  ) {
    const quad = new Mesh(new PlaneGeometry(2, 2), this.material);
    quad.frustumCulled = false;
    this.scene.add(quad);
  }

  /** A light sheet as colours: square roots, for shades that are fine enough where it is dim. */
  light(sheet: Texture): WebGLRenderTarget {
    return this.read(sheet, 1 / 2, this.smooth);
  }

  /** A sheet of reflections as colours: fourth roots, as a lamp is so much brighter than a floor. */
  mirror(sheet: Texture): WebGLRenderTarget {
    return this.read(sheet, 1 / 4, false);
  }

  /** The original is let go. */
  private read(sheet: Texture, root: number, smooth: boolean): WebGLRenderTarget {
    const { width, height } = sheet.image as { width: number; height: number };
    const first = target(width, height / 3);
    const second = target(width, height / 3);
    this.draw(sheet, first, { gather: true });
    sheet.dispose();
    if (!smooth) {
      this.draw(first.texture, second, { root });
      first.dispose();
      return second;
    }
    this.draw(first.texture, second, { reach: 4 });
    this.draw(second.texture, first, { reach: 11, root, dither: 1 / 1023 });
    second.dispose();
    return first;
  }

  private draw(
    from: Texture,
    to: WebGLRenderTarget,
    { gather = false, reach = 0, root = 0, dither = 0 },
  ): void {
    const u = this.material.uniforms;
    u['uMap']!.value = from;
    u['uGather']!.value = gather;
    u['uReach']!.value = reach;
    u['uRoot']!.value = root;
    u['uDither']!.value = dither;
    const before = this.renderer.getRenderTarget();
    this.renderer.setRenderTarget(to);
    this.renderer.render(this.scene, this.camera);
    this.renderer.setRenderTarget(before);
    u['uMap']!.value = null;
  }
}

/** Ten bits a channel. three.js has no name for it, but passes WebGL's own through. */
const TEN_BITS = 'UNSIGNED_INT_2_10_10_10_REV' as unknown as TextureDataType;

function target(width: number, height: number): WebGLRenderTarget {
  return new WebGLRenderTarget(width, height, {
    format: RGBAFormat,
    type: TEN_BITS,
    internalFormat: 'RGB10_A2',
    depthBuffer: false,
    minFilter: LinearFilter,
    magFilter: LinearFilter,
    generateMipmaps: false,
  });
}
