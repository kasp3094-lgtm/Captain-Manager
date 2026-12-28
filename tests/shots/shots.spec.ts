/**
 * Screenshots for review after visual changes: `npm run shots`, then look at artifacts/shots/.
 * The interface in a few states, the tablet, the crew at different times of day, the first
 * mission, saving, the captain's file, every shot of the opening film (artifacts/shots/film/), and
 * every room and shaft from its viewpoint (artifacts/shots/rooms/<deck>-<room>.png).
 * Viewpoints, seeds and times are fixed and the crew are frozen in place (`timescale=0`), so
 * images are comparable between runs. The game runs small, so that it moves along on a machine
 * without a graphics card, and is drawn in full for the picture.
 */
import { expect, test, type Page } from '@playwright/test';
import { choose, decide, goTo, openGame, untilAsked } from '../support';

const PICTURE = 'quality=high&scale=0.3';
/** Fixed seed, the crew frozen in place, no interface. */
const CREW = 'autostart&noui&seed=3&timescale=0';
/** By day, but before the first mission calls: whoever is on the bridge after that is in its scene. */
const EARLY = 'time=0745';
const QUARTERS = `autostart&seed=3&timescale=0&${EARLY}`;
const MISSION = 'autostart&seed=3&event=stranded-trader&cam=chair';

interface Shot {
  readonly name: string;
  readonly query: string;
  /** Extra steps after the game is ready, before the screenshot. */
  readonly then?: (page: Page) => Promise<void>;
}

async function snap(page: Page, name: string): Promise<void> {
  await page.evaluate(() => window.__captain?.sharp(true));
  await page.screenshot({ path: `artifacts/shots/${name}.png`, timeout: 60_000 });
  await page.evaluate(() => window.__captain?.sharp(false));
}

/** The crew's portraits are drawn one by one, as they come into view: waits for those that are. */
async function portraits(page: Page): Promise<void> {
  await page.waitForFunction(
    () =>
      [...document.querySelectorAll('.portrait')].every(
        (one) => one.querySelector('img') || one.getBoundingClientRect().top > innerHeight - 90,
      ),
    null,
    { timeout: 120_000 },
  );
}

const tab = (name: string) => async (page: Page) => {
  await page.keyboard.press('Tab');
  await page.getByRole('tab', { name, exact: true }).click();
  await portraits(page);
};

function mapOfDeck(deck: number) {
  return async (page: Page) => {
    await page.keyboard.press('KeyM');
    await page.getByRole('tab', { name: new RegExp(`Deck ${deck}`) }).click();
    await expect(page.getByRole('dialog', { name: 'Ship map' })).toBeVisible();
  };
}

