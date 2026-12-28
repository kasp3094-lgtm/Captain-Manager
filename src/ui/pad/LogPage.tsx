/** What has happened so far: events, and every change with what caused it. */
import { padUi } from '../state';
import { useStore } from '../store';

export function LogPage() {
  const events = useStore(padUi, (state) => state.events);
  const log = useStore(padUi, (state) => state.log);
  return (
    <div className="log">
      <section aria-label="Events">
        <h2>Events</h2>
        {events.length === 0 && (
          <p className="muted">Nothing yet. The ship will call you when something comes up.</p>
        )}
        <ul className="log-events">
          {events.map((event) => (
            <li key={event.title} data-done={event.done ? '' : undefined}>
              {event.title} <span className="muted">{event.done ? 'Settled' : 'Under way'}</span>
            </li>
          ))}
        </ul>
      </section>
      <section aria-label="What changed">
        <h2>What changed</h2>
        {log.length === 0 && <p className="muted">Your decisions and their effects show here.</p>}
        <ul className="log-lines">
          {log.map((line) => (
            <li key={line.key} data-tone={line.tone}>
              <span>
                {line.text} {line.own && <em>{line.own}</em>}
              </span>
              <span className="muted">{line.cause}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
