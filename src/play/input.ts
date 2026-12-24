/**
 * Keyboard and mouse for walking about. Keys are read by where they are on the keyboard
 * (KeyboardEvent.code), so WASD works on any layout. The mouse only turns the captain while the
 * browser has handed the pointer to the game.
 */
export interface Steps {
  /** -1 back to 1 forward; -1 left to 1 right. */
  readonly ahead: number;
  readonly aside: number;
  readonly hurry: boolean;
}

const AHEAD = ['KeyW', 'ArrowUp'];
const BACK = ['KeyS', 'ArrowDown'];
const LEFT = ['KeyA', 'ArrowLeft'];
const RIGHT = ['KeyD', 'ArrowRight'];
const HURRY = ['ShiftLeft', 'ShiftRight'];
const ALL = new Set([...AHEAD, ...BACK, ...LEFT, ...RIGHT, ...HURRY]);

/** The largest turn taken from one event: some browsers send a wild one as they grab the pointer. */
const LARGEST = 250;

export class Input {
  private readonly held = new Set<string>();
  private dx = 0;
  private dy = 0;
  private on = false;

  constructor(private readonly canvas: HTMLCanvasElement) {
    addEventListener('keydown', (event) => {
      if (!this.on || !ALL.has(event.code) || event.ctrlKey || event.metaKey) return;
      this.held.add(event.code);
      event.preventDefault();
    });
    addEventListener('keyup', (event) => this.held.delete(event.code));
    addEventListener('blur', () => this.clear());
    document.addEventListener('mousemove', (event) => {
      if (!this.on || document.pointerLockElement !== this.canvas) return;
      this.dx += Math.max(-LARGEST, Math.min(LARGEST, event.movementX));
      this.dy += Math.max(-LARGEST, Math.min(LARGEST, event.movementY));
    });
  }

  enable(on: boolean): void {
    this.on = on;
    if (!on) this.clear();
  }

  steps(): Steps {
    const held = (codes: readonly string[]) => (codes.some((code) => this.held.has(code)) ? 1 : 0);
    return {
      ahead: held(AHEAD) - held(BACK),
      aside: held(RIGHT) - held(LEFT),
      hurry: held(HURRY) === 1,
    };
  }

  /** How far the mouse has moved since the last call, in pixels. */
  turn(): [number, number] {
    const out: [number, number] = [this.dx, this.dy];
    this.dx = this.dy = 0;
    return out;
  }

  private clear(): void {
    this.held.clear();
    this.dx = this.dy = 0;
  }
}
