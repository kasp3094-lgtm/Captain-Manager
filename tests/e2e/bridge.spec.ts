/** The bridge: a closer look at its displays. */
import { expect, test } from '@playwright/test';
import { openGame } from '../support';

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
