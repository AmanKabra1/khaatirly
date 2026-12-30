export interface Viewer {
  restaurantId: string;
  role: string;
  subject: string;
}

const encoder = new TextEncoder();

function decode(part: string): Uint8Array<ArrayBuffer> {
  const base64 = part.replace(/-/g, "+").replace(/_/g, "/");
  return Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
}

/** Checks an HS256 token issued by the API. Returns null if it is not valid. */
export async function readToken(token: string, secret: string): Promise<Viewer | null> {
  const [header, payload, signature] = token.split(".");
  if (!header || !payload || !signature) return null;
  try {
    const key = await crypto.subtle.importKey(
      "raw",
      encoder.encode(secret),
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["verify"],
    );
    const valid = await crypto.subtle.verify(
      "HMAC",
      key,
      decode(signature),
      encoder.encode(`${header}.${payload}`),
    );
    if (!valid) return null;
    const claims = JSON.parse(new TextDecoder().decode(decode(payload)));
    if (typeof claims.exp !== "number" || claims.exp * 1000 < Date.now()) return null;
    return { restaurantId: claims.rid, role: claims.role, subject: claims.sub };
  } catch {
    return null;
  }
}

export interface Event {
  type: string;
  session_id: string | null;
}

/** Staff hear everything. A guest hears only their table, plus menu changes. */
export function mayHear(viewer: Viewer, event: Event): boolean {
  if (viewer.role !== "guest") return true;
  return event.type === "menu.changed" || event.session_id === viewer.subject;
}
