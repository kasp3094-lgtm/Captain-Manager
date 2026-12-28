/**
 * One person on screen: their two meshes, the pose they are in, the light around them, their
 * eyes and expression. Where they are and what they do is decided elsewhere; this only shows it.
 */
import {
  Group,
  Mesh,
  type BufferGeometry,
  type Texture,
  type Vector2,
  Vector3,
  type Vector4,
} from 'three';
import { type Air, kindToSkin, levelOff } from '../air';
import { assemble, carry, compose, type Body, type Colour, type Made } from './compose';
import { lidsFor, ringOf } from './eyes';
import type { CrewMaterial, CrewMaterials } from './material';
import type { CrewParts } from './parts';
import type { Portrait } from './recipe';
import { BONE, Bones, Pose, type Stance } from './skeleton';

const { neck: NECK, head: HEAD } = BONE;
const AIR24 = new Float32Array(24);

/** What a person needs to know about the room they are in. */
export interface Surroundings {
  readonly air: Air;
  /** The room material's uniforms for reflections. */
  readonly mirror: Readonly<Record<string, { value: unknown }>>;
  /** Height of the floor the probes are measured from. */
  readonly deck: number;
  /** How far the eye opens in there. */
  readonly open: number;
}

/** From the edge of the table to the middle of a tray: a hand's breadth of table shows. */
const TRAY = 0.17;

export class Person {
  readonly group = new Group();
  readonly pose: Pose;
  readonly bones: Bones;
  readonly stance: Stance = { x: 0, y: 0, z: 0, facing: 0, scale: 1 };
  readonly body: Body;
  private readonly material: CrewMaterial;
  private readonly solid: Mesh;
  private readonly hair: Mesh;
  private level = -1;
  /** How far up the eyes look, and where their coloured rings sit when they look straight ahead. */
  private up = 0;
  private readonly ring: number;
  private item: { readonly name: string; readonly mesh: Mesh } | null = null;
  /** The tray they eat from. */
  private tray: Mesh | null = null;

  constructor(
    /** Anything that is only theirs: habits are made from it. */
    readonly id: string,
    private readonly parts: CrewParts,
    materials: CrewMaterials,
    look: Portrait,
    /** Their body, if a worker has made it already. */
    made?: Made,
  ) {
    this.body = made ? assemble(parts, made) : compose(parts, look.recipe);
    this.material = materials.make();
    this.stance.scale = look.scale;
    const n = parts.head.bones.length;
    this.pose = new Pose(n);
    this.bones = new Bones(
      parts.head.bones.map((bone) => bone.parent),
      this.body.joints,
    );
    this.pose.hips.set(this.body.joints.subarray(3, 6));
    const u = this.material.uniforms;
    u.uBones.value = this.bones.rows;
    colour(u.uHair.value, look.hair);
    colour(u.uTrim.value, look.trim);
    colour(u.uSecond.value, look.second);
    colour(u.uIris.value, look.iris);
    const legs = new Vector3();
    colour(legs, look.recipe.tint.legs);
    u.uLegs.value.set(legs.x, legs.y, legs.z, this.body.belt);
    u.uFace.value.set(...look.face);
    // Where hair ends on a balding head goes up and down with their own head.
    const [scalp, bald, brows, lips] = look.head;
    const higher = this.body.joints[HEAD * 3 + 1]! - parts.head.joints[HEAD]![1];
    u.uHead.value.set(scalp, bald + higher, brows, lips);
    u.uCoat.value.set(look.coat[0], look.coat[1], 0, 0);
    const { eyes } = this.body;
    this.ring = eyes ? ringOf(parts.get('head'), eyes) : 0;
    this.solid = mesh(this.body.solid, this.material.solid);
    this.hair = mesh(this.body.hair, this.material.hair);
    this.group.add(this.solid, this.hair);
    this.detail(0);
  }

  /** Level of detail: 0 close up, 2 far away. */
  detail(level: number): void {
    if (level === this.level) return;
    this.level = level;
    this.body.solid.setDrawRange(...this.body.solidRanges[level]!);
    this.body.hair.setDrawRange(...this.body.hairRanges[level]!);
    this.hair.visible = this.body.hairRanges[level]![1] > 0;
  }

