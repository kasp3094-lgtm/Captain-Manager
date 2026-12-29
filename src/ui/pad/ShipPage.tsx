/**
 * Our ship on the tablet, from outside: a model to turn by hand, with what she carries, how it
 * stands and who is on watch there, and what we are out here to do.
 */
import { useLayoutEffect, useRef, useState, type PointerEvent, type WheelEvent } from 'react';
import { vessels } from '../../content/gameContent';
import type { Ship } from '../../content/ship';
import { PART_GROUPS, type PartGroup, type ShipPart } from '../../content/vessels';
import { findRoom } from '../../sim/ship';
import { padUi, shipUi, type CrewCard, type GameControls } from '../state';
import { useStore } from '../store';
import { placeLabels, type Box } from './callouts';

const NAMES: Readonly<Record<PartGroup, string>> = {
  weapons: 'Weapons',
  sensors: 'Sensors',
  drive: 'Power and drive',
  boats: 'Boats',
};
/** Degrees the ship turns for each pixel of the hand's way. */
const TURN = 0.28;
/** How many of those on watch are named. */
const NAMED = 3;

export function ShipPage({ game, ship }: { game: GameControls; ship: Ship }) {
  const { ours, orders } = vessels;
  const [group, setGroup] = useState<PartGroup | null>(null);
  const part = useStore(shipUi, (state) => state.part);
  const mission = useStore(padUi, (state) => state.mission);
  const free = useRef<HTMLDivElement>(null);
  const [room, setRoom] = useState<Box | null>(null);

  // The ship gets the part of the window between the tabs and the panel.
  useLayoutEffect(() => {
    const box = free.current;
    if (!box) return;
    const measure = () => {
      const { left, top, right, bottom } = box.getBoundingClientRect();
      setRoom({ left, top, right, bottom });
      game.frameShip(
        left / innerWidth,
        top / innerHeight,
        right / innerWidth,
        bottom / innerHeight,
      );
    };
    measure();
    const watch = new ResizeObserver(measure);
    watch.observe(box);
    addEventListener('resize', measure);
    return () => {
      watch.disconnect();
      removeEventListener('resize', measure);
    };
  }, [game]);

  const drag = (event: PointerEvent) => {
    if (event.buttons & 1) game.turnShip(event.movementX * TURN, event.movementY * TURN);
  };
  const wheel = (event: WheelEvent) => game.zoomShip(Math.exp(-event.deltaY * 0.0012));
  const choose = (id: string) => game.showPart(id === part ? null : id);
  const shown = (one: ShipPart) => group === null || one.group === group;
  const pick = (next: PartGroup | null) => {
    setGroup(next);
    if (part && next && ours.parts.find((one) => one.id === part)?.group !== next)
      game.showPart(null);
  };

  return (
    <div className="ship-page">
      <div className="ship-free" ref={free}>
        <div
          className="ship-hand"
          onPointerDown={(event) => event.currentTarget.setPointerCapture(event.pointerId)}
          onPointerMove={drag}
          onWheel={wheel}
          onDoubleClick={() => game.showPart(null)}
        />
        <Loading />
        <div className="ship-tools">
          <div className="ship-groups" role="group" aria-label="Show">
            <button type="button" aria-pressed={group === null} onClick={() => pick(null)}>
              Everything
            </button>
            {PART_GROUPS.map((id) => (
              <button
                key={id}
                type="button"
                aria-pressed={group === id}
                onClick={() => pick(id === group ? null : id)}
              >
                {NAMES[id]}
              </button>
            ))}
          </div>
          <p className="ship-hint">Drag to turn her, scroll to come closer</p>
        </div>
      </div>
      <aside className="ship-panel scroll">
        <h2>{ship.name}</h2>
        <p className="muted">{ship.class}</p>
        <section aria-label="Current mission">
          <h3>Current mission</h3>
          {mission && (
            <div className="ship-mission" data-done={mission.done ? '' : undefined}>
              <p className="ship-mission-name">{mission.title}</p>
              <p className="ship-mission-state">{mission.state}</p>
              {!mission.done && <p>{mission.brief}</p>}
            </div>
          )}
          <p className="ship-mission-name">{orders.title}</p>
          <p>{orders.text}</p>
          <p className="ship-next">{orders.next}</p>
        </section>
        {PART_GROUPS.map((id) => (
          <section key={id} aria-label={NAMES[id]} hidden={group !== null && group !== id}>
            <h3>{NAMES[id]}</h3>
            <ul className="ship-parts">
              {ours.parts
                .filter((one) => one.group === id)
                .map((one) => (
                  <PartRow
                    key={one.id}
                    part={one}
                    ship={ship}
                    open={one.id === part}
                    choose={() => choose(one.id)}
                  />
                ))}
            </ul>
          </section>
        ))}
        <section aria-label="The ship">
          <h3>The ship</h3>
          <dl>
            {ours.facts.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </section>
      </aside>
      {room && (
        <Callouts parts={ours.parts.filter(shown)} free={room} chosen={part} choose={choose} />
      )}
    </div>
  );
}

function Loading() {
  const ready = useStore(shipUi, (state) => state.ready);
  return ready ? null : <p className="ship-loading">Fetching the model…</p>;
}

/** A weapon, a sensor, an engine: how it stands, and more about it when it is chosen. */
function PartRow({
  part,
  ship,
  open,
  choose,
}: {
  part: ShipPart;
  ship: Ship;
  open: boolean;
  choose: () => void;
}) {
  const { stock } = part;
  const place = findRoom(ship, part.room);
  return (
    <li>
      <button type="button" aria-expanded={open} onClick={choose}>
        <span className="ship-part-name">{part.name}</span>
        <span className="ship-part-state">{part.state}</span>
        {stock && (
          <span className="ship-stock">
            <span>
              {stock.name} {stock.have.toLocaleString('en')} of {stock.of.toLocaleString('en')}
            </span>
            <span className="ship-stock-bar">
              <span style={{ width: `${(stock.have / stock.of) * 100}%` }} />
            </span>
          </span>
        )}
      </button>
      {open && (
        <div className="ship-part-more">
          <p>{part.about}</p>
          {place && (
            <p className="muted">
              {place.room.name}, deck {place.deck.deck}
            </p>
          )}
          <OnWatch room={part.room} />
        </div>
      )}
    </li>
  );
}

/** Who is there on duty just now. */
function OnWatch({ room }: { room: string }) {
  const crew = useStore(padUi, (state) => state.crew);
  const there = crew.filter(
    (one: CrewCard) => one.place === room && one.doing.startsWith('On duty'),
  );
  if (there.length === 0) return <p className="muted">Nobody on watch there just now</p>;
  const names = there.slice(0, NAMED).map((one) => one.name);
  const more = there.length - names.length;
  return (
    <p className="muted">
      On watch: {names.join(', ')}
      {more > 0 && ` and ${more} more`}
    </p>
  );
}

/** The labels on the ship, each with a line to what it names. */
function Callouts({
  parts,
  free,
  chosen,
  choose,
}: {
  parts: readonly ShipPart[];
  free: Box;
  chosen: string | null;
  choose: (id: string) => void;
}) {
  const marks = useStore(shipUi, (state) => state.marks);
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const known = new Map(parts.map((part) => [part.id, part]));
  // Only what is in the picture; and close to one part, nothing that is behind the hull.
  const shown = marks.filter(({ id, x, y, hidden }) => {
    if (chosen && hidden && id !== chosen) return false;
    const [px, py] = [x * innerWidth, y * innerHeight];
    return known.has(id) && px > free.left && px < free.right && py > free.top && py < free.bottom;
  });
  const anchors = shown.map(({ id, x, y }) => ({
    id,
    x: x * innerWidth,
    y: y * innerHeight,
    // About as wide as its letters are together.
    w: (known.get(id)!.name.length * 0.52 + 1.5) * rem,
    h: 1.9 * rem,
  }));
  const pad = 0.6 * rem;
  const places = placeLabels(anchors, {
    left: free.left + pad,
    top: free.top + pad,
    right: free.right - pad,
    bottom: free.bottom - 5.2 * rem,
  });
  return (
    <div className="ship-marks">
      <svg aria-hidden="true">
        {places.map(({ id, from }, i) => {
          const { x, y } = anchors[i]!;
          return (
            <g key={id} data-hidden={shown[i]!.hidden ? '' : undefined}>
              <line x1={from[0]} y1={from[1]} x2={x} y2={y} />
              <circle cx={x} cy={y} r={3.5} />
            </g>
          );
        })}
      </svg>
      {places.map(({ id, left, top }, i) => (
        <button
          key={id}
          type="button"
          tabIndex={-1}
          aria-pressed={id === chosen}
          data-hidden={shown[i]!.hidden ? '' : undefined}
          style={{
            translate: `${left}px ${top}px`,
            width: anchors[i]!.w,
            height: anchors[i]!.h,
          }}
          onClick={() => choose(id)}
        >
          {known.get(id)!.name}
        </button>
      ))}
    </div>
  );
}
