/**
 * Keeps the game smooth on any graphics card: watches how long frames take and draws fewer pixels
 * when they take too long, more again when there is time to spare. Plain logic, tested without a
 * picture.
 */

/** Frames judged together: this many, or as many as come in this time (ms) but never fewer. */
const WINDOW = 45;
const LONG = 1500;
const FEW = 12;
/** What a second should hold at least. */
const TOO_SLOW = 1000 / 48;
const FAST = 1000 / 57;
/** Good windows in a row before trying more pixels, and how long a scale that failed is avoided. */
const STEADY = 4;
const AVOID = 90_000;
/**
 * Drawing far fewer pixels must make frames at least this much shorter, soon after, or it isn't
 * the pixels that take the time: the browser saves power, or the processor is what is slow.
 */
const HELPS = 0.9;
const SOON = 20_000;

export class Governor {
  /**
   * Still too slow with the fewest pixels allowed. `pixels`: fewer of them did help, so an easier
   * quality would too. `other`: they made no difference, and all of them are drawn again.
   */
  tooSlow: null | 'pixels' | 'other' = null;
  private times: number[] = [];
  private spent = 0;
  private paused = false;
  private good = 0;
  /** A scale that proved too much, and when that may be tried again (ms of play). */
  private failed = Infinity;
  private until = 0;
  private clock = 0;
  /** How long frames took with every pixel drawn, and when that was. */
  private full = { ms: Infinity, at: -Infinity };
  /** Until then the scale is left alone. */
  private rest = 0;

  constructor(
    /** Pixels drawn per pixel of the page, now. */
    public scale: number,
    private readonly least: number,
    private readonly most: number,
  ) {}

  /** Takes in how long a frame took; true when `scale` has changed. */
  frame(ms: number): boolean {
    this.clock += ms;
    if (this.clock < this.rest) return false;
    // A pause (another tab, a room being set up) says nothing about the graphics card; one long
    // frame after another does.
    const pause = ms > 250 && !this.paused;
    this.paused = ms > 250;
    if (pause) return false;
    this.times.push(ms);
    this.spent += ms;
    const count = this.times.length;
    if (count < WINDOW && (this.spent < LONG || count < FEW)) return false;
    const usual = this.times.sort((a, b) => a - b)[Math.floor(count * 0.6)]!;
    this.times = [];
    this.spent = 0;
    if (this.clock > this.until) this.failed = Infinity;
    if (usual > TOO_SLOW) return this.fewer(usual);
    this.tooSlow = null;
    this.good = usual < FAST ? this.good + 1 : 0;
    const next = Math.min(this.most, this.scale * 1.12);
    if (this.good < STEADY || next <= this.scale || next >= this.failed * 0.97) return false;
    this.good = 0;
    this.scale = next;
    return true;
  }

  private fewer(usual: number): boolean {
    this.good = 0;
    if (this.scale >= this.most) this.full = { ms: usual, at: this.clock };
    if (this.scale <= this.least) {
      const helped = usual < this.full.ms * HELPS || this.clock > this.full.at + SOON;
      this.tooSlow = helped ? 'pixels' : 'other';
      if (helped || this.least >= this.most) return false;
      this.scale = this.most;
      this.rest = this.clock + AVOID;
      return true;
    }
    this.failed = this.scale;
    this.until = this.clock + AVOID;
    // About as many pixels fewer as the frame was late, but not all at once.
    const share = Math.max(0.72, Math.min(0.93, Math.sqrt(TOO_SLOW / usual)));
    this.scale = Math.max(this.least, this.scale * share);
    return true;
  }
}
