import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';
import { fileURLToPath, URL } from 'node:url';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, process.cwd(), 'DAYMARK_');
  const backend = new URL(
    process.env.DAYMARK_BACKEND_URL || env.DAYMARK_BACKEND_URL || 'http://127.0.0.1:8017',
  );
  const site = process.env.DAYMARK_SITE || env.DAYMARK_SITE || 'daymark.localhost';
  if (
    !['http:', 'https:'].includes(backend.protocol) ||
    backend.username ||
    backend.password ||
    backend.search ||
    backend.hash ||
    backend.pathname !== '/'
  )
    throw new Error('DAYMARK_BACKEND_URL must be an HTTP(S) origin without credentials or a path.');
  if (!/^[a-z0-9]+(?:[.-][a-z0-9]+)*$/.test(site))
    throw new Error('DAYMARK_SITE must be a valid site hostname.');
  return {
    plugins: [
      vue(),
      {
        name: 'frappe-entry',
        closeBundle() {
          if (command !== 'build') return;
          const root = fileURLToPath(new URL('../', import.meta.url));
          mkdirSync(resolve(root, 'daymark/www'), { recursive: true });
          writeFileSync(
            resolve(root, 'daymark/www/daymark.html'),
            readFileSync(resolve(root, 'daymark/public/frontend/index.html')),
          );
        },
      },
    ],
    base: command === 'build' ? '/assets/daymark/frontend/' : '/daymark/',
    resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
    build: { outDir: '../daymark/public/frontend', emptyOutDir: true, sourcemap: false },
    server: {
      proxy: {
        '/api': {
          target: backend.origin,
          changeOrigin: true,
          headers: { 'X-Frappe-Site-Name': site },
        },
        '/private': {
          target: backend.origin,
          changeOrigin: true,
          headers: { 'X-Frappe-Site-Name': site },
        },
      },
    },
  };
});
