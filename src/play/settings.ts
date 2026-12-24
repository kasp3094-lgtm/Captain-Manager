/**
 * The player's own settings: picture, controls, comfort and sound. Kept in the browser's
 * localStorage, apart from the saved games. What can't be read falls back to the defaults.
 */
import { createStore } from '../ui/store';
import type { QualityName } from './quality';

export interface Settings {
  readonly quality: 'auto' | QualityName;
  /** Vertical field of view, degrees. */
  readonly view: number;
  /** 1 is as intended. */
  readonly brightness: number;
  /** Mouse speed: 1 is as in balance.yaml. */
  readonly mouse: number;
  readonly invert: boolean;
  /** The sway of walking. */
  readonly sway: boolean;
  /** Size of the interface's text: 1 is normal. */
  readonly text: number;
  /** The way to the objective, shown in the picture. */
  readonly marker: boolean;
  readonly map: boolean;
  /** 0 to 1. */
  readonly volume: number;
  readonly ambience: number;
  readonly effects: number;
  readonly voices: number;
  readonly music: number;
}

export const DEFAULTS: Settings = {
  quality: 'auto',
  view: 58,
  brightness: 1,
  mouse: 1,
  invert: false,
  sway: true,
  text: 1,
  marker: true,
  map: true,
  volume: 0.8,
  ambience: 0.7,
  effects: 0.8,
  voices: 0.7,
  music: 0.6,
};

/** Least and most of every number. */
export const RANGE = {
  view: [45, 75],
  brightness: [0.6, 1.6],
  mouse: [0.2, 3],
  text: [0.85, 1.4],
  volume: [0, 1],
  ambience: [0, 1],
  effects: [0, 1],
  voices: [0, 1],
  music: [0, 1],
} as const satisfies Partial<Record<keyof Settings, readonly [number, number]>>;

const KEY = 'captain-manager:settings';
const QUALITIES = ['auto', 'high', 'medium', 'low'];

/** Reads settings as stored: whatever is missing or makes no sense is as by default. */
export function readSettings(text: string | null): Settings {
  let raw: Record<string, unknown> = {};
  try {
    const parsed: unknown = JSON.parse(text ?? '{}');
    if (typeof parsed === 'object' && parsed !== null) raw = parsed as Record<string, unknown>;
  } catch {
    // Not ours, or damaged: start afresh.
  }
  const out: Record<string, unknown> = { ...DEFAULTS };
  for (const [name, usual] of Object.entries(DEFAULTS)) {
    const value = raw[name];
    if (typeof value !== typeof usual) continue;
    if (typeof value === 'number') {
      const [least, most] = RANGE[name as keyof typeof RANGE];
      if (Number.isFinite(value)) out[name] = Math.min(most, Math.max(least, value));
    } else if (name !== 'quality' || QUALITIES.includes(value as string)) out[name] = value;
  }
  return out as unknown as Settings;
}

function stored(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null; // some private windows keep nothing
  }
}

export const settings = createStore<Settings>(
  readSettings(typeof localStorage === 'undefined' ? null : stored()),
);

export function change(patch: Partial<Settings>): void {
  settings.set(patch);
  try {
    localStorage.setItem(KEY, JSON.stringify(settings.get()));
  } catch {
    // They hold until the page is closed.
  }
}
