/** A picture of someone aboard, taken the first time it comes into view. */
import { useEffect, useRef, useState } from 'react';
import { Icon, type IconName } from '../icons';
import type { GameControls } from '../state';

const taken = new Map<string, string>();

export function Portrait({
  game,
  id,
  icon = 'person',
}: {
  game: GameControls;
  id: string;
  /** Shown until the picture is there, and for people who aren't aboard. */
  icon?: IconName;
}) {
  const [picture, setPicture] = useState<string | null>(taken.get(id) ?? null);
  const box = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (picture || !box.current) return;
    let gone = false;
    const watch = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      watch.disconnect();
      void game.portrait(id).then((url) => {
        if (url) taken.set(id, url);
        if (!gone) setPicture(url);
      });
    });
    watch.observe(box.current);
    return () => {
      gone = true;
      watch.disconnect();
    };
  }, [game, id, picture]);
  return (
    <span className="portrait" ref={box}>
      <Icon name={icon} size="60%" />
      {picture && <img src={picture} alt="" />}
    </span>
  );
}
