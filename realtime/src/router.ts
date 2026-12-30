import { readToken } from "./auth";

export interface Env {
  JWT_SECRET: string;
  PUBLISH_SECRET: string;
  HUB: {
    idFromName(name: string): unknown;
    get(id: unknown): { fetch(request: Request): Promise<Response> };
  };
}

const hubFor = (env: Env, restaurantId: string) => env.HUB.get(env.HUB.idFromName(restaurantId));

export async function route(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  if (url.pathname === "/health") return Response.json({ status: "ok" });

  const publish = url.pathname.match(/^\/publish\/([0-9a-f-]{36})$/);
  if (publish && request.method === "POST") {
    if (request.headers.get("x-publish-secret") !== env.PUBLISH_SECRET) {
      return new Response("Forbidden", { status: 403 });
    }
    return hubFor(env, publish[1]).fetch(request);
  }

  if (url.pathname === "/live" && request.headers.get("upgrade") === "websocket") {
    // The token travels as a subprotocol so it stays out of URLs and logs.
    const token = request.headers.get("sec-websocket-protocol")?.split(",")[1]?.trim() ?? "";
    const viewer = await readToken(token, env.JWT_SECRET);
    if (!viewer) return new Response("Unauthorized", { status: 401 });
    const headers = new Headers(request.headers);
    headers.set("x-viewer", JSON.stringify(viewer));
    const response = await hubFor(env, viewer.restaurantId).fetch(new Request(request, { headers }));
    const reply = new Headers({ "sec-websocket-protocol": "khaatirly" });
    const webSocket = (response as Response & { webSocket?: unknown }).webSocket;
    return new Response(null, { status: 101, headers: reply, webSocket } as ResponseInit);
  }

  return new Response("Not found", { status: 404 });
}
