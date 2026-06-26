import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react-swc'
import os from "os";

function getLocalIP() {
  const interfaces = os.networkInterfaces();
  for (const name of Object.keys(interfaces)) {
    for (const iface of interfaces[name]) {
      if (iface.family === "IPv4" && !iface.internal) {
        return iface.address;
      }
    }
  }
  return "127.0.0.1"; // fallback
}

const localIP = getLocalIP();

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    allowedHosts: [
      "localhost",
      "127.0.0.1",
      "potlike-dwain-triaxial.ngrok-free.dev",
      // Leading dot = match any subdomain under this suffix (Vite convention).
      // Lets ad-hoc tunnels (cloudflared trycloudflare quick tunnels,
      // ngrok-free.app) reach the dev server without re-editing this file.
      ".trycloudflare.com",
      ".ngrok-free.app",
      ".ngrok-free.dev",
      ".ngrok.app",
    ],
    proxy: {
      "/api": {
        target: `http://${localIP}:5000`,
        changeOrigin: true,
      },
    },
  },
})
