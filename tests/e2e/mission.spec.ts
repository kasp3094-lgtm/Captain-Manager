/**
 * The first mission, played in the browser: the call to the bridge, the captain's chair, hearing what
 * people think, the decision screen with its scope, a locked order, the walk to the hangar to see the
 * boarding party off and back, the verdict, and the outcome card, with the command meters changed.
 * (Screenshots of it: tests/shots.)
 */
import { expect, test } from '@playwright/test';
import { choose, decide, goTo, openGame, untilAsked, waitFrames } from '../support';

test('the stranded trader, led from the captain’s chair', async ({ page }) => {
  test.setTimeout(6 * 60_000);
  const { errors } = await openGame(page, 'autostart&seed=3&time=0808');
  const before = await page.evaluate(() => window.__captain!.command());
  const objective = page.getByTestId('objective');
  const scene = page.getByTestId('event');
  const council = page.getByTestId('council');
  const decision = page.getByTestId('decision');

  // At 08:10 the ship calls the captain to the bridge.
  await expect(page.locator('.ship-call')).toContainText('Captain to the bridge', {
    timeout: 60_000,
  });
  await expect(objective).toContainText('Go to the bridge');

  // There they wait until the captain sits down.
  await goTo(page, 'bridge');
  await expect(objective).toContainText('Take your chair');
  await page.evaluate(() => {
    const captain = window.__captain!;
    captain.place(1, 17.4, 7.7, 270);
    captain.face(16.1, 8.5);
  });
  await expect(page.getByTestId('prompt')).toContainText('Take your chair');
  await expect(scene).toHaveCount(0);
  await page.keyboard.press('KeyE');
  await expect(scene).toContainText('Mayday from the Sable Wren');
  await expect(scene).toContainText('The captain has the conn.');

  // Whether to answer: first hear what somebody thinks.
  expect(await untilAsked(page)).toBe('council');
  await expect(council).toContainText('Do we answer the call?');
  await expect(council.locator('.voices button')).toHaveCount(5);
  await page.keyboard.press('Digit1');
  await expect(scene).toContainText('Regulations say we help');
  // What was said so far can be read again, and put away.
  const said = scene.getByRole('button', { name: 'What was said' });
  await said.click();
  await expect(scene.locator('.history')).toContainText('The captain has the conn.');
  await scene.getByRole('button', { name: 'Back' }).click();
  await expect(said).toBeVisible();
  await expect(scene.locator('.history')).toHaveCount(0);
  await expect(scene).toContainText('Regulations say we help');
  await page.keyboard.press('Space');
  await expect(council.locator('.voices button[data-heard]')).toHaveCount(1);

  // Then decide, on a screen that shows what the sensors have and sums it up.
  await decide(page);
  await expect(decision).toContainText('Do we answer the call?');
  await expect(decision.locator('.brief li')).toHaveCount(4);
  await expect(decision.locator('.orders button')).toHaveCount(4);
  const scope = decision.getByRole('img');
  await expect(scope).toHaveAttribute('aria-label', /Sable Wren: .+ 11,000 km off our track/);
  // The scope is drawn, and its beam goes round.
  const picture = () => scope.evaluate((canvas: HTMLCanvasElement) => canvas.toDataURL());
  await expect.poll(async () => (await picture()).length).toBeGreaterThan(20_000);
  const first = await picture();
  await expect.poll(picture).not.toBe(first);
  // It keeps to the window when that changes.
  const size = page.viewportSize()!;
  await page.setViewportSize({ width: 1500, height: 640 });
  await page.setViewportSize({ width: 1100, height: 620 });
  await expect
    .poll(() => scope.evaluate((canvas) => canvas.getBoundingClientRect().height))
    .toBe(620);
  await page.setViewportSize(size);
  // Whoever has been heard is named with the order they are for.
  await expect(decision).toContainText('Heard 1 of 5');
  const quiet = decision.locator('.orders button', { hasText: 'Go in quiet' });
  await expect(quiet).toContainText('For: Lt. Cmdr. Okafor');
  // Esc goes back to the chair, not to the pause menu, to hear somebody else.
  await page.keyboard.press('Escape');
  await expect(council).toBeVisible({ timeout: 60_000 });
  await expect(decision).toHaveCount(0);
  // Somebody who goes there with Tab presses Enter for it.
  const second = council.locator('.voices button').nth(1);
  for (let i = 0; i < 12 && !(await second.evaluate((one) => one.matches(':focus'))); i++)
    await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  await expect(scene).toContainText('guns warm');
  await page.keyboard.press('Space');
  await expect(council.locator('.voices button[data-heard]')).toHaveCount(2);
  await decide(page);
  await expect(decision).toContainText('Heard 2 of 5');

  // Best speed: the Wren answers, and engineering has doubts. One order is locked.
  await choose(page, 'Best speed');
  await decide(page);
  const locked = decision.locator('.orders button:disabled');
  await expect(locked).toHaveCount(1);
  await expect(locked).toContainText(/Requires: Lt\. \w+ — Trusted/);

  // Bring the parts with a marine escort, and see them off: the captain is wanted in the hangar.
  await choose(page, 'marine escort');
  expect(await untilAsked(page)).toBe('choices');
  await choose(page, 'see them off');
  expect(await untilAsked(page)).toBe('over');
  await expect(objective).toContainText('Go to the hangar');
  await expect(objective).toContainText('Deck 3');
  expect(await page.evaluate(() => window.__captain!.event())).toMatchObject({
    status: 'away',
    room: 'hangar',
  });

  // In the hangar: rules of engagement. Then back to the chair.
  await goTo(page, 'hangar');
  await expect(scene).toContainText('Mayday from the Sable Wren');
  expect(await untilAsked(page)).toBe('choices');
  await choose(page, 'By the book');
  expect(await untilAsked(page)).toBe('over');
  await expect(objective).toContainText('Go to the bridge');

  // The report, and the verdict: seize the cargo and report it.
  await goTo(page, 'chair');
  await decide(page);
  await expect(decision).toContainText('What happens to the Sable Wren?');
  await choose(page, 'report it all');
  expect(await untilAsked(page)).toBe('outcome');
  const outcome = page.getByTestId('event-outcome');
  await expect(outcome.locator('li', { hasText: 'High Command' })).toContainText('▲');

  // Afterwards the captain still sits there, and gets up.
  await page.keyboard.press('Enter');
  await expect(scene).toHaveCount(0);
  await waitFrames(page, 2);
  expect(await page.evaluate(() => window.__captain!.mode())).toBe('playing');
  expect(await page.evaluate(() => window.__captain!.seated())).toBe(true);
  await page.keyboard.press('KeyW');
  expect(await page.evaluate(() => window.__captain!.seated())).toBe(false);

  const after = await page.evaluate(() => window.__captain!.command());
  expect(after.highCommand).toBeGreaterThan(before.highCommand);
  expect(after.flags).toContain('wren_seized');
  expect(await page.evaluate(() => window.__captain!.eventsDone())).toEqual(['stranded-trader']);
  expect(errors).toEqual([]);
});

test('?event= calls the mission at once, and the crew it needs come to the captain’s chair', async ({
  page,
}) => {
  // Time runs six times faster: software rendering is slow, and the game slows down with it.
  const { errors } = await openGame(
    page,
    'autostart&seed=3&timescale=6&event=stranded-trader&cam=crew-mess',
  );
  await expect(page.getByTestId('objective')).toContainText('Go to the bridge');
  // The tactical officer walks up from wherever they were, and stands before the chair.
  const near = () =>
    page.evaluate(() => {
      const { x, y, space } = window.__captain!.crew().find((person) => person.id === 'sethi')!;
      return space === 'bridge' && Math.hypot(x - 16.1, y - 8.5) < 4;
    });
  await expect.poll(near, { timeout: 90_000 }).toBe(true);
  expect(errors).toEqual([]);
});
