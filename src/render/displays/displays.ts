/**
 * The big displays on the bridge (content/ship/displays.yaml): the pictures on them, drawn while the game
 * runs. Only while somebody can see them, one of them in a frame at most, each as often as it needs.
 */
import {
  CanvasTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  NoColorSpace,
  type WebGLRenderer,
} from 'three';
import { DISPLAYS, type DisplayId } from '../../content/displays';
import type { Outside } from '../outside';
import type { ShipMaterials } from '../shipMaterial';
import { INK, loadLetters, Pen } from './pen';
import { array, contact, course, plot, ship, type Draw } from './pictures';
import type { Readings } from './readings';
import { View } from './view';

/** The size each is drawn in (in the shape of its display: art/props/displays.py), and how often: every so
 * many seconds. */
export const SHEETS: Readonly<
  Record<DisplayId, { readonly size: readonly [number, number]; readonly every: number }>
> = {
  view: { size: [1240, 472], every: 0.1 },
  plot: { size: [960, 644], every: 0.5 },
  contact: { size: [960, 644], every: 0.4 },
  array: { size: [1056, 560], every: 0.25 },
  course: { size: [1056, 560], every: 6 },
  ship: { size: [1056, 560], every: 6 },
};
const DRAWN: Readonly<Partial<Record<DisplayId, Draw>>> = { plot, contact, array, course, ship };
/** Where frames take long, they are drawn less often: at most in every so many frames. */
const PATIENCE = 9;

export interface DisplayQuality {
  /** Of the sizes above. */
  readonly scale: number;
  /** Anti-aliasing samples of the view outside. */
  readonly samples: number;
}

interface Sheet {
  readonly id: DisplayId;
  readonly pen: Pen;
  readonly texture: CanvasTexture;
}

export class Displays {
  /** Tells what they are to show; until somebody does, they stay dark. */
  tell: (() => Readings) | null = null;

  private sheets: Sheet[] = [];
  private view: View | null = null;
  private readonly drawn = new Map<DisplayId, number>();
  private time = 0;
  private slow = 1 / 60;
  private quality: DisplayQuality;

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly outside: () => Outside,
    private readonly shared: ShipMaterials['shared'],
    quality: DisplayQuality,
  ) {
    this.quality = quality;
    // The letters come late the first time; until then the browser's own do.
    void loadLetters().then(() => this.drawn.clear());
  }

  /** Another quality of picture, chosen while the game runs. */
  change(quality: DisplayQuality): void {
    this.dispose();
    this.quality = quality;
  }

  /** Once a frame while one of them is in sight; `all`: every one, before the picture opens. */
  update(dt: number, all = false): void {
    if (!this.tell) return;
    this.time += dt;
    this.slow += (dt - this.slow) * 0.08;
    if (this.sheets.length === 0) this.make();
    const late = DISPLAYS.map((id) => {
      const every = Math.max(SHEETS[id].every, this.slow * PATIENCE);
      return { id, late: (this.time - (this.drawn.get(id) ?? -Infinity)) / every };
    })
      .filter((one) => (all ? one.late > 3 : one.late >= 1))
      .sort((a, b) => b.late - a.late);
    if (late.length === 0) return;
    const now = this.tell();
    for (const { id } of all ? late : late.slice(0, 1)) this.draw(id, now);
  }

  /** Draws them all as they stand, for pictures of them. */
  refresh(): void {
    this.drawn.clear();
    this.update(0, true);
  }

  /** The canvas a display is drawn on; the view outside has none. */
  canvas(id: DisplayId): HTMLCanvasElement | null {
    return this.sheets.find((one) => one.id === id)?.pen.to.canvas ?? null;
  }

  dispose(): void {
    for (const { texture } of this.sheets) texture.dispose();
    this.view?.dispose();
    this.view = null;
    this.sheets = [];
    this.drawn.clear();
  }

  private draw(id: DisplayId, now: Readings): void {
    this.drawn.set(id, this.time);
    if (id === 'view') {
      this.view!.draw(now, this.time);
      return;
    }
    const { pen, texture } = this.sheets.find((one) => one.id === id)!;
    pen.start(this.quality.scale, INK.back);
    DRAWN[id]!(pen, now, this.time, (model) => this.outside().outlineOf(model));
    texture.needsUpdate = true;
  }

  private make(): void {
    const { renderer, quality, shared } = this;
    const most = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    const { size } = SHEETS.view;
    this.view = new View(renderer, this.outside(), shared, size, quality.scale, quality.samples);
    for (const id of DISPLAYS) {
      if (id === 'view') {
        shared.uLive.value[0] = this.view.texture;
        continue;
      }
      const [w, h] = SHEETS[id].size;
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(w * quality.scale);
      canvas.height = Math.round(h * quality.scale);
      const texture = new CanvasTexture(canvas);
      texture.colorSpace = NoColorSpace;
      texture.minFilter = LinearMipmapLinearFilter;
      texture.magFilter = LinearFilter;
      texture.anisotropy = most;
      this.sheets.push({ id, pen: new Pen(canvas.getContext('2d')!, w, h), texture });
      shared.uLive.value[DISPLAYS.indexOf(id)] = texture;
    }
  }
}
