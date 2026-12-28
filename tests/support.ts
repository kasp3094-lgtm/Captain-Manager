/** Shared helpers for the Playwright tests in tests/e2e and tests/shots. */
import { expect, type Page } from '@playwright/test';

/**
 * A small, plain picture for the tests: their machines draw it without a graphics card. The game
 * itself, its rooms, doors, people and interface are all there.
 */
const LIGHT = 'quality=low&scale=0.3';

/** Opens the game with URL parameters (`autostart&cam=bridge`) and waits until it's ready. */
export async function openGame(
  page: Page,
  query = '',
  picture = LIGHT,
): Promise<{ errors: string[] }> {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  await page.goto(`/?${[picture, query].filter(Boolean).join('&')}`);
  await expect(page.locator('body[data-ready="true"]')).toBeAttached({ timeout: 90_000 });
  return { errors };
}

/** Where the captain stands on the plan (metres) and looks (degrees). */
export function pose(page: Page) {
  return page.evaluate(() => window.__captain!.pose());
}

/** Puts the captain at a viewpoint and waits until everything around it is there. */
export async function goTo(page: Page, mark: string): Promise<void> {
  expect(await page.evaluate((name) => window.__captain!.goTo(name), mark), mark).toBe(true);
  await expect
    .poll(() => page.evaluate(() => window.__captain!.ready()), { timeout: 60_000 })
    .toBe(true);
}

/**
 * Walks the captain to a viewpoint on their own feet: W and Shift held down, through every door
 * and down every step. Only the looking is done here, as a player would with the mouse, along the
 * way the game itself finds.
 */
export async function walkTo(page: Page, mark: string, timeout = 60_000): Promise<void> {
  await page.keyboard.down('ShiftLeft');
  await page.keyboard.down('KeyW');
  const left = await page.evaluate(
    ([to, most]) =>
      new Promise<string>((done) => {
        const captain = window.__captain!;
        const points = captain.way(to);
        if (!points) return done(`no way to ${to}`);
        const end = performance.now() + most;
        let next = 1;
        const turn = () => {
          const here = captain.pose();
          const near = ([x, y, z]: readonly [number, number, number]) =>
            Math.hypot(x - here.x, y - here.y) < 0.4 && Math.abs(z - here.z) < 1;
          while (next < points.length && near(points[next]!)) next++;
          const goal = points[next];
          if (!goal) return done('');
          if (performance.now() > end)
            return done(
              `stuck at ${here.x.toFixed(1)}, ${here.y.toFixed(1)} on deck ${here.deck} on the way to ${to}`,
            );
          captain.face(goal[0], goal[1]);
          requestAnimationFrame(turn);
        };
        turn();
      }),
    [mark, timeout] as const,
  );
  await page.keyboard.up('KeyW');
  await page.keyboard.up('ShiftLeft');
  expect(left).toBe('');
}

/** Waits until the game has drawn `count` more frames. */
export async function waitFrames(page: Page, count: number): Promise<void> {
  const start = await page.evaluate(() => window.__captain!.frames());
  await expect
    .poll(() => page.evaluate(() => window.__captain!.frames()))
    .toBeGreaterThanOrEqual(start + count);
}

/**
 * In a scene: presses Space until the captain has something to say. `council`: a decision, with people
 * round the chair to hear first; `choices`: something small, in the middle of a conversation; `outcome`:
 * what came of it all; `over`: the captain is back on their feet.
 */
export async function untilAsked(page: Page): Promise<'council' | 'choices' | 'outcome' | 'over'> {
  for (let i = 0; i < 200; i++) {
    const now = await page.evaluate(() => {
      const there = (what: string) => document.querySelector(what) !== null;
      if (there('[data-testid="event-outcome"]')) return 'outcome';
      if (there('[data-testid="council"]')) return 'council';
      if (there('.event-choices')) return 'choices';
      return there('[data-testid="event"]') ? null : 'over';
    });
    if (now) return now;
    await page.keyboard.press('Space');
    await page.waitForTimeout(100);
  }
  throw new Error('The scene never got to a choice');
}

/**
 * In a scene, or just before one: to the next decision, with people round the chair to hear first. The
 * game is ready, or the captain in the chair, a few frames before the scene begins.
 */
export async function toCouncil(page: Page): Promise<void> {
  await expect(page.getByTestId('event')).toBeVisible({ timeout: 60_000 });
  expect(await untilAsked(page)).toBe('council');
}

/** From the chair on to the decision screen. */
export async function decide(page: Page): Promise<void> {
  await toCouncil(page);
  await page.keyboard.press('Space');
  await expect(page.getByTestId('decision')).toBeVisible({ timeout: 60_000 });
}

/** Gives the order, or makes the choice, that has these words in it, by its number. */
export async function choose(page: Page, words: string): Promise<void> {
  const choices = await page.locator('.event-choices button, .orders button').allTextContents();
  const n = choices.findIndex((text) => text.includes(words));
  expect(n, `"${words}" in ${choices.join(' | ')}`).toBeGreaterThanOrEqual(0);
  const screen = page.getByTestId('decision');
  const deciding = (await screen.count()) > 0;
  await page.keyboard.press(`Digit${n + 1}`);
  // Another decision may follow at once, but never without a word in between.
  if (deciding) await expect(screen).toHaveCount(0, { timeout: 60_000 });
}
