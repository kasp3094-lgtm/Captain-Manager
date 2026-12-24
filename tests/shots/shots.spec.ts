/**
 * Screenshots for review after visual changes: `npm run shots`, then look at artifacts/shots/.
 * The interface in a few states, the tablet, the crew at different times of day, the first
 * mission, saving, and every room and shaft from its viewpoint
 * (artifacts/shots/rooms/<deck>-<room>.png).
 * Viewpoints, seeds and times are fixed and the crew are frozen in place (`timescale=0`), so
 * images are comparable between runs. The game runs small, so that it moves along on a machine
 * without a graphics card, and is drawn in full for the picture.
 */
import { expect, test, type Page } from '@playwright/test';
import { goTo, openGame, pose, untilChoices } from '../support';

const PICTURE = 'quality=high&scale=0.3';
/** Fixed seed, the crew frozen in place, no interface. */
const CREW = 'autostart&noui&seed=3&timescale=0';
/** Before the first mission calls. */
const EARLY = 'autostart&seed=3&time=0600&timescale=0';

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

const tab = (name: string) => async (page: Page) => {
  await page.keyboard.press('Tab');
  await page.getByRole('tab', { name, exact: true }).click();
  await page.waitForTimeout(4000); // the crew's portraits are drawn one by one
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
  { name: '03-quarters', query: EARLY },
  { name: '04-lift', query: `${EARLY}&cam=lift-deck2` },
  { name: '05-stairs', query: `${EARLY}&cam=ladder-fwd-deck2` },
  { name: '06-map-deck-1', query: EARLY, then: mapOfDeck(1) },
  { name: '07-map-deck-2', query: EARLY, then: mapOfDeck(2) },
  { name: '08-map-deck-3', query: EARLY, then: mapOfDeck(3) },
  { name: '09-map-deck-4', query: EARLY, then: mapOfDeck(4) },
  { name: '10-crew-page', query: EARLY, then: tab('Crew') },
  { name: '11-status-page', query: EARLY, then: tab('How we stand') },
  // The crew through the day.
  { name: '12-mess-at-lunch', query: `${CREW}&time=1210&cam=crew-mess` },
  { name: '13-bridge-in-the-morning', query: `${CREW}&time=0600&cam=bridge` },
  { name: '14-berthing-at-night', query: `${CREW}&time=0300&cam=junior-berthing-a` },
  { name: '15-engineering', query: `${CREW}&time=1400&cam=main-engineering` },
  { name: '16-gym-in-the-evening', query: `${CREW}&time=1900&cam=gym` },
  {
    name: '17-speech',
    query: 'autostart&seed=3&time=1210&cam=crew-mess&dialog=mess-coffee',
    then: async (page) => {
      await expect(page.getByTestId('speech')).toContainText('coffee', { timeout: 30_000 });
    },
  },
  // The first mission: the call, the scene on the bridge, orders with one of them locked.
  {
    name: '18-mission-call',
    query: 'autostart&seed=3&time=0809',
    then: async (page) => {
      await expect(page.locator('.ship-call')).toBeVisible({ timeout: 60_000 });
    },
  },
  {
    name: '19-mission-orders',
    query: 'autostart&seed=3&event=stranded-trader&cam=bridge',
    then: async (page) => {
      expect(await untilChoices(page)).toHaveLength(4);
      await page.keyboard.press('Digit1');
      await untilChoices(page);
      await expect(page.locator('.event-choices button:disabled')).toHaveCount(1);
    },
  },
  // Saving: the pause menu's slots after a save, and Continue on the title screen.
  {
    name: '20-pause-save',
    query: `${EARLY}&cam=bridge`,
    then: async (page) => {
      await page.keyboard.press('Escape');
      await page.getByRole('button', { name: 'Save game' }).click();
      await page.getByRole('button', { name: /Slot 1/ }).click();
      await expect(page.getByRole('status')).toHaveText('Saved in slot 1.');
    },
  },
  {
    name: '21-title-continue',
    query: `${EARLY}&cam=bridge`,
    then: async (page) => {
      // Pausing autosaves; the title screen then offers to continue.
      await page.keyboard.press('Escape');
      await expect(page.getByRole('button', { name: 'Resume' })).toBeVisible();
      await openGame(page, 'debug&seed=3', PICTURE);
      await expect(page.getByRole('button', { name: /Continue/ })).toBeVisible();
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

for (const deck of [1, 2, 3, 4]) {
  test(`every room on deck ${deck}`, async ({ page }) => {
    test.setTimeout(20 * 60_000);
    await openGame(page, `${CREW}&time=1000`, PICTURE);
    const names = await page.evaluate(() => window.__captain!.marks());
    for (const name of names.filter((one) => one !== 'spawn')) {
      // Rooms with no deck of their own in the name are looked up by going there.
      const shaft = /-deck(\d)$/.exec(name);
      if (shaft && Number(shaft[1]) !== deck) continue;
      await page.evaluate((mark) => window.__captain!.goTo(mark), name);
      if ((await pose(page)).deck !== deck) continue;
      await goTo(page, name);
      await snap(page, `rooms/${deck}-${name}`);
    }
  });
}
