/*
  vite.config.js
  
  Vite is the build tool / dev server for the React app.
  
  The proxy config here is KEY:
  When React (port 3000) makes requests to /api/...,
  Vite forwards them to FastAPI (port 8000).
  This avoids CORS issues in development.
  
  In production, CORS is handled in main.py directly.
*/

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    // Proxy: /api/predict → http://localhost:8000/predict
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
