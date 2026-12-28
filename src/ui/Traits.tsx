/** The captain's traits: what each is, and what it does for them or costs them. */
import type { TraitCard } from './state';

export function Traits({ traits }: { traits: readonly TraitCard[] }) {
  return (
    <ul className="traits">
      {traits.map(({ id, name, text, effects }) => (
        <li key={id}>
          <h3>{name}</h3>
          <p>{text}</p>
          <ul>
            {effects.map((effect) => (
              <li key={effect.text} data-tone={effect.good ? 'up' : 'down'}>
                {effect.text}
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}
