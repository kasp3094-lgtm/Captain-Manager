/**
 * The game's own files (public/assets/): where they are, and patience with a shaky connection.
 */

declare const __ASSETS_VERSION__: string;

/**
 * The address of a file. It carries the version of the files (vite.config.ts), so that a browser
 * never mixes rooms it kept from before an update with ones from after it.
 */
export const asset = (base: string, path: string): string =>
  `${base}assets/${path}?v=${__ASSETS_VERSION__}`;

/** Tries again a few times, waiting a little longer each time, before giving up. */
export async function patiently<T>(load: () => Promise<T>, pause = 400): Promise<T> {
  for (let left = 3; ; left--, pause *= 3) {
    try {
      return await load();
    } catch (error) {
      if (left === 0) throw error;
      await new Promise((done) => setTimeout(done, pause));
    }
  }
}

export async function fetchJson<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return (await response.json()) as T;
}
