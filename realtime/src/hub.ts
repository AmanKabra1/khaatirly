import { DurableObject } from "cloudflare:workers";
import { mayHear, type Event, type Viewer } from "./auth";

/** One per restaurant. Holds the open sockets and forwards events. */
export class RestaurantHub extends DurableObject {
  async fetch(request: Request): Promise<Response> {
    if (request.method === "POST") {
      const event = (await request.json()) as Event;
      for (const socket of this.ctx.getWebSockets()) {
        const viewer = socket.deserializeAttachment() as Viewer;
        if (mayHear(viewer, event)) socket.send(JSON.stringify({ type: event.type }));
      }
      return new Response(null, { status: 204 });
    }

    const viewer = JSON.parse(request.headers.get("x-viewer")!) as Viewer;
    const { 0: client, 1: server } = new WebSocketPair();
    this.ctx.acceptWebSocket(server); // hibernates while idle
    server.serializeAttachment(viewer);
    return new Response(null, { status: 101, webSocket: client } as ResponseInit);
  }
}
