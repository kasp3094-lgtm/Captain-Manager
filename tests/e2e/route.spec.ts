/**
 * The walk round the ship: from the captain's quarters to the bridge, down the forward stairs to
 * main engineering, and back up by lift. The captain walks every step with the keyboard, and the
 * doors open for them (tests/support.ts, walkTo).
 */
import { expect, test, type Page } from '@playwright/test';
import { openGame, pose, walkTo } from '../support';

async function expectRoom(page: Page, name: string): Promise<void> {
  await expect(page.locator('.minimap-room')).toHaveText(name);
}

test('quarters → bridge → down the stairs to engineering → back up by lift', async ({ page }) => {
  test.setTimeout(8 * 60_000);
  // Early in the morning: later the first mission would start on the bridge.
  const { errors } = await openGame(page, 'autostart&seed=1&time=0500');
  await expectRoom(page, "Captain's quarters");

  // Out of the quarters, forward along the passageway to the bridge.
  await walkTo(page, 'bridge');
  await expectRoom(page, 'Bridge');

  // Down the forward stairs, three decks, and aft into main engineering.
  await walkTo(page, 'ladder-fwd-deck4', 120_000);
  await expect(page.locator('.minimap-deck')).toHaveText('Deck 4 · Engineering');
  expect((await pose(page)).z).toBeCloseTo(0, 1);
  await walkTo(page, 'main-engineering');
  await expectRoom(page, 'Main engineering');

  // To the lift. It comes when the captain stands before it, and its doors open.
  await walkTo(page, 'passage-4');
  await page.evaluate(() => window.__captain!.place(4, 47.1, 8.6, 180));
  await expect
    .poll(() => page.evaluate(() => window.__captain!.lift()), { timeout: 90_000 })
    .toMatchObject({ deck: 4, moving: false });
  await expect.poll(() => page.evaluate(() => window.__captain!.door('passage-4', 'lift'))).toBe(1);
  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await pose(page)).y, { timeout: 20_000 }).toBeGreaterThan(11);
  await page.keyboard.up('KeyW');
  await expectRoom(page, 'Lift');

  // Up to deck 1 at the press of a key.
  const panel = page.getByRole('region', { name: 'Lift' });
  await expect(panel.getByRole('button')).toHaveCount(4);
  await page.keyboard.press('Digit1');
  await expect(panel).toContainText('On the way');
  await expect
    .poll(() => page.evaluate(() => window.__captain!.lift()), { timeout: 90_000 })
    .toMatchObject({ deck: 1, moving: false });
  expect((await pose(page)).z).toBeCloseTo(10.5, 1);

  // Out of the lift and home.
  await page.evaluate(() => window.__captain!.face(47.1, 8));
  await expect.poll(() => page.evaluate(() => window.__captain!.door('passage-1', 'lift'))).toBe(1);
  await page.keyboard.down('KeyW');
  await expect.poll(async () => (await pose(page)).y, { timeout: 20_000 }).toBeLessThan(9);
  await page.keyboard.up('KeyW');
  await walkTo(page, 'captains-quarters');
  await expectRoom(page, "Captain's quarters");
  expect(errors).toEqual([]);
});
