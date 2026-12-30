import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: "autoUpdate",
      workbox: { navigateFallbackDenylist: [/^\/v1/, /^\/live/] },
      manifest: {
        name: "Khaatirly",
        short_name: "Khaatirly",
        description: "Order from your table",
        theme_color: "#7c2d12",
        background_color: "#fff7ed",
        display: "standalone",
        icons: [{ src: "icon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" }],
      },
    }),
  ],
  // One origin for the app, API and live updates, so a phone on Wi-Fi needs one address.
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      "/v1": "http://127.0.0.1:8000",
      "/live": { target: "ws://127.0.0.1:8787", ws: true },
    },
  },
});
