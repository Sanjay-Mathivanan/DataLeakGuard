import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import path from 'path';
import {defineConfig} from 'vite';
import {fileURLToPath} from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

// Manual chunks function for code splitting
function manualChunks(id: string) {
  // Vendor chunks
  if (id.includes('node_modules')) {
    if (id.includes('react') || id.includes('react-dom') || id.includes('react-router')) {
      return 'vendor-react';
    }
    if (id.includes('lucide-react') || id.includes('@headlessui') || id.includes('clsx') || id.includes('tailwind-merge')) {
      return 'vendor-ui';
    }
    if (id.includes('axios') || id.includes('date-fns') || id.includes('zod')) {
      return 'vendor-utils';
    }
    return 'vendor-other';
  }
  // Page chunks - lazy loaded pages
  if (id.includes('/src/pages/')) {
    const pageName = id.split('/src/pages/')[1].split('/')[0].replace('Page.tsx', '').toLowerCase();
    return `page-${pageName}`;
  }
  // Default chunk
  return 'main';
}

export default defineConfig(() => {
  return {
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, '.'),
      },
    },
    build: {
      // Enable code splitting to reduce chunk size
      rollupOptions: {
        output: {
          manualChunks,
        },
      },
      chunkSizeWarningLimit: 1000, // Suppress warning for chunks under 1MB
    },
    server: {
      // HMR is disabled in AI Studio via DISABLE_HMR env var.
      // Do not modify—file watching is disabled to prevent flickering during agent edits.
      hmr: process.env.DISABLE_HMR !== 'true',
      // Disable file watching when DISABLE_HMR is true to save CPU during agent edits.
      watch: process.env.DISABLE_HMR === 'true' ? null : {},
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8000',
          changeOrigin: false,
        },
      },
    },
  };
});
