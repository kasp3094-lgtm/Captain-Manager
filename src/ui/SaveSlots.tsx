/** The list of saved games, to save into or to load from. */
import { useState } from 'react';
import { slotName, type SlotSummary } from '../saveSlots';
import { savesUi, type GameControls } from './state';
import { useStore } from './store';

export function SaveSlots({ purpose, game }: { purpose: 'save' | 'load'; game: GameControls }) {
  const slots = useStore(savesUi, (state) => state.slots);
  const [note, setNote] = useState<string | null>(null);
  // The autosave is the game's own: it can be loaded, not saved into.
  const shown = purpose === 'save' ? slots.filter(({ slot }) => slot !== 'auto') : slots;
  return (
    <div className="slots">
      {shown.map((summary) => (
        <button
          key={summary.slot}
          type="button"
          className="slot"
          disabled={purpose === 'load' && !summary.save}
          onClick={() =>
            setNote(purpose === 'save' ? game.saveGame(summary.slot) : game.loadGame(summary.slot))
          }
        >
          <span className="slot-name">{slotName(summary.slot)}</span>
          <span className="slot-what">{describeSave(summary)}</span>
        </button>
      ))}
      {note && (
        <p className="slot-note" role="status">
          {note}
        </p>
      )}
    </div>
  );
}

/** "Day 1, 07:52 · Bridge, deck 1 · saved 24 Dec, 11:03". */
export function describeSave({ save, problem }: SlotSummary): string {
  if (!save) return problem ? `Can’t be read: ${problem}` : 'Empty';
  const minute = Math.floor(save.clock.minute);
  const two = (n: number) => String(n).padStart(2, '0');
  const time = `${two(Math.floor(minute / 60))}:${two(minute % 60)}`;
  const saved = new Date(save.savedAt).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
  return `Day ${save.clock.day + 1}, ${time} · ${save.place} · saved ${saved}`;
}
