import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react-swc'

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
        target: "http://172.18.64.1:5000",
        changeOrigin: true,
      },
    },
  },
})
