/**
 * What shows while the captain walks the ship or sits in their chair: where they are wanted and the way
 * there, the time, whom they could talk to, what the crew say, the lift's decks, and a small map; and what
 * a display is about that they take a closer look at.
 */
import { useEffect, useState, type CSSProperties } from 'react';
import type { Ship } from '../content/ship';
import { settings } from '../play/settings';
import { Icon, Key } from './icons';
import { MiniMap } from './map/MiniMap';
import { gameUi, marker, speech, type DisplayView, type GameControls, type Here } from './state';
import { useStore } from './store';

export function Hud({ ship, game }: { ship: Ship; game: GameControls }) {
  const map = useStore(settings, (state) => state.map);
  const display = useStore(gameUi, (state) => state.display);
  if (display)
    return (
      <div className="hud" data-closer="">
        <DisplayCaption display={display} key={display.number} />
        <Speech />
        <Call />
      </div>
    );
  return (
    <div className="hud">
      <Marker />
      <Reticle />
      <Prompt />
      <Speech />
      <div className="hud-left">
        <ObjectiveCard />
      </div>
      <Clock />
      <Call />
      <RoomTitle />
      <LiftPanel ship={ship} game={game} />
      <div className="hud-bottom">
        {map ? <MiniMap ship={ship} /> : <span />}
        <Hints />
      </div>
      <Toast />
      <ClickToLook />
    </div>
  );
}

/** The dot in the middle of the picture: it opens up when there is something to do. */
function Reticle() {
  const target = useStore(gameUi, (state) => state.target);
  return <div className="reticle" data-on={target ? '' : undefined} />;
}

function ObjectiveCard() {
  const objective = useStore(gameUi, (state) => state.objective);
  if (!objective) return null;
  return (
    <section className="objective" data-testid="objective" key={objective.room}>
      <Icon name="goal" size="1.5em" />
      <div>
        <p className="eyebrow">Your orders</p>
        <p className="objective-text">{objective.text}</p>
        <p className="objective-where">{objective.where}</p>
        {objective.hint && (
          <p className="objective-hint">
            <Icon name="stairs" /> {objective.hint}
          </p>
        )}
      </div>
    </section>
  );
}

/** The time of day aboard, and the day. */
function Clock() {
  const time = useStore(gameUi, (state) => state.time);
  const day = useStore(gameUi, (state) => state.day);
  if (!time) return null;
  return (
    <div className="clock">
      <span className="clock-time" data-testid="ship-time" title="Ship's time">
        {time}
      </span>
      <span className="clock-day">
        Day {day + 1} · {partOfDay(time)}
      </span>
    </div>
  );
}

function partOfDay(time: string): string {
  const hour = Number(time.slice(0, 2));
  if (hour < 5) return 'night watch';
  if (hour < 12) return 'morning';
  if (hour < 17) return 'afternoon';
  return hour < 22 ? 'evening' : 'night watch';
}

/** A ship-wide call. */
function Call() {
  const call = useStore(gameUi, (state) => state.call);
  if (!call) return null;
  return (
    <div className="ship-call" key={call.key} role="alert">
      <Icon name="call" size="1.7em" />
      <div>
        <p className="eyebrow">Ship-wide call</p>
        <p className="ship-call-text">“{call.text}”</p>
      </div>
    </div>
  );
}

/** The name of the room the captain walks into, for a moment. */
function RoomTitle() {
  const here = useStore(gameUi, (state) => state.here);
  const [shown, setShown] = useState<Here | null>(null);
  useEffect(() => {
    if (!here || !here.code || here.id.startsWith('passage')) return;
    // Not for a room they only step through.
    const show = setTimeout(() => setShown(here), 350);
    const hide = setTimeout(() => setShown(null), 3400);
    return () => {
      clearTimeout(show);
      clearTimeout(hide);
      setShown(null);
    };
  }, [here]);
  if (!shown) return null;
  return (
    <div className="room-title" key={shown.id}>
      <p className="room-title-name">{shown.name}</p>
      <p className="room-title-deck">
        Deck {shown.deck} · {shown.zone}
      </p>
    </div>
  );
}

function Prompt() {
  const target = useStore(gameUi, (state) => state.target);
  if (!target) return null;
  return (
    <div className="prompt" data-testid="prompt">
      <Key>E</Key>
      <div>
        <p className="prompt-label">{target.label}</p>
        {target.note && <p className="prompt-note">{target.note}</p>}
      </div>
    </div>
  );
}

/** Below a display that fills the picture. */
function DisplayCaption({ display }: { display: DisplayView }) {
  return (
    <section className="display-caption" data-testid="display">
      <Key>{display.number}</Key>
      <div>
        <h2>{display.title}</h2>
        <p>{display.about}</p>
      </div>
      <ul aria-label="Keys">
        {display.keys.length > 1 && (
          <li>
            Another display{' '}
            {display.keys.map((key) => (
              <Key key={key}>{key}</Key>
            ))}
          </li>
        )}
        <li>
          Step back <Key>E</Key>
        </li>
      </ul>
    </section>
  );
}

