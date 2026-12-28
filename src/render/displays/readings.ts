/** What the bridge's displays are told: how things stand outside, on our way and aboard. */
import type { Orders, Vessels } from '../../content/vessels';
import type { Contact } from '../../sim/contacts';

/** The line round a ship seen from port: metres aft of the bow, and above the lowest deck. */
export type Outline = readonly (readonly [number, number])[];

export interface Readings {
  /** What our ship is called. */
  readonly name: string;
  /** Minutes since the first day aboard began, with fractions. */
  readonly total: number;
  readonly contacts: readonly Contact[];
  /** Who was out there so many minutes ago. */
  readonly before: (minutes: number) => readonly Contact[];
  /** The one the sensors watch. */
  readonly watched: Contact | null;
  readonly orders: Orders;
  readonly ours: Vessels['ours'];
  /** Combat readiness, 0 to 100. */
  readonly readiness: number;
}
