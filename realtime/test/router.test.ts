import { createHmac } from "node:crypto";
import { expect, test } from "vitest";
import { mayHear, readToken } from "../src/auth";
import { route, type Env } from "../src/router";

const part = (value: object) => Buffer.from(JSON.stringify(value)).toString("base64url");
function sign(claims: object, secret = "s") {
  const body = `${part({ alg: "HS256" })}.${part(claims)}`;
  return `${body}.${createHmac("sha256", secret).update(body).digest("base64url")}`;
}
const claims = { rid: "r1", sub: "table-1", role: "guest", exp: Date.now() / 1000 + 60 };

const env = {
  JWT_SECRET: "s",
  PUBLISH_SECRET: "p",
  HUB: { idFromName: (n: string) => n, get: () => ({ fetch: async () => new Response("sent") }) },
} as Env;

test("accepts a good token and rejects forged or expired ones", async () => {
  expect(await readToken(sign(claims), "s")).toMatchObject({ restaurantId: "r1", role: "guest" });
  expect(await readToken(sign(claims, "other"), "s")).toBeNull();
  expect(await readToken(sign({ ...claims, exp: 1 }), "s")).toBeNull();
  expect(await readToken("junk", "s")).toBeNull();
});

test("a guest hears only their own table", () => {
  const guest = { restaurantId: "r1", role: "guest", subject: "table-1" };
  expect(mayHear(guest, { type: "order.status", session_id: "table-1" })).toBe(true);
  expect(mayHear(guest, { type: "order.status", session_id: "table-2" })).toBe(false);
  expect(mayHear(guest, { type: "menu.changed", session_id: null })).toBe(true);
});

test("publishing needs the secret", async () => {
  const url = "http://hub/publish/00000000-0000-0000-0000-000000000000";
  const post = (secret: string) =>
    route(new Request(url, { method: "POST", headers: { "x-publish-secret": secret } }), env);
  expect((await post("wrong")).status).toBe(403);
  expect((await post("p")).status).toBe(200);
});
