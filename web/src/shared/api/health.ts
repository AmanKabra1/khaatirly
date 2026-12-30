const API_URL = import.meta.env.VITE_API_URL ?? "";

export type ServerState = "checking" | "ok" | "degraded" | "offline";

export async function fetchServerState(request: typeof fetch = fetch): Promise<ServerState> {
  try {
    const response = await request(`${API_URL}/v1/health`);
    return response.ok ? "ok" : "degraded";
  } catch {
    return "offline";
  }
}