  /** Takes something in hand (or a blanket over them); null puts it away. */
  hold(name: string | null, tint?: Colour): void {
    if (name === (this.item?.name ?? null)) return;
    if (this.item) {
      this.group.remove(this.item.mesh);
      this.item.mesh.geometry.dispose();
      this.item = null;
    }
    // Whatever is under a blanket needn't be drawn, and can't stick out.
    this.material.uniforms.uCover.value = name?.startsWith('blanket')
      ? this.body.joints[NECK * 3 + 1]! - 0.11
      : 0;
    if (!name) return;
    const geometry = carry(this.parts, name, this.body.joints, tint);
    this.item = { name, mesh: mesh(geometry, this.material.solid) };
    this.group.add(this.item.mesh);
  }

  /**
   * Puts a tray on the table in front of them (`desk`: how far its edge is, and how high) with a dish
   * of this colour; null takes it away.
   */
  serve(desk: readonly [number, number] | null, dish?: Colour): void {
    if (this.tray) {
      this.group.remove(this.tray);
      this.tray.geometry.dispose();
      this.tray = null;
    }
    if (!desk) return;
    const { scale } = this.stance;
    const off = [0, desk[1] / scale, desk[0] / scale + TRAY] as const;
    const geometry = carry(this.parts, 'tray', this.body.joints, dish, off);
    this.tray = mesh(geometry, this.material.solid);
    this.group.add(this.tray);
  }

  get triangles(): number {
    return (this.body.solidRanges[this.level]![1] + this.body.hairRanges[this.level]![1]) / 3;
  }

  /** Moves the bones to where they stand. */
  place(): void {
    this.bones.place(this.stance);
  }

  /**
   * Shows an expression (how much of each look), and how far the mouth is open. The lids go where
   * these eyes need them.
   */
  show(look: Readonly<Record<string, number>>, mouth: number): void {
    const { face, eyes } = this.body;
    const u = this.material.uniforms;
    if (eyes) {
      const { 'blink-left': shut = 0, wide = 0 } = look;
      const lids = lidsFor(this.parts.get('head'), eyes, shut, wide, this.up);
      face.show({ ...look, 'blink-left': lids.blink, 'blink-right': lids.blink, wide: lids.wide });
      (u.uLids.value as Vector2).set(lids.top / eyes.ball, eyes.lower / eyes.ball);
    } else face.show(look);
    u.uMouth.value = Math.min(1, mouth * 1.6);
  }

  /**
   * Lights them as the air of the room is lit where they stand; `ease` moves only part of the way
   * there, so the light doesn't jump when they walk from one room into the next.
   */
  light(room: Surroundings, day: number, night: number, ease = 1): void {
    const u = this.material.uniforms;
    const { x, y, z } = this.stance;
    const height = y - room.deck;
    AIR24.fill(0);
    room.air.between(x, z, height + 0.4, day, night, AIR24, 0);
    room.air.between(x, z, height + 1.5, day, night, AIR24, 12);
    for (const start of [0, 12]) {
      kindToSkin(AIR24, start);
      levelOff(AIR24, room.open, start);
    }
    const air = u.uAir.value;
    for (let k = 0; k < 24; k++) air[k]! += (AIR24[k]! - air[k]!) * ease;
    u.uFloor.value.set(y, 1 / 1.1);
    const m = room.mirror;
    u.uRefl.value = m['uRefl']!.value as Texture;
    (u.uReflInfo.value as Vector4).copy(m['uReflInfo']!.value as Vector4);
    u.uReflTop.value = m['uReflTop']!.value as number;
    u.uReflCount.value = m['uReflCount']!.value as number;
    u.uReflAt.value = m['uReflAt']!.value as Vector3[];
    u.uBoxMin.value = m['uBoxMin']!.value as Vector3;
    u.uBoxMax.value = m['uBoxMax']!.value as Vector3;
  }

  /** The light around them: the numbers of uAir (material.ts). */
  get air(): Float32Array {
    return this.material.uniforms.uAir.value;
  }

  /** Where the eyes look, relative to the head: radians to their left, and up. */
  gaze(left: number, up: number): void {
    this.up = up;
    (this.material.uniforms.uGaze.value as Vector2).set(left, up + this.ring);
  }

  dispose(): void {
    this.hold(null);
    this.serve(null);
    this.body.dispose();
    this.material.solid.dispose();
    this.material.hair.dispose();
  }
}

function mesh(geometry: BufferGeometry, material: CrewMaterial['solid']): Mesh {
  const out = new Mesh(geometry, material);
  // The corners are placed by the bones, so three.js can't tell where they are.
  out.frustumCulled = false;
  out.matrixAutoUpdate = false;
  return out;
}

function colour(into: Vector3, [r, g, b]: Colour): void {
  into.set((r / 255) ** 2.2, (g / 255) ** 2.2, (b / 255) ** 2.2);
}
