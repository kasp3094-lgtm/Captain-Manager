/** End-to-end tests of the small map and the captain's tablet: the ship map, the ship and the crew. */
import { expect, test, type Page } from '@playwright/test';
import { openGame } from '../support';

const tablet = (page: Page, name = 'Ship map') => page.getByRole('dialog', { name });

test('the small map shows the deck and the room', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&cam=junior-berthing-a');
  const minimap = page.locator('.minimap');
  await expect(minimap).toContainText('Junior berthing A');
  await expect(minimap).toContainText('Deck 2 · Habitation');
  await expect(minimap.locator('.map-player')).toHaveCount(1);
  expect(errors).toEqual([]);
});

test('M opens the ship map: decks, rooms and who is in them', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&seed=3&time=0600&cam=bridge');
  await page.keyboard.press('KeyM');
  await expect(tablet(page)).toBeVisible();
  expect(await page.evaluate(() => window.__captain!.mode())).toBe('pad');
  const decks = page.getByRole('tablist', { name: 'Decks' });
  await expect(decks.getByRole('tab', { name: /Deck 1/ })).toHaveAttribute('aria-selected', 'true');
  const info = page.locator('.map-room-info');
  await expect(info).toContainText('Bridge');
  await expect(info).toContainText('You are here');

  await decks.getByRole('tab', { name: /Deck 2/ }).click();
  await expect(tablet(page).locator('.map-label', { hasText: 'Crew mess' })).toBeVisible();
  // The first is the passageway, then the sickbay.
  await tablet(page).locator('.map-room').nth(1).hover();
  await expect(info).toContainText('Sickbay');

  await page.keyboard.press('KeyM');
  await expect(tablet(page)).toBeHidden();
  await expect(page.locator('.minimap')).toBeVisible();
  expect(errors).toEqual([]);
});

test('the tablet lists everyone aboard, and Esc puts it away', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&seed=3&time=1000');
  await page.keyboard.press('Tab');
  await page.getByRole('tab', { name: 'Crew' }).click();
  const crew = tablet(page, 'Crew');
  await expect(crew.locator('.crew-list button')).toHaveCount(99);
  // Typed key by key: the m in it must not put the tablet away.
  await crew.getByRole('searchbox').pressSequentially('tactical officer m');
  await expect(crew).toContainText('Nobody aboard');
  await crew.getByRole('searchbox').fill('tactical officer');
  await expect(crew.locator('.crew-list button')).toHaveCount(1);
  await crew.locator('.crew-list button').click();
  await expect(crew.locator('.crew-card h2')).toContainText('Sethi');

  await page.getByRole('tab', { name: 'How we stand' }).click();
  await expect(tablet(page, 'How we stand')).toContainText('Budget');
  await page.keyboard.press('Escape');
  await expect(page.locator('.pad')).toHaveCount(0);
  expect(await page.evaluate(() => window.__captain!.mode())).toBe('playing');
  expect(errors).toEqual([]);
});

test('the tablet shows the ship from outside, what she carries and the mission', async ({
  page,
}) => {
  const { errors } = await openGame(page, 'autostart&seed=3&event=stranded-trader');
  await page.keyboard.press('Tab');
  await page.getByRole('tab', { name: 'The ship' }).click();
  const pad = tablet(page, 'The ship');
  await expect(pad.locator('.ship-loading')).toHaveCount(0, { timeout: 60_000 });
  await expect(pad.getByRole('region', { name: 'Current mission' })).toContainText('wanted on');

  // A label on the picture for everything she carries, and one group at a time.
  const marks = pad.locator('.ship-marks button');
  await expect(marks).toHaveCount(await pad.locator('.ship-parts button').count());
  await pad.getByRole('button', { name: 'Weapons' }).click();
  await expect(marks).toHaveCount(4);

  const turret = pad.locator('.ship-parts button', { hasText: 'Upper turret' });
  await turret.click();
  await expect(turret).toHaveAttribute('aria-expanded', 'true');
  await expect(pad.locator('.ship-part-more')).toContainText('Point-defence control');
  await page.keyboard.press('Escape');
  await expect(page.locator('.pad')).toHaveCount(0);
  expect(errors).toEqual([]);
});
