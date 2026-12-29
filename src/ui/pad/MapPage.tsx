/**
 * The ship map: one deck at a time, every room by name, everyone aboard as a dot where they are
 * now, the captain, and where the captain is wanted. Pointing at a room says what it is and who
 * is in it.
 */
import { useMemo, useState } from 'react';
import type { Room, Ship } from '../../content/ship';
import { DeckPlan, PlaceSymbol, PlayerMarker, RoomNames, Wanted } from '../map/DeckPlan';
import { gameUi, padUi, playerPose, type CrewCard } from '../state';
import { useStore } from '../store';

export const ROOM_KINDS: Readonly<Record<Room['type'], string>> = {
  command: 'Command',
  habitation: 'Living',
  berthing: 'Bunks',
  medical: 'Medical',
  weapons: 'Weapons',
  engineering: 'Engineering',
  stores: 'Stores',
  passage: 'Passage',
  tank: 'Tanks',
};

export function MapPage({ ship }: { ship: Ship }) {
  const pose = useStore(playerPose, (state) => state);
  const here = useStore(gameUi, (state) => state.here);
  const goal = useStore(gameUi, (state) => state.objective?.room ?? null);
  const crew = useStore(padUi, (state) => state.crew);
  const [level, setLevel] = useState(pose.deck);
  const [picked, setPicked] = useState<Room | null>(null);
  const deck = ship.decks.find((one) => one.deck === level) ?? ship.decks[0]!;
  const box = useMemo(() => frameOf(ship), [ship]);
  const goalDeck = ship.decks.find((one) => one.rooms.some((room) => room.id === goal))?.deck;
  const room = picked ?? deck.rooms.find((one) => one.id === here?.id) ?? null;
  const inside = room ? crew.filter((one) => one.place === room.id) : [];
  return (
    <>
      <div className="decks" role="tablist" aria-label="Decks">
        {ship.decks.map((one) => (
          <button
            key={one.deck}
            type="button"
            role="tab"
            aria-selected={one.deck === deck.deck}
            onClick={() => {
              setLevel(one.deck);
              setPicked(null);
            }}
          >
            <strong>Deck {one.deck}</strong> {one.name}
            {one.deck === pose.deck && <span className="here-dot" title="You are on this deck" />}
            {one.deck === goalDeck && <span className="goal-dot" title="You are wanted here" />}
          </button>
        ))}
      </div>
      <svg
        className="map"
        viewBox={box}
        role="img"
        aria-label={`Plan of deck ${deck.deck}, ${deck.name}`}
      >
        <DeckPlan
          ship={ship}
          deck={deck}
          currentRoomId={here?.id ?? null}
          goalRoomId={goal}
          onHover={setPicked}
        />
        {crew
          .filter((one) => one.deck === deck.deck)
          .map((one) => (
            <circle
              key={one.id}
              className="map-crew"
              data-asleep={one.asleep ? '' : undefined}
              cx={one.x}
              cy={one.y}
              r={0.27}
            />
          ))}
        <RoomNames deck={deck} />
        <Wanted deck={deck} room={goal} />
        {deck.deck === pose.deck && <PlayerMarker pose={pose} />}
      </svg>
      <div className="map-foot">
        <div className="map-room-info" aria-live="polite">
          {room ? (
            <>
              <h3>
                <svg className="room-symbol" viewBox="0 0 24 24" aria-hidden="true">
                  <PlaceSymbol place={room.id} x={12} y={12} size={24} />
                </svg>
                {room.name}
                {room.id === here?.id && <span className="tag">You are here</span>}
                {room.id === goal && <span className="tag wanted">You are wanted here</span>}
              </h3>
              <p className="muted">
                {ROOM_KINDS[room.type]} · {room.code}
                {room.racks &&
                  ` · ${bunks(room.racks)}${room.hotRacked ? ', shared by watch' : ''}`}
              </p>
              {room.has.length > 0 && <p className="muted">{room.has.join(' · ')}</p>}
              <p>{whoIsIn(inside, room.id === here?.id)}</p>
            </>
          ) : (
            <p className="muted">Point at a room to see what it is and who is in it.</p>
          )}
        </div>
        <ul className="legend" aria-label="Legend">
          <li>
            <svg viewBox="-1.1 -1.1 2.2 2.2">
              <path className="map-player-arrow" d="M0 -0.9 L0.62 0.62 L0 0.28 L-0.62 0.62 Z" />
            </svg>
            You
          </li>
          <li>
            <svg viewBox="-1 -1 2 2">
              <circle className="map-crew" r="0.45" />
            </svg>
            Crew
          </li>
          <li>
            <svg viewBox="-1 -1 2 2">
              <circle className="map-crew" data-asleep="" r="0.45" />
            </svg>
            Asleep
          </li>
          <li>
            <svg viewBox="-1 -1 2 2">
              <PlaceSymbol place={ship.shafts[0]!.id} x={0} y={0} size={1.8} />
            </svg>
            Stairs, lift
          </li>
          <li className="legend-way">◂ Bow · Stern ▸</li>
        </ul>
      </div>
    </>
  );
}

const bunks = (many: number) => (many === 1 ? '1 bunk' : `${many} bunks`);

function whoIsIn(crew: readonly CrewCard[], here: boolean): string {
  if (crew.length === 0) return here ? 'Nobody else is here.' : 'Nobody is in there.';
  const names = crew.slice(0, 6).map((one) => one.name);
  const more = crew.length - names.length;
  return more > 0 ? `${names.join(', ')} and ${more} more` : names.join(', ');
}

/** How much of the ship shows round her rooms, in metres: ahead and astern, and to either side. Her bow and
 * her drives run out of the picture; with all of her in it, nobody could read the rooms' names. */
const ROUND = [6, 10.5] as const;

/** The same frame for every deck, so they lie on top of each other when switching. */
function frameOf(ship: Ship): string {
  const rooms = ship.decks.flatMap((deck) => deck.rooms.map(({ rect }) => rect));
  const left = Math.min(...rooms.map(([x]) => x)) - ROUND[0];
  const top = Math.min(...rooms.map(([, y]) => y)) - ROUND[1];
  const right = Math.max(...rooms.map(([x, , width]) => x + width)) + ROUND[0];
  const bottom = Math.max(...rooms.map(([, y, , height]) => y + height)) + ROUND[1];
  return `${left} ${top} ${right - left} ${bottom - top}`;
}
