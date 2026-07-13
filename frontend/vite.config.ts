import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { VitePWA } from 'vite-plugin-pwa'
export default defineConfig({plugins:[react(),VitePWA({registerType:'autoUpdate',includeAssets:['icons/icon.svg'],manifest:{name:'ParkSight — Parking Evidence',short_name:'ParkSight',description:'Mobile license plate and parking evidence processor',theme_color:'#165e9c',background_color:'#ffffff',display:'standalone',start_url:'/',icons:[{src:'/icons/icon.svg',sizes:'any',type:'image/svg+xml',purpose:'any maskable'}]},workbox:{navigateFallback:'/index.html',globPatterns:['**/*.{js,css,html,svg}']}})],server:{proxy:{'/api':'http://127.0.0.1:8000','/files':'http://127.0.0.1:8000'}}})
