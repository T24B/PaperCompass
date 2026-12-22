import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueDevTools(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server:{
    host:"127.0.0.1",
    port:5173,
    strictPort: true,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/webui": "http://127.0.0.1:8000",
      // 中文注释：Swagger 文档页面和它拉取接口定义用的路径都要转发到后端，
      // 否则页面里的「API 文档」链接打开后是一片空白。
      "/docs": "http://127.0.0.1:8000",
      "/openapi.json": "http://127.0.0.1:8000",
      "/redoc": "http://127.0.0.1:8000",
    },
  }
})