/** What someone nearby says: over their head, or as a subtitle when they aren't in view. */
function Speech() {
  const bubble = useStore(speech, (state) => state.bubble);
  if (!bubble) return null;
  if (bubble.x === null || bubble.y === null)
    return (
      <div className="subtitle" data-testid="speech" key={bubble.key}>
        <span className="speech-name">{bubble.name}</span>
        <span>{bubble.text}</span>
      </div>
    );
  const style = { left: bubble.x, top: bubble.y, '--clear': bubble.opacity } as CSSProperties;
  return (
    <div
      className="bubble"
      data-testid="speech"
      data-to-captain={bubble.toCaptain ? '' : undefined}
      style={style}
    >
      <div className="bubble-in" key={bubble.key}>
        <span className="speech-name">{bubble.name}</span>
        <span>{bubble.text}</span>
      </div>
    </div>
  );
}

/** Points the way: over the next door or stairs, or at the edge of the picture. */
function Marker() {
  const at = useStore(marker, (state) => state.at);
  if (!at) return null;
  return (
    <div
      className="marker"
      style={{ left: at.x, top: at.y, opacity: at.opacity }}
      aria-hidden="true"
    >
      {at.edge !== null && (
        <svg className="marker-way" viewBox="-20 -20 40 40" style={{ rotate: `${at.edge}rad` }}>
          <path d="M13 -5 19 0 13 5" />
        </svg>
      )}
      <svg className="marker-sign" viewBox="-12 -12 24 24">
        <path d="M0 -8 8 0 0 8 -8 0Z" />
        <circle r="2" />
      </svg>
      {at.edge === null && <span>{Math.max(1, Math.round(at.metres))} m</span>}
    </div>
  );
}

function LiftPanel({ ship, game }: { ship: Ship; game: GameControls }) {
  const lift = useStore(gameUi, (state) => state.lift);
  const goal = useStore(gameUi, (state) => state.objective?.where.match(/Deck (\d+)/)?.[1]);
  if (!lift) return null;
  return (
    <section className="lift" aria-label="Lift" data-moving={lift.moving ? '' : undefined}>
      <p className="eyebrow">{lift.moving ? 'On the way' : 'Press a number'}</p>
      {ship.decks.map(({ deck, name }) => (
        <button
          key={deck}
          type="button"
          onClick={() => game.chooseDeck(deck)}
          aria-current={deck === lift.deck}
          disabled={lift.moving}
        >
          <Key>{deck}</Key>
          <span>{name}</span>
          {goal === String(deck) && <Icon name="goal" />}
        </button>
      ))}
    </section>
  );
}

/** The keys, for as long as the player hasn't used them all; in the captain's chair always. */
function Hints() {
  const seated = useStore(gameUi, (state) => state.seated);
  const [used, setUsed] = useState(hintsUsed);
  useEffect(() => {
    const press = ({ code }: KeyboardEvent) => {
      const hint = HINTS.find((one) => one.codes.includes(code));
      if (!hint || hintsUsed.has(hint.key)) return;
      hintsUsed.add(hint.key);
      setUsed(new Set(hintsUsed));
    };
    addEventListener('keydown', press);
    return () => removeEventListener('keydown', press);
  }, []);
  const left = seated ? IN_CHAIR : HINTS.filter((hint) => !used.has(hint.key));
  if (left.length === 0) return null;
  return (
    <ul className="hints" aria-label="Keys">
      {left.map(({ key, text }) => (
        <li key={key}>
          {text} <Key>{key}</Key>
        </li>
      ))}
    </ul>
  );
}

const HINTS = [
  { key: 'WASD', text: 'Walk', codes: ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp'] },
  { key: 'Shift', text: 'Hurry', codes: ['ShiftLeft', 'ShiftRight'] },
  { key: 'E', text: 'Talk, look closer', codes: ['KeyE'] },
  { key: 'Tab', text: 'Your tablet', codes: ['Tab', 'KeyM'] },
];
const hintsUsed = new Set<string>();
/** (E gets up as well, unless there is something else to do with it where the captain looks.) */
const IN_CHAIR = [
  { key: '1–6', text: 'Look at a display' },
  { key: 'WASD', text: 'Get up' },
];

function Toast() {
  const toast = useStore(gameUi, (state) => state.toast);
  if (!toast) return null;
  return (
    <div className="toast" key={toast.key} role="status">
      <Icon name="save" /> {toast.text}
    </div>
  );
}

function ClickToLook() {
  const locked = useStore(gameUi, (state) => state.locked);
  const [late, setLate] = useState(false);
  useEffect(() => {
    if (locked) return;
    const timer = setTimeout(() => setLate(true), 1200);
    return () => {
      clearTimeout(timer);
      setLate(false);
    };
  }, [locked]);
  if (locked || !late) return null;
  return <p className="click-to-look">Click the picture to look around with the mouse</p>;
}
