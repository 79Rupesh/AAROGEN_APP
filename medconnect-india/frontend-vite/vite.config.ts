import { defineConfig } from "vitest/config";
import { loadEnv } from "vite";
import react from "@vitejs/plugin-react";

const srcDir = new URL("./src", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    plugins: [react()],
    resolve: {
      alias: {
        "@": srcDir,
      },
    },
    server: {
      port: 5173,
      ...(mode === "lab002" ? {
        hmr: false,
        warmup: {clientFiles: ["./src/main.tsx", "./src/lib/crypto/*.ts"]},
      } : {}),
      proxy: {
        ...(mode === "lab002" || mode === "qa-final001" ? {
          "/phr/patients/": {
            target: env.VITE_API_INTERNAL_URL || "http://127.0.0.1:8000",
            changeOrigin: true,
          },
        } : {}),
        "/api/v1": {
          target: env.VITE_API_INTERNAL_URL || "http://127.0.0.1:8000",
          changeOrigin: true,
        },
      },
    },
    test: {
      globals: true,
      environment: "jsdom",
      setupFiles: "./src/test/setup.ts",
      css: true,
    },
  };
});
