import { defineConfig } from 'astro/config';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  site: 'https://github.com/kodaZD/searBxng',
  integrations: [react()],
  vite: {
    plugins: [tailwindcss()],
  },
});
