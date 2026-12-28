/** How good the picture is: from the best a strong graphics card manages to what any can do. */
import type { WebGLRenderer } from 'three';
import type { DisplayQuality } from '../render/displays/displays';
import type { ShipQuality } from '../render/ship';

export interface Quality extends ShipQuality {
  /** Anti-aliasing samples per pixel. */
  readonly samples: number;
  /** Contact shadows where things meet. */
  readonly shadows: boolean;
  /** Pixels drawn for each of the page's, at most. */
  readonly scale: number;
  /** How many people are drawn at once, and up to how far away (metres). */
  readonly people: number;
  readonly crowd: number;
  /** The big displays on the bridge. */
  readonly displays: DisplayQuality;
}

export type QualityName = 'high' | 'medium' | 'low';

export const QUALITY: Readonly<Record<QualityName, Quality>> = {
  high: {
    keep: 14,
    refine: true,
    soft: true,
    samples: 4,
    shadows: true,
    scale: 1.5,
    people: 36,
    crowd: 60,
    displays: { scale: 1.5, samples: 4 },
  },
  medium: {
    keep: 11,
    refine: true,
    soft: true,
    samples: 2,
    shadows: true,
    scale: 1,
    people: 26,
    crowd: 45,
    displays: { scale: 1, samples: 4 },
  },
  low: {
    keep: 8,
    refine: false,
    soft: false,
    samples: 0,
    shadows: false,
    scale: 0.75,
    people: 16,
    crowd: 32,
    displays: { scale: 0.7, samples: 0 },
  },
};

/** No graphics card at all: the browser draws with the processor, as in the automatic tests. */
export function isSoftware(renderer: WebGLRenderer): boolean {
  const gl = renderer.getContext();
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const name = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  return /swiftshader|llvmpipe|software|basic render/i.test(name);
}
