/** Tables grouped by floor or area, in the order they are first met. */
export function byArea<T extends { area: string }>(tables: T[]): [string, T[]][] {
  const groups = new Map<string, T[]>();
  for (const table of tables) groups.set(table.area, [...(groups.get(table.area) ?? []), table]);
  // With one unnamed place there is no heading to show.
  const named = groups.size > 1 || !groups.has("");
  return [...groups].map(([area, rows]) => [named ? area || "Other tables" : "", rows]);
}
