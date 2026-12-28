/**
 * Space, seen from outside: ships in the sun before the sky, for the tablet's model of our own ship,
 * the bridge's displays and the opening film; and their outlines, for the displays and the decision
 * screen. The ships are made like rooms (art/ships/): the light of the planet and the stars, of windows
 * and engines is baked. The sun is added here, with the shadows it throws, so a ship can lie in it any
 * way it likes, drift and turn.
 *
 * Distances here are a model's: one unit is METRES metres.
 */
import {
  DepthTexture,
  DoubleSide,
  GLSL3,
  Group,
  LessEqualCompare,
  LinearFilter,
  Matrix4,
  Mesh,
  NearestFilter,
  OrthographicCamera,
  PerspectiveCamera,
  RawShaderMaterial,
  Scene,
  UnsignedIntType,
  Vector2,
  Vector3,
  WebGLRenderTarget,
  type Texture,
  type WebGLRenderer,
} from 'three';
import type { LightRefiner } from './refine';
import { RoomView, type RoomLoader } from './room';
import type { ShipMaterials, SunUniforms } from './shipMaterial';
import { Sky, SUN } from './sky';

/** Models are an eighth of their real size (SCALE in art/ships/hull.py). */
export const METRES = 8;

/** The light of the sun on the ships. */
const SUNLIGHT = new Vector3(1.0, 0.93, 0.82).multiplyScalar(2.6);
/** Shadow map: pixels each way. */
const SHADE = 2048;
const TURN = Math.PI / 180;
/** Far enough that no surface seems to bend round the few things a hull mirrors. */
const FAR = 1e5;

type Triple = readonly [number, number, number];

/** One ship in the picture: its model, where its middle is (metres: aft, up, to port of the middle
 * of the picture), its heading (degrees, 0: bow to the left as our own ship lies), how hard its
 * engines burn and whether its lamps are lit (0 to 1; ships of one kind share these two). */
export interface Placed {
  readonly model: string;
  readonly at?: Triple;
  readonly yaw?: number;
  readonly pitch?: number;
  readonly roll?: number;
  /** How large it is: 1 as it was built. */
  readonly scale?: number;
  /** Where it goes: metres a second aft, up and to port. */
  readonly drift?: Triple;
  /** How it turns: degrees a second of yaw, pitch and roll. */
  readonly spin?: Triple;
  readonly burn?: number;
  readonly lamps?: number;
  /** So far off that its shadow falls on nobody: the others' shadows are the sharper for it. */
  readonly far?: boolean;
}

/** From where the picture is taken: round a point (metres), so many degrees round and up. */
export interface Orbit {
  /** 0: from port, 90: from ahead, 180: from starboard, 270: from astern. */
  yaw: number;
  pitch: number;
  /** How far away, metres. */
  far: number;
  readonly at: [number, number, number];
  /** Vertical field of view, degrees. */
  view: number;
}

interface Vessel {
  readonly room: RoomView;
  /** Its middle in its own space, and how far it reaches. */
  readonly middle: Vector3;
  readonly reach: number;
  /** As many of it as a picture has needed so far: the model itself, and copies that share its shapes. */
  readonly copies: Group[];
}

interface Shown {
  readonly placed: Placed;
  readonly vessel: Vessel;
  readonly group: Group;
}

const depthOnly = () =>
  new RawShaderMaterial({
    glslVersion: GLSL3,
    vertexShader: /* glsl */ `precision highp float;
uniform mat4 projectionMatrix, viewMatrix, modelMatrix;
in vec4 position;
void main() { gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position.xyz, 1.0); }`,
    fragmentShader: `precision highp float;
void main() {}`,
    side: DoubleSide,
    colorWrite: false,
  });

export class Outside {
  readonly scene = new Scene();
  readonly camera = new PerspectiveCamera(30, 1, 0.05, 400);
  readonly sky: Sky;
  /** Where the camera is. */
  readonly orbit: Orbit = { yaw: 40, pitch: 18, far: 190, at: [0, 0, 0], view: 30 };
  /** Moves the picture to the right and up: shares of its width and height. */
  readonly shift = new Vector2();
  /** How far beyond the middle of the picture there can be something to see, metres. */
  depth = 2500;

