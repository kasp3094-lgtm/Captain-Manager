/**
 * The decision screen, a sensor display: on the scope what is out there, drawn by the game
 * (src/render/displays/scope.ts); beside it, in plain lines, how things stand and the orders the captain
 * can give. What people think is heard in the chair (Council.tsx); here an order only names those the
 * captain has heard speak for it.
 */
import { useEffect, useRef } from 'react';
import { gameUi, type EventDecision, type EventOrder, type GameControls } from './state';
import { useStore } from './store';

export function DecisionView({
  game,
  title,
  decision,
}: {
  game: GameControls;
  title: string;
  decision: EventDecision;
}) {
  const { question, brief, outside, voices, orders } = decision;
  // On the way back to the chair it goes dark.
  const leaving = useStore(gameUi, (state) => state.fading);
  const scope = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    game.showScope(scope.current);
    return () => game.showScope(null);
  }, [game]);
  const heard = voices.filter((voice) => voice.heard).length;
  const backers = (order: EventOrder) =>
    order.backers
      .map((n) => voices[n]!)
      .filter((voice) => voice.heard)
      .map(({ name }) => name)
      .join(', ');
  return (
    <div
      className="decision console"
      data-testid="decision"
      data-leaving={leaving ? '' : undefined}
    >
      <canvas className="scope" ref={scope} role="img" aria-label={outside} />
      <div className="decision-text">
        <header>
          <p>{title}</p>
          <h1>{question}</h1>
        </header>
        <section aria-labelledby="decision-brief">
          <h2 id="decision-brief">Situation</h2>
          <ul className="brief">
            {brief.map(({ text, own }) => (
              <li key={text} data-own={own ? '' : undefined}>
                {own && <em>{own}</em>} {text}
              </li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="decision-orders">
          <h2>
            <span id="decision-orders">Orders</span>
            {voices.length > 0 && (
              <span>
                Heard {heard} of {voices.length}
              </span>
            )}
          </h2>
          <ol className="orders">
            {orders.map((order, i) => {
              const who = backers(order);
              return (
                <li key={order.index}>
                  <button
                    type="button"
                    disabled={order.locked !== null}
                    onClick={() => game.chooseOption(order.index)}
                  >
                    <b>{order.locked ? '–' : i + 1}</b>
                    <span>
                      {order.own && <em>{order.own}</em>}
                      {order.text}
                      {order.locked ? (
                        <small>{order.locked}</small>
                      ) : (
                        who && <small>For: {who}</small>
                      )}
                    </span>
                    {order.cost && <span className="order-cost">{order.cost}</span>}
                  </button>
                </li>
              );
            })}
          </ol>
          <button type="button" className="decision-back" onClick={game.reconsider}>
            <b>Esc</b> Back to your chair
          </button>
        </section>
      </div>
    </div>
  );
}
