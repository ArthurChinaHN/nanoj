import { defineConfig } from 'vite';
import { resolve } from 'path'; // 如需配置路径别名，则需要引入 path

export default defineConfig({
  server: {
    port: 3000,
    open: true,
    proxy: {
      '/auth/api': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/auth\/api/, '/api'), // 修正重写规则
      },
    },
  },
  build: {
    outDir: 'dist',
    rollupOptions: {
      input: { // 关键：input 应该在 rollupOptions 内
        main: resolve(__dirname, 'index.html'),
        admin: resolve(__dirname, './pages/admin/dashboard.html'),
        student: resolve(__dirname, './pages/student/testPaperFilter.html'),
        student: resolve(__dirname, './pages/student/scPagesTest.html')
      },
      external: ['scratch-vm', 'scratch-render', 'scratch-audio', 'scratch-storage', 'scratch-gui','scratch-blocks'],
    },
    assetsInlineLimit: 0 // 确保资源保持独立文件
  },
  base: '/',
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  optimizeDeps: {
    include: [
      'scratch-vm',
      'scratch-render',
      'scratch-audio',
      'scratch-storage',
      'scratch-gui'
    ]
  }
});