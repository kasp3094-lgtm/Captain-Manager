/**
 * What lies over the opening film: a dark band above and below, what is written over the picture, the
 * canvas its chart and its orders are drawn on (src/render/displays/sheets.ts), and the way out of it.
 */
import { useEffect, useRef } from 'react';
import { Key } from './icons';
import { filmUi, type GameControls } from './state';
import { useStore } from './store';
import { Waiting } from './Waiting';

export function FilmView({ game }: { game: GameControls }) {
  const { line, sheet, waiting } = useStore(filmUi, (state) => state);
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    game.showSheet(canvas.current);
    return () => game.showSheet(null);
  }, [game]);
  return (
    <div className="film" data-testid="film" role="region" aria-label="Opening film">
      <div className="film-sheet" data-on={sheet ? '' : undefined}>
        <canvas ref={canvas} role="img" aria-label={sheet?.text ?? ''} />
      </div>
      <div className="film-band" />
      <div className="film-band" />
      {line && (
        <p
          className="film-line"
          key={line.key}
          role="status"
          // It comes and goes with the film, also when that is entered in the middle of a line.
          style={{ animationDuration: `${line.seconds}s`, animationDelay: `${-line.since}s` }}
        >
          {line.text}
        </p>
      )}
      <button type="button" className="film-skip" onClick={game.skipFilm}>
        <Key>Space</Key> Skip
      </button>
      {waiting && <Waiting />}
    </div>
  );
}
