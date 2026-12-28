/**
 * The title screen, over a live view of the bridge; the loading screen; the pause menu; and the
 * message shown when the 3D view can't start. The menus share their pages: saved games, settings
 * and the controls.
 */
import { useState, type ReactNode } from 'react';
import type { Ship } from '../content/ship';
import { latestSave } from '../saveSlots';
import { Icon, Key } from './icons';
import { SaveSlots, describeSave } from './SaveSlots';
import { SettingsPage } from './SettingsPage';
import { eventUi, gameUi, savesUi, type GameControls } from './state';
import { useStore } from './store';

type Page = 'main' | 'load' | 'save' | 'settings' | 'controls';

const PAGES: Record<Exclude<Page, 'main'>, string> = {
  load: 'Load game',
  save: 'Save game',
  settings: 'Settings',
  controls: 'Controls',
};

export function LoadingScreen({ ship }: { ship: Ship }) {
  const loading = useStore(gameUi, (state) => state.loading);
  return (
    <div className="loading">
      <Name ship={ship} />
      <div className="loading-bar" role="progressbar" aria-valuenow={Math.round(loading * 100)}>
        <span style={{ scale: `${loading} 1` }} />
      </div>
      <p className="muted">{loading < 0.44 ? 'Fetching the ship' : 'Waking the crew'}</p>
    </div>
  );
}

function Name({ ship }: { ship: Ship }) {
  return (
    <div className="name">
      <p className="eyebrow">{ship.name}</p>
      <h1>Captain Manager</h1>
      <p className="tagline">Everyone on this ship looks at you.</p>
    </div>
  );
}

export function TitleScreen({ game, ship }: { game: GameControls; ship: Ship }) {
  const slots = useStore(savesUi, (state) => state.slots);
  const [page, setPage] = useState<Page>('main');
  const latest = latestSave(slots);
  return (
    <div className="menu title-screen">
      <div className="menu-side" role="dialog" aria-label="Captain Manager">
        <Name ship={ship} />
        {page === 'main' ? (
          <nav className="menu-list">
            {latest && (
              <Item primary onPick={() => game.loadGame(latest.slot)} note={describeSave(latest)}>
                Continue
              </Item>
            )}
            <Item primary={!latest} onPick={game.newGame}>
              New game
            </Item>
            {latest && <Item onPick={() => setPage('load')}>Load game</Item>}
            {latest && <Item onPick={game.watchFilm}>Opening film</Item>}
            <Item onPick={() => setPage('settings')}>Settings</Item>
            <Item onPick={() => setPage('controls')}>Controls</Item>
          </nav>
        ) : (
          <SubPage page={page} game={game} onBack={() => setPage('main')} />
        )}
      </div>
      {page === 'main' &&
        (window.matchMedia('(any-pointer: fine)').matches ? (
          <p className="menu-foot">
            Early version: walk the ship, meet the crew, answer the first distress call.
          </p>
        ) : (
          // A phone or a tablet: there is nothing to walk or look round with.
          <p className="menu-foot urgent">
            To walk the ship you need a computer with a mouse and a keyboard.
          </p>
        ))}
    </div>
  );
}

export function PauseMenu({ game }: { game: GameControls }) {
  const [page, setPage] = useState<Page>('main');
  const here = useStore(gameUi, (state) => state.here);
  const time = useStore(gameUi, (state) => state.time);
  const day = useStore(gameUi, (state) => state.day);
  const objective = useStore(gameUi, (state) => state.objective);
  const scene = useStore(eventUi, (state) => state.title);
  return (
    <div className="menu pause">
      <div className="menu-side" role="dialog" aria-label="Paused">
        <div className="name small">
          <p className="eyebrow">Paused</p>
          <h1>{here?.name}</h1>
          <p className="tagline">
            Day {day + 1}, {time} · Deck {here?.deck}
          </p>
        </div>
        {page === 'main' ? (
          <nav className="menu-list">
            <Item primary onPick={game.resume}>
              Resume
            </Item>
            <Item onPick={() => setPage('save')} disabled={scene !== ''}>
              Save game
            </Item>
            <Item onPick={() => setPage('load')}>Load game</Item>
            <Item onPick={() => setPage('settings')}>Settings</Item>
            <Item onPick={() => setPage('controls')}>Controls</Item>
            <Item onPick={game.toTitle}>Save and leave to the title screen</Item>
          </nav>
        ) : (
          <SubPage page={page} game={game} onBack={() => setPage('main')} />
        )}
      </div>
      {objective && page === 'main' && (
        <p className="menu-foot">
          <Icon name="goal" /> {objective.text}
        </p>
      )}
    </div>
  );
}

function Item({
  children,
  note,
  primary = false,
  disabled = false,
  onPick,
}: {
  children: ReactNode;
  note?: string;
  primary?: boolean;
  disabled?: boolean;
  onPick: () => void;
}) {
  return (
    <button
      type="button"
      className={primary ? 'item primary' : 'item'}
      onClick={onPick}
      disabled={disabled}
      autoFocus={primary}
    >
      {children}
      {note && <small>{note}</small>}
    </button>
  );
}

function SubPage({
  page,
  game,
  onBack,
}: {
  page: Exclude<Page, 'main'>;
  game: GameControls;
  onBack: () => void;
}) {
  return (
    <section className="sub" aria-label={PAGES[page]}>
      <header>
        <button type="button" className="back" onClick={onBack} aria-label="Back">
          <Icon name="back" />
        </button>
        <h2>{PAGES[page]}</h2>
      </header>
      {(page === 'load' || page === 'save') && <SaveSlots purpose={page} game={game} />}
      {page === 'settings' && <SettingsPage />}
      {page === 'controls' && <Controls />}
    </section>
  );
}

const CONTROLS: readonly (readonly [string, readonly string[]])[] = [
  ['Walk', ['W', 'A', 'S', 'D']],
  ['Look around', ['Mouse']],
  ['Hurry', ['Shift']],
  ['Talk to someone', ['E']],
  ['Your tablet: map, status, crew, log', ['Tab']],
  ['Ship map', ['M']],
  ['In the lift: pick a deck', ['1', '–', '4']],
  ['In a scene: go on', ['Space']],
  ['In a scene: pick an answer', ['1', '–', '9']],
  ['Pause, save, settings', ['Esc']],
];

function Controls() {
  return (
    <dl className="controls">
      {CONTROLS.map(([what, keys]) => (
        <div key={what}>
          <dt>{what}</dt>
          <dd>{keys.map((key) => (key === '–' ? ' – ' : <Key key={key}>{key}</Key>))}</dd>
        </div>
      ))}
    </dl>
  );
}

/** Instead of the game, when it can't start: no 3D graphics, or a file that didn't arrive. */
export function FatalError({ message, graphics }: { message: string; graphics: boolean }) {
  return (
    <div className="loading" role="alert">
      <div className="name">
        <p className="eyebrow">Captain Manager</p>
        <h1>The ship won’t start</h1>
        <p className="tagline">
          {graphics
            ? 'Something didn’t arrive. Check your connection, then try again.'
            : 'This needs a browser with WebGL 2: a current Chrome, Edge, Firefox or Safari, with graphics acceleration switched on.'}
        </p>
      </div>
      <button type="button" className="button primary" onClick={() => window.location.reload()}>
        Try again
      </button>
      <p className="muted">{message}</p>
    </div>
  );
}
