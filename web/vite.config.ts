import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://api:8000',
        changeOrigin: true
      },
      '/export.xml': {
        target: 'http://gateway:8081',
        changeOrigin: true
      },
      '/command': {
        target: 'http://gateway:8081',
        changeOrigin: true
      }
    }
  }
})