/** The debug panel (`?debug`): how fast the game draws, where the captain is, and the seed. */
import { gameUi, playerPose } from './state';
import { useStore } from './store';

export function DebugPanel() {
  const { fps, drawCalls, scale, seed, mode, here } = useStore(gameUi, (state) => state);
  const pose = useStore(playerPose, (state) => state);
  return (
    <aside className="debug" aria-label="Debug">
      <span>
        {fps} fps · {drawCalls} draws · ×{scale.toFixed(2)}
      </span>
      <span>
        {here?.id} · deck {pose.deck} · {pose.x.toFixed(1)}, {pose.y.toFixed(1)} ·{' '}
        {Math.round(((pose.yaw % 360) + 360) % 360)}°
      </span>
      <span>
        {mode} · seed {seed}
      </span>
    </aside>
  );
}
