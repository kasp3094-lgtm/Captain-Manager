/** End-to-end tests of the running game in headless Chromium: start, walk, collide, pause, settings, picture. */
import { expect, test } from '@playwright/test';
import { openGame, pose } from '../support';

// Software rendering on CI machines can be slow, and the game slows down rather than skip
// frames, so movement tests wait for a distance instead of holding keys for a fixed time.
const MOVE_TIMEOUT = 60_000;

test('Take command hands over control in the captain’s quarters', async ({ page }) => {
  const { errors } = await openGame(page, 'debug');
  await expect(page.getByRole('heading', { name: 'Captain Manager' })).toBeVisible();
  await page.getByRole('button', { name: 'Take command' }).click();
  await expect(page.locator('.minimap')).toContainText("Captain's quarters");
  expect(await page.evaluate(() => window.__captain!.mode())).toBe('playing');
  expect(errors).toEqual([]);
});

test('W walks the captain the way they face, and bulkheads stop them', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart');
  // In the main passageway on deck 1, looking aft along it.
  await page.evaluate(() => window.__captain!.place(1, 36, 8.5, 90));
  const start = await pose(page);
  await page.keyboard.down('KeyW');
  await expect
    .poll(async () => (await pose(page)).x - start.x, { timeout: MOVE_TIMEOUT })
    .toBeGreaterThan(1);
  await page.keyboard.up('KeyW');
  expect(Math.abs((await pose(page)).y - start.y)).toBeLessThan(0.3);

  // Close to its aft end (the wall's face is at x = 63.86), still walking.
  await page.evaluate(() => window.__captain!.place(1, 62.4, 8.5, 90));
  await page.keyboard.down('KeyW');
  await expect
    .poll(async () => (await pose(page)).x, { timeout: MOVE_TIMEOUT })
    .toBeGreaterThan(63.2);
  await page.waitForTimeout(1000);
  await page.keyboard.up('KeyW');
  expect((await pose(page)).x).toBeLessThan(63.86 - 0.2);
  expect(errors).toEqual([]);
});

test('Esc pauses and Resume hands control back', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart');
  await page.keyboard.press('Escape');
  const resume = page.getByRole('button', { name: 'Resume' });
  await expect(resume).toBeVisible();
  await expect(page.locator('.hud')).toHaveCount(0);
  await resume.click();
  await expect(page.locator('.minimap')).toBeVisible();
  expect(errors).toEqual([]);
});

test('settings take effect at once and are kept', async ({ page }) => {
  const first = await openGame(page, 'debug');
  const size = () => page.evaluate(() => getComputedStyle(document.documentElement).fontSize);
  const before = parseFloat(await size());
  await page.getByRole('button', { name: 'Settings' }).click();
  await page.getByLabel('Size of text').fill('1.3');
  await page.getByRole('switch', { name: 'Show the small map' }).uncheck();
  expect(parseFloat(await size())).toBeGreaterThan(before * 1.2);

  const second = await openGame(page, 'autostart');
  expect(parseFloat(await size())).toBeGreaterThan(before * 1.2);
  await expect(page.locator('.clock')).toBeVisible();
  await expect(page.locator('.minimap')).toHaveCount(0);
  expect([...first.errors, ...second.errors]).toEqual([]);
});

test('the picture does not blink when the game draws fewer pixels', async ({ page }) => {
  await page.setViewportSize({ width: 640, height: 360 });
  // The game chooses how many pixels to draw. Without a graphics card it takes fewer within seconds.
  const { errors } = await openGame(page, 'autostart&cam=passage-1', 'quality=low');
  const seen = await page.evaluate(
    () =>
      new Promise<{ widths: number; dark: number }>((done) => {
        const canvas = document.querySelector('canvas')!;
        const small = Object.assign(document.createElement('canvas'), { width: 32, height: 18 });
        const pen = small.getContext('2d', { willReadFrequently: true })!;
        const widths = new Set<number>();
        let dark = 0;
        let left = 5;
        let frame = -1;
        const look = () => {
          const now = window.__captain!.frames();
          if (now !== frame) {
            frame = now;
            widths.add(canvas.width);
            pen.fillRect(0, 0, 32, 18);
            pen.drawImage(canvas, 0, 0, 32, 18);
            const { data } = pen.getImageData(0, 0, 32, 18);
            if (data.every((value, i) => i % 4 === 3 || value === 0)) dark++;
            if (widths.size > 1) left--;
          }
          if (left > 0) requestAnimationFrame(look);
          else done({ widths: widths.size, dark });
        };
        requestAnimationFrame(look);
      }),
  );
  expect(seen.widths).toBeGreaterThan(1);
  expect(seen.dark).toBe(0);
  expect(errors).toEqual([]);
});
