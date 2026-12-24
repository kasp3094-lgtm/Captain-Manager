/**
 * The music of the title screen, which goes on for a while after taking command: four slow chords
 * and a few high notes over them, made up as it goes along.
 */
import type { Desk } from './desk';

/** Semitones from A2 (110 Hz): the bass, then the chord. D, A over C sharp, B minor, G. */
const CHORDS: readonly (readonly number[])[] = [
  [-7, 5, 9, 12, 16],
  [-8, 4, 7, 12, 16],
  [-10, 2, 9, 12, 17],
  [-14, 2, 5, 10, 14],
];
/** What the high notes are picked from: D major without the sharp edges. */
const HIGH = [29, 31, 33, 36, 38, 41];
const BAR = 9;

const hertz = (semitones: number) => 110 * 2 ** (semitones / 12);

export class Music {
  private readonly level: GainNode;
  private readonly warm: BiquadFilterNode;
  private readonly after: DelayNode;
  private next = 0;
  private bar = 0;
  private until = 0;

  constructor(
    private readonly desk: Desk,
    out: AudioNode,
  ) {
    const { context } = desk;
    this.level = new GainNode(context, { gain: 0 });
    this.warm = new BiquadFilterNode(context, { type: 'lowpass', frequency: 850, Q: 0.4 });
    this.warm.connect(this.level).connect(out);
    this.after = new DelayNode(context, { delayTime: 0.62, maxDelayTime: 1 });
    this.after.connect(new GainNode(context, { gain: 0.45 })).connect(this.after);
    this.after.connect(new GainNode(context, { gain: 0.5 })).connect(this.level);
  }

  /** Keeps playing for this many seconds more, then dies away. */
  play(seconds: number): void {
    const { now } = this.desk;
    if (now >= this.until) {
      this.next = now + 0.1;
      this.bar = 0;
    }
    this.until = Math.max(this.until, now + seconds);
    this.level.gain.cancelScheduledValues(now);
    this.level.gain.setTargetAtTime(1, now, 1.2);
    this.level.gain.setTargetAtTime(0, Math.max(now + 0.1, this.until - 9), 3);
  }

  /** Fades out within a few seconds. */
  stop(): void {
    const { now } = this.desk;
    if (now >= this.until) return;
    this.until = now + 6;
    this.level.gain.cancelScheduledValues(now);
    this.level.gain.setTargetAtTime(0, now, 1.6);
  }

  /** Once a frame: writes the next bar just before it is due. */
  update(): void {
    const { now } = this.desk;
    if (now >= this.until || now < this.next - 0.5) return;
    this.chord(CHORDS[this.bar++ % CHORDS.length]!, Math.max(now, this.next));
    this.next = Math.max(now, this.next) + BAR;
  }

  private chord(notes: readonly number[], at: number): void {
    const { context } = this.desk;
    notes.forEach((semitone, i) => {
      const gain = new GainNode(context, { gain: 0 });
      const level = i === 0 ? 0.11 : 0.05;
      gain.gain.setValueAtTime(0, at);
      gain.gain.linearRampToValueAtTime(level, at + 2.8 + i * 0.3);
      gain.gain.setTargetAtTime(0, at + BAR - 0.8, 1.5);
      gain.connect(this.warm);
      for (const detune of [-5, 4]) {
        const osc = new OscillatorNode(context, {
          type: i === 0 ? 'triangle' : 'sawtooth',
          frequency: hertz(semitone),
          detune,
        });
        osc.connect(gain);
        osc.start(at);
        osc.stop(at + BAR + 6);
      }
    });
    for (let beat = 0; beat < 6; beat++) {
      if (Math.random() < 0.45) continue;
      const semitone = HIGH[Math.floor(Math.random() * HIGH.length)]!;
      const when = at + 1.5 + beat * 1.24;
      for (const out of [this.level, this.after])
        this.desk.strike(
          { tones: [{ freq: hertz(semitone), level: 0.022, attack: 0.02, fall: 1.6 }] },
          out,
          1,
          when,
        );
    }
  }
}
