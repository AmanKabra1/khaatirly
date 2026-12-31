/** "now", "4 min": how long something has been waiting. */
export function waited(since: string, now = Date.now()) {
  const minutes = Math.floor((now - new Date(since).getTime()) / 60_000);
  return minutes < 1 ? "now" : `${minutes} min`;
}
