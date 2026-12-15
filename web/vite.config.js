import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  base: process.env.ZST_BASE_PATH || '/',
  server: {
    proxy: {
      '^/api/(home|health|profile|search|services|notices|guides|todos|ask)(?:[/?]|$)': {
        target: process.env.ZST_API_TARGET || 'http://127.0.0.1:8766',
        rewrite: path => path.slice(4),
      },
    },
  },
  plugins: [vue()],
})
