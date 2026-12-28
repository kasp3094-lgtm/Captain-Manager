/**
 * Takes the pictures of the crew for their files: head and shoulders before a grey wall, in what
 * they wear on duty, with a lamp of their own.
 */
import {
  GLSL3,
  HalfFloatType,
  Mesh,
  OrthographicCamera,
  PerspectiveCamera,
  PlaneGeometry,
  RawShaderMaterial,
  Scene,
  Vector3,
  WebGLRenderTarget,
  type WebGLRenderer,
} from 'three';
import type { Actor } from './crew/actor';
import type { Colour } from './crew/compose';
import type { CrewMaterials } from './crew/material';
import type { Person } from './crew/person';
import { BONE } from './crew/skeleton';
import { FILM, GLINT, quad } from './post';

/** Pixels of a picture, each way. */
const SIZE = 320;
/** How much light there is, from where: even part and slopes along x, y, z (three colours each). */
const LIGHT = [0.62, 0.64, 0.68, 0.05, 0.05, 0.06, 0.16, 0.16, 0.17, 0.12, 0.12, 0.12];
const SEEN = 16;

const BACKDROP = /* glsl */ `precision highp float;
in vec2 vUv;
out vec4 outColor;
uniform float uGain;
void main() {
  float r = length((vUv - vec2(0.42, 0.62)) * vec2(1.0, 0.85));
  // The same behind everyone, however the lens is set.
  outColor = vec4(mix(vec3(0.2, 0.22, 0.215), vec3(0.028, 0.033, 0.034), smoothstep(0.0, 0.95, r)) / uGain, 1.0);
}
`;

const DEVELOP = /* glsl */ `precision highp float;
precision highp sampler2D;
uniform sampler2D uMap;
uniform float uGain;
in vec2 vUv;
out vec4 outColor;
${FILM}
void main() {
  vec3 c = pow(clamp(film(texture(uMap, vUv).rgb * uGain), 0.0, 1.0), vec3(1.0 / 2.2));
  // As muted as the rest of the picture is (post.ts).
  outColor = vec4(mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, 0.84), 1.0);
}
`;

/** Pale faces would lose their shape in the light that dark ones need, so they get less of it. */
function exposure([r, g, b]: Colour): number {
  const light = 0.21 * (r / 255) ** 2.2 + 0.72 * (g / 255) ** 2.2 + 0.07 * (b / 255) ** 2.2;
  return Math.min(1.35, Math.max(0.8, 1.25 * (0.2 / light) ** 0.4));
}

export class Studio {
  private readonly scene = new Scene();
  private readonly flat = new Scene();
  private readonly camera = new PerspectiveCamera(SEEN, 1, 0.2, 6);
  private readonly still = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly film: WebGLRenderTarget;
  private readonly print: WebGLRenderTarget;
  private readonly developer: RawShaderMaterial;
  /** How far the lens is open. */
  private readonly gain = { value: 1 };

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly materials: CrewMaterials,
  ) {
    this.film = new WebGLRenderTarget(SIZE, SIZE, { type: HalfFloatType, samples: 4 });
    this.print = new WebGLRenderTarget(SIZE, SIZE, { depthBuffer: false });
    const plane = new PlaneGeometry(2, 2);
    const paper = { glslVersion: GLSL3, vertexShader: quad, depthTest: false, depthWrite: false };
    const uGain = this.gain;
    const backdrop = new Mesh(
      plane,
      new RawShaderMaterial({ ...paper, fragmentShader: BACKDROP, uniforms: { uGain } }),
    );
    backdrop.renderOrder = -1;
    this.developer = new RawShaderMaterial({
      ...paper,
      fragmentShader: DEVELOP,
      uniforms: { uMap: { value: this.film.texture }, uGain },
    });
    const sheet = new Mesh(plane, this.developer);
    backdrop.frustumCulled = sheet.frustumCulled = false;
    this.scene.add(backdrop);
    this.flat.add(sheet);
  }

  /** The picture of someone, as an address for an <img>. The lens is set for their skin. */
  async take(person: Person, actor: Actor, skin: Colour): Promise<string | null> {
    const { renderer, scene, camera } = this;
    this.gain.value = exposure(skin);
    Object.assign(person.stance, { x: 0, y: 0, z: 0, facing: 0 });
    // They turn a little to one side, and look into the lens. First let them settle.
    const side = person.id.length % 2 ? 0.3 : -0.3;
    const head = new Float32Array(3);
    const aim = () => {
      person.place();
      person.bones.where(person.stance, BONE.head, head);
      const [x, y, z] = [head[0]!, head[1]!, head[2]!];
      camera.position.set(x + side, y + 0.055, z + 1.5);
      camera.lookAt(x, y - 0.01, z);
      camera.updateMatrixWorld(true);
      actor.look([x + side, y + 0.05, z + 1.5]);
    };
    actor.look(null);
    for (let i = 0; i < 8; i++) actor.update(0.12, true);
    aim();
    for (let i = 0; i < 12; i++) actor.update(0.06, true);
    aim();
    person.air.set([...LIGHT, ...LIGHT]);
    person.detail(0);
    person.group.visible = true;
    scene.add(person.group);

    const { glint, keyAt, keyFrom, keyReach } = this.materials;
    const was = {
      glint: glint.value,
      at: keyAt.clone(),
      from: keyFrom.clone(),
      reach: keyReach.value,
      target: renderer.getRenderTarget(),
    };
    glint.value = GLINT / this.gain.value;
    const face = new Vector3(head[0], head[1]! + 0.035, head[2]);
    const from = new Vector3(-Math.sign(side) * 0.62, 0.55, 0.56).normalize();
    this.materials.lamp(face, from, 1.15);
    renderer.setRenderTarget(this.film);
    renderer.clear();
    renderer.render(scene, camera);
    renderer.setRenderTarget(this.print);
    renderer.render(this.flat, this.still);
    renderer.setRenderTarget(was.target);
    glint.value = was.glint;
    keyAt.copy(was.at);
    keyFrom.copy(was.from);
    keyReach.value = was.reach;
    scene.remove(person.group);
    return this.develop();
  }

  private async develop(): Promise<string | null> {
    const pixels = new Uint8Array(SIZE * SIZE * 4);
    await this.renderer.readRenderTargetPixelsAsync(this.print, 0, 0, SIZE, SIZE, pixels);
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = SIZE;
    const context = canvas.getContext('2d');
    if (!context) return null;
    const picture = context.createImageData(SIZE, SIZE);
    // The graphics card counts rows from the bottom.
    for (let row = 0; row < SIZE; row++)
      picture.data.set(
        pixels.subarray((SIZE - 1 - row) * SIZE * 4, (SIZE - row) * SIZE * 4),
        row * SIZE * 4,
      );
    context.putImageData(picture, 0, 0);
    const blob = await new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/webp', 0.9));
    return blob && URL.createObjectURL(blob);
  }

  dispose(): void {
    this.film.dispose();
    this.print.dispose();
    this.developer.dispose();
  }
}
