/**
 * A closer look at one of the big displays: finds the one before the captain's eyes, takes the camera up to
 * it until it fills the picture, and back. Time goes on meanwhile.
 */
import { Vector3 } from 'three';
import type { Displays } from '../content/displays';
import type { CrewView } from '../crew/life';
import { closeUp, screenAhead, type Screen } from '../ship/screens';
import { gameUi } from '../ui/state';
import type { Shots } from './shots';
import type { World } from './world';

const TURN = Math.PI / 180;
/** How much of the picture's height or width a display takes up, how far above the middle it sits (shares
 * of the height, for the words below it), and the camera's field of view (degrees). */
const SHARE = 0.8;
const RAISE = 0.075;
const VIEW = 48;
const GLIDE = 0.75;

export class CloserLook {
  private screen: Screen | null = null;

  constructor(
    private readonly world: World,
    private readonly shots: Shots,
    private readonly displays: Displays,
  ) {}

  /** A display fills the picture. */
  get on(): boolean {
    return this.screen !== null;
  }

  /** The display the captain could look at closely from where they stand. */
  ahead(): Screen | null {
    const { at, eye, yaw, pitch } = this.world.captain;
    const { screens, box } = at.place;
    return screens.length ? screenAhead(screens, box[2], eye, yaw, pitch) : null;
  }

  /** What a display is about. */
  about(screen: Screen) {
    return this.displays.find(({ id }) => id === screen.id)!;
  }

  /** By number, the largest of its kind in the captain's room. False if there is none. */
  number(n: number): boolean {
    const id = this.displays[n - 1]?.id;
    const [largest] = this.world.captain.at.place.screens
      .filter((one) => one.id === id)
      .sort((a, b) => b.w - a.w);
    if (largest) this.open(largest);
    return largest !== undefined;
  }

  open(screen: Screen): void {
    const { camera, post, captain } = this.world;
    const floor = captain.at.place.box[2];
    const far = closeUp(screen, VIEW, camera.aspect, SHARE);
    const down = 2 * far * Math.tan((VIEW / 2) * TURN) * RAISE;
    const [nx, ny] = [Math.sin(screen.yaw * TURN), -Math.cos(screen.yaw * TURN)];
    const look = new Vector3(screen.x, floor + screen.z - down, screen.y);
    const eye = new Vector3(screen.x + nx * far, look.y, screen.y + ny * far);
    this.shots.ease(camera, GLIDE, post.blur);
    this.shots.still(eye, look, VIEW);
    this.screen = screen;
    const { title, about } = this.about(screen);
    const here = new Set(captain.at.place.screens.map(({ id }) => id));
    const numbers = this.displays.map(({ id }, i) => ({ id, number: i + 1 }));
    gameUi.set({
      target: null,
      display: {
        number: numbers.find(({ id }) => id === screen.id)!.number,
        title,
        about,
        keys: numbers.filter(({ id }) => here.has(id)).map(({ number }) => number),
      },
    });
  }

  /** Back to the captain's own eyes. */
  close(): void {
    if (!this.screen) return;
    const { camera, post } = this.world;
    this.screen = null;
    this.shots.ease(camera, GLIDE, post.blur);
    this.shots.end();
    gameUi.set({ display: null });
  }

  /** Someone between the camera and the display: they aren't drawn while it is looked at. */
  readonly hides = (one: CrewView): boolean => {
    const { screen } = this;
    const eye = this.shots.eye;
    if (!screen || !eye) return false;
    const [nx, ny] = [Math.sin(screen.yaw * TURN), -Math.cos(screen.yaw * TURN)];
    const [dx, dy] = [eye.x - one.x, eye.y - one.y];
    const ahead = dx * nx + dy * ny;
    const far = (eye.x - screen.x) * nx + (eye.y - screen.y) * ny;
    if (ahead < -0.4 || ahead > far + 0.3) return false;
    const share = Math.max(0, ahead) / far;
    const aside = Math.abs(dx * ny - dy * nx);
    return aside < (screen.w / 2) * share + 0.45;
  };
}
