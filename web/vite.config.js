import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  base: process.env.ZST_BASE_PATH || '/',
  plugins: [vue()],
})
