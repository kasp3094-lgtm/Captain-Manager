/**
 * The interface laid over the 3D view. Shows what fits what the game is doing: loading, the
 * title screen, the file a new captain fills in, the opening film, the HUD while walking about, a scene
 * with its choices, the captain's tablet or the pause menu. `?noui` hides it all (clean pictures); `?debug` adds the debug panel.
 */
import { useEffect } from 'react';
import type { CaptainContent } from '../content/captain';
import type { Ship } from '../content/ship';
import type { LaunchParams } from '../play/params';
import { settings } from '../play/settings';
import { DebugPanel } from './DebugPanel';
import { FileView } from './FileView';
import { FilmView } from './FilmView';
import { Hud } from './Hud';
import { LoadingScreen, PauseMenu, TitleScreen } from './Menus';
import { Pad } from './pad/Pad';
import { SceneView } from './SceneView';
import { gameUi, type GameControls } from './state';
import { useStore } from './store';

interface AppProps {
  /** Null while the ship is still being fetched. */
  readonly game: GameControls | null;
  readonly params: LaunchParams;
  readonly ship: Ship;
  readonly captain: CaptainContent;
}

export function App({ game, params, ship, captain }: AppProps) {
  const mode = useStore(gameUi, (state) => state.mode);
  const fading = useStore(gameUi, (state) => state.fading);
  const text = useStore(settings, (state) => state.text);
  useEffect(() => {
    document.documentElement.style.setProperty('--text', String(text));
  }, [text]);
  if (!params.showUi) return null;
  if (!game || mode === 'loading')
    return params.autostart ? <Waiting /> : <LoadingScreen ship={ship} />;
  return (
    <>
      {mode === 'playing' && !fading && <Hud ship={ship} game={game} />}
      {mode === 'title' && !fading && <TitleScreen game={game} ship={ship} />}
      {mode === 'file' && !fading && <FileView game={game} captain={captain} ship={ship} />}
      {mode === 'film' && !fading && <FilmView game={game} />}
      {mode === 'pad' && <Pad game={game} ship={ship} />}
      {mode === 'event' && <SceneView game={game} />}
      {mode === 'paused' && <PauseMenu game={game} />}
      {fading && mode !== 'event' && <Waiting />}
      {params.debug && <DebugPanel />}
    </>
  );
}

/** On the dark screen between two places: only shows when it takes a while. */
export function Waiting() {
  return (
    <div className="waiting" role="status" aria-label="Loading">
      <span />
      <span />
      <span />
    </div>
  );
}
