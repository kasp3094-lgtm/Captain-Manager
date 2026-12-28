/**
 * Who is out there: the ships and rocks the sensors hold, and where they are at a given time. Ordinary
 * traffic goes its way by the clock, the same every day (content/vessels.yaml, `traffic`); an event brings
 * its own.
 */
import { minutes } from '../content/crew';
import type { Situation } from '../content/events';
import type { Side, Traffic, Vessels } from '../content/vessels';
import { DAY } from './schedule';

/** Line by line, what the sensors make of something. */
export type Seen = readonly (readonly [string, string])[];

export interface Contact {
  readonly id: string;
  readonly name: string;
  readonly kind: string;
  /** Null: somebody who goes about their business, or a thing. */
  readonly side: Side | null;
  /** The model that looks like it (public/assets/ship/outside/), if there is one. */
  readonly model: string | null;
  /** Kilometres ahead of us and to starboard, */
  readonly ahead: number;
  readonly right: number;
  /** and how many more of each it will be in an hour. */
  readonly drift: readonly [number, number];
  /** How loud its drive is, 0 to 1. */
  readonly loud: number;
  readonly seen: Seen;
}

const TURN = Math.PI / 180;

/** A bearing (degrees clockwise off the bow) and a range as kilometres ahead and to starboard. */
export function placeAt(bearing: number, range: number): [ahead: number, right: number] {
  return [Math.cos(bearing * TURN) * range, Math.sin(bearing * TURN) * range];
}

/** Degrees clockwise off our bow, 0 to 360. */
export function bearingOf({ ahead, right }: Pick<Contact, 'ahead' | 'right'>): number {
  return (((Math.atan2(right, ahead) / TURN) % 360) + 360) % 360;
}

/** Kilometres. */
export function rangeOf({ ahead, right }: Pick<Contact, 'ahead' | 'right'>): number {
  return Math.hypot(ahead, right);
}

/** Kilometres a second it comes closer; minus when it goes away. */
export function closing({ ahead, right, drift }: Contact): number {
  const range = Math.hypot(ahead, right) || 1;
  return -(ahead * drift[0] + right * drift[1]) / range / 3600;
}

/** A bearing the way it is said on the bridge: "045". */
export function spokenBearing(contact: Pick<Contact, 'ahead' | 'right'>): string {
  return String(Math.round(bearingOf(contact)) % 360).padStart(3, '0');
}

/** The ordinary traffic within range at a minute of the day. */
export function trafficAt(traffic: readonly Traffic[], minute: number): Contact[] {
  const out: Contact[] = [];
  for (const { id, name, kind, side, model, track, loud, seen } of traffic) {
    const [[from, ...start], [to, ...end]] = track;
    const since = (((minute - minutes(from)) % DAY) + DAY) % DAY;
    // A track may run past midnight.
    const long = (minutes(to) - minutes(from) + DAY) % DAY;
    if (since > long) continue;
    const a = placeAt(...start);
    const b = placeAt(...end);
    const share = since / long;
    const drift = [((b[0] - a[0]) / long) * 60, ((b[1] - a[1]) / long) * 60] as const;
    out.push({
      id,
      name,
      kind,
      side: side ?? null,
      model: model ?? null,
      ahead: a[0] + (b[0] - a[0]) * share,
      right: a[1] + (b[1] - a[1]) * share,
      drift,
      loud,
      seen,
    });
  }
  return out;
}

/** Whom an event has brought within range, as it says itself; the first is the one the sensors watch. */
export function heldIn(situation: Pick<Situation, 'contacts'>, { others }: Vessels): Contact[] {
  return situation.contacts.map(({ ship, at, drift, loud, seen }) => {
    const { name, kind, side } = others.find(({ id }) => id === ship)!;
    const [ahead, right] = placeAt(...at);
    return {
      ...{ id: ship, name, kind, side: side ?? null, model: ship },
      ...{ ahead, right, drift, loud, seen },
    };
  });
}

/** Where a contact was `hours` ago, or (minus) will be, if it keeps going as it does. */
export function placeThen(contact: Contact, hours: number): Contact {
  const { ahead, right, drift } = contact;
  return { ...contact, ahead: ahead - drift[0] * hours, right: right - drift[1] * hours };
}

/** The one the sensors watch: what an event is about, or else whoever is nearest. */
export function watched(contacts: readonly Contact[], wanted: string | null): Contact | null {
  const one = contacts.find(({ id }) => id === wanted);
  if (one) return one;
  return contacts.reduce<Contact | null>(
    (best, next) => (!best || rangeOf(next) < rangeOf(best) ? next : best),
    null,
  );
}
