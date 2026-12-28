/**
 * The bridge's largest display: what the cameras outside see. Most of the time one of them looks ahead over
 * our own hull; when the sensors hold somebody, the long lens is on them. A real picture of the
 * ships outside (outside.ts), with what the cameras know written over it.
 */
import {
  CanvasTexture,
  GLSL3,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  NoBlending,
  NoColorSpace,
  OrthographicCamera,
  PlaneGeometry,
  RawShaderMaterial,
  Scene,
  WebGLRenderTarget,
  type Texture,
  type WebGLRenderer,
} from 'three';
import { closing, rangeOf, spokenBearing, type Contact } from '../../sim/contacts';
import { clock, DAY } from '../../sim/schedule';
import type { Outside, Placed } from '../outside';
import { FILM, GLINT, quad } from '../post';
import type { ShipMaterials } from '../shipMaterial';
import { INK, Pen, thousands, type At } from './pen';
import { brackets, inkOf } from './pictures';
import type { Outline, Readings } from './readings';

const TURN = Math.PI / 180;
/** The camera behind the mast: where it is and what it looks at (metres from the ship's middle: aft, up, to
 * port), and how much it sees from top to bottom, degrees. It turns slowly from side to side. */
const UPPER = {
  eye: [-4, 25, 5],
  to: [-62, -12, -8],
  view: 42,
  sway: 5,
  every: 90,
} as const;
/** The long lens: how far off its picture is taken from, and how wide it is, in lengths of the ship. */
const LENS = { far: 9, wide: 2.3 } as const;
/** Every so many seconds the long lens has a look at ordinary traffic, for so long. */
const ROUND = 70;
const GLANCE = 24;

const lens = /* glsl */ `precision highp float;
precision highp sampler2D;
in vec2 vUv;
out vec4 outColor;
uniform sampler2D uMap, uOver;
uniform float uTime, uGrain;
${FILM}
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec2 q = vUv - 0.5;
  vec3 c = texture(uMap, vUv).rgb;
  // Engines and lamps bloom in the glass.
  c += textureLod(uMap, vUv, 3.5).rgb * 0.05 + textureLod(uMap, vUv, 5.5).rgb * 0.035;
  c = pow(clamp(film(c * 1.12), 0.0, 1.0), vec3(1.0 / 2.0));
  c = mix(c, c * c * (3.0 - 2.0 * c), 0.35) * (1.0 - dot(q, q) * 0.55);
  c += (hash(floor(gl_FragCoord.xy) + fract(uTime) * 61.0) - 0.5) * uGrain;
  vec4 over = texture(uOver, vUv);
  outColor = vec4(c * (1.0 - over.a) + over.rgb, 1.0);
}`;

