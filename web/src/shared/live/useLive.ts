import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";

/** Refetches when the server announces a change. Screens also poll as a fallback. */
export function useLive(token: string | undefined) {
  const queries = useQueryClient();
  useEffect(() => {
    if (!token) return;
    let socket: WebSocket;
    let timer: number;
    let stopped = false;
    const connect = () => {
      const scheme = location.protocol === "https:" ? "wss" : "ws";
      const url = import.meta.env.VITE_LIVE_URL || `${scheme}://${location.host}/live`;
      socket = new WebSocket(url, ["khaatirly", token]);
      socket.onopen = () => void queries.invalidateQueries();
      socket.onmessage = () => void queries.invalidateQueries();
      socket.onclose = () => {
        if (!stopped) timer = window.setTimeout(connect, 3000);
      };
    };
    connect();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
      socket.close();
    };
  }, [token, queries]);
}
