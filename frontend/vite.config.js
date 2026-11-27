import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  base: '/todo/',
  server: {
    port: 3002,
    host: '127.0.0.1',
    proxy: {
      '/api/todo': {
        target: 'http://localhost:8011',
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: 'dist',
    assetsDir: 'assets'
  }
})