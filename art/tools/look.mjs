// Takes pictures of rooms with the game's own renderer, for judging the art.
//   node art/tools/look.mjs out.png "rooms=slice&at=21,8.5,1.65&yaw=90" [out2.png "…"]…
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
const shoot = async (out, query) => {
  const page = await browser.newPage({ viewport: { width: size[0], height: size[1] } });
  page.on('console', (m) => (m.type() === 'error' || process.env.VERBOSE) && console.log(m.type(), m.text().slice(0, 1500)));
  page.on('pageerror', (e) => console.log('pageerror', e.message));
  await page.goto(`http://localhost:${process.env.PORT ?? 5199}/next.html?${query}`);
  await page.waitForSelector('body[data-ready]', { timeout: 120000 });
  await page.screenshot({ path: out });
  await page.close();
};
for (let i = 0; i < args.length; i += 2) await shoot(args[i], args[i + 1]);
await browser.close();
