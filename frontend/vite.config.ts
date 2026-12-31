import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'
export default defineConfig({plugins:[react(),VitePWA({registerType:'autoUpdate',manifest:{name:'FieldProof AI',short_name:'FieldProof',start_url:'/',display:'standalone',theme_color:'#173d35'},workbox:{navigateFallback:'/index.html'}})]})
