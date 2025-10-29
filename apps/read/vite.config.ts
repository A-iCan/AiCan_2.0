import react from '@vitejs/plugin-react';
import path from 'path';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
    const env = loadEnv(mode, '.', '');
    
    const isDev = mode === 'development';
    // CG guidance: Options for production source maps
    // - isDev → true (full maps for debugging)
    // - prod → 'hidden' (generated for tools, not referenced by browser)
    // - or set to false to disable entirely
    const prodSourcemap = process.env.PROD_SOURCEMAP_MODE === 'hidden' ? 'hidden' : false;
    
    return {
      build: {
        // CG CSP guidance: Hidden source maps in production (generated but not fetched by browser)
        // This prevents browser from fetching our source maps, but doesn't affect third-party scripts
        sourcemap: isDev ? true : prodSourcemap
      },
      server: {
        port: 3000,
        host: '0.0.0.0',
        proxy: {
          '/api': {
            target: 'http://localhost:3001',
            changeOrigin: true,
            rewrite: (path) => path.replace(/^\/api/, '/api')
          }
        }
      },
      plugins: [react()],
      define: {
        'process.env.API_KEY': JSON.stringify(env.GEMINI_API_KEY),
        'process.env.GEMINI_API_KEY': JSON.stringify(env.GEMINI_API_KEY)
      },
      resolve: {
        alias: {
          '@': path.resolve(__dirname, '.'),
        }
      }
    };
});
