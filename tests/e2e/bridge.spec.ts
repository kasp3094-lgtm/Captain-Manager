/** The bridge: a closer look at its displays, and the captain's chair. */
import { expect, test } from '@playwright/test';
import { openGame, pose } from '../support';

test('E looks closer at a display, a number at another one, and Esc steps back', async ({
  page,
}) => {
  const { errors } = await openGame(page, 'autostart&seed=3&time=0600&timescale=0&cam=bridge');
  await page.evaluate(() => {
    const captain = window.__captain!;
    captain.place(1, 10.4, 5.2, 0);
    captain.face(8.7, 4.6);
  });
  await expect(page.getByTestId('prompt')).toContainText('Look closer');
  await page.keyboard.press('KeyE');
  const caption = page.getByTestId('display');
  await expect(caption).toContainText('What we know of them');
  await expect(page.locator('.minimap')).toHaveCount(0);

  await page.keyboard.press('Digit6');
  await expect(caption).toContainText('How she is');
  await page.keyboard.press('Escape');
  await expect(caption).toHaveCount(0);
  await expect(page.locator('.minimap')).toBeVisible();
  expect(await page.evaluate(() => window.__captain!.mode())).toBe('playing');
  expect(errors).toEqual([]);
});

test('from the captain’s chair the numbers show the displays, and E gets up', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&seed=3&time=0600&timescale=0&cam=chair');
  const seated = () => page.evaluate(() => window.__captain!.seated());
  expect(await seated()).toBe(true);
  await expect(page.locator('.hints')).toContainText('Get up');
  const from = await pose(page);

  await page.keyboard.press('Digit3');
  const caption = page.getByTestId('display');
  await expect(caption).toBeVisible();
  // Esc steps back from the display, into the chair.
  await page.keyboard.press('Escape');
  await expect(caption).toHaveCount(0);
  expect(await seated()).toBe(true);
  expect(await page.evaluate(() => window.__captain!.mode())).toBe('playing');

  await page.keyboard.press('KeyE');
  expect(await seated()).toBe(false);
  const beside = await pose(page);
  expect(Math.hypot(beside.x - from.x, beside.y - from.y)).toBeLessThan(1.6);
  // And down again.
  await page.evaluate(([x, y]) => window.__captain!.face(x, y), [from.x, from.y] as const);
  await expect(page.getByTestId('prompt')).toContainText('Take your chair');
  await page.keyboard.press('KeyE');
  expect(await seated()).toBe(true);
  expect(errors).toEqual([]);
});
