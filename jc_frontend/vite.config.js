import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react-swc'
import os from "os";

// Was previously captured dynamically at startup via os.networkInterfaces()
// so the proxy would still work when a friend hits an ngrok tunnel from
// another device — but that snapshot goes stale if the network changes
// after Vite starts (confirmed: caused a same-machine login to fail with a
// bare 500 when the LAN IP changed mid-session). 127.0.0.1 works for both
// same-machine access AND tunnel access (the tunnel forwards to this same
// host), so there's no real tradeoff — only override via PROXY_TARGET_HOST
// if you actually need the backend proxied to a different machine.
const proxyTargetHost = process.env.PROXY_TARGET_HOST || "127.0.0.1";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    allowedHosts: [
      "localhost",
      "127.0.0.1",
      "potlike-dwain-triaxial.ngrok-free.dev",
    ],
    proxy: {
      "/api": {
        target: `http://${proxyTargetHost}:5000`,
        changeOrigin: true,
      },
    },
  },
})
