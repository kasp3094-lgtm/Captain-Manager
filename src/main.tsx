/**
 * Entry point (loaded by index.html). Reads the URL parameters and shows the interface at once,
 * on its loading screen, while the Game fetches the ship and its crew; hands the two to each
 * other when they are there. If the 3D view can't start, shows an error instead.
 */
import { StrictMode, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import {
  balance,
  crew,
  dialog,
  displays,
  events,
  film,
  ship,
  sounds,
  vessels,
} from './content/gameContent';
import { Game } from './play/game';
import { parseLaunchParams } from './play/params';
import { App } from './ui/App';
import { FatalError } from './ui/Menus';
import './ui/styles/index.css';

const params = parseLaunchParams(window.location.search);
const canvas = document.getElementById('game-canvas');
const uiRoot = document.getElementById('ui-root');
if (!(canvas instanceof HTMLCanvasElement) || !uiRoot) {
  throw new Error('index.html must contain #game-canvas and #ui-root');
}
const root = createRoot(uiRoot);
const show = (page: ReactNode) => root.render(<StrictMode>{page}</StrictMode>);

show(<App game={null} params={params} ship={ship} captain={crew.captain} />);
try {
  const game = await Game.load(canvas, params, {
    balance,
    ship,
    sounds,
    vessels,
    displays,
    crew,
    film,
    dialog,
    events,
  });
  show(<App game={game} params={params} ship={ship} captain={crew.captain} />);
} catch (error) {
  console.error(error);
  const graphics = document.createElement('canvas').getContext('webgl2') !== null;
  show(
    <FatalError
      message={error instanceof Error ? error.message : String(error)}
      graphics={graphics}
    />,
  );
}
