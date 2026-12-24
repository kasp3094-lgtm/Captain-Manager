/**
 * Keeps the game smooth on any graphics card: watches how long frames take and draws fewer pixels
 * when they take too long, more again when there is time to spare. Plain logic, tested without a
 * picture.
 */

/** Frames judged together, and what a second should hold at least. */
const WINDOW = 45;
const TOO_SLOW = 1000 / 48;
const FAST = 1000 / 57;
/** Good windows in a row before trying more pixels, and how long a scale that failed is avoided. */
const STEADY = 4;
const AVOID = 90_000;

export class Governor {
  private times: number[] = [];
  private good = 0;
  /** A scale that proved too much, and when that may be tried again (ms of play). */
  private failed = Infinity;
  private until = 0;
  private clock = 0;

  constructor(
    /** Pixels drawn per pixel of the page, now. */
    public scale: number,
    private readonly least: number,
    private readonly most: number,
  ) {}

  /** Takes in how long a frame took; true when `scale` has changed. */
  frame(ms: number): boolean {
    this.clock += ms;
    // A pause (another tab, a room being set up) says nothing about the graphics card.
    if (ms > 250) return false;
    this.times.push(ms);
    if (this.times.length < WINDOW) return false;
    const sorted = this.times.sort((a, b) => a - b);
    const usual = sorted[Math.floor(WINDOW * 0.6)]!;
    this.times = [];
    if (this.clock > this.until) this.failed = Infinity;
    if (usual > TOO_SLOW) {
      this.good = 0;
      if (this.scale <= this.least) return false;
      this.failed = this.scale;
      this.until = this.clock + AVOID;
      // About as many pixels fewer as the frame was late, but not all at once.
      const share = Math.max(0.72, Math.min(0.93, Math.sqrt(TOO_SLOW / usual)));
      this.scale = Math.max(this.least, this.scale * share);
      return true;
    }
    this.good = usual < FAST ? this.good + 1 : 0;
    const next = Math.min(this.most, this.scale * 1.12);
    if (this.good < STEADY || next <= this.scale || next >= this.failed * 0.97) return false;
    this.good = 0;
    this.scale = next;
    return true;
  }
}
