/** The interface's own small line drawings: one stroke width, one size, no icon font. */
import type { ReactNode } from 'react';

const DRAWINGS = {
  goal: <path d="M12 3.5 20.5 12 12 20.5 3.5 12Z M12 9.2 14.8 12 12 14.8 9.2 12Z" />,
  call: (
    <path d="M4 10v4h3.500L13 18.500v-13L7.5 10Z M16 9a4.2 4.2 0 0 1 0 6 M18.5 6.500a7.8 7.8 0 0 1 0 11" />
  ),
  radio: (
    <path d="M5 9.500h14v10H5Z M8 9.5 16 4 M8.5 14.500a1.8 1.8 0 1 0 .01 0 M14 13h3 M14 16h3" />
  ),
  map: (
    <path d="M3.5 6.5 9 4l6 2.500L20.5 4v13.500L15 20l-6-2.500L3.5 20Z M9 4v13.5 M15 6.500V20" />
  ),
  ship: <path d="M2.500 13.500 7 9h11l3.500 2.500v5H6.500Z M9.500 9V6h5v3 M12 6V3 M6.500 13h11" />,
  status: <path d="M4 19V11 M9.3 19V5 M14.7 19v-6 M20 19V8" />,
  crew: (
    <path d="M9 11.500a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Z M2.5 20c.4-4 3-6 6.5-6s6.1 2 6.5 6 M15.5 5a3.3 3.3 0 0 1 0 6.2 M17.5 14.500c2.3.7 3.7 2.5 4 5.5" />
  ),
  log: <path d="M6 3.500h12v17H6Z M9 8h6 M9 12h6 M9 16h3.5" />,
  lock: <path d="M6 11h12v9H6Z M8.5 11V8a3.5 3.5 0 0 1 7 0v3" />,
  check: <path d="M5 12.500l5 5L19.5 7" />,
  close: <path d="M6 6l12 12 M18 6 6 18" />,
  back: <path d="M14.5 5.5 8 12l6.5 6.5" />,
  next: <path d="M9.5 5.5 16 12l-6.5 6.5" />,
  person: (
    <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z M4.5 20.500c.6-4.5 3.5-6.5 7.5-6.500s6.9 2 7.5 6.5" />
  ),
  stairs: <path d="M3.5 19.500h4.500v-4.500h4.500v-4.500H17V6h3.5" />,
  save: <path d="M4.5 4.500H16l3.5 3.500v11.500h-15Z M8 4.500V9h7V4.5 M8 19.500V13.500h8v6" />,
} as const satisfies Record<string, ReactNode>;

export type IconName = keyof typeof DRAWINGS;

export function Icon({ name, size = '1.25em' }: { name: IconName; size?: string }) {
  return (
    <svg
      className="icon"
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {DRAWINGS[name]}
    </svg>
  );
}

/** A key on the keyboard. */
export function Key({ children }: { children: ReactNode }) {
  return <kbd className="key">{children}</kbd>;
}
