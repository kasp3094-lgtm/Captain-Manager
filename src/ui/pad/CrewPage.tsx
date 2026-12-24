/** Everyone aboard: find them by name, job or room, and see what they are doing right now. */
import { useMemo, useState } from 'react';
import { padUi, type CrewCard, type GameControls } from '../state';
import { useStore } from '../store';
import { Portrait } from './Portrait';

export function CrewPage({ game }: { game: GameControls }) {
  const crew = useStore(padUi, (state) => state.crew);
  const [words, setWords] = useState('');
  const [picked, setPicked] = useState<string | null>(null);
  const groups = useMemo(() => {
    const wanted = words.trim().toLowerCase();
    const found = crew.filter((one) =>
      `${one.fullName} ${one.job} ${one.department} ${one.doing}`.toLowerCase().includes(wanted),
    );
    const out = new Map<string, CrewCard[]>();
    for (const one of found) out.set(one.department, [...(out.get(one.department) ?? []), one]);
    return [...out];
  }, [crew, words]);
  const shown = crew.find((one) => one.id === picked) ?? groups[0]?.[1][0];
  return (
    <div className="crew-page">
      <div className="crew-list">
        <label className="search">
          <span className="muted">{crew.length} aboard besides you</span>
          <input
            type="search"
            placeholder="Name, job or room"
            value={words}
            onChange={(event) => setWords(event.target.value)}
          />
        </label>
        <div className="crew-scroll">
          {groups.map(([department, people]) => (
            <section key={department} aria-label={department}>
              <h3>
                {department} <span className="muted">{people.length}</span>
              </h3>
              <ul>
                {people.map((one) => (
                  <li key={one.id}>
                    <button
                      type="button"
                      aria-pressed={one.id === shown?.id}
                      onClick={() => setPicked(one.id)}
                    >
                      <Portrait game={game} id={one.id} />
                      <span>
                        <strong>{one.name}</strong>
                        <small>{one.job}</small>
                      </span>
                      <small className="crew-doing">{one.doing}</small>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ))}
          {groups.length === 0 && <p className="muted">Nobody aboard by that name.</p>}
        </div>
      </div>
      {shown && (
        <article className="crew-card" key={shown.id}>
          <Portrait game={game} id={shown.id} />
          <h2>{shown.fullName}</h2>
          <p>{shown.job}</p>
          <dl>
            <div>
              <dt>Now</dt>
              <dd>{shown.doing}</dd>
            </div>
            <div>
              <dt>Deck</dt>
              <dd>{shown.deck}</dd>
            </div>
            <div>
              <dt>Watch</dt>
              <dd>{shown.watch}</dd>
            </div>
            <div>
              <dt>Department</dt>
              <dd>{shown.department}</dd>
            </div>
            {shown.relation && (
              <div>
                <dt>With you</dt>
                <dd>
                  <span className="relation" data-relation={shown.relation.toLowerCase()}>
                    {shown.relation}
                  </span>
                </dd>
              </div>
            )}
          </dl>
        </article>
      )}
    </div>
  );
}
