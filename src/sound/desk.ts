/**
 * The mixing desk: a channel for each kind of sound at the player's volume, the room's echo, and
 * one way to make any short sound out of tones and bursts of noise. Everything the game plays is
 * made here on the spot; there are no recordings.
 */
import type { Heard } from './mix';

export type Channel = 'ambience' | 'effects' | 'voices' | 'music';
export type Colour = 'white' | 'pink' | 'brown';

export interface Tone {
  /** Hertz, and where it slides to. */
  readonly freq: number;
  readonly to?: number;
  readonly wave?: OscillatorType;
  /** Loudest, 0 to 1. */
  readonly level: number;
  /** Seconds: when it starts, until it is loudest, and until it has all but died away. */
  readonly at?: number;
  readonly attack?: number;
  readonly fall: number;
  /** Softened above this many hertz. */
  readonly cut?: number;
}

export interface Burst {
  readonly noise: Colour;
  readonly band: BiquadFilterType;
  readonly freq: number;
  readonly to?: number;
  readonly q?: number;
  readonly level: number;
  readonly at?: number;
  readonly attack?: number;
  readonly fall: number;
}

/** A short sound. */
export interface Strike {
  readonly tones?: readonly Tone[];
  readonly bursts?: readonly Burst[];
}

/** Somewhere in the room a sound comes from; it can move while it sounds. */
export interface Outlet {
  readonly in: AudioNode;
  move(heard: Heard): void;
}

const LOOP = 4; // seconds of noise, played round and round
/** Everything together, next to the levels in the recipes. */
const LOUD = 2.6;
/** How faint a sound is, next to its loudest, once it has `fall`en; then it is let go of. */
const FAINT = 0.02;
const LET_GO = 0.02;

export class Desk {
  readonly channels: Readonly<Record<Channel, GainNode>>;
  /** All of the ship goes through this: closed down while the game is paused. */
  private readonly door: BiquadFilterNode;
  private readonly master: GainNode;
  private readonly echo: GainNode;
  private readonly noises = new Map<Colour, AudioBuffer>();

  constructor(readonly context: BaseAudioContext) {
    const { destination } = context;
    const limit = new DynamicsCompressorNode(context, { threshold: -12, ratio: 5, attack: 0.004 });
    this.master = new GainNode(context);
    this.master.connect(limit).connect(destination);
    this.door = new BiquadFilterNode(context, { type: 'lowpass', frequency: 20000, Q: 0.3 });
    this.door.connect(this.master);
    const channel = (to: AudioNode) => {
      const gain = new GainNode(context);
      gain.connect(to);
      return gain;
    };
    this.channels = {
      ambience: channel(this.door),
      effects: channel(this.door),
      voices: channel(this.door),
      music: channel(this.master),
    };
    this.echo = new GainNode(context, { gain: 0.15 });
    this.echo
      .connect(new ConvolverNode(context, { buffer: this.room(1.5) }))
      .connect(this.channels.effects);
  }

  get now(): number {
    return this.context.currentTime;
  }

  /** The player's volumes, 0 to 1. */
  volumes(master: number, channels: Readonly<Record<Channel, number>>): void {
    const set = (gain: GainNode, level: number) =>
      gain.gain.setTargetAtTime(level * level, this.now, 0.05);
    this.master.gain.setTargetAtTime(master * master * LOUD, this.now, 0.05);
    for (const [name, level] of Object.entries(channels))
      set(this.channels[name as Channel], level);
  }

  /** How much the room rings, 0 to 1. */
  ring(size: number): void {
    this.echo.gain.setTargetAtTime(0.05 + size * 0.5, this.now, 0.3);
  }

  /** Behind a closed door (paused), or not. */
  close(shut: boolean): void {
    this.door.frequency.setTargetAtTime(shut ? 420 : 20000, this.now, 0.12);
  }

  /** A place for something to sound from. */
  outlet(heard: Heard, channel: Channel, echo = 1): Outlet {
    const { context } = this;
    const gain = new GainNode(context, { gain: heard.gain });
    const cut = new BiquadFilterNode(context, { type: 'lowpass', frequency: heard.cut, Q: 0.2 });
    const pan = new StereoPannerNode(context, { pan: heard.pan });
    gain.connect(cut).connect(pan).connect(this.channels[channel]);
    if (echo > 0) cut.connect(new GainNode(context, { gain: echo })).connect(this.echo);
    return {
      in: gain,
      move: (now) => {
        gain.gain.setTargetAtTime(now.gain, this.now, 0.08);
        cut.frequency.setTargetAtTime(now.cut, this.now, 0.08);
        pan.pan.setTargetAtTime(now.pan, this.now, 0.08);
      },
    };
  }

