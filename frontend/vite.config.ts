import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // Vite gives every file a new name when its content changes. Keep it that way: with
  // fixed names, a browser can mix old and new pieces of the app.
  // While developing with "npm run dev", API calls go to the running backend.
  server: { proxy: { '/api': 'http://127.0.0.1:8010' } },
})
