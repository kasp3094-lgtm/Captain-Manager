/**
 * Loads what the renderer shares between rooms: the surface textures, the prop library and a
 * tile of noise for wear and grime.
 */
import {
  ClampToEdgeWrapping,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  NoColorSpace,
  RepeatWrapping,
  RGBAFormat,
  SRGBColorSpace,
  Texture,
  UnsignedByteType,
  type CompressedArrayTexture,
  type WebGLRenderer,
} from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import type { CrewTextures } from './crew/material';
import { asset, fetchJson, patiently } from './files';
import { Pack, type MeshRef } from './pack';
import type { ShipTextures, SurfaceInfo } from './shipMaterial';

export type PassName = 'solid' | 'glass' | 'screen' | 'decal' | 'grating';

export interface PropInfo {
  readonly scale: number;
  readonly tile: readonly [number, number];
  readonly parts: Partial<Record<PassName, MeshRef>>;
}

/** One decoder for all compressed textures, let go of when nobody is loading any more. */
let decoder: KTX2Loader | null = null;
let users = 0;

async function decoding<T>(
  renderer: WebGLRenderer,
  load: (loader: KTX2Loader) => Promise<T>,
): Promise<T> {
  decoder ??= new KTX2Loader().setWorkerLimit(3).detectSupport(renderer);
  users++;
  try {
    return await load(decoder);
  } finally {
    if (--users === 0) {
      decoder?.dispose();
      decoder = null;
    }
  }
}

export async function loadTextures(renderer: WebGLRenderer, base: string): Promise<ShipTextures> {
  const anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const load = (loader: KTX2Loader, name: string) =>
    patiently(() => loader.loadAsync(asset(base, name)));
  const [colour, surface, pictures, screens, list] = await decoding(renderer, (loader) =>
    Promise.all([
      load(loader, 'ship/surfaces_c.ktx2'),
      load(loader, 'ship/surfaces_s.ktx2'),
      load(loader, 'ship/pictures.ktx2'),
      load(loader, 'ship/screens.ktx2'),
      patiently(() => fetchJson<SurfaceInfo[]>(asset(base, 'ship/materials.json'))),
    ]),
  );
  for (const map of [colour, surface]) {
    map.wrapS = map.wrapT = RepeatWrapping;
    map.minFilter = LinearMipmapLinearFilter;
    map.magFilter = LinearFilter;
    map.anisotropy = anisotropy;
    map.needsUpdate = true;
  }
  colour.colorSpace = SRGBColorSpace;
  surface.colorSpace = NoColorSpace;
  pictures.colorSpace = SRGBColorSpace;
  pictures.minFilter = LinearMipmapLinearFilter;
  pictures.anisotropy = anisotropy;
  screens.colorSpace = NoColorSpace;
  screens.minFilter = LinearMipmapLinearFilter;
  screens.anisotropy = 4;
  return {
    colour: colour as CompressedArrayTexture,
    surface: surface as CompressedArrayTexture,
    pictures: pictures as CompressedArrayTexture,
    screens,
    noise: noiseTile(),
    list,
  };
}

/** The sheets that colour people (art/people/build.py). */
export async function loadCrewTextures(
  renderer: WebGLRenderer,
  base: string,
): Promise<CrewTextures> {
  const [wearN, wearM, skin, skinN, strands] = await decoding(renderer, (loader) =>
    Promise.all(
      ['wear_n', 'wear_m', 'skin', 'skin_n', 'hair'].map((name) =>
        patiently(() => loader.loadAsync(asset(base, `crew/${name}.ktx2`))),
      ),
    ),
  );
  for (const map of [wearN, wearM, skin, skinN, strands]) {
    map!.colorSpace = NoColorSpace;
    map!.minFilter = LinearMipmapLinearFilter;
    map!.magFilter = LinearFilter;
    map!.anisotropy = 4;
    map!.needsUpdate = true;
  }
  return {
    wearN: wearN as CompressedArrayTexture,
    wearM: wearM as CompressedArrayTexture,
    skin: skin as CompressedArrayTexture,
    skinN: skinN!,
    strands: strands!,
  };
}

export type PropLibrary = Pack<{ props: Record<string, PropInfo> }>;

export function loadProps(base: string, name = 'props'): Promise<PropLibrary> {
  return patiently(() => Pack.load(asset(base, `ship/${name}.bin`)));
}

/** A picture whose numbers matter exactly: no colour conversion, no mipmaps. */
export async function loadData(url: string): Promise<Texture> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const bitmap = await createImageBitmap(await response.blob(), {
    premultiplyAlpha: 'none',
    colorSpaceConversion: 'none',
  });
  const map = new Texture(bitmap as unknown as HTMLImageElement);
  map.flipY = false;
  map.premultiplyAlpha = false;
  map.colorSpace = NoColorSpace;
  map.generateMipmaps = false;
  map.minFilter = map.magFilter = LinearFilter;
  map.wrapS = map.wrapT = ClampToEdgeWrapping;
  map.needsUpdate = true;
  return map;
}

/** Seamless cloudy noise, four different ones in the four channels. */
export function noiseTile(size = 256): Texture {
  const data = new Uint8Array(size * size * 4);
  let seed = 20261223;
  const next = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) | 0;
    return (seed >>> 8) / 16777216;
  };
  const smooth = (t: number) => t * t * (3 - 2 * t);
  for (let channel = 0; channel < 4; channel++) {
    const sum = new Float32Array(size * size);
    let weight = 1;
    for (let cells = channel === 2 ? 4 : 8; cells <= size / 2; cells *= 2) {
      const grid = Float32Array.from({ length: cells * cells }, next);
      const step = size / cells;
      for (let y = 0; y < size; y++) {
        const j = Math.floor(y / step);
        const v = smooth(y / step - j);
        for (let x = 0; x < size; x++) {
          const i = Math.floor(x / step);
          const u = smooth(x / step - i);
          const i2 = (i + 1) % cells;
          const j2 = ((j + 1) % cells) * cells;
          const a = grid[j * cells + i]! * (1 - u) + grid[j * cells + i2]! * u;
          const b = grid[j2 + i]! * (1 - u) + grid[j2 + i2]! * u;
          sum[y * size + x]! += (a * (1 - v) + b * v) * weight;
        }
      }
      weight *= 0.62;
    }
    let low = Infinity;
    let high = -Infinity;
    for (const value of sum) {
      low = Math.min(low, value);
      high = Math.max(high, value);
    }
    for (let k = 0; k < sum.length; k++)
      data[k * 4 + channel] = ((sum[k]! - low) / (high - low)) * 255;
  }
  const map = new DataTexture(data, size, size, RGBAFormat, UnsignedByteType);
  map.wrapS = map.wrapT = RepeatWrapping;
  map.minFilter = LinearMipmapLinearFilter;
  map.magFilter = LinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}
