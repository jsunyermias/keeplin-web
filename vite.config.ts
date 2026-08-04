// md:Overview
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

import { DEFAULT_DAEMON_URL } from "./src/api/config";

// md:DAEMON_ROUTES
const DAEMON_ROUTES =
  "^/(health|ready|metrics|notes|notebooks|tags|contacts|events|todos|profile|resources|search|links|aliases|sync|history|ws)([/?]|$)";

// md:config
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "dist",
    sourcemap: true,
    target: "es2022",
  },
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      [DAEMON_ROUTES]: {
        target: process.env.KEEPLIN_DAEMON_URL ?? DEFAULT_DAEMON_URL,
        ws: true,
      },
    },
  },
  test: {
    environment: "node",
    include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
    reporters: ["default"],
  },
});
