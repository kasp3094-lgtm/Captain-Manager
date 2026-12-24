/** The player's settings: every change takes effect at once and is kept in the browser. */
import type { ReactNode } from 'react';
import { DEFAULTS, RANGE, change, settings, type Settings } from '../play/settings';
import { useStore } from './store';

const QUALITIES: readonly { readonly id: Settings['quality']; readonly name: string }[] = [
  { id: 'auto', name: 'Automatic' },
  { id: 'high', name: 'High' },
  { id: 'medium', name: 'Medium' },
  { id: 'low', name: 'Low' },
];
const percent = (value: number) => `${Math.round(value * 100)} %`;

export function SettingsPage() {
  const now = useStore(settings, (state) => state);
  return (
    <div className="settings">
      <Group name="Picture">
        <div className="setting">
          <span id="quality">Quality</span>
          <div className="choice" role="radiogroup" aria-labelledby="quality">
            {QUALITIES.map(({ id, name }) => (
              <button
                key={id}
                type="button"
                role="radio"
                aria-checked={now.quality === id}
                onClick={() => change({ quality: id })}
              >
                {name}
              </button>
            ))}
          </div>
        </div>
        <Slide name="view" label="Field of view" step={1} show={(v) => `${v}°`} />
        <Slide name="brightness" label="Brightness" step={0.05} show={percent} />
      </Group>
      <Group name="Sound">
        <Slide name="volume" label="Volume" step={0.05} show={percent} />
        <Slide name="ambience" label="Ship and room noise" step={0.05} show={percent} />
        <Slide name="effects" label="Steps, doors and signals" step={0.05} show={percent} />
        <Slide name="voices" label="Voices" step={0.05} show={percent} />
        <Slide name="music" label="Music" step={0.05} show={percent} />
      </Group>
      <Group name="Mouse">
        <Slide name="mouse" label="Speed" step={0.05} show={percent} />
        <Switch name="invert" label="Turn up and down the other way round" />
      </Group>
      <Group name="On screen">
        <Slide name="text" label="Size of text" step={0.05} show={percent} />
        <Switch name="marker" label="Show the way to where you’re wanted" />
        <Switch name="map" label="Show the small map" />
        <Switch name="sway" label="Sway gently while walking" />
      </Group>
      <button type="button" className="button quiet" onClick={() => change(DEFAULTS)}>
        Put everything back as it was
      </button>
    </div>
  );
}

function Group({ name, children }: { name: string; children: ReactNode }) {
  return (
    <fieldset>
      <legend>{name}</legend>
      {children}
    </fieldset>
  );
}

function Slide({
  name,
  label,
  step,
  show,
}: {
  name: keyof typeof RANGE;
  label: string;
  step: number;
  show: (value: number) => string;
}) {
  const value = useStore(settings, (state) => state[name]);
  const [least, most] = RANGE[name];
  return (
    <label className="setting">
      <span>{label}</span>
      <input
        type="range"
        min={least}
        max={most}
        step={step}
        value={value}
        style={{ '--at': `${((value - least) / (most - least)) * 100}%` } as React.CSSProperties}
        onChange={(event) => change({ [name]: Number(event.target.value) })}
      />
      <output>{show(value)}</output>
    </label>
  );
}

function Switch({ name, label }: { name: 'invert' | 'sway' | 'marker' | 'map'; label: string }) {
  const on = useStore(settings, (state) => state[name]);
  return (
    <label className="setting">
      <span>{label}</span>
      <input
        type="checkbox"
        role="switch"
        checked={on}
        onChange={(event) => change({ [name]: event.target.checked })}
      />
    </label>
  );
}