  /** Plays a short sound. */
  strike(sound: Strike, out: AudioNode, gain = 1, when = this.now): void {
    for (const tone of sound.tones ?? []) {
      const start = when + (tone.at ?? 0);
      const osc = new OscillatorNode(this.context, {
        type: tone.wave ?? 'sine',
        frequency: tone.freq,
      });
      const end = this.swell(osc, tone, start, gain, out, tone.cut);
      if (tone.to) {
        osc.frequency.setValueAtTime(tone.freq, start);
        osc.frequency.exponentialRampToValueAtTime(tone.to, end);
      }
      osc.start(start);
      osc.stop(end + 0.02);
    }
    for (const burst of sound.bursts ?? []) {
      const start = when + (burst.at ?? 0);
      const hiss = this.hiss(burst.noise);
      const band = new BiquadFilterNode(this.context, {
        type: burst.band,
        frequency: burst.freq,
        Q: burst.q ?? 0.7,
      });
      const end = this.swell(hiss.connect(band), burst, start, gain, out);
      if (burst.to) {
        band.frequency.setValueAtTime(burst.freq, start);
        band.frequency.exponentialRampToValueAtTime(burst.to, end);
      }
      hiss.start(start, Math.random() * LOOP);
      hiss.stop(end + 0.02);
    }
  }

  /** Endless noise, not started yet. */
  hiss(colour: Colour): AudioBufferSourceNode {
    let buffer = this.noises.get(colour);
    if (!buffer) this.noises.set(colour, (buffer = this.noise(colour)));
    return new AudioBufferSourceNode(this.context, { buffer, loop: true });
  }

  /** Up and away again; returns when it is silent. */
  private swell(
    from: AudioNode,
    { level, attack = 0.003, fall }: Pick<Tone, 'level' | 'attack' | 'fall'>,
    start: number,
    gain: number,
    out: AudioNode,
    cut?: number,
  ): number {
    const node = new GainNode(this.context, { gain: 0 });
    const loud = Math.max(1e-5, level * gain);
    const end = start + attack + fall + LET_GO;
    node.gain.setValueAtTime(0, start);
    node.gain.linearRampToValueAtTime(loud, start + attack);
    node.gain.exponentialRampToValueAtTime(loud * FAINT, end - LET_GO);
    node.gain.linearRampToValueAtTime(0, end);
    const soft = cut
      ? from.connect(new BiquadFilterNode(this.context, { type: 'lowpass', frequency: cut }))
      : from;
    soft.connect(node).connect(out);
    return end;
  }

  private noise(colour: Colour): AudioBuffer {
    const { sampleRate } = this.context;
    const length = Math.floor(LOOP * sampleRate);
    const buffer = this.context.createBuffer(1, length, sampleRate);
    const out = buffer.getChannelData(0);
    // White noise, or white noise through a few leaky sums: more low, less high.
    const leaks: readonly (readonly [number, number])[] =
      colour === 'brown'
        ? [[0.995, 0.09]]
        : colour === 'pink'
          ? [
              [0.99765, 0.099],
              [0.963, 0.2965],
              [0.57, 1.0527],
            ]
          : [];
    const sums = leaks.map(() => 0);
    let square = 0;
    for (let i = 0; i < length; i++) {
      const white = Math.random() * 2 - 1;
      let value = leaks.length > 0 ? white * 0.1848 : white;
      leaks.forEach(([keep, add], k) => (value += sums[k] = keep * sums[k]! + white * add));
      out[i] = value;
      square += value * value;
    }
    // All colours equally strong; the end faded into the start, so that the loop doesn't click.
    const even = 0.25 / Math.sqrt(square / length);
    const seam = Math.floor(sampleRate * 0.05);
    for (let i = 0; i < length; i++) out[i]! *= even;
    for (let i = 0; i < seam; i++) {
      const t = i / seam;
      const k = length - seam + i;
      out[k] = out[k]! * Math.sqrt(1 - t) + out[i]! * Math.sqrt(t);
    }
    return buffer;
  }

  /** What a clap would leave behind in a steel room. */
  private room(seconds: number): AudioBuffer {
    const { sampleRate } = this.context;
    const length = Math.floor(seconds * sampleRate);
    const buffer = this.context.createBuffer(2, length, sampleRate);
    for (const side of [0, 1]) {
      const out = buffer.getChannelData(side);
      let soft = 0;
      let square = 0;
      for (let i = 0; i < length; i++) {
        const t = i / length;
        // The high notes die first.
        soft += (Math.random() * 2 - 1 - soft) * (0.55 - 0.45 * t);
        out[i] = soft * Math.exp(-6.2 * t) * Math.min(1, i / (sampleRate * 0.004));
        square += out[i]! ** 2;
      }
      const even = 1 / Math.sqrt(square);
      for (let i = 0; i < length; i++) out[i]! *= even;
    }
    return buffer;
  }
}
