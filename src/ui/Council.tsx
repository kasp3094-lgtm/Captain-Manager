/**
 * Before a decision, round the captain's chair: whom the captain can ask what they think, what else there
 * is to ask, and the way on to the decision screen. A strip of the same console as that screen
 * (DecisionView.tsx). While somebody speaks, SceneView shows their words instead.
 */
import { useId } from 'react';
import type { EventDecision, GameControls } from './state';

export function Council({ game, decision }: { game: GameControls; decision: EventDecision }) {
  const { question, voices, asks } = decision;
  const id = useId();
  return (
    <section className="council console" data-testid="council" aria-labelledby={`${id}q`}>
      <header>
        <h1 id={`${id}q`}>{question}</h1>
        <button type="button" className="console-go" onClick={game.decide}>
          <b>Space</b> Decide
        </button>
      </header>
      {voices.length > 0 && (
        <>
          <h2>
            <span id={`${id}v`}>Ask for advice</span>
            <span>
              Heard {voices.filter((voice) => voice.heard).length} of {voices.length}
            </span>
          </h2>
          <ol className="voices" aria-labelledby={`${id}v`}>
            {voices.map(({ name, role, away, heard }, i) => (
              <li key={i}>
                <button
                  type="button"
                  onClick={() => game.hear(i)}
                  data-heard={heard ? '' : undefined}
                >
                  <b>{i + 1}</b>
                  <span>
                    {name}
                    <small>{away ? `${role}, intercom` : role}</small>
                  </span>
                  <i title={heard ? 'Heard' : 'Not heard yet'} />
                </button>
              </li>
            ))}
          </ol>
        </>
      )}
      {asks.length > 0 && (
        <ol className="orders" aria-label="Ask something else">
          {asks.map((ask, i) => (
            <li key={ask.index}>
              <button
                type="button"
                disabled={ask.locked !== null}
                onClick={() => game.chooseOption(ask.index)}
              >
                <b>{ask.locked ? '–' : voices.length + i + 1}</b>
                <span>
                  {ask.own && <em>{ask.own}</em>}
                  {ask.text}
                  {ask.locked && <small>{ask.locked}</small>}
                </span>
                {ask.cost && <span className="order-cost">{ask.cost}</span>}
              </button>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
