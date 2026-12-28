/**
 * Launch parameters read from the page URL, e.g. `?debug&seed=42&cam=bridge&autostart`.
 *
 * - `debug`      Show the debug panel.
 * - `seed`       Integer seed for the simulation's random number generator.
 * - `cam`        Start at a viewpoint: a room id, a shaft stop such as `ladder-fwd-deck2`, or
 *                `spawn` (src/play/marks.ts makes them; screenshots and tests use them).
 * - `autostart`  Skip the title screen and hand over control at once (tests, screenshots).
 * - `noui`       Hide the 2D interface (clean screenshots).
 * - `time`       Start at a ship's time, `1555` or `15:55`, instead of balance.yaml's.
 * - `timescale`  Run ship's time and the crew this many times faster; 0 freezes them (screenshots).
 * - `dialog`     Play this walk-by dialog entry (an id from content/dialog/) as soon as the people
 *                it needs are on the captain's deck, and again after every pause: for writers.
 * - `background` The captain comes from here (an id from content/crew/captain.yaml), without a file to
 *                fill in: for writers and tests.
 * - `film`       Start with the opening film, at this shot of it (an id from content/film.yaml), or at
 *                its first without one: for writers and tests.
 * - `event`      Call this event (an id from content/events/) as soon as the game starts, whatever
 *                the time: for writers and tests.
 * - `quality`    `high`, `medium` or `low`, whatever the player's settings say.
 * - `scale`      Pixels drawn for each of the page's, fixed: small for tests on slow machines.
 *
 * A parameter given as `0`, `false`, `off` or `no` counts as absent.
 */
import { QUALITY, type QualityName } from './quality';

export interface LaunchParams {
  readonly debug: boolean;
  readonly seed: number | null;
  readonly cam: string | null;
  readonly autostart: boolean;
  readonly showUi: boolean;
  /** Minutes after midnight, or null for balance.yaml's start time. */
  readonly time: number | null;
  readonly timeScale: number;
  readonly dialog: string | null;
  readonly background: string | null;
  readonly event: string | null;
  /** A shot of the film; empty: from the start. */
  readonly film: string | null;
  readonly quality: QualityName | null;
  readonly scale: number | null;
}

const OFF_VALUES = new Set(['0', 'false', 'off', 'no']);
/** Faster than this and the crew can't keep up with their own day. */
const MAX_TIME_SCALE = 120;

function value(params: URLSearchParams, name: string): string | null {
  const raw = params.get(name);
  return raw === null ? null : raw.trim().toLowerCase();
}

function isOn(params: URLSearchParams, name: string): boolean {
  const raw = value(params, name);
  return raw !== null && !OFF_VALUES.has(raw);
}

export function parseLaunchParams(search: string): LaunchParams {
  const params = new URLSearchParams(search);

  const seedValue = params.get('seed')?.trim() ?? '';
  const seedNumber = /^-?\d+$/.test(seedValue) ? Number(seedValue) : NaN;
  const seed = Number.isSafeInteger(seedNumber) ? seedNumber : null;

  const camValue = params.get('cam')?.trim() ?? '';
  const cam = /^[a-z0-9_-]+$/i.test(camValue) ? camValue.toLowerCase() : null;

  const timeValue = /^([01]\d|2[0-3]):?([0-5]\d)$/.exec(params.get('time')?.trim() ?? '');
  const time = timeValue ? Number(timeValue[1]) * 60 + Number(timeValue[2]) : null;

  const number = (name: string) => {
    const text = params.get(name)?.trim() ?? '';
    return /^\d+(\.\d+)?$/.test(text) ? Number(text) : NaN;
  };
  const faster = number('timescale');
  const timeScale = faster <= MAX_TIME_SCALE ? faster : 1;
  const scale = number('scale');

  const qualityValue = value(params, 'quality') ?? '';
  const quality = Object.hasOwn(QUALITY, qualityValue) ? (qualityValue as QualityName) : null;

  const id = (name: string) => {
    const text = params.get(name)?.trim() ?? '';
    return /^[a-z0-9]+(-[a-z0-9]+)*$/.test(text) ? text : null;
  };

  return {
    debug: isOn(params, 'debug'),
    seed,
    cam,
    autostart: isOn(params, 'autostart'),
    showUi: !isOn(params, 'noui'),
    time,
    timeScale,
    dialog: id('dialog'),
    background: id('background'),
    event: id('event'),
    film: isOn(params, 'film') ? (id('film') ?? '') : null,
    quality,
    scale: scale >= 0.1 && scale <= 3 ? scale : null,
  };
}
