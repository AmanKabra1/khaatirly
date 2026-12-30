declare module "cloudflare:workers" {
  export class DurableObject {
    protected ctx: {
      acceptWebSocket(socket: unknown): void;
      getWebSockets(): (WebSocket & { deserializeAttachment(): unknown })[];
    };
  }
}
declare const WebSocketPair: new () => {
  0: WebSocket;
  1: WebSocket & { serializeAttachment(value: unknown): void };
};
