/**
 * Ships as a line drawn round them: how large they are, which side shows more of them, and the drawing
 * itself. For the bridge's displays and the decision screen.
 */
import type { Outline, ShipLines } from '../merge';
import type { At, Pen } from './pen';

/** How long a ship is, and how much of it there is across that, metres. */
export function sizeOf(line: Outline): [long: number, across: number] {
  const { bow, stern, low, high } = edgesOf(line);
  return [stern - bow, high - low];
}

/** The side that shows more of a ship. One that is flat tells you nothing from port. */
export function tellingOf({ side, above }: ShipLines): Outline {
  return sizeOf(above)[1] > sizeOf(side)[1] ? above : side;
}

/** Draws a ship with its bow to the left. `metre` is how long one is on the display, [x, y] the top left
 * corner. Says where any point of the ship is on the drawing. */
export function drawShape(
  pen: Pen,
  line: Outline,
  [x, y]: At,
  metre: number,
  { ink, fill, width }: { readonly ink: string; readonly fill: string; readonly width: number },
): (point: readonly [number, number]) => At {
  const { bow, high } = edgesOf(line);
  const at = ([a, b]: readonly [number, number]): At => [
    x + (a - bow) * metre,
    y + (high - b) * metre,
  ];
  pen.shape(line.map(at), fill, ink, width);
  return at;
}

function edgesOf(line: Outline) {
  const along = line.map(([a]) => a);
  const across = line.map(([, b]) => b);
  return {
    ...{ bow: Math.min(...along), stern: Math.max(...along) },
    ...{ low: Math.min(...across), high: Math.max(...across) },
  };
}
