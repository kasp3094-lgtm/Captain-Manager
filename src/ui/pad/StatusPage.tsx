/**
 * How the ship and the captain stand: who the captain is and what their past does, the five meters, and
 * the people whose opinion counts.
 */
import { padUi, type GameControls } from '../state';
import { useStore } from '../store';
import { Traits } from '../Traits';
import { Portrait } from './Portrait';

export function StatusPage({ game }: { game: GameControls }) {
  const meters = useStore(padUi, (state) => state.meters);
  const crew = useStore(padUi, (state) => state.crew);
  const captain = useStore(padUi, (state) => state.captain);
  const people = crew.filter((one) => one.named);
  return (
    <div className="status">
      {captain?.background && (
        <section className="status-captain" aria-label="You">
          <h2>{captain.name}</h2>
          <p className="muted">
            {captain.background.name} · {captain.background.service}
          </p>
          <Traits traits={captain.background.traits} />
        </section>
      )}
      <section aria-label="The ship">
        <h2>The ship</h2>
        <ul className="meters">
          {meters.map((meter) => (
            <li key={meter.id} data-tone={meter.tone}>
              <p className="meter-name">{meter.label}</p>
              <p className="meter-value">{meter.value}</p>
              {meter.share !== null && (
                <span className="meter-bar">
                  <span style={{ width: `${Math.max(2, meter.share * 100)}%` }} />
                </span>
              )}
              <p className="muted">{meter.about}</p>
            </li>
          ))}
        </ul>
      </section>
      <section aria-label="Your people">
        <h2>Your people</h2>
        <ul className="people">
          {people.map((one) => (
            <li key={one.id}>
              <Portrait game={game} id={one.id} />
              <div>
                <p className="people-name">{one.name}</p>
                <p className="muted">{one.job}</p>
              </div>
              <span className="relation" data-relation={one.relation?.toLowerCase()}>
                {one.relation}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