  private readonly vessels = new Map<string, Vessel>();
  private readonly loading = new Map<string, Promise<Vessel | null>>();
  private wanted: readonly Placed[] = [];
  private shown: Shown[] = [];
  /** Seconds since the ships were put in the picture. */
  private time = 0;
  private readonly shade: WebGLRenderTarget;
  private readonly sunCamera = new OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
  private readonly shadow = depthOnly();
  private shadowOf = '';
  private readonly sun: SunUniforms;

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly loader: RoomLoader,
    private readonly materials: ShipMaterials,
    private readonly refiner: LightRefiner,
    private readonly hands: RawShaderMaterial,
    noise: Texture,
  ) {
    const depth = new DepthTexture(SHADE, SHADE, UnsignedIntType);
    depth.compareFunction = LessEqualCompare;
    depth.minFilter = depth.magFilter = LinearFilter;
    this.shade = new WebGLRenderTarget(SHADE, SHADE, {
      depthTexture: depth,
      minFilter: NearestFilter,
      magFilter: NearestFilter,
    });
    this.sun = {
      uShade: { value: depth },
      uShadeFrom: { value: new Matrix4() },
      uSunWay: { value: SUN.clone() },
      uSunLight: { value: SUNLIGHT.clone() },
      uShadeStep: { value: 1 },
      uFill: { value: new Vector3() },
    };
    this.sky = new Sky(noise);
    this.scene.add(this.sky.mesh);
  }

  /** Fetches models ahead of time. True once all of them are here. */
  prepare(models: Iterable<string>): boolean {
    let here = true;
    for (const model of models) {
      if (this.vessels.has(model)) continue;
      here = false;
      if (!this.loading.has(model)) this.loading.set(model, this.load(model));
    }
    return here;
  }

  /** The ships in the picture. Those whose model isn't here yet appear once it is. */
  compose(ships: readonly Placed[]): void {
    this.wanted = ships;
    this.time = 0;
    this.prepare(ships.map((ship) => ship.model));
    this.place();
  }

  /** Those that drift or turn go to where they are so many seconds after they were put in the picture. */
  moveTo(seconds: number): void {
    if (this.time === seconds) return;
    this.time = seconds;
    for (const ship of this.shown) if (moves(ship.placed)) this.lay(ship);
  }

  /** Light from the camera's side for what the sun doesn't reach: 0 is as it would be, 1 shows all. */
  set fill(amount: number) {
    this.sun.uFill.value.set(0.55, 0.62, 0.75).multiplyScalar(amount);
  }

  /** Whether these are the ships last put in the picture. */
  holds(ships: readonly Placed[]): boolean {
    return this.wanted === ships;
  }

  /** The line round a model seen from port, metres aft of its bow and up; null until it is here. */
  outlineOf(model: string): readonly (readonly [number, number])[] | null {
    this.prepare([model]);
    return this.vessels.get(model)?.room.head.outline ?? null;
  }

  /** Whether every ship that belongs in the picture is in it. */
  get complete(): boolean {
    return this.shown.length === this.wanted.length;
  }

  /** How hard a ship's engines burn, and how bright its lamps are; by its number in the picture. */
  power(index: number, burn: number, lamps = 1): void {
    for (const material of this.ship(index)?.vessel.room.materials ?? [])
      (material.uniforms['uLamps']!.value as Vector2).set(burn, lamps);
  }

  /** Aims the camera along its orbit; `aspect` is the picture's width against its height. */
  aim(aspect: number): void {
    const { camera, orbit, shift, sky, sun } = this;
    sun.uSunLight.value.copy(SUNLIGHT).multiplyScalar(sky.risen);
    const [x, y, z] = orbit.at;
    const flat = Math.cos(orbit.pitch * TURN) * orbit.far;
    camera.position.set(
      x - Math.sin(orbit.yaw * TURN) * flat,
      y + Math.sin(orbit.pitch * TURN) * orbit.far,
      z + Math.cos(orbit.yaw * TURN) * flat,
    );
    AIM.set(x, y, z);
    camera.position.divideScalar(METRES);
    AIM.divideScalar(METRES);
    camera.up.set(0, 1, 0);
    camera.lookAt(AIM);
    camera.aspect = aspect;
    camera.fov = orbit.view;
    camera.near = Math.max(0.05, (orbit.far * 0.02) / METRES);
    camera.far = (orbit.far + this.depth) / METRES;
    camera.updateProjectionMatrix();
    camera.projectionMatrix.elements[8]! -= shift.x * 2;
    camera.projectionMatrix.elements[9]! -= shift.y * 2;
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    camera.updateMatrixWorld(true);
  }

  /** Where a point of the picture (metres) shows, in shares of its width and height from its top
   * left corner; null if it is behind the camera. */
  project(point: Triple): [number, number] | null {
    AIM.set(...point).divideScalar(METRES);
    if (AIM.clone().applyMatrix4(this.camera.matrixWorldInverse).z > -this.camera.near) return null;
    AIM.project(this.camera);
    return [AIM.x * 0.5 + 0.5, 0.5 - AIM.y * 0.5];
  }

  /** The middle of a ship in its own space, metres aft, up and to port; null until it is here. */
  middleOf(index: number): [number, number, number] | null {
    const ship = this.ship(index);
    if (!ship) return null;
    const { x, y, z } = ship.vessel.middle;
    return [x * METRES, y * METRES, z * METRES];
  }

  /** A point of a ship, given in metres from its bow aft, above its keel line and to port of its
   * middle, where that ship lies in the picture. */
  onShip(index: number, [aft, up, port]: Triple): Vector3 | null {
    const ship = this.ship(index);
    if (!ship) return null;
    const point = new Vector3(aft / METRES, up / METRES, port / METRES);
    return point.applyMatrix4(ship.group.matrixWorld).multiplyScalar(METRES);
  }

  /** Whether a ship's own hull hides a point on it from the camera. */
  hides(index: number, at: Triple): boolean {
    const ship = this.ship(index);
    if (!ship) return true;
    const { group, vessel } = ship;
    const eye = this.camera.position.clone().applyMatrix4(TURNED.copy(group.matrixWorld).invert());
    eye.multiplyScalar(METRES);
    return (vessel.room.head.boxes ?? []).some((box) => crosses(box, [eye.x, eye.y, eye.z], at));
  }

  /** Draws the shadows anew if the ships have moved. Call before the picture is taken. */
  cast(): void {
    const near = this.shown.filter(({ placed }) => !placed.far);
    const moving = near.some(({ placed }) => moves(placed));
    const key = JSON.stringify([near.map(({ placed }) => placed), moving ? this.time : 0]);
    if (key === this.shadowOf || this.shown.length === 0) return;
    this.shadowOf = key;
    if (near.length === 0) {
      // Nobody throws a shadow: the whole picture lies outside of them.
      this.sun.uShadeFrom.value.makeTranslation(9, 9, 0);
      return;
    }
    let far = 0;
    const middle = new Vector3();
    for (const ship of near) middle.add(this.centre(ship).divideScalar(near.length));
    for (const ship of near)
      far = Math.max(far, this.centre(ship).distanceTo(middle) + reachOf(ship));
    const { sunCamera: sun, renderer, scene } = this;
    sun.left = sun.bottom = -far;
    sun.right = sun.top = far;
    sun.near = 0.1;
    sun.far = far * 4;
    sun.position.copy(middle).addScaledVector(SUN, far * 2);
    sun.up.set(0, 1, 0);
    sun.lookAt(middle);
    sun.updateProjectionMatrix();
    sun.updateMatrixWorld(true);
    this.sun.uShadeFrom.value.multiplyMatrices(sun.projectionMatrix, sun.matrixWorldInverse);
    this.sun.uShadeStep.value = (far * 2) / SHADE;
    const before = renderer.getRenderTarget();
    const hidden = this.meshes(
      (mesh, { placed }) =>
        placed.far === true || (mesh.material as RawShaderMaterial).name !== 'solid',
    );
    for (const mesh of hidden) mesh.visible = false;
    this.sky.mesh.visible = false;
    scene.overrideMaterial = this.shadow;
    renderer.setRenderTarget(this.shade);
    renderer.clear();
    renderer.render(scene, sun);
    scene.overrideMaterial = null;
    this.sky.mesh.visible = true;
    for (const mesh of hidden) mesh.visible = true;
    renderer.setRenderTarget(before);
  }

  dispose(): void {
    for (const { room } of this.vessels.values()) room.dispose();
    this.shade.depthTexture?.dispose();
    this.shade.dispose();
    this.shadow.dispose();
  }

  /** A ship by its number in the picture, once its model is here. */
  private ship(index: number): Shown | undefined {
    return this.shown.find(({ placed }) => placed === this.wanted[index]);
  }

  private centre({ group, vessel }: Shown): Vector3 {
    return vessel.middle.clone().applyMatrix4(group.matrixWorld);
  }

  private meshes(which: (mesh: Mesh, ship: Shown) => boolean): Mesh[] {
    const out: Mesh[] = [];
    for (const ship of this.shown)
      for (const child of ship.group.children)
        if (child instanceof Mesh && which(child, ship)) out.push(child);
    return out;
  }

  private async load(model: string): Promise<Vessel | null> {
    try {
      const room = new RoomView(await this.loader.load(model, 'outside'));
      const { materials, sun } = this;
      const make = (pass: Parameters<ShipMaterials['make']>[0]) => materials.makeOutside(pass, sun);
      const steps = room.prepare(this.renderer, { ...materials, make }, this.refiner, this.hands);
      while (!steps.next().done) await new Promise((next) => setTimeout(next));
      for (const { uniforms } of room.materials) {
        (uniforms['uReflAt']!.value as Vector3[])[0]!.set(0, 0, 0);
        uniforms['uBoxMin']!.value.setScalar(-FAR);
        uniforms['uBoxMax']!.value.setScalar(FAR);
      }
      const [x0, y0, z0, x1, y1, z1] = room.head.box;
      const vessel: Vessel = {
        room,
        middle: new Vector3((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2),
        reach: Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2,
        copies: [room.group],
      };
      this.vessels.set(model, vessel);
      this.place();
      return vessel;
    } catch (error) {
      console.warn(error);
      this.loading.delete(model);
      return null;
    }
  }

  private place(): void {
    for (const { group } of this.shown) this.scene.remove(group);
    this.shown = [];
    const used = new Map<Vessel, number>();
    for (const placed of this.wanted) {
      const vessel = this.vessels.get(placed.model);
      if (!vessel) continue;
      const n = used.get(vessel) ?? 0;
      used.set(vessel, n + 1);
      const ship = { placed, vessel, group: (vessel.copies[n] ??= copyOf(vessel.room.group)) };
      this.lay(ship);
      this.scene.add(ship.group);
      for (const { uniforms } of vessel.room.materials)
        (uniforms['uLamps']!.value as Vector2).set(placed.burn ?? 0, placed.lamps ?? 1);
      this.shown.push(ship);
    }
  }

  /** Puts a ship where it is now, the way it lies now. */
  private lay({ placed, vessel, group }: Shown): void {
    const {
      at = NONE,
      drift = NONE,
      spin = NONE,
      yaw = 0,
      pitch = 0,
      roll = 0,
      scale = 1,
    } = placed;
    const { time } = this;
    group.rotation.set(
      (roll + spin[2] * time) * TURN,
      -(yaw + spin[0] * time) * TURN,
      -(pitch + spin[1] * time) * TURN,
      'YZX',
    );
    group.scale.setScalar(scale);
    // Its middle is where it is put, whichever way it lies.
    const middle = vessel.middle.clone().multiplyScalar(scale).applyEuler(group.rotation);
    const [x, y, z] = at.map((from, i) => from + drift[i]! * time) as [number, number, number];
    group.position.set(x, y, z).divideScalar(METRES).sub(middle);
    group.updateMatrixWorld(true);
    for (const child of group.children) child.updateMatrixWorld(true);
  }
}

