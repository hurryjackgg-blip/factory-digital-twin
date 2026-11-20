import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  publicDir: fileURLToPath(new URL('../../models', import.meta.url)),
  server: {
    port: 5173,
    host: '0.0.0.0',
    watch: { ignored: ['**/.*.tmpdir/**', '**/dist*/**'] },
    proxy: {
      '/api': 'http://localhost:8080',
      '/ws': { target: 'ws://localhost:8080', ws: true },
    },
  },
})
