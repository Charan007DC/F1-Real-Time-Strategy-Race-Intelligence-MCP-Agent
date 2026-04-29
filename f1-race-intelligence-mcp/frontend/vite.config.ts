import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],

  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },

  build: {
    // Raise warning threshold — we know the bundle is large
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        manualChunks: {
          // React core — changes rarely, long-lived cache
          'vendor-react': ['react', 'react-dom', 'react-router-dom'],
          // Charts — large, only needed on chart pages
          'vendor-charts': ['recharts'],
          // Animation — medium, used across pages
          'vendor-motion': ['framer-motion'],
          // Data layer — React Query + axios
          'vendor-data': ['@tanstack/react-query', 'axios'],
          // Icons
          'vendor-icons': ['lucide-react'],
        },
      },
    },
  },

  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api/, ''),
      },
      '/openf1': {
        target: 'https://api.openf1.org/v1',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/openf1/, ''),
      },
    },
  },
})
