import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// In development the browser talks to Vite on port 5173. Vite forwards the
// backend routes to FastAPI on port 8000, so the page and the API share one origin.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      "/cases": "http://localhost:8000",
      "/voice": "http://localhost:8000",
    },
  },
  build: { outDir: "dist" },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
