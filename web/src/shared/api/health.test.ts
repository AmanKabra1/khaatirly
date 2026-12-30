import { expect, test } from "vitest";
import { fetchServerState } from "./health";

const replying = (status: number) => async () => new Response("{}", { status });

test("maps server replies to a state", async () => {
  expect(await fetchServerState(replying(200))).toBe("ok");
  expect(await fetchServerState(replying(503))).toBe("degraded");
  expect(
    await fetchServerState(async () => {
      throw new TypeError("network");
    }),
  ).toBe("offline");
});
