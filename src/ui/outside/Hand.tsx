/**
 * What the pages over a picture of the ships outside share (the tablet's ship page, the decision screen):
 * the part of the window the ships have to themselves, and the hand that turns them.
 */
import {
  useLayoutEffect,
  useRef,
  useState,
  type PointerEvent,
  type RefObject,
  type WheelEvent,
} from 'react';
import type { GameControls } from '../state';
import type { Box } from './callouts';

/** Degrees the picture turns for each pixel of the hand's way. */
const TURN = 0.28;

/** Gives the ships the part of the window an element takes up; says where that is, in CSS pixels. */
export function useFree(game: GameControls): [RefObject<HTMLDivElement | null>, Box | null] {
  const free = useRef<HTMLDivElement>(null);
  const [room, setRoom] = useState<Box | null>(null);
  useLayoutEffect(() => {
    const box = free.current;
    if (!box) return;
    const measure = () => {
      const { left, top, right, bottom } = box.getBoundingClientRect();
      setRoom({ left, top, right, bottom });
      game.frameShip(
        left / innerWidth,
        top / innerHeight,
        right / innerWidth,
        bottom / innerHeight,
      );
    };
    measure();
    const watch = new ResizeObserver(measure);
    watch.observe(box);
    addEventListener('resize', measure);
    return () => {
      watch.disconnect();
      removeEventListener('resize', measure);
    };
  }, [game]);
  return [free, room];
}

/** Fills the free part of the page: dragging turns the ships, the wheel comes closer. */
export function Hand({ game }: { game: GameControls }) {
  const drag = (event: PointerEvent) => {
    if (event.buttons & 1) game.turnShip(event.movementX * TURN, event.movementY * TURN);
  };
  const wheel = (event: WheelEvent) => game.zoomShip(Math.exp(-event.deltaY * 0.0012));
  return (
    <div
      className="ship-hand"
      onPointerDown={(event) => event.currentTarget.setPointerCapture(event.pointerId)}
      onPointerMove={drag}
      onWheel={wheel}
      onDoubleClick={() => game.showPart(null)}
    />
  );
}