const NONE: Triple = [0, 0, 0];
const moves = ({ drift, spin }: Placed): boolean => drift !== undefined || spin !== undefined;
const reachOf = ({ vessel, placed }: Shown): number => vessel.reach * (placed.scale ?? 1);

/** Another one of the same: the shapes and the light on them are shared. */
function copyOf(group: Group): Group {
  const copy = new Group();
  for (const child of group.children) {
    if (!(child instanceof Mesh)) continue;
    const mesh = new Mesh(child.geometry, child.material);
    mesh.renderOrder = child.renderOrder;
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(child.matrix);
    copy.add(mesh);
  }
  return copy;
}

const AIM = new Vector3();
const TURNED = new Matrix4();

/** Whether the way from `a` to just before `b` goes through a box (its low corner, then its high one). */
function crosses(
  box: readonly [number, number, number, number, number, number],
  a: Triple,
  b: Triple,
): boolean {
  let from = 0;
  let to = 0.995;
  for (let i = 0; i < 3; i++) {
    const way = b[i]! - a[i]!;
    const near = (box[i]! - a[i]!) / (way || 1e-9);
    const far = (box[i + 3]! - a[i]!) / (way || 1e-9);
    from = Math.max(from, Math.min(near, far));
    to = Math.min(to, Math.max(near, far));
  }
  return from < to;
}
