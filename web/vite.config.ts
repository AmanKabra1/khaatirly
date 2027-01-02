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
      workbox: { importScripts: ["push-sw.js"], globPatterns: ["**/*.{js,css,html,svg,png}", "**/*latin*.woff2"], navigateFallbackDenylist: [/^\/v1/, /^\/live/] },
      manifest: {
        name: "Khaatirly",
        short_name: "Khaatirly",
        description: "Order from your table",
        theme_color: "#6a1f1a",
        background_color: "#fcf7ee",
        display: "standalone",
        start_url: "/",
        icons: [
          { src: "icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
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
