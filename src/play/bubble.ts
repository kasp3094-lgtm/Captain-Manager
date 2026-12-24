/** Where on the page a line of walk-by dialog shows: over the speaker's head, or as a subtitle. */
import { Vector3, type PerspectiveCamera } from 'three';
import { mouthOf, type SpokenLine } from '../crew/chatter';
import type { ShipMap } from '../ship/map';
import { clearBetween, type Eye, type Frame } from '../ship/sight';
import type { SpeechBubble } from '../ui/state';

/** Fully clear up to `near` metres away, and half faded by `far`. */
const FADE = { near: 5, far: 15 };
const ABOVE = 0.36;
const AT = new Vector3();

export function bubbleFor(
  line: SpokenLine,
  camera: PerspectiveCamera,
  eye: Eye,
  map: ShipMap,
  seen: ReadonlyMap<string, Frame>,
  width: number,
  height: number,
): SpeechBubble {
  const { speaker } = line;
  const head = { x: speaker.x, y: speaker.y, z: speaker.z + mouthOf(speaker) + ABOVE };
  AT.set(head.x, head.z, head.y).project(camera);
  const frame = seen.get(speaker.space);
  const place = map.places.get(speaker.space);
  const shows =
    AT.z < 1 &&
    frame !== undefined &&
    AT.x > frame[0] &&
    AT.x < frame[2] &&
    AT.y > frame[1] &&
    AT.y < frame[3] &&
    Math.abs(AT.x) < 0.94 &&
    Math.abs(AT.y) < 0.9 &&
    place !== undefined &&
    clearBetween(place, eye, head);
  const far = Math.hypot(head.x - eye.x, head.y - eye.y);
  const fade = Math.min(1, Math.max(0, (far - FADE.near) / (FADE.far - FADE.near)));
  const margin = Math.min(180, width / 2);
  return {
    key: line.key,
    name: line.name,
    text: line.text,
    toCaptain: line.toCaptain,
    x: shows ? Math.min(width - margin, Math.max(margin, ((AT.x + 1) / 2) * width)) : null,
    y: shows ? Math.max(90, ((1 - AT.y) / 2) * height) : null,
    opacity: 1 - fade * 0.5,
  };
}
