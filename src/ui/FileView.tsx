/**
 * The file a new captain fills in before the game begins, on a console of the Navy's personnel office: a
 * name, a gender and a background. Beside it the record says what the background is about, which traits it
 * leaves behind and what each of them does, and where the captain is sent.
 */
import { useEffect, useId, useRef, useState } from 'react';
import type { CaptainContent } from '../content/captain';
import type { Ship } from '../content/ship';
import { nameProblem, tidyName } from '../sim/captain';
import type { GameControls } from './state';
import { Traits } from './Traits';

/** One of a list, but not the one there is. */
function another<T>(list: readonly T[], not?: T): T {
  const others = list.filter((one) => one !== not);
  return others[Math.floor(Math.random() * others.length)] ?? list[0]!;
}

export function FileView({
  game,
  captain,
  ship,
}: {
  game: GameControls;
  captain: CaptainContent;
  ship: Ship;
}) {
  const { genders, names, rank, office, assignment } = captain;
  const [backgrounds] = useState(() => game.backgrounds());
  const [gender, setGender] = useState(genders[0]!.id);
  const [given, setGiven] = useState(() => another(names.given[gender]!));
  const [family, setFamily] = useState(() => another(names.family));
  /** The given name is one the file has suggested: it changes with the gender. */
  const [suggested, setSuggested] = useState(true);
  const [chosen, setChosen] = useState(backgrounds[0]!.id);
  const fields = useRef<HTMLFieldSetElement>(null);
  const id = useId();
  const record = backgrounds.find((one) => one.id === chosen)!;
  const problems = [nameProblem(given), nameProblem(family)];

  useEffect(() => {
    const onKey = ({ target, code, ctrlKey, metaKey, altKey }: KeyboardEvent) => {
      if (ctrlKey || metaKey || altKey) return;
      if (code === 'Escape') game.closeFile();
      // A number typed into a name is no choice.
      if (target instanceof HTMLInputElement && target.type === 'text') return;
      const digit = Number(/^(?:Digit|Numpad)([1-9])$/.exec(code)?.[1] ?? 0);
      const background = backgrounds[digit - 1];
      if (background) setChosen(background.id);
    };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
  }, [game, backgrounds]);

  const suggest = (of: string) => {
    setGiven(another(names.given[of]!, given));
    setSuggested(true);
  };
  const take = () => {
    const wrong = problems.findIndex((problem) => problem !== null);
    if (wrong >= 0) fields.current?.querySelectorAll('input')[wrong]?.focus();
    else
      game.takeCommand({
        given: tidyName(given),
        family: tidyName(family),
        gender,
        background: chosen,
      });
  };

  return (
    <div className="file console" role="dialog" aria-label="The captain's file" data-testid="file">
      <header>
        <p>{office}</p>
        <p>Commanding officer, {ship.name}</p>
      </header>

      <section className="file-form">
        <h1>
          {rank} {tidyName(given)} {tidyName(family)}
        </h1>

        <fieldset ref={fields}>
          <legend>Name</legend>
          <div className="file-names">
            <label>
              <small>First name</small>
              <input
                type="text"
                value={given}
                spellCheck={false}
                autoComplete="off"
                aria-invalid={problems[0] !== null}
                aria-describedby={`${id}p`}
                onChange={(event) => {
                  setGiven(event.target.value);
                  setSuggested(false);
                }}
              />
            </label>
            <label>
              <small>Last name</small>
              <input
                type="text"
                value={family}
                spellCheck={false}
                autoComplete="off"
                aria-invalid={problems[1] !== null}
                aria-describedby={`${id}p`}
                onChange={(event) => setFamily(event.target.value)}
              />
            </label>
            <button
              type="button"
              className="file-suggest"
              onClick={() => {
                suggest(gender);
                setFamily(another(names.family, family));
              }}
            >
              Another name
            </button>
          </div>
          <p className="file-problem" id={`${id}p`} role="status">
            {problems[0] ?? problems[1]}
          </p>
        </fieldset>

        <fieldset>
          <legend>Gender</legend>
          <div className="file-genders">
            {genders.map(({ id: of, name, sir, they }) => (
              <label key={of}>
                <input
                  type="radio"
                  name={`${id}g`}
                  checked={of === gender}
                  onChange={() => {
                    setGender(of);
                    if (suggested) suggest(of);
                  }}
                />
                {name}
                <small>
                  “Aye, {sir}.” · {they}
                </small>
              </label>
            ))}
          </div>
        </fieldset>

        <fieldset>
          <legend>Background</legend>
          <div className="file-backgrounds">
            {backgrounds.map(({ id: of, name, service }, i) => (
              <label key={of}>
                <input
                  type="radio"
                  name={`${id}b`}
                  checked={of === chosen}
                  onChange={() => setChosen(of)}
                />
                <b>{i + 1}</b>
                <span>{name}</span>
                <small>{service}</small>
              </label>
            ))}
          </div>
        </fieldset>
      </section>

      <section className="file-record" aria-live="polite" aria-label="Record">
        <div key={record.id}>
          <h1>{record.name}</h1>
          <p className="file-text">{record.text}</p>
          <h2>What it has made of you</h2>
          <Traits traits={record.traits} />
          <h2>Word aboard</h2>
          <blockquote>
            “{record.word.says}” <small>{record.word.by}</small>
          </blockquote>
        </div>
        <div>
          <h2>Assignment</h2>
          <dl>
            {assignment.map(([what, text]) => (
              <div key={what}>
                <dt>{what}</dt>
                <dd>{text.replace('{ship}', ship.name)}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <footer>
        <button type="button" className="decision-back" onClick={game.closeFile}>
          <b>Esc</b> Back
        </button>
        <button type="button" className="console-go" onClick={take}>
          Take command
        </button>
      </footer>
    </div>
  );
}