const SHOTS: readonly Shot[] = [
  { name: '01-title', query: 'debug&seed=3' },
  {
    name: '02-settings',
    query: 'debug&seed=3',
    then: (page) => page.getByRole('button', { name: 'Settings' }).click(),
  },
  { name: '03-quarters', query: QUARTERS },
  { name: '04-lift', query: `${QUARTERS}&cam=lift-deck2` },
  { name: '05-stairs', query: `${QUARTERS}&cam=ladder-fwd-deck2` },
  { name: '06-map-deck-1', query: QUARTERS, then: mapOfDeck(1) },
  { name: '07-map-deck-2', query: QUARTERS, then: mapOfDeck(2) },
  { name: '08-map-deck-3', query: QUARTERS, then: mapOfDeck(3) },
  { name: '09-map-deck-4', query: QUARTERS, then: mapOfDeck(4) },
  { name: '10-crew-page', query: QUARTERS, then: tab('Crew') },
  { name: '11-status-page', query: QUARTERS, then: tab('How we stand') },
  {
    name: '11-ship-page',
    query: QUARTERS,
    then: async (page) => {
      await tab('The ship')(page);
      await expect(page.locator('.ship-loading')).toHaveCount(0, { timeout: 60_000 });
    },
  },
  // The crew through the day.
  { name: '12-mess-at-lunch', query: `${CREW}&time=1210&cam=crew-mess` },
  { name: '13-bridge-in-the-morning', query: `${CREW}&${EARLY}&cam=bridge` },
  { name: '14-berthing-at-night', query: `${CREW}&time=0300&cam=junior-berthing-a` },
  { name: '15-engineering', query: `${CREW}&time=1400&cam=main-engineering` },
  { name: '16-gym-in-the-evening', query: `${CREW}&time=1900&cam=gym` },
  {
    name: '17-speech',
    query: 'autostart&seed=3&time=1210&cam=crew-mess&dialog=mess-coffee',
    then: async (page) => {
      // Two people have to meet over a meal first; without a graphics card that takes a while.
      await expect(page.getByTestId('speech')).toContainText('coffee', { timeout: 120_000 });
    },
  },
  // The first mission: the call; from the captain's chair who has something to say about it, and one of
  // them; the decision screen, and one with an order locked.
  {
    name: '18-mission-call',
    query: 'autostart&seed=3&time=0809',
    then: async (page) => {
      await expect(page.locator('.ship-call')).toBeVisible({ timeout: 60_000 });
    },
  },
  {
    name: '19-mission-council',
    query: MISSION,
    then: async (page) => {
      await untilAsked(page);
      await page.waitForTimeout(1000);
    },
  },
  {
    name: '20-mission-advice',
    query: MISSION,
    then: async (page) => {
      await untilAsked(page);
      await page.keyboard.press('Digit1');
      await page.waitForTimeout(3000);
    },
  },
  {
    name: '21-mission-decision',
    query: MISSION,
    then: async (page) => {
      await untilAsked(page);
      await page.keyboard.press('Digit1');
      await decide(page);
      await page.waitForTimeout(2000);
    },
  },
  {
    name: '22-mission-locked',
    query: MISSION,
    then: async (page) => {
      await decide(page);
      await choose(page, 'Best speed');
      await decide(page);
      await expect(page.locator('.orders button:disabled')).toHaveCount(1);
      await page.waitForTimeout(2000);
    },
  },
  // Saving: the pause menu's slots after a save, and Continue on the title screen.
  {
    name: '23-pause-save',
    query: `${QUARTERS}&cam=bridge`,
    then: async (page) => {
      await page.keyboard.press('Escape');
      await page.getByRole('button', { name: 'Save game' }).click();
      await page.getByRole('button', { name: /Slot 1/ }).click();
      await expect(page.getByRole('status')).toHaveText('Saved in slot 1.');
    },
  },
  {
    name: '24-title-continue',
    query: `${QUARTERS}&cam=bridge`,
    then: async (page) => {
      // Pausing autosaves; the title screen then offers to continue.
      await page.keyboard.press('Escape');
      await expect(page.getByRole('button', { name: 'Resume' })).toBeVisible();
      await openGame(page, 'debug&seed=3', PICTURE);
      await expect(page.getByRole('button', { name: /Continue/ })).toBeVisible();
    },
  },
  {
    name: '25-captains-file',
    query: 'debug&seed=3',
    then: async (page) => {
      await page.getByRole('button', { name: 'New game' }).click();
      await expect(page.getByTestId('file')).toBeVisible();
      await page.keyboard.press('Digit3');
    },
  },
];

for (const shot of SHOTS) {
  test(shot.name, async ({ page }) => {
    test.setTimeout(4 * 60_000);
    await openGame(page, shot.query, PICTURE);
    await shot.then?.(page);
    await snap(page, shot.name);
  });
}

test('every shot of the opening film', async ({ page }) => {
  test.setTimeout(10 * 60_000);
  await openGame(page, 'debug&seed=3&film&background=gun-line', PICTURE);
  // The writing stands still, as the picture does.
  await page.addStyleTag({ content: '.film-line { animation-play-state: paused !important; }' });
  const shots = await page.evaluate(() => window.__captain!.shots());
  for (const [i, [id, seconds]] of shots.entries()) {
    // Not quite half way through, there is something to read in every one of them.
    await page.evaluate(([id, t]) => window.__captain!.toShot(id, t, true), [
      id,
      seconds * 0.43,
    ] as const);
    await expect.poll(() => page.evaluate(() => window.__captain!.film()?.shot)).toBe(id);
    const drawn = await page.evaluate(() => window.__captain!.frames());
    await page.waitForFunction((from) => window.__captain!.frames() > from + 3, drawn);
    await snap(page, `film/${String(i + 1).padStart(2, '0')}-${id}`);
  }
});

for (const deck of [1, 2, 3, 4]) {
  test(`every room on deck ${deck}`, async ({ page }) => {
    test.setTimeout(20 * 60_000);
    await openGame(page, `${CREW}&${EARLY}`, PICTURE);
    const names = await page.evaluate((deck) => {
      const captain = window.__captain!;
      const here = (name: string) => captain.goTo(name) && captain.pose().deck === deck;
      return captain.marks().filter((name) => name !== 'spawn' && here(name));
    }, deck);
    for (const name of names) {
      await goTo(page, name);
      await snap(page, `rooms/${deck}-${name}`);
    }
  });
}
