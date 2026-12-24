/** The sounds a ship makes all the time: the drive, the air, pumps, fans, the reactor. */
import type { SteadySound } from '../content/sounds';
import type { Desk } from './desk';

type Make = (desk: Desk, out: AudioNode) => void;

/** How loud each is at level 1. */
const TRIM: Readonly<Record<SteadySound, number>> = {
  hum: 0.2,
  air: 0.2,
  electronics: 0.08,
  machines: 0.24,
  whine: 0.04,
  reactor: 0.24,
  hood: 0.22,
};

const MAKE: Readonly<Record<SteadySound, Make>> = {
  hum: (desk, out) => {
    const swell = tremble(desk, out, 0.11, 0.18);
    tone(desk, swell, 54.6, 0.14);
    tone(desk, swell, 109.4, 0.2);
    tone(desk, swell, 164.1, 0.09);
    tone(desk, swell, 218.9, 0.03);
    hiss(desk, swell, 'pink', 'bandpass', 170, 0.5, 0.7);
  },
  air: (desk, out) => {
    const band = hiss(desk, out, 'pink', 'bandpass', 460, 0.4, 0.8);
    wobble(desk, band.frequency, 0.07, 70);
    hiss(desk, out, 'white', 'bandpass', 3600, 0.5, 0.05);
  },
  electronics: (desk, out) => {
    tone(desk, out, 120, 0.4);
    tone(desk, out, 240, 0.3);
    tone(desk, out, 360, 0.14);
    hiss(desk, out, 'white', 'highpass', 6500, 0.5, 0.14);
  },
  machines: (desk, out) => {
    const chuff = tremble(desk, out, 4.3, 0.55);
    hiss(desk, chuff, 'pink', 'bandpass', 230, 1.1, 1.1);
    hiss(desk, chuff, 'pink', 'bandpass', 1250, 1.4, 0.16);
    const low = new BiquadFilterNode(desk.context, { type: 'lowpass', frequency: 210, Q: 0.7 });
    low.connect(tremble(desk, out, 0.21, 0.2));
    tone(desk, low, 36.7, 0.14, 'sawtooth');
    tone(desk, low, 73.9, 0.14, 'sawtooth');
  },
  whine: (desk, out) => {
    for (const [freq, level] of [
      [741, 0.5],
      [1113, 0.3],
      [1486, 0.12],
    ] as const)
      wobble(desk, tone(desk, out, freq, level).frequency, 0.19, freq * 0.004);
    hiss(desk, out, 'pink', 'bandpass', 1500, 2, 0.5);
  },
  reactor: (desk, out) => {
    const beat = tremble(desk, out, 0.38, 0.45);
    tone(desk, beat, 50, 0.16, 'triangle');
    tone(desk, beat, 100.4, 0.26);
    tone(desk, beat, 150.2, 0.18);
    tone(desk, beat, 200.8, 0.05);
    hiss(desk, beat, 'pink', 'bandpass', 610, 5, 0.6);
  },
  hood: (desk, out) => {
    hiss(desk, tremble(desk, out, 0.8, 0.12), 'pink', 'bandpass', 330, 0.7, 1);
    tone(desk, out, 98.5, 0.12, 'triangle');
  },
};

export class Steady {
  private readonly levels = new Map<SteadySound, GainNode>();

  constructor(
    private readonly desk: Desk,
    private readonly out: AudioNode,
  ) {}

  /** Moves a sound to a level, 0 to 1, over a second or two. It is only made once it is needed. */
  set(name: SteadySound, level: number, over = 0.7): void {
    let gain = this.levels.get(name);
    if (!gain) {
      if (level === 0) return;
      gain = new GainNode(this.desk.context, { gain: 0 });
      gain.connect(this.out);
      MAKE[name](this.desk, gain);
      this.levels.set(name, gain);
    }
    gain.gain.setTargetAtTime(level * TRIM[name], this.desk.now, over);
  }
}

function tone(
  desk: Desk,
  out: AudioNode,
  frequency: number,
  level: number,
  type: OscillatorType = 'sine',
): OscillatorNode {
  const osc = new OscillatorNode(desk.context, { type, frequency });
  osc.connect(new GainNode(desk.context, { gain: level })).connect(out);
  osc.start();
  return osc;
}

function hiss(
  desk: Desk,
  out: AudioNode,
  colour: 'white' | 'pink' | 'brown',
  type: BiquadFilterType,
  frequency: number,
  Q: number,
  level: number,
): BiquadFilterNode {
  const source = desk.hiss(colour);
  const band = new BiquadFilterNode(desk.context, { type, frequency, Q });
  source
    .connect(band)
    .connect(new GainNode(desk.context, { gain: level }))
    .connect(out);
  source.start(0, Math.random() * 3);
  return band;
}

/** A gain that swings by `depth` (0 to 1), `rate` times a second. */
function tremble(desk: Desk, out: AudioNode, rate: number, depth: number): GainNode {
  const gain = new GainNode(desk.context, { gain: 1 - depth / 2 });
  wobble(desk, gain.gain, rate, depth / 2);
  gain.connect(out);
  return gain;
}

function wobble(desk: Desk, what: AudioParam, frequency: number, by: number): void {
  const slow = new OscillatorNode(desk.context, { frequency });
  slow.connect(new GainNode(desk.context, { gain: by })).connect(what);
  slow.start();
}
