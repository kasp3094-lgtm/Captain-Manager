/**
 * Schema for `content/ship/displays.yaml`: the big displays on the bridge, which show what the sensors
 * see. Where they hang is measured on the finished rooms (plan.json); what they show is drawn while the
 * game runs (src/render/displays/).
 */
import { z } from 'zod';
import type { ShipPlan } from '../ship/map';

/** Every display there is, by number: the art (art/kit/graphics.py) and the shader count them the same way. */
export const DISPLAYS = ['view', 'plot', 'contact', 'array', 'course', 'ship'] as const;
export type DisplayId = (typeof DISPLAYS)[number];

const DisplaySchema = z.strictObject({
  id: z.enum(DISPLAYS),
  /** Stencilled on its frame, after its number. */
  name: z.string().min(1).max(20),
  /** For the captain who takes a closer look. */
  title: z.string().min(1).max(40),
  about: z.string().min(1).max(260),
});

export const DisplaysSchema = z
  .array(DisplaySchema)
  .refine(
    (all) => all.map(({ id }) => id).join() === DISPLAYS.join(),
    `needs exactly these displays, in this order: ${DISPLAYS.join(', ')}`,
  );

export type Display = z.infer<typeof DisplaySchema>;
export type Displays = z.infer<typeof DisplaysSchema>;

/** Every display hangs somewhere aboard, and nothing hangs there that isn't in the list. */
export function checkDisplays(plan: ShipPlan): string[] {
  const hung = Object.values(plan.rooms).flatMap((room) => room.screens ?? []);
  return [
    ...DISPLAYS.filter((id) => !hung.some((one) => one.id === id)).map(
      (id) => `"${id}" hangs nowhere: rebuild the room it is in, then run art/tools/plan.py`,
    ),
    ...hung
      .filter(({ id }) => !(DISPLAYS as readonly string[]).includes(id))
      .map(({ id }) => `a display called "${id}" hangs aboard, but there is none in the list`),
  ];
}
