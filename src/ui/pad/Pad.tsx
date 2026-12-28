/**
 * The captain's tablet: the ship's plans with everyone on them, the ship from outside, how things
 * stand, who is aboard and what has happened. The game waits while it is open.
 */
import type { ReactNode } from 'react';
import type { Ship } from '../../content/ship';
import { Icon, Key, type IconName } from '../icons';
import { PAD_TABS, gameUi, type GameControls, type PadTab } from '../state';
import { useStore } from '../store';
import { CrewPage } from './CrewPage';
import { LogPage } from './LogPage';
import { MapPage } from './MapPage';
import { ShipPage } from './ShipPage';
import { StatusPage } from './StatusPage';

const NAMES: Readonly<Record<PadTab, string>> = {
  map: 'Ship map',
  ship: 'The ship',
  status: 'How we stand',
  crew: 'Crew',
  log: 'Log',
};
const ICONS: Readonly<Record<PadTab, IconName>> = {
  map: 'map',
  ship: 'ship',
  status: 'status',
  crew: 'crew',
  log: 'log',
};

export function Pad({ game, ship }: { game: GameControls; ship: Ship }) {
  const tab = useStore(gameUi, (state) => state.tab);
  const time = useStore(gameUi, (state) => state.time);
  const day = useStore(gameUi, (state) => state.day);
  const pages: Readonly<Record<PadTab, ReactNode>> = {
    map: <MapPage ship={ship} />,
    ship: <ShipPage game={game} ship={ship} />,
    status: <StatusPage game={game} />,
    crew: <CrewPage game={game} />,
    log: <LogPage />,
  };
  return (
    <div className="pad-back" data-page={tab}>
      <div className="pad" role="dialog" aria-modal="true" aria-label={NAMES[tab]}>
        <nav className="pad-tabs" role="tablist" aria-label="Pages">
          <p className="pad-ship">
            {ship.name}
            <small>
              Day {day + 1}, {time}
            </small>
          </p>
          {PAD_TABS.map((id) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={id === tab}
              onClick={() => game.openPad(id)}
            >
              <Icon name={ICONS[id]} /> {NAMES[id]}
            </button>
          ))}
          <button type="button" className="pad-close" onClick={game.closePad}>
            <Icon name="close" /> Put away <Key>Tab</Key>
          </button>
        </nav>
        <main className="pad-page" data-page={tab}>
          {pages[tab]}
        </main>
      </div>
    </div>
  );
}
