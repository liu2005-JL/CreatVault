import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// VITE_API_TARGET: 代理目标地址，Docker 环境中指向 http://app:8000
const apiTarget = process.env.VITE_API_TARGET || 'http://localhost:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
      },
    },
  },
});
