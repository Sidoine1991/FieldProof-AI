import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'

/** API Render — proxy local pour éviter CORS si le redeploy API est bloqué. */
const RENDER_API = 'https://fieldproof-ai.onrender.com'

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      manifest: {
        name: 'FieldProof AI',
        short_name: 'FieldProof',
        start_url: '/',
        display: 'standalone',
        theme_color: '#173d35',
      },
      workbox: {
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/didacticiel\.html/],
      },
    }),
  ],
  server: {
    proxy: {
      '/api': { target: RENDER_API, changeOrigin: true, secure: true },
      '/health': { target: RENDER_API, changeOrigin: true, secure: true },
    },
  },
})
