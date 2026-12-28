// Takes pictures of rooms with the game's own renderer, for judging the art.
//   node art/tools/look.mjs out.png "rooms=slice&at=21,8.5,1.65&yaw=90" [out2.png "…"]…
//   node art/tools/look.mjs out.png "ships=patrol&yaw=40&pitch=18&far=190"     (from outside)
//   node art/tools/look.mjs out.png "displays=all&time=490"     (what the bridge's displays show)
// Needs the dev server: npx vite --port 5199
import { existsSync } from 'node:fs';
import { chromium } from '@playwright/test';

const args = process.argv.slice(2);
const size = (process.env.SIZE ?? '1280x720').split('x').map(Number);
const local = '/opt/pw-browsers/chromium';
const browser = await chromium.launch({
  ...(existsSync(local) ? { executablePath: local } : {}),
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
// Views of the same rooms share one page, so the rooms load once.
const pages = new Map();
const shoot = async (out, query) => {
  const q = new URLSearchParams(query);
  const special = ['ships', 'displays'].find((name) => q.has(name));
  const key = special ?? `${q.get('rooms')}|${q.get('lib')}`;
  let page = pages.get(key);
  if (!page) {
    page = await browser.newPage({ viewport: { width: size[0], height: size[1] } });
    pages.set(key, page);
    page.on(
      'console',
      (m) =>
        ((m.type() === 'error' && !m.text().includes('404')) || process.env.VERBOSE) &&
        console.log(m.type(), m.text().slice(0, 1500)),
    );
    const failed = new Promise((_, reject) => page.on('pageerror', (e) => reject(e)));
    const html = { ships: 'space', displays: 'displays' }[special] ?? 'look';
    await page.goto(`http://localhost:${process.env.PORT ?? 5199}/art/tools/${html}.html?${query}`);
    // A page that fails to start says so at once, rather than after two minutes.
    await Promise.race([
      page.waitForSelector('body[data-ready]', { timeout: 60000 }),
      failed,
    ]).catch((error) => {
      console.log('error', error.message);
      process.exit(1);
    });
  } else await page.evaluate((s) => globalThis.show(s), query);
  await page.screenshot({ path: out });
};
for (let i = 0; i < args.length; i += 2) await shoot(args[i], args[i + 1]);
await browser.close();
