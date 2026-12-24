/** Unit tests for src/render/files.ts: addresses with a version, and patience with the network. */
import { expect, test, vi } from 'vitest';
import { asset, patiently } from '../../src/render/files';

test('the address of a file carries the version of the files', () => {
  expect(asset('./', 'ship/plan.json')).toMatch(/^\.\/assets\/ship\/plan\.json\?v=[0-9a-f]{8}$/);
});

test('a load that fails is tried again, and given up in the end', async () => {
  const shaky = vi.fn<() => Promise<string>>();
  shaky.mockRejectedValueOnce(new Error('lost')).mockResolvedValue('here');
  expect(await patiently(shaky, 1)).toBe('here');
  expect(shaky).toHaveBeenCalledTimes(2);

  const gone = vi.fn(() => Promise.reject(new Error('not there')));
  await expect(patiently(gone, 1)).rejects.toThrow('not there');
  expect(gone).toHaveBeenCalledTimes(4);
});
