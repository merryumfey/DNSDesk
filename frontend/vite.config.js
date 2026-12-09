// =================================================================================================================================
//                                                  VITE.CONFIG.JS
// =================================================================================================================================

// it configures the dev server

// =================================================================================================================================

// this gets us a function which we name `vue`. Calling it gives Vite the ability to compile  `.vue` files into JavaScript
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],     // teaches Vite to understand .vue files              
  server: {
    port: 5173,         // port where the dev server listens
    proxy: {
      // forward every request whose path starts with `/api` to the FastAPI backend (affects development only)
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
