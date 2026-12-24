/** The small map in the corner: the deck around the captain (bow to the left), and where that is. */
import type { Ship } from '../../content/ship';
import { Key } from '../icons';
import { gameUi, playerPose } from '../state';
import { useStore } from '../store';
import { DeckPlan, PlayerMarker, RoomNames, Wanted } from './DeckPlan';

/** How much of the deck it shows, in metres. */
const VIEW = { width: 25, height: 14.5 };

export function MiniMap({ ship }: { ship: Ship }) {
  const pose = useStore(playerPose, (state) => state);
  const here = useStore(gameUi, (state) => state.here);
  const goal = useStore(gameUi, (state) => state.objective?.room ?? null);
  const deck = ship.decks.find((one) => one.deck === pose.deck);
  if (!deck) return null;
  const box = `${pose.x - VIEW.width / 2} ${pose.y - VIEW.height / 2} ${VIEW.width} ${VIEW.height}`;
  return (
    <section className="minimap" aria-label="Where you are">
      <svg viewBox={box} aria-hidden="true">
        <DeckPlan ship={ship} deck={deck} currentRoomId={here?.id ?? null} goalRoomId={goal} />
        <RoomNames deck={deck} />
        <Wanted deck={deck} room={goal} />
        <PlayerMarker pose={pose} />
      </svg>
      <footer>
        <div>
          <p className="minimap-room">{here?.name}</p>
          <p className="minimap-deck">
            Deck {pose.deck} · {deck.name}
          </p>
        </div>
        <Key>M</Key>
      </footer>
    </section>
  );
}
