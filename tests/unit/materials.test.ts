/**
 * Unit tests for src/render/crew/material.ts: clothes, belts, boots and hats borrow the ship's
 * surfaces, whose bumps are stored stretched over the whole range of a colour. How deep they really
 * are is written beside them ('relief'), and whoever draws them has to turn them down to that.
 */
import { readFileSync } from 'node:fs';
import { CompressedArrayTexture, Vector2, type Vector4 } from 'three';
import { expect, test } from 'vitest';
import { CrewMaterials, type CrewTextures } from '../../src/render/crew/material';
import type { SurfaceInfo } from '../../src/render/shipMaterial';

const list = JSON.parse(
  readFileSync(new URL('../../public/assets/ship/materials.json', import.meta.url), 'utf8'),
) as (SurfaceInfo & { name: string })[];

test('cloth, leather, rubber and felt are as deep on people as on the ship', () => {
  const none = {} as CompressedArrayTexture;
  const maps = { wearN: none, wearM: none, skin: none, skinN: none, strands: none };
  const crew = new CrewMaterials(
    maps as unknown as CrewTextures,
    none,
    list,
    {
      uLamps: { value: new Vector2() },
      uGlint: { value: 1 },
      uTime: { value: 0 },
      uGrime: { value: 0 },
    },
    false,
  );
  const { solid } = crew.make();
  const pages = solid.uniforms.uDetail!.value as Vector4;
  const depths = solid.uniforms.uRelief!.value as Vector4;
  for (const [k, name] of ['cloth', 'leather', 'rubber', 'wool'].entries()) {
    const row = list.find((one) => one.name === name)!;
    expect(pages.getComponent(k), name).toBe(row.layer);
    expect(row.relief, name).toBeGreaterThan(0);
    expect(depths.getComponent(k), name).toBe(row.relief);
  }
  // Every bump read from one of these surfaces is turned down.
  const reads = solid.fragmentShader.split('\n').filter((line) => line.includes('uSurfS, vec3'));
  const turned = solid.fragmentShader.match(/\* (uRelief\.x|page\.y)/g);
  expect(reads).toHaveLength(2);
  expect(turned).toHaveLength(2);
});
