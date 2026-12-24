/**
 * Draws one deck as SVG, in deck-plan metres: hull, rooms coloured by what they are for, doors,
 * stairs and the lift; the rooms' names; and the captain's marker and the sign over the room they
 * are wanted in. The small map and the tablet's map share it; each sets its own viewBox.
 */
import { memo } from 'react';
import { symbolOf } from '../../content/gameContent';
import type { Deck, Room, Shaft, Ship } from '../../content/ship';
import { shaftsOnDeck } from '../../sim/ship';
import type { PlayerPose } from '../state';
import { LINE_HEIGHT, placeLabel } from './labels';

/** How large a room's symbol is, in metres on the plan. */
const SYMBOL = 1.7;

interface DeckPlanProps {
  readonly ship: Ship;
  readonly deck: Deck;
  /** The room the captain is in, and the one they are wanted in. */
  readonly currentRoomId: string | null;
  readonly goalRoomId: string | null;
  /** Reports which room the pointer is over. */
  readonly onHover?: (room: Room | null) => void;
}

/** Memoised: the small map draws again every frame the captain moves, but the deck rarely changes. */
export const DeckPlan = memo(function DeckPlan({
  ship,
  deck,
  currentRoomId,
  goalRoomId,
  onHover,
}: DeckPlanProps) {
  return (
    <g>
      <polygon className="map-hull" points={deck.hull.map(([x, y]) => `${x},${y}`).join(' ')} />
      {deck.rooms.map((room) => {
        const [x, y, width, height] = room.rect;
        const gap = room.type === 'passage' ? 0 : 0.09;
        return (
          <rect
            key={room.id}
            className="map-room"
            data-type={room.type}
            data-here={room.id === currentRoomId ? '' : undefined}
            data-goal={room.id === goalRoomId ? '' : undefined}
            x={x + gap}
            y={y + gap}
            width={width - gap * 2}
            height={height - gap * 2}
            rx={0.28}
            onMouseEnter={onHover && (() => onHover(room))}
            onMouseLeave={onHover && (() => onHover(null))}
          />
        );
      })}
      {shaftsOnDeck(ship, deck.deck).map((shaft) => (
        <ShaftMark key={shaft.id} shaft={shaft} />
      ))}
      {deck.rooms.flatMap((room) =>
        room.doors.map(([x, y, width = 1.1], index) => (
          <DoorMark key={`${room.id}-${index}`} room={room} x={x} y={y} width={width} />
        )),
      )}
    </g>
  );
});

/** The rooms' names: drawn last, so that nobody stands on them. */
export const RoomNames = memo(function RoomNames({ deck }: { deck: Deck }) {
  return (
    <g>
      {deck.rooms.map((room) => (
        <RoomLabel key={room.id} room={room} />
      ))}
    </g>
  );
});

/** The captain: an arrow with a faint cone of view, turned the way they face. */
export function PlayerMarker({ pose }: { pose: PlayerPose }) {
  return (
    <g className="map-player" transform={`translate(${pose.x} ${pose.y}) rotate(${pose.yaw})`}>
      <path className="map-player-cone" d="M0 0 L-2.47 -2.47 A3.5 3.5 0 0 1 2.47 -2.47 Z" />
      <path className="map-player-arrow" d="M0 -0.9 L0.62 0.62 L0 0.28 L-0.62 0.62 Z" />
    </g>
  );
}

/** The sign over the room the captain is wanted in. */
export function Wanted({ deck, room }: { deck: Deck; room: string | null }) {
  const found = deck.rooms.find((one) => one.id === room);
  if (!found) return null;
  const [x, y, width] = found.rect;
  return (
    <g className="map-goal" transform={`translate(${x + width / 2} ${y + 0.95})`}>
      <path d="M0 -0.75 0.75 0 0 0.75 -0.75 0Z" />
    </g>
  );
}

/** A door: a gap in the wall, along whichever edge of the room it is in. */
function DoorMark({ room, x, y, width }: { room: Room; x: number; y: number; width: number }) {
  const [left, , wide] = room.rect;
  const onSide = Math.abs(x - left) < 1e-6 || Math.abs(x - (left + wide)) < 1e-6;
  const half = width / 2;
  return onSide ? (
    <line className="map-door" x1={x} y1={y - half} x2={x} y2={y + half} />
  ) : (
    <line className="map-door" x1={x - half} y1={y} x2={x + half} y2={y} />
  );
}

/** Stairs or the lift, marked with the same symbol as its sign aboard. */
function ShaftMark({ shaft }: { shaft: Shaft }) {
  const [x, y, width, height] = shaft.rect;
  return (
    <g className="map-shaft" data-type={shaft.type}>
      <rect x={x + 0.06} y={y} width={width - 0.12} height={height} rx={0.2} />
      <PlaceSymbol
        place={shaft.id}
        x={x + width / 2}
        y={y + Math.min(height, 2.4) / 2}
        size={Math.min(width - 0.4, 1.6)}
      />
    </g>
  );
}

/** The symbol of a room, a stairwell or the lift: the one on its lit sign aboard. */
export function PlaceSymbol({
  place,
  x,
  y,
  size,
}: {
  place: string;
  x: number;
  y: number;
  size: number;
}) {
  const symbol = symbolOf(place);
  if (!symbol) return null;
  const scale = size / 24;
  return (
    <g
      className="map-symbol"
      transform={`translate(${x - size / 2} ${y - size / 2}) scale(${scale})`}
    >
      {symbol.line && <path className="map-symbol-line" d={symbol.line} />}
      {symbol.fill && <path className="map-symbol-fill" d={symbol.fill} />}
    </g>
  );
}

/** A room's name, sized to fit inside it, under its symbol; either is left out if it can't fit. */
function RoomLabel({ room }: { room: Room }) {
  if (room.type === 'passage') return null;
  const [x, y, width, depth] = room.rect;
  const icon = symbolOf(room.id) ? Math.min(SYMBOL, width - 0.5) : 0;
  const label = placeLabel(room.short ?? room.name, [x, y, width, depth - icon]);
  if (!label)
    return <PlaceSymbol place={room.id} x={x + width / 2} y={y + depth / 2} size={icon} />;
  const lineStep = label.size * LINE_HEIGHT;
  const height = label.lines.length * lineStep;
  const top = y + (depth - height - icon) / 2;
  return (
    <>
      <PlaceSymbol place={room.id} x={label.x} y={top + icon / 2} size={icon} />
      <text className="map-label" data-type={room.type} fontSize={label.size} textAnchor="middle">
        {label.lines.map((line, index) => (
          <tspan
            key={index}
            x={label.x}
            y={top + icon + (index + 0.5) * lineStep}
            dominantBaseline="central"
          >
            {line}
          </tspan>
        ))}
      </text>
    </>
  );
}
