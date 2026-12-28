/** What the bridge's displays are told (src/render/displays/), from the ship's orders, the time and who is
 * out there. */
import type { Vessels } from '../content/vessels';
import type { Readings } from '../render/displays/readings';
import { placeThen, rangeOf, trafficAt, watched, type Contact } from '../sim/contacts';
import { DAY } from '../sim/schedule';

/** Whom an event has brought within range, where they were at a time (minutes since day 0 began). The
 * sensors watch the first. */
export interface Met {
  readonly contacts: readonly Contact[];
  readonly since: number;
}

/** Beyond this the sensors lose them, in kilometres. */
const RANGE = 40000;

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
    ...(met?.contacts ?? [])
      .map((one) => placeThen(one, (met!.since - when) / 60))
      .filter((one) => rangeOf(one) < RANGE),
    ...trafficAt(traffic, ((when % DAY) + DAY) % DAY),
  ];
  const contacts = then(total);
  return {
    name,
    total,
    contacts,
    before: (minutes) => then(total - minutes),
    watched: watched(contacts, met?.contacts[0]?.id ?? null),
    orders,
    ours,
    readiness,
  };
}
