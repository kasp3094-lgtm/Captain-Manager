/** Three lamps on the dark screen between two places: they only show when it takes a while. */
export function Waiting() {
  return (
    <div className="waiting" role="status" aria-label="Loading">
      <span />
      <span />
      <span />
    </div>
  );
}