export class View {
  readonly texture: Texture;
  private readonly light: WebGLRenderTarget;
  private readonly picture: WebGLRenderTarget;
  private readonly pen: Pen;
  private readonly over: CanvasTexture;
  private readonly scene = new Scene();
  private readonly camera = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly pass: RawShaderMaterial;
  private readonly sheet: Mesh;
  /** What it has put before the camera; somebody else may have changed that since. */
  private placed: readonly Placed[] = [];

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly outside: Outside,
    private readonly shared: ShipMaterials['shared'],
    readonly size: readonly [number, number],
    readonly scale: number,
    samples: number,
  ) {
    const [w, h] = size.map((side) => Math.round(side * scale)) as [number, number];
    const mips = {
      generateMipmaps: true,
      minFilter: LinearMipmapLinearFilter,
      magFilter: LinearFilter,
    } as const;
    this.light = new WebGLRenderTarget(w, h, { ...mips, type: HalfFloatType, samples });
    this.picture = new WebGLRenderTarget(w, h, { ...mips, depthBuffer: false });
    this.texture = this.picture.texture;
    this.texture.colorSpace = NoColorSpace;
    this.texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    const canvas = Object.assign(document.createElement('canvas'), { width: w, height: h });
    this.pen = new Pen(canvas.getContext('2d')!, ...size);
    this.over = new CanvasTexture(canvas);
    this.over.premultiplyAlpha = true;
    this.over.generateMipmaps = false;
    this.over.minFilter = LinearFilter;
    this.pass = new RawShaderMaterial({
      glslVersion: GLSL3,
      vertexShader: quad,
      fragmentShader: lens,
      depthTest: false,
      depthWrite: false,
      blending: NoBlending,
      uniforms: {
        uMap: { value: this.light.texture },
        uOver: { value: this.over },
        uTime: { value: 0 },
        uGrain: { value: 0.035 },
      },
    });
    this.sheet = new Mesh(new PlaneGeometry(2, 2), this.pass);
    this.sheet.frustumCulled = false;
    this.scene.add(this.sheet);
  }

  draw(now: Readings, time: number): void {
    const { renderer, outside, shared, pen, scale } = this;
    const held = now.watched;
    const wanted = held?.model && (held.side !== null || time % ROUND > ROUND - GLANCE);
    // Until the model of somebody is here, the lens would show nothing between its brackets.
    const seen = wanted && outside.prepare([held.model]) ? held : null;
    pen.start(scale, null);
    if (seen) this.follow(seen, now, time);
    else this.ahead(now, time);
    this.over.needsUpdate = true;

    outside.fill = 0;
    outside.shift.set(0, 0);
    outside.sky.update(time);
    outside.aim(this.size[0] / this.size[1]);
    outside.cast();
    const [target, glint] = [renderer.getRenderTarget(), shared.uGlint.value];
    shared.uGlint.value = GLINT;
    renderer.setRenderTarget(this.light);
    renderer.render(outside.scene, outside.camera);
    shared.uGlint.value = glint;
    this.pass.uniforms['uTime']!.value = time;
    renderer.setRenderTarget(this.picture);
    renderer.render(this.scene, this.camera);
    renderer.setRenderTarget(target);
  }

  dispose(): void {
    this.light.dispose();
    this.picture.dispose();
    this.over.dispose();
    this.pass.dispose();
    this.sheet.geometry.dispose();
  }

  private place(ships: readonly Placed[]): void {
    if (this.outside.holds(this.placed) && same(this.placed, ships)) return;
    this.placed = ships;
    this.outside.compose(ships);
  }

  /** Ahead, over our own hull. */
  private ahead(now: Readings, time: number): void {
    this.place([{ model: now.ours.model, burn: 0.45 }]);
    const { eye, to, view, sway, every } = UPPER;
    const turn = Math.sin((time / every) * Math.PI * 2) * sway;
    const [x, z] = [to[0] - eye[0], to[2] - eye[2]];
    const [cos, sin] = [Math.cos(turn * TURN), Math.sin(turn * TURN)];
    const way = [x * cos - z * sin, to[1] - eye[1], x * sin + z * cos] as const;
    const far = Math.hypot(...way);
    Object.assign(this.outside.orbit, {
      yaw: Math.atan2(way[0], -way[2]) / TURN,
      pitch: Math.asin(-way[1] / far) / TURN,
      far,
      view,
    });
    this.outside.orbit.at.splice(0, 3, eye[0] + way[0], eye[1] + way[1], eye[2] + way[2]);
    // Our bow is at 000; what lies to starboard has the higher bearing.
    const bearing = (Math.atan2(-way[2], -way[0]) / TURN + 360) % 360;
    this.write('Upper camera', now, bearing, view * (this.size[0] / this.size[1]));
  }

  /** The long lens on somebody. */
  private follow(one: Contact, now: Readings, time: number): void {
    const { outside, pen, size } = this;
    const outline = outside.outlineOf(one.model!);
    const long = outline ? lengthOf(outline) : 80;
    const [vx, vy] = [one.drift[0] / 3600 + now.orders.leg.speed, one.drift[1] / 3600];
    const drifts = one.loud <= 0;
    // What drifts turns over once in a few hours; a ship keeps its bow where it goes.
    const yaw = drifts ? Math.floor(now.total * 4) * 0.36 : Math.atan2(vy, vx) / TURN;
    this.place([{ model: one.model!, yaw, burn: one.loud, lamps: 1 }]);
    const wide = long * LENS.wide;
    const far = long * LENS.far;
    const shake = (n: number) =>
      (Math.sin(time * 1.7 + n) + Math.sin(time * 2.9 + n * 5)) * long * 0.0022;
    Object.assign(outside.orbit, {
      yaw: Math.atan2(-one.ahead, one.right) / TURN,
      pitch: 7,
      far,
      view: (2 * Math.atan((wide * size[1]) / size[0] / 2 / far)) / TURN,
    });
    outside.orbit.at.splice(0, 3, shake(1), shake(2), shake(3));

    const [w, h] = size;
    const ink = inkOf(one.side);
    brackets(pen, w / 2, h / 2 + 6, w * 0.27, h * 0.33, one.side ? ink : INK.bright, 4);
    const x = w / 2 + w * 0.27 + 26;
    const name = { size: 40, colour: INK.bright, bold: true };
    pen
      .lines(one.name, w - x - 24, name)
      .reverse()
      .forEach((line, i) => pen.text(x, h / 2 - 60 - i * 44, line, name));
    pen.text(x, h / 2 - 22, `${thousands(rangeOf(one), 100)} km`, { size: 32 });
    const speed = closing(one);
    pen.text(
      x,
      h / 2 + 12,
      `${speed >= 0 ? 'closing' : 'opening'} ${Math.abs(speed).toFixed(1)} km/s`,
      {
        size: 28,
      },
    );
    this.write('Long lens', now, Number(spokenBearing(one)), 1.2);
  }

  /** Which camera it is, the time, and which way it looks. */
  private write(name: string, now: Readings, bearing: number, wide: number): void {
    const { pen } = this;
    const [w, h] = this.size;
    pen.box(0, h - 46, w, 46, 'rgb(4 8 10 / 62%)');
    pen.text(24, h - 13, name.toUpperCase(), { size: 30, colour: INK.bright, bold: true });
    pen.text(w - 24, h - 13, clock(Math.floor(now.total % DAY)), { size: 30, align: 'right' });
    const tape: At = [w / 2 - 230, 14];
    const step = wide > 10 ? 5 : 1;
    pen.box(tape[0] - 16, 0, 492, 56, 'rgb(4 8 10 / 50%)');
    for (let k = -4; k <= 4; k++) {
      const mark = Math.round(bearing / step + k) * step;
      const x = w / 2 + ((mark - bearing) / step) * 54;
      if (Math.abs(x - w / 2) > 230) continue;
      const large = Math.round(mark / step) % 2 === 0;
      pen.line(
        [
          [x, 0],
          [x, large ? 16 : 9],
        ],
        INK.plain,
        3,
      );
      if (large)
        pen.text(x, 42, String((mark + 360) % 360).padStart(3, '0'), { size: 25, align: 'center' });
    }
    pen.shape(
      [
        [w / 2 - 9, 60],
        [w / 2 + 9, 60],
        [w / 2, 47],
      ],
      INK.note,
    );
  }
}

function same(a: readonly Placed[], b: readonly Placed[]): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

export function lengthOf(outline: Outline): number {
  const xs = outline.map(([x]) => x);
  return Math.max(...xs) - Math.min(...xs);
}
