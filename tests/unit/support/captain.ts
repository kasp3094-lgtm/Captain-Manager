/** Captains to test with: nobody in particular, or one who comes from somewhere. */
import { crew } from '../../../src/content/gameContent';
import { captainOf, unnamed, type Captain, type CaptainFile } from '../../../src/sim/captain';

export const { backgrounds, traits } = crew.captain;

export const file = (changes: Partial<CaptainFile> = {}): CaptainFile => ({
  given: 'Ada',
  family: 'Test',
  gender: 'woman',
  background: null,
  ...changes,
});

/** A captain with this background; without one, nobody in particular. */
export const captainFrom = (background: string | null): Captain =>
  captainOf(crew.captain, { ...unnamed(crew.captain), background });

export const traitName = (id: string): string => traits.find((trait) => trait.id === id)!.name;
