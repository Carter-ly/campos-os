import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// dev: proxy /api to the FastAPI backend on 8000
export default defineConfig({
  plugins: [vue()],
  server: {
    host: true,        // expose on LAN so the tablet can open it
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000'
    }
  },
  build: { outDir: 'dist' }
})
