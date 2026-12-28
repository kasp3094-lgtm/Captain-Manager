/** What the bridge's displays are told (src/render/displays/), from the ship's orders, the time and who is
 * out there. */
import type { Vessels } from '../content/vessels';
import type { Readings } from '../render/displays/readings';
import { placeThen, trafficAt, watched, type Contact } from '../sim/contacts';
import { DAY } from '../sim/schedule';

/** Whom an event has brought within range, where they were at a time (minutes since day 0 began). */
export interface Met {
  readonly contact: Contact;
  readonly at: number;
}

export function readingsAt(
  total: number,
  {
    name,
    vessels,
    readiness,
    met = null,
  }: {
    readonly name: string;
    readonly vessels: Vessels;
    readonly readiness: number;
    readonly met?: Met | null;
  },
): Readings {
  const { traffic, orders, ours } = vessels;
  const then = (when: number): Contact[] => [
    ...(met ? [placeThen(met.contact, (met.at - when) / 60)] : []),
    ...trafficAt(traffic, ((when % DAY) + DAY) % DAY),
  ];
  const contacts = then(total);
  return {
    name,
    total,
    contacts,
    before: (minutes) => then(total - minutes),
    watched: watched(contacts, met?.contact.id ?? null),
    orders,
    ours,
    readiness,
  };
}
