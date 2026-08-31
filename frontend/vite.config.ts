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
        // 保留原始 Host，使后端 request.base_url 为浏览器可访问的主机名
        // （下载/分享链接直接可被浏览器打开）
        changeOrigin: false,
      },
    },
  },
});
