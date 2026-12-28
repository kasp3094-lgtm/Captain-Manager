/**
 * The captain's personnel file in words: every background there is with the traits it leaves behind and
 * what each of them does. For the file a new captain fills in (src/ui/file/) and for the tablet.
 */
import type { Background, CaptainContent } from '../content/captain';
import { effectsOf, traitsOf } from '../sim/captain';
import type { CommandStart } from '../sim/command';
import type { BackgroundCard } from '../ui/state';

export function cardOf(
  content: CaptainContent,
  background: Background,
  base: CommandStart,
  nameOf: (character: string) => string,
): BackgroundCard {
  const { id, name, service, text } = background;
  return {
    id,
    name,
    service,
    text,
    traits: traitsOf(content, background).map((trait) => ({
      id: trait.id,
      name: trait.name,
      text: trait.text,
      effects: effectsOf(trait, base, nameOf),
    })),
  };
}
