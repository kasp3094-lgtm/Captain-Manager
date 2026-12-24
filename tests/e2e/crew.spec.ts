/**
 * The crew aboard: everyone where their day says, the 1600 change of watch, dialog the captain
 * overhears, and talking to someone with E. Seeds are fixed so the crew's choices are the same
 * every run.
 */
import { expect, test } from '@playwright/test';
import { openGame, waitFrames } from '../support';

test('the crew is aboard, the watch at its posts', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&seed=3&time=1000&timescale=0&cam=bridge');
  const crew = await page.evaluate(() => window.__captain!.crew());
  expect(crew).toHaveLength(99);
  const bridge = crew.filter((person) => person.space === 'bridge' && person.settled);
  expect(bridge.length).toBeGreaterThanOrEqual(4);
  expect(bridge.every((person) => person.activity === 'duty')).toBe(true);
  expect(errors).toEqual([]);
});

test('the 1600 change of watch reshuffles the crew', async ({ page }) => {
  const { errors } = await openGame(
    page,
    'autostart&seed=3&time=1550&timescale=6&cam=ladder-aft-deck2',
  );
  await expect(page.getByTestId('ship-time')).toHaveText(/^1[56]:\d\d$/);
  const before = await page.evaluate(() =>
    Object.fromEntries(window.__captain!.crew().map((person) => [person.id, person.space])),
  );
  await expect
    .poll(() => page.evaluate(() => window.__captain!.time()), { timeout: 60_000 })
    .toMatch(/^16:(2|3|4|5)\d$/);
  const after = await page.evaluate(() => window.__captain!.crew());
  const moved = after.filter((person) => person.space !== before[person.id]);
  expect(moved.length).toBeGreaterThan(40);
  expect(errors).toEqual([]);
});

test('the captain overhears the crew talking', async ({ page }) => {
  const { errors } = await openGame(
    page,
    'autostart&seed=3&time=1210&cam=crew-mess&dialog=mess-coffee',
  );
  const speech = page.getByTestId('speech');
  await expect(speech).toContainText('Who made the coffee?', { timeout: 30_000 });
  await expect(speech).toContainText('Engineering', { timeout: 30_000 });
  expect(errors).toEqual([]);
});

test('E talks to whoever the captain looks at', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&seed=3&time=0600&timescale=0&cam=bridge');
  // Someone on watch who is on their feet; stand a step in front of them, looking at them.
  const target = await page.evaluate(() => {
    const captain = window.__captain!;
    const one = captain
      .crew()
      .find((person) => person.space === 'bridge' && person.settled && person.pose !== 'sit')!;
    const way = (one.yaw * Math.PI) / 180;
    captain.place(one.deck, one.x + Math.sin(way) * 1.4, one.y - Math.cos(way) * 1.4, one.yaw);
    return one;
  });
  await waitFrames(page, 3);
  await page.evaluate(({ x, y }) => window.__captain!.face(x, y, 8), target);
  await expect(page.getByTestId('prompt')).toContainText(`Talk to ${target.name}`);
  await page.keyboard.press('KeyE');
  await expect
    .poll(() => page.evaluate(() => window.__captain!.speech()?.name ?? null))
    .toBe(target.name);
  await expect(page.getByTestId('speech')).toBeVisible();
  expect(errors).toEqual([]);
});
