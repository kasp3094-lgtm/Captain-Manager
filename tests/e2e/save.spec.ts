/**
 * Saving and loading in the browser: a save in the middle of the first mission survives a reload
 * and picks up where it left off (Continue on the title screen), and loading from the pause menu
 * puts the captain and ship's time back as they were saved.
 */
import { expect, test, type Page } from '@playwright/test';
import { choose, decide, goTo, openGame, pose, untilAsked } from '../support';

/** Everything the test hook says about the game's state. */
function state(page: Page) {
  return page.evaluate(() => {
    const captain = window.__captain!;
    return {
      command: captain.command(),
      event: captain.event(),
      done: captain.eventsDone(),
      pose: captain.pose(),
      time: captain.time(),
    };
  });
}

/** Minutes between two ship's times, "HH:MM". */
function minutesApart(a: string, b: string): number {
  const minutes = (time: string) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3));
  return Math.abs(minutes(a) - minutes(b));
}

const mode = (page: Page) => page.evaluate(() => window.__captain!.mode());
const slot = (page: Page, name: string) =>
  page.locator('.slot').filter({ has: page.getByText(name, { exact: true }) });

test('a save half way through the mission survives a reload, and the story goes on', async ({
  page,
}) => {
  test.setTimeout(5 * 60_000);
  const first = await openGame(page, 'autostart&seed=3&time=0800&event=stranded-trader&cam=chair');

  // The first scene, from the captain's chair, up to the walk to the hangar.
  await expect(page.getByTestId('event')).toContainText('The captain has the conn.');
  await decide(page);
  await choose(page, 'Best speed');
  await decide(page);
  await choose(page, 'marine escort');
  expect(await untilAsked(page)).toBe('choices');
  await choose(page, 'see them off');
  expect(await untilAsked(page)).toBe('over');
  await expect(page.getByTestId('objective')).toContainText('Go to the hangar');

  // Pause (ship's time stops) and save in slot 1.
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Resume' })).toBeVisible();
  const saved = await state(page);
  expect(saved.event).toMatchObject({ status: 'away', room: 'hangar' });
  await page.getByRole('button', { name: 'Save game' }).click();
  await slot(page, 'Slot 1').click();
  await expect(page.getByRole('status')).toHaveText('Saved in slot 1.');
  await expect(slot(page, 'Slot 1')).toContainText(`Day 1, ${saved.time} · Bridge, deck 1`);
  expect(first.errors).toEqual([]);

  // A new visit: the title screen offers to continue.
  const second = await openGame(page, 'debug&seed=3');
  const resume = page.getByRole('button', { name: /Continue/ });
  await expect(resume).toContainText('Bridge, deck 1');
  await resume.click();
  await expect.poll(() => mode(page)).toBe('playing');

  const loaded = await state(page);
  expect(loaded.command).toEqual(saved.command);
  expect(loaded.event).toEqual(saved.event);
  expect(loaded.done).toEqual([]);
  // The captain saved from their chair, and stands beside it now.
  expect(loaded.pose.deck).toBe(saved.pose.deck);
  expect(Math.hypot(loaded.pose.x - saved.pose.x, loaded.pose.y - saved.pose.y)).toBeLessThan(1.6);
  expect(await page.evaluate(() => window.__captain!.seated())).toBe(false);
  expect(minutesApart(loaded.time, saved.time)).toBeLessThanOrEqual(1);
  await expect(page.getByTestId('objective')).toContainText('Go to the hangar');

  // In the hangar the scene goes on from where it was.
  await goTo(page, 'hangar');
  await expect(page.getByTestId('event')).toContainText('Mayday from the Sable Wren');
  expect(await untilAsked(page)).toBe('choices');
  expect(second.errors).toEqual([]);
});

test('loading from the pause menu puts the captain and the clock back', async ({ page }) => {
  const { errors } = await openGame(page, 'autostart&seed=3&cam=crew-mess');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Resume' })).toBeVisible();
  const saved = await state(page);
  await page.getByRole('button', { name: 'Save game' }).click();
  // The autosave isn't offered for saving over.
  await expect(slot(page, 'Slot 2')).toBeVisible();
  await expect(slot(page, 'Autosave')).toHaveCount(0);
  await slot(page, 'Slot 2').click();
  await expect(page.getByRole('status')).toHaveText('Saved in slot 2.');
  await page.getByRole('button', { name: 'Back' }).click();
  await page.getByRole('button', { name: 'Resume' }).click();

  // Off somewhere else, then back to the save.
  await goTo(page, 'reactor');
  await expect(page.locator('.minimap')).toContainText('Reactor');
  await page.keyboard.press('Escape');
  await page.getByRole('button', { name: 'Load game' }).click();
  // Pausing just autosaved; an empty slot can't be loaded.
  await expect(slot(page, 'Autosave')).toContainText('Reactor');
  await expect(slot(page, 'Slot 3')).toBeDisabled();
  await slot(page, 'Slot 2').click();
  await expect.poll(() => mode(page)).toBe('playing');

  const here = await pose(page);
  expect(here.deck).toBe(saved.pose.deck);
  // People squeezing past may nudge the captain a little.
  expect(Math.hypot(here.x - saved.pose.x, here.y - saved.pose.y)).toBeLessThan(0.4);
  await expect(page.locator('.minimap')).toContainText('Crew mess');
  const now = await page.evaluate(() => window.__captain!.time());
  expect(minutesApart(now, saved.time)).toBeLessThanOrEqual(1);
  expect(errors).toEqual([]);
});
