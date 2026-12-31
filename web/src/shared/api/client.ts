import type { Tokens } from "./types";

const API_URL = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

export async function call<T>(
  path: string,
  { token, method = "GET", body }: { token?: string; method?: string; body?: unknown } = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/v1${path}`, {
      method,
      headers: {
        ...(body !== undefined && { "content-type": "application/json" }),
        ...(token && { authorization: `Bearer ${token}` }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("No connection. Check the network and try again", 0);
  }
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    const fallback = response.status >= 500
      ? "The server is not answering. Try again in a moment."
      : "Please check what you entered";
    const message = typeof detail === "string" ? detail : fallback;
    throw new ApiError(message, response.status);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

const KEY = "khaatirly.staff";
export const staffStore = {
  read: (): Tokens | null => JSON.parse(localStorage.getItem(KEY) ?? "null"),
  write: (tokens: Tokens | null) =>
    tokens ? localStorage.setItem(KEY, JSON.stringify(tokens)) : localStorage.removeItem(KEY),
};

let refreshing: Promise<Tokens> | null = null;

/** A staff request. Renews an expired sign-in once, then gives up. */
export async function staffCall<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const current = staffStore.read();
  if (!current) throw new ApiError("Please sign in", 401);
  try {
    return await call<T>(path, { ...options, token: current.access_token });
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
  }
  // Several requests can expire together, and a refresh token works only once.
  refreshing ??= call<Tokens>("/auth/refresh", {
    method: "POST",
    body: { refresh_token: current.refresh_token },
  }).finally(() => (refreshing = null));
  try {
    const renewed = await refreshing;
    staffStore.write(renewed);
    return await call<T>(path, { ...options, token: renewed.access_token });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      staffStore.write(null);
      location.assign("/login");
    }
    throw error;
  }
}
