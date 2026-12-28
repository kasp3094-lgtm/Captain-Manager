/**
 * The opening film (content/film.yaml) as it plays in the game: every shot of it comes up, it ends in the
 * captain's quarters by itself, and the title screen shows it again.
 */
import { expect, test, type Page } from '@playwright/test';
import { openGame } from '../support';

const film = (page: Page) => page.evaluate(() => window.__captain!.film());
const mode = (page: Page) => page.evaluate(() => window.__captain!.mode());

test('every shot of the film comes up, with what is written over it', async ({ page }) => {
  const { errors } = await openGame(page, 'debug&film&background=reach-born');
  const shots = await page.evaluate(() => window.__captain!.shots());
  expect(shots.length).toBeGreaterThan(10);
  const said: string[] = [];
  for (const [id, seconds] of shots) {
    // A line of every shot is there half way through it, or just before.
    for (const share of [0.3, 0.55]) {
      expect(
        await page.evaluate(([id, t]) => window.__captain!.toShot(id, t, true), [
          id,
          seconds * share,
        ] as const),
      ).toBe(true);
      await expect.poll(async () => (await film(page))?.shot, { message: id }).toBe(id);
      const now = await film(page);
      expect(now, id).toMatchObject({ waiting: false });
      if (now?.line) said.push(now.line);
    }
  }
  const all = said.join(' ');
  expect(all).toContain('The Marrow Reach');
  expect(all).toContain('A hundred people.');
  // The names are filled in, and the line of the captain's own past is among them.
  expect(all).toMatch(/This is one of those ships\. \S+ \S+\./);
  expect(all).not.toMatch(/[{}]/);
  // Who has the film read to them gets the chart and the orders, too.
  await page.evaluate(() => window.__captain!.toShot('orders', 5, true));
  await expect(page.getByTestId('film').getByRole('img')).toHaveAttribute(
    'aria-label',
    /To: Commander .+ Patrol the Marrow Reach\./,
  );
  expect(errors).toEqual([]);
});

test('the film ends by itself, and the captain is in their quarters', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&film=alone');
  expect(await film(page)).toMatchObject({ shot: 'alone' });
  await expect(page.locator('.minimap')).toHaveCount(0);
  await expect.poll(() => mode(page), { timeout: 90_000 }).toBe('playing');
  await expect(page.locator('.minimap')).toContainText("Captain's quarters");
  expect(await page.evaluate(() => window.__captain!.time())).toMatch(/^07:5/);
  // Everybody is back at what they do in the morning, and doors open for the captain again.
  expect(await film(page)).toBeNull();
  expect(errors).toEqual([]);
});

test('the title screen shows the film again, for the captain of the last save', async ({
  page,
}) => {
  const first = await openGame(page, 'debug');
  // Nobody has been in command yet: there is nothing to see again.
  await expect(page.getByRole('button', { name: 'New game' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Opening film' })).toHaveCount(0);

  // Pausing saves.
  const second = await openGame(page, 'autostart');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Resume' })).toBeVisible();

  const third = await openGame(page, 'debug');
  await page.getByRole('button', { name: 'Opening film' }).click();
  await expect(page.getByTestId('film')).toBeVisible();
  await expect.poll(async () => (await film(page))?.shot).toBe('republic');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: /Continue/ })).toBeVisible();
  expect(await mode(page)).toBe('title');

  // Nothing has happened to the game that was saved.
  await page.getByRole('button', { name: /Continue/ }).click();
  await expect(page.locator('.minimap')).toContainText("Captain's quarters");
  expect([...first.errors, ...second.errors, ...third.errors]).toEqual([]);
});
