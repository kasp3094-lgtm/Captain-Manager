/**
 * Before a decision, round the captain's chair: whom the captain can ask what they think, what else there
 * is to ask, and the way on to the decision screen. While somebody speaks, SceneView shows their words.
 */
import { Icon, Key } from './icons';
import { Portrait } from './pad/Portrait';
import type { EventDecision, GameControls } from './state';

export function Council({ game, decision }: { game: GameControls; decision: EventDecision }) {
  const { question, voices, asks } = decision;
  const left = voices.filter((voice) => !voice.heard).length;
  return (
    <section className="council" data-testid="council" aria-labelledby="council-question">
      <header>
        <div>
          <p className="eyebrow">You decide</p>
          <h2 id="council-question">{question}</h2>
        </div>
        <button type="button" className="button primary" onClick={game.decide}>
          Decide <Key>Space</Key>
        </button>
      </header>
      {voices.length > 0 && (
        <>
          <p className="council-hint">
            {left === voices.length
              ? 'Ask your people what they think, or decide right away.'
              : left > 0
                ? 'Ask someone else, or decide.'
                : 'You have heard them all.'}
          </p>
          <ol className="voices" aria-label="Ask what they think">
            {voices.map(({ id, name, role, away, heard }, i) => (
              <li key={i}>
                <button
                  type="button"
                  onClick={() => game.hear(i)}
                  data-heard={heard ? '' : undefined}
                >
                  <Portrait game={game} id={id} />
                  <span className="voice-who">
                    <span className="voice-name">{name}</span>
                    <small>{role}</small>
                    {away && (
                      <small className="voice-away">
                        <Icon name="radio" /> Intercom
                      </small>
                    )}
                  </span>
                  {heard ? <Icon name="check" /> : <Key>{i + 1}</Key>}
                </button>
              </li>
            ))}
          </ol>
        </>
      )}
      {asks.length > 0 && (
        <ol className="event-choices" aria-label="Ask something else">
          {asks.map((ask, i) => (
            <li key={ask.index}>
              <button
                type="button"
                disabled={ask.locked !== null}
                onClick={() => game.chooseOption(ask.index)}
              >
                {ask.locked ? <Icon name="lock" /> : <Key>{voices.length + i + 1}</Key>}
                <span className="choice-text">
                  {ask.text}
                  {ask.locked && <small>{ask.locked}</small>}
                </span>
                {ask.cost && <span className="choice-cost">{ask.cost}</span>}
              </button>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
