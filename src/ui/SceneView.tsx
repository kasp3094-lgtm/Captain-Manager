/**
 * A scene: what is said and by whom, along the bottom of the picture while the camera is on the
 * speaker; the captain's choices, locked ones with the reason and costly ones with the price; before a
 * decision whom to ask (Council.tsx), then the decision screen (DecisionView.tsx); short notices of who
 * noticed; and at the end a card with what came of it.
 */
import { useEffect, useRef, useState } from 'react';
import { Council } from './Council';
import { DecisionView } from './DecisionView';
import { Icon, Key } from './icons';
import { Portrait } from './pad/Portrait';
import { eventUi, type EventLine, type GameControls } from './state';
import { useStore } from './store';

export function SceneView({ game }: { game: GameControls }) {
  const { title, decision, outcome } = useStore(eventUi, (state) => state);
  if (outcome) return <Outcome game={game} title={title} />;
  if (decision?.phase === 'decide')
    return <DecisionView game={game} title={title} decision={decision} />;
  return <Talk game={game} />;
}

/** People talking, and the captain among them. */
function Talk({ game }: { game: GameControls }) {
  const { title, lines, choices, decision, notices } = useStore(eventUi, (state) => state);
  const [history, setHistory] = useState(false);
  const last = lines.at(-1);
  const voice = decision && decision.hearing !== null ? decision.voices[decision.hearing] : null;
  // After a choice the captain's own words stand until the next line.
  const line = voice
    ? { key: -1 - decision!.hearing!, speaker: voice, text: voice.text }
    : decision || last?.captain
      ? null
      : last;
  return (
    <div className="scene" data-testid="event" data-cut={line?.cut ? '' : undefined}>
      <div className="scene-bar" />
      {(line || decision) && (
        <header className="scene-title">
          <span>{title}</span>
          <button type="button" onClick={() => setHistory(!history)} aria-expanded={history}>
            <Icon name="log" /> {history ? 'Back' : 'What was said'}
          </button>
        </header>
      )}
      <ul className="notices" aria-live="polite">
        {notices.map((notice) => (
          <li key={notice.key} data-tone={notice.tone}>
            {notice.text}
          </li>
        ))}
      </ul>
      {history ? (
        <History lines={lines} />
      ) : decision && !line ? (
        <Council game={game} decision={decision} />
      ) : (
        <div className="scene-foot" data-choosing={choices ? '' : undefined}>
          {line && <Said key={line.key} line={line} waiting={!choices} game={game} />}
          {choices && (
            <ol className="event-choices" aria-label="Your orders">
              {choices.map((choice, i) => (
                <li key={choice.index}>
                  <button
                    type="button"
                    disabled={choice.locked !== null}
                    onClick={() => game.chooseOption(choice.index)}
                  >
                    {choice.locked ? <Icon name="lock" /> : <Key>{i + 1}</Key>}
                    <span className="choice-text">
                      {choice.own && <em>{choice.own}</em>}
                      {choice.text}
                      {choice.locked && <small>{choice.locked}</small>}
                    </span>
                    {choice.cost && <span className="choice-cost">{choice.cost}</span>}
                  </button>
                </li>
              ))}
            </ol>
          )}
        </div>
      )}
    </div>
  );
}

/** One line: who says it, and what; or which of the captain's traits. A click anywhere on it goes on. */
function Said({ line, waiting, game }: { line: EventLine; waiting: boolean; game: GameControls }) {
  const { speaker, text, own } = line;
  return (
    <button
      type="button"
      className="said"
      data-narrator={speaker || own ? undefined : ''}
      data-away={speaker?.away ? '' : undefined}
      onClick={game.continueEvent}
      disabled={!waiting}
    >
      {speaker?.away && <Portrait game={game} id={speaker.id} icon="radio" />}
      {speaker && (
        <span className="said-who">
          <span className="said-name">{speaker.name}</span>
          <span className="said-role">{speaker.role}</span>
          {speaker.away && (
            <span className="said-away" title="Over the intercom">
              <span className="wave">
                {[0, 1, 2, 3, 4, 5, 6].map((i) => (
                  <i key={i} style={{ animationDelay: `${i * -0.37}s` }} />
                ))}
              </span>
            </span>
          )}
        </span>
      )}
      {own && (
        <span className="said-who">
          <span className="said-name">{own}</span>
          <span className="said-role">You notice</span>
        </span>
      )}
      <span className="said-text">{text}</span>
      {waiting && (
        <span className="said-next">
          <Key>Space</Key>
          <Icon name="next" />
        </span>
      )}
    </button>
  );
}

function History({ lines }: { lines: readonly EventLine[] }) {
  const end = useRef<HTMLLIElement>(null);
  useEffect(() => {
    // In braces: newer browsers return a promise here, which React would call as a clean-up.
    end.current?.scrollIntoView();
  }, []);
  return (
    <ol className="history">
      {lines.map((line) => (
        <li key={line.key} data-captain={line.captain ? '' : undefined}>
          {(line.speaker || line.captain || line.own) && (
            <span className="speech-name">
              {line.captain ? 'You' : (line.speaker?.name ?? line.own)}
            </span>
          )}
          {line.text}
        </li>
      ))}
      <li ref={end} />
    </ol>
  );
}

/** What came of it: every meter and person it changed. */
function Outcome({ game, title }: { game: GameControls; title: string }) {
  const outcome = useStore(eventUi, (state) => state.outcome) ?? [];
  return (
    <div className="scene" data-testid="event">
      <div className="scene-bar" />
      <section className="outcome" data-testid="event-outcome" aria-labelledby="outcome-title">
        <p className="eyebrow">What came of it</p>
        <h2 id="outcome-title">{title}</h2>
        {outcome.length === 0 && <p className="muted">Nothing changed that anyone would notice.</p>}
        <ul>
          {outcome.map((line, i) => (
            <li key={line.key} data-tone={line.tone} style={{ animationDelay: `${i * 0.07}s` }}>
              <span>
                {line.label}
                {line.own && <em>{line.own}</em>}
              </span>
              <strong>{line.change}</strong>
              <span className="muted">{line.now}</span>
            </li>
          ))}
        </ul>
        <button type="button" className="button primary" onClick={game.closeOutcome} autoFocus>
          Back to the ship <Key>Space</Key>
        </button>
      </section>
    </div>
  );
}
