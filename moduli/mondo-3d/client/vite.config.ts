import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'

// La pagina del modulo Mondo 3D: si costruisce in moduli/mondo-3d/client/dist e la serve il server del modulo (4510).
export default defineConfig({
  root: fileURLToPath(new URL('.', import.meta.url)),
  plugins: [react()],
  server: { port: 5510, proxy: { '/api': 'http://127.0.0.1:4510' } },
  build: { outDir: 'dist', emptyOutDir: true, chunkSizeWarningLimit: 1200 },
})
