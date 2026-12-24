/**
 * Smooths the light sheets as they load. Their eight bits leave steps of two or three percent,
 * which show as faint bands on a plain wall. Where neighbouring texels are a step or two apart
 * the light really ran smoothly between them, so that is put back, at ten bits.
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

const vertex = /* glsl */ `
in vec3 position;
void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

const fragment = /* glsl */ `
precision highp float;
uniform sampler2D uMap;
uniform float uReach, uDither;
out vec4 outColor;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  ivec2 at = ivec2(gl_FragCoord.xy), last = textureSize(uMap, 0) - 1;
  vec3 c = texelFetch(uMap, at, 0).rgb, s = c, w = vec3(1.0);
  for (int i = 1; i <= 36; i++) {
    float r = uReach * sqrt(float(i) / 36.0), a = float(i) * 2.39996;
    ivec2 q = clamp(at + ivec2(round(vec2(cos(a), sin(a)) * r)), ivec2(0), last);
    vec3 v = texelFetch(uMap, q, 0).rgb;
    vec3 k = 1.0 - smoothstep(1.1, 2.3, abs(v - c) * 255.0);
    s += v * k;
    w += k;
  }
  vec3 most = vec3(0.9 / 255.0);
  outColor = vec4(clamp(s / w, c - most, c + most) + (hash(vec2(at)) - 0.5) * uDither, 1.0);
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
    uniforms: { uMap: { value: null }, uReach: { value: 5 }, uDither: { value: 0 } },
  });

  constructor(private readonly renderer: WebGLRenderer) {
    const quad = new Mesh(new PlaneGeometry(2, 2), this.material);
    quad.frustumCulled = false;
    this.scene.add(quad);
  }

  /** A smoother copy of a sheet. The original is let go. */
  refine(sheet: Texture): WebGLRenderTarget {
    const { width, height } = sheet.image as { width: number; height: number };
    const first = target(width, height);
    const second = target(width, height);
    this.draw(sheet, first, 4, 0);
    this.draw(first.texture, second, 11, 1 / 1023);
    first.dispose();
    sheet.dispose();
    return second;
  }

  private draw(from: Texture, to: WebGLRenderTarget, reach: number, dither: number): void {
    const u = this.material.uniforms;
    u['uMap']!.value = from;
    u['uReach']!.value = reach;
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
