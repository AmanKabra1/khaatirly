import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { registerSW } from "virtual:pwa-register";
import { watchForInstall } from "../shared/pwa/install";
import { App } from "./App";
import "./styles.css";

watchForInstall();
// Reloads into a new version. Without this an open phone keeps showing the old screens.
registerSW({
  immediate: true,
  onRegisteredSW(_url, worker) {
    const look = () => void worker?.update().catch(() => {});
    setInterval(look, 5 * 60_000);
    document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && look());
  },
});
const queries = new QueryClient({ defaultOptions: { queries: { retry: 1 } } });

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queries}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
);
