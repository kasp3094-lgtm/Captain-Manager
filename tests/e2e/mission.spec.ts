/**
 * The first mission, played in the browser: the call to the bridge, the distress call, a
 * locked choice, the walk to the hangar to see the boarding party off, the verdict, and the
 * outcome card, with the command meters changed. (Screenshots of it: tests/shots.)
 */
import { expect, test } from '@playwright/test';
import { goTo, openGame, untilChoices, waitFrames } from '../support';

test('the stranded trader: called to the bridge, then down to the hangar', async ({ page }) => {
  test.setTimeout(4 * 60_000);
  const { errors } = await openGame(page, 'autostart&seed=3&time=0808');
  const before = await page.evaluate(() => window.__captain!.command());

  // At 08:10 the ship calls the captain to the bridge.
  await expect(page.locator('.ship-call')).toContainText('Captain to the bridge', {
    timeout: 60_000,
  });
  await expect(page.getByTestId('objective')).toContainText('Go to the bridge');

  // On the bridge the scene starts.
  await goTo(page, 'bridge');
  const scene = page.getByTestId('event');
  await expect(scene).toContainText('Mayday from the Sable Wren');
  await expect(scene).toContainText('Captain on the bridge!');
  expect(await untilChoices(page)).toHaveLength(4);

  // Best speed: the Wren answers, and engineering has doubts. One choice is locked.
  await page.keyboard.press('Digit1');
  await untilChoices(page);
  const locked = page.locator('.event-choices button:disabled');
  await expect(locked).toHaveCount(1);
  await expect(locked).toContainText(/Requires: Lt\. \w+ — Trusted/);

  // Bring the parts with a marine escort: the captain is wanted in the hangar.
  await page.keyboard.press('Digit2');
  await expect.poll(async () => (await untilChoices(page)).length).toBe(0);
  await expect(scene).toHaveCount(0);
  await expect(page.getByTestId('objective')).toContainText('Go to the hangar');
  await expect(page.getByTestId('objective')).toContainText('Deck 3');
  expect(await page.evaluate(() => window.__captain!.event())).toMatchObject({
    status: 'away',
    room: 'hangar',
  });

  // In the hangar it goes on: rules of engagement, the report, the verdict.
  await goTo(page, 'hangar');
  await expect(scene).toContainText('Mayday from the Sable Wren');
  await untilChoices(page);
  await page.keyboard.press('Digit1');
  // Seize the cargo and report it.
  const verdict = await untilChoices(page);
  const seize = verdict.findIndex((text) => text.includes('report it all'));
  expect(seize).toBeGreaterThanOrEqual(0);
  await page.keyboard.press(`Digit${seize + 1}`);
  await untilChoices(page);
  const outcome = page.getByTestId('event-outcome');
  await expect(outcome.locator('li', { hasText: 'High Command' })).toContainText('▲');

  await page.keyboard.press('Enter');
  await expect(scene).toHaveCount(0);
  await waitFrames(page, 2);
  expect(await page.evaluate(() => window.__captain!.mode())).toBe('playing');
  const after = await page.evaluate(() => window.__captain!.command());
  expect(after.highCommand).toBeGreaterThan(before.highCommand);
  expect(after.flags).toContain('wren_seized');
  expect(await page.evaluate(() => window.__captain!.eventsDone())).toEqual(['stranded-trader']);
  expect(errors).toEqual([]);
});

test('?event= calls the mission at once, and the crew it needs head for the bridge', async ({
  page,
}) => {
  // Time runs six times faster: software rendering is slow, and the game slows down with it.
  const { errors } = await openGame(
    page,
    'autostart&seed=3&timescale=6&event=stranded-trader&cam=crew-mess',
  );
  await expect(page.getByTestId('objective')).toContainText('Go to the bridge');
  // The tactical officer walks up from wherever they were.
  const where = () =>
    page.evaluate(() => window.__captain!.crew().find((person) => person.id === 'sethi')?.space);
  await expect.poll(where, { timeout: 90_000 }).toBe('bridge');
  expect(errors).toEqual([]);
});
