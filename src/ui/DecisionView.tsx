/**
 * The decision screen: the ships it is about in the sun outside, with who they are and how far apart; what
 * the matter is, point by point; what the captain's people think; and the orders the captain can give.
 */
import { useEffect, useRef } from 'react';
import { Icon, Key } from './icons';
import { Hand, useFree } from './outside/Hand';
import { between, placeAround, type Box } from './outside/callouts';
import { Portrait } from './pad/Portrait';
import { shipUi, type EventDecision, type EventVoice, type GameControls } from './state';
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
  const { question, brief, voices, orders } = decision;
  const [free, room] = useFree(game);
  const ready = useStore(shipUi, (state) => state.ready);
  return (
    <div className="decision" data-testid="decision">
      <aside className="decision-about scroll">
        <p className="eyebrow">{title}</p>
        <h1>{question}</h1>
        <section aria-label="The situation">
          <h3>The situation</h3>
          <ul className="brief">
            {brief.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
        </section>
        {voices.length > 0 && (
          <section aria-label="What they think">
            <h3>What they think</h3>
            <ul className="opinions">
              {voices.map((voice, i) => (
                <Opinion key={i} voice={voice} game={game} ask={() => game.hear(i)} />
              ))}
            </ul>
          </section>
        )}
      </aside>
      <div className="decision-free" ref={free}>
        <Hand game={game} />
        {ready ? (
          <p className="ship-hint">Drag to turn the picture, scroll to come closer</p>
        ) : (
          <p className="ship-loading">Fetching the picture…</p>
        )}
      </div>
      {room && <Picture decision={decision} free={room} />}
      <section className="decision-orders" aria-label="Your orders">
        <header>
          <h3>Your orders</h3>
          <button type="button" className="button quiet" onClick={game.reconsider}>
            <Key>Esc</Key> Back to your chair
          </button>
        </header>
        <ol className="event-choices">
          {orders.map((order, i) => (
            <li key={order.index}>
              <button
                type="button"
                disabled={order.locked !== null}
                onClick={() => game.chooseOption(order.index)}
              >
                {order.locked ? <Icon name="lock" /> : <Key>{i + 1}</Key>}
                <span className="choice-text">
                  {order.text}
                  {order.locked && <small>{order.locked}</small>}
                </span>
                {order.cost && <span className="choice-cost">{order.cost}</span>}
                <Backers game={game} voices={order.backers.map((n) => voices[n]!)} />
              </button>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}

/** What somebody thinks, once the captain has asked. */
function Opinion({ voice, game, ask }: { voice: EventVoice; game: GameControls; ask: () => void }) {
  const { id, name, role, text, heard } = voice;
  const item = useRef<HTMLLIElement>(null);
  const before = useRef(heard);
  // An answer to a question asked here comes into view, if the list is longer than the window.
  useEffect(() => {
    if (heard && !before.current)
      item.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    before.current = heard;
  }, [heard]);
  return (
    <li ref={item} data-heard={heard ? '' : undefined}>
      <Portrait game={game} id={id} />
      <div>
        <p className="voice-name">
          {name} <small>{role}</small>
        </p>
        {heard ? (
          <p>{text}</p>
        ) : (
          <button type="button" onClick={ask}>
            Ask what they think
          </button>
        )}
      </div>
    </li>
  );
}

/** Who would give this order, of those the captain has asked. */
function Backers({ game, voices }: { game: GameControls; voices: readonly EventVoice[] }) {
  const said = voices.filter((voice) => voice.heard);
  if (said.length === 0) return null;
  const names = said.map(({ name }) => name).join(', ');
  return (
    <span className="backers" title={`In favour: ${names}`}>
      <span className="backers-names">{names}</span>
      {said.map(({ id }) => (
        <Portrait key={id} game={game} id={id} />
      ))}
    </span>
  );
}

/** Who is who in the picture, and how far it is between them. */
function Picture({ decision, free }: { decision: EventDecision; free: Box }) {
  const { labels, links } = decision;
  const marks = useStore(shipUi, (state) => state.marks);
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const boxes = new Map(
    marks.flatMap(({ id, box }): [string, Box][] => {
      if (!box) return [];
      const [left, top, right, bottom] = box;
      const [w, h] = [innerWidth, innerHeight];
      return [[id, { left: left * w, top: top * h, right: right * w, bottom: bottom * h }]];
    }),
  );
  const pad = 0.8 * rem;
  const room = {
    left: free.left + pad,
    top: free.top + pad,
    right: free.right - pad,
    bottom: free.bottom - 2.4 * rem,
  };
  const shown = labels.filter(({ id }) => boxes.has(id));
  const framed = shown.map(({ id, name, note }) => ({
    id,
    box: boxes.get(id)!,
    // About as wide as its letters are together.
    w: (Math.max(name.length * 0.53, note.length * 0.43) + 3.4) * rem,
    h: 3.1 * rem,
  }));
  const lines = links.flatMap(({ from, to, text }) => {
    const [a, b] = [boxes.get(from), boxes.get(to)];
    const line = a && b && between(a, b);
    return line ? [{ key: `${from} ${to}`, line, text }] : [];
  });
  const places = placeAround(
    framed,
    lines.map(({ line }) => line),
    room,
  );
  return (
    <div className="picture" aria-hidden="true">
      <svg>
        {lines.map(({ key, line: [[x1, y1], [x2, y2]] }) => (
          <line key={key} {...{ x1, y1, x2, y2 }} />
        ))}
      </svg>
      {lines.map(({ key, line: [[x1, y1], [x2, y2]], text }) => (
        <span key={key} className="picture-far" style={{ left: (x1 + x2) / 2, top: (y1 + y2) / 2 }}>
          {text}
        </span>
      ))}
      {places.map(({ id, left, top }, i) => {
        const { name, note, side } = shown[i]!;
        return (
          <span
            key={id}
            className="picture-name"
            style={{ translate: `${left}px ${top}px`, width: framed[i]!.w, height: framed[i]!.h }}
          >
            <Sign side={side} />
            <strong>{name}</strong>
            <small>{note}</small>
          </span>
        );
      })}
    </div>
  );
}

/** The sign the plot on the bridge shows them with. */
function Sign({ side }: { side: EventDecision['labels'][number]['side'] }) {
  return (
    <svg className="sign" data-side={side ?? undefined} viewBox="-10 -10 20 20">
      {side === 'friendly' ? (
        <circle r="7" />
      ) : side === 'unknown' ? (
        <path d="M-7-7H7V7H-7Z" />
      ) : side === 'hostile' ? (
        <path d="M0-9 9 0 0 9-9 0Z" />
      ) : (
        <path d="M-6-6 6 6M6-6-6 6" />
      )}
    </svg>
  );
}
