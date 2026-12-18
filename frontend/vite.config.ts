import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // Proxy REST API calls to Python backend
      '/api': {
        target: 'http://localhost:5000',
        changeOrigin: true,
      },
      '/admin': {
        target: 'http://localhost:5000',
        changeOrigin: true,
      },
      // Proxy WebSocket upgrades
      '/admin/ws': {
        target: 'ws://localhost:5000',
        ws: true,
        changeOrigin: true,
      },
      '/friday': {
        target: 'http://localhost:5000',
        changeOrigin: true,
      },
    },
  },
  base: '/',
  build: {
    outDir: '../admin_panel/static',
    emptyOutDir: true,
  },
})
